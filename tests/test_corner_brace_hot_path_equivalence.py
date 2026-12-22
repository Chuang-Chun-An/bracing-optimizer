"""speed-up-corner-brace-hot-paths R11: rewrites must equal the original code.

The reference functions below are verbatim copies of the pre-rewrite code at
commit 6caf73a9. Each case compares outputs and exceptions, on hand-written
boundary cases and on fixed-seed random cases (not tuned from any drawing).
"""
from __future__ import annotations

from dataclasses import fields, replace
from fractions import Fraction
import math
import random
import unittest

import dxf_import.corner_brace_end_plate_geometry as geo
import dxf_import.corner_brace_scope as scope
import dxf_import.corner_brace_support_audit as audit
import dxf_import.corner_brace_visible_support as vs
from dxf_import.corner_brace_end_plate_geometry import (
    FiniteEdgeSupport, FiniteSourceGraph, SourceContour, SOURCE_PRECISION_MM,
    _canonical_polygon, _cycle_blocks, _numerical_nodes, _simple_polygon,
    distance, finite_junctions, point_on_segment, polygon_edges, station,
)
from dxf_import.corner_brace_recognition import CornerBraceSourceSegment
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import (
    _CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision,
    _assess_corner_brace_scope, _tolerant_scope_styles,
)
from dxf_import.corner_brace_support_audit import _binary64_line, EPS
from dxf_import.corner_brace_tolerant_support import _TolerantSupportBundle
from dxf_import.corner_brace_visible_support import (
    _BodyMeasurement, _CoverageAtom, _DirectSupportAlias, _FinitePiece, _FiniteSupport,
    _FiniteSupportMatch, _RawFragment, _RawSupportProjection, _SupportBundle,
    _TolerantCoverageWitness, _TolerantSupportProjection,
)
from dxf_import.models import CornerBraceRailFragmentEvidence, CornerBraceRailTrackEvidence

support = vs
SEED = 20261214


# ---- verbatim reference copies (commit 6caf73a9) ----

