"""Block duplicate geometry, source protection and Review lifecycle regressions."""

from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _candidate_from_group, _characterize_waler_candidate_envelope
from dxf_import.waler_contact_face import WalerEnvelopeFacts
from dxf_import.waler_block_line_suppression import (
    EPSILON, build_waler_block_region, contains_segment, segments_equivalent,
)
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH, Y29_FIRST_FLOOR_DXF_PATH
from dxf_import.source_protection import SourceProtection, project_source_protection
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import ExcludedSource, DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.waler_block_line_suppression import AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY


FACES = (((0., 0.), (10000., 0.)), ((0., 350.), (10000., 350.)))


class SourceProtectionTests(unittest.TestCase):
    def test_each_existing_fact_protects_all_composite_handles_even_when_invalid(self):
        states = (
            {"converted": {"walers": [{"source_handles": ["a", "B"], "id": "old"}]}},
            {"manual_overrides": [{"source_handles": ["a", "B"], "world_start": "invalid"}]},
            {"excluded_sources": [{"source_handles": ["a", "B"], "reason": None}]},
            {"review_confirmations": {"waler:A|B": "invalid"}},
            {"elevation_independent_subjects": {"subjects": ["waler:A|B"]}},
            {"center_elevations": {"assignments": [{"source_identity": "waler:A|B"}]}},
            {"center_elevations": {"source_bindings": {"owners": [
                {"identity": "waler:A", "owner_identity": "waler:A|B"}]}}},
        )
        for state in states:
            with self.subTest(state=state):
                projection = project_source_protection(saved_state=state)
                self.assertFalse(projection.unresolved)
                self.assertTrue(projection.protects(("a",)))
                self.assertTrue(projection.protects(("B",)))
                self.assertFalse(projection.protects(("OTHER",)))

    def test_record_value_and_status_are_never_read(self):
        class PresenceOnly(dict):
            def get(self, key, default=None):
                if key in {"status", "value_mm"}:
                    raise AssertionError("suppression must not read assignment values/status")
                return super().get(key, default)
        for status in ("active", "requires_review", "collision", "dormant", "disabled", None):
            record = PresenceOnly(source_identity="waler:A", status=status, value_mm=None)
            self.assertTrue(project_source_protection(
                saved_state={"center_elevations": {"assignments": [record]}}).protects(("A",)))

    def test_unresolvable_reference_never_becomes_empty_permission(self):
        for state in ({"manual_overrides": [{"source_handles": []}]},
                      {"review_confirmations": {"bad-key": "signature"}},
                      {"converted": {"walers": [None]}}):
            projection = project_source_protection(saved_state=state)
            self.assertTrue(projection.unresolved)
            self.assertTrue(projection.protects(("ANY",)))

    def test_preview_debug_and_empty_state_do_not_protect_raw_lines(self):
        projection = project_source_protection(saved_state={
            "source_geometry": [{"source_handle": "A"}], "entities": [{"handle": "A"}]})
        self.assertFalse(projection.protects(("A",)))
        self.assertFalse(projection.unresolved)

    def test_explicit_current_sources_and_compound_replay_keys(self):
        projection = project_source_protection(identities=(
            '["beam:A|B","assembly",0]', '["corner_brace",{"source_handles":["C"]}]'),
            handle_sets=(("D", "E"),))
        self.assertEqual(projection.handles, frozenset("ABCDE"))
        self.assertFalse(projection.unresolved)


def envelope(faces=FACES):
    return WalerEnvelopeFacts("waler:ROOT", ("ROOT",), ((0., 175.), (10000., 175.)),
                              tuple(faces), 350., tuple(faces))


