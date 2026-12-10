from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))

import math
from fractions import Fraction
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.corner_brace_end_plate_geometry import finite_junctions
import dxf_import.corner_brace_recognition as cb
from dxf_import.models import GeometryTolerances
T=GeometryTolerances()
def raw_components(lines):
 rest=set(range(len(lines)));out=[]
 while rest:
  stack=[rest.pop()];part=[]
  while stack:
   i=stack.pop();part.append(i)
   found={j for j in rest if finite_junctions(lines[i],lines[j])}
   rest-=found;stack.extend(found)
  out.append(sorted(part))
 return sorted(out,key=lambda p:(-len(p),p))
def hull(points):
 p=sorted(set(tuple(Fraction(v) for v in q) for q in points))
 if len(p)<=1:return p
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 lower=[]
 for q in p:
  while len(lower)>=2 and cross(lower[-2],lower[-1],q)<=0:lower.pop()
  lower.append(q)
 upper=[]
 for q in reversed(p):
  while len(upper)>=2 and cross(upper[-2],upper[-1],q)<=0:upper.pop()
  upper.append(q)
 return lower[:-1]+upper[:-1]
def disjoint_hulls(a,b):
 for poly in (a,b):
  for p,q in zip(poly,poly[1:]+poly[:1]):
   n=(q[1]-p[1],p[0]-q[0])
   aa=[x*n[0]+y*n[1] for x,y in a];bb=[x*n[0]+y*n[1] for x,y in b]
   if max(aa)<min(bb) or max(bb)<min(aa):return True
 return False
def body_direction_angle(a,b):
 dot=abs(sum(x*y for x,y in zip(a.canonical_direction,b.canonical_direction)))
 return math.degrees(math.acos(min(1.,max(-1.,dot))))
def parallel_corridors_overlap(a,b,points_a,points_b):
 if body_direction_angle(a,b)>T.parallel_angle_tolerance_deg:return False
 for direction in (a.canonical_direction,b.canonical_direction):
  normal=(-direction[1],direction[0])
  # Exact binary64 projections; no additional overlap tolerance.
  n=tuple(Fraction(v) for v in normal)
  aa=[sum(Fraction(v)*w for v,w in zip(p,n)) for p in points_a]
  bb=[sum(Fraction(v)*w for v,w in zip(p,n)) for p in points_b]
  if max(min(aa),min(bb))<=min(max(aa),max(bb)):return True
 return False
def investigate_partition(lines,name='SYN'):
 parts=raw_components(lines)
 if len(parts)<2:return {'eligible_trial':False,'reasons':['one_contact_component'],'parts':[len(p) for p in parts]}
 root='corner_brace:'+name
 local=[]
 for part in parts:
  supports=_supports_for_lines(tuple(lines[i] for i in part))
  local.append(cb._build_canonical_geometry(root,(name,),supports,T))
 seeds=[i for i,g in enumerate(local) if len(g.bodies)==1]
 if len(seeds)<2:return {'eligible_trial':False,'reasons':['fewer_than_two_independently_single_body_parts'],'parts':[len(p) for p in parts],'local_bodies':[len(g.bodies) for g in local]}
 supports=_supports_for_lines(tuple(lines))
 whole=cb._build_canonical_geometry(root,(name,),supports,T)
 ordered=sorted(supports,key=lambda s:cb._support_geometry_key(s,None))
 rawpart={j:i for i,p in enumerate(parts) for j in p}
 pmap={f'GEOMETRY:{i:08d}':{rawpart[j] for a in s.atoms for j in a.raw_indices} for i,s in enumerate(ordered)}
 mixed=[]
 used_tracks={t.id for b in whole.bodies for t in b.rail_tracks}
 for track in whole.tracks:
  if track.id not in used_tracks:continue
  covered=set().union(*(pmap[f.id] for f in track.fragments))
  if len(covered)>1:mixed.append(sorted(covered))
 reasons=[]
 if mixed:reasons.append('Body_supporting_RailTrack_crosses_contact_parts')
 points={i:[p for j in parts[i] for p in lines[j]] for i in seeds}
 overlapping_hulls=[];parallel_overlap=[]
 for k,i in enumerate(seeds):
  for j in seeds[k+1:]:
   if not disjoint_hulls(hull(points[i]),hull(points[j])):overlapping_hulls.append([i,j])
   if parallel_corridors_overlap(local[i].bodies[0],local[j].bodies[0],points[i],points[j]):parallel_overlap.append([i,j])
 if overlapping_hulls:reasons.append('source_envelopes_not_separable')
 if parallel_overlap:reasons.append('parallel_body_corridors_overlap')
 return {'eligible_trial':not reasons,'reasons':reasons,'parts':[len(p) for p in parts],'local_bodies':[len(g.bodies) for g in local],
  'core_units':len(seeds),'remainder_segments':sum(len(parts[i]) for i in range(len(parts)) if i not in seeds),
  'mixed_track_count':len(mixed),'whole_bodies':len(whole.bodies),'overlapping_hulls':overlapping_hulls,'parallel_corridor_overlap':parallel_overlap}

