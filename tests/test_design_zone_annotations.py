import copy
from dataclasses import fields, replace
import itertools
import math
import random
import unittest
from unittest.mock import patch

from bracing_optimizer.presentation import design_zone_annotations as annotation_module

from bracing_optimizer.application.design_zone_annotation_projection import ZoneGeometryFact, project_zone_geometry
from bracing_optimizer.application.auxiliary_design_members import AuxiliaryDesignMember, AuxiliaryDesignMembers
from bracing_optimizer.application.engineering_constraints import AuxiliarySourceFact, EngineeringConstraintSources
from bracing_optimizer.domain.member_design import MemberAssignment
from bracing_optimizer.domain.support_design import SupportDesignSettings
from bracing_optimizer.presentation.design_zone_annotations import (
    angle_difference, annotation_fit_bounds, annotation_padding, axial_mean, build_zone_blocks, layout_zone_annotations,
)
from dxf_import.design_zone_annotation_projection import review_zone_geometry
from tests.zone_annotation_fixtures import equivalent_owners, fact


def geometric_blocks(blocks):
    return sorted((block.zone_id, tuple(sorted(tuple(sorted(member.points)) for member in block.members)),
                   round(block.representative_angle, 8)) for block in blocks)


class ZoneGeometryProjectionTests(unittest.TestCase):
    def test_corner_uses_stable_source_binding_and_rejects_stale_disabled_or_ambiguous_source(self):
        data, _, _ = equivalent_owners()
        data.auxiliary_design_members = AuxiliaryDesignMembers((
            AuxiliaryDesignMember('corner', 'corner_brace', 'visible-corner', 'corner_brace:handle'),))
        source = AuxiliarySourceFact('corner_brace:handle', 'corner_brace', None,
            ((0., 0.), (1000., 1000.)), kind='corner', member_id='corner')
        data.support_design_settings = replace(data.support_design_settings, assignments=(
            MemberAssignment('corner_brace', 'corner', 'A'),))
        data.engineering_constraint_sources = EngineeringConstraintSources(sources=(source,), format_version=2)
        self.assertEqual(project_zone_geometry(data)[0].member_key, ('corner_brace', 'corner'))
        for sources in ((replace(source, member_id='stale'),),
                        (replace(source, disabled_reason='missing_source'),), (source, source), ()):
            data.engineering_constraint_sources = EngineeringConstraintSources(sources=sources, format_version=2)
            self.assertFalse(project_zone_geometry(data))

    def test_role_is_part_of_identity_even_when_display_ids_match(self):
        data, _, _ = equivalent_owners()
        data.struts = [dict(StrutID='same', StartX=0, StartY=0, EndX=1000, EndY=0)]
        data.walers = [dict(WalerID='same', StartX=0, StartY=0, EndX=0, EndY=1000)]
        data.support_design_settings = replace(data.support_design_settings, assignments=(
            MemberAssignment('strut', 'same', 'A'), MemberAssignment('waler', 'same', 'B')))
        self.assertEqual({(f.member_key, f.zone_id) for f in project_zone_geometry(data)},
                         {(('strut','same'),'A'), (('waler','same'),'B')})

    def test_equivalent_owners_use_own_authority_without_mutation_or_source_id_guessing(self):
        data, result, settings = equivalent_owners()
        baseline = copy.deepcopy((data.__dict__, result.__dict__, settings))
        main = project_zone_geometry(data, owner_scope="same")
        review = review_zone_geometry(result, settings, owner_scope="same")
        self.assertEqual(geometric_blocks(build_zone_blocks(main)), geometric_blocks(build_zone_blocks(review)))
        self.assertEqual([b.zone_id for b in build_zone_blocks(main)], ["A", "A", "B"])
        self.assertEqual((data.__dict__, result.__dict__, settings), baseline)
        renamed = replace(settings, zones=(replace(settings.zones[0], name="北區"), settings.zones[1]))
        self.assertEqual(review_zone_geometry(result, renamed)[0].zone_name, "北區")
        self.assertEqual(project_zone_geometry(data)[0].zone_name, "A區")

    def test_legacy_v1_empty_unassigned_invalid_and_duplicate_geometry_are_omitted(self):
        data, result, settings = equivalent_owners()
        original = data.support_design_settings
        data.support_design_settings = None
        self.assertFalse(project_zone_geometry(data))
        data.support_design_settings = SupportDesignSettings()
        self.assertFalse(project_zone_geometry(data))
        self.assertFalse(review_zone_geometry(result, SupportDesignSettings()))
        data.support_design_settings = replace(original, assignments=())
        self.assertFalse(project_zone_geometry(data))
        data.support_design_settings = original
        data.struts[0]["StartX"] = float("nan")
        self.assertEqual(len(project_zone_geometry(data)), 5)
        data.struts.append(dict(data.struts[1]))
        self.assertEqual(len(project_zone_geometry(data)), 4)
        result.struts = (*result.struts, result.struts[0])
        self.assertEqual(len(review_zone_geometry(result, settings)), 5)

    def test_stale_source_same_display_id_does_not_inherit_assignment(self):
        _, result, settings = equivalent_owners()
        result.struts[0].source_handles = ("new-source",)
        self.assertEqual(len(review_zone_geometry(result, settings)), 5)

    def test_form_and_elevation_readiness_are_not_display_gates(self):
        data, result, settings = equivalent_owners()
        self.assertEqual(len(project_zone_geometry(data)), 6)
        self.assertTrue(all(m.elevation_mm is None for m in review_zone_geometry(result, settings)))
        visible = frozenset({("strut", "display-0")})
        facts = review_zone_geometry(result, settings, base_visible_keys=visible)
        self.assertEqual(sum(m.base_visible for m in facts), 1)
        self.assertEqual(len(facts), 6)
        self.assertNotIn("shared_group", {field.name for field in fields(ZoneGeometryFact)})


