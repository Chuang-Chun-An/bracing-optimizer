"""Exact, bounded reuse; geometry/oracle expected values remain independent."""
from contextlib import contextmanager
from dataclasses import FrozenInstanceError
import math
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_projection_reuse import _root_support_projection
import dxf_import.corner_brace_visible_support as support
import dxf_import.corner_brace_recognition as core
from dxf_import.models import GeometryTolerances

LINE = ((0., 0.), (600., 0.))


class ExactProjectionReuseTests(unittest.TestCase):
    def test_exact_key_keeps_order_orientation_signed_zero_and_numeric_type(self):
        original = support._supports_for_lines
        cases = ((LINE,), ((LINE[1], LINE[0]),), (((-0., 0.), LINE[1]),),
                 (((0, 0), (600, 0)),), (LINE, LINE), (LINE, ((100., 0.), (200., 0.))),
                 (((100., 0.), (200., 0.)), LINE))
        with patch.object(support, '_supports_for_lines', wraps=original) as predicate:
            with _root_support_projection() as project:
                for lines in cases:
                    value = project(lines)
                    self.assertEqual(original(lines), value)
                    self.assertIs(value, project(lines))
                self.assertEqual(len(cases), predicate.call_count)
                with self.assertRaises(FrozenInstanceError):
                    project((LINE,))[0].start = 1

    def test_empty_result_is_reused_but_failed_executions_are_not(self):
        original = support._supports_for_lines
        with patch.object(support, '_supports_for_lines', wraps=original) as predicate:
            with _root_support_projection() as project:
                self.assertEqual((), project(()))
                self.assertEqual((), project(()))
                for _ in range(2):
                    with self.assertRaises(ValueError):
                        project((((0., 0.), (math.inf, 0.)),))
                self.assertEqual(3, predicate.call_count)

    def test_normal_and_exception_exit_expire_owner_and_new_root_executes_again(self):
        original = support._supports_for_lines
        with patch.object(support, '_supports_for_lines', wraps=original) as predicate:
            for fails in (False, True):
                try:
                    with _root_support_projection() as project:
                        project((LINE,))
                        if fails:
                            raise LookupError('test staged failure')
                except LookupError:
                    pass
                with self.assertRaisesRegex(RuntimeError, 'expired'):
                    project((LINE,))
            self.assertEqual(2, predicate.call_count)

    def test_replaced_producer_dependency_bypasses_reuse(self):
        with _root_support_projection() as project:
            expected = project((LINE,))
            with patch.object(support, '_union_supports', side_effect=LookupError('changed kernel')):
                with self.assertRaisesRegex(LookupError, 'changed kernel'):
                    project((LINE,))
            self.assertIs(expected, project((LINE,)))

    def test_predicate_exception_and_mutable_return_are_never_memoized(self):
        expected = support._supports_for_lines((LINE,))
        with patch.object(support, '_supports_for_lines', side_effect=[LookupError('failed'), expected]) as predicate:
            with _root_support_projection() as project:
                with self.assertRaises(LookupError):
                    project((LINE,))
                self.assertIs(expected, project((LINE,)))
                self.assertIs(expected, project((LINE,)))
            self.assertEqual(2, predicate.call_count)
        with patch.object(support, '_supports_for_lines', return_value=list(expected)) as predicate:
            with _root_support_projection() as project:
                project((LINE,))
                project((LINE,))
            self.assertEqual(2, predicate.call_count)

    def test_complete_builder_and_finite_adapter_match_uncached_execution(self):
        # An uncached projection calls the SAME unchanged predicate. Full
        # portable 10,071-pair/149-root suites separately validate engineering.
        @contextmanager
        def uncached():
            yield support._supports_for_lines
        lines = tuple(((0., y), (1500., y)) for y in (0., 300., 600., 900.))
        lines += (((0., -100.), (0., 1000.)), ((1500., -100.), (1500., 1000.)))
        supports = support._supports_for_lines(lines)
        tolerance = GeometryTolerances()
        actual = core._build_canonical_geometry('corner_brace:SYN', ('SYN',), supports, tolerance)
        proof = core._canonical_finite_ownership(actual, supports, tolerance)
        with patch('dxf_import.corner_brace_projection_reuse._root_support_projection', uncached):
            expected = core._build_canonical_geometry('corner_brace:SYN', ('SYN',), supports, tolerance)
            expected_proof = core._canonical_finite_ownership(expected, supports, tolerance)
        self.assertEqual(expected, actual)
        self.assertEqual(expected_proof, proof)
        self.assertEqual(15, len(actual.pairs))

    def test_physical_target_and_order_share_only_the_same_exact_root_projection(self):
        from dxf_import.recognition import _corner_brace_physical_target
        from dxf_import.corner_brace_diagnostics import _physical_body_order
        from tests.corner_brace_operation_provenance import traced_world
        for kind in ('continuous', 'duplicate', 'reverse', 'covered', 'fragmented', 'reordered'):
            with self.subTest(kind=kind):
                _, view = traced_world(kind, operation=object())
                expected = _corner_brace_physical_target(view.body, scope_identity=view.scope_identity)
                order = _physical_body_order(view.body)
                original = support._supports_for_lines
                with patch.object(support, '_supports_for_lines', wraps=original) as predicate:
                    with _root_support_projection() as project:
                        actual = _corner_brace_physical_target(view.body,
                            scope_identity=view.scope_identity, _support_projection=project)
                        self.assertEqual(order, _physical_body_order(view.body, _support_projection=project))
                        self.assertEqual(expected, actual)
                        self.assertEqual(expected, _corner_brace_physical_target(view.body,
                            scope_identity=view.scope_identity, _support_projection=project))
                    self.assertEqual(2, predicate.call_count)

    def test_complete_diagnostic_consumer_matches_uncached_and_releases_root_owner(self):
        from dataclasses import replace
        from dxf_import.corner_brace_diagnostics import _isolate_canonical_corner_candidates
        from tests.corner_brace_operation_provenance import traced_world
        from tests.test_corner_brace_diagnostic_producer import candidate_for_view
        _, view = traced_world('covered', operation=object())
        candidate = candidate_for_view(view)
        values = (candidate, replace(candidate))
        args = dict(scope_identity=view.scope_identity, provenance_views=(view,), _operation=view.operation)
        owners = []
        @contextmanager
        def uncached():
            yield support._supports_for_lines
        with patch('dxf_import.corner_brace_projection_reuse._root_support_projection', uncached):
            expected = _isolate_canonical_corner_candidates(values, GeometryTolerances(), **args)
        factory = _root_support_projection
        @contextmanager
        def tracked():
            with factory() as project:
                owners.append(project)
                yield project
        original = support._supports_for_lines
        with patch.object(support, '_supports_for_lines', wraps=original) as predicate:
            with patch('dxf_import.corner_brace_projection_reuse._root_support_projection', tracked):
                actual = _isolate_canonical_corner_candidates(values, GeometryTolerances(), **args)
            self.assertEqual(expected, actual)
            self.assertEqual(1, len(actual[0]))
            self.assertEqual(2, predicate.call_count)
        self.assertEqual(1, len(owners))
        with self.assertRaisesRegex(RuntimeError, 'expired'):
            owners[0]((LINE,))

    def test_mixed_root_diagnostic_inputs_never_share_a_root_projection_owner(self):
        from dataclasses import replace
        from dxf_import.corner_brace_diagnostics import _isolate_canonical_corner_candidates
        from tests.corner_brace_operation_provenance import traced_world
        from tests.test_corner_brace_diagnostic_producer import candidate_for_view
        _, view = traced_world(operation=object())
        candidate = candidate_for_view(view)
        other = replace(candidate, corner_brace_group_key='corner_brace:OTHER',
            corner_brace_body_evidence=replace(view.body, group_key='corner_brace:OTHER'))
        with patch('dxf_import.corner_brace_projection_reuse._root_support_projection',
                   side_effect=AssertionError('Mixed roots must use the unchanged uncached predicate')):
            kept, messages = _isolate_canonical_corner_candidates((candidate, other), GeometryTolerances(),
                scope_identity=view.scope_identity, provenance_views=(view,), _operation=view.operation)
        self.assertEqual(2, len(kept))
        self.assertEqual([], messages)

    def test_scalar_key_contains_all_geometry_fields_but_never_provenance_authority(self):
        from dataclasses import replace
        from fractions import Fraction
        import dxf_import.corner_brace_projection_reuse as reuse
        value = support._supports_for_lines((LINE,))[0]
        original = reuse._RootSupportValues._compute
        cases = (value, replace(value, start=Fraction(75)),
                 support._supports_for_lines((((0., 1.), (600., 1.)),))[0])
        with _root_support_projection() as project:
            scalar = project._support_values
            for item in cases:
                actual = scalar(item)
                self.assertEqual(original(item), actual)
                self.assertIs(actual, scalar(item))
            same_geometry = replace(value, atoms=(), endpoint_coverage=(), relations=())
            self.assertIs(scalar(value), scalar(same_geometry))
            self.assertEqual(3, scalar._executions)
            with self.assertRaises(AttributeError):
                scalar(value).line = LINE
            with self.assertRaises(TypeError):
                scalar(value).line[0][0] = 1.
        self.assertEqual({}, scalar._values)
        with self.assertRaisesRegex(RuntimeError, 'expired'):
            scalar(value)

    def test_scalar_dependency_drift_and_unknown_callback_use_original_getters(self):
        import dxf_import.corner_brace_projection_reuse as reuse
        value = support._supports_for_lines((LINE,))[0]
        original = reuse._RootSupportValues._compute
        changed = ((10., 10.), (610., 10.))
        with _root_support_projection() as project:
            scalar = project._support_values
            expected = scalar(value)
            with patch.object(support._FiniteSupport, 'line', property(lambda _: changed)):
                self.assertEqual(changed, scalar(value).line)
                self.assertEqual(changed, scalar(value).line)
                self.assertEqual(3, scalar._executions)
            self.assertIs(expected, scalar(value))
        def callback(lines):
            return support._supports_for_lines(lines)
        callback._support_values = lambda _: self.fail('An arbitrary scalar callback is not evidence')
        self.assertEqual(value.line, reuse._support_line(value, callback))
        self.assertEqual(value.geometry_key, reuse._support_geometry_key(value, callback))
        self.assertEqual(value.squared_length, reuse._support_squared_length(value, callback))

    def test_scalar_exceptions_mutable_returns_and_new_root_do_not_reuse_success(self):
        import dxf_import.corner_brace_projection_reuse as reuse
        value = support._supports_for_lines((LINE,))[0]
        expected = reuse._RootSupportValues._compute(value)
        with patch.object(reuse._RootSupportValues, '_compute', side_effect=[LookupError('failed'), expected, expected]) as predicate:
            with _root_support_projection() as project:
                scalar = project._support_values
                with self.assertRaises(LookupError):
                    scalar(value)
                self.assertIs(expected, scalar(value))
                self.assertIs(expected, scalar(value))
                self.assertEqual(3, predicate.call_count)
                self.assertEqual({}, scalar._values)  # Replaced producer is never proved pure.
        with patch.object(reuse._RootSupportValues, '_compute', return_value=list(expected)) as predicate:
            with _root_support_projection() as project:
                project._support_values(value)
                project._support_values(value)
            self.assertEqual(2, predicate.call_count)
        results = []
        for _ in range(2):
            with _root_support_projection() as project:
                results.append(project._support_values(value))
                self.assertEqual(1, project._support_values._executions)
        self.assertEqual(results[0], results[1])
        self.assertIsNot(results[0], results[1])

    def test_scalar_non_exact_field_types_bypass_and_default_getters_do_not_build_records(self):
        from dataclasses import replace
        import dxf_import.corner_brace_projection_reuse as reuse
        value = support._supports_for_lines((LINE,))[0]
        original = reuse._RootSupportValues._compute
        unsupported = (replace(value, line_key=(False, *value.line_key[1:])), replace(value, start=0))
        with _root_support_projection() as project:
            for item in unsupported:
                self.assertEqual(original(item), project._support_values(item))
                self.assertEqual(original(item), project._support_values(item))
            self.assertEqual(4, project._support_values._executions)
            self.assertEqual({}, project._support_values._values)
        with patch.object(reuse._RootSupportValues, '_compute', side_effect=AssertionError('Native getter only')):
            self.assertEqual(value.line, reuse._support_line(value, None))
            self.assertEqual(value.geometry_key, reuse._support_geometry_key(value, None))
            self.assertEqual(value.squared_length, reuse._support_squared_length(value, None))

    def test_scalar_getter_replaced_before_owner_is_never_assumed_geometry_only(self):
        from dataclasses import replace
        value = support._supports_for_lines((LINE,))[0]
        other = replace(value, atoms=())
        original_line = support._FiniteSupport.line
        changed = ((10., 10.), (610., 10.))
        with patch.object(support._FiniteSupport, 'line', property(
                lambda s: original_line.__get__(s) if s.atoms else changed)):
            with _root_support_projection() as project:
                scalar = project._support_values
                self.assertEqual(LINE, scalar(value).line)
                self.assertEqual(changed, scalar(other).line)
                self.assertEqual(changed, scalar(other).line)
                self.assertEqual(3, scalar._executions)
                self.assertEqual({}, scalar._values)

    def test_replaced_mutable_support_type_before_owner_is_not_a_safe_return(self):
        real = support._FiniteSupport
        class MutableSupport:
            exact_line = real.exact_line
            line = real.line
            geometry_key = real.geometry_key
            squared_length = real.squared_length
            def __init__(self, line_key, start, end, atoms, endpoint_coverage, relations):
                self.line_key, self.start, self.end = line_key, start, end
                self.atoms, self.endpoint_coverage, self.relations = atoms, endpoint_coverage, relations
        with patch.object(support, '_FiniteSupport', MutableSupport):
            with _root_support_projection() as project:
                first = project((LINE,))
                first[0].start = 75
                second = project((LINE,))
                self.assertIsNot(first, second)
                self.assertEqual(0, second[0].start)
        with patch.object(support, '_FiniteSupport', object):
            with patch.object(support, '_supports_for_lines', return_value=[]) as predicate:
                with _root_support_projection() as project:
                    self.assertEqual([], project((LINE,)))
                    self.assertEqual([], project((LINE,)))
                self.assertEqual(2, predicate.call_count)


if __name__ == '__main__':
    unittest.main()