def reference_build_finite_source_graph(
    sources: Sequence[CornerBraceSourceSegment], *, junction_query: JunctionQuery | None = None,
) -> FiniteSourceGraph:
    """Enumerate all simple bounded source cycles, retaining edge coverage.

    Duplicates are normalized before intersection work. The undirected 2-core
    prunes dangling lines only from cycle traversal, never from raw geometry.
    No candidate cap, face-size rule, or shape template is used.
    """

    query = finite_junctions if junction_query is None else junction_query
    grouped: dict[Line, set[str]] = {}
    for source in sources:
        if distance(*source.line) > SOURCE_PRECISION_MM:
            grouped.setdefault(tuple(sorted(source.line)), set()).add(source.id)
    lines = tuple(sorted(grouped))
    split_points = [set(line) for line in lines]
    for i, first in enumerate(lines):
        for j in range(i + 1, len(lines)):
            junctions = query(first, lines[j])
            split_points[i].update(junctions)
            split_points[j].update(junctions)
    all_points = set().union(*split_points) if split_points else set()
    nodes, mapping, unsafe = _numerical_nodes(all_points)
    supports: dict[tuple[int, int], set[str]] = {}
    for line, points in zip(lines, split_points):
        # Split *every* overlapping source at the same canonical nodes. Without
        # this, numerically duplicate LINEs can leave overlapping long/short
        # graph chords and exponentially many representations of one boundary.
        indices = sorted(
            {mapping[p] for p in points} | {i for i, point in enumerate(nodes) if point_on_segment(point, line)},
            key=lambda i: station(nodes[i], line),
        )
        for a, b in zip(indices, indices[1:]):
            if a != b and distance(nodes[a], nodes[b]) > SOURCE_PRECISION_MM:
                supports.setdefault(tuple(sorted((a, b))), set()).update(grouped[line])
    edge_map = {
        pair: FiniteEdgeSupport((nodes[pair[0]], nodes[pair[1]]), tuple(sorted(ids)))
        for pair, ids in supports.items()
    }
    adjacency: dict[int, set[int]] = {}
    for a, b in edge_map:
        if a not in unsafe and b not in unsafe:
            adjacency.setdefault(a, set()).add(b)
            adjacency.setdefault(b, set()).add(a)
    pending = [i for i, neighbours in adjacency.items() if len(neighbours) < 2]
    while pending:
        vertex = pending.pop()
        for neighbour in adjacency.pop(vertex, set()):
            adjacency[neighbour].discard(vertex)
            if len(adjacency[neighbour]) < 2:
                pending.append(neighbour)
    contours: dict[tuple[Point, ...], SourceContour] = {}
    for block in _cycle_blocks(adjacency):
        for seed in sorted(block):
            # Iterative traversal avoids a recursion limit on long polylines.
            stack = [(seed, (seed,), frozenset({seed}))]
            while stack:
                current, path, occupied = stack.pop()
                for other in sorted(block[current]):
                    if other == seed and len(path) >= 3:
                        if path[1] > path[-1]:
                            continue  # Same unoriented cycle, opposite traversal.
                        polygon = _canonical_polygon(tuple(nodes[i] for i in path))
                        if not _simple_polygon(polygon, junction_query=junction_query):
                            continue
                        origin = polygon[0]
                        area = abs(sum(
                            (a[0] - origin[0]) * (b[1] - origin[1])
                            - (b[0] - origin[0]) * (a[1] - origin[1])
                            for a, b in polygon_edges(polygon)
                        )) / 2.0
                        if area <= SOURCE_PRECISION_MM ** 2:
                            continue
                        edges = tuple(edge_map[tuple(sorted(pair))] for pair in zip(path, (*path[1:], seed)))
                        contours[polygon] = SourceContour(polygon, tuple(sorted(edges, key=lambda e: e.line)))
                    elif other > seed and other not in occupied:
                        stack.append((other, (*path, other), occupied | {other}))
    return FiniteSourceGraph(
        nodes, tuple(edge_map[p] for p in sorted(edge_map)),
        tuple(contours[p] for p in sorted(contours)), tuple(nodes[i] for i in sorted(unsafe)),
    )


