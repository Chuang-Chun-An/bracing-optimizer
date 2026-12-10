"""Gate B: explicit owner, lossless Review persistence and source lifecycle."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
from bracing_optimizer.infrastructure.project_persistence import (
    ProjectSerializer, PROJECT_SCHEMA_VERSION, DxfWorkflowStatus, DxfAssetManager,
    DxfStatus, ProjectPersistenceError,
)
from dxf_import.double_waler_persistence import WALER_SETTINGS_REVIEW_KEY
from dxf_import.importer import DXFImporter
from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
from dxf_import.review_recovery import ReviewRecoveryStatus
from dxf_import.source_exclusion import source_file_fingerprint
from dxf_import.waler_group_projection import project_waler_groups
from dxf_import.waler_pair_lifecycle import QUARANTINE_CODE
from dxf_import.waler_pair_models import (
    WalerPairSettings, WalerPairState, parse_waler_pair_settings, serialize_waler_pair_settings,
)
from dxf_import.waler_pair_projection import bind_waler_pair_sources
from tests import test_double_waler_state as source_fixtures
from tests.test_dxf_manual_double_support import pair as support_pair
from tests.test_waler_pair_projection import source_result, pair_for
from tests.test_waler_pair_workflow import mixed_session, snapshot
from tests.test_project_persistence import payload, create_dxf, import_state
from tests.waler_split_fixtures import write_split_dxf, open_split_workflow


def raw_settings(settings):
    return json.loads(json.dumps(serialize_waler_pair_settings(settings)))


def resumed(session, state, *, result=None):
    return DXFReviewWorkflow(session.importer, session.file_path, initial_state=state,
        initial_world_result=session.world_result if result is None else result, resume_review=True)


class WalerSettingsOwnerTests(unittest.TestCase):
    def test_pause_resume_after_other_review_edit_keeps_intentions_and_occupancy(self):
        session = mixed_session()
        pair = pair_for(session.world_result)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), pair))
        session.set_material_spec('W3', 'H400')
        session.reapply_coordinate_system('world')
        saved = session.serialize_review_state()
        self.assertEqual(saved['review_state_version'], 2)
        self.assertEqual(saved['double_waler_settings'], raw_settings(session.waler_pair_settings))
        expected = bind_waler_pair_sources(session.world_result, session.waler_pair_settings).occupancy
        restored = resumed(session, saved)
        self.assertEqual(bind_waler_pair_sources(restored.world_result, restored.waler_pair_settings).occupancy, expected)
        self.assertEqual(restored.serialize_review_state()['double_waler_settings'], saved['double_waler_settings'])
        self.assertEqual(restored.world_result.walers[2].material_spec, 'H400')
        encoded = json.dumps(saved['double_waler_settings'])
        for forbidden in ('member_ids', 'group_id', 'occupancy', 'allows_pair_permission', 'current_valid'):
            self.assertNotIn(forbidden, encoded)

    def test_no_result_and_result_serialization_preserve_exact_known_and_unknown_json_without_binding(self):
        template = mixed_session()
        valid = raw_settings(WalerPairSettings(manual_pairs=(pair_for(template.world_result),)))
        valid['manual_pairs'] *= 2
        for raw in (valid, {'format_version': 9, 'future': {'values': [None, True, 1.25, '來源']}},
                    {'format_version': 1, 'manual_pairs': [None], 'excluded_auto_pairs': []}):
            state = template.serialize_review_state()
            state['double_waler_settings'] = deepcopy(raw)
            for with_result in (False, True):
                current = resumed(template, state) if with_result else DXFReviewWorkflow(
                    template.importer, template.file_path, initial_state=state, resume_review=True)
                with patch('dxf_import.waler_pair_projection.bind_waler_pair_sources', side_effect=AssertionError), \
                     patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError), \
                     patch.object(DXFImporter, 'convert', side_effect=AssertionError):
                    output = current.serialize_review_state()
                self.assertEqual(output['double_waler_settings'], raw)
                raw_copy = deepcopy(output)
                self.assertEqual(ProjectSerializer.prepare_for_load(payload(output))['dxf_import_state']['double_waler_settings'], raw)
                self.assertEqual(output, raw_copy)

    def test_old_v2_without_block_has_empty_new_owner_and_no_key_added(self):
        session = mixed_session()
        saved = session.serialize_review_state()
        self.assertNotIn('double_waler_settings', saved)
        restored = resumed(session, saved)
        self.assertEqual(restored.waler_pair_settings, WalerPairSettings())
        self.assertNotIn('double_waler_settings', restored.serialize_review_state())

    def test_unknown_corrupt_and_conflict_lock_only_waler_edits_and_block_complete(self):
        session = mixed_session()
        ab, ac = pair_for(session.world_result), pair_for(session.world_result, 0, 2)
        for raw in (
            {'format_version': 99, 'future': [{'nested': 'keep'}]},
            {'format_version': 1, 'manual_pairs': [ab.to_dict(), None], 'excluded_auto_pairs': []},
            raw_settings(WalerPairSettings(manual_pairs=(ab, ac))),
        ):
            state = session.serialize_review_state();state['double_waler_settings'] = raw
            current = resumed(session, state)
            self.assertFalse(current.completion_status().can_import)
            self.assertIn(QUARANTINE_CODE, {m.code for m in current.result.messages})
            self.assertFalse(project_waler_groups(current.result).groups)
            with self.assertRaises(DXFImportError):
                current.result.to_project_rows()
            before = snapshot(current)
            with self.assertRaises(DXFImportError):
                current.add_double_waler_to_draft(current.double_support_settings_draft(), ab)
            self.assertEqual(snapshot(current), before)
            draft = current.add_double_support_to_draft(current.double_support_settings_draft(), support_pair())
            current.commit_double_support_settings(draft)
            current.set_material_spec('W4', 'H400')
            self.assertEqual(current.serialize_review_state()['double_waler_settings'], raw)
            self.assertFalse(current.completion_status().can_import)

    def test_unresolved_releases_both_and_restored_conflict_has_no_winner(self):
        session = mixed_session()
        original = session.world_result
        ab, ac = pair_for(original), pair_for(original, 0, 2)
        session.waler_pair_settings = WalerPairSettings(manual_pairs=(ab,))
        session.world_result = replace(original, walers=(original.walers[0], *original.walers[2:]))
        session._rebuild_derived_state()
        self.assertFalse(bind_waler_pair_sources(session.world_result, session.waler_pair_settings).occupancy.entries)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), ac))
        saved = session.serialize_review_state()['double_waler_settings']
        session.world_result = original
        session._rebuild_derived_state()
        self.assertFalse(project_waler_groups(session.result).groups)
        self.assertFalse(bind_waler_pair_sources(session.world_result, session.waler_pair_settings).occupancy.entries)
        self.assertEqual(session.serialize_review_state()['double_waler_settings'], saved)
        self.assertFalse(session.completion_status().can_import)

    def test_partial_and_fully_missing_manual_can_be_removed_by_saved_key(self):
        for keep in ((0, 2), (2,)):
            session = mixed_session();base = session.world_result;pair = pair_for(base)
            session.waler_pair_settings = WalerPairSettings(manual_pairs=(pair,))
            session.world_result = replace(base, walers=tuple(base.walers[i] for i in keep), struts=())
            session._rebuild_derived_state()
            draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), pair, origin='manual')
            session.commit_double_support_settings(draft)
            self.assertFalse(session.waler_pair_settings.manual_pairs)
            self.assertEqual(session.waler_pair_settings.excluded_auto_pairs, (pair,))

    def test_pending_owner_locks_unknown_data_and_survives_support_only_commit(self):
        session = mixed_session();saved = session.serialize_review_state()
        raw = {'format_version': 19, 'future': [True, {'keep': None}]}
        saved[WALER_SETTINGS_REVIEW_KEY] = raw
        current = resumed(session, saved)
        self.assertFalse(current.completion_status().can_import)
        self.assertTrue(current.waler_pair_draft_projection(current.double_support_settings_draft()).quarantine.locked)
        with self.assertRaises(DXFImportError):
            current.add_double_waler_to_draft(current.double_support_settings_draft(), pair_for(session.world_result))
        current.commit_double_support_settings(current.add_double_support_to_draft(current.double_support_settings_draft(), support_pair()))
        self.assertEqual(current.serialize_review_state()[WALER_SETTINGS_REVIEW_KEY], raw)
        self.assertNotIn('double_waler_settings', current.serialize_review_state())

    def test_pending_only_known_record_remains_inactive_and_can_be_removed_by_saved_key(self):
        template = mixed_session();pair = pair_for(template.world_result)
        saved = template.serialize_review_state()
        raw = raw_settings(WalerPairSettings(manual_pairs=(pair,)))
        saved[WALER_SETTINGS_REVIEW_KEY] = raw
        current = resumed(template, saved)
        self.assertFalse(project_waler_groups(current.result).groups)
        self.assertEqual(current.serialize_review_state()[WALER_SETTINGS_REVIEW_KEY], raw)
        current.commit_double_support_settings(current.remove_double_waler_from_draft(
            current.double_support_settings_draft(), pair, origin='manual'))
        self.assertNotIn(WALER_SETTINGS_REVIEW_KEY, current.serialize_review_state())
        self.assertEqual(current.waler_pair_settings.excluded_auto_pairs, (pair,))

    def test_explicit_different_pair_rebuild_is_atomic_and_pending_baseline_cannot_be_reused(self):
        template = mixed_session();base = template.world_result
        ab, ac, cd = pair_for(base), pair_for(base, 0, 2), pair_for(base, 2, 3)
        saved = template.serialize_review_state()
        raw = raw_settings(WalerPairSettings(manual_pairs=(ab,)))
        saved['double_waler_settings'] = raw;saved[WALER_SETTINGS_REVIEW_KEY] = deepcopy(raw)
        session = resumed(template, saved)
        before = snapshot(session)
        with self.assertRaises(DXFImportError):
            session.rebuild_double_waler_in_draft(session.double_support_settings_draft(), ab, cd)
        self.assertEqual(snapshot(session), before)
        draft = session.rebuild_double_waler_in_draft(session.double_support_settings_draft(), ab, ac)
        with patch.object(DXFReviewWorkflow, '_mutation_result', side_effect=RuntimeError('late failure')):
            with self.assertRaises(RuntimeError):
                session.commit_double_support_settings(draft)
        self.assertEqual(snapshot(session), before)
        session.commit_double_support_settings(draft)
        self.assertEqual(session.waler_pair_settings.manual_pairs, (ac,))
        self.assertIn(ab, session.waler_pair_settings.excluded_auto_pairs)
        self.assertNotIn(WALER_SETTINGS_REVIEW_KEY, session.serialize_review_state())
        with self.assertRaises(DXFImportError):
            session.commit_double_support_settings(draft)


class WalerSettingsSourceLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.fixture = source_fixtures.DoubleWalerParentLifecycleTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.session = self.fixture.workflow
        children = self.fixture.children(self.session.world_result)
        from dxf_import.waler_pair_models import WalerPairDefinition, waler_source_reference
        self.pair = WalerPairDefinition(*(waler_source_reference(m, self.session.layer_roles) for m in children))

    def manual_original(self):
        session = self.session
        draft = session.remove_double_waler_from_draft(session.double_support_settings_draft(), self.pair, origin='auto')
        session.commit_double_support_settings(draft)
        session.commit_double_support_settings(session.add_double_waler_to_draft(session.double_support_settings_draft(), self.pair))

    def test_auto_exclusion_and_manual_exact_child_restore_survive_real_recognition_and_renumbering(self):
        session = self.session
        session.commit_double_support_settings(session.remove_double_waler_from_draft(
            session.double_support_settings_draft(), self.pair, origin='auto'))
        saved = session.serialize_review_state()
        restored = DXFReviewWorkflow(session.importer, session.file_path, initial_state=saved, resume_review=True)
        restored.recognize(session.layer_roles)
        self.assertFalse(project_waler_groups(restored.result).groups)
        self.assertTrue(all(m.engineering_line_authority not in {'paired_face', 'paired_axis'} for m in restored.world_result.walers))
        restored.commit_double_support_settings(restored.add_double_waler_to_draft(restored.double_support_settings_draft(), self.pair))
        saved = restored.serialize_review_state()
        again = DXFReviewWorkflow(session.importer, session.file_path, initial_state=saved, resume_review=True)
        again.recognize(session.layer_roles)
        self.assertEqual(project_waler_groups(again.result).groups[0].pair, self.pair)
        self.assertEqual(again.waler_pair_settings.excluded_auto_pairs, (self.pair,))
        self.assertTrue(any(m.engineering_line_authority == 'paired_face' for m in again.world_result.walers))
        again.world_result = replace(again.world_result, walers=tuple(replace(m, id='new-'+m.id) for m in reversed(again.world_result.walers)))
        again._rebuild_derived_state()
        self.assertEqual(project_waler_groups(again.result).groups[0].pair, self.pair)

    def test_real_source_exclusion_restore_rebinds_both_children(self):
        self.manual_original();session = self.session
        child = self.fixture.children(session.world_result)[0]
        item = next(i for i in session.review_items if i.member_id == child.id)
        before = snapshot(session)
        plan, _, _ = session.plan_source_exclusion_for_item(item)
        self.assertEqual(snapshot(session), before)
        session.commit_source_exclusion_plan(plan)
        self.assertFalse(bind_waler_pair_sources(session.world_result, session.waler_pair_settings).occupancy.entries)
        saved = session.serialize_review_state()['double_waler_settings']
        item = next(i for i in session.review_items if i.status == 'excluded' and self.fixture.root in i.source_handles)
        plan, _, _ = session.plan_source_exclusion_for_item(item)
        session.commit_source_exclusion_plan(plan)
        self.assertEqual(project_waler_groups(session.result).groups[0].pair, self.pair)
        self.assertEqual(session.serialize_review_state()['double_waler_settings'], saved)

    def recovered(self):
        self.manual_original()
        saved = self.session.serialize_review_state()
        candidate = Path(self.fixture.temp.name)/'changed.dxf'
        document = ezdxf.readfile(self.fixture.path);document.modelspace().add_point((123., 456.));document.saveas(candidate)
        recovery = ReviewRecoveryPlanner(geometry_tolerance_mm=5., ambiguity_tolerance_mm=.1).plan(
            candidate, source_file_fingerprint(candidate), saved, 'baseline')
        self.assertEqual(recovery.status, ReviewRecoveryStatus.COMPATIBLE_RECOVERY_AVAILABLE, recovery.detail_lines)
        return saved, recovery.plan.stage, candidate

    def test_changed_content_fresh_candidate_and_final_state_keep_raw_but_no_group_occupancy_or_grant(self):
        saved, stage, path = self.recovered()
        state = stage.recovered_state
        self.assertEqual(state['double_waler_settings'], saved['double_waler_settings'])
        self.assertEqual(state[WALER_SETTINGS_REVIEW_KEY], saved['double_waler_settings'])
        self.assertFalse(project_waler_groups(stage.world_result).groups)
        self.assertTrue(all(m.engineering_line_authority not in {'paired_face', 'paired_axis'} for m in stage.world_result.walers))
        importer = DXFImporter(path).read()
        current = DXFReviewWorkflow(importer, path, initial_state=state, initial_world_result=stage.world_result, resume_review=True)
        projection = current.waler_pair_draft_projection(current.double_support_settings_draft())
        self.assertFalse(projection.occupancy.entries)
        self.assertIn(WalerPairState.REQUIRES_REVIEW, {r.state for r in projection.resolutions})
        self.assertEqual(current.serialize_review_state()[WALER_SETTINGS_REVIEW_KEY], state[WALER_SETTINGS_REVIEW_KEY])
        with self.assertRaises(DXFImportError):
            current.add_double_waler_to_draft(current.double_support_settings_draft(), self.pair)
        current.set_elevation_groups({'primary_support': '0'})
        before = snapshot(current)
        draft = current.rebuild_double_waler_in_draft(current.double_support_settings_draft(), self.pair, self.pair)
        self.assertEqual(snapshot(current), before)
        current.commit_double_support_settings(draft)
        self.assertNotIn(WALER_SETTINGS_REVIEW_KEY, current.serialize_review_state())
        self.assertEqual(project_waler_groups(current.result).groups[0].pair, self.pair)

    def test_changed_content_pending_record_can_be_explicitly_removed_without_reviving_auto(self):
        _, stage, path = self.recovered()
        current = DXFReviewWorkflow(DXFImporter(path).read(), path, initial_state=stage.recovered_state,
            initial_world_result=stage.world_result, resume_review=True)
        draft = current.remove_double_waler_from_draft(current.double_support_settings_draft(), self.pair, origin='manual')
        current.commit_double_support_settings(draft)
        self.assertNotIn(WALER_SETTINGS_REVIEW_KEY, current.serialize_review_state())
        self.assertFalse(project_waler_groups(current.result).groups)
        self.assertEqual(current.waler_pair_settings.excluded_auto_pairs, (self.pair,))

    def test_changed_content_unknown_and_corrupt_blocks_keep_raw_in_fresh_candidate(self):
        candidate = Path(self.fixture.temp.name)/'future.dxf'
        document = ezdxf.readfile(self.fixture.path);document.modelspace().add_point((123., 456.));document.saveas(candidate)
        for raw in ({'format_version': 99, 'future': [False, {'keep': 3}]},
                    {'format_version': 1, 'manual_pairs': [None], 'excluded_auto_pairs': []}):
            saved = self.session.serialize_review_state();saved['double_waler_settings'] = raw
            recovered = ReviewRecoveryPlanner(geometry_tolerance_mm=5., ambiguity_tolerance_mm=.1).plan(
                candidate, source_file_fingerprint(candidate), saved, 'baseline')
            self.assertEqual(recovered.status, ReviewRecoveryStatus.COMPATIBLE_RECOVERY_AVAILABLE, recovered.detail_lines)
            stage = recovered.plan.stage
            self.assertEqual(stage.recovered_state['double_waler_settings'], raw)
            self.assertEqual(stage.recovered_state[WALER_SETTINGS_REVIEW_KEY], raw)
            self.assertFalse(stage.world_result.can_import)
            self.assertFalse(project_waler_groups(stage.world_result).groups)
            self.assertTrue(all(m.engineering_line_authority not in {'paired_face', 'paired_axis'} for m in stage.world_result.walers))


class WalerSettingsProjectFileTests(unittest.TestCase):
    def test_completed_prepare_hydrate_payload_save_open_preserves_new_json_rows_and_history_without_runtime(self):
        session = mixed_session();pair = pair_for(session.world_result)
        valid = raw_settings(WalerPairSettings(manual_pairs=(pair,), excluded_auto_pairs=(pair,)))
        for raw in (valid, {'format_version': 99, 'future': [None, {'keep': '資料'}]},
                    {'format_version': 1, 'manual_pairs': [None], 'excluded_auto_pairs': []},
                    raw_settings(WalerPairSettings(manual_pairs=(pair, pair_for(session.world_result, 0, 2))))):
            from tests.test_double_waler_results import pair_candidate
            from bracing_optimizer.application.project_results import ProjectResultModel
            data, candidate = pair_candidate()
            results = ProjectResultModel().stage_single_waler_result(candidate, data.walers, project_data=data).project_results
            self.assertEqual(len(results.plan_records), 2)
            initial = ProjectService().build_project_payload(BuildProjectPayloadRequest('gate B history', data, results,
                DxfWorkflowStatus.COMPLETED, {'review_state_version': 2, 'double_waler_settings': raw}, None))
            before = deepcopy(initial)
            with tempfile.TemporaryDirectory() as temp, \
                 patch.object(DXFImporter, 'convert', side_effect=AssertionError), \
                 patch('dxf_import.double_waler_contact_refresh.refresh_double_waler_contacts', side_effect=AssertionError), \
                 patch('dxf_import.double_waler_contact_refresh.derive_configured_double_waler_contacts', side_effect=AssertionError), \
                 patch('dxf_import.waler_pair_projection.bind_waler_pair_sources', side_effect=AssertionError), \
                 patch('dxf_import.waler_pair_projection.prepare_waler_pair_settings', side_effect=AssertionError), \
                 patch('dxf_import.waler_group_projection.project_waler_groups', side_effect=AssertionError):
                service = ProjectService()
                hydrated = service.hydrate_project(ProjectSerializer.prepare_for_load(initial))
                request = BuildProjectPayloadRequest('gate B', hydrated.project_data, hydrated.project_results,
                    DxfWorkflowStatus.COMPLETED, hydrated.dxf_import_state, None)
                output = service.build_project_payload(request)
                expected_rows, expected_history = deepcopy(output['input_data']), deepcopy(output['result'])
                path = Path(temp)/'project.json'
                DxfAssetManager().save_project(path, output, active_source=None, existing_asset=None)
                loaded = json.loads(path.read_text(encoding='utf-8'))
                restored = service.hydrate_project(ProjectSerializer.prepare_for_load(loaded))
                self.assertEqual(restored.dxf_import_state['double_waler_settings'], raw)
                self.assertEqual(loaded['input_data'], expected_rows)
                self.assertEqual(loaded['result'], expected_history)
                self.assertEqual(loaded['schema_version'], PROJECT_SCHEMA_VERSION)
                self.assertEqual(loaded['result']['format_version'], 1)
            self.assertEqual(initial, before)

    def test_new_settings_survive_json_and_managed_dxf_atomic_failure(self):
        raw = raw_settings(WalerPairSettings(manual_pairs=(pair_for(source_result()),)))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp);source = create_dxf(root/'original.dxf');replacement = create_dxf(root/'replacement.dxf', offset=4000)
            path = root/'project'/'project.json';manager = DxfAssetManager()
            state = import_state(source);state['double_waler_settings'] = raw
            first = manager.save_project(path, payload(state), active_source=manager.verified_source(source, DxfStatus.RUNTIME_READY), existing_asset=None)
            old_json = path.read_bytes();managed = path.parent/'source'/'source.dxf';old_dxf = managed.read_bytes()
            for failure in ('dxf_copied_to_temp', 'dxf_replaced'):
                def fail(stage):
                    if stage == failure:
                        raise OSError('Gate B injected failure')
                changed = import_state(replacement, offset=4000);changed['double_waler_settings'] = deepcopy(raw)
                with self.assertRaises(ProjectPersistenceError):
                    DxfAssetManager(failure_hook=fail).save_project(path, payload(changed),
                        active_source=manager.verified_source(replacement, DxfStatus.RUNTIME_READY), existing_asset=first.dxf_asset)
                self.assertEqual(path.read_bytes(), old_json)
                self.assertEqual(managed.read_bytes(), old_dxf)
                self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['dxf_import_state']['double_waler_settings'], raw)

    def test_split_and_cancel_do_not_borrow_hidden_parent_pair(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'split.dxf';write_split_dxf(path)
            session = open_split_workflow(path)
            pair = pair_for(session.world_result)
            # Existing intent may now be invalid; replay must retain the source
            # record without migrating it to an arbitrary visible split leaf.
            session.waler_pair_settings = WalerPairSettings(manual_pairs=(pair,))
            session._rebuild_derived_state()
            original = session.serialize_review_state()['double_waler_settings']
            plan = session.plan_waler_split(session.world_result.walers[0].id, 4000)
            session.commit_waler_split(plan)
            self.assertFalse(project_waler_groups(session.result).groups)
            self.assertFalse(bind_waler_pair_sources(session.result, session.waler_pair_settings).occupancy.entries)
            self.assertEqual(session.serialize_review_state()['double_waler_settings'], original)
            session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
            self.assertEqual(project_waler_groups(session.result).groups[0].pair, pair)