def block_drawing(path, *, extra=False, second_root=False, unreliable=False):
    doc = ezdxf.new("R2018")
    for layer in ("RAW", "BLOCK", "SECOND", "SUPPORT", "AUX"):
        doc.layers.new(layer)
    block = doc.blocks.new("WALER")
    for face in FACES[:1] if unreliable else FACES:
        block.add_line(*face)
    msp = doc.modelspace()
    handles = {"root": msp.add_blockref("WALER", (0, 0), dxfattribs={"layer": "BLOCK"}).dxf.handle}
    for index in range(3):
        handles[f"dup{index}"] = msp.add_line(*FACES[0], dxfattribs={"layer": "RAW"}).dxf.handle
    for index in range(2):
        handles[f"outside{index}"] = msp.add_line((0, -28), (10000, -28),
                                                  dxfattribs={"layer": "RAW"}).dxf.handle
    msp.add_line((5000, 350), (5000, 5000), dxfattribs={"layer": "SUPPORT"})
    if extra:
        for name, line in (("inside", ((0, 100), (10000, 100))),
                           ("diagonal", ((100, 10), (9900, 300))),
                           ("partial", ((-1, 350), (10000, 350))),
                           ("short", ((1, 350), (9999, 350)))):
            handles[name] = msp.add_line(*line, dxfattribs={"layer": "RAW"}).dxf.handle
        handles["secondary"] = msp.add_line(*FACES[0], dxfattribs={"layer": "SECOND"}).dxf.handle
        handles["aux"] = msp.add_line(*FACES[0], dxfattribs={"layer": "AUX"}).dxf.handle
        handles["poly"] = msp.add_lwpolyline(FACES[1], dxfattribs={"layer": "RAW"}).dxf.handle
        handles["other_root"] = msp.add_blockref("WALER", (20000, 0), dxfattribs={"layer": "SECOND"}).dxf.handle
    if second_root:
        handles["root2"] = msp.add_blockref("WALER", (0, 0), dxfattribs={"layer": "BLOCK"}).dxf.handle
    doc.saveas(path)
    return handles


def suppressed(result):
    return {item.handle: item for item in result.entity_debug
            if AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY in item.detail}


class BlockDrawingCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "block.dxf"
        self.handles = block_drawing(self.path)
        self.roles = {"RAW": "waler", "BLOCK": "waler", "SECOND": "waler_secondary",
                      "SUPPORT": "strut", "AUX": "auxiliary"}

    def convert(self, **kwargs):
        return DXFImporter(self.path).read().convert(layer_roles=self.roles, **kwargs)

    def expected(self):
        return {self.handles[f"dup{i}"] for i in range(3)}


