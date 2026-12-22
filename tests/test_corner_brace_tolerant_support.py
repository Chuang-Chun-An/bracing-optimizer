"""Unconnected tolerant finite-support contracts; no formal route permission."""
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction as F
import gc
from itertools import permutations
import math
import unittest
from unittest.mock import patch
import weakref

from dxf_import.corner_brace_visible_support import (
    _RawFragment, _match_finite_support, _project_tolerant_supports,
    _supports_for_lines,
)
from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_source_rows, _corner_brace_visible_support_from_group
from tests.test_corner_brace_visible_support_geometry import scoped_group


CANDIDATES = tuple(F(v) for v in ('1e-11', '5e-11', '1e-10', '5e-10', '1e-9'))
EPS = F('1e-10')


def sources(lines, *, nested=False):
    group, contexts = scoped_group(lines, nested=nested)
    if not nested:
        # Preserve the supplied WCS bits, including signed zero, at the same
        # post-import boundary used by the existing exact provenance tests.
        for primitive, line in zip(group.primitives, lines):
            primitive.points = list(line)
    raw = tuple(_RawFragment(source.id, source.source_handle, original,
                             primitive.entity_type, (pi, si), primitive.scope_evidence)
                for source, pi, si, primitive, original in _corner_brace_source_rows(group))
    return group, contexts, raw


def projection(lines, epsilon=EPS):
    _, contexts, raw = sources(lines)
    result, reasons = _project_tolerant_supports(raw, contexts, operation_key='test-operation', epsilon_mm=epsilon)
    if reasons:
        raise AssertionError(reasons)
    return result


def match(member, representative, epsilon=EPS):
    return _match_finite_support(_supports_for_lines((member,))[0],
                                 _supports_for_lines((representative,))[0], epsilon_mm=epsilon)


def exact_offset_fixture(epsilon, factor):
    """Binary64 endpoints with rational perpendicular distance factor*epsilon.

    (3+4i)^n gives a coprime integral direction of exact length 5^n.
    Bezout translation divided by 2^k has distance 1/(2^k*5^n).
    This exercises exact equality without rounding epsilon to binary64.
    """
    denominator = epsilon.denominator
    k = n = 0
    while denominator % 2 == 0:
        denominator //= 2
        k += 1
    while denominator % 5 == 0:
        denominator //= 5
        n += 1
    assert denominator == 1 and epsilon.numerator == 1
    a, b = 1, 0
    for _ in range(n):
        a, b = 3*a-4*b, 4*a+3*b
    py = pow(a, -1, abs(b))
    px = (a*py-1)//b
    shift = (F(px, 2**k)*factor, F(py, 2**k)*factor)
    representative = ((0., 0.), (float(100*a), float(100*b)))
    member = tuple((float(j*a+shift[0]), float(j*b+shift[1])) for j in (20, 80))
    # Assert the fixture itself, independently of the production predicate.
    w = tuple(F(v)-20*d for v, d in zip(member[0], (a, b)))
    distance_squared = (a*w[1]-b*w[0])**2/F(a*a+b*b)
    assert distance_squared == (epsilon*factor)**2
    return member, representative


