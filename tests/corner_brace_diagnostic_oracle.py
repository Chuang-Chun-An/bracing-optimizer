"""Isolated Stage F replay from shipped DXF/JSON; never a formal route switch.

All-root canonical geometry is an oracle counterfactual, distinct from actual
scope eligibility. No historical Python/pickle/evidence directory is imported.
"""
from collections import Counter
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, replace
import gzip
import hashlib
import json
from pathlib import Path
import math
from unittest.mock import patch

from dxf_import.corner_brace_diagnostics import _isolate_canonical_corner_candidates, _physical_body_order
from dxf_import.corner_brace_recognition import (
    _build_canonical_geometry, _canonical_finite_ownership, _canonical_body_measurement_projection,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_canonical_terminal import ownership_expected_projection, ownership_projection
from tests.corner_brace_review_fixtures import load_canonical_review, load_fixture
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH
import dxf_import.recognition as recognition
import dxf_import.importer as importer_module

FIXTURES = Path(__file__).parent / 'fixtures/corner_brace_visible_support'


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


def read_core(name):
    with gzip.open(FIXTURES / name, 'rt', encoding='utf8') as stream:
        return json.load(stream)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
        ensure_ascii=False).encode('utf8')).hexdigest()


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


def run_canonical_diagnostic_oracle():
    """Fresh B-D computation + unchanged engineering pipeline + new F consumer."""
    expected_roots = {r['root']: r for r in read_core('roots.json.gz')}
    expected_ownership = read_core('ownership-projection-v1.json.gz')['roots']
    provenance = read_core('proof-provenance-v1.json.gz')['roots']
    expected_pairs = _pair_registry(expected_roots, read_core('pairs.json.gz'))
    dispositions = {r['physical_support_hash']: r for r in read_core('body-delta.json.gz')}
    path = Y05_THIRD_FLOOR_DXF_PATH
    input_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    importer = DXFImporter(path).read()
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {layer: labels[label] for layer, label in default_layer_mapping_for_file(path).items()
               if layer in importer.layer_names}
    workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
    root_rows, events, canonical_candidates, body_names, registered_bodies = [], [], set(), {}, []
    original_root = recognition._corner_brace_candidates_from_group
    original_dedup = recognition._deduplicate_candidates
    original_refine = recognition._refine_corner_brace_axis_intersections

    def root(group, tolerances, **kwargs):
        if group.layer != 'S-BEAM':
            return original_root(group, tolerances, **kwargs)
        expected = expected_roots[group.key]
        source_rows = recognition._corner_brace_source_rows(group)
        raw = tuple(row[0] for row in source_rows)
        originals = tuple(dict(id=s.id, handle=s.source_handle, line=line,
            entity_type=primitive.entity_type, primitive_index=pi, segment_index=si)
            for s, pi, si, primitive, line in source_rows)
        assert digest(originals) == digest(provenance[group.key]['originals']), ('Raw source trace mismatch', group.key)
        supports = _supports_for_lines(tuple(s.line for s in raw))
        actual_lines = tuple(sorted(s.line for s in supports))
        assert actual_lines == tuple(sorted(tuple(tuple(tuple(p) for p in line)
            for line in expected['canonical_lines']))), ('Source input mismatch', group.key)
        # The portable B-D proof table describes canonical-carrier computation
        # inputs, whose atom indices differ from the original fragment table.
        # Reuse that exact input boundary; retain the separately verified raw
        # bridge above. Never interpret a raw index as a carrier index.
        supports = _supports_for_lines(actual_lines)
        geometry = _build_canonical_geometry(group.key, tuple(sorted(group.handles)), supports, tolerances)
        pair_names = set()
        body_dispositions = {}
        for pair in geometry.pairs:
            key = json.dumps(pair.physical_support, sort_keys=True)
            assert key not in pair_names and key in expected_pairs[group.key], ('Pair membership', group.key)
            pair_names.add(key)
            expected_pair = expected_pairs[group.key][key]
            actual_pair = dict(root=pair.root_key, physical_support=pair.physical_support,
                root_track_directions=pair.root_track_directions, reason=pair.reason)
            if pair.measurement is not None:
                m = pair.measurement
                actual_pair.update(frame_representative=m.representative, frame_direction=m.direction,
                    frame_normal=m.normal, offsets=m.offsets, width=m.width,
                    selected_max_continuous_length=math.dist(*m.representative), selected_seed_rechecked=False)
            for field, value in actual_pair.items():
                assert json.loads(json.dumps(value)) == expected_pair[field], ('Pair field', group.key, key, field)
            if pair.reason == 'retained_body_hypothesis':
                subject = digest(pair.physical_support)
                assert subject in dispositions, ('Unapproved hypothesis', group.key, subject)
                body_dispositions[subject] = dispositions[subject]['disposition']
        assert pair_names == set(expected_pairs[group.key]), ('Missing pair', group.key)
        computation = _canonical_finite_ownership(geometry, supports, tolerances)
        # Full physical proof namespace normalization already accepted in B-D.
        actual_proof = ownership_projection(computation.assessment, provenance[group.key], computation=computation)
        expected_proof = ownership_expected_projection(expected_ownership[group.key], provenance[group.key])
        assert actual_proof == expected_proof, ('Ownership proof changed', group.key)
        with patch.object(recognition, '_corner_brace_source_rows', return_value=tuple((s,) for s in computation.sources)), \
             patch.object(recognition, 'build_corner_brace_body_hypotheses', return_value=computation.bodies), \
             patch.object(recognition, 'classify_corner_brace_end_plates', return_value=computation.assessment):
            candidates, messages = original_root(group, tolerances, **kwargs)
        for candidate in candidates:
            canonical_candidates.add(id(candidate))
            body = candidate.corner_brace_body_evidence
            registered_bodies.append(body)
            _candidate_measurement_inputs(candidate, tolerances)
            body_names[body.signature] = _physical_body_order(body)[1]
        # This records actual status, never upgrades a scope or calls a formal
        # guarded core entry point. The oracle intentionally exercises all149.
        root_rows.append(dict(root=group.key, actual_scope_proved=group.scope_evidence.proved,
            original_raw_trace_sha256=digest(originals), original_raw_count=len(originals),
            actual_fallback_reasons=group.scope_evidence.reasons,
            pairs=len(geometry.pairs), tracks=len(geometry.tracks), raw_bodies=len(geometry.bodies),
            verified_pairs=len(pair_names), hypothesis_dispositions=body_dispositions,
            retained=len(computation.assessment.retained_bodies), suppressed=computation.assessment.suppressed_body_signatures,
            selected=len(computation.selected_bodies), ambiguous=computation.ambiguous,
            components=tuple(asdict(c) for c in computation.assessment.components),
            complete_physical_proof_sha256=digest(actual_proof),
            terminal_cuts=tuple((sig, tuple(asdict(c) for c in cuts)) for sig, cuts in computation.terminal_cuts),
            bodies=tuple(dict(physical_subject=_physical_body_order(b)[1], width=b.rail_separation_mm,
                midline=b.midline, direction=b.canonical_direction, normal=b.canonical_normal,
                terminal=b.terminal_plate_evidence) for b in computation.bodies)))
        if len(root_rows) % 25 == 0:
            print('Canonical oracle physical proofs:', len(root_rows), '/149', flush=True)
        return candidates, messages

    def dedup(candidates, role, tolerances, elevation_context=None, *, _corner_events=None):
        if role != 'corner_brace':
            return original_dedup(candidates, role, tolerances, elevation_context=elevation_context)
        canonical = tuple(c for c in candidates if id(c) in canonical_candidates)
        legacy = tuple(c for c in candidates if id(c) not in canonical_candidates)
        kept, messages = original_dedup(legacy, role, tolerances,
            elevation_context=elevation_context, _corner_events=_corner_events)
        isolated, isolated_messages = _isolate_canonical_corner_candidates(canonical, tolerances,
            scope_identity=('isolated-full-canonical-oracle',), elevation_context=elevation_context, _events=events)
        values = sorted((*kept, *isolated), key=lambda c: (c.corner_brace_group_key,
            _physical_body_order(c.corner_brace_body_evidence)[1] if id(c) in canonical_candidates
                else c.corner_brace_body_evidence.signature if c.corner_brace_body_evidence else '', c.start, c.end))
        return values, [*messages, *isolated_messages]

    def refine(roles, tolerances):
        return _refine_canonical_views(roles, tolerances, tuple(registered_bodies), original_refine)

    with ExitStack() as stack:
        stack.enter_context(_oracle_candidate_dispatch(root, deduplicate=dedup))
        # The retired oracle is defined only in recognition; Importer no longer
        # re-exports it after the formal F 6.1 dispatch retirement.
        stack.enter_context(patch.object(
            recognition, '_corner_brace_candidates_from_group', root,
        ))
        # Only the Importer's consumer is substituted. The product observer's
        # recognition._deduplicate_candidates remains the real generic producer,
        # so copied candidates never recurse through the fixture dispatch.
        stack.enter_context(patch.object(importer_module, '_deduplicate_candidates', dedup))
        stack.enter_context(patch.object(recognition, '_refine_corner_brace_axis_intersections', refine))
        workflow.recognize(mapping)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == input_sha
    assert len(root_rows) == len({r['root'] for r in root_rows}) == 149
    return dict(workflow=workflow, roots=root_rows, events=tuple(events), body_names=body_names,
        input_sha256=input_sha, formal_route_activated=False, oracle_only=True)


def diagnostic_rows(replay):
    """Unique exact physical subjects, retaining full text and arguments.

    Only an explicitly proven body namespace reference is projected; no text
    heuristics, tuple-index pairing, tolerance, filtering or dropped field.
    """
    # Body references are the only namespace spelling introduced by B-D.
    names = replay['body_names']
    world = replay['workflow'].world_result
    result = []
    for index, message in enumerate(world.messages):
        text = message.message
        physical = None
        for signature, subject in names.items():
            marker = 'body_signature=' + signature
            if marker in text:
                assert physical is None, 'Multiple unmatched physical body subjects'
                physical = subject
                text = text.replace(marker, 'body_signature=' + subject)
        result.append(dict(index=index, diagnostic=asdict(message), engineering_text=text,
            physical_body_subject=physical))
    return result


def canonical_expected():
    return load_fixture('B2-diagnostics-fulltext-owner-order.json.gz')['D3']
