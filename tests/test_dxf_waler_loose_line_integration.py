from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.importer import DXFImporter
from dxf_import.validation import build_problem_records, build_review_items
from dxf_import.models import ExcludedSource
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.source_exclusion import manual_override_from_mapping, replay_manual_overrides


def _project_tmp_dir() -> Path:
    """Return the git-ignored project tmp folder, creating it for clean checkouts."""
    path = Path(__file__).resolve().parents[1] / "tmp"
    path.mkdir(exist_ok=True)
    return path


class LooseLineImporterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=_project_tmp_dir())
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "loose.dxf"
        self.doc = ezdxf.new("R2010")
        for layer in ("W", "W2", "S"):
            self.doc.layers.new(layer)
        self.model = self.doc.modelspace()

    def rails(self, offsets=(0, 350), *, layer="W", start=0, end=20000):
        return tuple(self.model.add_line((start, y), (end, y), dxfattribs={"layer": layer}).dxf.handle
                     for y in offsets)

    def convert(self, materials=()):
        self.doc.saveas(self.path)
        return DXFImporter(self.path).read().convert(
            layer_roles={"W": "waler", "W2": "waler_secondary", "S": "strut"}, material_specs=materials,
        )

    def test_open_two_rails_use_shared_envelope_without_inventing_caps(self):
        handles = self.rails()
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        waler = result.walers[0]
        self.assertEqual(set(waler.source_handles), set(handles))
        self.assertEqual(waler.recognition_method, "loose_line_widest")
        self.assertEqual(waler.source_width, 350)
        self.assertEqual(waler.source_width_state, "unique")
        self.assertEqual(waler.contact_face_state, "provisional")
        self.assertTrue(any(m.severity == "error" and m.role == "waler" for m in result.messages))
        self.assertFalse(any("TOPOLOGY" in m.code or "ENVELOPE_UNRESOLVED" == m.code for m in result.messages))

    def test_support_side_finalizes_same_rails_and_strut_endpoints(self):
        self.rails()
        self.rails((2000, 2350))
        self.model.add_line((10000, 350), (10000, 2000), dxfattribs={"layer": "S"})
        result = self.convert(({"Usage": "圍令", "Spec": "H350x350"},))
        self.assertEqual(len(result.walers), 2)
        self.assertTrue(all(w.contact_face_state == "formal" for w in result.walers))
        self.assertEqual({w.start[1] for w in result.walers}, {350, 2000})
        self.assertEqual(result.struts[0].start, (10000, 350))
        self.assertEqual(result.struts[0].end, (10000, 2000))
        self.assertTrue(result.struts[0].from_waler and result.struts[0].to_waler)
        self.assertTrue(all(w.material_spec == "H350x350" for w in result.walers))

    def test_single_and_collinear_chain_stay_source_only(self):
        a = self.rails((0,), end=1000)
        b = self.rails((0,), start=1000, end=2000)
        result = self.convert()
        self.assertFalse(result.walers)
        self.assertFalse(result.can_import)
        reported = {h for m in result.messages if m.severity == "error" for h in m.source_handles}
        self.assertTrue(set(a + b) <= reported)
        items = build_review_items(result, build_problem_records(result))
        self.assertTrue(any(item.member_id is None and set(item.source_handles) & set(a + b) for item in items))

    def test_closed_line_frame_obeys_new_width_gate_but_polyline_keeps_authority(self):
        handles = self.rails((0, 40), end=2000)
        for x in (0, 2000):
            self.model.add_line((x, 0), (x, 40), dxfattribs={"layer": "W"})
        poly = self.model.add_lwpolyline([(4000, 0), (6000, 0), (6000, 40), (4000, 40)],
                                       close=True, dxfattribs={"layer": "W"})
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(result.walers[0].source_handles, (poly.dxf.handle,))
        self.assertFalse(set(handles) & set(result.walers[0].source_handles))

    def test_symmetry_winner_owns_six_lines_and_leaves_extra_source_error(self):
        handles = self.rails((0, 12, 169, 181, 338, 350, 450))
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(result.walers[0].recognition_method, "loose_line_symmetry")
        self.assertEqual(result.walers[0].source_width, 350)
        self.assertEqual(set(result.walers[0].source_handles), set(handles[:6]))
        self.assertTrue(any(m.severity == "error" and handles[-1] in m.source_handles for m in result.messages))
        evidence = json.loads(next(item.detail for item in result.entity_debug if item.handle == handles[0]))
        self.assertEqual(evidence["outcomes"][0]["symmetry"]["matched_pair_count"], 3)
        self.assertIsNotNone(evidence["outcomes"][0]["normalized_outcome"])

    def test_pairing_and_axis_ambiguities_never_emit_placeholder_waler(self):
        for offsets, code in (((-175, 175, -100, -100.7, 100), "WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS"),
                              ((0, 100, 200, 300, 400, 500), "WALER_LOOSE_SYMMETRY_AMBIGUOUS")):
            with self.subTest(offsets=offsets):
                self.model.delete_all_entities()
                self.rails(offsets)
                result = self.convert()
                self.assertFalse(result.walers)
                self.assertIn(code, {message.code for message in result.messages})

    def test_material_set_does_not_change_370mm_geometry(self):
        self.rails((0, 370))
        outcomes = []
        for materials in ((), ({"Usage": "圍令", "Spec": "RC"},),
                          ({"Usage": "圍令", "Spec": "H350x350"},)):
            result = self.convert(materials)
            waler = result.walers[0]
            outcomes.append((waler.start, waler.end, waler.source_width, waler.source_handles))
            self.assertEqual(waler.material_spec, "")
            self.assertFalse(any("REFERENCE" in message.code for message in result.messages))
        self.assertTrue(all(outcome == outcomes[0] for outcome in outcomes))

    def test_usage_groups_and_other_role_are_isolated(self):
        first = self.rails()
        second = self.rails(layer="W2")
        strut = self.model.add_line((10000, 350), (10000, 2000), dxfattribs={"layer": "S"})
        result = self.convert()
        self.assertEqual({frozenset(w.source_handles) for w in result.walers}, {frozenset(first), frozenset(second)})
        self.assertEqual(result.struts[0].source_handles, (strut.dxf.handle,))
        self.assertEqual(result.struts[0].recognition_method, "existing_centerline")

    def test_loose_alternative_cannot_grow_prepared_root_sources_or_envelope(self):
        block = self.doc.blocks.new("ROOT")
        block.add_line((0, 0), (20000, 0))
        block.add_line((0, 350), (20000, 350))
        root = self.model.add_blockref("ROOT", (0, 0), dxfattribs={"layer": "W"})
        raw = self.rails(start=1, end=19999)
        self.model.add_line((10000, 350), (10000, 2000), dxfattribs={"layer": "S"})
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(result.walers[0].source_handles, (root.dxf.handle,))
        self.assertEqual(result.walers[0].contact_face_state, "formal")
        self.assertEqual(result.walers[0].start, (0, 350))
        self.assertTrue(any(message.code == "WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED"
                            and set(message.source_handles) == set(raw) for message in result.messages))

    def test_duplicate_geometric_rails_with_numerical_tail_are_one_outcome(self):
        handles = self.rails((0, 0.0000001, 350))
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(set(result.walers[0].source_handles), set(handles))
        self.assertFalse(any("AMBIGUOUS" in message.code and message.code.startswith("WALER_LOOSE_")
                             for message in result.messages))

    def test_endcaps_are_details_and_do_not_vote(self):
        rails = self.rails()
        caps = tuple(self.model.add_line((x, 0), (x, 350), dxfattribs={"layer": "W"}).dxf.handle
                     for x in (0, 20000))
        result = self.convert()
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(set(result.walers[0].source_handles), set(rails + caps))
        self.assertEqual(result.walers[0].source_width, 350)

    def test_saved_manual_authority_replays_exact_single_source_only(self):
        handle, = self.rails((0,))
        raw = self.convert()
        # A legacy saved row reaches replay only through the saved-row reader,
        # which normalizes the legacy flag into the canonical adoption intent.
        row = {
            "role": "waler", "source_handles": [handle], "geometry_selection_source": "cad_manual",
            "world_start": [0, 0], "world_end": [20000, 0], "waler_engineering_line_formalized": True,
        }
        override = manual_override_from_mapping(row)
        restored, report = replay_manual_overrides(raw, (override,))
        self.assertEqual(len(restored.walers), 1)
        self.assertEqual(restored.walers[0].engineering_line_authority, "manual_repair")
        self.assertEqual(restored.walers[0].contact_face_state, "formal")
        self.assertFalse(any(message.code.startswith("WALER_LOOSE_") and message.severity == "error"
                             for message in restored.messages))
        rejected, report = replay_manual_overrides(
            raw, (manual_override_from_mapping({**row, "source_handles": [handle, "FFFF"]}),))
        self.assertFalse(rejected.walers)
        self.assertTrue(report.needs_review)
        # An ordinary CAD geometry edit carries no saved formalization authority.
        ordinary, _ = replay_manual_overrides(
            raw, (manual_override_from_mapping({**row, "waler_engineering_line_formalized": False}),))
        self.assertFalse(ordinary.walers)

    def test_geometry_cache_policy_invalidates_legacy_but_not_material_changes(self):
        self.rails()
        cached = self.convert()
        importer = DXFImporter(self.path).read()
        with patch.object(importer, "convert", wraps=importer.convert) as convert:
            session = DXFReviewWorkflow(importer, self.path, initial_world_result=cached,
                                        material_specs=({"Usage": "圍令", "Spec": "H370x370"},))
            self.assertIsNotNone(session.world_result)
            convert.assert_not_called()
        for signature in ((), (0, 5, 1, 1, 250, 467)):
            session = DXFReviewWorkflow(importer, self.path,
                                        initial_world_result=replace(cached, waler_loose_geometry_policy=signature))
            self.assertIsNone(session.world_result)
            session.recognize(cached.layer_classification)
            self.assertEqual(session.world_result.walers[0].source_handles, cached.walers[0].source_handles)

    def test_insert_children_are_not_mistaken_for_top_level_line_cache(self):
        block = self.doc.blocks.new("ONLY_ROOT")
        block.add_line((0, 0), (20000, 0))
        block.add_line((0, 350), (20000, 350))
        self.model.add_blockref("ONLY_ROOT", (0, 0), dxfattribs={"layer": "W"})
        cached = replace(self.convert(), waler_loose_geometry_policy=(), waler_loose_geometry_tolerances=None)
        self.assertEqual(set(cached.walers[0].source_entity_types), {"INSERT", "LINE"})
        importer = DXFImporter(self.path).read()
        with patch.object(importer, "convert", wraps=importer.convert) as recognize:
            restored = DXFReviewWorkflow(importer, self.path, initial_world_result=cached)
            self.assertIsNotNone(restored.world_result)
            recognize.assert_not_called()

    def test_memory_and_disk_resume_match_without_new_schema(self):
        self.rails((0, 12, 169, 181, 338, 350, 450))
        self.doc.saveas(self.path)
        session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path)
        session.recognize({"W": "waler", "W2": "waler_secondary", "S": "strut"})
        state = json.loads(json.dumps(session.serialize_review_state()))
        self.assertEqual(state["review_state_version"], 2)
        self.assertNotIn("waler_loose_geometry_policy", state)
        outcomes = []
        for cache in (session.world_result, None):
            restored = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                        initial_state=state, initial_world_result=cache, resume_review=True)
            if restored.world_result is None:
                restored.recognize(session.layer_roles)
            outcomes.append((restored.world_result.walers, restored.world_result.messages,
                             tuple((item.status, item.source_handles) for item in restored.review_items)))
        self.assertEqual(*outcomes)

    def test_cache_rechecks_independent_source_integration_even_at_same_elevation(self):
        self.rails()
        cached = self.convert()
        fresh = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_world_result=cached)
        state = fresh.serialize_review_state()
        handles = cached.walers[0].source_handles
        stale = replace(fresh.world_result, waler_loose_source_context=replace(
            cached.waler_loose_source_context,
            preserved_subjects=frozenset("waler:" + handle for handle in handles),
        ))
        importer = DXFImporter(self.path).read()
        with patch.object(importer, "convert", wraps=importer.convert) as recognize:
            restored = DXFReviewWorkflow(importer, self.path, initial_state=state, initial_world_result=stale)
            self.assertEqual(recognize.call_count, 1)
            self.assertEqual(restored.world_result.walers, fresh.world_result.walers)

    def test_exclusion_rebuilds_candidates_and_restoration_never_exposes_inner_walers(self):
        handles = self.rails((0, 12, 169, 181, 338, 350, 450))
        self.doc.saveas(self.path)
        session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path)
        session.recognize({"W": "waler", "S": "strut"})
        original = session.world_result
        excluded, _ = session.recognize_staged((ExcludedSource("waler", (handles[-1],)),), layer_roles=session.layer_roles)
        self.assertEqual(len(excluded.walers), 1)
        self.assertEqual(set(excluded.walers[0].source_handles), set(handles[:6]))
        self.assertFalse(any(m.severity == "error" and handles[-1] in m.source_handles for m in excluded.messages))
        restored, _ = session.recognize_staged((), layer_roles=session.layer_roles)
        self.assertEqual(restored.walers, original.walers)
        self.assertTrue(any(m.severity == "error" and handles[-1] in m.source_handles for m in restored.messages))


if __name__ == "__main__":
    unittest.main()

