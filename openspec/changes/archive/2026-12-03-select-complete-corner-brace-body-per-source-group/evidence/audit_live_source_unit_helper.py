"""Read-only Stage B audit using actual source and live Workflow scope producers.

The convert boundary is observed before any formal recognition/Ownership. The
real Workflow prepares design/elevation facts and owns a live replay operation.
Only immutable admission facts from the fixed Stage A snapshot are borrowed.
"""
from collections import Counter
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from audit_live_unit_helper import admission
from capture_baseline import asset_paths, plain
from dxf_import.corner_brace_body_selection import _prove_corner_brace_body_units
from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.recognition import _corner_brace_visible_support_from_group
from dxf_import.review_workflow import DXFReviewWorkflow


class AuditFinished(BaseException):
    pass


def main():
    home = Path(__file__).resolve().parent
    result = {}
    for stem in sys.argv[1:] or ('y1a', 'y29-first', 'y05-third', 'y05-first'):
        before = json.load(gzip.open(home / 'before' / f'{stem}-root-ledger.json.gz', 'rt', encoding='utf8'))
        expected = {key: row for key, row in before.items() if row['route'] == 'canonical'}
        path = asset_paths()[stem]
        original_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        reference_summary = json.loads((home / 'before' / f'{stem}-summary.json').read_text(encoding='utf8'))
        assert original_hash == reference_summary['source_sha256'], (stem, 'source snapshot changed')
        importer = DXFImporter(path).read()
        reverse = {label: usage for usage, label in USAGE_LABELS.items()}
        mapping = {layer: reverse[label] for layer, label in default_layer_mapping_for_file(path).items()
                   if layer in importer.layer_names}
        workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
        rows = []

        def observe_convert(**kwargs):
            contexts = kwargs['_corner_brace_scope_context']
            owner = kwargs['_corner_brace_trace_sink']
            assert owner.active and owner.source_fingerprint == importer.source_fingerprint
            groups = tuple(group for layer, role in mapping.items() if role == 'corner_brace'
                           for group in importer._geometry_groups('corner_brace', layer,
                               importer.entities_on_layer(layer), [], [], _scope_usages=mapping))
            actual = {group.key: group for group in groups}
            assert set(expected) <= set(actual), (stem, sorted(set(expected) - set(actual)))
            for key, reference in expected.items():
                group = actual[key]
                context = next(item for item in contexts if item.root_key == key)
                assert plain(context) == reference['context'], (key, 'scope context changed')
                bundle, reasons = _corner_brace_visible_support_from_group(group, contexts)
                if bundle is not None or set(reasons) <= {'style_unresolved', 'distinct_scope_partitions'}:
                    tolerant, _ = _tolerant_support_bundle_from_group(group, contexts, owner=owner)
                    if tolerant is not None and (bundle is None or tolerant.supports != bundle.supports):
                        bundle = tolerant
                assert bundle is not None, (key, reasons)
                geometry = _build_canonical_geometry(key, tuple(sorted(group.handles)), bundle.supports,
                                                     importer.tolerances)
                original_geometry = plain(geometry)
                assert original_geometry == reference['geometry'], (key, 'complete geometry changed')
                evidence = tuple(map(admission, reference['admissions']))
                assert plain(evidence) == reference['admissions'], (key, 'typed admission facts changed')
                helper_started = time.perf_counter()
                plan = _prove_corner_brace_body_units(geometry, bundle, context, evidence, importer.tolerances)
                helper_elapsed = time.perf_counter() - helper_started
                assert plain(geometry) == original_geometry, (key, 'helper mutated geometry')
                assert all(set(unit.raw_indices) <= set(range(len(bundle.raw))) for unit in plan.units)
                assigned = set().union(*(set(unit.raw_indices) for unit in plan.units))
                source_mapping = {}
                for source, support in zip(geometry.sources, bundle.supports):
                    indices = {i for atom in support.atoms for i in atom.raw_indices}
                    projection = getattr(bundle, 'projection', None)
                    if projection is not None:
                        representative = projection.exact_supports.index(support)
                        indices.update(p.raw_index for p in projection.raw_projections
                                       if p.representative_index == representative)
                    source_mapping[source.id] = tuple(sorted(indices))
                for unit in plan.units:
                    assert all(set(source_mapping[sid]) <= set(unit.raw_indices) for sid in unit.source_ids)
                rows.append({
                    'root': key, 'plan': asdict(plan), 'raw_fragment_count': len(bundle.raw),
                    'physical_support_count': len(bundle.supports),
                    'raw_alias_contributors_covered': len(assigned),
                    'unassigned_raw_indices': sorted(set(range(len(bundle.raw))) - assigned),
                    'all_geometry_unchanged': True, 'original_context_unchanged': True,
                    'body_count': len(geometry.bodies), 'admission_count': len(evidence),
                    'admission_records_are_frozen_and_exact': True,
                    'isolated_helper_elapsed_seconds': helper_elapsed,
                    'source_raw_indices': source_mapping,
                })
                if len(rows) % 16 == 0:
                    print(json.dumps({'asset': stem, 'roots_checked': len(rows),
                                      'expected_roots': len(expected)}), flush=True)
            raise AuditFinished()

        with patch.object(importer, 'convert', observe_convert):
            try:
                workflow.recognize(mapping)
            except AuditFinished:
                pass
            else:
                raise AssertionError('Audit did not stop before formal recognition')
        assert workflow.world_result is None
        assert hashlib.sha256(path.read_bytes()).hexdigest() == original_hash
        assert len(rows) == len(expected)
        summary = {
            'canonical_roots': len(rows),
            'proved_roots': sum(bool(row['plan']['units']) and not row['plan']['reasons'] for row in rows),
            'units': sum(len(row['plan']['units']) for row in rows),
            'cross_unit_bodies': sum(len(row['plan']['cross_unit_signatures']) for row in rows),
            'all_geometry_unchanged': all(row['all_geometry_unchanged'] for row in rows),
            'all_admissions_frozen_and_exact': all(row['admission_records_are_frozen_and_exact'] for row in rows),
            'legacy_roots_not_processed': sum(row['route'] != 'canonical' for row in before.values()),
            'proof_distribution': {str(key): count for key, count in Counter(
                (len(row['plan']['units']), tuple(row['plan']['reasons'])) for row in rows).items()},
        }
        result[stem] = {'summary': summary, 'roots': rows, 'source_sha256': original_hash,
                        'formal_recognition_or_ownership_executed': False}
        print(json.dumps({'asset': stem, **summary}), flush=True)
        (home / 'planned' / 'stage-b-live-source-helper-audit.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
