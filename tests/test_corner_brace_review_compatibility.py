"""CornerBrace review integration contracts, independent of local evidence files."""
from collections import Counter
from dataclasses import FrozenInstanceError, asdict, replace
import hashlib
import json
import math
import struct
import unittest

from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_physical_target
from tests.corner_brace_review_fixtures import FIXTURES, load_canonical_review, load_fixture


class PhysicalTargetProjectionTests(unittest.TestCase):
    scope = ("fixture-fingerprint", "source-owner:SYN", "elevation-owner:SYN", "authority:SYN")

    def body(self):
        supports = _supports_for_lines((((-0.0, 0.0), (600.0, 0.0)), ((0.0, 300.0), (600.0, 300.0))))
        return _build_canonical_geometry("corner_brace:SYN", ("SYN",), supports, GeometryTolerances()).bodies[0]

    def reexpress(self, body, kind):
        tracks = []
        for index, track in enumerate(body.rail_tracks):
            template = track.fragments[0]
            a, b = template.line
            y = a[1]
            if kind == "duplicate":
                lines = (template.line, template.line)
            elif kind == "reverse":
                lines = ((b, a), template.line)
            elif kind == "covered":
                lines = (template.line, ((100.0, y), (200.0, y)), ((400.0, y), (250.0, y)))
            else:
                lines = tuple(((float(x), y), (float(x + 75), y)) for x in range(0, 600, 75))
            fragments = tuple(replace(template, id=f"RAW:{index}:{i}", source_handle=f"OTHER:{i}", line=line)
                              for i, line in enumerate(reversed(lines)))
            tracks.append(replace(track, id=f"TRACK:{index}", fragments=fragments))
        return replace(body, signature="unrelated-legacy-label", source_handles=("OTHER",),
                       rail_tracks=tuple(reversed(tracks)), selected_track_ids=tuple(t.id for t in reversed(tracks)),
                       fragments=tuple(f for t in tracks for f in t.fragments))

    def test_duplicate_reverse_covered_and_8_times_75_do_not_change_target(self):
        body = self.body()
        expected = _corner_brace_physical_target(body, scope_identity=self.scope)
        original_bits = tuple(struct.pack(">d", v) for f in body.fragments for p in f.line for v in p)
        for kind in ("duplicate", "reverse", "covered", "fragmented"):
            with self.subTest(kind=kind):
                expression = self.reexpress(body, kind)
                self.assertEqual(expected, _corner_brace_physical_target(expression, scope_identity=self.scope))
        self.assertEqual(original_bits, tuple(struct.pack(">d", v) for f in body.fragments for p in f.line for v in p))

    def test_scope_root_and_real_finite_extent_cannot_alias(self):
        body = self.body()
        expected = _corner_brace_physical_target(body, scope_identity=self.scope)
        self.assertNotEqual(expected, _corner_brace_physical_target(body, scope_identity=("other-authority",)))
        self.assertNotEqual(expected, _corner_brace_physical_target(replace(body, group_key="corner_brace:OTHER"), scope_identity=self.scope))
        track = body.rail_tracks[0]
        fragment = replace(track.fragments[0], line=((0.0, 0.0), (math.nextafter(600.0, math.inf), 0.0)))
        changed = replace(body, rail_tracks=(replace(track, fragments=(fragment,)), body.rail_tracks[1]))
        self.assertNotEqual(expected, _corner_brace_physical_target(changed, scope_identity=self.scope))
        # A borrowed hash/signature is not evidence of equality.
        self.assertEqual(body.signature, changed.signature)

    def test_positive_gap_and_assignment_to_a_selected_rail_remain_visible(self):
        body = self.body()
        track = body.rail_tracks[0]
        parts = tuple(replace(track.fragments[0], line=line) for line in
                      (((0.0, 0.0), (300.0, 0.0)), ((math.nextafter(300.0, math.inf), 0.0), (600.0, 0.0))))
        changed = replace(body, rail_tracks=(replace(track, fragments=parts), body.rail_tracks[1]))
        self.assertNotEqual(_corner_brace_physical_target(body, scope_identity=self.scope),
                            _corner_brace_physical_target(changed, scope_identity=self.scope))

    def test_payload_is_immutable_inspectable_and_ignores_measurement_labels(self):
        body = self.body()
        target = _corner_brace_physical_target(body, scope_identity=self.scope)
        with self.assertRaises(FrozenInstanceError):
            target.root_key = "other"
        payload = json.loads(target.signature.split(":", 1)[1])
        self.assertEqual(1, payload[0])
        self.assertEqual("corner_brace:SYN", payload[1])
        self.assertEqual(list(self.scope), payload[2])
        self.assertEqual("corner_brace_body", payload[3])
        self.assertEqual(target, _corner_brace_physical_target(
            replace(body, rail_separation_mm=999.0, canonical_direction=(0.0, 1.0), midline=((1.0, 2.0), (3.0, 4.0))),
            scope_identity=self.scope))

    def test_missing_authority_or_selected_support_is_rejected_without_fallback(self):
        body = self.body()
        for scope in ((), ("",), (None,)):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                _corner_brace_physical_target(body, scope_identity=scope)
        with self.assertRaises(ValueError):
            _corner_brace_physical_target(replace(body, selected_track_ids=("unknown", "other")), scope_identity=self.scope)
        with self.assertRaises(ValueError):
            _corner_brace_physical_target(replace(body, group_key="strut:SYN"), scope_identity=self.scope)


