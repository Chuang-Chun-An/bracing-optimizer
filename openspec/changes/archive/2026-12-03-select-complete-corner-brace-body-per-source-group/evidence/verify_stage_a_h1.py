"""Verify Stage A preserves the archived B1 H1 geometry, without changing inputs."""
from pathlib import Path
import gzip,json
p=Path(__file__).resolve().parent
archive=p.parents[1]/'archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/after'
with gzip.open(p/'before/y05-third-root-ledger.json.gz','rt',encoding='utf-8') as s:roots=json.load(s)
restored=json.loads((archive/'y05-h1-restoration.json').read_text(encoding='utf-8'))
summary=json.loads((p/'planned/y05-counterfactual-summary.json').read_text(encoding='utf-8'))
rows=[]
for entry in restored:
 root=entry['root']
 if not root.startswith('corner_brace:'):root='corner_brace:'+root
 geometry=roots[root]['geometry']
 tracks={t['id']:t for t in geometry['tracks']}
 bodies={b['signature'] for b in geometry['bodies']}
 row={'root':root,'restored_track_ids':[r['track_id'] for r in entry['restored_tracks']],
      'restored_tracks_present':all(r['track_id'] in tracks for r in entry['restored_tracks']),
      'outer_cross_bodies_present':all(b['signature'] in bodies for b in entry['outer_cross_bodies']),
      'all_projected_body_facts_preserved':summary['structured_exact_to_approved_reference'],
      'no_admission_fact_changed':not summary['admission_changed']}
 assert all(row[k] for k in ('restored_tracks_present','outer_cross_bodies_present','all_projected_body_facts_preserved','no_admission_fact_changed')),row
 rows.append(row)
assert len(rows)==8
(p/'planned/y05-h1-preservation.json').write_text(json.dumps({'h1_roots':8,'all_pass':True,'rows':rows},indent=2),encoding='utf-8')
print(json.dumps({'h1_roots':8,'all_pass':True}))