def reference_audit_tolerant_support(bundle: object, group: object) -> bool:
    from dxf_import.recognition import _corner_brace_source_rows
    if type(bundle) is not _TolerantSupportBundle:
        return False
    p = bundle.projection
    raw = p.raw
    if not raw or type(raw) is not tuple or any(type(r) is not support._RawFragment for r in raw):
        return False
    rows = _corner_brace_source_rows(group)
    if len(raw) != len(rows) or len({r.id for r in raw}) != len(raw):
        return False
    for r, (source, pi, si, primitive, original) in zip(raw, rows):
        if (r.id != source.id or r.source_handle != source.source_handle
            or r.order != (pi,si) or r.entity_type != primitive.entity_type
            or r.leaf != primitive.scope_evidence or _binary64_line(r.line) != _binary64_line(original)
            or _binary64_line((r.leaf.transform, r.leaf.world_z)) != _binary64_line(
                (primitive.scope_evidence.transform, primitive.scope_evidence.world_z))
            or not support._finite_input(r.line)):
            return False
    if any(not support._resolved_projection_style(r.leaf) for r in raw):
        return False
    from dxf_import.corner_brace_scope import _source_membership_valid
    if not _source_membership_valid(bundle.root_key, bundle.source_handles,
                                     tuple(r.leaf for r in raw), bundle.proof.context):
        return False
    if len({(bundle.root_key,r.leaf.effective_layer,r.leaf.role,r.leaf.usage,
             r.leaf.visible,r.leaf.world_z) for r in raw}) != 1:
        return False
    decision = _assess_corner_brace_scope(bundle.root_key, bundle.source_handles,
        tuple(r.leaf for r in raw), (bundle.proof.context,))
    from dxf_import.corner_brace_scope import _tolerant_normalization_reasons
    if (decision != p.original_decision or decision != bundle.proof.original
        or bundle.proof.context != p.context or not bundle.proof.source_fingerprint
        or not p.operation_key or _tolerant_normalization_reasons(decision, bundle.proof.context)):
        return False
    intervals = tuple(support._exact_interval(r.line) for r in raw)
    exact = p.exact_supports
    if not exact or type(exact) is not tuple or tuple(sorted(exact,key=lambda s:s.geometry_key)) != exact:
        return False
    raw_owners = {}
    for index, s in enumerate(exact):
        if type(s) is not support._FiniteSupport or not s.start < s.end:
            return False
        members = [i for i,(key,lo,hi) in enumerate(intervals)
                   if key == s.line_key and s.start <= lo < hi <= s.end]
        markers = sorted({value for i in members for value in intervals[i][1:]})
        if not markers or (markers[0],markers[-1]) != (s.start,s.end):
            return False
        expected_atoms = tuple((lo,hi,tuple(i for i in members if intervals[i][1]<=lo<hi<=intervals[i][2]))
                               for lo,hi in zip(markers,markers[1:]))
        if any(not indices for _,_,indices in expected_atoms) or expected_atoms != tuple(
                (a.start,a.end,a.raw_indices) for a in s.atoms):
            return False
        if s.endpoint_coverage != tuple((v,tuple(i for i in members if intervals[i][1]<=v<=intervals[i][2]))
                                       for v in markers):
            return False
        relations=[]
        for i in members:
            if i in raw_owners:
                return False
            raw_owners[i]=index
            for j in members:
                if i==j:continue
                lo,hi=intervals[i][1:];a,b=intervals[j][1:]
                if (lo,hi)==(a,b):
                    relations.append((i,j,'duplicate' if raw[i].line[0]==raw[j].line[0] else 'reverse_duplicate'))
                elif a<=lo and hi<=b:relations.append((i,j,'covered'))
        if s.relations != tuple(sorted(relations)):
            return False
    if set(raw_owners) != set(range(len(raw))):
        return False
    # Adjacent certificates on the same exact line must have been maximal.
    by_line={}
    for s in exact:by_line.setdefault(s.line_key,[]).append((s.start,s.end))
    if any(any(b>=c for (_,b),(c,_) in zip(sorted(v),sorted(v)[1:])) for v in by_line.values()):
        return False
    ranked=sorted(range(len(exact)),key=lambda i:(-exact[i].squared_length,exact[i].geometry_key))
    retained=[]
    aliases=[]
    def possible(member, rep):
        return all(min(q[k] for q in rep.exact_line)-EPS <= point[k] <= max(q[k] for q in rep.exact_line)+EPS
                   for point in member.exact_line for k in (0,1))
    for i in ranked:
        eligible=[]
        for j in retained:
            if possible(exact[i],exact[j]):
                measured=support._match_finite_support(exact[i],exact[j],epsilon_mm=EPS)
                if measured.admissible:eligible.append((j,measured))
        if eligible:rep,measured=eligible[0]
        else:
            rep=i;retained.append(i)
            measured=support._match_finite_support(exact[i],exact[i],epsilon_mm=EPS)
        aliases.append((i,rep,measured,tuple(j for j,_ in eligible)))
    if tuple(sorted(retained,key=lambda i:exact[i].geometry_key)) != p.representative_indices:
        return False
    if tuple(sorted(aliases)) != tuple((a.support_index,a.representative_index,a.match,a.eligible_representatives)
                                      for a in p.direct_aliases):
        return False
    alias_by_index={i:rep for i,rep,_,_ in aliases}
    if tuple(r.raw_index for r in p.raw_projections) != tuple(range(len(raw))):
        return False
    for r in p.raw_projections:
        owner=raw_owners[r.raw_index];rep=alias_by_index[owner]
        key,lo,hi=intervals[r.raw_index]
        member=support._FiniteSupport(key,lo,hi,(),(),())
        measured=support._match_finite_support(member,exact[rep],epsilon_mm=EPS)
        if (not measured.admissible or (r.support_index,r.representative_index,r.match)!=(owner,rep,measured)):
            return False
    return _tolerant_scope_styles(p)==(bundle.proof.groups,bundle.proof.common_styles)