class BlockLineImporterTests(BlockDrawingCase):
    def test_raw_duplicate_lines_suppressed_before_merge_without_source_identity_drift(self):
        before = self.path.read_bytes()
        with patch("dxf_import.importer._candidate_from_group", wraps=_candidate_from_group) as recognize, \
             patch("dxf_import.importer._characterize_waler_candidate_envelope",
                   wraps=_characterize_waler_candidate_envelope) as characterize:
            result = self.convert()
        self.assertEqual(set(suppressed(result)), self.expected())
        for call in (recognize, characterize):
            groups = [c.args[0] if call is recognize else c.args[1] for c in call.call_args_list]
            self.assertEqual(sum(g.root_handle == self.handles["root"] for g in groups), 1)
        root, = (member for member in result.walers if self.handles["root"] in member.source_handles)
        self.assertEqual(root.source_handles, (self.handles["root"],))
        self.assertAlmostEqual(root.source_width, 350.)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(result.excluded_sources, ())
        self.assertEqual(result.source_entity_counts["waler"], 6)
        self.assertTrue(self.expected() <= {g.source_handle for g in result.source_geometry})
        self.assertFalse(any(self.expected() & set(m.source_handles)
                             for m in result.walers))
        self.assertFalse(any(self.expected() & set(m.source_handles)
                             for _, m in result.source_member_catalogue))
        self.assertFalse(any(self.expected() & set(m.source_handles) for m in result.messages))
        for item in suppressed(result).values():
            self.assertEqual(item.status, "boundary_evidence")
            self.assertEqual(item.severity, "info")
            matches = json.loads(item.detail[item.detail.index("["):])
            self.assertEqual(matches[0]["matched_root"], [self.handles["root"]])
            self.assertFalse(matches[0]["root_excluded"])
            self.assertTrue(matches[0]["containment"])
            self.assertTrue(matches[0]["geometry_equivalence"])
            self.assertIn("boundary", matches[0]["matched_boundary"])

    def test_contained_nonduplicates_other_usages_and_entity_types_are_retained(self):
        self.handles = block_drawing(self.path, extra=True)
        result = self.convert()
        self.assertEqual(set(suppressed(result)), self.expected())
        self.assertTrue({self.handles[k] for k in ("inside", "diagonal", "partial", "short",
                                                "secondary", "poly", "other_root", "aux")}
                        <= {g.source_handle for g in result.source_geometry})

    def test_multi_root_matches_are_all_traced_without_picking_owner(self):
        self.handles = block_drawing(self.path, second_root=True)
        result = self.convert()
        item = suppressed(result)[self.handles["dup0"]]
        matches = json.loads(item.detail[item.detail.index("["):])
        self.assertEqual({tuple(m["matched_root"]) for m in matches},
                         {(self.handles["root"],), (self.handles["root2"],)})
        importer = DXFImporter(self.path).read()
        original = importer.entities_on_layer
        with patch.object(importer, "entities_on_layer", side_effect=lambda layer: original(layer)[::-1]):
            reversed_result = importer.convert(layer_roles=self.roles)
        self.assertEqual(suppressed(reversed_result)[self.handles["dup0"]].detail, item.detail)

    def test_only_source_usage_matches_allow_suppression(self):
        self.roles["BLOCK"] = "waler_secondary"
        self.assertEqual(suppressed(self.convert()), {})

    def test_protected_composite_and_any_elevation_record_status_are_preserved(self):
        source = "waler:" + "|".join(sorted(self.expected()))
        for status in ("active", "dormant", "requires_review", "disabled"):
            with self.subTest(status=status):
                record = ElevationRecord(source, "waler", source, "primary_support", 123, status)
                result = self.convert(elevation_context=ElevationContext((record,)))
                self.assertEqual(suppressed(result), {})
        projection = project_source_protection(identities=(source,))
        self.assertEqual(suppressed(self.convert(source_protection=projection)), {})

    def test_root_assignment_presence_value_or_status_does_not_gate_raw_suppression(self):
        identity = "waler:" + self.handles["root"]
        contexts = [ElevationContext(), ElevationContext(fresh=True)]
        contexts += [ElevationContext((ElevationRecord(identity, "waler", identity, "primary_support", value, status),))
                     for value in (0, -3500) for status in ("active", "requires_review", "dormant", "disabled")]
        contexts.append(ElevationContext((
            ElevationRecord(identity, "waler", identity, "primary_support", 0),
            ElevationRecord(identity, "waler", identity, "primary_support", 1),
        )))
        for context in contexts:
            with self.subTest(context=context):
                result = self.convert(elevation_context=context)
                self.assertEqual(set(suppressed(result)), self.expected())

    def test_excluded_root_does_not_revive_duplicate_lines_or_formal_effects(self):
        excluded = ExcludedSource("waler", (self.handles["root"],))
        result = self.convert(excluded_sources=(excluded,))
        self.assertEqual(set(suppressed(result)), self.expected())
        self.assertFalse(any(self.handles["root"] in m.source_handles for m in result.walers))
        for item in suppressed(result).values():
            self.assertIn('"root_excluded": true', item.detail)
        self.assertEqual(result.excluded_sources, (excluded,))
        self.assertEqual(set(suppressed(self.convert())), self.expected())

    def test_explicitly_excluded_line_keeps_manual_exclusion_priority(self):
        excluded = ExcludedSource("waler", (self.handles["dup0"],))
        result = self.convert(excluded_sources=(excluded,))
        self.assertEqual(set(suppressed(result)), self.expected() - {self.handles["dup0"]})
        self.assertEqual(result.excluded_sources, (excluded,))

    def test_unreliable_root_never_supplies_range_even_when_excluded(self):
        self.handles = block_drawing(self.path, unreliable=True)
        self.assertEqual(suppressed(self.convert()), {})
        excluded = ExcludedSource("waler", (self.handles["root"],))
        self.assertEqual(suppressed(self.convert(excluded_sources=(excluded,))), {})


