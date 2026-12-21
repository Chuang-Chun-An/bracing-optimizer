"""Test-only staging helpers for canonical corner-brace diagnostics.

They register physical support pairs, project measurement views and isolate
candidate dispatch; none of them switches a formal route.
"""
from contextlib import ExitStack, contextmanager
import json
from unittest.mock import patch

from dxf_import.corner_brace_recognition import _canonical_body_measurement_projection


@contextmanager
def _oracle_candidate_dispatch(callback, *, deduplicate=None):
    """Keep the all-root counterfactual separate from actual eligibility.

    Formal activation now owns the outer candidate dispatch. This test-only
    scope sends every root to the existing isolated oracle callback, including
    roots which production names unresolved (no legacy route since F 6.1). No product switch,
    proof, expected value or production state is changed.
    """
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation

    def dispatch(operation, group, tolerances, **kwargs):
        return callback(group, tolerances,
            external_occluding_lines=kwargs.get('external_occluding_lines', ()))

    def dedup_dispatch(operation, candidates, tolerances, **kwargs):
        return deduplicate(candidates, 'corner_brace', tolerances,
            elevation_context=kwargs.get('elevation_context'), _corner_events=kwargs.get('_events'))

    with ExitStack() as stack:
        stack.enter_context(patch.object(_CornerBraceRecognitionOperation, 'candidates', dispatch))
        if deduplicate is not None:
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation, 'deduplicate', dedup_dispatch))
        yield


def _pair_registry(root_keys, rows):
    """Include pairless roots; reject incomplete or ambiguous fixture ownership."""
    registry = {root: {} for root in root_keys}
    for row in rows:
        root = row['root']
        if root not in registry:
            raise ValueError('Pair fixture has an unknown root')
        key = json.dumps(row['physical_support'], sort_keys=True)
        if key in registry[root]:
            raise ValueError('Pair fixture repeats a physical support pair')
        registry[root][key] = row
    return registry


def _candidate_measurement_inputs(candidate, tolerances):
    """Match the accepted oracle's selected-body rail/boundary consumer view."""
    body = candidate.corner_brace_body_evidence
    if body is None:
        raise ValueError('Canonical candidate requires physical body evidence')
    projected = _canonical_body_measurement_projection(body, tolerances)
    candidate.selected_rail_lines = tuple(t.supporting_line for t in projected.rail_tracks)
    candidate.boundary_lines = tuple(dict.fromkeys((*candidate.selected_rail_lines,
        *body.terminal_plate_evidence, *candidate.corner_brace_occluding_lines)))


def _refine_canonical_views(roles, tolerances, registered_bodies, refine):
    # The contact owner deep-copies candidates before this callback. Python id
    # cannot identify that staged copy. Require the complete registered frozen
    # body, not a signature prefix or an approximately matching geometry.
    originals = []
    for candidate in roles.get('corner_brace', ()):
        body = candidate.corner_brace_body_evidence
        if body is not None and any(body == original for original in registered_bodies):
            originals.append((candidate, body))
            candidate.corner_brace_body_evidence = _canonical_body_measurement_projection(body, tolerances)
    try:
        return refine(roles, tolerances)
    finally:
        for candidate, body in originals:
            candidate.corner_brace_body_evidence = body