def reference_immutable_scope_value(value: object) -> None:
    if type(value) in (str, int, float, bool, Fraction, type(None)):
        return
    if type(value) is tuple:
        for item in value:
            reference_immutable_scope_value(item)
        return
    if isinstance(value, (_CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision,
                          _RawFragment, _CoverageAtom, _FiniteSupport, _SupportBundle,
                          _FiniteSupportMatch, _DirectSupportAlias, _RawSupportProjection,
                          _TolerantSupportProjection, _TolerantCoverageWitness,
                          _FinitePiece,
                          _BodyMeasurement, CornerBraceRailTrackEvidence, CornerBraceRailFragmentEvidence)):
        for field in fields(value):
            reference_immutable_scope_value(getattr(value, field.name))
        return
    raise TypeError("CornerBrace support evidence requires immutable private values")


def reference_check_immutable(record: object) -> None:
    """Reject mutable containers at this small evidence boundary."""
    def check(value: object) -> None:
        if isinstance(value, tuple):
            for item in value:
                check(item)
        elif isinstance(value, _CornerBraceOperationScope):
            reference_check_immutable(value)
        elif value is not None and type(value) not in (str, bool, int, float):
            raise TypeError("CornerBrace scope facts must contain immutable scalar tuples")
    for field in fields(record):
        check(getattr(record, field.name))


# ---- helpers ----

def outcome(function, *args):
    try:
        return ('ok', function(*args))
    except Exception as exc:  # compare type and message, never swallow differences
        return ('raise', type(exc), str(exc))


def segments(lines):
    return tuple(CornerBraceSourceSegment(f'S{i}', f'H{i}', line) for i, line in enumerate(lines))


MARGIN = geo._JUNCTION_PREFILTER_MARGIN_MM


def random_graph_lines(rng):
    """Mixed finite lines: grid touches/overlaps, precision and margin edges, far and large."""
    base = rng.choice((0.0, 1_000_000.5, -250_000.25))
    step = rng.choice((100.0, 0.5, 37.0))
    def grid():
        return (base + step * rng.randint(0, 4), base + step * rng.randint(0, 4))
    lines = []
    for _ in range(rng.randint(2, 8)):
        a, b = grid(), grid()
        if a == b:
            b = (b[0] + step, b[1])
        kind = rng.random()
        if kind < 0.15:  # near precision boundary
            d = SOURCE_PRECISION_MM * rng.choice((0.5, 0.999, 1.0, 1.001, 1.5))
            a = (a[0] + d, a[1] - d)
        elif kind < 0.3 and lines:  # shifted copy at the prefilter margin boundary
            src = rng.choice(lines)
            d = MARGIN + rng.choice((-1e-9, 0.0, 1e-9, -1e-6, 1e-6)) * rng.choice((1, -1))
            axis = rng.randint(0, 1)
            shift = (d, 0.0) if axis == 0 else (0.0, d)
            a = (src[0][0] + shift[0], src[0][1] + shift[1])
            b = (src[1][0] + shift[0], src[1][1] + shift[1])
        elif kind < 0.4:  # far away
            far = rng.choice((1e3, 1e5))
            a, b = (a[0] + far, a[1]), (b[0] + far, b[1])
        elif kind < 0.5:  # very short
            b = (a[0] + rng.choice((2e-6, 1e-3, 0.4)), a[1])
        elif kind < 0.6 and lines:  # endpoint touching an existing line
            src = rng.choice(lines)
            a = src[rng.randint(0, 1)]
        lines.append((a, b))
    return lines


