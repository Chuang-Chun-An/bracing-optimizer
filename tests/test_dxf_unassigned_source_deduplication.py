"""Unassigned design elevations must not split duplicate drawing evidence."""

import copy
from dataclasses import replace
import json
import logging
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
)
from dxf_import.dialog import DXFImportDialog
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.member_elevations import ElevationRecord
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.source_protection import project_source_protection
from tests.sample_dxf_assets import Y1A_DXF_PATH


class UnassignedSourceDeduplicationTests(unittest.TestCase):
    def setUp(self):
        self.first = SimpleNamespace(source_handles=('A',))
        self.second = SimpleNamespace(source_handles=('B',))
        self.context = ElevationContext(prepare_unassigned_sources=True)

    def test_source_preparation_does_not_supply_an_elevation_or_engineering_connection(self):
        self.assertTrue(self.context.can_deduplicate('brace', self.first, self.second))
        self.assertIsNone(self.context.reading('brace', self.first).value_mm)
        self.assertFalse(self.context.compatible('brace', self.first, 'brace', self.second))
        self.assertFalse(self.context.can_consolidate('brace', self.first, self.second))
        self.assertFalse(ElevationContext().can_deduplicate('brace', self.first, self.second))

    def test_exact_unassigned_formal_owner_can_reassemble_but_independent_sources_cannot(self):
        for subjects, allowed in [(('brace:A|B',), True), (('brace:A', 'brace:B'), False),
                                  (('brace:A',), False), (('brace:A|B|C',), False)]:
            with self.subTest(subjects=subjects):
                context = replace(self.context, preserved_subjects=frozenset(subjects))
                self.assertEqual(context.can_deduplicate('brace', self.first, self.second), allowed)

    def test_elevation_facts_and_unavailable_sources_do_not_use_geometry_fallback(self):
        for status in ('active', 'requires_review', 'disabled', 'dormant'):
            context = replace(self.context, records=(
                ElevationRecord('brace:A', 'brace', 'brace:A', 'brace', -1000, status),
                ElevationRecord('brace:B', 'brace', 'brace:B', 'brace', 0),
            ))
            with self.subTest(status=status):
                self.assertFalse(context.can_deduplicate('brace', self.first, self.second))
        context = replace(self.context, unavailable_subjects=frozenset(('brace:A',)))
        self.assertFalse(context.can_deduplicate('brace', self.first, self.second))
        self.assertFalse(self.context.can_deduplicate('brace', SimpleNamespace(source_handles=()), self.second))


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF test asset unavailable')
class Y1AUnassignedSourceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR))

    def workflow(self, version=2, state=None):
        importer = DXFImporter(Y1A_DXF_PATH).read()
        session = DXFReviewWorkflow(importer, Y1A_DXF_PATH, initial_state=state,
                                    support_design_enabled=True, support_design_version=version,
                                    resume_review=state is not None)
        session.recognize({layer: DXFImportDialog.USE_TO_ROLE[label]
                           for layer, label in Y1A_LAYER_MAPPING.items() if layer in importer.layer_names})
        return session

    def source_pairs(self, session):
        pairs = {tuple(sorted(member.source_handles)) for member in session.world_result.braces}
        self.assertEqual(len(session.world_result.braces), 16)
        self.assertEqual(len(pairs), 16)
        self.assertTrue(all(len(pair) == 2 for pair in pairs))
        self.assertFalse(any(message.code == 'DUPLICATE_ENGINEERING_COMPONENT'
                             for message in session.world_result.messages))
        return pairs

    def commit(self, session, settings):
        session.set_support_design_settings(settings, expected_revision=session.revision,
            source_fingerprint=session._current_source_fingerprint())

    def test_legacy_source_pairs_survive_unset_pause_assignment_clear_and_resume(self):
        legacy_pairs = self.source_pairs(self.workflow(version=1))
        session = self.workflow()
        self.assertEqual(self.source_pairs(session), legacy_pairs)
        self.assertTrue(session.member_elevations.records)
        self.assertTrue(all(record.value_mm == 0 for record in session.member_elevations.records.values()))
        self.assertFalse(session.missing_elevations())
        self.commit(session, MemberDesignSettings())  # Explicit clear, rather than fresh v2 default.
        self.assertEqual(self.source_pairs(session), legacy_pairs)
        self.assertFalse(session.member_elevations.records)
        self.assertTrue(session.missing_elevations())
        self.assertTrue(all(session.elevation('brace', member.id).value_mm is None
                            for member in session.world_result.braces))
        state = json.loads(json.dumps(session.serialize_review_state()))
        aliases = {'brace:' + handle for pair in legacy_pairs for handle in pair}
        self.assertFalse(aliases.intersection(state['elevation_independent_subjects']['subjects']))
        protection = project_source_protection(saved_state=state)
        self.assertTrue({handle for pair in legacy_pairs for handle in pair} <= protection.handles)
        session = self.workflow(state=state)
        self.assertEqual(self.source_pairs(session), legacy_pairs)
        self.assertFalse(session.member_elevations.records)
        entries = session.support_design_entries()
        settings = MemberDesignSettings(zones=(MemberDesignZone('A', 'A', -3500),),
            assignments=tuple(MemberAssignment(entry.role, entry.key, 'A') for entry in entries
                              if entry.role != 'beam' and entry.eligible),
            beam_settings=tuple(BeamDesignSetting(entry.key, elevation_mm=-3500) for entry in entries
                                if entry.role == 'beam' and entry.eligible))
        self.commit(session, settings)
        self.assertEqual(self.source_pairs(session), legacy_pairs)
        # explain-missing-elevation-blocking: the 15 block Struts vanished after
        # the clear (their span needs same-elevation Walers) and are no design
        # entries, so they stay missing; every other member is now set.
        missing = session.missing_elevations()
        vanished = {message.source_handles for message in session.world_result.messages
                    if message.code == 'BIM_BLOCK_WALER_SPAN_INCOMPLETE'}
        self.assertFalse(session.world_result.struts)
        self.assertEqual(len(vanished), 15)
        self.assertEqual(sorted(missing), sorted(('strut', '支撐來源 ' + ', '.join(handles),
                                                  '未設定中心高程；請至設計分區與型式設定。')
                                                 for handles in vanished))
        before = copy.deepcopy(session.serialize_review_state())
        with patch.object(session.importer, 'convert', side_effect=ValueError('recognition failed')):
            with self.assertRaisesRegex(ValueError, 'recognition failed'):
                self.commit(session, replace(settings, zones=(MemberDesignZone('A', 'A', -4000),)))
        self.assertEqual(session.serialize_review_state(), before)
        cleared = replace(settings, zones=(MemberDesignZone('A', 'A'),),
                          beam_settings=tuple(replace(beam, elevation_mm=None) for beam in settings.beam_settings))
        self.commit(session, cleared)
        session.recognize(session.layer_roles)
        self.assertEqual(self.source_pairs(session), legacy_pairs)
        self.assertFalse(session.member_elevations.records)
        state = json.loads(json.dumps(session.serialize_review_state()))
        resumed = self.workflow(state=state)
        self.assertEqual(self.source_pairs(resumed), legacy_pairs)
        self.assertFalse(resumed.member_elevations.records)
        self.assertTrue(resumed.missing_elevations())


if __name__ == '__main__':
    unittest.main()