class ZoneWorldBlockTests(unittest.TestCase):
    def test_parallel_members_and_arbitrarily_large_blank_remain_one_block(self):
        for positions in ((0, 5000, 10000), (0, 5000, 60000, 65000)):
            members = tuple(fact(str(i), y) for i, y in enumerate(positions))
            blocks = build_zone_blocks(members)
            self.assertEqual(len(blocks), 1)
            self.assertEqual(len(blocks[0].members), len(members))
            waler = fact("long", 30000, 90, role="waler")
            self.assertEqual(geometric_blocks(build_zone_blocks((*members, waler))), geometric_blocks(blocks))

    def test_other_formal_zone_interrupts_even_when_hidden_or_a_different_role(self):
        for role in ("strut", "brace", "waler", "corner_brace"):
            members = (fact("a1", 0), fact("a2", 5000),
                       fact("b", 10000, zone="B", role=role, visible=False),
                       fact("a3", 15000), fact("a4", 20000))
            blocks = build_zone_blocks(members)
            self.assertEqual([len(b.members) for b in blocks if b.zone_id == "A"], [2, 2])
            self.assertFalse(next(b for b in blocks if b.zone_id == "B").visible_points())

    def test_direction_boundary_and_reversal(self):
        for angles, count in (((0, 45), 1), ((0, 46), 2), ((10, 170), 1), ((0, 90), 2)):
            members = tuple(fact(str(i), i * 5000, a) for i, a in enumerate(angles))
            self.assertEqual(len(build_zone_blocks(members)), count)
            reversed_members = tuple(replace(m, points=tuple(reversed(m.points))) for m in members)
            self.assertEqual(geometric_blocks(build_zone_blocks(members)), geometric_blocks(build_zone_blocks(reversed_members)))

    def test_chain_merge_is_forbidden_with_geometry_selected_partition(self):
        members = tuple(fact(str(i), i * 1000, a) for i, a in enumerate((0, 40, 80)))
        expected = geometric_blocks(build_zone_blocks(members))
        self.assertEqual(sorted(len(b.members) for b in build_zone_blocks(members)), [1, 2])
        for reordered in itertools.permutations(members):
            renamed = tuple(replace(m, member_key=(m.role, f"renamed-{10-i}")) for i, m in enumerate(reordered))
            self.assertEqual(geometric_blocks(build_zone_blocks(renamed)), expected)

    def test_group_axis_is_unweighted_axial_mean_and_not_minimum_id(self):
        for angles, expected in (((0, 20, 40), 20), ((170, 10), 0)):
            members = tuple(fact(str(10-i), i * 1000, a) for i, a in enumerate(angles))
            blocks = build_zone_blocks(members)
            self.assertEqual(len(blocks), 1)
            self.assertAlmostEqual(angle_difference(blocks[0].representative_angle, expected), 0)
        self.assertEqual(axial_mean((float("nan"), 20)), 20)

    def test_hidden_members_do_not_change_axis_or_membership(self):
        members = (fact("a", 0, 0), fact("b", 5000, 20), fact("c", 10000, 40))
        hidden = tuple(replace(m, base_visible=i == 0) for i, m in enumerate(members))
        self.assertEqual(geometric_blocks(build_zone_blocks(members)), geometric_blocks(build_zone_blocks(hidden)))
        self.assertEqual(len(build_zone_blocks(hidden)[0].visible_points()), 2)

    def test_owner_scopes_and_singletons_are_separate_and_invalid_member_cannot_break_other_zones(self):
        members = (fact("a"), replace(fact("b", zone="B"), owner_scope="elsewhere"),
                   replace(fact("bad"), points=((float("inf"), 0), (10, 1))))
        blocks = build_zone_blocks(members)
        self.assertEqual(len(blocks), 2)
        self.assertTrue(all(len(b.visible_points()) == 2 for b in blocks))

    def test_no_strut_fallback_combines_roles_by_geometry_only(self):
        members = tuple(fact(str(i), i * 60000, role=role) for i, role in enumerate(("waler", "brace", "corner_brace")))
        blocks = build_zone_blocks(members)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(len(blocks[0].members), 3)
        self.assertFalse(blocks[0].strut_group)


