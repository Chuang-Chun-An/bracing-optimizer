from pathlib import Path
import sys
import json
import hashlib
import logging

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
from bracing_optimizer.application.project_service import ProjectService, ApplyDxfReviewRequest
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
from bracing_optimizer.application.project_checks import check_project

logging.getLogger('ezdxf').setLevel(logging.ERROR)
before = hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest()
importer = DXFImporter(Y1A_DXF_PATH).read()
session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
session.recognize(_internal_layer_roles(importer, Y1A_LAYER_MAPPING))
session.set_elevation_groups({'primary_support': '-3.5', 'beam': '-3.5', 'brace': '-3.5'})
confirmed = []
for item in session.unconfirmed_formal_review_items():
    session.confirm(item)
    confirmed.append((item.kind if hasattr(item, 'kind') else '', item.member_id))
staged = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
    ProjectDataModel(), DxfWorkflowStatus.REVIEW, 'replace', session.result,
    session.serialize_review_state()))
data = staged.project_data
for row in data.struts:
    row['Zoning'] = 'Z1'
report = check_project(data)
print('can_import', session.result.can_import, 'unconfirmed', len(session.unconfirmed_formal_review_items()))
print('basic_errors', [item.message for item in report.basic.errors])
print('readiness', [item.issue.message for item in report.preparation][:12])
print('struts', json.dumps(data.struts, ensure_ascii=True))
print('confirmed', confirmed)
assert hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest() == before
