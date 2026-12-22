"""Read-only source/Body membership audit over Stage A captured ledgers."""
from collections import Counter
from fractions import Fraction
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from dxf_import.corner_brace_visible_support import _exact_interval
from dxf_import.corner_brace_end_plate_geometry import finite_junctions


def components(lines):
    parent = list(range(len(lines)))
    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index
    endpoints = {}
    for index, line in enumerate(lines):
        for point in line:
            if point in endpoints:
                parent[find(index)] = find(endpoints[point])
            endpoints[point] = index
    for first, line in enumerate(lines):
        for second in range(first):
            if find(first) != find(second) and finite_junctions(line, lines[second]):
                parent[find(first)] = find(second)
    groups = {}
    for index in range(len(lines)):
        groups.setdefault(find(index), []).append(index)
    return tuple(sorted((tuple(part) for part in groups.values()), key=lambda part: (-len(part), part)))


def audit(root):
    bundle = root['bundle']
    raw = bundle.get('raw', bundle.get('projection', {}).get('raw'))
    projection = bundle.get('projection', {})
    supports = bundle.get('supports')
    if supports is None:
        supports = [projection['exact_supports'][i] for i in projection['representative_indices']]
    lines = tuple(tuple(tuple(p) for p in row['line']) for row in raw)
    parts = components(lines)
    membership = {index: part for part, indices in enumerate(parts) for index in indices}
    support_parts = {}
    support_raw = {}
    for source in root['geometry']['sources']:
        key, lo, hi = _exact_interval(tuple(tuple(p) for p in source['line']))
        matched = [s for s in supports if tuple(s['line_key']) == key
                   and Fraction(s['start']) == lo and Fraction(s['end']) == hi]
        assert len(matched) == 1, source
        indices = {index for atom in matched[0]['atoms'] for index in atom['raw_indices']}
        if projection:
            representative_index = projection['exact_supports'].index(matched[0])
            indices.update(row['raw_index'] for row in projection['raw_projections']
                           if row['representative_index'] == representative_index)
        support_parts[source['id']] = sorted({membership[index] for index in indices})
        support_raw[source['id']] = sorted(indices)
    ads = {row['body_signature']: row for row in root['admissions']}
    bodies = []
    for body in root['geometry']['bodies']:
        sides = [sorted({part for fragment in track['fragments'] for part in support_parts[fragment['id']]})
                 for track in body['rail_tracks']]
        bodies.append({
            'signature': body['signature'], 'width': body['rail_separation_mm'],
            'midline': body['midline'], 'direction': body['canonical_direction'],
            'admitted': ads[body['signature']]['admitted'],
            'stop_reasons': ads[body['signature']]['rejection_reasons'],
            'side_components': sides,
            'side_supports': [[f['id'] for f in track['fragments']] for track in body['rail_tracks']],
            'source_indices': sorted({index for f in body['fragments'] for index in support_raw[f['id']]}),
            'all_components': sorted(set(sides[0]) | set(sides[1])),
        })
    return {'root': root['root'], 'raw_count': len(raw), 'components': parts,
            'support_components': support_parts, 'support_raw_indices': support_raw,
            'bodies': bodies}


def main():
    home = Path(__file__).resolve().parent
    result = {}
    for stem in sys.argv[1:] or ('y1a', 'y05-third'):
        source = home / 'before' / f'{stem}-root-ledger.json.gz'
        if not source.exists():
            continue
        roots = json.load(gzip.open(source, 'rt', encoding='utf8'))
        rows = [audit(root) for root in roots.values() if root['route'] == 'canonical']
        result[stem] = rows
        counts = Counter(('admitted' if body['admitted'] else 'stopped', len(body['all_components']))
                         for row in rows for body in row['bodies'])
        print(stem, len(rows), str(counts))
        print(json.dumps(rows[0], ensure_ascii=True) if stem == 'y1a' else '')
    target = home / 'planned' / 'candidate-source-membership-audit.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