class ZoneScreenLayoutTests(unittest.TestCase):
    def layout(self, members, *, scale=.01, dpi=1., obstacles=(), drawable=(0., 0., 640., 480.)):
        return layout_zone_annotations(build_zone_blocks(members), transform=lambda p: (100 + p[0] * scale, 100 + p[1] * scale),
            drawable=drawable, measure_text=lambda text: (len(text) * 12.0 * dpi, 16.0 * dpi),
            text_obstacles=obstacles, dpi_scale=dpi)

    def test_horizontal_vertical_oblique_and_singleton_have_complete_text_and_finite_markers(self):
        for angle in (0, 45, 90):
            for members in ((fact("single", angle=angle),), (fact("a", angle=angle), fact("b", 6000, angle))):
                layout, = self.layout(members)
                self.assertEqual(layout.text, "A區")
                self.assertGreaterEqual(len(layout.segments), 2)
                self.assertTrue(all(math.isfinite(value) for segment in layout.segments for p in segment for value in p))
                self.assertTrue(-90 < layout.angle <= 90)

    def test_text_metrics_and_dpi_do_not_depend_on_world_zoom_or_partition(self):
        members = (fact("a"), fact("b", 6000))
        small, = self.layout(members, scale=.005)
        big, = self.layout(members, scale=.02)
        self.assertEqual(small.text_bounds[2] - small.text_bounds[0], big.text_bounds[2] - big.text_bounds[0])
        larger, = self.layout(members, dpi=1.5)
        self.assertAlmostEqual(larger.text_bounds[2] - larger.text_bounds[0], 1.5 * (small.text_bounds[2] - small.text_bounds[0]))
        self.assertEqual(small.block_key, big.block_key)

    def test_obstacle_is_avoided_deterministically_when_space_exists(self):
        members = (fact("a"), fact("b", 6000))
        first, = self.layout(members)
        obstacle = tuple(value + offset for value, offset in zip(first.text_bounds, (-5, -5, 5, 5)))
        second, = self.layout(members, obstacles=(obstacle,))
        self.assertNotEqual(second.text_center, first.text_center)
        self.assertEqual((second,), self.layout(reversed(members), obstacles=(obstacle,)))

    def test_single_strut_range_uses_its_own_axis_at_every_zoom(self):
        for zoom in (.001, .1):
            layout, = self.layout((fact('single'),), scale=zoom)
            self.assertAlmostEqual(layout.angle, 0)

    def test_dense_small_view_keeps_every_complete_zone_name(self):
        members = tuple(replace(fact(str(i), i * 1000, zone=str(i)), zone_name="很長的中文分區名稱" + str(i)) for i in range(10))
        layouts = self.layout(members, drawable=(0, 0, 200, 100), obstacles=((0, 0, 200, 100),))
        self.assertEqual({layout.text for layout in layouts}, {m.zone_name for m in members})
        self.assertTrue(any(annotation_padding(layouts, (0, 0, 200, 100))))

    def test_screen_transform_y_reversal_preserves_world_membership_and_readable_angle(self):
        members = (fact("a", angle=20), fact("b", 6000, 20))
        blocks = build_zone_blocks(members)
        transformed = layout_zone_annotations(blocks, transform=lambda p: (100 + p[0]*.01, 400-p[1]*.01),
            drawable=(0, 0, 640, 480), measure_text=lambda _: (30, 16))
        self.assertEqual(transformed[0].block_key, blocks[0].key)
        self.assertAlmostEqual(transformed[0].angle, 70)

    def test_no_visible_members_create_no_annotation_but_leave_blocks_intact(self):
        members = (fact("a", visible=False), fact("b", 6000, visible=False))
        self.assertEqual(len(build_zone_blocks(members)), 1)
        self.assertFalse(self.layout(members))

    def test_bounded_fit_starts_from_geometry_and_preserve_view_is_separate(self):
        members = (fact("a"), fact("b", 6000))
        drawable = (100., 100., 300., 160.)
        layouts = self.layout(members, drawable=drawable)
        base = (0., 0., 20000., 6000.)
        first = annotation_fit_bounds(base, drawable, layouts)
        self.assertEqual(first, annotation_fit_bounds(base, drawable, layouts))
        self.assertTrue(first[0] <= base[0] and first[2] >= base[2])
        self.assertEqual(annotation_fit_bounds(base, drawable, ()), base)
        self.assertTrue(all(math.isfinite(v) for v in first))


