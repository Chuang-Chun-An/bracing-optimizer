"""Read-only actual 18B0 metadata validation, stopped before formal recognition.

Fresh Importer primitives and Workflow scope produce the source audit. Frozen
unchanged Stage A admission facts are borrowed only for the pure unit helper;
this probe neither grants live admission nor claims formal acceptance anew.
"""
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from audit_live_unit_helper import admission
from capture_baseline import asset_paths, plain
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_body_disposition import project_corner_brace_body_dispositions
from dxf_import.corner_brace_body_ranking import _rank_corner_brace_body_units
from dxf_import.corner_brace_body_selection import _prove_corner_brace_body_units
from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.models import DXFImportResult
from dxf_import.review_workflow import DXFReviewWorkflow


class MetadataComplete(BaseException):
    pass


def main():
    home = Path(__file__).resolve().parent
    root = 'corner_brace:18B0'
    before = json.load(gzip.open(home / 'before/y05-third-root-ledger.json.gz', 'rt', encoding='utf8'))[root]
    path = asset_paths()['y05-third']
    source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    importer = DXFImporter(path).read()
    reverse = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {layer: reverse[label] for layer, label in default_layer_mapping_for_file(path).items()
               if layer in importer.layer_names}
    workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
    captured = {}

    def inspect(**kwargs):
        contexts, owner = kwargs['_corner_brace_scope_context'], kwargs['_corner_brace_trace_sink']
        groups = tuple(group for layer, role in mapping.items() if role == 'corner_brace'
                       for group in importer._geometry_groups('corner_brace', layer,
                           importer.entities_on_layer(layer), [], [], _scope_usages=mapping))
        group = next(group for group in groups if group.key == root)
        context = next(context for context in contexts if context.root_key == root)
        bundle, reasons = _tolerant_support_bundle_from_group(group, contexts, owner=owner)
        assert bundle is not None and not reasons
        geometry = _build_canonical_geometry(root, tuple(sorted(group.handles)), bundle.supports,
                                             importer.tolerances)
        assert plain(geometry) == before['geometry']
        assert plain(context) == before['context']
        admissions = tuple(map(admission, before['admissions']))
        assert plain(admissions) == before['admissions']
        plan = _prove_corner_brace_body_units(geometry, bundle, context, admissions, importer.tolerances)
        ranking = _rank_corner_brace_body_units(geometry, plan, admissions)
        by_signature = {row.body_signature: row for row in admissions}
        candidates = tuple(SimpleNamespace(
            corner_brace_body_evidence=body,
            corner_brace_admission_evidence=by_signature[body.signature],
        ) for body in geometry.bodies)
        with _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation._attach_body_dispositions(candidates, plan, ranking, geometry, bundle)
            rows = tuple(candidate.corner_brace_body_disposition for candidate in candidates)
            result = DXFImportResult('metadata-probe-only.dxf', (), {}, (), (), (), (), (), (), {},
                                    corner_brace_body_evidence=geometry.bodies,
                                    _corner_brace_admission_evidence=admissions,
                                    _corner_brace_body_dispositions=rows)
        assert not operation.active or not operation._roots
        captured.update(owner=owner, operation=operation, result=result, ranking=ranking,
                        geometry=geometry, bundle=bundle)
        raise MetadataComplete()

    with patch.object(importer, 'convert', inspect):
        try:
            workflow.recognize(mapping)
        except MetadataComplete:
            pass
        else:
            raise AssertionError('Probe did not stop before formal recognition')
    assert not captured['owner'].active and not captured['operation'].active
    assert not captured['operation']._roots and not captured['owner']._views
    result = captured['result']
    rows = result._corner_brace_body_dispositions
    audit = rows[0].source_audit
    assert len(rows) == 31 and all(row.source_audit is audit for row in rows)
    assert len(audit.raw_source_refs) == 140 and len(audit.source_raw_indices) == 32
    assert len(audit.units) == 1 and len(audit.units[0].raw_indices) == 140
    assert audit.units[0].principal_support_ids == ('GEOMETRY:00000008', 'GEOMETRY:00000018')
    proposed, = captured['ranking'].proposed_signatures
    selected = next(row for row in rows if row.body_signature == proposed)
    expected = {
        'GEOMETRY:00000005': (90, 93), 'GEOMETRY:00000008': (119, 120, 121, 122),
        'GEOMETRY:00000009': (133, 134), 'GEOMETRY:00000018': (116, 117, 118, 123),
        'GEOMETRY:00000019': (136, 137), 'GEOMETRY:00000020': (91, 92),
    }
    actual = {key: dict(audit.source_raw_indices)[key] for side in selected.selected_source_ids for key in side}
    assert actual == expected
    raw119 = audit.raw_source_refs[119]
    assert (raw119.raw_id, raw119.leaf_handle, raw119.instance_path) == (
        '18B0:119:0', '1896', ('18B0', '1896'))
    projected = project_corner_brace_body_dispositions(result)
    projected_selected = next(row for row in projected if row['body_signature'] == proposed)
    assert projected_selected['source_audit'] == asdict(audit)
    assert json.loads(json.dumps(projected_selected))['source_audit']['raw_source_refs'][119]['leaf_handle'] == '1896'
    assert plain(captured['geometry']) == before['geometry']
    assert plain(result._corner_brace_admission_evidence) == before['admissions']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == source_hash
    output = {
        'root': root, 'source_sha256': source_hash,
        'metadata_only_delta': True, 'production_source_authority_or_geometry_changed': False,
        'formal_recognition_or_ownership_rerun': False,
        'both_operations_exited_and_cleared': True,
        'bodies_and_admissions_unchanged': True,
        'body_count': len(rows), 'root_audit_shared_by_all_dispositions': True,
        'selected_source_ids': selected.selected_source_ids, 'selected_source_raw_indices': actual,
        'raw119': asdict(raw119), 'source_audit': asdict(audit),
        'standalone_projector_after_cleanup_matches_runtime_summary': True,
        'original_stop_diagnostic_payloads_retained': all(
            row.original_diagnostic is not None for row in rows if not row.admission.admitted),
        'limit': 'Fresh actual source/scope with frozen unchanged admissions; does not repeat whole-asset formal capture or the full repository suite.',
    }
    (home / 'g4-runtime-source-audit-18b0.json').write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({key: value for key, value in output.items() if key != 'source_audit'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