from collections import Counter
def physical_body_key(b):
 return tuple(sorted(tuple(sorted(tuple(sorted(f.line)) for f in t.fragments)) for t in b.rail_tracks))
def selection_score(ad):
 if not ad.admitted:return None
 common=math.fsum(max(0.,min(a[1],b[1])-max(a[0],b[0])) for a in ad.visible_intervals[0] for b in ad.visible_intervals[1])
 return math.fsum(ad.visible_lengths_mm),common
def select_complete(ids,admap):
 entries=[(sid,selection_score(admap[sid])) for sid in ids if admap[sid].admitted]
 if not entries:return ()
 first=max(v[0] for sid,v in entries)
 tied=[(sid,v) for sid,v in entries if abs(v[0]-first)<=1e-6]
 second=max(v[1] for sid,v in tied)
 return tuple(sorted(sid for sid,v in tied if abs(v[1]-second)<=1e-6))
def single_core_witness(route,ads,tol):
 bodies=route.deferred.geometry.bodies;byad={a.body_signature:a for a in ads}
 good=[b for b in bodies if byad[b.signature].admitted]
 pairs=[]
 for b in good:
  ad=byad[b.signature]
  if min(ad.visible_lengths_mm)<=ad.visible_threshold_mm:continue
  start,end=sorted(sum(x*y for x,y in zip(p,b.canonical_direction)) for p in ad.finite_intersections)
  witnesses=[]
  for track in b.rail_tracks:
   side=[]
   for f in track.fragments:
    lo,hi=sorted(sum(x*y for x,y in zip(p,b.canonical_direction)) for p in f.line)
    if max(0.,min(hi,end)-max(lo,start))>ad.visible_threshold_mm:side.append(f.id)
   witnesses.append(side)
  if all(len(v)==1 for v in witnesses):pairs.append((tuple(sorted(v[0] for v in witnesses)),b))
 principal={p for p,b in pairs}
 if len(principal)!=1:return None,'principal_long_pair_not_unique_or_absent'
 chosen=next(iter(principal));anchor=set(chosen)
 if any(not(anchor & {f.id for f in b.fragments}) for b in good):return None,'admitted_body_without_principal_support'
 relation_keys={tuple((r.waler_source_handles,r.strut_source_handles,r.waler_subject) for r in byad[b.signature].relationships) for b in good}
 if len(relation_keys)!=1:return None,'different_active_member_relationships'
 representative=next(b for p,b in pairs if p==chosen)
 sources={s.id:s for s in route.deferred.geometry.sources}
 axis=representative.canonical_direction;normal=representative.canonical_normal
 intervals=[sorted(sum(x*y for x,y in zip(p,axis)) for p in sources[sid].line) for sid in chosen]
 lo=max(v[0] for v in intervals);hi=min(v[1] for v in intervals)
 if not lo<hi:return None,'principal_supports_have_no_common_interval'
 cut=(lo+hi)/2;cross=[]
 for source in sources.values():
  rr=sorted(sum(x*y for x,y in zip(p,axis)) for p in source.line)
  if not rr[0]<cut<rr[1]:continue
  direction=cb.canonical_direction(source.line)
  angle=math.degrees(math.acos(min(1.,abs(sum(x*y for x,y in zip(axis,direction))))))
  if angle>tol.parallel_angle_tolerance_deg:continue
  # An exact descriptive source section, not a physical merge tolerance.
  a,z=source.line
  ratio=(cut-sum(x*y for x,y in zip(a,axis)))/(sum((z[k]-a[k])*axis[k] for k in (0,1)))
  point=tuple(a[k]+ratio*(z[k]-a[k]) for k in (0,1))
  offset=sum(x*y for x,y in zip(point,normal))
  cross.append((source.id,offset))
 valid_pairs={tuple(sorted((a[0],b[0]))) for i,a in enumerate(cross) for b in cross[i+1:] if 250.<abs(a[1]-b[1])<=600.}
 if valid_pairs!={chosen}:return None,'central_section_has_other_width_valid_pairs'
 ids=tuple(b.signature for b in good)
 return (ids,),'single_principal_body_core'