class BlockLineWorkflowTests(BlockDrawingCase):
    def workflow(self, state=None, result=None):
        return DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                 initial_state=state, initial_world_result=result)

    def state(self, **facts):
        return {"source_path": str(self.path), "source_fingerprint": DXFImporter(self.path).source_fingerprint,
                "layer_classification": self.roles, "review_state_version": 2, **facts}

    def test_fresh_suppression_never_creates_independent_review_or_elevation_subjects(self):
        session = self.workflow()
        session.recognize(self.roles)
        self.assertEqual(set(suppressed(session.world_result)), self.expected())
        self.assertFalse(any(self.expected() & set(item.source_handles) for item in session.review_items))
        self.assertFalse(any(self.expected() & set(subject.source_identity.split(":", 1)[1].split("|"))
                             for subject in session.member_elevations.subjects))

    def test_old_identity_manual_and_invalid_persisted_decisions_protect_before_replay(self):
        composite = sorted(self.expected() | {self.handles["outside0"], self.handles["outside1"]})
        identity = "waler:" + "|".join(composite)
        states = (
            {"converted": {"walers": [{"id": "OLD", "source_handles": composite}]}},
            {"manual_overrides": [{"role": "waler", "source_handles": composite,
                                   "has_material_spec": True, "material_spec": "INVALID"}]},
            {"review_confirmations": {identity: "invalid-signature"}},
            {"review_confirmations": {identity: ""}},
            {"elevation_independent_subjects": {"format_version": 1, "subjects": [identity]}},
        )
        for facts in states:
            with self.subTest(facts=facts):
                session = self.workflow(self.state(**facts))
                session.recognize(self.roles)
                self.assertEqual(suppressed(session.world_result), {})
                self.assertTrue(any(set(composite) <= set(message.source_handles)
                                    for message in session.world_result.messages))

    def test_fresh_memory_and_disk_resume_produce_same_trace_without_new_schema(self):
        session = self.workflow()
        session.recognize(self.roles)
        state = session.serialize_review_state()
        self.assertEqual(state["review_state_version"], 2)
        self.assertEqual(state["excluded_sources"], [])
        self.assertFalse(any("suppression" in key or "owner" in key for key in state))
        for cached in (session.world_result, None):
            restored = self.workflow(json.loads(json.dumps(state)), cached)
            if restored.world_result is None:
                restored.recognize(self.roles)
            self.assertEqual({k: v.detail for k, v in suppressed(restored.world_result).items()},
                             {k: v.detail for k, v in suppressed(session.world_result).items()})

    def test_new_protected_fact_invalidates_a_cache_that_suppressed_that_source(self):
        session = self.workflow()
        session.recognize(self.roles)
        state = session.serialize_review_state()
        state["manual_overrides"] = [{"role": "waler", "source_handles": sorted(self.expected()),
                                      "has_material_spec": True, "material_spec": "INVALID"}]
        restored = self.workflow(state, session.world_result)
        if restored.world_result is None:
            restored.recognize(self.roles)
        self.assertEqual(suppressed(restored.world_result), {})

    def test_old_identity_protection_survives_second_disk_round_trip_even_if_unresolved(self):
        composite = sorted(self.expected() | {self.handles["outside0"], self.handles["outside1"]})
        session = self.workflow(self.state(converted={"walers": [{"source_handles": composite}]}))
        session.recognize(self.roles)
        restored = self.workflow(json.loads(json.dumps(session.serialize_review_state())))
        restored.recognize(self.roles)
        self.assertEqual(suppressed(restored.world_result), {})

    def test_real_exclusion_restore_and_excluded_disk_resume_keep_source_evidence(self):
        session = self.workflow()
        session.recognize(self.roles)
        geometry = session.world_result.source_geometry
        item = next(i for i in session.review_items if i.source_handles == (self.handles["root"],))
        plan, restoring, _ = session.plan_source_exclusion_for_item(item)
        self.assertFalse(restoring)
        session.commit_source_exclusion_plan(plan)
        self.assertEqual(session.world_result.source_geometry, geometry)
        self.assertEqual(set(suppressed(session.world_result)), self.expected())
        self.assertFalse(any(self.handles["root"] in m.source_handles for m in session.world_result.walers))
        state = json.loads(json.dumps(session.serialize_review_state()))
        resumed = self.workflow(state)
        resumed.recognize(self.roles)
        self.assertEqual(set(suppressed(resumed.world_result)), self.expected())
        self.assertTrue(all('"root_excluded": true' in i.detail for i in suppressed(resumed.world_result).values()))
        item = next(i for i in resumed.review_items if i.status == "excluded"
                    and i.source_handles == (self.handles["root"],))
        plan, restoring, _ = resumed.plan_source_exclusion_for_item(item)
        self.assertTrue(restoring)
        resumed.commit_source_exclusion_plan(plan)
        self.assertEqual(set(suppressed(resumed.world_result)), self.expected())
        self.assertTrue(all('"root_excluded": false' in i.detail for i in suppressed(resumed.world_result).values()))

    def test_formal_material_override_does_not_redefine_source_geometry(self):
        session = self.workflow()
        session.recognize(self.roles)
        root = next(m for m in session.world_result.walers if m.source_handles == (self.handles["root"],))
        session.set_material_spec(root.id, "H900x900")
        session.recognize(self.roles)
        self.assertEqual(set(suppressed(session.world_result)), self.expected())
        root = next(m for m in session.world_result.walers if m.source_handles == (self.handles["root"],))
        self.assertEqual(root.material_spec, "H900x900")
        self.assertEqual(root.source_width, 350.)

    def test_manual_engineering_line_does_not_move_the_original_boundary(self):
        session = self.workflow()
        session.recognize(self.roles)
        root = next(m for m in session.world_result.walers if m.source_handles == (self.handles["root"],))
        start, end, _ = session.add_cad_candidate_line(root.id, (1000., 200.), (9000., 200.))
        session.apply_candidate_change(root.id, start, end, "cad_manual")
        edited = next(m for m in session.world_result.walers if m.id == root.id)
        self.assertEqual(edited.world_start, (1000., 200.))
        session.recognize(self.roles)
        self.assertEqual(set(suppressed(session.world_result)), self.expected())
        edited = next(m for m in session.world_result.walers if m.source_handles == root.source_handles)
        self.assertEqual(edited.world_start, (1000., 200.))
        self.assertEqual(edited.world_end, (9000., 200.))

    def test_usage_and_changed_file_reclassify_without_bypassing_fingerprint_safety(self):
        session = self.workflow()
        session.recognize(self.roles)
        state = session.serialize_review_state()
        session.recognize({**self.roles, "RAW": "waler_secondary"})
        self.assertEqual(suppressed(session.world_result), {})
        doc = ezdxf.readfile(self.path)
        line = doc.entitydb[self.handles["dup0"]]
        line.dxf.start, line.dxf.end = (0, 100), (10000, 100)
        doc.saveas(self.path)
        with self.assertRaises(DXFImportError):
            DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state, resume_review=True)
        changed = self.workflow()
        changed.recognize(self.roles)
        self.assertEqual(set(suppressed(changed.world_result)), self.expected() - {self.handles["dup0"]})

    def test_failed_exclusion_staging_keeps_the_committed_world(self):
        session = self.workflow()
        session.recognize(self.roles)
        before = session.snapshot
        with patch.object(session.importer, "convert", side_effect=DXFImportError("staging failed")):
            with self.assertRaises(DXFImportError):
                session.plan_source_exclusion_change((ExcludedSource("waler", (self.handles["root"],)),))
        self.assertEqual(session.snapshot, before)