class PortableReviewFixtureTests(unittest.TestCase):
    def test_review_corpus_and_manual_inputs_preserve_the_actual_saved_records(self):
        manifest = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
        for name, digest in manifest["fixture_sha256"].items():
            self.assertEqual(digest, hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest(), name)
        states = load_fixture("saved-review-corpus.json.gz")
        targets = load_fixture("manual-targets.json.gz")
        self.assertEqual(7, len(states))
        self.assertEqual(11, len(targets))
        self.assertEqual(11, len({row["logical_target_key"] for row in targets}))
        for row in targets:
            self.assertEqual(row["raw_override"]["corner_brace_repair"]["subject_key"], row["subject_key"])
        self.assertTrue(all(row["state"]["source_path"] == "fixture.dxf" for row in states))

    def test_full_canonical_review_snapshots_keep_body_and_formal_problem_evidence(self):
        expected = {"Y05_1": (65, 74), "Y05_3": (60, 513), "Y29_test": (52, 80), "Y1A": (52, 52)}
        for case, (members, bodies) in expected.items():
            with self.subTest(case=case):
                snapshot = load_canonical_review(case)
                world = snapshot["world_result"]
                self.assertEqual(members, len(world.corner_braces))
                self.assertEqual(bodies, len(world.corner_brace_body_evidence))
                self.assertTrue(all(body.fragments and body.rail_tracks for body in world.corner_brace_body_evidence))
                self.assertTrue(all(member.source_handles for member in world.corner_braces))
                if case == "Y05_3":
                    self.assertEqual(290, len(world.messages))
                    self.assertEqual(60, len(world.corner_brace_relationship_assessments))
                    count = Counter(m.code for m in world.messages)
                    self.assertEqual(87, count["CORNER_BRACE_BODY_UNRESOLVED"])
                    self.assertEqual(122, count["CORNER_BRACE_RELATIONSHIP_UNRESOLVED"])

    def test_elevation_and_resume_records_are_complete_without_a_local_project(self):
        records = load_fixture("B1-104-full-D3-transition.json.gz")
        self.assertEqual(104, len(records))
        self.assertTrue(all(row["value_preserved"] and row["old_identity_trace_retained"] for row in records))
        self.assertTrue(all(len(row["matching_formal_members"]) == 1 for row in records))
        runtime = load_fixture("B1-cached-manual-runtime-resume-payload.json.gz")
        self.assertEqual(7, len(runtime))
        for row in runtime.values():
            self.assertEqual("fixture.dxf", row["initial"]["source_path"])
            self.assertEqual("fixture.dxf", row["roundtrip"]["source_path"])
        snapshot = load_canonical_review("Y05_1")
        before = asdict(snapshot["world_result"].corner_braces[0])
        again = load_canonical_review("Y05_1")
        self.assertEqual(before, asdict(again["world_result"].corner_braces[0]))