class SourceGraphPrefilterEquivalenceTests(unittest.TestCase):
    def assert_same(self, lines):
        source = segments(lines)
        self.assertEqual(outcome(geo.build_finite_source_graph, source),
                         outcome(reference_build_finite_source_graph, source))
        with geo._RootJunctionMemo(lambda: geo.finite_junctions) as memo:
            actual = outcome(lambda s: geo.build_finite_source_graph(s, junction_query=memo), source)
        self.assertEqual(actual, outcome(reference_build_finite_source_graph, source))

    def test_boundary_cases(self):
        p = SOURCE_PRECISION_MM
        cases = [
            [((0., 0.), (100., 0.)), ((100., 0.), (100., 100.)), ((100., 100.), (0., 0.))],
            [((0., 0.), (100., 0.)), ((100. + p, 0.), (200., 0.))],
            [((0., 0.), (100., 0.)), ((100. + 2 * p, 0.), (200., 0.))],
            [((0., 0.), (100., 0.)), ((100. + MARGIN, 0.), (200., 0.))],
            [((0., 0.), (100., 0.)), ((100. + MARGIN + 1e-9, 5.), (200., 5.))],
            [((0., 0.), (100., 100.)), ((0., 100.), (100., 0.)), ((0., 0.), (0., 100.)),
             ((100., 0.), (100., 100.))],
            [((1e6, 1e6), (1e6 + 600., 1e6)), ((1e6 + 600., 1e6), (1e6 + 600., 1e6 + 600.)),
             ((1e6 + 600., 1e6 + 600.), (1e6, 1e6))],
            [((0., 0.), (100., 0.)), ((50., 0.), (150., 0.)), ((0., 0.), (50., 50.)),
             ((50., 50.), (150., 0.))],
        ]
        for number, lines in enumerate(cases):
            with self.subTest(case=number):
                self.assert_same(lines)

    def test_fixed_seed_random_cases(self):
        rng = random.Random(SEED)
        for number in range(2000):
            lines = random_graph_lines(rng)
            with self.subTest(case=number):
                self.assert_same(lines)

    def test_non_finite_inputs_keep_original_outcome(self):
        for lines in ([((0., 0.), (math.inf, 0.)), ((5., -1.), (5., 1.))],
                      [((-math.inf, 0.), (math.inf, 0.)), ((5., -1.), (5., 1.))],
                      [((math.nan, 0.), (1., 0.)), ((0., 0.), (1., 1.))]):
            with self.subTest(lines=lines):
                self.assert_same(lines)


class SupportAuditEquivalenceTests(unittest.TestCase):
    def bundles(self, lines):
        from tests.test_corner_brace_support_audit import bundle_for
        from tests.test_corner_brace_tolerant_activation import prepare
        from tests.test_corner_brace_tolerant_support import sources
        group, contexts, _ = sources(tuple(lines))
        prepare(group, contexts)
        return group, contexts, bundle_for

    def assert_same(self, lines):
        try:
            group, contexts, bundle_for = self.bundles(lines)
        except AssertionError:
            return False
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            try:
                bundle = bundle_for(group, contexts, owner)
            except (AssertionError, ValueError):
                return False
            p = bundle.projection
            variants = [bundle]
            if p.direct_aliases:
                alias = p.direct_aliases[-1]
                variants.append(replace(bundle, projection=replace(p, direct_aliases=(
                    *p.direct_aliases[:-1], replace(alias, eligible_representatives=())))))
            if len(p.representative_indices) > 1:
                variants.append(replace(bundle, projection=replace(
                    p, representative_indices=p.representative_indices[1:])))
            for variant in variants:
                self.assertEqual(outcome(audit._audit_tolerant_support, variant, group),
                                 outcome(reference_audit_tolerant_support, variant, group))
        return True

    def test_fixed_seed_random_collinear_and_near_collinear_supports(self):
        rng = random.Random(SEED + 1)
        compared = 0
        for number in range(300):
            lines = []
            for _ in range(rng.randint(2, 6)):
                y = rng.choice((0., 300., 1e6 + 0.5))
                lo, hi = sorted(rng.sample(range(0, 2000, 50), 2))
                jitter = rng.choice((0., 0., 1e-11, 5e-11, 2e-10, 1e-6))
                line = ((float(lo), y), (float(hi), y + jitter))
                lines.append(line if rng.random() < 0.7 else line[::-1])
            with self.subTest(case=number):
                compared += self.assert_same(lines)
        self.assertGreater(compared, 200)