class ObstacleIndexRegressionTests(unittest.TestCase):
    class LinearObstacles:
        """Original scoring oracle, including obstacle order and duplicates."""

        def __init__(self, rectangles):
            self.rectangles = list(rectangles)

        def append(self, rectangle):
            self.rectangles.append(rectangle)

        def overlap_area(self, rectangle):
            return sum(annotation_module._overlap(rectangle, other) for other in self.rectangles)

    def rectangles(self):
        rng = random.Random(20261110)
        rectangles = []
        for _ in range(600):
            x, y = rng.uniform(-1000, 1000), rng.uniform(-1000, 1000)
            rectangles.append((x, y, x + rng.uniform(0, 250), y + rng.uniform(0, 250)))
        return rectangles + rectangles[::13] + [(0, 0, 0, 200), (-2000, -2000, 2000, 2000)]

    def test_overlap_scores_equal_linear_oracle_including_appended_obstacles(self):
        rectangles = self.rectangles()
        index = annotation_module._ObstacleIndex(iter(rectangles))
        oracle = self.LinearObstacles(rectangles)
        queries = [*rectangles[::7], (-5000, -5000, -3000, -3000), (0, 0, 0, 0)]
        for query in queries:
            self.assertEqual(index.overlap_area(query), oracle.overlap_area(query))
        for rectangle in ((0, 0, 600, 100), rectangles[0], rectangles[0]):
            index.append(rectangle)
            oracle.append(rectangle)
        for query in queries:
            self.assertEqual(index.overlap_area(query), oracle.overlap_area(query))

    def test_distant_obstacles_are_pruned_before_overlap_scoring(self):
        rectangles = [(1000 + i, 1000, 1001 + i, 1001) for i in range(4096)]
        local = (0., 0., 2., 2.)
        index = annotation_module._ObstacleIndex([*rectangles, local, local])
        with patch.object(annotation_module, '_overlap', wraps=annotation_module._overlap) as overlap:
            self.assertEqual(index.overlap_area((0., 0., 1., 1.)), 2.)
            self.assertEqual(overlap.call_count, 2)
        self.assertEqual(annotation_module._ObstacleIndex(()).overlap_area(local), 0.)

    def test_complete_layout_equals_original_scoring_for_dense_obstacles_and_views(self):
        members = tuple(fact(str(i), i * 3000, angle=20 if i % 2 else 40, zone=str(i % 3))
                        for i in range(12))
        blocks = build_zone_blocks(members)
        obstacles = self.rectangles()
        for scale, dpi, flip in ((.005, 1., 1), (.02, 1.5, -1), (.001, 2., -1)):
            options = dict(transform=lambda p: (100 + p[0] * scale, 200 + flip * p[1] * scale),
                drawable=(0., 0., 640., 480.), measure_text=lambda text: (len(text) * 12. * dpi, 16. * dpi),
                text_obstacles=obstacles[::3], geometry_obstacles=obstacles, dpi_scale=dpi)
            actual = layout_zone_annotations(blocks, **options)
            with patch.object(annotation_module, '_ObstacleIndex', self.LinearObstacles):
                expected = layout_zone_annotations(blocks, **options)
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