class SavedManualTargetTests(unittest.TestCase):
    def test_eleven_saved_templates_keep_the_explicit_reference_and_exact_adopted_line(self):
        from dxf_import.corner_brace_repair import repair_subject_key, reconstruct_saved_template_candidate
        from dxf_import.source_exclusion import manual_override_from_mapping

        snapshot = load_canonical_review("Y05_1")
        world, items = snapshot["world_result"], snapshot["review_items"]
        rows = load_fixture("manual-targets.json.gz")
        self.assertEqual(11, len(rows))
        before = world.to_debug_dict()
        for row in rows:
            with self.subTest(subject=row["subject_key"]):
                override = manual_override_from_mapping(row["raw_override"])
                provenance = override.corner_brace_repair
                matches = tuple(i for i in items if i.role == "corner_brace"
                                and i.status in {"recognized", "unresolved"}
                                and repair_subject_key(world, i) == provenance.subject_key)
                self.assertEqual(1, len(matches))
                candidate = reconstruct_saved_template_candidate(
                    world, matches[0], provenance, review_items=items,
                    confirmations=snapshot["confirmations"], confirmation_result=snapshot["result"])
                self.assertIsNotNone(candidate)
                self.assertEqual((provenance.adopted_world_start, provenance.adopted_world_end),
                                 (candidate.world_start, candidate.world_end))
                self.assertEqual(provenance.selected_template_reference.subject_key,
                                 candidate.template_reference.subject_key)
                self.assertEqual(override, manual_override_from_mapping(row["raw_override"]))
        self.assertEqual(before, world.to_debug_dict())

    def fixture(self):
        from tests.corner_brace_operation_provenance import traced_pair
        old, current, manual, self.proof_kwargs = traced_pair()
        return old, current, manual

    def untraced_fixture(self):
        from dxf_import.models import SourceGeometry
        from dxf_import.source_exclusion import manual_override_from_mapping
        from tests.test_dxf_corner_brace_repair import _result

        base, _ = _result(target_kind="unresolved", include_primary=False)
        body = PhysicalTargetProjectionTests().body()
        body = replace(body, group_key="corner_brace:T1", source_handles=("T1",))
        sources = tuple(SourceGeometry("corner_brace", "T1", f.line, False, "CORNER", "LINE")
                        for track in body.rail_tracks for f in track.fragments)
        old = replace(base, corner_brace_body_evidence=(body,), source_geometry=sources)
        override = manual_override_from_mapping(load_fixture("B1-minimal-fixture-payload.json.gz")["override"])
        provenance = replace(override.corner_brace_repair, body_signature=body.signature,
                             subject_key=replace(override.corner_brace_repair.subject_key,
                                                 source_fingerprint=base.source_fingerprint))
        current_body = replace(body, signature="different-computation-label")
        return old, replace(old, corner_brace_body_evidence=(current_body,)), provenance

    def test_saved_body_can_resolve_only_from_complete_geometry_and_explicit_relationship(self):
        from dxf_import.corner_brace_repair import _resolve_saved_corner_brace_body
        old, current, provenance = self.fixture()
        before = asdict(provenance)
        self.assertEqual("different-computation-label", _resolve_saved_corner_brace_body(old, current, provenance, **self.proof_kwargs))
        self.assertEqual(before, asdict(provenance))
        body = current.corner_brace_body_evidence[0]
        for kind in ("duplicate", "reverse", "covered", "fragmented"):
            from tests.corner_brace_operation_provenance import traced_world
            expression_world, expression_view = traced_world(kind, operation=self.proof_kwargs["_operation"])
            expression = expression_world.corner_brace_body_evidence[0]
            with self.subTest(kind=kind):
                self.assertEqual(expression.signature, _resolve_saved_corner_brace_body(
                    old, expression_world, provenance, **{**self.proof_kwargs, "_current_views": (expression_view,)}))

    def test_nonunique_missing_finite_coverage_or_changed_authority_does_not_guess(self):
        from dxf_import.corner_brace_repair import _resolve_saved_corner_brace_body
        old, current, provenance = self.fixture()
        body = current.corner_brace_body_evidence[0]
        cases = (
            (old, replace(current, corner_brace_body_evidence=(body, body)), provenance),
            (replace(old, corner_brace_body_evidence=old.corner_brace_body_evidence * 2), current, provenance),
            (old, replace(current, source_geometry=()), provenance),
            (old, replace(current, source_geometry=current.source_geometry[:1]), provenance),
            (old, replace(current, source_fingerprint="changed"), provenance),
            (old, current, replace(provenance, target_waler_identity="waler:OTHER")),
            (old, current, replace(provenance, body_signature="missing")),
            (old, replace(current, corner_brace_body_evidence=(replace(body, group_key="corner_brace:OTHER"),)), provenance),
        )
        for index, args in enumerate(cases):
            with self.subTest(case=index):
                self.assertIsNone(_resolve_saved_corner_brace_body(*args, **self.proof_kwargs))


if __name__ == "__main__":
    unittest.main()
