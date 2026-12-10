"""Private, call-local source trace for manual replay, never recognition input.

Trace completeness describes raw coverage, not permission to run canonical
recognition. Protected and excluded sources retain their actual authority.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from .corner_brace_scope import (
    _CornerBraceOperationScope, _CornerBraceScopeDecision, _assess_corner_brace_scope,
)
from .corner_brace_visible_support import (
    _CoverageAtom, _RawFragment, _exact_interval, _finite_input, _union_supports,
)
from .corner_brace_recognition import CornerBraceSourceSegment


@dataclass(frozen=True)
class _ReplayTraceInterval:
    line_key: tuple[int, int, int]
    start: Fraction
    end: Fraction
    atoms: tuple[_CoverageAtom, ...]
    endpoints: tuple[tuple[Fraction, tuple[int, ...]], ...]
    relations: tuple[tuple[int, int, str], ...]

    def __post_init__(self):
        if (type(self.line_key) is not tuple or len(self.line_key) != 3
                or not all(type(v) is int for v in self.line_key)
                or type(self.start) is not Fraction or type(self.end) is not Fraction
                or type(self.atoms) is not tuple or not all(isinstance(a, _CoverageAtom) for a in self.atoms)
                or type(self.endpoints) is not tuple or any(type(row) is not tuple or len(row) != 2
                    or type(row[0]) is not Fraction or type(row[1]) is not tuple
                    or any(type(i) is not int for i in row[1]) for row in self.endpoints)
                or type(self.relations) is not tuple or any(type(row) is not tuple or len(row) != 3
                    or type(row[0]) is not int or type(row[1]) is not int or type(row[2]) is not str
                    for row in self.relations)):
            raise TypeError("Replay interval trace requires immutable exact records")


@dataclass(frozen=True)
class _CornerBraceReplayTrace:
    operation: object
    source_fingerprint: str
    root_key: str
    source_handles: tuple[str, ...]
    raw: tuple[_RawFragment, ...]
    sources: tuple[CornerBraceSourceSegment, ...]
    context: _CornerBraceOperationScope | None
    decision: _CornerBraceScopeDecision
    intervals: tuple[_ReplayTraceInterval, ...]
    issues: tuple[str, ...]

    def __post_init__(self):
        if (type(self.operation) is not object or type(self.source_fingerprint) is not str
                or type(self.root_key) is not str or type(self.source_handles) is not tuple
                or any(type(h) is not str for h in self.source_handles)
                or type(self.raw) is not tuple or any(not isinstance(r, _RawFragment) for r in self.raw)
                or type(self.sources) is not tuple or any(not isinstance(s, CornerBraceSourceSegment)
                    or type(s.line) is not tuple or any(type(p) is not tuple for p in s.line) for s in self.sources)
                or (self.context is not None and not isinstance(self.context, _CornerBraceOperationScope))
                or not isinstance(self.decision, _CornerBraceScopeDecision)
                or type(self.intervals) is not tuple or any(not isinstance(s, _ReplayTraceInterval) for s in self.intervals)
                or type(self.issues) is not tuple or any(type(i) is not str for i in self.issues)):
            raise TypeError("Replay source trace requires immutable private records")


def _trace_intervals(raw: tuple[_RawFragment, ...]) -> tuple[_ReplayTraceInterval, ...]:
    # Reuse the exact coverage producer, but expose neither a SupportBundle nor
    # its recognition-support records. Atoms remain trace boundaries only.
    return tuple(_ReplayTraceInterval(s.line_key, s.start, s.end, s.atoms,
                                     s.endpoint_coverage, s.relations)
                 for s in _union_supports(raw))


def _trace_issues(root, handles, raw, sources, context, decision, intervals):
    # Drawing-style partitions are complete source facts, not trace failures.
    # Still retain actual geometry, elevation and unknown-authority failures.
    issues = (set(decision.geometry_reasons or ())
              | set(decision.adoption_reasons or ())
              | set(decision.elevation_reasons or ())) - {"protected_authority", "excluded_source_owner"}
    if any(value is None for value in (decision.geometry_reasons,
                                       decision.adoption_reasons, decision.elevation_reasons)):
        issues.add('missing_scope_assessment')
    if not raw or len({r.id for r in raw}) != len(raw):
        issues.add("raw_source_incomplete")
    if tuple(sorted({r.source_handle for r in raw})) != handles:
        issues.add("source_set_mismatch")
    members = context.constituents or (context,) if context is not None else ()
    if (context is None or context.root_key != root or context.source_handles != handles
            or not context.complete or not members
            or any(not member.activity_owner or not member.elevation_owner for member in members)):
        issues.add("owner_unproved")
    elif any(member.authority not in {"auto-only", "protected"}
          or (member.authority == "protected" and not member.protected_references)
          or (member.authority == "auto-only" and (member.protected_references or member.target_owners))
          for member in members):
        issues.add("authority_unproved")
    elif context.constituents:
        # The aggregate is a calculation scope, never a joined authority owner.
        # Saved full-source references remain on the original constituents.
        from .corner_brace_scope import _scope_mapping_authority_known
        authority = 'auto-only' if all(m.authority == 'auto-only' for m in members) else 'protected'
        if not _scope_mapping_authority_known(context) or context.authority != authority:
            issues.add("authority_unproved")
        elif decision.geometry_proved:
            # This marker records a proved saved-source boundary, not missing
            # trace evidence. It remains on the decision and blocks adoption.
            issues.discard('protected_assembly_reference')
    from .corner_brace_scope import _source_membership_valid
    if not _source_membership_valid(root, handles, tuple(r.leaf for r in raw), context):
        issues.add("leaf_trace_incomplete")
    if any(not _finite_input(r.line) for r in raw):
        issues.add("unsupported_raw_geometry")
    else:
        if intervals != _trace_intervals(raw):
            issues.add("atomic_coverage_mismatch")
    if (len(sources) != len(raw) or any(s.id != r.id or s.source_handle != r.source_handle
            or s.line not in (r.line, tuple(reversed(r.line))) for s, r in zip(sources, raw))):
        issues.add("raw_table_mismatch")
    return tuple(sorted(issues))


def _project_corner_brace_replay_trace(group, contexts, *, operation: object, source_fingerprint: str):
    """Read actual Importer primitives; never reconstruct raw IDs from a result."""
    from .recognition import _corner_brace_source_rows

    rows = _corner_brace_source_rows(group)
    raw = tuple(_RawFragment(s.id, s.source_handle, tuple(tuple(p) for p in line),
                             primitive.entity_type, (pi, si), primitive.scope_evidence)
                for s, pi, si, primitive, line in rows)
    sources = tuple(row[0] for row in rows)
    handles = tuple(sorted(group.handles))
    matches = tuple(c for c in contexts or () if c.root_key == group.key)
    context = matches[0] if len(matches) == 1 else None
    decision = _assess_corner_brace_scope(group.key, handles,
        tuple(p.scope_evidence for p in group.primitives), contexts)
    intervals = _trace_intervals(raw) if all(_finite_input(r.line) for r in raw) else ()
    issues = set(_trace_issues(group.key, handles, raw, sources, context, decision, intervals))
    if len(rows) != sum(len(p.segments()) for p in group.primitives):
        issues.add("discarded_raw_segment")
    return _CornerBraceReplayTrace(operation, source_fingerprint, group.key, handles, raw, sources,
                                   context, decision, intervals, tuple(sorted(issues)))


def _corner_brace_replay_trace_valid(view, *, operation) -> bool:
    """Require the live call owner, exact token, and complete immutable trace."""
    if (not isinstance(operation, _CornerBraceReplayOperation) or not operation.active
            or not isinstance(view, _CornerBraceReplayTrace)
            or view.operation is not operation.token or view.issues
            or not view.source_fingerprint or view.source_fingerprint != operation.source_fingerprint
            or type(view.raw) is not tuple or type(view.sources) is not tuple
            or type(view.intervals) is not tuple):
        return False
    context = view.context
    decision = _assess_corner_brace_scope(view.root_key, view.source_handles,
        tuple(raw.leaf for raw in view.raw), (context,) if context is not None else None)
    return (decision == view.decision and not _trace_issues(view.root_key, view.source_handles,
        view.raw, view.sources, context, decision, view.intervals))


def _corner_brace_replay_body_trace_valid(view, body, *, operation, _elevation_owner: bool = False) -> bool:
    """Check existing selected supports against actual coverage, not build a body.

    Computation IDs confer no raw authority. When an ID does name a raw source,
    its actual finite segment must agree; otherwise only the exact finite
    coverage projection can support a computation interval. The resolver also
    requires the saved/current whole raw source multiset and relationship.
    """
    valid_source = (_corner_brace_template_trace_valid(view, operation=operation)
                    if _elevation_owner else _corner_brace_replay_trace_valid(view, operation=operation))
    if (not valid_source
            or body.group_key != view.root_key or body.source_handles != view.source_handles
            or not view.decision.geometry_proved
            or len(view.decision.computation_partitions) != 1):
        return False
    tracks = tuple(t for t in body.rail_tracks if t.id in body.selected_track_ids)
    if (len(tracks) != 2 or len(set(body.selected_track_ids)) != 2
            or set(t.id for t in tracks) != set(body.selected_track_ids)
            or Counter(body.fragments) != Counter(f for t in body.rail_tracks for f in t.fragments)):
        return False
    sources = {s.id: s for s in view.sources}
    for track in tracks:
        if not track.fragments:
            return False
        for fragment in track.fragments:
            if fragment.source_handle not in view.source_handles or not _finite_input(fragment.line):
                return False
            source = sources.get(fragment.id)
            if source is not None and (source.source_handle != fragment.source_handle
                    or _exact_interval(source.line) != _exact_interval(fragment.line)):
                return False
            key, lo, hi = _exact_interval(fragment.line)
            spans = tuple(s for s in view.intervals if s.line_key == key and s.start <= lo < hi <= s.end)
            if len(spans) != 1:
                return False
            span = spans[0]
            cursor = lo
            for atom in span.atoms:
                start, end = max(lo, atom.start), min(hi, atom.end)
                if start >= end:
                    continue
                if start != cursor or not atom.raw_indices:
                    return False
                cursor = end
            if cursor != hi:
                return False
            # Closed endpoints must also be covered by real original intervals.
            for endpoint in (lo, hi):
                if not any(_exact_interval(r.line)[0] == key
                           and _exact_interval(r.line)[1] <= endpoint <= _exact_interval(r.line)[2]
                           for r in view.raw):
                    return False
    return True


def _corner_brace_template_trace_valid(view, *, operation) -> bool:
    """Validate a protected manual source trace, not canonical eligibility.

    Elevation ownership, resolved drawing style and a single canonical style
    partition are prerequisites for automatic normalization, not for replaying
    an explicitly saved template against its unchanged finite source. Actual
    source activity and manual authority still need their own positive proof.
    The stricter selected-body consumer above is deliberately unchanged.
    """
    if (not isinstance(operation, _CornerBraceReplayOperation) or not operation.active
            or not isinstance(view, _CornerBraceReplayTrace)
            or view.operation is not operation.token
            or not view.source_fingerprint or view.source_fingerprint != operation.source_fingerprint):
        return False
    context = view.context
    if (context is None or context.root_key != view.root_key
            or context.source_handles != view.source_handles or not context.complete
            or context.activity != "active" or context.activity_owner != view.root_key
            or context.authority != "protected" or not context.protected_references
            or view.root_key not in context.target_owners
            or not any(reference == view.root_key for _, reference in context.protected_references)):
        return False
    proofs = dict(context.proofs)
    if (len(proofs) != len(context.proofs)
            or any(not proofs.get(name) for name in ("context", "activity", "authority", "target"))):
        return False
    decision = _assess_corner_brace_scope(view.root_key, view.source_handles,
        tuple(raw.leaf for raw in view.raw), (context,))
    if decision != view.decision:
        return False
    eligibility_only = {
        "protected_authority", "elevation_owner_unproved", "elevation_status_unproved",
        "distinct_scope_partitions", "style_unresolved", "owner_unproved",
    }
    issues = set(view.issues) | set(_trace_issues(view.root_key, view.source_handles,
        view.raw, view.sources, context, decision, view.intervals))
    return not (issues - eligibility_only)


class _CornerBraceReplayOperation:
    """One with-block owner; results and views never retain this collector."""

    def __init__(self, *, source_fingerprint: str):
        self._token = object()
        self._source_fingerprint = source_fingerprint
        self._active = False
        self._entered = False
        self._views = []

    @property
    def token(self):
        return self._token

    @property
    def source_fingerprint(self):
        return self._source_fingerprint

    @property
    def active(self):
        return self._active

    def __enter__(self):
        if self._entered:
            raise RuntimeError("Replay trace operation cannot be reused")
        self._entered = self._active = True
        return self

    def __exit__(self, *_):
        self.abort()

    def collect(self, group, contexts):
        if not self.active:
            raise RuntimeError("Replay trace owner is not active")
        self._views.append(_project_corner_brace_replay_trace(group, contexts, operation=self.token,
            source_fingerprint=self.source_fingerprint))

    def snapshot(self):
        if not self.active:
            raise RuntimeError("Replay trace owner is not active")
        return tuple(self._views)

    def abort(self):
        self._views.clear()
        self._active = False

    def _reset_staged_trace(self):
        if not self.active:
            raise RuntimeError('Staged trace reset requires the active operation')
        self._views.clear()
