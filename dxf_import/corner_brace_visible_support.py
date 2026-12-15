"""Private, unconnected CornerBrace exact finite support and raw provenance.

No recognition entry point enables this module. Coverage atoms are trace
boundaries, never graph edges or junction authority.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from fractions import Fraction
import math
import struct

from .corner_brace_scope import (
    _CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision,
    _assess_corner_brace_scope,
)
from .geometry import Point
from .models import CornerBraceRailFragmentEvidence, CornerBraceRailTrackEvidence


_IMMUTABLE_SCALAR_TYPES = frozenset((str, int, float, bool, Fraction, type(None)))
# Code-structure table only: exact record class -> its dataclass field names.
# It holds no evidence values; subclasses never enter it and keep the original path.
_IMMUTABLE_RECORD_FIELD_NAMES: dict[type, tuple[str, ...]] = {}


def _immutable_scope_value(value: object) -> None:
    kind = type(value)
    if kind in _IMMUTABLE_SCALAR_TYPES:
        return
    if kind is tuple:
        for item in value:
            _immutable_scope_value(item)
        return
    names = _IMMUTABLE_RECORD_FIELD_NAMES.get(kind)
    if names is None:
        records = (_CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision,
                   _RawFragment, _CoverageAtom, _FiniteSupport, _SupportBundle,
                   _FiniteSupportMatch, _DirectSupportAlias, _RawSupportProjection,
                   _TolerantSupportProjection, _TolerantCoverageWitness,
                   _FinitePiece,
                   _BodyMeasurement, CornerBraceRailTrackEvidence, CornerBraceRailFragmentEvidence)
        if not isinstance(value, records):
            raise TypeError("CornerBrace support evidence requires immutable private values")
        names = tuple(field.name for field in fields(value))
        if kind in records:
            _IMMUTABLE_RECORD_FIELD_NAMES[kind] = names
    for name in names:
        _immutable_scope_value(getattr(value, name))


@dataclass(frozen=True)
class _RawFragment:
    id: str
    source_handle: str
    line: tuple[Point, Point]
    entity_type: str
    order: tuple[int, int]
    leaf: _CornerBraceLeafScope | None

    def __post_init__(self) -> None:
        _immutable_scope_value(self)

    @property
    def binary64(self) -> tuple[tuple[str, ...], ...]:
        return tuple(tuple(struct.pack('>d', v).hex() for v in point) for point in self.line)


@dataclass(frozen=True)
class _CoverageAtom:
    start: Fraction
    end: Fraction
    # Indices into the untouched original-order raw tuple, not geometry votes.
    raw_indices: tuple[int, ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


@dataclass(frozen=True)
class _FiniteSupport:
    line_key: tuple[int, int, int]
    start: Fraction
    end: Fraction
    atoms: tuple[_CoverageAtom, ...]
    endpoint_coverage: tuple[tuple[Fraction, tuple[int, ...]], ...]
    relations: tuple[tuple[int, int, str], ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)

    @property
    def exact_line(self) -> tuple[tuple[Fraction, Fraction], ...]:
        a, b, c = self.line_key
        if b:
            return tuple((t, (-c-a*t)/b) for t in (self.start, self.end))
        return tuple((Fraction(-c, a), t) for t in (self.start, self.end))

    @property
    def line(self) -> tuple[Point, Point]:
        return tuple(tuple(float(v) for v in point) for point in self.exact_line)

    @property
    def geometry_key(self) -> tuple:
        return self.exact_line

    @property
    def squared_length(self) -> Fraction:
        first, second = self.exact_line
        return sum((b-a)**2 for a, b in zip(first, second))

    def covered_by(self, start: Fraction, end: Fraction) -> tuple[int, ...]:
        """Return contributors only where their actual positive coverage overlaps."""
        return tuple(sorted({index for atom in self.atoms
                             if max(start, atom.start) < min(end, atom.end)
                             for index in atom.raw_indices}))


@dataclass(frozen=True)
class _SupportBundle:
    root_key: str
    source_handles: tuple[str, ...]
    proof: _CornerBraceScopeDecision
    raw: tuple[_RawFragment, ...]
    supports: tuple[_FiniteSupport, ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


def _exact_interval(line: tuple[Point, Point]) -> tuple[tuple[int, int, int], Fraction, Fraction]:
    """Caller checks supported finite non-degenerate input; errors are not fallback."""
    (x1, y1), (x2, y2) = (tuple(Fraction(v) for v in point) for point in line)
    coefficients = (y1-y2, x2-x1, x1*y2-x2*y1)
    denominator = math.lcm(*(v.denominator for v in coefficients))
    integer = tuple(int(v*denominator) for v in coefficients)
    divisor = math.gcd(*integer)
    integer = tuple(v//divisor for v in integer)
    if next(v for v in integer if v) < 0:
        integer = tuple(-v for v in integer)
    start, end = sorted((x1, x2) if integer[1] else (y1, y2))
    return integer, start, end


def _finite_input(line: tuple[Point, Point]) -> bool:
    return (type(line) is tuple and len(line) == 2
            and all(type(point) is tuple and len(point) == 2 for point in line)
            and all(type(v) in (int, float) and math.isfinite(v) for point in line for v in point)
            and line[0] != line[1])


def _union_supports(raw: tuple[_RawFragment, ...]) -> tuple[_FiniteSupport, ...]:
    """Exact geometry helper. It confers no scope or engineering authority."""
    grouped: dict[tuple[int, int, int], list[tuple[Fraction, Fraction, int]]] = {}
    for index, fragment in enumerate(raw):
        key, start, end = _exact_interval(fragment.line)
        grouped.setdefault(key, []).append((start, end, index))
    supports = []
    for key, rows in sorted(grouped.items()):
        clusters: list[list[tuple[Fraction, Fraction, int]]] = []
        high = None
        for row in sorted(rows):
            if high is None or row[0] > high:
                clusters.append([])
                high = row[1]
            else:
                high = max(high, row[1])
            clusters[-1].append(row)
        for cluster in clusters:
            markers = sorted({v for lo, hi, _ in cluster for v in (lo, hi)})
            atoms = tuple(_CoverageAtom(lo, hi, tuple(sorted(i for a, b, i in cluster if a <= lo and hi <= b)))
                          for lo, hi in zip(markers, markers[1:]))
            if any(not atom.raw_indices for atom in atoms):
                raise AssertionError("Exact union produced unsupported coverage")
            endpoints = tuple((t, tuple(sorted(i for a, b, i in cluster if a <= t <= b))) for t in markers)
            relations = []
            for lo, hi, i in cluster:
                for a, b, j in cluster:
                    if i == j:
                        continue
                    if (lo, hi) == (a, b):
                        same_direction = raw[i].line[0] == raw[j].line[0]
                        relations.append((i, j, 'duplicate' if same_direction else 'reverse_duplicate'))
                    elif a <= lo and hi <= b:
                        relations.append((i, j, 'covered'))
            supports.append(_FiniteSupport(key, markers[0], markers[-1], atoms, endpoints, tuple(sorted(relations))))
    return tuple(sorted(supports, key=lambda support: support.geometry_key))


def _make_support_bundle(
    root_key: str, source_handles: tuple[str, ...], raw: tuple[_RawFragment, ...],
    operation_contexts: tuple[_CornerBraceOperationScope, ...] | None,
) -> tuple[_SupportBundle | None, tuple[str, ...]]:
    """Only expected input rejection is returned; implementation exceptions propagate."""
    proof = _assess_corner_brace_scope(root_key, source_handles,
                                     tuple(f.leaf for f in raw), operation_contexts)
    if not proof.geometry_proved:
        return None, proof.geometry_reasons or ('scope_input_mismatch',)
    from .corner_brace_scope import _source_membership_valid
    matches = tuple(c for c in operation_contexts or () if c.root_key == root_key)
    context = matches[0] if len(matches) == 1 else None
    if (not raw or len({f.id for f in raw}) != len(raw)
            or tuple(sorted({f.source_handle for f in raw})) != source_handles
            or any(f.leaf is None or not f.leaf.instance_path
                   or f.source_handle != f.leaf.instance_path[0] for f in raw)
            or not _source_membership_valid(root_key, source_handles, tuple(f.leaf for f in raw), context)):
        return None, ('source_mapping_incomplete',)
    if any(not _finite_input(f.line) for f in raw):
        return None, ('unsupported_finite_input',)
    return _SupportBundle(root_key, source_handles, proof, raw, _union_supports(raw)), ()


def _supports_for_lines(lines: tuple[tuple[Point, Point], ...]) -> tuple[_FiniteSupport, ...]:
    """Low-level geometry only; never creates a scope proof or a root bundle."""
    if any(not _finite_input(line) for line in lines):
        raise ValueError('Expected finite non-degenerate geometry')
    return _union_supports(tuple(_RawFragment(str(i), '', line, 'geometry', (i, 0), None)
                                 for i, line in enumerate(lines)))


@dataclass(frozen=True)
class _FiniteSupportMatch:
    """Exact finite measurements, never a scope or independent-line decision."""
    epsilon_mm: Fraction
    parameters: tuple[Fraction, Fraction]
    finite_distance_squared: Fraction
    perpendicular_squared: Fraction
    direction_drift_squared: Fraction
    tail_squared: Fraction
    gap_squared: Fraction
    positive_overlap: bool

    def __post_init__(self) -> None:
        _immutable_scope_value(self)

    @property
    def admissible(self) -> bool:
        bound = self.epsilon_mm**2
        return (self.positive_overlap and self.gap_squared == 0
                and self.finite_distance_squared <= bound
                and self.direction_drift_squared <= bound
                and self.tail_squared <= bound)


def _match_finite_support(
    member: _FiniteSupport, representative: _FiniteSupport, *, epsilon_mm: Fraction,
) -> _FiniteSupportMatch:
    """Check one direct containment against an unchanged existing finite line.

    Decimal policy bounds are supplied explicitly as exact Fractions. No default
    tolerance is installed by this unconnected helper. Reversal is immaterial;
    an arbitrary positive gap is rejected without any floating-point rounding.
    """
    if type(epsilon_mm) is not Fraction or epsilon_mm <= 0:
        raise ValueError('Expected a positive exact candidate tolerance')
    a, b = representative.exact_line
    p, q = member.exact_line
    d = tuple(y-x for x, y in zip(a, b))
    e = tuple(y-x for x, y in zip(p, q))
    length_squared = sum(v*v for v in d)
    member_squared = sum(v*v for v in e)
    if not length_squared or not member_squared or member_squared > length_squared:
        raise ValueError('Expected non-degenerate member and existing longer representative')
    dots, perpendicular, finite = [], [], []
    for point in (p, q):
        w = tuple(y-x for x, y in zip(a, point))
        dot = sum(x*y for x, y in zip(w, d))
        cross = w[0]*d[1]-w[1]*d[0]
        excess = max(Fraction(0), -dot, dot-length_squared)
        dots.append(dot)
        perpendicular.append(cross**2/length_squared)
        finite.append((cross**2+excess**2)/length_squared)
    lo, hi = min(dots), max(dots)
    tail = max(Fraction(0), -lo, hi-length_squared)
    gap = max(Fraction(0), lo-length_squared, -hi)
    return _FiniteSupportMatch(
        epsilon_mm, tuple(v/length_squared for v in dots), max(finite),
        max(perpendicular), (d[0]*e[1]-d[1]*e[0])**2/min(length_squared, member_squared),
        tail**2/length_squared, gap**2/length_squared,
        max(Fraction(0), lo) < min(length_squared, hi),
    )


@dataclass(frozen=True)
class _DirectSupportAlias:
    support_index: int
    representative_index: int
    match: _FiniteSupportMatch
    # All direct retained containers, in geometry order, including alternatives.
    eligible_representatives: tuple[int, ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


@dataclass(frozen=True)
class _RawSupportProjection:
    raw_index: int
    support_index: int
    representative_index: int
    match: _FiniteSupportMatch

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


@dataclass(frozen=True)
class _TolerantCoverageWitness:
    """Projected trace overlap, never an extension of raw finite authority."""
    raw_index: int
    representative_index: int
    original_parameters: tuple[Fraction, Fraction]
    query_overlap: tuple[Fraction, Fraction]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


@dataclass(frozen=True)
class _TolerantSupportProjection:
    """Private analysis input; NOT a proved bundle or canonical permission.

    Existing supports and their original atoms remain the authority for finite
    source queries. Shared representatives are computation projections only.
    The caller owns this value for its current operation and must discard it.
    """
    operation_key: str
    context: _CornerBraceOperationScope
    original_decision: _CornerBraceScopeDecision
    raw: tuple[_RawFragment, ...]
    exact_supports: tuple[_FiniteSupport, ...]
    representative_indices: tuple[int, ...]
    direct_aliases: tuple[_DirectSupportAlias, ...]
    raw_projections: tuple[_RawSupportProjection, ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)

    @property
    def supports(self) -> tuple[_FiniteSupport, ...]:
        return tuple(self.exact_supports[i] for i in self.representative_indices)

    def original_members(self, representative_index: int) -> tuple[_FiniteSupport, ...]:
        """Return untouched finite members, not representative-wide authority."""
        return tuple(self.exact_supports[a.support_index] for a in self.direct_aliases
                     if a.representative_index == representative_index)

    def trace_interval(
        self, representative_index: int, start: Fraction, end: Fraction,
    ) -> tuple[_TolerantCoverageWitness, ...]:
        """Trace an actual representative interval to original finite coverage.

        Fraction bounds use the representative's exact canonical coordinate.
        Endpoint-only participation stays zero-length; separated short sources
        sharing a real longer carrier do not gain authority across their gap.
        """
        if representative_index not in self.representative_indices:
            raise ValueError('Expected an existing retained representative')
        support = self.exact_supports[representative_index]
        if (type(start) is not Fraction or type(end) is not Fraction
                or not support.start <= start < end <= support.end):
            raise ValueError('Expected an exact interval within the representative')
        query = ((start-support.start)/(support.end-support.start),
                 (end-support.start)/(support.end-support.start))
        origin, tip = support.exact_line
        direction = tuple(b-a for a, b in zip(origin, tip))
        length_squared = sum(v*v for v in direction)
        result = []
        for source in self.raw_projections:
            if source.representative_index != representative_index:
                continue
            # Match measurements use an unoriented exact support. Trace must
            # instead retain the original raw argument order, including reversal.
            parameters = tuple(sum((Fraction(v)-a)*d for v, a, d in
                                   zip(point, origin, direction))/length_squared
                               for point in self.raw[source.raw_index].line)
            lo, hi = sorted(parameters)
            overlap = max(query[0], lo), min(query[1], hi)
            if overlap[0] <= overlap[1]:
                result.append(_TolerantCoverageWitness(
                    source.raw_index, representative_index, parameters, overlap))
        return tuple(result)


def _resolved_projection_style(leaf: _CornerBraceLeafScope) -> bool:
    """Use the same resolved rendering contract as the full source assessment."""
    from .corner_brace_scope import _resolved_scope_style
    return _resolved_scope_style(leaf)


def _project_tolerant_supports(
    raw: tuple[_RawFragment, ...],
    contexts: tuple[_CornerBraceOperationScope, ...] | None,
    *, operation_key: str, epsilon_mm: Fraction,
) -> tuple[_TolerantSupportProjection | None, tuple[str, ...]]:
    """Build an isolated direct-representative view, without changing routing.

    Context facts remain mandatory. Original scope decisions, including style
    rejections, are retained verbatim: this view cannot be passed off as proof.
    Formal bundle construction and all existing exact consumers are unchanged.
    """
    if type(epsilon_mm) is not Fraction or epsilon_mm <= 0:
        raise ValueError('Expected a positive exact candidate tolerance')
    if type(operation_key) is not str or not operation_key or not raw or any(f.leaf is None for f in raw):
        return None, ('missing_projection_context',)
    handles = tuple(sorted({f.source_handle for f in raw}))
    from .corner_brace_scope import _source_membership_valid
    matching = tuple(c for c in contexts or () if _source_membership_valid(
        c.root_key, handles, tuple(f.leaf for f in raw), c))
    if len(matching) != 1:
        return None, ('missing_projection_context',)
    root = matching[0].root_key
    decision = _assess_corner_brace_scope(root, handles, tuple(f.leaf for f in raw), contexts)
    from .corner_brace_scope import _tolerant_normalization_reasons
    matching_contexts = tuple(c for c in contexts or () if c.root_key == root)
    context = matching_contexts[0] if len(matching_contexts) == 1 else None
    reasons = set(_tolerant_normalization_reasons(decision, context))
    leaves = tuple(f.leaf for f in raw)
    if any(not _resolved_projection_style(leaf) for leaf in leaves):
        reasons.add('style_unresolved')
    # Only a style partition may be investigated here. Other scope boundaries
    # cannot be erased even when the original rejection used the same reason.
    boundaries = {(root, leaf.effective_layer, leaf.role, leaf.usage,
                   leaf.visible, tuple(leaf.world_z)) for leaf in leaves}
    if len(boundaries) != 1:
        reasons.add('distinct_scope_partitions')
    if reasons:
        return None, tuple(sorted(reasons))
    if len({f.id for f in raw}) != len(raw):
        return None, ('source_mapping_incomplete',)
    if any(not _finite_input(f.line) for f in raw):
        return None, ('unsupported_finite_input',)
    assert context is not None  # Actual unique context was checked above.
    supports = _union_supports(raw)
    ranked = sorted(range(len(supports)),
                    key=lambda i: (-supports[i].squared_length, supports[i].geometry_key))
    # Exact negative filters only. A member must lie inside the representative's
    # epsilon-expanded bbox. Also |cross| <= epsilon*|direction| is necessary;
    # its L1 norm is a rigorous upper bound, so exceeding it certifies rejection.
    # These derived tuples live only in this call; no approximate decision or
    # cached cross-operation evidence is introduced.
    exact_lines = tuple(s.exact_line for s in supports)
    directions = tuple(tuple(y-x for x, y in zip(*line)) for line in exact_lines)
    boxes = tuple(tuple((min(p[k] for p in line)-epsilon_mm,
                         max(p[k] for p in line)+epsilon_mm) for k in (0, 1))
                  for line in exact_lines)
    cross_limits = tuple(epsilon_mm*sum(abs(v) for v in d) for d in directions)

    def possible(member_index: int, representative_index: int) -> bool:
        origin = exact_lines[representative_index][0]
        d = directions[representative_index]
        box = boxes[representative_index]
        for point in exact_lines[member_index]:
            if any(not lo <= coordinate <= hi for coordinate, (lo, hi) in zip(point, box)):
                return False
            w = tuple(y-x for x, y in zip(origin, point))
            if abs(w[0]*d[1]-w[1]*d[0]) > cross_limits[representative_index]:
                return False
        return True

    representatives, aliases = [], []
    for index in ranked:
        matches = tuple((rep, _match_finite_support(supports[index], supports[rep],
                                                    epsilon_mm=epsilon_mm))
                        for rep in representatives if possible(index, rep))
        eligible = tuple((rep, match) for rep, match in matches if match.admissible)
        if eligible:
            rep, match = eligible[0]  # Already sorted by the geometry total order.
        else:
            representatives.append(index)
            rep = index
            match = _match_finite_support(supports[index], supports[index], epsilon_mm=epsilon_mm)
        aliases.append(_DirectSupportAlias(index, rep, match, tuple(r for r, _ in eligible)))
    aliases.sort(key=lambda a: a.support_index)
    raw_projections = []
    for alias in aliases:
        member = supports[alias.support_index]
        raw_indices = sorted({i for atom in member.atoms for i in atom.raw_indices})
        for raw_index in raw_indices:
            original, = _union_supports((raw[raw_index],))
            match = _match_finite_support(original, supports[alias.representative_index],
                                          epsilon_mm=epsilon_mm)
            if not match.admissible:
                raise AssertionError('Raw fragment failed its final direct representative')
            raw_projections.append(_RawSupportProjection(raw_index, alias.support_index,
                                                        alias.representative_index, match))
    if sorted(p.raw_index for p in raw_projections) != list(range(len(raw))):
        raise AssertionError('Incomplete original finite source projection')
    return _TolerantSupportProjection(
        operation_key, context, decision, raw, supports,
        tuple(sorted(representatives, key=lambda i: supports[i].geometry_key)),
        tuple(aliases), tuple(sorted(raw_projections, key=lambda p: p.raw_index)),
    ), ()


@dataclass(frozen=True)
class _BodyMeasurement:
    representative: tuple[Point, Point]
    direction: Point
    normal: Point
    tracks: tuple[CornerBraceRailTrackEvidence, CornerBraceRailTrackEvidence]
    offsets: tuple[float, float]
    midline: tuple[Point, Point]
    width: float

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


@dataclass(frozen=True)
class _FinitePiece:
    """A computation interval with clipped trace, never a raw-endpoint split."""
    id: str
    support_index: int
    line: tuple[Point, Point]
    coverage: tuple[_CoverageAtom, ...]

    def __post_init__(self) -> None:
        _immutable_scope_value(self)


def _partition_selected_supports(
    supports: tuple[_FiniteSupport, ...], selected: tuple[tuple[Point, Point], ...],
) -> tuple[_FinitePiece, ...]:
    """Partition only at actual selected finite bounds; retain every continuation.

    A missing selected interval is an invariant error, not unsupported input.
    Coverage markers remain trace records and are never added to the markers.
    """
    markers = [{s.start, s.end} for s in supports]
    for line in selected:
        if not _finite_input(line):
            raise AssertionError('Invalid selected finite support')
        key, lo, hi = _exact_interval(line)
        owners = [i for i, s in enumerate(supports) if s.line_key == key and s.start <= lo < hi <= s.end]
        if len(owners) != 1:
            raise AssertionError('Selected support has no unique finite source mapping')
        markers[owners[0]].update((lo, hi))
    result = []
    for i, (support, boundaries) in enumerate(zip(supports, markers)):
        ordered = sorted(boundaries)
        for j, (lo, hi) in enumerate(zip(ordered, ordered[1:])):
            coverage = tuple(_CoverageAtom(max(lo,a.start),min(hi,a.end),a.raw_indices)
                for a in support.atoms if max(lo,a.start) < min(hi,a.end))
            if not coverage or coverage[0].start != lo or coverage[-1].end != hi:
                raise AssertionError('Incomplete finite source trace')
            interval = _FiniteSupport(support.line_key,lo,hi,coverage,(),())
            identity = f'GEOMETRY:{i:08d}' if len(ordered) == 2 else f'FINITE:{i:08d}:{j:08d}'
            result.append(_FinitePiece(identity,i,interval.line,coverage))
    return tuple(result)