class BlockSourceGeometryTests(unittest.TestCase):
    def setUp(self):
        self.fact = envelope()
        self.region = build_waler_block_region((self.fact,), FACES)
        self.assertIsNotNone(self.region)

    def test_open_rails_define_region_but_not_physical_end_caps(self):
        self.assertEqual(self.region.boundaries, FACES)
        cap = ((0., 0.), (0., 350.))
        self.assertTrue(contains_segment(self.region.polygon, cap))
        self.assertEqual(self.region.matching_boundaries(cap), ())
        physical = build_waler_block_region((self.fact,), (*FACES, cap))
        self.assertIn(cap, physical.matching_boundaries(cap))

    def test_region_rejects_unknown_ambiguous_degenerate_and_crossed_facts(self):
        crossed = envelope((((0., 0.), (10000., 350.)), ((0., 350.), (10000., 0.))))
        for facts in ((), (self.fact, self.fact), (replace(self.fact, source_width=0),),
                      (replace(self.fact, outer_faces=(FACES[0],)),), (crossed,),
                      (replace(self.fact, provisional_axis=((0., 0.), (0., 0.))),),
                      (replace(self.fact, source_width=math.nan),)):
            with self.subTest(facts=facts):
                self.assertIsNone(build_waler_block_region(facts, FACES))

    def test_nonrectangular_region_uses_actual_finite_ends(self):
        faces = (FACES[0], ((1000., 350.), (9000., 350.)))
        region = build_waler_block_region((envelope(faces),), faces)
        self.assertIsNotNone(region)
        self.assertFalse(contains_segment(region.polygon, ((0., 100.), (0., 300.))))
        self.assertTrue(contains_segment(region.polygon, ((5000., 0.), (5000., 350.))))

    def test_containment_does_not_imply_boundary_equivalence(self):
        for line in (((0., 100.), (10000., 100.)), ((100., 20.), (9000., 300.))):
            with self.subTest(line=line):
                self.assertTrue(contains_segment(self.region.polygon, line))
                self.assertEqual(self.region.matching_boundaries(line), ())

    def test_whole_line_containment_including_boundary_and_precision(self):
        for offset, expected in ((0., True), (-EPSILON, True), (-2 * EPSILON, False), (-28., False)):
            with self.subTest(offset=offset):
                line = ((0., offset), (10000., offset))
                self.assertEqual(contains_segment(self.region.polygon, line), expected)
        self.assertFalse(contains_segment(self.region.polygon, ((-1., 0.), (10000., 0.))))
        self.assertFalse(contains_segment(self.region.polygon, ((0., 0.), (10001., 0.))))

    def test_concave_region_checks_middle_not_just_endpoints(self):
        polygon = ((0., 0.), (10., 0.), (10., 10.), (6., 10.),
                   (6., 4.), (4., 4.), (4., 10.), (0., 10.))
        self.assertFalse(contains_segment(polygon, ((2., 8.), (8., 8.))))
        self.assertTrue(contains_segment(polygon, ((2., 2.), (8., 2.))))
        self.assertTrue(contains_segment(polygon, ((4., 4.), (6., 4.))))

    def test_equivalence_requires_full_finite_bidirectional_coverage(self):
        first = FACES[0]
        self.assertTrue(segments_equivalent(first, first[::-1]))
        for delta, expected in ((EPSILON, True), (2 * EPSILON, False), (0.1, False), (28., False)):
            with self.subTest(delta=delta):
                self.assertEqual(segments_equivalent(first, ((0., delta), (10000., delta))), expected)
        for other in (((1., 0.), (9999., 0.)), ((-1., 0.), (10000., 0.)),
                      ((0., 0.), (10001., 0.)), ((0., 0.), (10000., 1.))):
            self.assertFalse(segments_equivalent(first, other))
        self.assertEqual(self.region.matching_boundaries(FACES[1][::-1]), (FACES[1],))

    def test_rotation_and_large_wcs_keep_local_numerical_precision(self):
        angle = math.radians(37)
        def transform(p):
            return (1e8 + p[0] * math.cos(angle) - p[1] * math.sin(angle),
                    -2e8 + p[0] * math.sin(angle) + p[1] * math.cos(angle))
        faces = tuple(tuple(transform(p) for p in face) for face in FACES)
        fact = replace(self.fact, outer_faces=faces, evidence_segments=faces,
                       provisional_axis=tuple(transform(p) for p in self.fact.provisional_axis))
        region = build_waler_block_region((fact,), faces)
        self.assertEqual(region.matching_boundaries(faces[0][::-1]), (tuple(sorted(faces[0])),))
        aabb_blank = ((1e8, -2e8 + 1000.), (1e8, -2e8 + 1050.))
        self.assertFalse(contains_segment(region.polygon, aabb_blank))

    def test_numerical_source_support_never_fills_recognition_sized_gap(self):
        raw = (((0., 0.), (4999., 0.)), ((5000., 0.), (10000., 0.)), FACES[1])
        region = build_waler_block_region((self.fact,), raw)
        self.assertNotIn(FACES[0], region.boundaries)
        self.assertEqual(region.matching_boundaries(FACES[0]), ())
        self.assertIn(FACES[1], region.boundaries)


