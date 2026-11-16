import json
import pickle
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH


def main():
    importer = DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
    roles = {
        layer: DXFImportDialog.USE_TO_ROLE[label]
        for layer, label in default_layer_mapping_for_file(Y05_THIRD_FLOOR_DXF_PATH).items()
        if layer in importer.layer_names
    }
    result = importer.convert(layer_roles=roles)
    output = Path('tmp/y05_third_corner_diagnosis')
    output.mkdir(exist_ok=True)
    with (output / 'result.pkl').open('wb') as stream:
        pickle.dump(result, stream)
    report = {
        'roles': roles,
        'counts': {name: len(getattr(result, name)) for name in (
            'walers', 'struts', 'braces', 'corner_braces', 'corner_brace_body_evidence',
            'corner_brace_relationship_assessments', 'corner_brace_connections')},
        'source_counts': dict(Counter((s.layer, s.entity_type) for s in () )),
        'message_counts': dict(Counter(m.code for m in result.messages)),
        'corner_messages': [asdict(m) for m in result.messages if m.role == 'corner_brace'],
        'bodies': [asdict(b) for b in result.corner_brace_body_evidence],
        'assessments': [asdict(a) for a in result.corner_brace_relationship_assessments],
    }
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('bodies', 'assessments')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
