"""Inspect the actual elevation dropdown for a fresh Y1A recognition."""
from collections import Counter
from dataclasses import asdict
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.member_elevations import ROLE_COLLECTIONS, elevation_identity
from dxf_import.review_workflow import DXFReviewWorkflow

path = ROOT / 'assets/sample_dxf/Y1A擋土支撐簡化版.dxf'
out = Path(__file__).resolve().parent
importer = DXFImporter(path).read()
reverse_usage = {value: key for key, value in USAGE_LABELS.items()}
roles = {layer: reverse_usage[label] for layer, label in default_layer_mapping_for_file(path).items()
         if layer in importer.layer_names}
print('Recognizing Y1A with built-in layer defaults...', flush=True)
session = DXFReviewWorkflow(importer, path)
session.recognize(roles)
state = session.member_elevations
result = session.world_result
formal = [(role, member) for role, collection in ROLE_COLLECTIONS.items()
          for member in getattr(result, collection)]
catalogue = {(role, member.id): member for role, member in result.source_member_catalogue}
rows = []
for subject in state.subjects:
    if not subject.catalogue_only:
        continue
    member = catalogue[subject.role, subject.member_id]
    owner_identity = state.source_bindings.get(subject.identity)
    owners = [m.id for role, m in formal
              if role == subject.role and elevation_identity(role, m) == owner_identity] if owner_identity else []
    overlaps = [{'member_id': m.id, 'identity': elevation_identity(role, m),
                 'source_handles': m.source_handles,
                 'recognition_method': m.recognition_method}
                for role, m in formal if role == subject.role and set(m.source_handles) & set(member.source_handles)]
    messages = [asdict(message) for message in result.messages
                if set(message.source_handles) & set(member.source_handles)]
    rows.append({
        'dropdown_label': f'{subject.source_identity}｜{subject.member_id}',
        'role': subject.role, 'source_identity': subject.source_identity,
        'source_handles': member.source_handles, 'source_layer': member.source_layer,
        'source_entity_types': member.source_entity_types,
        'source_start': member.start, 'source_end': member.end,
        'recognition_method': member.recognition_method,
        'elevation_mm': session.elevation(subject.role, subject.member_id).value_mm,
        'owner_identity': owner_identity, 'owner_member_ids': owners,
        'formal_members_sharing_handles': overlaps, 'messages': messages,
    })
summary = {
    'source_file': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
    'scenario': 'Fresh recognition; built-in Y1A layer mapping; no manual edits or exclusions.',
    'layer_roles': roles,
    'formal_counts': {role: len(getattr(result, collection)) for role, collection in ROLE_COLLECTIONS.items()},
    'catalogue_counts': dict(Counter(role for role, _ in result.source_member_catalogue)),
    'dropdown_counts': dict(Counter(row['role'] for row in rows)),
    'dropdown_total': len(rows),
    'owner_linked_count': sum(bool(row['owner_identity']) for row in rows),
    'sharing_formal_handles_count': sum(bool(row['formal_members_sharing_handles']) for row in rows),
    'dropdown_rows': rows,
}
(out / 'report.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
with (out / 'dropdown.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    fields = ['role', 'source_identity', 'source_layer', 'recognition_method', 'elevation_mm',
              'owner_identity', 'owner_member_ids', 'source_start', 'source_end']
    writer = csv.DictWriter(stream, fields, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)
print(json.dumps({key: value for key, value in summary.items() if key != 'dropdown_rows'}, ensure_ascii=False, indent=2))
for row in rows:
    print(json.dumps(row, ensure_ascii=False))
