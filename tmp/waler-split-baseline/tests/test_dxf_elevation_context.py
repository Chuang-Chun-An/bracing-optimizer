from types import SimpleNamespace
import unittest

from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _Candidate, _GeometryGroup, _Primitive, _deduplicate_candidates


def member(*handles):
    return SimpleNamespace(handles=set(handles))


def record(identity, value, status="active"):
    return ElevationRecord(identity, "waler", identity, "primary_support", value, status)


class ElevationContextTests(unittest.TestCase):
    def test_a_moved_constituent_cannot_borrow_its_unchanged_owners_group(self):
        context = ElevationContext((record('waler:A', 0),), source_bindings=(('waler:B', 'waler:A'),))
        projected = context.validate_source_groups({'A': 'primary_support', 'B': 'secondary_waler'})
        self.assertEqual(projected.reading('waler', member('A')).value_mm, 0)
        self.assertTrue(projected.reading('waler', member('B')).requires_review)
        self.assertFalse(projected.compatible('waler', member('A'), 'waler', member('B')))
    def test_unknown_outline_is_one_subject_and_not_four_rail_members(self):
        points = ((0., 0.), (10000., 0.), (10000., 350.), (0., 350.))
        def outline(prefix):
            return [_GeometryGroup('waler:' + key, 'waler', 'WALE',
                                   [_Primitive([start, end], False, 'LINE', key)], {key}, {'LINE'}, [], key, 'LINE')
                    for key, start, end in ((prefix + str(index), start, end)
                                            for index, (start, end) in enumerate(zip(points, (*points[1:], points[0]))))]
        first, second = outline('A'), outline('B')
        merged, = DXFImporter._merge_related_line_groups(first, GeometryTolerances(), elevation_context=ElevationContext())
        self.assertEqual(merged.handles, set().union(*(group.handles for group in first)))
        self.assertFalse(merged.elevation_assembly_unresolved)
        ambiguous, = DXFImporter._merge_related_line_groups(first + second, GeometryTolerances(), elevation_context=ElevationContext())
        self.assertTrue(ambiguous.elevation_assembly_unresolved)
        first_key = 'waler:' + '|'.join(sorted(merged.handles))
        second_key = 'waler:' + '|'.join(sorted(set().union(*(group.handles for group in second))))
        bindings = tuple(('waler:' + next(iter(group.handles)), owner)
                         for groups, owner in ((first, first_key), (second, second_key)) for group in groups)
        context = ElevationContext((record(first_key, 0), record(second_key, 0)),
                                    preserved_subjects=frozenset((first_key, second_key)), source_bindings=bindings)
        self.assertEqual(len(DXFImporter._merge_related_line_groups(first + second, GeometryTolerances(), elevation_context=context)), 2)
    def test_early_line_merge_requires_same_plane_or_same_complete_saved_assembly(self):
        groups = [_GeometryGroup("waler:" + key, "waler", "WALE",
                                 [_Primitive(list(points), False, "LINE", key)], {key}, {"LINE"}, [], key, "LINE")
                  for key, points in (("A", ((0., 0.), (1000., 0.))),
                                      ("B", ((1000., 0.), (2000., 0.))))]
        tolerances = GeometryTolerances()
        different = ElevationContext((record("waler:A", 0), record("waler:B", 1)))
        self.assertEqual(len(DXFImporter._merge_related_line_groups(groups, tolerances, elevation_context=different)), 2)
        self.assertEqual(len(DXFImporter._merge_related_line_groups(groups, tolerances, elevation_context=ElevationContext())), 2)
        assembly = ElevationContext((record("waler:A|B", -1000),))
        merged, = DXFImporter._merge_related_line_groups(groups, tolerances, elevation_context=assembly)
        self.assertEqual(assembly.reading("waler", merged).value_mm, -1000)

    def test_final_dedup_checks_plane_before_merging_handles(self):
        def candidate(handle):
            return _Candidate((0., 0.), (1000., 0.), "existing_centerline", False, 0., 1.,
                              "WALE", {handle}, {"LINE"}, [], {"waler:" + handle}, [])
        for context, count in ((ElevationContext(fresh=True), 1),
                               (ElevationContext((record("waler:A", 0), record("waler:B", 1))), 2),
                               (ElevationContext(), 2)):
            with self.subTest(context=context):
                kept, _ = _deduplicate_candidates([candidate("A"), candidate("B")], "waler", GeometryTolerances(), context)
                self.assertEqual(len(kept), count)

    def test_exact_complete_sources_do_not_inherit_assembly_values(self):
        context = ElevationContext((record("waler:A|B", -3500),))
        self.assertEqual(context.reading("waler", member("B", "a")).value_mm, -3500)
        self.assertIsNone(context.reading("waler", member("A")).value_mm)
        self.assertEqual(context.assembly_owner("waler", {"A"}), "waler:A|B")
        self.assertIsNone(context.assembly_owner("waler", {"OTHER"}))

    def test_fresh_and_restored_missing_are_distinct_and_review_never_effective(self):
        first, second = member("A"), member("B")
        self.assertTrue(ElevationContext(fresh=True).compatible("waler", first, "waler", second))
        self.assertFalse(ElevationContext().compatible("waler", first, "waler", second))
        context = ElevationContext((record("waler:A", 0, "requires_review"), record("waler:B", 0)), fresh=True)
        self.assertFalse(context.compatible("waler", first, "waler", second))
        self.assertTrue(context.compatible("column", first, "waler", second))

    def test_previous_independent_members_survive_when_elevations_become_equal(self):
        first, second = member("A"), member("B")
        records = (record("waler:A", 0), record("waler:B", 0))
        self.assertTrue(ElevationContext(records).can_consolidate("waler", first, second))
        preserved = ElevationContext(records, preserved_subjects=frozenset(("waler:A", "waler:B")))
        self.assertFalse(preserved.can_consolidate("waler", first, second))
        self.assertTrue(preserved.compatible("waler", first, "waler", second))