@unittest.skipUnless(Y05_THIRD_FLOOR_DXF_PATH.is_file(), "third-floor DXF unavailable")
class ThirdFloorSourceBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.importer = DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
        cls.root = cls.importer.document.entitydb["DAF"]
        cls.group, = cls.importer._geometry_groups("waler", cls.root.dxf.layer, (cls.root,), [], [])
        cls.candidate, cls.messages = _candidate_from_group(cls.group, "waler", GeometryTolerances())
        cls.messages += _characterize_waler_candidate_envelope(cls.candidate, cls.group, GeometryTolerances())
        cls.segments = tuple(s for primitive in cls.group.primitives for s in primitive.segments())
        cls.region = build_waler_block_region(cls.candidate.waler_envelope_facts, cls.segments)

    def test_daf_own_facts_are_358_mm_and_three_complete_duplicate_edges(self):
        self.assertEqual(self.candidate.handles, {"DAF"})
        self.assertAlmostEqual(self.candidate.source_width, 358.)
        self.assertAlmostEqual(self.candidate.recognized_axis[0][0], -56093.)
        self.assertAlmostEqual(self.candidate.recognized_axis[0][1], -9800.)
        self.assertAlmostEqual(self.candidate.recognized_axis[1][1], 9800.)
        matched = []
        for handle in ("D8D", "DA3", "DA8", "D8E", "DA9"):
            entity = self.importer.document.entitydb[handle]
            line = (tuple(entity.dxf.start)[:2], tuple(entity.dxf.end)[:2])
            matches = self.region.matching_boundaries(line)
            if handle in {"D8D", "DA3", "DA8"}:
                self.assertTrue(contains_segment(self.region.polygon, line))
                self.assertEqual(len(matches), 1)
                self.assertTrue(segments_equivalent(line, matches[0]))
                matched.append(self.region.boundary_identity(matches[0]))
            else:
                self.assertFalse(contains_segment(self.region.polygon, line))
                self.assertEqual(matches, ())
        self.assertEqual(len(set(matched)), 1)

    def test_original_five_line_assembly_has_28_mm_unresolved_envelope(self):
        entities = tuple(self.importer.document.entitydb[h] for h in ("D8D", "DA3", "DA8", "D8E", "DA9"))
        groups = self.importer._geometry_groups("waler", self.root.dxf.layer, entities, [], [])
        group, = self.importer._merge_related_line_groups(groups, GeometryTolerances())
        candidate, messages = _candidate_from_group(group, "waler", GeometryTolerances())
        self.assertIsNotNone(candidate)
        self.assertAlmostEqual(candidate.source_width, 28.)
        messages += _characterize_waler_candidate_envelope(candidate, group, GeometryTolerances())
        self.assertIn("WALER_ENVELOPE_UNRESOLVED", {m.code for m in messages})

    def test_full_drawing_has_source_faithful_three_two_split_and_original_failures(self):
        labels = {label: usage for usage, label in USAGE_LABELS.items()}
        roles = {layer: labels[label] for layer, label in
                 default_layer_mapping_for_file(Y05_THIRD_FLOOR_DXF_PATH).items()}
        observed = []
        def characterize(candidate, group, tolerances):
            messages = _characterize_waler_candidate_envelope(candidate, group, tolerances)
            if group.handles == {"DAF"}:
                observed.append((candidate.recognized_axis, candidate.source_width,
                                 candidate.boundary_lines, tuple(candidate.handles)))
            return messages
        with patch("dxf_import.importer._characterize_waler_candidate_envelope", side_effect=characterize):
            result = self.importer.convert(layer_roles=roles)
        self.assertEqual(observed, [(self.candidate.recognized_axis, self.candidate.source_width,
                                     self.candidate.boundary_lines, ("DAF",))])
        self.assertTrue({"D8D", "DA3", "DA8"} <= set(suppressed(result)))
        self.assertFalse({"D8E", "DA9"} & set(suppressed(result)))
        root, = (m for m in result.walers if "DAF" in m.source_handles)
        self.assertEqual(root.source_handles, ("DAF",))
        self.assertAlmostEqual(root.source_width, 358.)
        self.assertAlmostEqual(root.world_start[0], -56093.)
        self.assertAlmostEqual(root.world_end[1], 9800.)
        for handle in ("D8D", "DA3", "DA8"):
            trace = json.loads(suppressed(result)[handle].detail.split("; ")[-1])
            self.assertEqual(trace[0]["matched_root"], ["DAF"])
            self.assertTrue(trace[0]["containment"])
            self.assertTrue(trace[0]["geometry_equivalence"])
            self.assertEqual(trace[0]["matched_boundary"], self.region.boundary_identity(
                self.region.matching_boundaries((tuple(self.importer.document.entitydb[handle].dxf.start)[:2],
                                                  tuple(self.importer.document.entitydb[handle].dxf.end)[:2]))[0]))
        self.assertEqual({m.code for m in result.messages if set(m.source_handles) == {"D8E", "DA9"}},
                         {"WALER_RECOGNITION_FAILED", "WALER_ENGINEERING_LINE_FAILED", "WALER_LOOSE_TOPOLOGY_GATE_FAILED"})


