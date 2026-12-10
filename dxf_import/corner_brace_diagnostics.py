"""Private producer evidence for CornerBrace candidate consolidation.

These call-local records grant neither scope proof nor recognition authority.
The formal activation consumer consolidates proved canonical candidates; generic
comparison events remain isolated observations rather than adoption authority.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json


# Runtime cache dependency only; never serialized or used as a feature switch.
_CORNER_BRACE_DIAGNOSTIC_POLICY = ('unresolved-candidate-emission', 'finite-body-proof-v2-template-cuts',
    'root-body-admission-reasons-v1')


@dataclass(frozen=True)
class _CornerBraceConsolidationEvent:
    roots: tuple[str, ...]
    layer: str
    source_handles: tuple[str, ...]
    body_signatures: tuple[str, ...]
    kind: str
    reason: str
    user_warning: bool

    def detail(self) -> str:
        # Bounded projection through an existing debug field, never a serializer
        # for a bundle, scope context, operation owner, or raw evidence registry.
        return json.dumps(dict(roots=self.roots, source_handles=self.source_handles,
            body_signatures=self.body_signatures, kind=self.kind, reason=self.reason,
            user_warning=self.user_warning), ensure_ascii=True, separators=(',', ':'))


def _finite_body_trace(candidate) -> bool:
    body = candidate.corner_brace_body_evidence
    ownership = candidate.corner_brace_end_plate_ownership
    if ownership is None:
        from .corner_brace_support_audit import _CornerBraceTemplateFiniteTrace
        trace = candidate.corner_brace_finite_trace
        return type(trace) is _CornerBraceTemplateFiniteTrace and trace.valid_for(candidate)
    if (body is None or ownership is None
            or candidate.corner_brace_group_key != body.group_key
            or ownership.group_key != body.group_key
            or ownership.source_handles != body.source_handles
            or tuple(sorted(candidate.handles)) != body.source_handles
            or not any(body == b for b in ownership.retained_bodies)
            or len(body.selected_track_ids) != 2
            or set(body.selected_track_ids) != {t.id for t in body.rail_tracks}):
        return False
    sources = {s.id: s for s in ownership.sources}
    return bool(body.fragments) and all(f.id in sources
        and sources[f.id].line == f.line
        and sources[f.id].source_handle == f.source_handle for f in body.fragments)


def _unresolved_body(candidate) -> bool:
    """Require the actual pre-relationship verdict and finite ownership trace."""
    return (_finite_body_trace(candidate) and candidate.corner_brace_body_resolution == 'multiple'
        and not any(a.hard_valid for a in candidate.corner_brace_relationship_assessments))


def _formal_body(candidate) -> bool:
    if not _finite_body_trace(candidate) or candidate.corner_brace_body_resolution != 'unique':
        return False
    valid = tuple(a for a in candidate.corner_brace_relationship_assessments if a.hard_valid)
    return (len(valid) == 1 and valid[0].body_signature == candidate.corner_brace_body_evidence.signature
        and (bool(valid[0].waler_source_handles)
             or candidate.corner_brace_contact_position_evidence is not None)
        and bool(valid[0].strut_source_handles))


def _corner_brace_consolidation_event(first, second) -> _CornerBraceConsolidationEvent:
    unresolved = (_unresolved_body(first) and _unresolved_body(second)
        and first.corner_brace_group_key == second.corner_brace_group_key
        and first.corner_brace_end_plate_ownership == second.corner_brace_end_plate_ownership)
    formal = _formal_body(first) and _formal_body(second) and first.layer == second.layer
    return _CornerBraceConsolidationEvent(
        tuple(sorted({c.corner_brace_group_key for c in (first, second) if c.corner_brace_group_key})),
        second.layer, tuple(sorted(first.handles | second.handles)),
        tuple(c.corner_brace_body_evidence.signature for c in (first, second)
              if c.corner_brace_body_evidence is not None),
        'unresolved_candidate_consolidation' if unresolved else
            'formal_engineering_duplicate' if formal else 'unproved_legacy_duplicate_emission',
        'same_root_unresolved_finite_body_interpretations' if unresolved
            else 'existing_duplicate_predicate_and_two_hard_valid_components' if formal
            else 'not_proved_to_be_unresolved_candidate_consolidation',
        not unresolved)


def _physical_body_order(body, *, _support_projection=None) -> tuple:
    """Established canonical engineering-subject order, not an equality test.

    Keep the approved physical-support digest order; equality is checked from
    the complete exact target separately. No computed ID, handle or input order
    participates in this physical subject's position.
    """
    from .corner_brace_visible_support import _supports_for_lines
    from .corner_brace_projection_reuse import _support_line
    rails = tuple(sorted(tuple(sorted(_support_line(s, _support_projection)
                         for s in (_support_projection or _supports_for_lines)(tuple(f.line for f in t.fragments))))
                         for t in body.rail_tracks))
    payload = (body.group_key, rails)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
        separators=(',', ':')).encode('utf8')).hexdigest()
    return body.group_key, digest, payload


def _canonical_provenance_matches(candidates, provenance_views, scope_identity, operation,
                                 *, _support_evidence=None):
    """Share only immutable root facts; selected-body checks remain per candidate."""
    from .recognition import (_CornerBraceBodyProvenanceView,
        _corner_brace_body_provenance_valid, _corner_brace_root_provenance_checks)
    result = []
    with _corner_brace_root_provenance_checks(operation=operation,
            _support_evidence=_support_evidence) as root_check:
        for candidate in candidates:
            matches = [v for v in provenance_views if isinstance(v, _CornerBraceBodyProvenanceView)
                and operation is not None and v.operation is operation
                and v.body is candidate.corner_brace_body_evidence
                and tuple(sorted(candidate.handles)) == v.body.source_handles
                and _corner_brace_body_provenance_valid(v, _root_check=root_check)
                and v.scope_identity == scope_identity]
            result.append(matches[0] if len(matches) == 1 else None)
    return tuple(result)


def _isolate_canonical_corner_candidates(candidates, tolerances, *, scope_identity,
        provenance_views=(), _operation=None, elevation_context=None, _events=None,
        _support_evidence=None):
    """Reuse pure finite geometry only within this one root consumer call."""
    from contextlib import nullcontext
    from .corner_brace_projection_reuse import _root_support_projection
    roots = {c.corner_brace_group_key for c in candidates} if type(candidates) is tuple else set()
    same_root = len(roots) == 1 and all(type(root) is str and root for root in roots)
    with (_root_support_projection() if same_root else nullcontext(None)) as project:
        return _isolate_canonical_corner_candidates_projected(candidates, tolerances,
            scope_identity=scope_identity, provenance_views=provenance_views, _operation=_operation,
            elevation_context=elevation_context, _events=_events, _support_projection=project,
            _support_evidence=_support_evidence)


def _isolate_canonical_corner_candidates_projected(candidates, tolerances, *, scope_identity,
        provenance_views=(), _operation=None, elevation_context=None, _events=None, _support_projection=None,
        _support_evidence=None):
    """Formal canonical consolidation; not a scope eligibility evaluator.

    Preserve every non-equivalent body. Observe generic near-axis consolidation
    only on isolated candidate containers. Equivalent proofs may coalesce only with the same
    already validated immutable operation/root bundle, retaining all its raw
    atoms; absent proof means no merge. Callers own and discard the views.
    """
    from .recognition import _corner_brace_physical_target, _corner_brace_consolidation_observation
    if type(candidates) is not tuple or type(provenance_views) is not tuple:
        raise TypeError('Canonical diagnostic input must be operation-local tuples')
    targets = []
    for candidate in candidates:
        body = candidate.corner_brace_body_evidence
        if body is None or body.group_key != candidate.corner_brace_group_key:
            raise ValueError('Canonical diagnostic consumer requires the actual body evidence')
        targets.append(_corner_brace_physical_target(body, scope_identity=scope_identity,
            _support_projection=_support_projection))
    if _events is not None:
        # The generic producer mutates only these candidate containers/scalars.
        # Body and ownership records are frozen: borrow them read-only rather
        # than copying the same complete finite proof once per interpretation.
        observed = [replace(c, handles=set(c.handles), entity_types=set(c.entity_types),
            source_keys=set(c.source_keys), warnings=list(c.warnings),
            block_instances=list(c.block_instances)) for c in candidates if _unresolved_body(c)]
        observed_events = []
        if observed:
            observed_events = _corner_brace_consolidation_observation(observed, tolerances,
                elevation_context=elevation_context)
        _events.extend(replace(e, kind='canonical_candidate_consolidation_observation',
            reason='isolated_generic_comparison_not_formal_adoption', user_warning=False)
            if e.user_warning else e for e in observed_events)
    kept, keys = [], []
    proven = _canonical_provenance_matches(candidates, provenance_views, scope_identity, _operation,
        _support_evidence=_support_evidence)
    for candidate, target, view in zip(candidates, targets, proven):
        equivalent = None
        if view is not None:
            for index, (other_target, other_view) in enumerate(keys):
                if (other_target == target and other_view is not None
                        and other_view.operation is view.operation
                        and other_view.bundle is view.bundle
                        and other_view.body == view.body
                        and kept[index] == candidate):
                    # Exact target is the geometry identity above. This last
                    # check separately prevents discarding differing candidate
                    # metadata/evidence; it never declares two physical supports
                    # different just because their provenance differs.
                    equivalent = index
                    break
        if equivalent is not None:
            if _events is not None:
                _events.append(_CornerBraceConsolidationEvent((target.root_key,), candidate.layer,
                    tuple(sorted(candidate.handles | kept[equivalent].handles)),
                    (candidate.corner_brace_body_evidence.signature,), 'equivalent_physical_proof',
                    'same_exact_target_and_complete_shared_operation_bundle', False))
            continue
        kept.append(candidate)
        keys.append((target, view))
    # At this consumer boundary source bindings still use the existing owner.
    # Body measurements/root scores are never projected back into selection.
    if elevation_context is not None:
        for candidate in kept:
            candidate.elevation_sources = tuple(dict.fromkeys((*candidate.elevation_sources,
                *(key for key in (elevation_context.identity('corner_brace', candidate),) if key))))
    return sorted(kept, key=lambda c: _physical_body_order(c.corner_brace_body_evidence,
        _support_projection=_support_projection)), []
