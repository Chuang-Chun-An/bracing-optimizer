"""Read-only B1/B2/B3 evidence analysis; no recognizer or tests executed.
P0 planning-consistency-review; P1 design D1/D5/D6. Writes only blocking-review/.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json,gzip,pickle,dataclasses,hashlib,collections,enum,ast
ROOT=Path(__file__).resolve().parents[4];CHANGE=Path(__file__).resolve().parents[1]
OUT=CHANGE/'evidence/blocking-review';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tmp/corner_brace_visible_support_investigation'))
from geometry_probe import visible_union,line_key
import audit_common as audit

def field(v,k,d=None):return v.get(k,d) if isinstance(v,dict) else getattr(v,k,d)
def plain(v):
    if dataclasses.is_dataclass(v):return {f.name:plain(getattr(v,f.name)) for f in dataclasses.fields(v)}
    if isinstance(v,enum.Enum):return plain(v.value)
    if isinstance(v,dict):return {str(k):plain(x) for k,x in v.items()}
    if isinstance(v,(tuple,list,set,frozenset)):return [plain(x) for x in v]
    return v
def save(name,v):
    p=OUT/name
    if p.suffix=='.gz':
        with gzip.open(p,'wt',encoding='utf8') as f:json.dump(plain(v),f,ensure_ascii=False,indent=2)
    else:p.write_text(json.dumps(plain(v),ensure_ascii=False,indent=2),encoding='utf8')
def load(p):
    if str(p).endswith('.pkl.gz'):
        with gzip.open(p,'rb') as f:return pickle.load(f)
    if str(p).endswith('.gz'):
        with gzip.open(p,'rt',encoding='utf8') as f:return json.load(f)
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(v):return hashlib.sha256(json.dumps(plain(v),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def physical(b):
    tracks=[]
    for t in field(b,'rail_tracks',()):
        tracks.append(visible_union(tuple(tuple(tuple(p) for p in field(f,'line')) for f in field(t,'fragments',()))))
    return (field(b,'group_key'),tuple(sorted(tracks)))
def info(b):
    return {'signature':field(b,'signature'),'group_key':field(b,'group_key'),'source_handles':field(b,'source_handles'),
      'physical_support':physical(b),'physical_support_hash':sha(physical(b)),
      'midline':field(b,'midline'),'width':field(b,'rail_separation_mm'),
      'canonical_direction':field(b,'canonical_direction'),'canonical_normal':field(b,'canonical_normal'),
      'terminal':field(b,'terminal_plate_evidence'),
      'fragments':field(b,'fragments')}

def init():
    p=OUT/'before-manifest.json'
    if not p.exists():save(p.name,audit.manifest())

def b1():
    files=sorted((ROOT/'project_cases').rglob('project.json'))+sorted((ROOT/'assets/project_cases').rglob('project.json'))
    saved=[];manual=[];targets=[]
    for p in files:
        obj=load(p);s=obj.get('dxf_import_state') or {};cs=s.get('converted',{}).get('corner_braces',[])
        ov=[o for o in s.get('manual_overrides',[]) if o.get('role')=='corner_brace']
        b=s.get('corner_brace_body_evidence',[])
        record={'path':p.relative_to(ROOT).as_posix(),'file_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
          'schema_version':obj.get('schema_version'),'workflow_status':obj.get('dxf_workflow_status'),
          'review_state_version':s.get('review_state_version'),'source_path':s.get('source_path'),
          'source_fingerprint':s.get('source_fingerprint'),'corners':len(cs),'bodies':len(b),'manual_corner_overrides':len(ov),
          'body_relationship_selection':sum((o.get('corner_brace_repair') or {}).get('selection_mode')=='body_relationship_selection' for o in ov),
          'corner_confirmations':{k:v for k,v in s.get('review_confirmations',{}).items() if 'corner_brace' in k},
          'corner_elevations':[r for r in (s.get('center_elevations') or {}).get('assignments',[]) if isinstance(r,dict) and r.get('role')=='corner_brace'],
          'saved_body_payload_complete':all(all(k in x for k in ('signature','rail_tracks','fragments','group_key')) for x in b)}
        saved.append(record)
        for o in ov:
            pr=o.get('corner_brace_repair') or {};sk=pr.get('subject_key') or {}
            manual.append({'path':record['path'],'subject_key':sk,'repair':pr,'raw_override':o,
              'logical_target_key':sha(sk),'has_body_signature':bool(pr.get('body_signature')),
              'has_explicit_selected_body_support':bool(pr.get('body_geometry_evidence') or pr.get('physical_support')),
              'saved_matching_member':[c for c in cs if c.get('id')==o.get('display_id')]})
        for body in b:
            targets.append({'path':record['path'],'source_fingerprint':s.get('source_fingerprint'),**info(body)})
    # Compare stored support content only, never infer adopted repair from nearest geometry.
    y1=load(ROOT/'tmp/corner_brace_visible_geometry_semantics/y05-results/Y05_1.visible_union.raw.pkl.gz')['world_result']
    canonical=collections.defaultdict(list)
    for b in y1.corner_brace_body_evidence:canonical[sha(physical(b))].append(b.signature)
    matching=[]
    for r in targets:
        if r['source_fingerprint']!=y1.source_fingerprint:continue
        values=canonical.get(r['physical_support_hash'],[])
        matching.append({**r,'canonical_target_signatures':values,'canonical_target_count':len(values)})
    unique={m['logical_target_key']:m for m in manual}
    relation=collections.Counter((m['repair'].get('selection_mode') or 'reference_template') for m in unique.values())
    save('B1-saved-corpus.json',{'files':saved,'manual_rows':len(manual),'logical_manual_targets':len(unique),
      'modes':relation,'manual_body_selection_samples':sum(m['repair'].get('selection_mode')=='body_relationship_selection' for m in unique.values()),
      'target_mapping_census':{'proven_1_to_1':0,'proven_many_to_1':0,'proven_1_to_many':0,'unproven_or_unmappable':len(unique)},
      'census_note':'Actual persisted manual targets only. Reference-template targets are not raw automatic-body targets. Corner center-elevation assignments are stored under assignments, not records. Do not treat missing body-selection samples as success.',
      'physical_body_match_rows':len(matching),'physical_body_match_counts':collections.Counter(str(r['canonical_target_count']) for r in matching),
      'not_manual_replay_proof':True})
    save('B1-manual-targets.json',manual);save('B1-saved-body-support-matches.json.gz',matching)
    print('B1 files/manual/logical/bodymatches',len(saved),len(manual),len(unique),collections.Counter(str(r['canonical_target_count']) for r in matching),flush=True)

def b2():
    base=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.baseline.raw.pkl.gz')
    canonical=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.raw.pkl.gz')
    old=base['world_result'];new=canonical['world_result'];modes={}
    for name,w in [('before',old),('canonical',new)]:
        groups=collections.defaultdict(list)
        for i,b in enumerate(w.corner_brace_body_evidence):groups[field(b,'group_key')].append({'index':i,**info(b)})
        modes[name]=groups
    roots=sorted(set(modes['before'])|set(modes['canonical']))
    root_rows=[]
    for root in roots:
        a,b=modes['before'][root],modes['canonical'][root]
        ha=collections.Counter(r['physical_support_hash'] for r in a);hb=collections.Counter(r['physical_support_hash'] for r in b)
        root_rows.append({'root':root,'before_count':len(a),'canonical_count':len(b),'same_physical_support_multiset':ha==hb,
          'before':a,'canonical':b,'before_support_duplicates':[(k,n) for k,n in ha.items() if n>1],
          'canonical_support_duplicates':[(k,n) for k,n in hb.items() if n>1]})
    def dk(m):return (m.code,m.severity,m.role,tuple(m.source_handles),m.message)
    before_msgs=[{'index':i,**plain(m)} for i,m in enumerate(old.messages)]
    after_msgs=[{'index':i,**plain(m)} for i,m in enumerate(new.messages)]
    save('B2-bodies-before-canonical.json.gz',root_rows)
    save('B2-diagnostics-before-canonical.json.gz',{'before':before_msgs,'canonical':after_msgs})
    focus={r['root']:r for r in root_rows if r['root'] in ('corner_brace:178D','corner_brace:18AF','corner_brace:19D4')}
    for root,row in focus.items():
        handle=root.split(':',1)[1]
        row['before_diagnostics']=[m for m in before_msgs if handle in m['source_handles']]
        row['canonical_diagnostics']=[m for m in after_msgs if handle in m['source_handles']]
    save('B2-three-roots.json.gz',focus)
    totals={name:{'body_records':sum(len(v) for v in groups.values()),
      'unique_physical_support_classes':len({r['physical_support_hash'] for records in groups.values() for r in records}),
      'classes_with_multiple_records':sum(n>1 for n in collections.Counter(r['physical_support_hash'] for records in groups.values() for r in records).values())} for name,groups in modes.items()}
    save('B2-support-census.json',{'modes':totals,'changed_support_roots':[r['root'] for r in root_rows if not r['same_physical_support_multiset']],
      'note':'Scope metadata not proven. Physical key uses exact union of selected original finite rail supports, not width or closeness. This is attribution only, not a new recognizer or golden.'})
    print('B2',totals,flush=True)

def b3():
    rows=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.provenance.json.gz')
    from dxf_import.recognition import _Primitive,_GeometryGroup
    fields_p=[f.name for f in dataclasses.fields(_Primitive)];fields_g=[f.name for f in dataclasses.fields(_GeometryGroup)]
    result=[]
    for r in rows:
        result.append({'root':r['root'],'handles':r['root_handles'],'raw_segments':r['raw_count'],'block_instances':r['block_instances'],
          'safe_at_current_normalization_entry':False,
          'fallback_reasons':['no_resolved_per_primitive_style_visibility','no_explicit_elevation_scope_proof','no_manual_authority_target_ownership_context'],
          'known':['group key/root handles','corner_brace role and root layer','world XY geometry'],
          'not_inferred':['None equality','same layer','geometry equality']})
    save('B3-entry-scope-census.json',{'primitive_fields':fields_p,'group_fields':fields_g,'roots':result,
      'total_roots':len(result),'fully_proven_safe_at_current_entry':0,'required_fallback_at_current_entry':len(result),
      'by_fallback_reason':collections.Counter(reason for r in result for reason in r['fallback_reasons']),
      'note':'Conservative interface-proof result, not claim that all actual roots have mixed styles/elevations. No upstream metadata has been added.'})
    print('B3 current entry safe/fallback',0,len(result),flush=True)

def b1_replay():
    from dxf_import.corner_brace_repair import repair_subject_key,reconstruct_saved_template_candidate
    from dxf_import.source_exclusion import manual_override_from_mapping
    from dxf_import.models import GeometryTolerances
    state=load(ROOT/'tmp/corner_brace_visible_geometry_semantics/y05-results/Y05_1.visible_union.raw.pkl.gz')
    w=state['world_result'];items=state['review_items'];t=GeometryTolerances()
    keys=[]
    for item in items:
        if item.role=='corner_brace' and item.status in ('recognized','unresolved'):
            try:keys.append((repair_subject_key(w,item,t),item))
            except Exception:pass
    raw=load(OUT/'B1-manual-targets.json');unique={r['logical_target_key']:r for r in raw};rows=[]
    for r in unique.values():
        override=manual_override_from_mapping(r['raw_override']);pr=override.corner_brace_repair
        matched=[item for key,item in keys if key==pr.subject_key]
        candidate=None;error=None
        if len(matched)==1:
            try:candidate=reconstruct_saved_template_candidate(w,matched[0],pr,review_items=items,confirmations=state['confirmations'],confirmation_result=state['result'],tolerances=t)
            except Exception as exc:error=str(exc)
        delta=None if candidate is None else min(max(abs(a-b) for pa,pb in zip(line,(candidate.world_start,candidate.world_end)) for a,b in zip(pa,pb)) for line in ((pr.adopted_world_start,pr.adopted_world_end),(pr.adopted_world_end,pr.adopted_world_start)))
        rows.append({'subject':pr.subject_key,'display_id':override.display_id,'target_matches':len(matched),
          'template_reconstruction_valid':candidate is not None,'candidate':candidate,'error':error,
          'adopted_line_max_delta_mm':delta,
          'saved_adopted_line':(pr.adopted_world_start,pr.adopted_world_end),
          'body_signature':pr.body_signature,'selection_mode':pr.selection_mode,
          'method':'Existing read-only reconstruction; apply/commit/replay mutation not called. No replacement reference search.'})
    counts=collections.Counter(str(r['target_matches']) for r in rows)
    save('B1-real-template-reconstruction.json',{'rows':rows,'subject_match_counts':counts,
      'valid_template_reconstructions':sum(r['template_reconstruction_valid'] for r in rows),
      'not_body_selection_coverage':True,'not_resume_or_withdraw_roundtrip':True})
    corpus=load(OUT/'B1-saved-corpus.json')
    corpus['target_mapping_census']={'proven_1_to_1_subject_and_template_reconstruction':sum(r['target_matches']==1 and r['template_reconstruction_valid'] for r in rows),
      'proven_many_to_1':0,'proven_1_to_many':sum(r['target_matches']>1 for r in rows),
      'unmapped_or_unproven':sum(r['target_matches']!=1 or not r['template_reconstruction_valid'] for r in rows)}
    corpus['census_note']='11 distinct real reference-template targets, counted once across two saved copies. Subject equality and existing saved-template reconstruction proven against canonical Y05_1 snapshot; no adopt, Resume, withdraw or body_relationship_selection roundtrip. 74 saved automatic-body targets have 1-to-1 exact finite support counterparts (148 rows across copies).'
    save('B1-saved-corpus.json',corpus)
    print('B1 subject/template',counts,sum(r['template_reconstruction_valid'] for r in rows),flush=True)

def b2_detail():
    baseline=load(ROOT/'tmp/corner_brace_pre_recognition_segment_dedup/Y05_3.baseline.roots.pkl.gz')
    after=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.root-outputs.pkl.gz')
    old_world=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.baseline.raw.pkl.gz')['world_result']
    new_world=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.raw.pkl.gz')['world_result']
    modes={};catalogues={};ownership=[]
    for label,records,w in [('before',baseline,old_world),('canonical',after,new_world)]:
        raw=[]
        for r in records:
            root=r.get('key',r.get('root'));candidates=r['candidates']
            owned=next((field(c,'corner_brace_end_plate_ownership') for c in candidates if field(c,'corner_brace_end_plate_ownership') is not None),None)
            if label=='before':owned=r.get('assessment',owned)
            summary=None if owned is None else {'components':[{'status':c.status,'reasons':c.reasons,'body_count':len(c.body_signatures),'outline_count':len(c.outline_indices)} for c in owned.components],
              'suppressed':len(owned.suppressed_body_signatures),'retained':len(owned.retained_bodies),'contours':owned.contour_count,'outlines':len(owned.outlines),'coordinate_ambiguity':owned.coordinate_ambiguity}
            for i,c in enumerate(candidates):
                body=field(c,'corner_brace_body_evidence')
                if body is None:continue
                raw.append({'root':root,'root_candidate_index':i,**info(body),'resolution':field(c,'corner_brace_body_resolution'),
                  'candidate_line':(field(c,'start'),field(c,'end')),'candidate_width':field(c,'source_width'),'warnings':field(c,'warnings'),
                  'relationships':field(c,'corner_brace_relationship_assessments'),'source_handles':sorted(field(c,'handles',())),
                  'ownership':summary,'retained':owned is None or body.signature in {x.signature for x in owned.retained_bodies},
                  'suppressed':owned is not None and body.signature in owned.suppressed_body_signatures})
            if root in ('corner_brace:178D','corner_brace:18AF','corner_brace:19D4'):
                ownership.append({'mode':label,'root':root,'ownership':summary,'candidate_count':len(candidates),
                  'candidate_bodies':[x for x in raw if x['root']==root],
                  'formal_members':[plain(c) for c in w.corner_braces if root.split(':')[-1] in c.source_handles]})
        catalogues[label]=raw
        unresolved={tuple(m.source_handles) for m in w.messages if m.code=='CORNER_BRACE_BODY_UNRESOLVED'}
        formal={tuple(c.source_handles) for c in w.corner_braces}
        diagnostics=[]
        for i,m in enumerate(w.messages):
            code=m.code
            alternative=code=='DUPLICATED_COMPONENT' and m.role=='corner_brace' and tuple(m.source_handles) in unresolved and tuple(m.source_handles) not in formal
            diagnostics.append({'index':i,**plain(m),'root_has_body_unresolved':tuple(m.source_handles) in unresolved,
              'root_has_formal_corner':tuple(m.source_handles) in formal,
              'classification':'same-source unresolved alternative consolidated as component' if alternative else 'other engineering diagnostic',
              'contract_disposition':'remove misleading merged-engineering-component warning; keep full body ambiguity evidence' if alternative else 'retain pending per-physical-body audit'})
        save('B2-'+label+'-diagnostic-dispositions.json.gz',diagnostics)
        modes[label]={'raw_root_candidate_bodies':len(raw),'raw_unique_selected_support_classes':len({r['physical_support_hash'] for r in raw}),
          'root_resolutions':collections.Counter(r['resolution'] for r in raw),
          'duplicate_corner_warnings':sum(m.code=='DUPLICATED_COMPONENT' and m.role=='corner_brace' for m in w.messages),
          'same_source_unresolved_alternative_warnings':sum(r['classification'].startswith('same-source') for r in diagnostics),
          'remaining_diagnostics_if_only_remove_these':sum(not r['classification'].startswith('same-source') for r in diagnostics)}
    save('B2-root-candidate-catalogues.json.gz',catalogues);save('B2-focus-ownership-relationships.json.gz',ownership)
    save('B2-warning-attribution-summary.json',{'modes':modes,
      'not_final_expected':'Counterfactual still uses old interval-count offset weighting and legacy generic consolidation. Final body count/order requires validated physical body selection under approved D3; no golden updated.'})
    print('B2 warning attribution',modes,flush=True)

def b2_expected_review():
    before=load(OUT/'B2-before-diagnostic-dispositions.json.gz');after=load(OUT/'B2-canonical-diagnostic-dispositions.json.gz')
    def kept(rows):return [{k:v for k,v in r.items() if k in ('code','severity','message','role','source_handles','member_ids')} for r in rows if not r['classification'].startswith('same-source')]
    a,b=kept(before),kept(after)
    def engineering(r):return (r['code'],r['severity'],r['role'],tuple(r['source_handles']),tuple(r.get('member_ids',())))
    focus=load(OUT/'B2-focus-ownership-relationships.json.gz')
    summaries=[]
    for handle in ('178D','18AF','19D4'):
        records=[r for r in focus if r['root']=='corner_brace:'+handle]
        summaries.append({'handle':handle,'before_raw_retained_candidates':records[0]['candidate_count'],
          'canonical_raw_retained_candidates':records[1]['candidate_count'],
          'before_duplicate_warnings':sum(r['code']=='DUPLICATED_COMPONENT' and handle in r['source_handles'] for r in before),
          'canonical_duplicate_warnings':sum(r['code']=='DUPLICATED_COMPONENT' and handle in r['source_handles'] for r in after),
          'proposed_expected_duplicate_warnings':0,'proposed_expected_body_status':'unresolved; retain competing physical supports; do not reassign warning to another root',
          'relationships':'No formal CornerBrace connection; do not manufacture a relationship from competing bodies',
          'formal_body_evidence_count':'not fixed: generic axis dedup is not physical equivalence; approved arc-length weighting not yet evaluated',
          'ownership_before':records[0]['ownership'],'ownership_canonical':records[1]['ownership']})
    # Analytical warning for the new D3 formula only; not a recognizer or an expected result.
    raw=load(OUT/'B2-root-candidate-catalogues.json.gz')['canonical']
    weights=[]
    import math
    for r in raw:
        pair=[]
        nx,ny=r['canonical_normal']
        for lines in r['physical_support'][1]:
            length=sum(math.dist(*line) for line in lines)
            if not lines or not length:pair.append(None);continue
            pair.append(sum(math.dist(*line)*sum(nx*p[0]+ny*p[1] for p in line)/2 for line in lines)/length)
        width=None if None in pair else abs(pair[1]-pair[0])
        weights.append({'root':r['root'],'signature':r['signature'],'old_width':r['width'],'analytical_weighted_offset_width':width,
          'note':'Both tracks evaluated in the same existing body canonical-normal frame. Not a complete D3 direction/seed/selection replay. Must not be used as golden.'})
    save('B2-width-weighting-analytical-check.json.gz',weights)
    text_differences=[{'remaining_order_index':i,'before':x,'canonical':y} for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    save('B2-retained-diagnostic-text-differences.json',text_differences)
    save('B2-proposed-expected-and-open-items.json',{'focus':summaries,
      'before_corner_alternative_warnings_to_remove':sum(r['classification'].startswith('same-source') for r in before),
      'canonical_corner_alternative_warnings_to_remove':sum(r['classification'].startswith('same-source') for r in after),
      'same_290_remaining_engineering_diagnostic_order':list(map(engineering,a))==list(map(engineering,b)),
      'same_290_remaining_full_messages_exact':a==b,'remaining_candidate_diagnostic_count':len(a),
      'proposed_warning_relocations':[],'formal_total_body_evidence_expected':None,'formal_total_diagnostic_expected':None,
      'B2_closed':False,'why':'Arc-length weighting and canonical physical-body consolidation have not been proven; legacy generic near-axis dedup selects different non-equivalent finite supports. 290 is only conditional after removing false merge warnings, not an approved final golden.'})
    print('B2 remaining order/full-exact',list(map(engineering,a))==list(map(engineering,b)),a==b,flush=True)

def b2_pairing():
    originals=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.provenance.json.gz')
    byroot={r['root']:r for r in originals};catalogue=load(OUT/'B2-root-candidate-catalogues.json.gz')
    def physical_in_full_root(r):
        groups=collections.defaultdict(list)
        for line in byroot[r['root']]['computation_lines']:groups[line_key(line)].append(line)
        rails=[]
        for track in r['physical_support'][1]:
            matched=[]
            for line in track:
                matched.extend(x for x in groups[line_key(line)] if min(x)<=min(line) and max(x)>=max(line))
            rails.append(visible_union(matched))
        return (r['root'],tuple(sorted(rails)))
    groups={}
    for mode,records in catalogue.items():
        g=collections.defaultdict(list)
        for r in records:
            key=physical_in_full_root(r);g[sha(key)].append({**r,'full_visible_support':key})
        groups[mode]=g
    pairing=[]
    for key in sorted(groups['before'].keys()|groups['canonical'].keys()):
        aa,bb=groups['before'][key],groups['canonical'][key]
        pairing.append({'full_visible_support_hash':key,'root':(aa or bb)[0]['root'],
          'before':aa,'canonical':bb,'before_count':len(aa),'canonical_count':len(bb),
          'classification':'unique exact-support match' if len(aa)==len(bb)==1 else 'many/none: inspect finite coverage assignment; do not guess pairing',
          'note':'Attribution maps selected old fragments to full exact continuous source carriers. It does not grant entire-carrier ownership or change computation inputs.'})
    save('B2-per-physical-support-pairs.json.gz',pairing)
    save('B2-pairing-summary.json',{'groups':len(pairing),'unique_1_to_1':sum(len(r['before'])==len(r['canonical'])==1 for r in pairing),
      'unresolved_pairing_groups':sum(not(len(r['before'])==len(r['canonical'])==1) for r in pairing),
      'all_roots':[r['root'] for r in pairing if not(len(r['before'])==len(r['canonical'])==1)]})
    print('B2 pairs',len(pairing),sum(len(r['before'])==len(r['canonical'])==1 for r in pairing),flush=True)

def b1_elevations_consumers():
    rows=[]
    for p in sorted((ROOT/'project_cases').rglob('project.json'))+sorted((ROOT/'assets/project_cases').rglob('project.json')):
        s=load(p).get('dxf_import_state') or {}
        bodies=s.get('corner_brace_body_evidence',[])
        members=s.get('converted',{}).get('corner_braces',[])
        for r in (s.get('center_elevations') or {}).get('assignments',[]):
            if r.get('role')!='corner_brace':continue
            try:key=json.loads(r['identity'])
            except Exception:key=None
            signature=key[1] if isinstance(key,list) and len(key)==2 and isinstance(key[1],str) else None
            matched=[b for b in bodies if b.get('signature')==signature]
            same_support={sha(physical(b)) for b in matched}
            member_match=[m for m in members if (m.get('body_geometry_evidence') or {}).get('signature')==signature]
            rows.append({'path':p.relative_to(ROOT).as_posix(),'record':r,'signature':signature,'matching_saved_bodies':len(matched),
              'unique_saved_support_classes':len(same_support),'matching_saved_members':len(member_match),
              'source_identity_matches':all('corner_brace:'+'|'.join(sorted(b.get('source_handles',[])))==r['source_identity'] for b in matched),
              'saved_supports':[info(b) for b in matched],
              'canonical_transition_proven':False,'reason':'No post-normalization canonical comparator for these Y29_test/Y1A saved subjects; self-payload resolution is not state migration.'})
    save('B1-real-elevation-payload-resolution.json',{'records':rows,'count':len(rows),
      'saved_body_match_counts':collections.Counter(str(r['matching_saved_bodies']) for r in rows),
      'saved_member_match_counts':collections.Counter(str(r['matching_saved_members']) for r in rows),
      'record_statuses':collections.Counter(r['record']['status'] for r in rows),
      'all_unique_saved_support':all(r['unique_saved_support_classes']==1 for r in rows),'canonical_transition_proven':False})
    names=['dxf_import/'+n+'.py' for n in ('models','corner_brace_recognition','corner_brace_end_plate_ownership','corner_brace_repair','recognition','member_elevations','elevation_context','source_exclusion','review_confirmation','validation','review_workflow','review_recovery','review_recovery_planner')]
    names+=['bracing_optimizer/infrastructure/project_persistence.py','bracing_optimizer/application/project_service.py']
    consumers=[]
    needles=('body_signature','body_geometry_evidence','subject_key','subject_signature','corner_confirmation_subject','dxf_import_state','manual_overrides','review_confirmations')
    for name in names:
        text=(ROOT/name).read_text(encoding='utf8');tree=ast.parse(text)
        for node in ast.walk(tree):
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            source=ast.get_source_segment(text,node) or ''
            used=[n for n in needles if n in source]
            if used:consumers.append({'file':name,'function':node.name,'line':node.lineno,'fields':used,
              'file_sha256':hashlib.sha256((ROOT/name).read_bytes()).hexdigest()})
    save('B1-consumer-callsite-index.json',consumers)
    print('B1 elevations',len(rows),collections.Counter(str(r['matching_saved_bodies']) for r in rows),collections.Counter(str(r['matching_saved_members']) for r in rows),flush=True)

def b2_diagnostic_physical_order():
    import re
    pairs=load(OUT/'B2-per-physical-support-pairs.json.gz');modes={}
    for mode in ('before','canonical'):
        bodies={r['signature']:pair['full_visible_support_hash'] for pair in pairs for r in pair[mode]}
        rows=load(OUT/('B2-'+mode+'-diagnostic-dispositions.json.gz'));out=[]
        for row in rows:
            if row['classification'].startswith('same-source'):continue
            ids=re.findall(r'body_signature=([0-9A-Fa-f]+)',row['message'])
            out.append({'original_index':row['index'],'code':row['code'],'severity':row['severity'],
              'role':row['role'],'source_handles':row['source_handles'],'member_ids':row.get('member_ids',[]),
              'physical_body_keys':[bodies.get(i) for i in ids],'all_references_resolved':all(i in bodies for i in ids),
              'attribution_note':'Offline audit join of an explicit signature token to existing structured body evidence. Never used as recognition/Review truth.'})
        modes[mode]=out
    def key(r):return (r['code'],r['severity'],r['role'],tuple(r['source_handles']),tuple(r['member_ids']),tuple(r['physical_body_keys']))
    diffs=[{'remaining_order_index':i,'before':a,'canonical':b} for i,(a,b) in enumerate(zip(modes['before'],modes['canonical'])) if key(a)!=key(b)]
    save('B2-diagnostic-physical-subject-order.json',{'before':modes['before'],'canonical':modes['canonical'],
      'physical_subject_sequence_equal':not diffs,'different_positions':len(diffs),'differences':diffs,
      'physical_subject_multiset_equal':collections.Counter(key(r) for r in modes['before'])==collections.Counter(key(r) for r in modes['canonical']),
      'all_body_tokens_resolved':all(r['all_references_resolved'] for rows in modes.values() for r in rows)})
    print('B2 physical diagnostic order differences',len(diffs),flush=True)

def b2_ownership_index():
    before=load(ROOT/'tmp/corner_brace_pre_recognition_segment_dedup/Y05_3.baseline.roots.pkl.gz')
    after=load(ROOT/'tmp/corner_brace_visible_support_investigation/y05-results/Y05_3.visible_union_instrumented.root-outputs.pkl.gz')
    raw={};index=[]
    for mode,roots in [('before',before),('canonical',after)]:
        for r in roots:
            root=r.get('key',r.get('root'))
            owned=r.get('assessment') if mode=='before' else next((field(c,'corner_brace_end_plate_ownership') for c in r['candidates'] if field(c,'corner_brace_end_plate_ownership') is not None),None)
            if owned is None:continue
            raw[(mode,root)]=owned;reps=dict(owned.body_representatives)
            bodies=r.get('bodies',owned.retained_bodies)
            for b in bodies:
                sig=field(b,'signature');rep=reps.get(sig,sig)
                index.append({'mode':mode,'root':root,'body_signature':sig,'representative':rep,
                  'retained':sig in {x.signature for x in owned.retained_bodies},'suppressed':sig in owned.suppressed_body_signatures,
                  'anchored_outlines':[{'index':i,'host_signature':o.host_signature,'terminal':o.terminal,'polygon':o.contour.polygon,
                    'finite_support_proof_ref':{'file':'B2-complete-ownership-proofs.pkl.gz','key':(mode,root),'outline_index':i}} for i,o in enumerate(owned.outlines) if o.host_signature==rep],
                  'ownership_components':[{'index':i,**plain(c)} for i,c in enumerate(owned.components) if rep in c.body_signatures],
                  'body_support_proof_ref':{'file':'B2-complete-ownership-proofs.pkl.gz','key':(mode,root),'body_signature':rep},
                  'note':'Complete finite edge support, junctions, outside continuation and competing-body proofs preserved once per immutable assessment in lossless pickle, avoiding repeated expanded DAG JSON.'})
    with gzip.open(OUT/'B2-complete-ownership-proofs.pkl.gz','wb') as f:pickle.dump(raw,f)
    save('B2-per-body-ownership-index.json.gz',index)
    print('B2 ownership roots/body index',len(raw),len(index),flush=True)

if __name__=='__main__':
    init()
    for task in sys.argv[1:] or ['b1','b2','b3']:globals()[task]()
