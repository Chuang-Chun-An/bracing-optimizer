import sys
from tests.test_dxf_source_exclusion_fixture_regression import _review_state,Y05_PROJECT,Y05_DXF_PATH
from dxf_import.importer import DXFImporter
from dxf_import.source_exclusion import exclusions_from_review_state,manual_overrides_from_review_state
from dxf_import.corner_brace_repair import reconstruct_saved_template_candidate,repair_subject_key
from dxf_import.validation import build_problem_records,build_review_items
state=_review_state(Y05_PROJECT)
importer=DXFImporter(Y05_DXF_PATH).read()
result=importer.convert(layer_roles=state['layer_classification'],excluded_sources=exclusions_from_review_state(state,importer.source_fingerprint).excluded_sources)
items=build_review_items(result,build_problem_records(result,importer.tolerances))
provenance=next(o.corner_brace_repair for o in manual_overrides_from_review_state(state) if o.display_id=='CB66')
item=next(i for i in items if i.role=='corner_brace' and repair_subject_key(result,i,importer.tolerances)==provenance.subject_key)
def local(frame,event,arg):
    if event=='return' and arg is None:
        print('RETURN NONE',frame.f_lineno,flush=True)
        print({k:str(v)[:900] for k,v in frame.f_locals.items() if k in {'resolved_primary','resolved_secondary','primary','selected_matches','extracted','target_walers','target_struts','endpoint_names','transferred','target_evidence','validation','candidate'}},flush=True)
    return local
def glob(frame,event,arg):
    if frame.f_code.co_name=='reconstruct_saved_template_candidate':return local
sys.settrace(glob)
value=reconstruct_saved_template_candidate(result,item,provenance,review_items=items,confirmations={},tolerances=importer.tolerances)
sys.settrace(None)
print('RESULT',value,flush=True)
