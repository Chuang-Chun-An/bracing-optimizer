"""Source-unit proof contracts; the live route remains the original owner.

These tests exercise Stage B only. Admission comes from actual finite members;
no Body-count preference or future completeness ranking is supplied here.
"""

from dataclasses import FrozenInstanceError, replace
import math
import unittest

from dxf_import.corner_brace_body_selection import _prove_corner_brace_body_units
from dxf_import.corner_brace_recognition import (
    _CornerBraceFiniteMember,
    _admit_corner_brace_body,
    _build_canonical_geometry,
    _canonical_body_measurement_projection,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_visible_support_from_group
from tests.test_corner_brace_visible_support_geometry import scoped_group


TOLERANCES = GeometryTolerances()


def _rectangle(origin=(0.0, 0.0), *, degrees=0.0, length=1600.0, width=300.0):
    radians = math.radians(degrees)
    direction = (math.cos(radians), math.sin(radians))
    normal = (-direction[1], direction[0])

    def point(along, across):
        return (origin[0] + along * direction[0] + across * normal[0],
                origin[1] + along * direction[1] + across * normal[1])

    lines = (
        (point(0.0, 0.0), point(length, 0.0)),
        (point(0.0, width), point(length, width)),
        (point(0.0, 0.0), point(0.0, width)),
        (point(length, 0.0), point(length, width)),
    )
    members = (
        (point(0.0, -1000.0), point(0.0, width + 1000.0)),
        (point(length, -1000.0), point(length, width + 1000.0)),
    )
    return lines, members


def _nested_point(point):
    # scoped_group's actual nested parent translation and root reflection/scale.
    return (960.0 - 2.0 * point[0], 2060.0 + 2.0 * point[1])


def _fixture(lines, member_pairs, *, nested=False, group_context=None):
    group, contexts = group_context or scoped_group(lines, nested=nested)
    bundle, reasons = _corner_brace_visible_support_from_group(group, contexts)
    if reasons or bundle is None:
        raise AssertionError(reasons)
    geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles,
                                         bundle.supports, TOLERANCES)
    if nested:
        member_pairs = tuple(tuple(tuple(_nested_point(p) for p in line) for line in pair)
                             for pair in member_pairs)
    walers = tuple(_CornerBraceFiniteMember((f"W{index}",), pair[0])
                   for index, pair in enumerate(member_pairs))
    struts = tuple(_CornerBraceFiniteMember((f"S{index}",), pair[1])
                   for index, pair in enumerate(member_pairs))
    admissions = tuple(_admit_corner_brace_body(
        _canonical_body_measurement_projection(body, TOLERANCES),
        walers, struts, TOLERANCES,
    ) for body in geometry.bodies)
    context, = (row for row in contexts if row.root_key == group.key)
    return geometry, bundle, context, admissions


def _prove(fixture):
    return _prove_corner_brace_body_units(*fixture, TOLERANCES)


def _unit_geometry(plan, geometry, *, nested=False):
    bodies = {body.signature: body for body in geometry.bodies}

    def point(value):
        if nested:
            value = ((960.0 - value[0]) / 2.0, (value[1] - 2060.0) / 2.0)
        return tuple(round(v, 7) for v in value)

    return sorted(tuple(sorted((
        tuple(sorted(point(p) for p in bodies[signature].midline)),
        round(bodies[signature].rail_separation_mm / (2.0 if nested else 1.0), 7),
    ) for signature in unit.body_signatures)) for unit in plan.units)


