import logging,json
from pathlib import Path
from collections import Counter
from dataclasses import asdict
from dxf_import.importer import DXFImporter,Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
from tests.sample_dxf_assets import Y1A_DXF_PATH
from bracing_optimizer.domain.member_design import MemberDesignSettings,MemberDesignZone,MemberAssignment,BeamDesignSetting
logging.getLogger('ezdxf').setLevel(logging.ERROR)
i=DXFImporter(Y1A_DXF_PATH).read()
s=DXFReviewWorkflow(i,Y1A_DXF_PATH,support_design_enabled=True,support_design_version=2)
s.recognize(_internal_layer_roles(i,Y1A_LAYER_MAPPING))
def snap():
 return {'counts':{r:len(getattr(s.world_result,r)) for r in ('walers','struts','braces','corner_braces')},'messages':dict(Counter(m.code for m in s.world_result.messages)),'walers':[{'id':w.id,'contact':w.contact_face_state,'elevation':s.elevation('waler',w.id).value_mm,'problems':[asdict(p) for it in s.review_items if it.member_id==w.id for p in it.problems]} for w in s.world_result.walers],'entries':[{'role':e.role,'id':e.member_id,'eligible':e.eligible,'reason':e.reason} for e in s.support_design_entries()]}
r={'fresh_v2':snap()}
print('FRESH',json.dumps(r['fresh_v2'],ensure_ascii=False),flush=True)
entries=s.support_design_entries()
settings=MemberDesignSettings(zones=(MemberDesignZone('A','Diagnosis',-3500),),assignments=tuple(MemberAssignment(e.role,e.key,'A') for e in entries if e.role!='beam' and e.eligible),beam_settings=tuple(BeamDesignSetting(e.key,elevation_mm=-3500) for e in entries if e.role=='beam' and e.eligible))
s.set_support_design_settings(settings,expected_revision=s.revision,source_fingerprint=s._current_source_fingerprint())
r['same_elevation_v2']=snap()
print('ASSIGNED',json.dumps(r['same_elevation_v2'],ensure_ascii=False),flush=True)
Path('tmp/y1a_waler_diagnosis/review_v2.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
