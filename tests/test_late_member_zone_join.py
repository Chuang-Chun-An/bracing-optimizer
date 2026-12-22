"""Late recognized members join the one zone their own kind uses."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest import mock

from bracing_optimizer.domain.member_design import (
    MemberAssignment, MemberDesignSettings, MemberDesignZone, MemberForm, ZoneForms,
)
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.initial_design_settings import formal_subject_keys, late_member_assignments
from dxf_import.models import DXFImportError, ExcludedSource
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles

LAYERS = {'W1': 'waler', 'W2': 'waler_secondary'}


def _member(handle, layer='S', source='auto'):
    return SimpleNamespace(source_handles=(handle,), source_layer=layer, selection_source=source)


def _result(walers=(), struts=(), braces=(), corner_braces=(), excluded=()):
    return SimpleNamespace(walers=tuple(walers), struts=tuple(struts), braces=tuple(braces),
                           corner_braces=tuple(corner_braces), beams=(), columns=(),
                           excluded_sources=tuple(excluded), layer_classification=LAYERS)


FORMS = (MemberForm('W-T1', 'waler'), MemberForm('S-T1', 'strut'), MemberForm('C-T1', 'corner_brace'))
FULL = ZoneForms(waler='W-T1', strut='S-T1', corner_brace='C-T1')


def _settings(*assignments, zones=None):
    zones = zones or (MemberDesignZone('DZ1', '一般構件分區1', 0, FULL),
                      MemberDesignZone('DZ2', '第二層圍令分區1', 100, FULL))
    return MemberDesignSettings(forms=FORMS, zones=zones,
                                assignments=tuple(MemberAssignment(*a) for a in assignments))


def _joined(before, after):
    return {(a.role, a.member_id, a.zone_id) for a in after.assignments} - {
        (a.role, a.member_id, a.zone_id) for a in before.assignments}


class LateMemberAssignmentTests(unittest.TestCase):
    def test_joins_the_one_zone_of_its_kind(self):
        result = _result(corner_braces=(_member('A'), _member('B'), _member('L')))
        settings = _settings(('corner_brace', 'corner_brace:A', 'DZ1'), ('corner_brace', 'corner_brace:B', 'DZ1'))
        seen = frozenset({('corner_brace', 'corner_brace:A'), ('corner_brace', 'corner_brace:B')})
        after = late_member_assignments(result, settings, seen)
        self.assertEqual(_joined(settings, after), {('corner_brace', 'corner_brace:L', 'DZ1')})
        self.assertEqual(after.zones, settings.zones)
        self.assertEqual(after.forms, settings.forms)

    def test_kind_split_over_two_zones_stays_unassigned(self):
        result = _result(corner_braces=(_member('A'), _member('B'), _member('L')))
        settings = _settings(('corner_brace', 'corner_brace:A', 'DZ1'), ('corner_brace', 'corner_brace:B', 'DZ2'))
        seen = frozenset({('corner_brace', 'corner_brace:A'), ('corner_brace', 'corner_brace:B')})
        self.assertIs(late_member_assignments(result, settings, seen), settings)

    def test_no_reference_of_its_own_kind_never_borrows_another_role(self):
        result = _result(struts=(_member('S1'),), corner_braces=(_member('L'),))
        settings = _settings(('strut', 'strut:S1', 'DZ1'))
        self.assertIs(late_member_assignments(result, settings, frozenset({('strut', 'strut:S1')})), settings)

    def test_waler_levels_are_separate_kinds(self):
        result = _result(walers=(_member('P', 'W1'), _member('Q', 'W2'), _member('L', 'W2')))
        settings = _settings(('waler', 'waler:P', 'DZ1'), ('waler', 'waler:Q', 'DZ2'))
        seen = frozenset({('waler', 'waler:P'), ('waler', 'waler:Q')})
        after = late_member_assignments(result, settings, seen)
        self.assertEqual(_joined(settings, after), {('waler', 'waler:L', 'DZ2')})

    def test_seen_member_moved_out_of_a_zone_stays_unassigned(self):
        result = _result(corner_braces=(_member('A'), _member('M')))
        settings = _settings(('corner_brace', 'corner_brace:A', 'DZ1'))
        seen = frozenset({('corner_brace', 'corner_brace:A'), ('corner_brace', 'corner_brace:M')})
        self.assertIs(late_member_assignments(result, settings, seen), settings)

    def test_restored_excluded_and_manual_members_are_left_alone(self):
        result = _result(
            corner_braces=(_member('A'), _member('R'), _member('X'), _member('H', source='cad_manual')),
            excluded=(ExcludedSource('corner_brace', ('X',)),),
        )
        settings = _settings(('corner_brace', 'corner_brace:A', 'DZ1'))
        seen = frozenset({('corner_brace', 'corner_brace:A')})
        self.assertIs(late_member_assignments(result, settings, seen, frozenset({'corner_brace:R'})), settings)

    def test_zone_without_a_form_for_the_role_is_not_joined(self):
        zones = (MemberDesignZone('DZ1', '一般構件分區1', 0, ZoneForms(strut='S-T1')),)
        result = _result(corner_braces=(_member('A'), _member('L')))
        settings = replace(_settings(zones=zones),
                           assignments=(MemberAssignment('corner_brace', 'corner_brace:A', 'DZ1'),))
        seen = frozenset({('corner_brace', 'corner_brace:A')})
        self.assertIs(late_member_assignments(result, settings, seen), settings)

    def test_unresolved_brace_joins_like_the_first_recognition(self):
        result = _result(braces=(_member('B1'), _member('B2', source='unresolved')))
        zones = (MemberDesignZone('DZ1', '一般構件分區1', 0, ZoneForms(brace='B-T1')),)
        settings = MemberDesignSettings(forms=(MemberForm('B-T1', 'brace'),), zones=zones,
                                        assignments=(MemberAssignment('brace', 'brace:B1', 'DZ1'),))
        after = late_member_assignments(result, settings, frozenset({('brace', 'brace:B1')}))
        self.assertEqual(_joined(settings, after), {('brace', 'brace:B2', 'DZ1')})


def _session(**kwargs) -> DXFReviewWorkflow:
    return DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
                             support_design_enabled=True, support_design_version=2, **kwargs)


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF asset unavailable')
class LateMemberWorkflowTests(unittest.TestCase):
    """Y1A has no late member, so one is simulated by forgetting a strut."""

    @classmethod
    def setUpClass(cls):
        session = _session()
        session.recognize(_internal_layer_roles(session.importer, Y1A_LAYER_MAPPING))
        struts = [i for i in session.review_items if i.role == 'strut' and i.status != 'excluded']
        cls.excluded_item, cls.unzoned_item = struts[0], struts[1]
        settings = session.support_design_state.settings
        cls.unzoned = next(a for a in settings.assignments if a.role == 'strut'
                           and a.member_id.endswith(':' + '|'.join(cls.unzoned_item.source_handles)))
        # The user moves one recognized strut out of its zone.
        session.set_support_design_settings(
            replace(settings, assignments=tuple(a for a in settings.assignments if a != cls.unzoned)),
            expected_revision=session.revision,
            source_fingerprint=session._current_source_fingerprint(),
        )
        cls.base = session

    def setUp(self):
        import copy
        self.session = copy.deepcopy(self.base)
        self.assertNotIn(self.unzoned, self.session.support_design_state.settings.assignments)

    def forget_unzoned(self):
        """Pretend the unzoned strut never was formal: the simulated late member."""
        real = DXFReviewWorkflow._seen_formal_subjects
        key = (self.unzoned.role, self.unzoned.member_id)
        return mock.patch.object(DXFReviewWorkflow, '_seen_formal_subjects', autospec=True,
                                 side_effect=lambda own: real(own) - {key})

    def count_recognitions(self):
        real, calls = DXFReviewWorkflow._recognize_staged, []

        def counted(own, *args, **kwargs):
            calls.append(kwargs.get('elevation_state') is not None)
            return real(own, *args, **kwargs)

        return mock.patch.object(DXFReviewWorkflow, '_recognize_staged', autospec=True,
                                 side_effect=counted), calls

    def plan_other_strut_exclusion(self):
        self.session.mark_source_exclusion(self.excluded_item)
        return self.session.plan_pending_source_exclusions()

    def test_memory_holds_formal_members_and_is_never_saved(self):
        self.assertEqual(formal_subject_keys(self.session.world_result) - self.session._formal_subjects_seen,
                         frozenset())
        state = self.session.serialize_review_state()
        self.assertNotIn('formal_subjects_seen', repr(sorted(state)))
        self.assertNotIn('_formal_subjects_seen', state)

    def test_member_moved_out_of_zone_stays_unassigned_after_exclusion(self):
        patch, calls = self.count_recognitions()
        with patch:
            plan = self.plan_other_strut_exclusion()
        self.assertEqual(calls, [False])
        self.session.commit_source_exclusion_plan(plan)
        self.assertIsNone(plan.support_design_state)
        self.assertNotIn(self.unzoned, self.session.support_design_state.settings.assignments)

    def test_never_seen_member_joins_and_is_recognized_again_with_its_zone(self):
        patch, calls = self.count_recognitions()
        with self.forget_unzoned(), patch:
            plan = self.plan_other_strut_exclusion()
        # One ordinary recognition, then one with the joined zone's heights.
        self.assertEqual(calls, [False, True])
        self.session.commit_source_exclusion_plan(plan)
        self.assertIsNotNone(plan.support_design_state)
        self.assertEqual(plan.support_design_state, self.session.support_design_state)
        self.assertIn(self.unzoned, self.session.support_design_state.settings.assignments)
        self.assertFalse(any('尚未指定設計分區' in r.description for r in self.session.problem_records))
        self.assertIn((self.unzoned.role, self.unzoned.member_id), self.session._formal_subjects_seen)

    def test_failed_adoption_restores_settings_and_memory(self):
        with self.forget_unzoned():
            plan = self.plan_other_strut_exclusion()
        self.assertIsNotNone(plan.support_design_state)
        before = (self.session.support_design_state, self.session._formal_subjects_seen, self.session.revision)

        def adopt_then_fail(own, adopted):
            own.support_design_state = adopted.support_design_state
            own._formal_subjects_seen = frozenset()
            raise RuntimeError('boom')

        with mock.patch.object(DXFReviewWorkflow, '_adopt_source_exclusion_plan', autospec=True,
                               side_effect=adopt_then_fail):
            with self.assertRaises(RuntimeError):
                self.session.commit_source_exclusion_plan(plan)
        self.assertEqual((self.session.support_design_state, self.session._formal_subjects_seen,
                          self.session.revision), before)

    def test_restored_source_is_not_joined(self):
        self.session.mark_source_exclusion(self.unzoned_item)
        self.session.commit_source_exclusion_plan(self.session.plan_pending_source_exclusions())
        item = next(i for i in self.session.review_items
                    if i.status == 'excluded' and i.source_handles == self.unzoned_item.source_handles)
        with self.forget_unzoned():
            plan, restoring, _ = self.session.plan_source_exclusion_for_item(item)
        self.assertTrue(restoring)
        self.assertIsNone(plan.support_design_state)

    def test_zone_edit_rebuild_joins_never_seen_member(self):
        settings = self.session.support_design_state.settings
        zone = settings.zones[0]
        with self.forget_unzoned():
            self.session.set_support_design_settings(
                replace(settings, zones=(replace(zone, elevation_mm=-3500), *settings.zones[1:])),
                expected_revision=self.session.revision,
                source_fingerprint=self.session._current_source_fingerprint(),
            )
        self.assertIn(replace(self.unzoned, zone_id=zone.id),
                      self.session.support_design_state.settings.assignments)

    def _growth(self, rounds):
        """Fake ``rounds`` rounds that each reveal one more member, reusing one recognition."""
        real, first, grown = DXFReviewWorkflow._recognize_staged, [], []

        def recognize_once(own, *args, **kwargs):
            if not first:
                first.append(real(own, *args, **kwargs))
            return first[0]

        def grow(result, settings, *args):
            if rounds is not None and len(grown) >= rounds:
                return settings
            grown.append(1)
            zone = settings.zones[0].id
            return replace(settings, assignments=(
                *settings.assignments, MemberAssignment('strut', f'strut:LATE{len(grown)}', zone)))

        return (mock.patch('dxf_import.initial_design_settings.late_member_assignments', side_effect=grow),
                mock.patch.object(DXFReviewWorkflow, '_recognize_staged', autospec=True,
                                  side_effect=recognize_once), grown)

    def test_several_rounds_of_growth_converge(self):
        rounds = len(self.session.world_result.struts) + len(self.session.world_result.walers)
        late, recognize, grown = self._growth(rounds)
        with late, recognize:
            plan = self.plan_other_strut_exclusion()
        self.assertEqual(len(grown), rounds)
        self.assertIn(MemberAssignment('strut', f'strut:LATE{rounds}', plan.support_design_state.settings.zones[0].id),
                      plan.support_design_state.settings.assignments)

    def test_endless_growth_is_refused_without_publishing(self):
        before = (self.session.support_design_state, self.session.excluded_sources, self.session.revision)
        late, recognize, _ = self._growth(None)
        self.session.mark_source_exclusion(self.excluded_item)
        with late, recognize:
            with self.assertRaisesRegex(DXFImportError, '未收斂'):
                self.session.plan_pending_source_exclusions()
        self.assertEqual((self.session.support_design_state, self.session.excluded_sources,
                          self.session.revision), before)

if __name__ == '__main__':
    unittest.main()