class SourceBodyUnitProofTests(unittest.TestCase):
    def test_single_body_has_one_frozen_unit_and_cannot_grant_live_authority(self):
        lines, members = _rectangle()
        fixture = _fixture(lines, (members,))
        geometry, bundle, context, admissions = fixture
        self.assertEqual(1, len(geometry.bodies))
        self.assertTrue(admissions[0].admitted)
        plan = _prove(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(geometry.root_key, plan.root_key)
        self.assertEqual(1, len(plan.units))
        unit, = plan.units
        self.assertEqual((geometry.bodies[0].signature,), unit.body_signatures)
        self.assertTrue(set(unit.principal_support_ids) <= set(unit.source_ids))
        self.assertEqual(set(range(len(bundle.raw))), set(unit.raw_indices))
        self.assertEqual((), plan.unassigned_source_ids)
        self.assertTrue(unit.proof_kind)
        with self.assertRaises(FrozenInstanceError):
            plan.root_key = "corner_brace:OTHER"
        with self.assertRaises(FrozenInstanceError):
            unit.source_ids = ()
        self.assertFalse(hasattr(plan, "operation"))
        self.assertFalse(hasattr(unit, "authority"))
        low_level = _build_canonical_geometry("corner_brace:SYN", ("SYN",),
                                             _supports_for_lines(lines), TOLERANCES)
        unproved = _prove_corner_brace_body_units(low_level, None, None, (), TOLERANCES)
        self.assertFalse(unproved.proved)
        self.assertTrue(unproved.reasons)

    def test_two_angled_bodies_keep_two_units_and_unassigned_source(self):
        left, left_members = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, right_members = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        remainder = (((0.0, 0.0), (0.0, 200.0)),)
        fixture = _fixture((*left, *right, *remainder), (left_members, right_members))
        geometry, bundle, _, admissions = fixture
        self.assertEqual(2, len(geometry.bodies))
        self.assertEqual(2, sum(row.admitted for row in admissions))
        before = (geometry, bundle, admissions)
        plan = _prove(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(2, len(plan.units))
        first, second = plan.units
        self.assertTrue(set(first.source_ids).isdisjoint(second.source_ids))
        self.assertTrue(set(first.body_signatures).isdisjoint(second.body_signatures))
        self.assertEqual({body.signature for body in geometry.bodies},
                         {signature for unit in plan.units for signature in unit.body_signatures})
        self.assertEqual(1, len(plan.unassigned_source_ids))
        sources = {source.id: source.line for source in geometry.sources}
        self.assertEqual(remainder[0], sources[plan.unassigned_source_ids[0]])
        self.assertEqual(set(range(8)), {i for unit in plan.units for i in unit.raw_indices})
        self.assertEqual(before, (geometry, bundle, admissions))

    def test_original_context_boundaries_reject_without_inventing_a_new_owner(self):
        lines, members = _rectangle()
        geometry, bundle, context, admissions = _fixture(lines, (members,))
        invalid = (
            None,
            replace(context, root_key="corner_brace:OTHER"),
            replace(context, elevation_owner="different-elevation-owner"),
            replace(context, elevation_status="pending"),
            replace(context, activity_owner="different-activity-owner"),
            replace(context, activity="excluded"),
            replace(context, authority="protected"),
            replace(context, authority="unknown"),
            replace(context, target_owners=("manual-target",)),
            replace(context, complete=False),
        )
        for current in invalid:
            with self.subTest(context=current):
                plan = _prove_corner_brace_body_units(geometry, bundle, current,
                                                      admissions, TOLERANCES)
                self.assertFalse(plan.proved)
                self.assertTrue(plan.reasons)
                self.assertEqual(geometry.root_key, plan.root_key)

    def test_role_usage_and_root_leaf_mismatch_do_not_reuse_old_proof(self):
        lines, members = _rectangle()
        geometry, bundle, context, admissions = _fixture(lines, (members,))
        first = bundle.raw[0]
        for changes in ({"role": "strut"}, {"usage": "strut"},
                        {"root_key": "corner_brace:OTHER"}):
            with self.subTest(changes=changes):
                changed = replace(bundle, raw=(replace(first, leaf=replace(first.leaf, **changes)),
                                               *bundle.raw[1:]))
                plan = _prove_corner_brace_body_units(geometry, changed, context,
                                                      admissions, TOLERANCES)
                self.assertFalse(plan.proved)
                self.assertTrue(plan.reasons)

    def test_a_matching_but_unproved_scope_decision_does_not_authorize_a_unit(self):
        lines, members = _rectangle()
        geometry, bundle, context, admissions = _fixture(lines, (members,))
        first = bundle.raw[0]
        raw = (replace(first, leaf=replace(first.leaf, role="strut")), *bundle.raw[1:])
        decision = _assess_corner_brace_scope(bundle.root_key, bundle.source_handles,
                                              tuple(row.leaf for row in raw), (context,))
        self.assertFalse(decision.proved)
        changed = replace(bundle, raw=raw, proof=decision)
        plan = _prove_corner_brace_body_units(geometry, changed, context,
                                              admissions, TOLERANCES)
        self.assertFalse(plan.proved)
        self.assertTrue(plan.reasons)

    def test_identical_geometry_in_different_actual_inserts_keeps_distinct_unit_keys(self):
        import ezdxf
        from dxf_import.elevation_context import ElevationContext
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow

        lines, members = _rectangle()
        document = ezdxf.new("R2010")
        document.layers.add("S-BEAM", color=3, lineweight=50)
        block = document.blocks.new("PAIR")
        for first, second in lines:
            block.add_line((*first, 0.0), (*second, 0.0), dxfattribs={"layer": "0"})
        inserts = tuple(document.modelspace().add_blockref("PAIR", (0.0, 0.0, 0.0),
                                                         dxfattribs={"layer": "S-BEAM"})
                        for _ in range(2))
        importer = DXFImporter("unused.dxf")
        importer._document = document
        importer._source_fingerprint = "F" * 64
        workflow = DXFReviewWorkflow(importer, importer.file_path)
        contexts = workflow._corner_brace_scope_context(
            {"S-BEAM": "corner_brace"}, ElevationContext(fresh=True), (), (),
        )
        groups = importer._geometry_groups("corner_brace", "S-BEAM", inserts, [], [],
                                            _scope_usages={"S-BEAM": "corner_brace"})
        self.assertEqual(2, len(groups))
        fixtures = tuple(_fixture(lines, (members,), group_context=(group, contexts))
                         for group in groups)
        plans = tuple(_prove(fixture) for fixture in fixtures)
        self.assertTrue(all(plan.proved for plan in plans))
        self.assertNotEqual(plans[0].root_key, plans[1].root_key)
        self.assertNotEqual(plans[0].units[0].key, plans[1].units[0].key)
        self.assertEqual(_unit_geometry(plans[0], fixtures[0][0]),
                         _unit_geometry(plans[1], fixtures[1][0]))
        self.assertTrue(set(fixtures[0][1].source_handles).isdisjoint(fixtures[1][1].source_handles))

    def test_gap_does_not_split_an_existing_admitted_body_or_fill_its_intervals(self):
        lines = (
            ((0.0, 0.0), (600.0, 0.0)), ((1000.0, 0.0), (1600.0, 0.0)),
            ((0.0, 300.0), (600.0, 300.0)), ((1000.0, 300.0), (1600.0, 300.0)),
            ((0.0, 0.0), (0.0, 300.0)), ((1600.0, 0.0), (1600.0, 300.0)),
        )
        _, members = _rectangle()
        fixture = _fixture(lines, (members,))
        geometry, bundle, _, admissions = fixture
        self.assertEqual(1, len(geometry.bodies))
        admission, = admissions
        self.assertTrue(admission.admitted)
        self.assertEqual((1200.0, 1200.0), admission.visible_lengths_mm)
        self.assertTrue(all(len(side) == 2 for side in admission.visible_intervals))
        plan = _prove(fixture)
        self.assertFalse(plan.proved)
        self.assertTrue(plan.reasons)
        self.assertEqual(6, len(bundle.supports))
        self.assertEqual((1200.0, 1200.0), admission.visible_lengths_mm)
        self.assertEqual(1, len(geometry.bodies))

    def test_one_sided_admission_keeps_original_qualification_without_unit_witness(self):
        lines, members = _rectangle()
        one_side = (lines[0], ((0.0, 300.0), (200.0, 300.0)), *lines[2:])
        fixture = _fixture(one_side, (members,))
        geometry, _, _, admissions = fixture
        admission, = admissions
        self.assertTrue(admission.admitted)
        self.assertGreater(admission.visible_lengths_mm[0], admission.visible_threshold_mm)
        self.assertLess(admission.visible_lengths_mm[1], admission.visible_threshold_mm)
        plan = _prove(fixture)
        self.assertFalse(plan.proved)
        self.assertTrue(plan.reasons)
        self.assertTrue(admission.admitted)
        self.assertEqual(1, len(geometry.bodies))

    def test_failed_independent_component_cannot_be_hidden_as_successful_unit_remainder(self):
        left, left_members = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, _ = _rectangle((3000.0, 0.0), degrees=-45.0, width=560.0)
        # This separate component has three finite Body hypotheses and no
        # relationship, so it lacks a proved single-body unit. It cannot be
        # annexed to the successful left principal family or called bodyless.
        middle = tuple(tuple(first[k] + (second[k] - first[k]) / 2.0 for k in (0, 1))
                       for first, second in zip(right[0], right[1]))
        fixture = _fixture((*left, *right, middle), (left_members,))
        geometry, _, _, admissions = fixture
        self.assertEqual(4, len(geometry.bodies))
        self.assertEqual(1, sum(row.admitted for row in admissions))
        self.assertEqual(3, sum(row.rejection_reasons == ("zero_finite_relationships",)
                                for row in admissions))
        plan = _prove(fixture)
        self.assertFalse(plan.proved)
        self.assertTrue(plan.reasons)
        self.assertEqual(4, len(geometry.bodies))
        self.assertEqual(1, sum(row.admitted for row in admissions))

    def test_independent_single_body_without_admission_is_not_erased(self):
        left, left_members = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, _ = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        fixture = _fixture((*left, *right), (left_members,))
        geometry, _, _, admissions = fixture
        self.assertEqual(1, sum(row.admitted for row in admissions))
        plan = _prove(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(2, len(plan.units))
        failed, = (row for row in admissions if not row.admitted)
        containing = [unit for unit in plan.units if failed.body_signature in unit.body_signatures]
        self.assertEqual(1, len(containing))
        self.assertTrue(containing[0].source_ids)
        self.assertEqual((), plan.unassigned_source_ids)
        self.assertEqual({body.signature for body in geometry.bodies},
                         {signature for unit in plan.units for signature in unit.body_signatures})
        self.assertEqual(("zero_finite_relationships",), failed.rejection_reasons)

    def test_permutation_reversal_and_covered_duplicates_preserve_unit_geometry(self):
        left, left_members = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, right_members = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        lines = (*left, *right)
        expected_fixture = _fixture(lines, (left_members, right_members))
        expected = _prove(expected_fixture)
        self.assertTrue(expected.proved, expected.reasons)
        # The covered line is exactly on a horizontal fixture to avoid treating
        # floating point construction as authority to merge near-collinear CAD.
        single, single_members = _rectangle()
        cases = (
            (tuple(reversed(lines)), (left_members, right_members), expected_fixture),
            (tuple(tuple(reversed(line)) for line in lines),
             (left_members, right_members), expected_fixture),
            ((*single, single[0], tuple(reversed(single[0])),
              ((100.0, 0.0), (300.0, 0.0))), (single_members,),
             _fixture(single, (single_members,))),
        )
        for changed_lines, members, reference_fixture in cases:
            with self.subTest(lines=changed_lines):
                reference_plan = _prove(reference_fixture)
                fixture = _fixture(changed_lines, members)
                plan = _prove(fixture)
                self.assertTrue(plan.proved, plan.reasons)
                self.assertEqual(_unit_geometry(reference_plan, reference_fixture[0]),
                                 _unit_geometry(plan, fixture[0]))
                self.assertEqual(len(reference_fixture[0].bodies), len(fixture[0].bodies))
                self.assertEqual(len(reference_fixture[1].supports), len(fixture[1].supports))
                self.assertEqual(set(range(len(fixture[1].raw))),
                                 {i for unit in plan.units for i in unit.raw_indices})

    def test_nested_reflection_scale_uses_world_supports_and_keeps_original_lineage(self):
        lines, members = _rectangle(width=280.0)
        original = _fixture(lines, (members,))
        nested = _fixture(lines, (members,), nested=True)
        expected = _prove(original)
        plan = _prove(nested)
        self.assertTrue(expected.proved, expected.reasons)
        self.assertTrue(plan.proved, plan.reasons)
        self.assertEqual(_unit_geometry(expected, original[0]),
                         _unit_geometry(plan, nested[0], nested=True))
        self.assertTrue(all(len(raw.leaf.instance_path) == 3 for raw in nested[1].raw))
        self.assertTrue(all(len(raw.leaf.transform) == 16 for raw in nested[1].raw))
        self.assertEqual(set(range(len(nested[1].raw))), set(plan.units[0].raw_indices))


if __name__ == "__main__":
    unittest.main()