@unittest.skipUnless(Y29_FIRST_FLOOR_DXF_PATH.is_file(), "Y29 first-floor asset unavailable")
class ExistingFirstFloorSourceRegressionTests(unittest.TestCase):
    def test_fourth_asset_without_waler_inserts_keeps_all_existing_results(self):
        importer = DXFImporter(Y29_FIRST_FLOOR_DXF_PATH).read()
        labels = {label: usage for usage, label in USAGE_LABELS.items()}
        roles = {layer: labels[label] for layer, label in
                 default_layer_mapping_for_file(Y29_FIRST_FLOOR_DXF_PATH).items()}
        self.assertFalse(any(entity.dxftype() == "INSERT" for layer, usage in roles.items()
                             if usage in {"waler", "waler_secondary"}
                             for entity in importer.entities_on_layer(layer)))
        ordinary = importer.convert(layer_roles=roles)
        protected = importer.convert(layer_roles=roles, source_protection=SourceProtection(unresolved=True))
        self.assertEqual(suppressed(ordinary), {})
        self.assertEqual(suppressed(protected), {})
        # Unresolved protection never suppresses a LINE and leaves every
        # non-CornerBrace result unchanged.  CornerBrace authority is
        # incomplete for the whole Review when saved references cannot be
        # resolved (dxf-corner-brace-normalization-scope-proof, 2026-12-11).
        corner_derived = ("from_brace_to_waler_start_len", "from_brace_to_waler_end_len",
                          "to_brace_to_waler_start_len", "to_brace_to_waler_end_len")

        def without_corner_braces(result):
            return replace(
                result,
                struts=tuple(replace(strut, **{name: 0.0 for name in corner_derived})
                             for strut in result.struts),
                entity_debug=tuple(item for item in result.entity_debug if item.role != "corner_brace"),
                messages=tuple(item for item in result.messages if item.role != "corner_brace"),
                source_member_catalogue=tuple(item for item in result.source_member_catalogue
                                              if item[0] != "corner_brace"),
                corner_braces=(), corner_brace_connections=(), corner_brace_body_evidence=(),
                corner_brace_relationship_assessments=(),
            )

        self.assertTrue(ordinary.corner_braces)
        self.assertEqual(without_corner_braces(ordinary), without_corner_braces(protected))
        self.assertEqual((protected.corner_braces, protected.corner_brace_connections), ((), ()))
        unresolved_codes = {"CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED", "CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED"}
        added = [message for message in protected.messages if message not in ordinary.messages]
        self.assertTrue(added)
        # skip-connector-lines-in-corner-brace-blocks: ordinary review retires
        # connector-line stops inside fully connected blocks; with incomplete
        # authority no block is connected, so exactly those original stops stay.
        retired = [row.original_diagnostic for row in ordinary._corner_brace_body_dispositions
                   if row.status == "block_non_corner_lines"]
        self.assertTrue(retired)
        self.assertFalse(any(row.status == "block_non_corner_lines"
                             for row in protected._corner_brace_body_dispositions))
        self.assertTrue(all(message.role == "corner_brace"
                            and (message.code in unresolved_codes or message in retired)
                            for message in added))
        self.assertEqual(sorted(map(repr, retired)),
                         sorted(repr(message) for message in added if message.code not in unresolved_codes))
        named = {handle for message in added if message.code in unresolved_codes
                 for handle in message.source_handles}
        self.assertTrue({handle for corner in ordinary.corner_braces
                         for handle in corner.source_handles} <= named)


if __name__ == "__main__":
    unittest.main()