def plan_scope(route,ads,tol):
 if route.route!='canonical':return None,'existing_noncanonical_route'
 d=route.deferred
 if not d or route.context.authority!='auto-only' or not route.context.complete:return None,'scope_authority_not_complete_auto'
 good={a.body_signature for a in ads if a.admitted}
 if not good:return None,'no_admitted_body'
 rawlines=tuple(r.line for r in route.bundle.raw)
 split=investigate_partition(rawlines,'INVESTIGATION')
 if split['eligible_trial']:
  parts=raw_components(rawlines);pindex={j:i for i,part in enumerate(parts) for j in part}
  matches={physical_body_key(b):b for b in d.geometry.bodies}
  groups=[];remainder=set();mapped=set()
  for i,part in enumerate(parts):
   supports=tuple(s for s in route.bundle.supports if {pindex[j] for a in s.atoms for j in a.raw_indices}=={i})
   local=cb._build_canonical_geometry(route.root,tuple(sorted(d.group.handles)),supports,tol)
   if len(local.bodies)==1:
    key=physical_body_key(local.bodies[0])
    if key not in matches:return None,'local_core_missing_from_original_root'
    original=matches[key]
    if local.bodies[0].midline!=original.midline or local.bodies[0].rail_separation_mm!=original.rail_separation_mm:return None,'local_core_measurement_changed'
    groups.append((original.signature,));mapped.add(original.signature)
   else:remainder.update(part)
  if remainder:
   supports=tuple(s for s in route.bundle.supports if {j for a in s.atoms for j in a.raw_indices}<=remainder)
   leftover=cb._build_canonical_geometry(route.root,tuple(sorted(d.group.handles)),supports,tol)
   for b in leftover.bodies:
    m=matches.get(physical_body_key(b))
    if m is not None and m.signature in good:return None,'unassigned_sources_have_admitted_body'
  return tuple(groups),'independent_source_components'
 if len(good)==1:return None,'one_admitted_body_keep_current_route'
 return single_core_witness(route,ads,tol)

