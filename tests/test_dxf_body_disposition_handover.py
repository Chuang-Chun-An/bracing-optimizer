"""C2: one Body disposition decision precedes the first pair assessment."""
from __future__ import annotations

import copy
import logging
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dxf_import.waler_pair_lifecycle as lifecycle
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.importer import DXFImporter
from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_dxf_initial_design_settings import two_level_source


class BodyDispositionHandoverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'handover.dxf'
        self.roles = two_level_source(self.path)
        self.session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                         support_design_enabled=True, support_design_version=2)

    def recognize(self):
        with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
            return self.session.recognize(self.roles)

    def test_single_finalization_precedes_the_first_pair_lifecycle(self):
        calls = []
        finalize = _CornerBraceRecognitionOperation.finalize_result_body_dispositions
        project = lifecycle.project_waler_lifecycle
        def observed_finalize(operation, result):
            calls.append('finalize')
            return finalize(operation, result)
        def observed_project(workflow, world, **kwargs):
            calls.append('lifecycle')
            return project(workflow, world, **kwargs)
        with patch.object(_CornerBraceRecognitionOperation, 'finalize_result_body_dispositions', observed_finalize), \
                patch.object(lifecycle, 'project_waler_lifecycle', observed_project):
            self.recognize()
        self.assertEqual(calls.count('finalize'), 1)
        self.assertEqual(calls[:2], ['finalize', 'lifecycle'])

    def test_pair_preparation_changing_finalized_facts_fails_closed(self):
        self.recognize()
        live = self.session.world_result
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        project = lifecycle.project_waler_lifecycle
        def late_change(workflow, world, **kwargs):
            world = project(workflow, world, **kwargs)
            strut = world.struts[0]
            return replace(world, struts=(replace(strut, source_handles=(*strut.source_handles, 'LATE')),
                                          *world.struts[1:]))
        with patch.object(lifecycle, 'project_waler_lifecycle', late_change):
            with self.assertRaisesRegex(DXFImportError, '本體處置後的正式關係已變更'):
                self.session.recognize(self.roles)
        self.assertIs(self.session.world_result, live)
        self.assertEqual(self.session.revision, revision)
        self.assertEqual(self.session.serialize_review_state(), before)
        # A retry without the late change publishes normally.
        self.session.recognize(self.roles)
        self.assertEqual(len(self.session.world_result.struts), 1)


if __name__ == '__main__':
    unittest.main()