def tamper(record, name, value):
    object.__setattr__(record, name, value)
    return record


class ImmutableCheckEquivalenceTests(unittest.TestCase):
    def values(self):
        atom = _CoverageAtom(Fraction(0), Fraction(1), (0, 1))
        support_line = _FiniteSupport((0, 1, 0), Fraction(0), Fraction(2), (atom,),
                                      ((Fraction(0), (0,)),), ())
        leaf = _CornerBraceLeafScope('corner_brace:R')
        class FloatSub(float): pass
        class TupleSub(tuple): pass
        class AtomSub(_CoverageAtom): pass
        sub_atom = AtomSub(Fraction(0), Fraction(1), (0,))
        good = [None, 'x', 1, 1.5, True, Fraction(1, 3), (), (1, ('a', (None,))), atom, support_line,
                leaf, (atom, support_line, leaf), sub_atom]
        bad = [[1], {1: 2}, {1}, FloatSub(1.0), TupleSub((1,)), object(), b'x',
               (1, [2]), tamper(_CoverageAtom(Fraction(0), Fraction(1), (0,)), 'raw_indices', [0]),
               tamper(_CoverageAtom(Fraction(0), Fraction(1), (0,)), 'start', FloatSub(0.0)),
               tamper(AtomSub(Fraction(0), Fraction(1), (0,)), 'raw_indices', [0]),
               tamper(_FiniteSupport((0, 1, 0), Fraction(0), Fraction(2), (atom,), (), ()),
                      'atoms', (tamper(_CoverageAtom(Fraction(0), Fraction(1), (0,)), 'end', {}),))]
        return good + bad

    def test_support_value_check_matches_reference(self):
        for number, value in enumerate(self.values() * 2):  # second pass uses the field table
            with self.subTest(case=number):
                self.assertEqual(outcome(vs._immutable_scope_value, value),
                                 outcome(reference_immutable_scope_value, value))

    def test_scope_record_check_matches_reference(self):
        class FloatSub(float): pass
        class TupleSub(tuple): pass
        context = _CornerBraceOperationScope('corner_brace:R')
        fills = [None, 'x', 3, 2.5, False, ('a', ('b',)), context, (context,), TupleSub(('a',)),
                 [1], {'a': 1}, FloatSub(1.0), Fraction(1, 2), object(), (1, [2]),
                 tamper(_CornerBraceOperationScope('corner_brace:R'), 'issues', ['x'])]
        for name in ('leaf_handle', 'issues', 'style'):
            for number, fill in enumerate(fills * 2):
                with self.subTest(field=name, case=number):
                    leaf = tamper(_CornerBraceLeafScope('corner_brace:R'), name, fill)
                    self.assertEqual(outcome(scope._check_immutable, leaf),
                                     outcome(reference_check_immutable, leaf))
        for record in (context, _CornerBraceScopeDecision('corner_brace:R'), object(), (1,)):
            with self.subTest(record=type(record).__name__):
                self.assertEqual(outcome(scope._check_immutable, record),
                                 outcome(reference_check_immutable, record))


if __name__ == '__main__':
    unittest.main()
