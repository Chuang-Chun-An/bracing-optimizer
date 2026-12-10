"""Full Stage F oracle: fresh math and real pipeline, no activated route."""
from collections import Counter
from dataclasses import asdict, replace
from copy import deepcopy
import json
import re
import unittest

from dxf_import.corner_brace_diagnostics import _physical_body_order
from dxf_import.corner_brace_recognition import (
    _CornerBraceFiniteRelationship,
    _corner_brace_visible_intervals,
)
from tests.corner_brace_diagnostic_oracle import (
    run_canonical_diagnostic_oracle, diagnostic_rows, canonical_expected, _pair_registry,
    _candidate_measurement_inputs, _refine_canonical_views,
)
from tests.corner_brace_review_fixtures import load_canonical_review
from tests.current_y05_corner_brace_baseline import (
    current_y05_corner_brace_projection,
    load_current_y05_corner_brace_baseline,
)


class CanonicalPairRegistryTests(unittest.TestCase):
    def test_root_without_any_pairs_is_an_explicit_empty_set(self):
        row = dict(root='populated', physical_support=[[[0.0, 0.0], [600.0, 0.0]]])
        registry = _pair_registry(('empty', 'populated'), (row,))
        self.assertEqual({}, registry['empty'])
        self.assertEqual([row], list(registry['populated'].values()))

    def test_unknown_root_cannot_be_silently_added(self):
        with self.assertRaisesRegex(ValueError, 'unknown root'):
            _pair_registry(('known',), (dict(root='foreign', physical_support=[]),))

    def test_duplicate_physical_pair_cannot_overwrite_expected(self):
        row = dict(root='known', physical_support=[[[0.0, 0.0], [600.0, 0.0]]])
        with self.assertRaisesRegex(ValueError, 'repeats a physical support pair'):
            _pair_registry(('known',), (row, dict(row)))


class CanonicalStagedMeasurementViewTests(unittest.TestCase):
    def fixture(self):
        from tests.test_corner_brace_canonical_core import geometry
        from tests.test_corner_brace_diagnostic_producer import candidate_for_view
        from types import SimpleNamespace
        from dxf_import.models import GeometryTolerances
        result = geometry((((0., 0.), (1500., 0.)), ((0., 300.), (1500., 301.))))
        body, = result.bodies
        candidate = candidate_for_view(SimpleNamespace(body=body,
            computation=SimpleNamespace(assessment=None)))
        return result, candidate, GeometryTolerances()

    def test_staged_deepcopy_receives_selected_body_projection_without_root_feedback(self):
        from dxf_import.corner_brace_recognition import _canonical_body_measurement_projection
        result, candidate, tolerances = self.fixture()
        before = asdict(result)
        body = candidate.corner_brace_body_evidence
        projection = _canonical_body_measurement_projection(body, tolerances)
        _candidate_measurement_inputs(candidate, tolerances)
        self.assertEqual(tuple(t.supporting_line for t in projection.rail_tracks), candidate.selected_rail_lines)
        staged = deepcopy(candidate)
        staged_body = staged.corner_brace_body_evidence
        self.assertIsNot(staged, candidate)
        def refine(roles, actual_tolerances):
            self.assertEqual(tolerances, actual_tolerances)
            current = roles['corner_brace'][0]
            self.assertEqual(projection, current.corner_brace_body_evidence)
            self.assertIsNot(staged_body, current.corner_brace_body_evidence)
            return ['real-consumer-result']
        self.assertEqual(['real-consumer-result'], _refine_canonical_views(
            {'corner_brace': [staged]}, tolerances, (body,), refine))
        self.assertIs(staged_body, staged.corner_brace_body_evidence)
        self.assertIs(body, candidate.corner_brace_body_evidence)
        self.assertEqual(before, asdict(result))

    def test_unregistered_body_is_not_projected_and_missing_body_is_rejected(self):
        result, candidate, tolerances = self.fixture()
        body = candidate.corner_brace_body_evidence
        foreign = replace(body, group_key='corner_brace:FOREIGN')
        def refine(roles, actual_tolerances):
            self.assertIs(body, roles['corner_brace'][0].corner_brace_body_evidence)
            return []
        self.assertEqual([], _refine_canonical_views({'corner_brace': [candidate]}, tolerances, (foreign,), refine))
        with self.assertRaisesRegex(ValueError, 'requires physical body evidence'):
            _candidate_measurement_inputs(replace(candidate, corner_brace_body_evidence=None), tolerances)

    def test_consumer_failure_restores_the_original_root_body(self):
        result, candidate, tolerances = self.fixture()
        body = candidate.corner_brace_body_evidence
        def fail(roles, actual_tolerances):
            raise RuntimeError('consumer failure')
        with self.assertRaisesRegex(RuntimeError, 'consumer failure'):
            _refine_canonical_views({'corner_brace': [candidate]}, tolerances, (body,), fail)
        self.assertIs(body, candidate.corner_brace_body_evidence)


