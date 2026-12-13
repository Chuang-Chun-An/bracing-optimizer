"""Isolated consumer projection over the formal unified-core caller."""
from dataclasses import replace

from dxf_import.recognition import _corner_brace_physical_target


def physical_owner_projection(world, views):
    bodies = {}
    for body in world.corner_brace_body_evidence:
        matches = tuple(v for v in views if v.root_key == body.group_key)
        if len(matches) != 1:
            raise AssertionError('Fixture requires a unique actual Importer root view')
        view = matches[0]
        signature = _corner_brace_physical_target(body, scope_identity=(
            view.source_fingerprint, view.root_key, view.context.authority,
            dict(view.context.proofs)['authority'])).signature
        bodies[body.signature] = replace(body, signature=signature)
    def relation(r):
        return replace(r, body_signature=bodies[r.body_signature].signature) if r.body_signature in bodies else r
    return replace(world, corner_brace_body_evidence=tuple(bodies[b.signature] for b in world.corner_brace_body_evidence),
        corner_brace_relationship_assessments=tuple(relation(r) for r in world.corner_brace_relationship_assessments),
        corner_braces=tuple(replace(m, body_geometry_evidence=bodies[m.body_geometry_evidence.signature],
            relationship_assessment=relation(m.relationship_assessment)) for m in world.corner_braces))


def real_Y1A_transition(*, excluded_sources=(), _test_tokens=None):
    """Return per-record actual-operation evidence through the unified core."""
    import copy
    from contextlib import ExitStack
    from dataclasses import asdict
    from unittest.mock import patch
    from .corner_brace_review_fixtures import load_fixture
    from .sample_dxf_assets import Y1A_DXF_PATH
    from dxf_import.importer import DXFImporter
    from dxf_import.review_workflow import DXFReviewWorkflow
    from dxf_import.member_elevations import MemberElevations, elevation_identity
    from dxf_import.corner_brace_elevation import _produce_corner_brace_elevation_bindings
    saved = next(r['state'] for r in load_fixture('saved-review-corpus.json.gz')
        if r['label'] == 'project_cases/Y1A圍令重跑驗證_20261023/project.json')
    original = copy.deepcopy(saved)
    importer = DXFImporter(Y1A_DXF_PATH); importer.read()
    workflow = DXFReviewWorkflow(importer, Y1A_DXF_PATH, initial_state=saved)
    rows, excluded_rows, owners, borrowed = [], [], [], []
    def observe(current, records, **kwargs):
        operation = kwargs['_operation']; owners.append(operation)
        if _test_tokens is not None:
            _test_tokens.append(operation.token)
        assert operation.active
        output = _produce_corner_brace_elevation_bindings(physical_owner_projection(current, kwargs['_current_views']), records, **kwargs)
        state = MemberElevations(saved['center_elevations']); state.reconcile(output, rebuilt=True)
        aliases = dict(output.source_elevation_bindings)
        for record in records:
            if record.role != 'corner_brace':
                continue
            owner = aliases.get(record.identity)
            if record.source_identity in {s.identity for s in excluded_sources}:
                assert owner is None
                retained=state.records[record.identity]
                assert retained.value_mm==record.value_mm and retained.status=='dormant'
                excluded_rows.append(dict(original_record=asdict(record),retained_record=asdict(retained),alias_produced=False))
                continue
            assert owner is not None, record.identity
            member, = tuple(m for m in output.corner_braces if elevation_identity('corner_brace', m) == owner)
            assert state.records[owner] == replace(record, identity=owner)
            assert state.source_bindings[record.identity] == owner
            assert state.reading('corner_brace', member.id).value_mm == record.value_mm
            view, = tuple(v for v in kwargs['_current_views'] if v.root_key == member.body_geometry_evidence.group_key)
            assert view.context.authority == 'protected' and not view.decision.proved
            rows.append(dict(legacy_owner=record.identity, current_owner=owner,
                physical_target=member.body_geometry_evidence.signature, relationship=asdict(member.relationship_assessment),
                original_record=asdict(record), after_record=asdict(state.records[owner]), alias_source='DXFImportResult.source_elevation_bindings',
                provenance=dict(root=view.root_key, authority=view.context.authority,
                    raw=tuple(asdict(r) for r in view.raw), atomic_coverage=tuple(asdict(i) for i in view.intervals)),
                accepted=True, reason='unique exact finite body, explicit relationship, actual operation provenance'))
        # Only test-side locals retain borrowed views after closure, to verify
        # rejection. They are never assigned to Workflow/result/serializer.
        borrowed.append((output, tuple(records), kwargs))
        return _produce_corner_brace_elevation_bindings(current, records, **kwargs)
    with ExitStack() as stack:
        spies = [stack.enter_context(patch(p, side_effect=AssertionError('retired corner-brace recognizer called'))) for p in (
            'dxf_import.recognition._corner_brace_candidates_from_group',
            'dxf_import.corner_brace_recognition.build_corner_brace_body_hypotheses',
            'dxf_import.corner_brace_recognition._terminal_plates')]
        stack.enter_context(patch('dxf_import.corner_brace_elevation._produce_corner_brace_elevation_bindings', observe))
        result, _ = workflow._recognize_staged(excluded_sources, layer_roles=saved['layer_classification'])
    assert len(rows)+len(excluded_rows) == 52 and saved == original
    assert all(not o.active and not o._views for o in owners)
    for output, records, kwargs in borrowed:
        clean = replace(output, source_elevation_bindings=result.source_elevation_bindings)
        rejected = _produce_corner_brace_elevation_bindings(clean, records, **kwargs)
        assert rejected.source_elevation_bindings == clean.source_elevation_bindings
    return dict(rows=rows, excluded_rows=excluded_rows,subjects=52, retired_calls=tuple(s.call_count for s in spies),
        saved_payload_unchanged=True, expired_operation_rejected=True, formal_route='canonical',
        projection='isolated consumer physical identity using actual Importer trace')
