"""Exact numerical and lifetime contracts for private root evidence reuse."""
import math
import struct
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_end_plate_geometry as geo
import dxf_import.corner_brace_end_plate_ownership as own
from tests.test_dxf_corner_brace_end_plate_ownership import KEY, plate_fixture

FIRST = ((0.0, 0.0), (1.0, 1.0))
SECOND = ((0.0, 1.0), (1.0, 0.0))


class OriginalJunctionContractTests(unittest.TestCase):
    def test_original_order_empty_and_numeric_types(self):
        self.assertEqual(geo.finite_junctions(FIRST, SECOND), ((0.5, 0.5),))
        self.assertEqual(geo.finite_junctions(FIRST, ((3.0, 0.0), (3.0, 1.0))), ())
        result = geo.finite_junctions(((0, 0), (1, 0)), ((0, 0), (0, 1)))
        self.assertIs(type(result[0][0]), int)
        self.assertEqual(result, tuple(sorted(result)))

    def test_original_mutable_input_exception(self):
        with self.assertRaises(TypeError):
            geo.finite_junctions(([0.0, 0.0], [1.0, 1.0]), FIRST)


class RootJunctionReuseTests(unittest.TestCase):
    def memo(self):
        return geo._RootJunctionMemo(lambda: own.finite_junctions)

    def test_bit_exact_order_orientation_signed_zero_ulp_and_precision(self):
        variants = [(FIRST, SECOND), (SECOND, FIRST), (FIRST[::-1], SECOND),
                    (((-0.0, 0.0), (1.0, 1.0)), SECOND),
                    (((math.nextafter(0.0, 1.0), 0.0), (1.0, 1.0)), SECOND)]
        with self.memo() as memo:
            for a,b in variants:
                self.assertEqual(memo(a,b), geo.finite_junctions(a,b))
                self.assertIs(memo(a,b), memo(a,b))
            self.assertEqual(len(memo._entries), len(variants))
            key = struct.pack('>9d', geo.SOURCE_PRECISION_MM, *FIRST[0], *FIRST[1], *SECOND[0], *SECOND[1])
            self.assertIn(key, memo._entries)
            with patch.object(geo, 'SOURCE_PRECISION_MM', math.nextafter(geo.SOURCE_PRECISION_MM, math.inf)):
                self.assertEqual(memo(FIRST,SECOND), geo.finite_junctions(FIRST,SECOND))
                self.assertFalse(memo._entries)
                self.assertFalse(memo._enabled)

    def test_empty_is_cached_and_root_exit_clears(self):
        with self.memo() as memo:
            self.assertEqual(memo(FIRST, ((3.0,0.0),(3.0,1.0))), ())
            self.assertEqual(len(memo._entries), 1)
            self.assertEqual(memo(FIRST, ((3.0,0.0),(3.0,1.0))), ())
            self.assertEqual(len(memo._entries), 1)
        self.assertFalse(memo._entries)
        with self.memo() as second:
            self.assertFalse(second._entries)
        with self.assertRaisesRegex(RuntimeError, 'root failed'):
            with self.memo() as failed:
                failed(FIRST,SECOND)
                raise RuntimeError('root failed')
        self.assertFalse(failed._entries)

    def test_unsupported_inputs_disable_without_conversion(self):
        class FloatSubclass(float): pass
        variants = [((0,0),(1,1)), ((False,0.0),(1.0,1.0)),
                    ((FloatSubclass(0.0),0.0),(1.0,1.0)),
                    ((math.inf,0.0),(1.0,1.0))]
        for line in variants:
            with self.subTest(line=line), self.memo() as memo:
                memo(FIRST,SECOND)
                actual = memo(line,SECOND)
                self.assertEqual(actual, geo.finite_junctions(line,SECOND))
                self.assertFalse(memo._entries)
                self.assertFalse(memo._enabled)
        with self.memo() as memo:
            for _ in range(2):
                with self.assertRaises(TypeError):
                    memo(([0.0,0.0],[1.0,1.0]),FIRST)
            self.assertFalse(memo._entries)

    def test_changed_binding_bypasses_current_caller_and_exception_not_cached(self):
        with self.memo() as memo:
            memo(FIRST,SECOND)
            with patch.object(geo, 'finite_junctions', side_effect=ValueError('original failure')) as predicate:
                for _ in range(2):
                    with self.assertRaisesRegex(ValueError, 'original failure'):
                        memo(FIRST,SECOND)
                self.assertEqual(predicate.call_count, 2)
                self.assertFalse(memo._entries)
        with self.memo() as memo:
            with patch.object(own, 'finite_junctions', return_value=()) as predicate:
                self.assertEqual(memo.ownership(FIRST,SECOND), ())
                predicate.assert_called_once_with(FIRST,SECOND)

    def test_each_helper_binding_drift_invalidates(self):
        for name in ('point_on_segment','distance','station','interpolate'):
            with self.subTest(name=name), self.memo() as memo:
                memo(FIRST,SECOND)
                with patch.object(geo, name, wraps=getattr(geo,name)):
                    self.assertEqual(memo(FIRST,SECOND), geo.finite_junctions(FIRST,SECOND))
                    self.assertFalse(memo._entries)
        with self.memo() as memo:
            memo(FIRST,SECOND)
            with patch.object(geo.math, 'hypot', wraps=geo.math.hypot):
                memo(FIRST,SECOND)
                self.assertFalse(memo._entries)

    def test_four_paths_and_provenance_match_without_provider(self):
        sources, bodies, _host = plate_fixture(internal=True)
        expected_graph = geo.build_finite_source_graph(sources)
        expected_outlines = own.anchor_end_plate_outlines(KEY, ('H',), sources, bodies, expected_graph)
        with self.memo() as memo:
            graph = geo.build_finite_source_graph(sources, junction_query=memo)
            self.assertEqual(graph, expected_graph)
            outlines = own.anchor_end_plate_outlines(KEY, ('H',), sources, bodies, graph, junction_query=memo)
            self.assertEqual(outlines, expected_outlines)
            for contour in graph.contours:
                for source in sources:
                    self.assertEqual(geo.polygon_line_parts(source.line,contour.polygon,junction_query=memo),
                                     geo.polygon_line_parts(source.line,contour.polygon))
                    self.assertEqual(geo.polygon_contains_line(contour.polygon,source.line,junction_query=memo),
                                     geo.polygon_contains_line(contour.polygon,source.line))

    def test_assessment_owns_provider_and_existing_lru_unchanged(self):
        sources, bodies, _host = plate_fixture()
        own._classify_cached.cache_clear()
        providers = []
        factory = geo._RootJunctionMemo
        def capture(alias):
            memo = factory(alias)
            providers.append(memo)
            return memo
        with patch.object(own, '_RootJunctionMemo', side_effect=capture):
            first = own.classify_corner_brace_end_plates(KEY, ('H',), sources, bodies)
            second = own.classify_corner_brace_end_plates(KEY, ('H',), sources, bodies)
        self.assertIs(first,second)
        self.assertEqual(len(providers),1)
        self.assertFalse(providers[0]._entries)
        own._classify_cached.cache_clear()
        with patch.object(own, '_RootJunctionMemo', side_effect=capture), patch.object(own, 'anchor_end_plate_outlines', side_effect=RuntimeError('caller failure')):
            with self.assertRaisesRegex(RuntimeError, 'caller failure'):
                own.classify_corner_brace_end_plates(KEY, ('H',), sources,bodies)
        self.assertFalse(providers[-1]._entries)


if __name__ == '__main__':
    unittest.main()