import json,logging,time,hashlib,sys
from pathlib import Path
from dataclasses import asdict,fields,replace
from unittest.mock import patch
from dxf_import.importer import DXFImporter,default_layer_mapping_for_file
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_end_plate_ownership import _classify_cached
from tests.sample_dxf_assets import Y05_DXF_PATH,Y05_THIRD_FLOOR_DXF_PATH,Y29_FIRST_FLOOR_DXF_PATH,Y1A_DXF_PATH
logging.getLogger('ezdxf').setLevel(logging.ERROR)
paths=[Y05_THIRD_FLOOR_DXF_PATH,Y29_FIRST_FLOOR_DXF_PATH,Y1A_DXF_PATH,Y05_DXF_PATH]
protected=set(paths)
for folder in ('dxf_import','tests','openspec/specs'):
 protected.update(p for p in Path(folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.md','.json','.gz'))
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
original_activation=_CornerBraceRecognitionOperation.activate_deferred_roots
original_ownership=cb._canonical_finite_ownership
original_stopped=_CornerBraceRecognitionOperation._stopped_evidence
diagnostic_retirement=[]
def snapshot(route):
 d=route.deferred;c=route.computation
 return {'route':route.route,'geometry':d.geometry if d is not None else None,
   'admissions':route.admissions,'computation':c,'context':route.context}
def body_identity(b):
 return (b.source_handles,b.body_geometry_evidence.signature if b.body_geometry_evidence is not None else (b.world_start,b.world_end))
def run(path,trial):
 mode='trial' if trial else 'baseline';captured={};audit={};plans={};reasons=Counter();failures=[]
 imp=DXFImporter(path).read()
 def activate(op,roles,tol,*,elevation_context=None):
  if not trial:
   result=original_activation(op,roles,tol,elevation_context=elevation_context)
  else:
   for route in op.admission_routes:
    if route.route!='canonical':reasons['existing_noncanonical_route']+=1;continue
    ads=op._measure_admissions(route.deferred.geometry.bodies,roles,tol)
    groups,reason=plan_scope(route,ads,tol);reasons[reason]+=1
    if groups is None and reason=='one_admitted_body_keep_current_route':
     more,more_reason=single_core_witness(route,ads,tol)
     if more is not None:
      groups=more;reasons[reason]-=1;reason='single_principal_core_existing_single_winner';reasons[reason]+=1
    if groups is None:continue
    amap={a.body_signature:a for a in ads};wins=[];tied=False
    for ids in groups:
     selected=select_complete(ids,amap);tied|=len(selected)>1;wins.extend(selected)
    if tied:
     failures.append({'root':route.root,'reason':'score_tie_keep_original'});continue
    if not wins:continue
    plans[route.root]={'groups':groups,'reason':reason,'winners':tuple(wins),'admissions':ads}
   def compute(geometry,supports,tol,*,bundle=None):
    full=original_ownership(geometry,supports,tol,bundle=bundle)
    plan=plans.get(geometry.root_key)
    if plan is None:return full
    ids=set(plan['winners'])
    chosen=tuple(b for b in geometry.bodies if b.signature in ids)
    if len(chosen)!=len(ids):raise AssertionError('winner lost current admission')
    if chosen==geometry.bodies:
     active=full
    else:active=original_ownership(replace(geometry,bodies=chosen),supports,tol,bundle=bundle)
    if active.sources!=full.sources or active.pieces!=full.pieces:
     failures.append({'root':geometry.root_key,'reason':'source_partition_changed_keep_original'})
     return full
    original_byid={b.signature:b for b in full.bodies}
    for b in active.bodies:
     assert b==original_byid[b.signature],(geometry.root_key,'winner body changed')
    original_cuts=dict(full.terminal_cuts);active_cuts=dict(active.terminal_cuts)
    assert all(cuts==original_cuts[sid] for sid,cuts in active.terminal_cuts)
    original_outlines=tuple(o for o in full.assessment.outlines if o.host_signature in ids)
    assert original_outlines==active.assessment.outlines
    assert full.assessment.contour_count==active.assessment.contour_count
    # Keep the complete original body/cut ledger; use a separate active-host view.
    audit[geometry.root_key]={'full':full,'active':active,'plan':plan,
      'retired_admitted':tuple(b.signature for b in full.bodies if b.signature not in ids)}
    return replace(full,assessment=active.assessment,selected_bodies=active.selected_bodies,ambiguous=active.ambiguous)
   def stopped(group,sources,ownership,bodies,admissions,external):
    candidates,messages=original_stopped(group,sources,ownership,bodies,admissions,external)
    plan=plans.get(group.key)
    # Project only typed loser failures in a verified single-body scope.
    # No message-code/handle allowlist and no error filtering after recognition.
    if plan is None or len(plan['groups'])!=1 or not plan['reason'].startswith('single_principal'):return candidates,messages
    winners=set(plan['winners'])
    if {b.signature for b in ownership.retained_bodies}!=winners:return candidates,messages
    assert len(candidates)==len(messages)
    for candidate,message in zip(candidates,messages):
     ad=candidate.corner_brace_admission_evidence
     assert not ad.admitted and ad.body_signature not in winners
     assert ad.group_key==group.key
     diagnostic_retirement.append({'body':ad.body_signature,'root':group.key,'admission':ad,'original_message':message})
    return candidates,[]
   with patch.object(cb,'_canonical_finite_ownership',compute),patch.object(_CornerBraceRecognitionOperation,'_stopped_evidence',staticmethod(stopped)):
    result=original_activation(op,roles,tol,elevation_context=elevation_context)
  for route in op.admission_routes:captured[route.root]=snapshot(route)
  return result
 reverse={v:k for k,v in USAGE_LABELS.items()}
 mapping={layer:reverse[usage] for layer,usage in default_layer_mapping_for_file(path).items() if layer in imp.layer_names}
 wf=DXFReviewWorkflow(imp,path,support_design_enabled=True,support_design_version=2)
 _classify_cached.cache_clear()
 started=time.perf_counter()
 with patch.object(_CornerBraceRecognitionOperation,'activate_deferred_roots',activate):wf.recognize(mapping)
 elapsed=time.perf_counter()-started
 assert wf.world_result is not None
 print(json.dumps({'workflow_finished':{'file':path.name,'mode':mode,'formal':len(wf.world_result.corner_braces),
  'structured':len(wf.world_result.corner_brace_body_evidence),'plans':len(plans),'seconds_not_performance_benchmark':elapsed}},ensure_ascii=True),flush=True)
 return wf,captured,audit,reasons,failures
def compare(label,baseline,trial,bs,ts,audit,reasons,failures):
 bw,tw=baseline.world_result,trial.world_result
 old={body_identity(b):b for b in bw.corner_braces};new={body_identity(b):b for b in tw.corner_braces}
 missing=[str(k) for k in old if k not in new];shared=old.keys()&new.keys()
 changes=[];id_changes=[];engineering_changed=[]
 for key in shared:
  a,b=old[key],new[key]
  diff=[f.name for f in fields(a) if getattr(a,f.name)!=getattr(b,f.name)]
  if a.id!=b.id:id_changes.append([a.id,b.id])
  if diff:changes.append({'source':a.source_handles,'old_id':a.id,'new_id':b.id,'fields':diff})
  aa=asdict(a);bb=asdict(b)
  aa.pop('id');bb.pop('id')
  for obj in (aa,bb):
   for p in obj.get('candidate_points',()):p['component_id']='DISPLAY_ID'
  if aa!=bb:engineering_changed.append({'source':a.source_handles,'fields':diff})
 old_connections={body_identity(next(b for b in bw.corner_braces if b.id==c.corner_brace_id)):c for c in bw.corner_brace_connections}
 new_connections={body_identity(next(b for b in tw.corner_braces if b.id==c.corner_brace_id)):c for c in tw.corner_brace_connections}
 connection_changes=[]
 for key,c in old_connections.items():
  other=new_connections.get(key)
  if other is None:connection_changes.append({'source':str(key),'missing':True});continue
  if replace(c,corner_brace_id=other.corner_brace_id)!=other:connection_changes.append({'source':str(key),'missing':False})
 old_bodies={b.signature:b for b in bw.corner_brace_body_evidence};new_bodies={b.signature:b for b in tw.corner_brace_body_evidence}
 body_missing=sorted(old_bodies.keys()-new_bodies.keys())
 body_changed=[sid for sid in old_bodies.keys()&new_bodies.keys() if old_bodies[sid]!=new_bodies[sid]]
 old_ad={a.body_signature:a for a in bw._corner_brace_admission_evidence};new_ad={a.body_signature:a for a in tw._corner_brace_admission_evidence}
 old_rel={a.body_signature:a for a in bw.corner_brace_relationship_assessments};new_rel={a.body_signature:a for a in tw.corner_brace_relationship_assessments}
 old_contact=dict(bw._corner_brace_contact_positions);new_contact=dict(tw._corner_brace_contact_positions)
 def ccounts(world):return Counter(m.code for m in world.messages if m.role=='corner_brace' or m.code.startswith('CORNER_BRACE_'))
 cbefore=cCounts_before=ccounts(bw);cafter=ccounts(tw)
 added=[b for k,b in new.items() if k not in old]
 admissions_changed=[k for k in old_ad.keys()&new_ad.keys() if old_ad[k]!=new_ad[k]]
 legacy_changed=[]
 for root,r in bs.items():
  if r['route']=='canonical':continue
  if r!=ts.get(root):legacy_changed.append(root)
 selected_by_root={r:len(a['plan']['winners']) for r,a in audit.items()}
 return {'file':label,'formal_before':len(old),'formal_after':len(new),'existing_formal_retained':len(shared),
  'missing_existing_formal':missing,'existing_engineering_changed':engineering_changed,'display_id_changes':id_changes,
  'existing_field_changes':changes,'connection_changes':connection_changes,
  'added_formal':[{'root':b.body_geometry_evidence.group_key if b.body_geometry_evidence else '', 'id':b.id,'width':b.source_width,
     'waler':b.relationship_assessment.waler_source_handles if b.relationship_assessment else (),
     'strut':b.relationship_assessment.strut_source_handles if b.relationship_assessment else (),
     'start':b.world_start,'end':b.world_end} for b in added],
  'source_geometry_exact':bw.source_geometry==tw.source_geometry,'fingerprint_exact':bw.source_fingerprint==tw.source_fingerprint,
  'structured_before':len(old_bodies),'structured_after':len(new_bodies),'structured_tuple_exact':bw.corner_brace_body_evidence==tw.corner_brace_body_evidence,
  'missing_structured':body_missing,'changed_structured':body_changed,
  'admissions_before':len(bw._corner_brace_admission_evidence),'admissions_after':len(tw._corner_brace_admission_evidence),
  'admission_tuple_exact':bw._corner_brace_admission_evidence==tw._corner_brace_admission_evidence,
  'admission_missing':sorted(old_ad.keys()-new_ad.keys()),'admission_changed':admissions_changed,
  'existing_relationship_assessments_exact':all(k in new_rel and new_rel[k]==v for k,v in old_rel.items()),
  'existing_contact_positions_exact':all(k in new_contact and new_contact[k]==v for k,v in old_contact.items()),
  'legacy_route_records_changed':legacy_changed,'plan_reasons':dict(reasons),'plan_failures':failures,
  'diagnostic_counts_before':dict(cbefore),'diagnostic_counts_after':dict(cafter),
  'retired_active_admitted_bodies':sum(len(a['retired_admitted']) for a in audit.values()),
  'full_original_ownership_audit_kept':all(a['full'].bodies for a in audit.values()),
  'active_ownership_remaining_reasons':dict(Counter(reason for a in audit.values() for c in a['active'].assessment.components for reason in c.reasons)),
  'all_scope_winners_kept_jointly':selected_by_root,
  'geometry_tracks_pairs_unchanged':all(bs[r]['geometry']==ts[r]['geometry'] for r in bs if bs[r]['route']=='canonical'),
  'scope_authority_contexts_unchanged':all(bs[r]['context']==ts[r]['context'] for r in bs)}
from tests.current_y05_corner_brace_baseline import load_current_y05_corner_brace_baseline
wf,captured,audit,reasons,failures=run(paths[0],True)
world=wf.world_result
import gzip
reference_path=Path('openspec/changes/archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/after/y05-after-projection.json.gz')
with gzip.open(reference_path,'rt',encoding='utf-8') as stream:reference=json.load(stream)
assert reference['source_sha256']==hashlib.sha256(paths[0].read_bytes()).hexdigest()
plain=lambda obj:json.loads(json.dumps(obj,default=str))
actual={ (tuple(b.source_handles),b.body_geometry_evidence.signature):plain(asdict(b)) for b in world.corner_braces }
missing=[];changed=[];labels=[]
for item in reference['formal_corner_braces']:
 key=(tuple(item['source_handles']),item['body_geometry_evidence']['signature'])
 if key not in actual:missing.append(str(key));continue
 other=actual[key]
 if item['id']!=other['id']:labels.append([item['id'],other['id']])
 left=json.loads(json.dumps(item));right=json.loads(json.dumps(other))
 for obj in (left,right):
  obj.pop('id')
  for point in obj.get('candidate_points',()):point['component_id']='DISPLAY_ID'
 if left!=right:changed.append({'source':key[0],'changed_fields':[k for k in left if left[k]!=right[k]]})
old_ad={a['body_signature']:a for a in reference['admission_evidence']}
new_ad={a.body_signature:plain(asdict(a)) for a in world._corner_brace_admission_evidence}
ad_changed=[k for k,v in old_ad.items() if new_ad.get(k)!=v]
old_body_map={b['signature']:b for b in reference['bodies']}
new_body_map={b.signature:plain(asdict(b)) for b in world.corner_brace_body_evidence}
body_diff=[{'id':k,'fields':[f for f in v if v[f]!=new_body_map[k][f]]} for k,v in old_body_map.items() if k in new_body_map and v!=new_body_map[k]]
body_missing=sorted(old_body_map.keys()-new_body_map.keys())
old_order=[a['body_signature'] for a in reference['admission_evidence']]
new_order=[a.body_signature for a in world._corner_brace_admission_evidence]
stopped=[a for a in world._corner_brace_admission_evidence if not a.admitted]
retired_signatures={a['body'] for a in diagnostic_retirement}
# Core signatures become physical signatures during result projection.
assert len(stopped)==len(diagnostic_retirement)
corner_messages=[m for m in world.messages if m.role=='corner_brace' or m.code.startswith('CORNER_BRACE_')]
summary={'file':'Y05_3','projection':'typed_loser_status_at_producer',
 'formal':len(world.corner_braces),'reference_formal':len(reference['formal_corner_braces']),
 'reference_missing':missing,'reference_engineering_changed':changed,'display_id_changes':len(labels),
 'comparison_reference':'archived_B1_after_602','structured_missing':body_missing,'structured_changed':body_diff,
 'admission_order_positions_changed':sum(a!=b for a,b in zip(old_order,new_order)),
 'structured':len(world.corner_brace_body_evidence),'structured_exact_to_approved_reference':plain([asdict(b) for b in world.corner_brace_body_evidence])==reference['bodies'],
 'admissions':len(world._corner_brace_admission_evidence),'admission_changed':ad_changed,
 'typed_stopped_records_retained':len(stopped),'diagnostic_retirements':len(diagnostic_retirement),
 'retired_original_error_payloads_preserved':all(r['original_message'].severity=='error' and r['admission'].rejection_reasons for r in diagnostic_retirement),
 'retirement_root_count':len({r['root'] for r in diagnostic_retirement}),
 'corner_message_counts':dict(Counter(m.code for m in corner_messages)),
 'corner_error_count':sum(m.severity in ('error','critical') for m in corner_messages),
 'all_other_error_counts':dict(Counter(m.code for m in world.messages if m.severity in ('error','critical') and m not in corner_messages)),
 'review_item_status_counts':dict(Counter(item.status for item in wf.review_items if item.role=='corner_brace')),
 'ownership_reasons':dict(Counter(reason for a in audit.values() for c in a['active'].assessment.components for reason in c.reasons)),
 'plan_reasons':dict(reasons),'plan_failures':failures}
print(json.dumps({'diagnostic_projection_result':summary},ensure_ascii=True,default=str),flush=True)
after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
print(json.dumps({'integrity':{'files':len(before),'unchanged':before==after,'changed':[p for p in before if before[p]!=after[p]]}}),flush=True)

# Durable pre-implementation B2 expectation; identifiers are audit keys only.
output=Path('openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/planned')
output.mkdir(parents=True,exist_ok=True)
def json_default(obj):
 from dataclasses import is_dataclass,asdict
 if is_dataclass(obj):return asdict(obj)
 if isinstance(obj,(set,frozenset)):return sorted(obj)
 if isinstance(obj,Path):return str(obj)
 raise TypeError(type(obj).__name__)
def save(name,value):
 (output/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=json_default),encoding='utf-8')
save('y05-counterfactual-summary.json',summary)
save('y05-prospective-projection.json',{
 'source_sha256':hashlib.sha256(paths[0].read_bytes()).hexdigest(),
 'formal_corner_braces':[asdict(b) for b in world.corner_braces],
 'connections':[asdict(c) for c in world.corner_brace_connections],
 'bodies':[asdict(b) for b in world.corner_brace_body_evidence],
 'admissions':[asdict(a) for a in world._corner_brace_admission_evidence],
 'messages':[asdict(m) for m in world.messages],
 'relationship_assessments':[asdict(a) for a in world.corner_brace_relationship_assessments],
 'contact_positions':world._corner_brace_contact_positions,
 'retired_stops':diagnostic_retirement,
})
save('y05-prospective-unit-ledger.json',[
 {'root':root,'reason':record['plan']['reason'],
  'candidate_groups':record['plan']['groups'],
  'winners':record['plan']['winners'],
  'admissions':record['plan']['admissions'],
  'sources':record['full'].sources,
  'bodies':record['full'].bodies,
  'winner_scores':{sid:selection_score(next(a for a in record['plan']['admissions'] if a.body_signature==sid)) for sid in record['plan']['winners']},
  'active_ownership':record['active'].assessment,
  'retired_admitted':record['retired_admitted']}
 for root,record in sorted(audit.items())])
assert not summary['reference_missing'] and not summary['reference_engineering_changed']
assert summary['structured_exact_to_approved_reference'] and not summary['admission_changed']
assert summary['formal']==76 and summary['corner_error_count']==0
assert before==after
print(json.dumps({'durable_planned_evidence':str(output),'verified':True}),flush=True)

