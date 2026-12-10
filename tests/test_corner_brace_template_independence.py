"""Complete source-region proofs, independent of local engineering success."""
from dataclasses import FrozenInstanceError, replace
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_template_independence as independent
from dxf_import.corner_brace_block_body_templates import _CornerBraceTemplateMiss
import dxf_import.corner_brace_recognition as core
from tests.test_corner_brace_body_group_selection import _fixture, _prove, _rectangle, TOLERANCES


class TemplateIndependenceTests(unittest.TestCase):
    def fixture(self, *, orphan=False):
        left, left_roles = _rectangle((-4000., 0.), degrees=45., width=280.)
        right, right_roles = _rectangle((3000., 0.), degrees=-45., width=280.)
        remainder = (((0., 0.), (0., 200.)),) if orphan else ()
        fixture = _fixture((*left, *right, *remainder), (left_roles, right_roles))
        geometry, bundle, _, _ = fixture
        plan = _prove(fixture)
        self.assertTrue(plan.proved, plan.reasons)
        return geometry, bundle, plan

    def test_complete_independent_regions_keep_all_dependencies_and_orphan(self):
        geometry, bundle, plan = self.fixture(orphan=True)
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        self.assertEqual(2, len(certificate.unit_leaves))
        self.assertEqual(1, len(certificate.orphan_leaves))
        self.assertEqual({body.signature for body in geometry.bodies},
                         {signature for signature, _ in certificate.body_memberships})
        self.assertEqual(len(geometry.sources), len(certificate.source_memberships))
        own = independent._bind_template_independence(certificate, bundle, plan,
            geometry.sources, geometry.bodies, TOLERANCES)
        self.assertEqual(2, len(own.body_memberships))
        self.assertEqual(2, len(own.cut_memberships))
        with self.assertRaises(FrozenInstanceError):
            certificate.unit_leaves = ()
        self.assertFalse(hasattr(certificate, 'assessment'))
        self.assertFalse(hasattr(certificate, 'authority'))

    def test_unit_order_is_matched_by_full_leaf_identity(self):
        geometry, bundle, plan = self.fixture()
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        reversed_plan = replace(plan, units=tuple(reversed(plan.units)))
        own = independent._bind_template_independence(certificate, bundle, reversed_plan,
            geometry.sources, geometry.bodies, TOLERANCES)
        self.assertEqual(tuple(unit.key for unit in plan.units), own.unit_keys)

    def test_single_body_all_raw_has_no_cross_unit_ownership_claim(self):
        lines, members = _rectangle()
        fixture = _fixture(lines, (members,))
        geometry, bundle, _, _ = fixture
        certificate = independent._prove_template_independence(geometry, bundle, _prove(fixture), TOLERANCES)
        self.assertEqual(1, len(certificate.unit_leaves))
        self.assertEqual((), certificate.orphan_leaves)
        self.assertFalse(hasattr(certificate, 'winner'))

    def test_intersecting_or_shared_sources_have_no_independence_certificate(self):
        left, left_roles = _rectangle()
        right, right_roles = _rectangle((800., -800.), degrees=90.)
        fixture = _fixture((*left, *right), (left_roles, right_roles))
        geometry, bundle, _, _ = fixture
        plan = _prove(fixture)
        with self.assertRaises(_CornerBraceTemplateMiss):
            independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)

    def test_actual_finite_junction_veto_overrides_hull_separation(self):
        geometry, bundle, plan = self.fixture()
        with patch.object(independent.finite, 'finite_junctions', return_value=((0., 0.),)):
            with self.assertRaisesRegex(_CornerBraceTemplateMiss, 'actual_cross_region_finite_junction'):
                independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)

    def test_missing_raw_and_foreign_carrier_are_not_silently_accepted(self):
        geometry, bundle, plan = self.fixture()
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        missing = replace(plan, units=(replace(plan.units[0], raw_indices=()), *plan.units[1:]))
        with self.assertRaises(_CornerBraceTemplateMiss):
            independent._bind_template_independence(certificate, bundle, missing,
                geometry.sources, geometry.bodies, TOLERANCES)
        foreign = (replace(geometry.sources[0], line=((0., 0.), (1., 1.))), *geometry.sources[1:])
        with self.assertRaises(AssertionError):
            independent._bind_template_independence(certificate, bundle, plan,
                foreign, geometry.bodies, TOLERANCES)

    def test_policy_drift_is_correctness_failure_not_normal_miss(self):
        geometry, bundle, plan = self.fixture()
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        with patch.object(independent.finite, 'SOURCE_PRECISION_MM', 2e-6):
            with self.assertRaisesRegex(AssertionError, 'stale'):
                independent._bind_template_independence(certificate, bundle, plan,
                    geometry.sources, geometry.bodies, TOLERANCES)

    def test_target_binding_never_builds_graph_or_calls_ownership(self):
        import dxf_import.corner_brace_end_plate_ownership as ownership
        geometry, bundle, plan = self.fixture(orphan=True)
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        with patch.object(independent.finite, 'build_finite_source_graph', side_effect=AssertionError('graph')), \
             patch.object(ownership, 'classify_corner_brace_end_plates', side_effect=AssertionError('ownership')), \
             patch.object(ownership, 'anchor_end_plate_outlines', side_effect=AssertionError('outline')):
            independent._bind_template_independence(certificate, bundle, plan,
                geometry.sources, geometry.bodies, TOLERANCES)

    def test_real_plates_all_active_subsets_have_identical_local_dependencies(self):
        from dxf_import.corner_brace_end_plate_ownership import classify_corner_brace_end_plates
        plate = (
            ((0., 0.), (1600., 0.)), ((0., 300.), (1600., 300.)),
            ((0., 0.), (0., 300.)), ((1600., 0.), (1600., 300.)),
            ((-100., 0.), (0., 0.)), ((-100., 300.), (0., 300.)),
            ((-100., 0.), (-100., 300.)),
        )

        def placement(point, index):
            return (-4000. + point[0], point[1]) if index == 0 else (3000. - point[1], 2000. + point[0])

        lines = tuple(tuple(placement(p, index) for p in line) for index in (0, 1) for line in plate)
        members = tuple(tuple(tuple(placement(p, index) for p in line) for line in (
            ((-200., -1000.), (-200., 1300.)), ((1800., -1000.), (1800., 1300.))))
            for index in (0, 1))
        fixture = _fixture(lines, members)
        geometry, bundle, _, _ = fixture
        plan = _prove(fixture)
        certificate = independent._prove_template_independence(geometry, bundle, plan, TOLERANCES)
        self.assertEqual(2, len(certificate.unit_leaves))
        membership = dict(certificate.source_memberships)
        body_unit = {signature: regions[0] for signature, regions in certificate.body_memberships}
        all_signatures = tuple(body.signature for body in geometry.bodies)
        outline_seen = False
        for subset in ((), all_signatures[:1], all_signatures[1:], all_signatures):
            with self.subTest(active=subset):
                current = replace(geometry, bodies=tuple(body for body in geometry.bodies if body.signature in subset))
                full = core._canonical_finite_ownership(current, bundle.supports, TOLERANCES,
                    bundle=bundle, active_signatures=subset)
                for index in range(2):
                    local_bodies = tuple(body for body in full.bodies if body_unit[body.signature] == index)
                    local_sources = tuple(source for source, piece in zip(full.sources, full.pieces)
                        if membership[geometry.sources[piece.support_index].id] == index)
                    local = classify_corner_brace_end_plates(geometry.root_key,
                        geometry.source_handles, local_sources, local_bodies)
                    signatures = {body.signature for body in local_bodies}
                    expected_outlines = tuple(outline for outline in full.assessment.outlines
                        if outline.host_signature in signatures)
                    self.assertEqual(expected_outlines, local.outlines)
                    self.assertEqual(tuple(row for row in full.assessment.body_support
                        if row.body_signature in signatures), local.body_support)
                    self.assertEqual(tuple(body for body in full.assessment.retained_bodies
                        if body.signature in signatures), local.retained_bodies)
                    expected = tuple((row.body_signatures, row.status, row.reasons)
                        for row in full.assessment.components if set(row.body_signatures) <= signatures)
                    self.assertEqual(expected, tuple((row.body_signatures, row.status, row.reasons)
                        for row in local.components))
                    outline_seen = outline_seen or bool(local.outlines)
        self.assertTrue(outline_seen, 'Control must exercise actual anchored plate evidence')


if __name__ == '__main__':
    unittest.main()
