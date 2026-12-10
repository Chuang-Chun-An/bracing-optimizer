"""Distinct source units do not require a near-normalization permission."""
from dataclasses import replace
import math
import unittest

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_body_ranking import Y1A_FINITE_SUPPORTS, Y1A_MEMBERS
from tests.test_corner_brace_tolerant_activation import prepare
from tests.test_corner_brace_tolerant_support import sources
from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate


class ExactSourceModelsTests(unittest.TestCase):
    def test_saved_per_body_owner_unknown_keeps_full_unit_proof_not_duplicate_model_error(self):
        group, contexts, _ = sources(Y1A_FINITE_SUPPORTS)
        contexts = (replace(contexts[0], elevation_owner=None, elevation_status='unknown',
            authority='protected', protected_references=(('elevation_record', group.key),),
            target_owners=(group.key,)),)
        prepare(group, contexts)
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation._stage_source_candidates(group, GeometryTolerances())
            self.assertNotIn(group.key, operation._support_evidence)
            roles = dict(corner_brace=[],
                waler=[_member_candidate(*Y1A_MEMBERS[0], handle='W')],
                strut=[_member_candidate(*Y1A_MEMBERS[1], handle='S')])
            operation.activate_deferred_roots(roles, GeometryTolerances())
            self.assertEqual(2, len(roles['corner_brace']))
            operation.project_candidates(roles, [])
            messages = []
            DXFImporter._validate_one_model_per_source(roles, messages, _corner_brace_routes=operation)
            self.assertEqual([], messages)
            self.assertFalse(operation.independent_source_models(
                [roles['corner_brace'][0], roles['corner_brace'][0]], next(iter(group.handles))))
            point = group.primitives[0].points[0]
            group.primitives[0].points[0] = (math.nextafter(point[0], math.inf), point[1])
            self.assertFalse(operation.independent_source_models(roles['corner_brace'], next(iter(group.handles))))