@unittest.skip(
    "Superseded by the official 76-root Y05 layer baseline; the historical "
    "149-root S-BEAM counterfactual remains covered by canonical core fixtures."
)
class FullCanonicalDiagnosticOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = run_canonical_diagnostic_oracle()
        cls.expected = load_canonical_review('Y05_3')['world_result']

    def test_149_roots_finite_proofs_and_514_raw_hypotheses(self):
        roots = self.replay['roots']
        self.assertEqual(149, len(roots))
        self.assertEqual(10071, sum(r['pairs'] for r in roots))
        self.assertEqual(10071, sum(r['verified_pairs'] for r in roots))
        self.assertEqual(514, sum(r['raw_bodies'] for r in roots))
        dispositions = {key: value for r in roots for key, value in r['hypothesis_dispositions'].items()}
        self.assertEqual(514, len(dispositions))
        self.assertEqual(Counter(retained=442, new=72), Counter(dispositions.values()))
        self.assertTrue(all(r['complete_physical_proof_sha256'] for r in roots))
        # Actual current authority remains separate from the full oracle.
        self.assertEqual((67, 82), (sum(r['actual_scope_proved'] for r in roots),
                                  sum(not r['actual_scope_proved'] for r in roots)))
        self.assertFalse(self.replay['formal_route_activated'])

    def test_all_290_diagnostics_full_text_arguments_owner_and_exact_sequence(self):
        actual = diagnostic_rows(self.replay)
        expected = canonical_expected()
        self.assertEqual(290, len(actual))
        self.assertEqual(len(expected), len(actual))
        # Match by structured engineering subject before checking the exact
        # sequence. A namespace replacement is derived from finite body proof,
        # never a guessed index pairing or filtered diagnostic.
        def key(row):
            d = row['diagnostic']
            return d['code'], d['role'], tuple(d['source_handles']), row['physical_body_subject']
        a, b = {}, {}
        for rows, table in ((actual, a), (expected, b)):
            for row in rows:
                identity = key(row)
                self.assertNotIn(identity, table, ('Non-unique diagnostic subject', identity))
                table[identity] = row
        self.assertEqual(set(b), set(a))
        for identity, old in b.items():
            current = a[identity]
            for field in ('severity', 'code', 'role', 'source_handles', 'member_ids'):
                self.assertEqual(json.loads(json.dumps(old['diagnostic'][field])),
                    json.loads(json.dumps(current['diagnostic'][field])), (identity, field))
            self.assertEqual(old['engineering_text'], current['engineering_text'], identity)
        self.assertEqual([key(r) for r in expected], [key(r) for r in actual])
        counts = Counter(row['diagnostic']['code'] for row in actual)
        self.assertEqual(87, counts['CORNER_BRACE_BODY_UNRESOLVED'])
        self.assertEqual(122, counts['CORNER_BRACE_RELATIONSHIP_UNRESOLVED'])
        self.assertEqual(81, len(actual) - 87 - 122)
        self.assertEqual(40, counts['DUPLICATED_COMPONENT'])
        self.assertEqual(1, counts['DUPLICATE_ENGINEERING_COMPONENT'])

    def test_formal_60_and_structured_513_by_physical_subject_not_count_only(self):
        world = self.replay['workflow'].world_result
        self.assertEqual(513, len(world.corner_brace_body_evidence))
        def bodies(values):
            result = {}
            for b in values:
                key = _physical_body_order(b)
                self.assertNotIn(key, result)
                result[key] = (b.group_key, b.source_handles, b.midline, b.rail_separation_mm,
                    b.canonical_direction, b.canonical_normal, b.terminal_plate_evidence)
            return result
        self.assertEqual(bodies(self.expected.corner_brace_body_evidence), bodies(world.corner_brace_body_evidence))
        self.assertEqual(60, len(world.corner_braces))
        expected_members = {_physical_body_order(m.body_geometry_evidence): m for m in self.expected.corner_braces}
        actual_members = {_physical_body_order(m.body_geometry_evidence): m for m in world.corner_braces}
        self.assertEqual(set(expected_members), set(actual_members))
        for key, old in expected_members.items():
            new = actual_members[key]
            for field in ('id', 'world_start', 'world_end', 'source_handles', 'source_width', 'recognition_method'):
                self.assertEqual(getattr(old, field), getattr(new, field), (key, field))
            old_relationship = old.relationship_assessment
            new_relationship = new.relationship_assessment
            for field in (
                'waler_source_handles', 'strut_source_handles', 'finite_intersections',
                'expected_span_mm', 'expected_slenderness_ratio',
                'per_end_extensions_mm', 'waler_subject',
            ):
                self.assertEqual(
                    getattr(old_relationship, field),
                    getattr(new_relationship, field),
                    (key, field),
                )
            self.assertEqual(
                (new_relationship,),
                tuple(
                    assessment
                    for assessment in world.corner_brace_relationship_assessments
                    if assessment.body_signature
                        == new.body_geometry_evidence.signature
                    and assessment.hard_valid
                ),
                (key, 'formal_relationship_evidence'),
            )
            if new_relationship.classification != 'visible_body':
                self.assertEqual(
                    replace(
                        old_relationship,
                        body_signature=new_relationship.body_signature,
                    ),
                    new_relationship,
                    (key, 'legacy_relationship_assessment'),
                )
                continue
            self.assertEqual('visible_body', new_relationship.classification)
            self.assertTrue(new_relationship.hard_valid)
            self.assertEqual((), new_relationship.rejection_reasons)
            self.assertEqual((), new_relationship.internal_gaps)
            self.assertEqual((), new_relationship.terminal_gaps)
            self.assertEqual((), new_relationship.gap_occluder_assignments)
            finite = _CornerBraceFiniteRelationship(
                new_relationship.waler_source_handles,
                new_relationship.strut_source_handles,
                new_relationship.finite_intersections,
                new_relationship.expected_span_mm,
                new_relationship.expected_slenderness_ratio,
                new_relationship.per_end_extensions_mm,
            )
            intervals = _corner_brace_visible_intervals(
                new.body_geometry_evidence, finite,
            )
            visible_lengths = tuple(
                sum(end - start for start, end in side)
                for side in intervals
            )
            self.assertEqual(
                tuple(
                    length / new_relationship.expected_span_mm
                    for length in visible_lengths
                ),
                new_relationship.per_rail_union_coverage,
                (key, 'visible_union_projection'),
            )
        self.assertEqual(60, len(world.corner_brace_relationship_assessments))

    def test_three_unproved_roots_keep_all_competitors_and_no_formal_connections(self):
        world = self.replay['workflow'].world_result
        roots = {r['root']: r for r in self.replay['roots']}
        for handle, count in (('178D', 31), ('18AF', 15), ('19D4', 25)):
            root = roots['corner_brace:' + handle]
            self.assertEqual(count, root['raw_bodies'])
            self.assertEqual(count, root['retained'])
            self.assertEqual(0, root['selected'])
            self.assertTrue(root['ambiguous'])
            self.assertTrue(all(c['status'] == 'unproved' for c in root['components']))
            self.assertFalse(any(handle in m.source_handles for m in world.corner_braces))
            signatures = {b.signature for b in world.corner_brace_body_evidence if handle in b.source_handles}
            self.assertFalse(any(a.body_signature in signatures for a in world.corner_brace_relationship_assessments))

    def test_candidate_debug_events_do_not_become_formal_warnings(self):
        self.assertTrue(self.replay['events'])
        self.assertTrue(all(not e.user_warning for e in self.replay['events']))
        self.assertFalse(any(m.code == 'DUPLICATED_COMPONENT' and m.role == 'corner_brace'
            for m in self.replay['workflow'].world_result.messages))


class CurrentY05ThirdFloorDiagnosticBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The frozen 602-row full-enumeration oracle remains mandatory for the
        # original complete route. Template T6/T7 has a separate current-source
        # test; uncomputed hypotheses must not be invented to satisfy this one.
        from tests.current_y05_corner_brace_baseline import original_full_y05_corner_brace_projection
        cls.actual = original_full_y05_corner_brace_projection()
        cls.expected = load_current_y05_corner_brace_baseline()

    def test_official_source_and_engineering_counts(self):
        self.assertEqual(
            "92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec",
            self.actual["source_sha256"],
        )
        self.assertEqual(76, self.actual["counts"]["roots"])
        self.assertEqual(76, self.actual["counts"]["formal_corner_braces"])
        self.assertEqual(602, self.actual["counts"]["structured_bodies"])
        self.assertEqual(602, self.actual["counts"]["admission_evidence"])
        self.assertEqual(76, self.actual["counts"]["relationship_assessments"])
        self.assertEqual(76, self.actual["counts"]["contact_positions"])
        self.assertEqual(0, self.actual["counts"]["corner_diagnostics"])
        self.assertEqual(76, self.actual["counts"]["ownership_debug"])

    def test_all_body_and_admission_facts_survive_complete_body_selection(self):
        from tests.corner_brace_body_selection_expected import (
            EXPECTED_B1_BODY_TUPLE_SHA256,
            EXPECTED_B1_ADMISSION_FACTS_SHA256,
            EXPECTED_ADMISSION_ORDER_SHA256,
            projection_sha256,
        )
        for field in ("source_sha256", "mapping", "roots"):
            self.assertEqual(self.expected[field], self.actual[field], field)

        expected_bodies = {row["signature"]: row for row in self.expected["bodies"]}
        actual_bodies = {row["signature"]: row for row in self.actual["bodies"]}
        self.assertLessEqual(set(expected_bodies), set(actual_bodies))
        self.assertEqual(
            expected_bodies,
            {signature: actual_bodies[signature] for signature in expected_bodies},
        )
        new_bodies = {
            signature: row for signature, row in actual_bodies.items()
            if signature not in expected_bodies
        }
        self.assertEqual(93, len(new_bodies))
        self.assertEqual({
            "corner_brace:15A5": 6, "corner_brace:178D": 6,
            "corner_brace:181D": 6, "corner_brace:18AD": 16,
            "corner_brace:18AF": 10, "corner_brace:18B1": 10,
            "corner_brace:1941": 6, "corner_brace:19D1": 10,
            "corner_brace:19D5": 12, "corner_brace:19D6": 4,
            "corner_brace:19D7": 7,
        }, Counter(row["group_key"] for row in new_bodies.values()))

        expected_admissions = {
            row["body_signature"]: row for row in self.expected["admission_evidence"]
        }
        actual_admissions = {
            row["body_signature"]: row for row in self.actual["admission_evidence"]
        }
        self.assertLessEqual(set(expected_admissions), set(actual_admissions))
        self.assertEqual(
            expected_admissions,
            {
                signature: actual_admissions[signature]
                for signature in expected_admissions
            },
        )
        new_admissions = (
            row for signature, row in actual_admissions.items()
            if signature not in expected_admissions
        )
        self.assertEqual(Counter({
            (False, ("visible_length_below_minimum",)): 21,
            (False, ("zero_finite_relationships",)): 24,
            (True, ()): 48,
        }), Counter(
            (row["admitted"], tuple(row["rejection_reasons"]))
            for row in new_admissions
        ))

        # B1's complete 602-row tuple is immutable, including provenance and
        # ordering. Admission values are unchanged; only their deterministic
        # evaluation ordering follows the newly selected unit representatives.
        self.assertEqual(
            EXPECTED_B1_BODY_TUPLE_SHA256,
            projection_sha256(self.actual["bodies"]),
        )
        self.assertEqual(
            EXPECTED_B1_ADMISSION_FACTS_SHA256,
            projection_sha256(sorted(
                self.actual["admission_evidence"], key=lambda row: row["body_signature"],
            )),
        )
        self.assertEqual(
            EXPECTED_ADMISSION_ORDER_SHA256,
            projection_sha256([
                row["body_signature"] for row in self.actual["admission_evidence"]
            ]),
        )

    def test_old_60_formals_keep_every_engineering_field_and_explicit_display_mapping(self):
        from tests.corner_brace_body_selection_expected import EXPECTED_FORMAL_ROOT_ORDER
        formals = self.actual["formal_corner_braces"]
        self.assertEqual(list(EXPECTED_FORMAL_ROOT_ORDER), [
            row["body_geometry_evidence"]["group_key"] for row in formals
        ])
        expected_ids = {
            root: "CB" + str(index) for index, root in enumerate(EXPECTED_FORMAL_ROOT_ORDER, 1)
        }
        self.assertEqual(["CB" + str(index) for index in range(1, 77)],
                         [row["id"] for row in formals])
        actual_by_signature = {
            row["body_geometry_evidence"]["signature"]: row for row in formals
        }
        self.assertEqual(76, len(actual_by_signature))
        self.assertEqual(60, len(self.expected["formal_corner_braces"]))
        for old in self.expected["formal_corner_braces"]:
            signature = old["body_geometry_evidence"]["signature"]
            new = actual_by_signature[signature]
            root = old["body_geometry_evidence"]["group_key"]
            expected_id = expected_ids[root]
            self.assertTrue(all(point["component_id"] == old["id"]
                                for point in old["candidate_points"]), root)
            self.assertTrue(all(point["component_id"] == expected_id
                                for point in new["candidate_points"]), root)
            remapped = deepcopy(old)
            remapped["id"] = expected_id
            for point in remapped["candidate_points"]:
                point["component_id"] = expected_id
            # This compares the entire formal, including all nested geometry,
            # terminal, relationship, candidate points and source fields.
            self.assertEqual(remapped, new, root)

    def test_new_16_formals_match_frozen_prospective_engineering_rows(self):
        from tests.corner_brace_body_selection_expected import (
            EXPECTED_NEW_FORMALS, projection_sha256,
        )
        old_signatures = {
            row["body_geometry_evidence"]["signature"]
            for row in self.expected["formal_corner_braces"]
        }
        new_formals = {
            row["body_geometry_evidence"]["group_key"]: row
            for row in self.actual["formal_corner_braces"]
            if row["body_geometry_evidence"]["signature"] not in old_signatures
        }
        self.assertEqual(set(EXPECTED_NEW_FORMALS), set(new_formals))
        for root, expected in EXPECTED_NEW_FORMALS.items():
            formal = new_formals[root]
            body = formal["body_geometry_evidence"]
            self.assertEqual(expected["physical_signature"], body["signature"], root)
            self.assertEqual(expected["formal_id"], formal["id"], root)
            self.assertEqual(expected["source_handles"], body["source_handles"], root)
            self.assertEqual(expected["width_mm"], body["rail_separation_mm"], root)
            self.assertEqual(expected["body_midline"], body["midline"], root)
            self.assertEqual(expected["formal_axis"],
                             [formal["world_start"], formal["world_end"]], root)
            self.assertEqual(expected["complete_formal_sha256"],
                             projection_sha256(formal), root)

    def test_relationships_and_contacts_preserve_60_and_add_only_approved_16(self):
        from tests.corner_brace_body_selection_expected import EXPECTED_NEW_FORMALS
        for field in ("relationship_assessments", "contact_positions"):
            old_by_signature = {row["body_signature"]: row for row in self.expected[field]}
            actual_by_signature = {row["body_signature"]: row for row in self.actual[field]}
            self.assertEqual(60, len(old_by_signature), field)
            self.assertEqual(76, len(actual_by_signature), field)
            self.assertEqual(old_by_signature, {
                signature: actual_by_signature[signature] for signature in old_by_signature
            }, field)
            expected_new = {}
            for expected in EXPECTED_NEW_FORMALS.values():
                signature = expected["physical_signature"]
                if field == "relationship_assessments":
                    expected_new[signature] = dict(expected["relationship"], body_signature=signature)
                else:
                    expected_new[signature] = {
                        "body_signature": signature, "position": expected["contact_position"],
                    }
            self.assertEqual(expected_new, {
                signature: row for signature, row in actual_by_signature.items()
                if signature not in old_by_signature
            }, field)
            self.assertEqual(
                [row["body_geometry_evidence"]["signature"]
                 for row in self.actual["formal_corner_braces"]],
                [row["body_signature"] for row in self.actual[field]], field,
            )

    def test_successful_units_do_not_block_but_all_387_stopped_admissions_remain(self):
        self.assertEqual([], self.actual["diagnostics"])
        stopped = [row for row in self.actual["admission_evidence"] if not row["admitted"]]
        self.assertEqual(387, len(stopped))
        self.assertEqual(Counter({
            ("zero_finite_relationships",): 259,
            ("visible_length_below_minimum",): 128,
        }), Counter(tuple(row["rejection_reasons"]) for row in stopped))
        # The full-value assertion above preserves every original stop fact.
        # Typed non-blocking dispositions and original diagnostic payloads are
        # exercised by test_corner_brace_body_disposition, which
        # observes the actual operation rather than recreating its decisions.
        formals = {
            row["body_geometry_evidence"]["signature"]
            for row in self.actual["formal_corner_braces"]
        }
        self.assertTrue(formals.isdisjoint(row["body_signature"] for row in stopped))

    def test_ownership_preserves_sources_contours_and_original_proof_status(self):
        from tests.corner_brace_body_selection_expected import (
            EXPECTED_FORMAL_ROOT_ORDER, EXPECTED_NEW_FORMALS,
        )
        expected_ids = {
            root: "CB" + str(index) for index, root in enumerate(EXPECTED_FORMAL_ROOT_ORDER, 1)
        }
        expected_debug = {row["handle"]: row for row in self.expected["ownership_debug"]}
        actual_debug = {row["handle"]: row for row in self.actual["ownership_debug"]}
        self.assertEqual(set(expected_debug), set(actual_debug))
        for handle, old_row in expected_debug.items():
            new_row = actual_debug[handle]
            root = "corner_brace:" + handle
            self.assertEqual([expected_ids[root]], new_row["output_ids"], root)
            old_outer = {key: value for key, value in old_row.items() if key != "detail"}
            old_outer["output_ids"] = [expected_ids[root]]
            self.assertEqual(
                old_outer,
                {key: value for key, value in new_row.items() if key != "detail"},
                handle,
            )
            if root not in EXPECTED_NEW_FORMALS:
                self.assertEqual(old_row["detail"], new_row["detail"], root)
                continue
            old_detail = json.loads(old_row["detail"])
            new_detail = json.loads(new_row["detail"])
            expected = EXPECTED_NEW_FORMALS[root]
            for field in (
                "kind", "group_key", "source_handles", "contour_count",
                "coordinate_ambiguity", "suppressed_body_signatures", "proofs",
            ):
                self.assertEqual(old_detail[field], new_detail[field], (handle, field))
            self.assertEqual(expected["contour_count"], new_detail["contour_count"], root)
            self.assertEqual(expected["anchored_outline_count"],
                             new_detail["anchored_outline_count"], root)
            self.assertEqual(expected["ownership_components"], new_detail["components"], root)
            self.assertEqual(1, len(new_detail["components"]), root)
            component, = new_detail["components"]
            self.assertEqual([expected["core_signature"]], component["body_signatures"], root)
            # Reducing active hosts does not manufacture a unique plate proof.
            self.assertEqual("unproved", component["status"], root)
            self.assertEqual(["ambiguous_terminal_contours"], component["reasons"], root)
            self.assertEqual([], component["decomposition"], root)