class TolerantFiniteBoundaryTests(unittest.TestCase):
    def test_five_exact_decimal_thresholds_below_equal_above_and_reverse(self):
        for epsilon in CANDIDATES:
            for factor, accepted in ((F(1, 2), True), (F(1), True), (F(3, 2), False)):
                member, representative = exact_offset_fixture(epsilon, factor)
                for reverse in (False, True):
                    with self.subTest(epsilon=epsilon, factor=factor, reverse=reverse):
                        current = member[::-1] if reverse else member
                        measured = match(current, representative, epsilon)
                        self.assertEqual((epsilon*factor)**2, measured.perpendicular_squared)
                        self.assertEqual(accepted, measured.admissible)
                        view = projection((representative, current), epsilon)
                        self.assertEqual(1 if accepted else 2, len(view.supports))

    def test_binary64_nextafter_threshold_does_not_round_policy_up(self):
        representative = ((0., 0.), (600., 0.))
        for epsilon in CANDIDATES:
            for offset in (math.nextafter(float(epsilon), 0.), float(epsilon), math.nextafter(float(epsilon), math.inf)):
                with self.subTest(epsilon=epsilon, offset=offset):
                    measured = match(((100., offset), (500., offset)), representative, epsilon)
                    self.assertEqual(F(offset) <= epsilon, measured.admissible)

    def test_endpoint_tail_boundary_and_no_representative_extension(self):
        representative = ((0., 0.), (600., 0.))
        for epsilon in CANDIDATES:
            for excess in (float(epsilon)/2, float(epsilon), float(epsilon)*2):
                member = ((-excess, 0.), (500., 0.))
                with self.subTest(epsilon=epsilon, excess=excess):
                    measured = match(member, representative, epsilon)
                    self.assertEqual(F(excess)**2, measured.tail_squared)
                    self.assertEqual(F(excess) <= epsilon, measured.admissible)
                    self.assertEqual(0, measured.gap_squared)

    def test_any_positive_gap_including_subnormal_is_rejected(self):
        representative = ((-600., 0.), (0., 0.))
        for gap in (math.nextafter(0., math.inf), math.ulp(1.), 1e-11, 1e-10, 1e-9, 0.5):
            with self.subTest(gap=gap):
                measured = match(((gap, 0.), (300., 0.)), representative)
                self.assertGreater(measured.gap_squared, 0)
                self.assertFalse(measured.admissible)
                view = projection((representative, ((gap, 0.), (300., 0.))))
                self.assertEqual(2, len(view.supports))

    def test_endpoint_nearness_crossing_and_true_parallel_offset_reject(self):
        representative = ((0., 0.), (600., 0.))
        for member in (((600., 0.), (600., 100.)), ((100., -50.), (100., 50.)),
                       ((100., 12.), (500., 12.)), ((500., 1e-11), (1000., 1e-11))):
            with self.subTest(member=member):
                self.assertFalse(match(member, representative).admissible)

    def test_direction_drift_checked_beyond_endpoint_distance(self):
        representative = ((0., 0.), (600., 0.))
        # Each endpoint is within epsilon, but the total direction drift is 1.5 epsilon.
        offset = 0.75*float(EPS)
        measured = match(((100., -offset), (500., offset)), representative)
        self.assertLess(measured.finite_distance_squared, EPS**2)
        self.assertGreater(measured.direction_drift_squared, EPS**2)
        self.assertFalse(measured.admissible)

    def test_invalid_tolerance_and_degenerate_input_are_not_silently_accepted(self):
        support, = _supports_for_lines((((0., 0.), (600., 0.)),))
        for value in (0., 1e-10, F(0), F(-1)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _match_finite_support(support, support, epsilon_mm=value)
        for line in (((0., 0.), (0., 0.)), ((math.nan, 0.), (600., 0.)), ((math.inf, 0.), (600., 0.))):
            _, contexts, raw = sources((((0., 0.), (600., 0.)),))
            raw = (replace(raw[0], line=line),)
            view, reasons = _project_tolerant_supports(raw, contexts, operation_key='operation', epsilon_mm=EPS)
            self.assertIsNone(view)
            self.assertEqual(('unsupported_finite_input',), reasons)


class TolerantRepresentativeTests(unittest.TestCase):
    def test_exact_duplicate_partial_overlap_and_adjacent_keep_original_union(self):
        lines = (((0., 0.), (600., 0.)), ((600., 0.), (0., 0.)),
                 ((100., 0.), (300., 0.)), ((500., 0.), (800., 0.)), ((800., 0.), (900., 0.)))
        view = projection(lines)
        self.assertEqual((((0., 0.), (900., 0.)),), tuple(s.line for s in view.supports))
        self.assertEqual(view.exact_supports, view.supports)
        self.assertEqual(5, len(view.raw_projections))
        self.assertEqual(lines, tuple(f.line for f in view.raw))

    def test_no_transitive_chain_for_any_permutation_or_direction(self):
        lines = tuple(((0., offset), (600., offset)) for offset in (0., 0.75e-10, 1.5e-10))
        expected = None
        for order in permutations(lines):
            for reverse in (False, True):
                current = tuple(line[::-1] if reverse else line for line in order)
                view = projection(current)
                shape = tuple((view.exact_supports[a.support_index].geometry_key,
                               view.exact_supports[a.representative_index].geometry_key) for a in view.direct_aliases)
                if expected is None:
                    expected = shape
                self.assertEqual(expected, shape)
                self.assertEqual(2, len(view.supports))
                self.assertTrue(all(a.match.admissible for a in view.direct_aliases))

    def test_multiple_direct_containers_recorded_without_handle_or_style_winner(self):
        lines = (((0., 0.), (600., 0.)), ((0., 1.5e-10), (600., 1.5e-10)),
                 ((100., 0.75e-10), (500., 0.75e-10)))
        view = projection(lines)
        alternatives = [a for a in view.direct_aliases if len(a.eligible_representatives) == 2]
        self.assertEqual(1, len(alternatives))
        self.assertEqual(((0., 0.), (600., 0.)), view.exact_supports[alternatives[0].representative_index].line)

    def test_existing_container_does_not_erase_member_gap_or_extend_authority(self):
        lines = (((0., 0.), (1000., 0.)), ((0., 5e-11), (400., 5e-11)),
                 ((600., 5e-11), (1000., 5e-11)))
        view = projection(lines)
        self.assertEqual(1, len(view.supports))
        rep, = view.representative_indices
        members = view.original_members(rep)
        self.assertEqual(set(lines), {s.line for s in members})
        self.assertEqual(3, len(view.raw_projections))
        measured = match(lines[1], lines[2])
        self.assertGreater(measured.gap_squared, 0)
        self.assertFalse(measured.admissible)
        # The representative's own atoms are NOT rewritten to grant source 1/2
        # any authority in the original 400..600 gap.
        self.assertEqual((0,), view.supports[0].covered_by(F(450), F(550)))
        self.assertEqual(lines, tuple(f.line for f in view.raw))

    def test_raw_bits_order_lineage_and_styles_preserved_without_extra_geometry(self):
        lines = (((600., -0.), (0., 0.)), ((100., 5e-11), (500., 5e-11)))
        _, contexts, raw = sources(lines)
        first = raw[1]
        style = dict(first.leaf.style)
        style.update(linetype='ANY_RESOLVED_PATTERN', pattern='(1.0, 2.0)')
        raw = (raw[0], replace(first, leaf=replace(first.leaf, style=tuple(sorted(style.items())))))
        before = tuple((f.id, f.binary64, f.leaf, f.order) for f in raw)
        view, reasons = _project_tolerant_supports(raw, contexts, operation_key='operation', epsilon_mm=EPS)
        self.assertEqual((), reasons)
        self.assertEqual(1, len(view.supports))
        self.assertEqual(before, tuple((f.id, f.binary64, f.leaf, f.order) for f in view.raw))
        self.assertEqual('8000000000000000', view.raw[0].binary64[0][1])
        self.assertFalse(view.original_decision.proved)
        self.assertIn('style_unresolved', view.original_decision.reasons)
        self.assertIn('distinct_scope_partitions', view.original_decision.reasons)

    def test_duplicate_support_contributes_only_original_canonical_geometry(self):
        base = (((0., 0.), (600., 0.)), ((0., 300.), (600., 300.)))
        view = projection((*base, ((100., 5e-11), (500., 5e-11))))
        before = _build_canonical_geometry('corner_brace:SYN', ('SYN',), _supports_for_lines(base), GeometryTolerances())
        after = _build_canonical_geometry('corner_brace:SYN', ('SYN',), view.supports, GeometryTolerances())
        self.assertEqual(before, after)
        self.assertEqual(1, len(after.bodies))


class TolerantProjectionScopeTests(unittest.TestCase):
    def test_scope_context_missing_protected_pending_excluded_unknown_fail_closed(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        context, = contexts
        cases = [None, (), (replace(context, authority='protected'),), (replace(context, authority='unknown'),),
                 (replace(context, activity='pending'),),
                 (replace(context, target_owners=('pending-input',)),),
                 (replace(context, protected_references=(('manual', 'record'),)),),
                 (replace(context, elevation_owner=None),), (replace(context, elevation_status='pending'),),
                 (replace(context, activity_owner=None),), (replace(context, proofs=()),),
                 (context, replace(context, elevation_owner='other-owner'))]
        for current in cases:
            with self.subTest(contexts=current):
                view, reasons = _project_tolerant_supports(raw, current, operation_key='operation', epsilon_mm=EPS)
                self.assertIsNone(view)
                self.assertTrue(reasons)
        view, reasons = _project_tolerant_supports(raw, contexts, operation_key='', epsilon_mm=EPS)
        self.assertIsNone(view)
        self.assertTrue(reasons)

    def test_known_excluded_scope_is_geometry_only_and_does_not_become_active(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        excluded = replace(contexts[0], activity='excluded')
        view, reasons = _project_tolerant_supports(raw, (excluded,), operation_key='operation', epsilon_mm=EPS)
        self.assertIsNotNone(view)
        self.assertEqual((), reasons)
        self.assertEqual(excluded, view.context)
        self.assertFalse(view.original_decision.proved)
        self.assertIn('excluded_source_owner', view.original_decision.adoption_reasons)
        self.assertEqual('excluded', view.context.activity)

    def test_different_root_role_usage_layer_elevation_and_visibility_reject_whole_input(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        for field, value in (('root_key', 'corner_brace:OTHER'), ('role', 'beam'), ('usage', 'beam'),
                             ('effective_layer', 'OTHER'), ('world_z', (10., 10.)), ('visible', False),
                             ('transform', ()), ('instance_path', ())):
            with self.subTest(field=field):
                changed = (raw[0], replace(raw[1], leaf=replace(raw[1].leaf, **{field: value})))
                view, reasons = _project_tolerant_supports(changed, contexts, operation_key='operation', epsilon_mm=EPS)
                self.assertIsNone(view)
                self.assertTrue(reasons)

    def test_unresolved_style_cannot_be_cleared_by_geometry(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        for field, value in (('linetype', 'BYLAYER'), ('linetype', ''), ('pattern', 'unknown'),
                             ('pattern', '(float("nan"),)'), ('lineweight', math.nan), ('linetype_scale', 0.)):
            style = dict(raw[1].leaf.style)
            style[field] = value
            changed = (raw[0], replace(raw[1], leaf=replace(raw[1].leaf, style=tuple(sorted(style.items())))))
            with self.subTest(field=field, value=value):
                view, reasons = _project_tolerant_supports(changed, contexts, operation_key='operation', epsilon_mm=EPS)
                self.assertIsNone(view)
                self.assertIn('style_unresolved', reasons)

    def test_nested_rotation_reflection_scale_world_coordinates_and_bits(self):
        from ezdxf.math import Matrix44
        from tests.test_corner_brace_normalization_scope import LeafProducerTests
        document, entity, _, _ = LeafProducerTests.fixture()
        document.blocks.get('LEAF').add_line((100., 5e-12, 0.), (500., 5e-12, 0.),
            dxfattribs={'layer': '0', 'color': 0, 'lineweight': -2, 'linetype': 'BYBLOCK'})
        # Obtain actual operation facts from the in-memory document workflow.
        from dxf_import.elevation_context import ElevationContext
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow
        importer = DXFImporter('unused.dxf')
        importer._document = document
        importer._source_fingerprint = 'F'*64
        workflow = DXFReviewWorkflow(importer, importer.file_path)
        contexts = workflow._corner_brace_scope_context({'S-BEAM': 'corner_brace'}, ElevationContext(fresh=True), (), ())
        group, = importer._geometry_groups('corner_brace', 'S-BEAM', (entity,), [], [],
                                          _scope_usages={'S-BEAM': 'corner_brace'})
        raw = tuple(_RawFragment(s.id, s.source_handle, original, p.entity_type, (pi, si), p.scope_evidence)
                    for s, pi, si, p, original in _corner_brace_source_rows(group))
        view, reasons = _project_tolerant_supports(raw, contexts, operation_key='actual-operation', epsilon_mm=EPS)
        self.assertEqual((), reasons)
        self.assertEqual(raw, view.raw)
        self.assertEqual(2, len(view.raw))
        self.assertEqual(1, len(view.supports))
        self.assertEqual(raw[0].binary64, view.raw[0].binary64)
        self.assertEqual(3, len(raw[0].leaf.instance_path))
        self.assertEqual(16, len(tuple(Matrix44(raw[0].leaf.transform))))

    def test_projection_immutable_operation_local_and_unconnected(self):
        view = projection((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        with self.assertRaises(FrozenInstanceError):
            view.operation_key = 'other'
        with self.assertRaises(TypeError):
            replace(view, raw=list(view.raw))
        reference = weakref.ref(view)
        del view
        gc.collect()
        self.assertIsNone(reference())
        group, contexts = scoped_group((((0., 0.), (600., 0.)),))
        with patch('dxf_import.corner_brace_visible_support._project_tolerant_supports', side_effect=AssertionError('activated')) as new:
            bundle, reasons = _corner_brace_visible_support_from_group(group, contexts)
        self.assertEqual((), reasons)
        self.assertTrue(bundle.proof.proved)
        new.assert_not_called()

    def test_unexpected_union_failure_propagates(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)),))
        with patch('dxf_import.corner_brace_visible_support._union_supports', side_effect=RuntimeError('union failure')):
            with self.assertRaisesRegex(RuntimeError, 'union failure'):
                _project_tolerant_supports(raw, contexts, operation_key='operation', epsilon_mm=EPS)

    def test_operations_do_not_share_projection_state_or_accept_untyped_keys(self):
        _, contexts, raw = sources((((0., 0.), (600., 0.)), ((100., 5e-11), (500., 5e-11))))
        first, _ = _project_tolerant_supports(raw, contexts, operation_key='operation-A', epsilon_mm=EPS)
        second, _ = _project_tolerant_supports(raw, contexts, operation_key='operation-B', epsilon_mm=EPS)
        self.assertNotEqual(first.operation_key, second.operation_key)
        self.assertIsNot(first, second)
        self.assertIsNot(first.raw_projections, second.raw_projections)
        self.assertEqual(first.supports, second.supports)
        for key in (None, 1, object(), ''):
            with self.subTest(key=key):
                view, reasons = _project_tolerant_supports(raw, contexts, operation_key=key, epsilon_mm=EPS)
                self.assertIsNone(view)
                self.assertTrue(reasons)


if __name__ == '__main__':
    unittest.main()
