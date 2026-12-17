"""Initial v2 settings must unblock recognition without granting fake relations."""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path
import tempfile
import unittest
import copy
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

import ezdxf

from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.elevation_context import ElevationContext
from dxf_import.initial_design_settings import initial_source_values, initialize_design_settings
from bracing_optimizer.domain.member_design import MemberDesignSettings, assign_member_zone
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import GeometryTolerances
from dxf_import.waler_contact_face import (
    MemberGeometryFacts, WalerEnvelopeFacts, build_member_terminal_evidence,
    build_planar_side_evidence, resolve_waler_contact_faces,
)
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles


def two_level_source(path: Path) -> dict[str, str]:
    document = ezdxf.new('R2018')
    roles = {'PRIMARY': 'waler', 'SECONDARY': 'waler_secondary', 'STRUT': 'strut'}
    for layer in roles:
        document.layers.new(layer)
    model = document.modelspace()
    for layer in ('PRIMARY', 'SECONDARY'):
        for y in (0., 5000.):
            model.add_lwpolyline([(0., y), (10000., y), (10000., y + 350.), (0., y + 350.)],
                                 close=True, dxfattribs={'layer': layer})
    model.add_line((5000., 350.), (5000., 5000.), dxfattribs={'layer': 'STRUT'})
    document.saveas(path)
    return roles


class InitialDesignWorkflowTests(unittest.TestCase):
    def session(self, path: Path) -> DXFReviewWorkflow:
        return DXFReviewWorkflow(DXFImporter(path).read(), path,
                                 support_design_enabled=True, support_design_version=2)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF asset unavailable')
    def test_y1a_has_four_walers_fifteen_struts_and_one_normal_support_zone(self):
        before = hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest()
        session = self.session(Y1A_DXF_PATH)
        with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
            session.recognize(_internal_layer_roles(session.importer, Y1A_LAYER_MAPPING))
        self.assertEqual(len(session.result.walers), 4)
        self.assertEqual(len(session.result.struts), 15)
        self.assertFalse(session.missing_elevations())
        settings = session.support_design_state.settings
        self.assertTrue(settings.forms)
        self.assertTrue(all(form.material_spec == '' for form in settings.forms))
        entries = [entry for entry in session.support_design_entries() if entry.role == 'strut']
        self.assertEqual(len(entries), 15)
        self.assertEqual(len({entry.zone_id for entry in entries}), 1)
        self.assertTrue(all(entry.zone_id for entry in entries))
        # B1: the four first-layer Walers share the one 0 mm initial zone.
        self.assertEqual(len(settings.zones), 1)
        self.assertEqual(settings.zones[0].elevation_mm, 0)
        roles = [a.role for a in settings.assignments]
        self.assertEqual((roles.count('strut'), roles.count('waler')), (15, 4))
        self.assertTrue(set(roles) <= {'waler', 'strut', 'brace', 'corner_brace'})
        self.assertEqual({a.zone_id for a in settings.assignments}, {settings.zones[0].id})
        for strut in session.result.struts:
            self.assertEqual((strut.from_waler, strut.to_waler), ('W3', 'W2'))
            self.assertEqual(session.elevation('strut', strut.id).value_mm, 0)
        from dxf_import.initial_support_zoning import support_units_from_result, formal_waler_pair
        from bracing_optimizer.domain.support_adjacency import validate_support_axes, project_support_units
        units = support_units_from_result(session.world_result)
        self.assertTrue(all(formal_waler_pair(session.world_result, m) is not None for m in session.world_result.struts))
        geometry = validate_support_axes(tuple(axis for u in units for axis in u.axes))
        self.assertTrue(geometry.is_valid)
        self.assertAlmostEqual(geometry.common_direction[0], 0.)
        self.assertAlmostEqual(geometry.common_direction[1], 1.)
        projection = project_support_units(tuple((u.member_ids[0], u.member_ids, u.position) for u in units),
                                           geometry.row_direction)
        self.assertTrue(projection.is_valid)
        self.assertEqual([p.unit_id for p in projection.projections], [f'S{i}' for i in range(15, 0, -1)])
        self.assertTrue(session.world_result.source_material_facts)
        self.assertTrue(all(m.material_spec == '' for m in (*session.result.walers, *session.result.struts)))
        for item in tuple(session.unconfirmed_formal_review_items()):
            self.assertTrue(session.confirm(item))
        self.assertFalse(session.unconfirmed_formal_review_items())
        self.assertTrue(session.completion_status().can_import)
        resumed = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
            initial_state=session.serialize_review_state(), initial_world_result=session.world_result,
            resume_review=True, support_design_enabled=True, support_design_version=2)
        self.assertFalse(resumed.unconfirmed_formal_review_items())
        self.assertEqual(resumed.support_design_state.settings, settings)
        disk_resume = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
            initial_state=session.serialize_review_state(), resume_review=True,
            support_design_enabled=True, support_design_version=2)
        disk_resume.recognize(session.layer_roles)
        self.assertFalse(disk_resume.unconfirmed_formal_review_items())
        self.assertEqual(disk_resume.support_design_state.settings, settings)
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, ProjectService, BuildProjectPayloadRequest
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer
        service = ProjectService()
        applied = service.stage_dxf_review_apply(ApplyDxfReviewRequest(
            current_project_data=ProjectDataModel(support_design_settings=MemberDesignSettings()),
            current_workflow_status=DxfWorkflowStatus.REVIEW, import_mode='replace',
            review_result=session.result, review_state=session.serialize_review_state()))
        payload = service.build_project_payload(BuildProjectPayloadRequest('Y1A', applied.project_data,
            ProjectResultModel(), applied.workflow_status, applied.dxf_import_state, None))
        ProjectSerializer.validate(payload)
        restored = service.hydrate_project(payload).project_data
        self.assertEqual(restored.support_design_settings, applied.project_data.support_design_settings)
        self.assertEqual(len(restored.walers), 4)
        self.assertEqual(len(restored.struts), 15)
        self.assertEqual(hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest(), before)

    @unittest.skipUnless(Y1A_DXF_PATH.is_file(), 'Y1A DXF asset unavailable')
    def test_y1a_resume_keeps_corner_brace_records_without_current_body_for_review(self):
        """F 6.1: a cleared zone height leaves no unique CornerBrace Body; the
        saved records have no current owner, are not a two-member collision,
        and must not abort the Resume. They return once the Body is proven."""
        # recover-elevation-blocked-block-struts: a cleared height no longer
        # removes block Struts (elevation only gates connection), so it no
        # longer removes their CornerBrace Bodies either. This Resume scenario
        # recreates "no current Body" with the former same-elevation-only span
        # route; the new behaviour itself is covered in
        # test_recover_elevation_blocked_struts.
        import dxf_import.importer as importer_module

        def same_elevation_span_only(group, tolerances, waler_context, same_elevation_walers):
            return importer_module._route_component_like_strut_block(
                group, tolerances, waler_context=tuple(same_elevation_walers))

        with patch.object(importer_module, '_route_block_strut_with_elevation_fallback',
                          same_elevation_span_only):
            from bracing_optimizer.domain.member_design import (
                BeamDesignSetting, MemberAssignment, MemberDesignZone,
            )
            session = self.session(Y1A_DXF_PATH)
            roles = _internal_layer_roles(session.importer, Y1A_LAYER_MAPPING)
            with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
                session.recognize(roles)
            formal = len(session.world_result.corner_braces)
            self.assertGreater(formal, 0)
            entries = session.support_design_entries()
            settings = MemberDesignSettings(
                zones=(MemberDesignZone('A', 'A', -3500), MemberDesignZone('B', 'B', -3500)),
                assignments=tuple(MemberAssignment(entry.role, entry.key, 'A' if index % 2 else 'B')
                                  for index, entry in enumerate(entries)
                                  if entry.role != 'beam' and entry.eligible),
                beam_settings=tuple(BeamDesignSetting(entry.key, elevation_mm=0) for entry in entries
                                    if entry.role == 'beam' and entry.eligible))

            def commit(target, value):
                target.set_support_design_settings(value, expected_revision=target.revision,
                    source_fingerprint=target._current_source_fingerprint())

            commit(session, settings)
            self.assertEqual(len(session.world_result.corner_braces), formal)
            cleared = replace(settings, zones=(settings.zones[0], replace(settings.zones[1], elevation_mm=None)))
            commit(session, cleared)
            self.assertFalse(session.world_result.corner_braces)
            # Same-session control: restoring the height re-proves the Bodies it
            # can (an existing limit, unchanged by F 6.1, leaves some unresolved).
            commit(session, settings)
            same_session = (tuple(member.source_handles for member in session.world_result.corner_braces),
                            session.member_elevations.unowned_corner_brace_records())
            self.assertTrue(same_session[0])
            commit(session, cleared)
            saved = {identity: record for identity, record in session.member_elevations.records.items()
                     if record.role == 'corner_brace'}
            self.assertTrue(saved)

            resumed = DXFReviewWorkflow(DXFImporter(Y1A_DXF_PATH).read(), Y1A_DXF_PATH,
                initial_state=session.serialize_review_state(), resume_review=True,
                support_design_enabled=True, support_design_version=2)
            with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
                resumed.recognize(roles)
            elevations = resumed.member_elevations
            self.assertEqual({identity: record for identity, record in elevations.records.items()
                              if record.role == 'corner_brace'}, saved)
            self.assertEqual(elevations.unowned_corner_brace_records(), frozenset(saved))
            self.assertEqual({identity for role, identity, _ in elevations.missing() if role == 'corner_brace'},
                             set(saved))
            # The design-mode Review projection lists them too (and does not crash).
            self.assertTrue(set(saved) <= {identity for role, identity, _ in resumed.missing_elevations()
                                           if role == 'corner_brace'})
            status = resumed.completion_status()
            self.assertFalse(status.can_import)
            self.assertTrue(set(saved) <= {identity for role, identity, _ in status.missing_elevations
                                           if role == 'corner_brace'})
            self.assertEqual({record['identity'] for record in elevations.to_data()['assignments']
                              if record['role'] == 'corner_brace'}, set(saved))

            commit(resumed, settings)
            self.assertEqual((tuple(member.source_handles for member in resumed.world_result.corner_braces),
                              resumed.member_elevations.unowned_corner_brace_records()), same_session)

    def test_secondary_uses_planar_side_but_has_no_cross_level_connection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'two-level.dxf'
            roles = two_level_source(path)
            session = self.session(path)
            session.recognize(roles)
        self.assertEqual(len(session.result.walers), 4)
        self.assertEqual(len(session.result.struts), 1)
        by_id = {member.id: member for member in session.result.walers}
        strut = session.result.struts[0]
        for member in session.result.walers:
            self.assertEqual(member.contact_face_state, 'formal')
            self.assertEqual(session.elevation('waler', member.id).value_mm,
                             100 if member.source_layer == 'SECONDARY' else 0)
        self.assertEqual(by_id[strut.from_waler].source_layer, 'PRIMARY')
        self.assertEqual(by_id[strut.to_waler].source_layer, 'PRIMARY')
        secondary_handles = {h for w in session.world_result.walers if w.source_layer == 'SECONDARY' for h in w.source_handles}
        self.assertTrue(strut.candidate_points)
        self.assertFalse(any(secondary_handles.intersection(p.source_handles) for p in strut.candidate_points))
        self.assertFalse(session.world_result.corner_brace_connections)
        self.assertFalse(session.world_result.component_associations)
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, ProjectService
        from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
        applied = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            current_project_data=ProjectDataModel(support_design_settings=MemberDesignSettings()),
            current_workflow_status=DxfWorkflowStatus.REVIEW, import_mode='replace',
            review_result=session.result, review_state=session.serialize_review_state()))
        inputs = WalerInputBuilder.build_all(applied.project_data)
        for member in session.world_result.walers:
            self.assertEqual(inputs[member.id].forbidden_points,
                             () if member.source_layer == 'SECONDARY' else (5000,))
        self.assertEqual((strut.world_start, strut.world_end), ((5000., 350.), (5000., 5000.)))
        self.assertFalse(session.missing_elevations())


class InitialSourcePolicyTests(unittest.TestCase):
    def test_all_role_settings_and_waler_only_zone_use_normal_contracts(self):
        from tests.test_dxf_review_confirmation import _result
        from dxf_import.member_elevations import ROLE_COLLECTIONS
        result = _result()
        values = tuple((role + ':' + m.source_handles[0], 0) for role, collection in ROLE_COLLECTIONS.items()
                       for m in getattr(result, collection))
        result = replace(result, elevation_context=ElevationContext(initial_source_values=values))
        settings = initialize_design_settings(result, MemberDesignSettings(), frozenset(dict(values)))
        self.assertEqual({a.role for a in settings.assignments}, {'waler', 'strut', 'brace', 'corner_brace'})
        self.assertEqual(len(settings.beam_settings), 1)
        self.assertEqual(settings.beam_settings[0].elevation_mm, 0)
        self.assertEqual({form.role for form in settings.forms}, set(ROLE_COLLECTIONS))
        self.assertTrue(all(form.material_spec == '' for form in settings.forms))
        duplicate = replace(result, walers=(*result.walers, replace(result.walers[0], id='W999')))
        collided = initialize_design_settings(duplicate, MemberDesignSettings(), frozenset(dict(values)))
        self.assertFalse(any(a.role == 'waler' for a in collided.assignments))
        self.assertFalse(any(f.role == 'waler' for f in collided.forms))
        single = replace(result, struts=(), braces=(), corner_braces=(), beams=(),
            elevation_context=ElevationContext(initial_source_values=(('waler:HW', 100),)))
        only_waler = initialize_design_settings(single, MemberDesignSettings(), frozenset({'waler:HW'}))
        self.assertEqual(len(only_waler.zones), 1)
        self.assertEqual(only_waler.zones[0].elevation_mm, 100)
        self.assertEqual({role for role, value in only_waler.zones[0].form_ids.items() if value is not None}, {'waler'})

    def test_source_material_width_and_provenance_survive_design_projection(self):
        from tests.test_dxf_review_confirmation import _result
        from dxf_import.member_design_projection import review_design_materials
        from dxf_import.member_elevations import elevation_identity
        for spec, provenance, width in (('RC', 'auto_hatch', 800.), ('H350x350x12x19', 'auto_width', 350.), ('', '', 0.)):
            member = replace(_result().walers[0], material_spec=spec, material_spec_source=provenance, source_width=width)
            result = replace(_result(), walers=(member,))
            projected = review_design_materials(result, MemberDesignSettings())
            self.assertEqual(projected.walers[0].material_spec, '')
            self.assertEqual(projected.walers[0].source_width, width)
            facts = {key: (s, p, w) for key, s, p, w in projected.source_material_facts}
            self.assertEqual(facts[elevation_identity('waler', member)], (spec, provenance, width))
            self.assertIs(review_design_materials(projected, MemberDesignSettings()), projected)

    def test_only_exact_new_roots_have_values_and_known_handles_are_not_reused(self):
        values = initial_source_values((('A', 'P'), ('B', 'S'), ('C', 'T'), ('D', 'T')),
                                       {'P': 'waler', 'S': 'waler_secondary', 'T': 'strut'},
                                       frozenset({'strut:C|D'}))
        self.assertEqual(dict(values), {'waler:A': 0, 'waler:B': 100})
        self.assertFalse(initial_source_values((('A', 'T'),), {'T':'strut'}, frozenset({'waler:A'})))
        context = ElevationContext(initial_source_values=values)
        member = lambda *handles: SimpleNamespace(source_handles=handles)
        self.assertEqual(context.reading('waler', member('B')).value_mm, 100)
        self.assertIsNone(context.reading('waler', member('A', 'B')).value_mm)
        self.assertIsNone(context.reading('strut', member('C')).value_mm)
        self.assertIsNone(ElevationContext().reading('waler', member('A')).value_mm)

    def test_protected_record_and_unavailable_subject_precede_bootstrap(self):
        member = SimpleNamespace(source_handles=('A',))
        record = ElevationRecord('waler:A', 'waler', 'waler:A', 'primary_support', -3500,
                                 status='requires_review', reason='recovery')
        context = ElevationContext((record,), initial_source_values=(('waler:A', 0),))
        self.assertIsNone(context.reading('waler', member).value_mm)
        self.assertIsNone(replace(context, records=(), unavailable_subjects=frozenset({'waler:A'}))
                          .reading('waler', member).value_mm)

    def test_normal_settings_have_empty_material_and_retain_existing_records(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'drawing.dxf'
            roles = two_level_source(path)
            importer = DXFImporter(path).read()
            values = initial_source_values(((str(e.dxf.handle), str(e.dxf.layer))
                                            for e in importer.document.modelspace()), roles, frozenset())
            result = importer.convert(layer_roles=roles,
                                      elevation_context=ElevationContext(initial_source_values=values))
        settings = initialize_design_settings(result, MemberDesignSettings(), frozenset(dict(values)),
            reserved_form_ids=frozenset({'W-T1'}), reserved_zone_names=frozenset({'一般構件分區1'}))
        self.assertTrue(settings.forms)
        self.assertTrue(all(form.material_spec == '' for form in settings.forms))
        self.assertNotIn('W-T1', {form.id for form in settings.forms})
        self.assertNotIn('一般構件分區1', {zone.name for zone in settings.zones})
        self.assertEqual({zone.elevation_mm for zone in settings.zones}, {0, 100})
        self.assertEqual(initialize_design_settings(result, settings, frozenset(dict(values))), settings)


def _member_at(member, identifier, handle, start, end, **values):
    return replace(member, id=identifier, source_handles=(handle,), start=start, end=end, **values)


class InitialTwoGroupPlanningTests(unittest.TestCase):
    """B1: membership follows source usage only, never support topology."""

    def plan(self, result, values, settings=MemberDesignSettings(), **kwargs):
        result = replace(result, elevation_context=ElevationContext(initial_source_values=tuple(values)))
        return initialize_design_settings(result, settings, frozenset(key for key, _ in values), **kwargs)

    def mixed(self):
        from tests.test_dxf_review_confirmation import _result
        base = _result()
        waler, strut = base.walers[0], base.struts[0]
        walers = (waler,
                  _member_at(waler, 'W2', 'HW2', (0., 5000.), (10000., 5000.)),
                  _member_at(waler, 'W3', 'HW3', (0., 10000.), (10000., 10000.)),
                  _member_at(waler, 'W9', 'HW9', (0., 0.), (10000., 0.)))
        # 0/4/8 degree directions, two different Waler pairs, a 0.5 mm lateral
        # projection tie across pairs and one reliable Strut with no pair.
        struts = (
            _member_at(strut, 'S1', 'HS1', (3000., 0.), (3000., 5000.), from_waler='W1', to_waler='W2'),
            _member_at(strut, 'S2', 'HS2', (8000., 0.), (8349.6, 5000.), from_waler='W1', to_waler='W2'),
            _member_at(strut, 'S3', 'HS3', (5000., 5000.), (5702.7, 10000.), from_waler='W2', to_waler='W3'),
            _member_at(strut, 'S4', 'HS4', (3000.5, 10000.), (3000.5, 5000.), from_waler='W3', to_waler='W2'),
            _member_at(strut, 'S5', 'HS5', (9000., 1500.), (9000., 3500.), from_waler='', to_waler=''),
        )
        result = replace(base, walers=walers, struts=struts)
        values = [('waler:HW', 0), ('waler:HW2', 0), ('waler:HW3', 0), ('waler:HW9', 100),
                  *((f'strut:HS{i}', 0) for i in range(1, 6)),
                  ('brace:HB', 0), ('corner_brace:HK', 0), ('beam:HM', 0)]
        return result, values

    def test_four_roles_share_one_zero_zone_and_secondary_waler_gets_one_other(self):
        result, values = self.mixed()
        settings = self.plan(result, values)
        self.assertEqual(sorted((z.elevation_mm, z.name) for z in settings.zones),
                         [(0, '一般構件分區1'), (100, '第二層圍令分區1')])
        zones = {z.elevation_mm: z for z in settings.zones}
        members = {(a.role, a.member_id): a.zone_id for a in settings.assignments}
        zero = {key for key, zone in members.items() if zone == zones[0].id}
        self.assertEqual({role for role, _ in zero}, {'waler', 'strut', 'brace', 'corner_brace'})
        self.assertEqual(sum(role == 'strut' for role, _ in zero), 5)
        self.assertEqual([role for (role, _), zone in members.items() if zone == zones[100].id], ['waler'])
        # Each role references its own empty-material form; Beam stays independent.
        forms = {form.id: form for form in settings.forms}
        self.assertEqual(sorted(form.role for form in settings.forms),
                         ['beam', 'brace', 'corner_brace', 'strut', 'waler'])
        self.assertTrue(all(form.material_spec == '' for form in settings.forms))
        for zone in settings.zones:
            for role, form_id in zone.form_ids.items():
                if form_id is not None:
                    self.assertEqual(forms[form_id].role, role)
        self.assertEqual(zones[100].form_ids['waler'], zones[0].form_ids['waler'])
        self.assertNotIn(('beam', 'beam:HM'), members)
        self.assertEqual([(b.member_id, b.elevation_mm) for b in settings.beam_settings], [('beam:HM', 0)])

    def test_reordering_reversal_and_renumbering_keep_equivalent_membership(self):
        result, values = self.mixed()
        def membership(settings):
            names = {z.id: (z.elevation_mm, z.name) for z in settings.zones}
            return sorted((a.role, a.member_id, names[a.zone_id]) for a in settings.assignments)
        expected = membership(self.plan(result, values))
        reversed_struts = tuple(replace(m, id=f'X{i}', start=m.end, end=m.start,
                                        from_waler=m.to_waler, to_waler=m.from_waler)
                                for i, m in enumerate(reversed(result.struts)))
        changed = replace(result, struts=reversed_struts, walers=tuple(reversed(result.walers)))
        self.assertEqual(membership(self.plan(changed, list(reversed(values)))), expected)
        # Initialization never rewrites member endpoints or From/To.
        self.assertEqual([(m.start, m.end) for m in changed.struts], [(m.start, m.end) for m in reversed_struts])

    def test_single_group_and_beam_only_create_no_empty_zone(self):
        result, values = self.mixed()
        zero_only = replace(result, walers=result.walers[:3], beams=())
        settings = self.plan(zero_only, [v for v in values if v[0] not in {'waler:HW9', 'beam:HM'}])
        self.assertEqual([z.elevation_mm for z in settings.zones], [0])
        secondary = replace(result, walers=result.walers[3:], struts=(), braces=(), corner_braces=(), beams=())
        settings = self.plan(secondary, [('waler:HW9', 100)])
        self.assertEqual([z.elevation_mm for z in settings.zones], [100])
        beam_only = replace(result, walers=(), struts=(), braces=(), corner_braces=())
        settings = self.plan(beam_only, [('beam:HM', 0)])
        self.assertEqual((settings.zones, settings.assignments), ((), ()))
        self.assertEqual([b.member_id for b in settings.beam_settings], ['beam:HM'])
        self.assertEqual([f.role for f in settings.forms], ['beam'])

    def test_collided_or_unreliable_subjects_gain_no_membership(self):
        result, values = self.mixed()
        strut = result.struts[0]
        collided = replace(result, struts=(*result.struts, replace(strut, id='S99')))
        settings = self.plan(collided, values)
        self.assertNotIn('strut:HS1', {a.member_id for a in settings.assignments})
        self.assertEqual(sum(a.role == 'strut' for a in settings.assignments), 4)
        # A root outside this initialization never gains a zone through grouping.
        settings = self.plan(result, [v for v in values if v[0] != 'strut:HS5'])
        self.assertNotIn('strut:HS5', {a.member_id for a in settings.assignments})
        manual = replace(result, struts=(replace(strut, selection_source='cad_manual'),))
        self.assertFalse(any(a.role == 'strut' for a in self.plan(manual, values).assignments))

    def test_connection_failed_brace_joins_zero_zone_but_manual_brace_does_not(self):
        from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignZone
        result, values = self.mixed()
        brace = result.braces[0]
        key = ('brace', 'brace:HB')
        unresolved = replace(result, braces=(replace(brace, selection_source='unresolved'),))
        settings = self.plan(unresolved, values)
        zero = next(z for z in settings.zones if z.elevation_mm == 0)
        members = {(a.role, a.member_id): a.zone_id for a in settings.assignments}
        self.assertEqual(members[key], zero.id)
        brace_form = next(f for f in settings.forms if f.role == 'brace')
        self.assertEqual(zero.form_ids['brace'], brace_form.id)
        # Membership equals the ordinary auto-sourced Brace.
        self.assertEqual(settings, self.plan(result, values))
        for source in ('cad_manual', 'manual_candidate_points'):
            manual = replace(result, braces=(replace(brace, selection_source=source),))
            self.assertNotIn(key, {(a.role, a.member_id) for a in self.plan(manual, values).assignments})
        # Only a connection-failed Brace is initialized while unresolved.
        others = replace(result, walers=(replace(result.walers[0], selection_source='unresolved'), *result.walers[1:]),
                         struts=(replace(result.struts[0], selection_source='unresolved'), *result.struts[1:]))
        members = {(a.role, a.member_id) for a in self.plan(others, values).assignments}
        self.assertNotIn(('waler', 'waler:HW'), members)
        self.assertNotIn(('strut', 'strut:HS1'), members)
        # An existing assignment is never rewritten.
        other = MemberDesignZone('DZ-USER', '使用者分區', -2000)
        existing = MemberDesignSettings(zones=(other,), assignments=(MemberAssignment('brace', 'brace:HB', 'DZ-USER'),))
        kept = self.plan(unresolved, values, existing)
        self.assertEqual([(a.role, a.member_id, a.zone_id) for a in kept.assignments if (a.role, a.member_id) == key],
                         [('brace', 'brace:HB', 'DZ-USER')])
        # A source that is not new in this initialization (e.g. the user
        # cleared its zone earlier) gains no membership.
        stale = self.plan(unresolved, [v for v in values if v[0] != 'brace:HB'])
        self.assertNotIn(key, {(a.role, a.member_id) for a in stale.assignments})

    def test_names_and_form_ids_avoid_reserved_and_existing_data(self):
        from bracing_optimizer.domain.member_design import MemberDesignZone, MemberForm
        result, values = self.mixed()
        existing = MemberDesignSettings(forms=(MemberForm('S-T1', 'strut', 'H300'),),
                                        zones=(MemberDesignZone('DZ1', '一般構件分區1', 0),))
        settings = self.plan(result, values, existing, reserved_form_ids=frozenset({'W-T1'}),
                             reserved_zone_names=frozenset({'第二層圍令分區1', '一般構件分區2'}))
        self.assertEqual(settings.zones[0], existing.zones[0])
        new_zones = settings.zones[1:]
        self.assertEqual(sorted(z.name for z in new_zones), ['一般構件分區3', '第二層圍令分區2'])
        self.assertEqual(len({z.id for z in settings.zones}), 3)
        self.assertNotIn('DZ1', {a.zone_id for a in settings.assignments})
        new_forms = {f.role: f.id for f in settings.forms[1:]}
        self.assertEqual((new_forms['waler'], new_forms['strut']), ('W-T2', 'S-T2'))
        self.assertEqual(settings.forms[0], existing.forms[0])


    def test_late_subject_joins_this_initialization_zone_and_form(self):
        from dxf_import.initial_design_settings import initialization_plan
        result, values = self.mixed()
        early = replace(result, corner_braces=(), beams=())
        first = self.plan(early, values)
        zones, forms = initialization_plan(MemberDesignSettings(), first)
        self.assertEqual(set(zones), {0, 100})
        self.assertNotIn('corner_brace', forms)
        later = self.plan(result, values, first, initial_zones=zones, initial_forms=forms)
        self.assertEqual([z.id for z in later.zones], [z.id for z in first.zones])
        self.assertTrue(set(first.assignments) <= set(later.assignments))
        added = sorted(set(later.assignments) - set(first.assignments), key=repr)
        self.assertEqual([(a.role, a.zone_id) for a in added], [('corner_brace', zones[0])])
        corner_form = next(f for f in later.forms if f.role == 'corner_brace')
        zero = next(z for z in later.zones if z.id == zones[0])
        self.assertEqual(zero.form_ids['corner_brace'], corner_form.id)
        self.assertEqual({r: zero.form_ids[r] for r in ('waler', 'strut', 'brace')},
                         {r: next(z for z in first.zones if z.id == zones[0]).form_ids[r]
                          for r in ('waler', 'strut', 'brace')})
        self.assertEqual(sorted(f.role for f in later.forms),
                         ['beam', 'brace', 'corner_brace', 'strut', 'waler'])
        self.assertEqual([b.member_id for b in later.beam_settings], ['beam:HM'])
        self.assertEqual(self.plan(result, values, later, initial_zones=zones, initial_forms=forms), later)

    def test_plan_never_joins_other_zones_by_name_or_height(self):
        from bracing_optimizer.domain.member_design import MemberDesignZone
        result, values = self.mixed()
        manual = MemberDesignSettings(zones=(MemberDesignZone('DZ1', '一般構件分區1', 0),))
        # Without this initialization's plan, an equal height/name never merges.
        settings = self.plan(result, values, manual)
        self.assertNotIn('DZ1', {a.zone_id for a in settings.assignments})
        # A stale or foreign mapping (wrong height) is not reused either.
        settings = self.plan(result, values, manual, initial_zones={100: 'DZ1'})
        self.assertNotIn('DZ1', {a.zone_id for a in settings.assignments})


def mixed_direction_source(path: Path) -> dict[str, str]:
    """Struts at 0/4/8 degrees in two Waler pairs, a 0.5 mm cross-pair
    projection tie and one reliable Strut touching no Waler."""
    import math
    document = ezdxf.new('R2018')
    roles = {'PRIMARY': 'waler', 'SECONDARY': 'waler_secondary', 'STRUT': 'strut'}
    for layer in roles:
        document.layers.new(layer)
    model = document.modelspace()
    for layer, levels in (('PRIMARY', (0., 5000., 10000.)), ('SECONDARY', (0., 5000.))):
        for y in levels:
            model.add_lwpolyline([(0., y), (20000., y), (20000., y + 350.), (0., y + 350.)],
                                 close=True, dxfattribs={'layer': layer})
    for x, degrees in ((3000., 0.), (8000., 4.), (13000., 8.)):
        model.add_line((x, 350.), (x + math.tan(math.radians(degrees)) * 4650., 5000.),
                       dxfattribs={'layer': 'STRUT'})
    model.add_line((3000.5, 5350.), (3000.5, 10000.), dxfattribs={'layer': 'STRUT'})
    model.add_line((17000., 1500.), (17000., 3500.), dxfattribs={'layer': 'STRUT'})
    document.saveas(path)
    return roles


class InitialTwoGroupWorkflowTests(unittest.TestCase):
    def test_directions_pairs_ties_and_unconnected_struts_share_the_zero_zone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'mixed.dxf'
            roles = mixed_direction_source(path)
            session = DXFReviewWorkflow(DXFImporter(path).read(), path,
                                        support_design_enabled=True, support_design_version=2)
            with patch.object(logging.getLogger('ezdxf'), 'level', logging.ERROR):
                session.recognize(roles)
        world = session.world_result
        self.assertEqual(len(world.struts), 5)
        pairs = {frozenset((m.from_waler, m.to_waler)) for m in world.struts}
        self.assertGreaterEqual(len(pairs - {frozenset({''})}), 2)
        self.assertIn(('', ''), {(m.from_waler, m.to_waler) for m in world.struts})
        settings = session.support_design_state.settings
        self.assertEqual(sorted(z.elevation_mm for z in settings.zones), [0, 100])
        zones = {z.elevation_mm: z.id for z in settings.zones}
        by_role = {}
        for assignment in settings.assignments:
            by_role.setdefault((assignment.role, assignment.zone_id), 0)
            by_role[(assignment.role, assignment.zone_id)] += 1
        self.assertEqual(by_role, {('strut', zones[0]): 5, ('waler', zones[0]): 3, ('waler', zones[100]): 2})
        self.assertTrue(all(form.material_spec == '' for form in settings.forms))
        # No extra default warning is raised by the shared initial zone.
        self.assertFalse([m for m in world.messages if '分區' in getattr(m, 'text', str(m))])
        for strut in world.struts:
            self.assertEqual(session.elevation('strut', strut.id).value_mm, 0)


class PlanarSideAuthorityTests(unittest.TestCase):
    def fact(self, handle, y):
        rails = (((0., y), (10000., y)), ((0., y + 350.), (10000., y + 350.)))
        return WalerEnvelopeFacts(handle, (handle,), ((0., y + 175.), (10000., y + 175.)),
                                  rails, 350., rails)

    def test_cross_plane_directions_do_not_change_formal_selected_topology(self):
        facts = tuple(self.fact(handle, y) for handle, y in
                      (('L0', 0.), ('U0', 5000.), ('L100', 0.), ('U100', 5000.)))
        members = (MemberGeometryFacts('strut', ('S',), ((5000., 350.), (5000., 5000.)),
                                       selected_waler_source_handles=(('L0',), ('U0',))),)
        eligible = lambda member, waler: waler.source_handles[0].endswith('0') and not waler.source_handles[0].endswith('100')
        tolerance = GeometryTolerances()
        formal = build_member_terminal_evidence(members, facts, tolerance, eligible_relation=eligible)
        before = formal
        side = build_planar_side_evidence(members, facts, formal, tolerance, eligible_relation=eligible)
        contact = resolve_waler_contact_faces(facts, side.evidence, tolerance)
        self.assertEqual(len(contact.resolutions), 4)
        self.assertEqual(formal, before)
        self.assertEqual({item.waler_source_handles for item in formal.evidence}, {('L0',), ('U0',)})
        self.assertEqual(members[0].selected_waler_source_handles, (('L0',), ('U0',)))
        self.assertFalse(contact.issues)

    def test_cross_plane_conflict_and_absent_evidence_still_fail(self):
        fact = self.fact('W100', 0.)
        members = (MemberGeometryFacts('strut', ('A',), ((5000., 175.), (5000., 5000.))),
                   MemberGeometryFacts('strut', ('B',), ((5000., -5000.), (5000., 175.))))
        tolerance = GeometryTolerances()
        for evidence_members in ((), members):
            formal = build_member_terminal_evidence(evidence_members, (fact,), tolerance,
                                                     eligible_relation=lambda *args: False)
            side = build_planar_side_evidence(evidence_members, (fact,), formal, tolerance,
                                               eligible_relation=lambda *args: False)
            outcome = resolve_waler_contact_faces((fact,), side.evidence, tolerance)
            self.assertFalse(outcome.resolutions)
            self.assertTrue(outcome.issues)
            self.assertFalse(formal.evidence)

    def test_cross_plane_query_keeps_original_finite_geometry_and_reversal_rules(self):
        fact = self.fact('W100', 0.)
        tolerance = GeometryTolerances()
        axes = (((5000., 350.), (5000., 5000.)), ((5000., 5000.), (5000., 350.)),
                ((20000., 350.), (20000., 5000.)), ((1000., 350.), (9000., 350.)),
                ((5000., 950.), (5000., 5000.)), ((5000., 951.), (5000., 5000.)))
        resolved_faces = []
        for axis in axes:
            member = MemberGeometryFacts('brace', ('B',), axis)
            neutral = build_member_terminal_evidence((member,), (fact,), tolerance)
            formal = build_member_terminal_evidence((member,), (fact,), tolerance,
                eligible_relation=lambda *args: False)
            side = build_planar_side_evidence((member,), (fact,), formal, tolerance,
                eligible_relation=lambda *args: False)
            self.assertEqual(side.evidence, neutral.evidence)
            self.assertFalse(formal.evidence)
            resolved_faces.append(resolve_waler_contact_faces((fact,), side.evidence, tolerance).resolutions)
        self.assertEqual(resolved_faces[0][0].selected_face, resolved_faces[1][0].selected_face)
        self.assertFalse(resolved_faces[2])  # Infinite intersection outside the finite Waler is insufficient.


class InitialDesignLifecycleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'initial.dxf'
        self.roles = two_level_source(self.path)
        self.session = self.open()
        self.session.recognize(self.roles)

    def open(self, state=None, cached=None):
        return DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state,
            initial_world_result=cached, resume_review=state is not None,
            material_specs=getattr(getattr(self, 'session', None), 'material_specs', ()),
            support_design_enabled=True, support_design_version=2)

    def commit(self, settings):
        self.session.set_support_design_settings(settings, expected_revision=self.session.revision,
            source_fingerprint=self.session._current_source_fingerprint())

    def test_bootstrap_is_gone_and_retry_never_adds_forms_or_zones(self):
        before = self.session.support_design_state.settings
        self.assertFalse(self.session.world_result.elevation_context.initial_source_values)
        cached = self.session.world_result
        self.assertIs(self.open(self.session.serialize_review_state(), cached).world_result, cached)
        self.session.recognize(self.roles)
        self.assertEqual(self.session.support_design_state.settings, before)
        self.assertFalse(self.session.world_result.elevation_context.initial_source_values)

    def test_user_edit_and_clear_survive_live_recognition_and_disk_resume(self):
        settings = self.session.support_design_state.settings
        settings = replace(settings, zones=tuple(replace(z, elevation_mm=-1200) for z in settings.zones))
        self.commit(settings)
        self.session.recognize(self.roles)
        self.assertEqual(self.session.support_design_state.settings, settings)
        # Remove all assignments, including the support which may disappear
        # from formal recognition once its height is deliberately unavailable.
        cleared = replace(settings, assignments=(), beam_settings=())
        self.commit(cleared)
        self.session.recognize(self.roles)
        self.assertEqual(self.session.support_design_state.settings, cleared)
        state = self.session.serialize_review_state()
        resumed = self.open(state)
        resumed.recognize(self.roles)
        self.assertEqual(resumed.support_design_state.settings, cleared)
        self.assertTrue(resumed.missing_elevations())

    def test_old_paused_missing_values_are_not_new_sources(self):
        state = self.session.serialize_review_state()
        state['support_design_settings'] = MemberDesignSettings().to_data()
        state.pop('center_elevations', None)
        resumed = self.open(state)
        resumed.recognize(self.roles)
        self.assertEqual(resumed.support_design_state.settings, MemberDesignSettings())
        self.assertTrue(resumed.missing_elevations())

    def test_policy_cache_miss_and_equivalent_new_cache_hit(self):
        state = self.session.serialize_review_state()
        cached = self.session.world_result
        resumed = self.open(state, cached)
        self.assertIs(resumed.world_result, cached)
        self.assertIsNone(self.open(state, replace(cached, waler_contact_geometry_policy=())).world_result)
        self.assertIsNone(self.open(state, replace(cached, initial_design_geometry_policy=())).world_result)
        # A World cached under the previous runtime policy is a miss (B4).
        self.assertIsNone(self.open(state, replace(cached, initial_design_geometry_policy=(
            'dxf_initial_design', 2, 0, 100))).world_result)

    def test_failure_at_each_private_stage_keeps_all_live_truth(self):
        world = self.session.world_result
        revision = self.session.revision
        # A newly classified source forces both planning stages to execute.
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((3000,350),(3000,5000),dxfattribs={'layer':'NEW'})
        before = copy.deepcopy(self.session.serialize_review_state())
        roles = {**self.roles, 'NEW':'strut'}
        # Initial membership no longer runs support zoning (B1). Inject at the
        # real handover: settings creation, and the first pair projection that
        # runs after the private prepared copy already holds new settings.
        for target in ('dxf_import.initial_design_settings.initialize_design_settings',
                       'dxf_import.corner_brace_activation._CornerBraceRecognitionOperation.finalize_result_body_dispositions',
                       'dxf_import.waler_pair_lifecycle.project_waler_lifecycle',
                       'dxf_import.member_design_projection.review_design_materials'):
            with self.subTest(target=target), patch(target, side_effect=ValueError('injected stage failure')):
                with self.assertRaisesRegex(ValueError, 'injected stage failure'):
                    self.session.recognize(roles)
            self.assertIs(self.session.world_result, world)
            self.assertEqual(self.session.serialize_review_state(), before)
            self.assertEqual(self.session.revision, revision)
        self.session.recognize(roles)
        old_assignments = set(before['support_design_settings']['assignments'][i]['member_id']
                              for i in range(len(before['support_design_settings']['assignments'])))
        self.assertTrue(old_assignments.issubset({a.member_id for a in self.session.support_design_state.settings.assignments}))

    def test_only_formal_topology_enters_pair_port(self):
        from dxf_import.initial_support_zoning import formal_waler_pair
        result = self.session.world_result
        member = result.struts[0]
        pair = formal_waler_pair(result, member)
        self.assertIsNotNone(pair)
        # Same display IDs and a resolved contact face are insufficient.
        self.assertIsNone(formal_waler_pair(result, replace(member, terminal_topology=())))
        self.assertIsNone(formal_waler_pair(result, replace(member, terminal_topology_authoritative=False)))
        fact = member.terminal_topology[0]
        unresolved = replace(fact, competing_waler_source_handles=(('OTHER',),))
        self.assertIsNone(formal_waler_pair(result, replace(member,
            terminal_topology=(unresolved, *member.terminal_topology[1:]))))
        secondary = next(w for w in result.walers if w.source_layer == 'SECONDARY')
        cross = replace(fact, waler_source_handles=secondary.source_handles)
        self.assertIsNone(formal_waler_pair(result, replace(member,
            terminal_topology=(cross, *member.terminal_topology[1:]))))

    def test_exclusion_restore_and_protected_records_do_not_reinitialize(self):
        from dxf_import.models import ExcludedSource
        original = self.session.support_design_state.settings
        member = self.session.world_result.struts[0]
        exclusion = ExcludedSource('strut', member.source_handles, (member.source_layer,), member.source_entity_types)
        self.session.commit_source_exclusion_plan(self.session.plan_source_exclusion_change((exclusion,)))
        self.assertEqual(self.session.support_design_state.settings, original)
        self.session.commit_source_exclusion_plan(self.session.plan_source_exclusion_change(()))
        self.assertEqual(self.session.support_design_state.settings, original)
        key = 'strut:' + '|'.join(member.source_handles)
        record = self.session.member_elevations.records[key]
        self.session.member_elevations.records[key] = replace(record, status='requires_review', reason='protected')
        self.session._rebuild_derived_state()
        self.session.recognize(self.roles)
        self.assertEqual(self.session.support_design_state.settings, original)
        self.assertEqual(self.session.member_elevations.records[key].status, 'requires_review')

    def test_stale_private_initialization_does_not_publish(self):
        from dxf_import.initial_design_settings import initialize_design_settings as build
        from dxf_import.models import DXFImportError
        world = self.session.world_result
        settings = self.session.support_design_state
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((3000,350),(3000,5000),dxfattribs={'layer':'NEW'})
        def stale(*args, **kwargs):
            self.session.revision += 1  # Simulate a concurrent accepted action.
            return build(*args, **kwargs)
        with patch('dxf_import.initial_design_settings.initialize_design_settings', side_effect=stale):
            with self.assertRaisesRegex(DXFImportError, '未提交'):
                self.session.recognize({**self.roles, 'NEW':'strut'})
        self.assertIs(self.session.world_result, world)
        self.assertEqual(self.session.support_design_state, settings)

    def test_exact_subject_collision_rejects_entire_private_publication(self):
        from dxf_import.models import DXFImportError
        before = self.session.serialize_review_state()
        world = self.session.world_result
        convert = self.session.importer.convert
        def collision(*args, **kwargs):
            result = convert(*args, **kwargs)
            return replace(result, walers=(*result.walers, replace(result.walers[0], id='W999')))
        with patch.object(self.session.importer, 'convert', side_effect=collision):
            with self.assertRaisesRegex(DXFImportError, '身分碰撞'):
                self.session.recognize(self.roles)
        self.assertIs(self.session.world_result, world)
        self.assertEqual(self.session.serialize_review_state(), before)

    def test_fingerprint_changed_during_private_stage_does_not_publish(self):
        from dxf_import.initial_design_settings import initialize_design_settings as build
        from dxf_import.models import DXFImportError
        world = self.session.world_result
        original = self.session.importer._source_fingerprint
        self.addCleanup(setattr, self.session.importer, '_source_fingerprint', original)
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((3000,350),(3000,5000),dxfattribs={'layer':'NEW'})
        def stale(*args, **kwargs):
            self.session.importer._source_fingerprint = 'CHANGED'
            return build(*args, **kwargs)
        with patch('dxf_import.initial_design_settings.initialize_design_settings', side_effect=stale):
            with self.assertRaisesRegex(DXFImportError, '未提交'):
                self.session.recognize({**self.roles, 'NEW':'strut'})
        self.assertIs(self.session.world_result, world)

    def test_auxiliary_exposed_after_projection_gets_bounded_normal_setting(self):
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((4000,2000),(6000,2000),dxfattribs={'layer':'NEW'})
        convert = self.session.importer.convert
        rebuild = DXFReviewWorkflow._rebuild_derived_state
        delayed = []
        def recognize(*args, **kwargs):
            result = convert(*args, **kwargs)
            delayed[:] = result.beams
            return replace(result, beams=())
        def project(stage, *args, **kwargs):
            rebuild(stage, *args, **kwargs)
            if delayed and not stage.world_result.beams:
                stage.world_result = replace(stage.world_result, beams=tuple(delayed))
        with patch.object(self.session.importer, 'convert', side_effect=recognize), \
                patch.object(DXFReviewWorkflow, '_rebuild_derived_state', project):
            self.session.recognize({**self.roles, 'NEW':'beam'})
        self.assertEqual(len(self.session.world_result.beams), 1)
        self.assertEqual(len(self.session.support_design_state.settings.beam_settings), 1)
        self.assertEqual(self.session.elevation('beam', self.session.world_result.beams[0].id).value_mm, 0)
        self.assertFalse(self.session.world_result.elevation_context.initial_source_values)

    def test_late_strut_in_first_initialization_joins_its_zero_zone(self):
        session = self.open()
        convert = session.importer.convert
        rebuild = DXFReviewWorkflow._rebuild_derived_state
        delayed = []
        def recognize(*args, **kwargs):
            result = convert(*args, **kwargs)
            delayed[:] = result.struts
            return replace(result, struts=())
        def project(stage, *args, **kwargs):
            rebuild(stage, *args, **kwargs)
            if delayed and not stage.world_result.struts:
                stage.world_result = replace(stage.world_result, struts=tuple(delayed))
        with patch.object(session.importer, 'convert', side_effect=recognize), \
                patch.object(DXFReviewWorkflow, '_rebuild_derived_state', project):
            session.recognize(self.roles)
        settings = session.support_design_state.settings
        self.assertEqual(sorted(z.elevation_mm for z in settings.zones), [0, 100])
        zero = next(z for z in settings.zones if z.elevation_mm == 0)
        strut = [a for a in settings.assignments if a.role == 'strut']
        self.assertEqual([a.zone_id for a in strut], [zero.id])
        self.assertEqual([f.role for f in settings.forms].count('strut'), 1)
        self.assertEqual(zero.form_ids['strut'], next(f.id for f in settings.forms if f.role == 'strut'))
        self.assertEqual(session.elevation('strut', session.world_result.struts[0].id).value_mm, 0)

    def test_ordinary_settings_precede_first_pair_projection(self):
        """B2: the first settings-dependent pair projection already resolves
        every new source height through ordinary settings, never a 0 fallback."""
        import dxf_import.waler_pair_lifecycle as lifecycle
        from dxf_import.member_elevations import ROLE_COLLECTIONS
        from dxf_import.pair_settings_transaction import settings_review_inputs
        from dxf_import.waler_pair_engineering import project_pair_design
        original = lifecycle.project_waler_lifecycle
        entries = []
        def observed(workflow, world, **kwargs):
            review = settings_review_inputs(workflow)
            if kwargs.get('elevations') is not None:
                review['center_elevations'] = kwargs['elevations'].to_data()
            projected = project_pair_design(world, review)
            entries.append(dict(
                assignments=len(workflow.support_design_state.settings.assignments),
                values={(role, m.id): projected.elevation_context.reading(role, m).value_mm
                        for role, collection in ROLE_COLLECTIONS.items() if role != 'beam'
                        for m in getattr(projected, collection)}))
            return original(workflow, world, **kwargs)
        session = self.open()
        with patch.object(lifecycle, 'project_waler_lifecycle', observed):
            session.recognize(self.roles)
        self.assertTrue(entries)
        first = entries[0]
        self.assertEqual(first['assignments'], len(session.support_design_state.settings.assignments))
        self.assertEqual(len(first['values']), 5)
        self.assertNotIn(None, first['values'].values())
        self.assertEqual(sorted(first['values'].values()), [0, 0, 0, 100, 100])
        self.assertFalse(session.missing_elevations())
        self.assertFalse(hasattr(session, '_initial_design_plan'))
        self.assertFalse(hasattr(session, '_initial_design_values'))
        self.assertFalse(session.world_result.elevation_context.initial_source_values)

    def test_missing_ordinary_value_is_never_filled_with_zero(self):
        """A source outside this initialization stays missing; no 0 fallback."""
        session = self.open()
        original = DXFReviewWorkflow._new_source_values
        with patch.object(DXFReviewWorkflow, '_new_source_values',
                          lambda workflow, roles: tuple(v for v in original(workflow, roles)
                                                        if not v[0].startswith('strut:'))):
            session.recognize(self.roles)
        strut = session.world_result.struts[0]
        self.assertIsNone(session.elevation('strut', strut.id).value_mm)
        self.assertIn('strut', {role for role, *_ in session.missing_elevations()})
        self.assertFalse(any(a.role == 'strut' for a in session.support_design_state.settings.assignments))
        # C1: no elevation, no relationship: side facts never relax this rule.
        self.assertEqual((strut.from_waler, strut.to_waler), ('', ''))
        self.assertIn('STRUT_NOT_CONNECTED', {m.code for m in session.world_result.messages})

    def test_other_staged_callers_do_not_change_live_settings(self):
        before = copy.deepcopy(self.session.serialize_review_state())
        settings = self.session.support_design_state.settings
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((3000,350),(3000,5000),dxfattribs={'layer':'NEW'})
        staged, _ = self.session.recognize_staged(self.session.excluded_sources, (),
                                                  layer_roles={**self.roles, 'NEW': 'strut'})
        self.assertEqual(len(staged.struts), 2)
        self.assertIs(self.session.support_design_state.settings, settings)
        after = self.session.serialize_review_state()
        for key in ('support_design_settings', 'center_elevations'):
            self.assertEqual(after.get(key), before.get(key))

    def test_handed_over_settings_do_not_trigger_another_growth_rebuild(self):
        """B4: values already handed over are not re-added as new subjects."""
        session = self.open()
        seed = DXFReviewWorkflow._seed_initial_design_settings
        rebuild = DXFReviewWorkflow._rebuild_derived_state
        events = []
        def observed_seed(workflow, world):
            changed = seed(workflow, world)
            events.append(('seed', changed))
            return changed
        def observed_rebuild(workflow, *args, **kwargs):
            events.append(('rebuild', None))
            return rebuild(workflow, *args, **kwargs)
        with patch.object(DXFReviewWorkflow, '_seed_initial_design_settings', observed_seed), \
                patch.object(DXFReviewWorkflow, '_rebuild_derived_state', observed_rebuild):
            session.recognize(self.roles)
        self.assertEqual(events[0], ('seed', True))
        self.assertFalse([e for e in events[1:] if e == ('seed', True)])
        self.assertEqual(events.count(('rebuild', None)), 1)
        self.assertFalse(session.missing_elevations())

    def test_later_independent_source_keeps_existing_zone_isolated(self):
        before = self.session.support_design_state.settings
        self.session.importer.document.layers.new('NEW')
        self.session.importer.document.modelspace().add_line((3000,350),(3000,5000),dxfattribs={'layer':'NEW'})
        self.session.recognize({**self.roles, 'NEW': 'strut'})
        after = self.session.support_design_state.settings
        self.assertTrue(set(before.zones) <= set(after.zones))
        self.assertTrue(set(before.assignments) <= set(after.assignments))
        added = sorted(set(after.assignments) - set(before.assignments), key=repr)
        self.assertEqual([a.role for a in added], ['strut'])
        self.assertNotIn(added[0].zone_id, {z.id for z in before.zones})

    def test_changed_source_state_requires_recovery_and_never_bootstraps(self):
        from dxf_import.models import DXFImportError
        state = self.session.serialize_review_state()
        document = ezdxf.readfile(self.path)
        document.modelspace().add_line((0,0),(10,10))
        document.saveas(self.path)
        with self.assertRaisesRegex(DXFImportError, '恢復|來源|辨識'):
            self.open(state)

    def test_project_reserved_names_append_and_replace_keep_review_truth(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, ProjectService
        from bracing_optimizer.domain.member_design import MemberDesignZone, MemberForm
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
        current_settings = MemberDesignSettings(forms=(MemberForm('W-T1', 'waler'), MemberForm('S-T1', 'strut')),
            zones=(MemberDesignZone('old', '一般構件分區1', -2000), MemberDesignZone('old2', '支撐分區1', -2000)))
        current = ProjectDataModel(support_design_settings=current_settings)
        session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
            support_design_enabled=True, support_design_version=2,
            reserved_form_ids=tuple(f.id for f in current_settings.forms),
            reserved_zone_names=tuple(z.name for z in current_settings.zones))
        session.recognize(self.roles)
        before = copy.deepcopy(session.serialize_review_state())
        for mode in ('append', 'replace'):
            applied = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(current_project_data=current,
                current_workflow_status=DxfWorkflowStatus.REVIEW, import_mode=mode,
                review_result=session.result, review_state=session.serialize_review_state()))
            ids = {f.id for f in applied.project_data.support_design_settings.forms}
            self.assertEqual('W-T1' in ids, mode == 'append')
            self.assertEqual(session.serialize_review_state(), before)
        self.assertEqual(current.support_design_settings, current_settings)

    def test_modified_height_material_membership_and_name_survive_saved_resume(self):
        import json
        self.session.material_specs = ({'Usage':'圍令', 'Spec':'H350x350x12x19'},)
        settings = self.session.support_design_state.settings
        edited = replace(settings,
            forms=tuple(replace(f, material_spec='H350x350x12x19') if f.role == 'waler' else f for f in settings.forms),
            zones=tuple(replace(z, name='人工-'+z.name, elevation_mm=125 if z.elevation_mm == 100 else -250)
                        for z in settings.zones))
        strut = next(a for a in edited.assignments if a.role == 'strut')
        general = next(a.zone_id for a in edited.assignments if a.role == 'waler'
                       and next(z.elevation_mm for z in edited.zones if z.id == a.zone_id) == -250)
        edited = assign_member_zone(edited, 'strut', strut.member_id, general)
        self.commit(edited)
        state = json.loads(json.dumps(self.session.serialize_review_state()))
        resumed = self.open(state)
        resumed.recognize(self.roles)
        self.assertEqual(resumed.support_design_state.settings, edited)
        self.assertEqual({resumed.elevation('waler', w.id).value_mm for w in resumed.result.walers}, {-250, 125})
        self.assertTrue(all(w.material_spec == 'H350x350x12x19' for w in resumed.result.walers))

    def test_saved_split_zones_under_old_policy_resume_without_regrouping(self):
        """D1: a saved Review with the former per-support zones (old runtime
        policy) is rebuilt as a cache miss but its zones are never merged into
        the new single 0 mm start zone."""
        import json
        from bracing_optimizer.domain.member_design import MemberDesignZone
        settings = self.session.support_design_state.settings
        zero = next(z for z in settings.zones if z.elevation_mm == 0)
        old = MemberDesignZone('DZ-OLD', '支撐分區1', 0, zero.form_ids)
        edited = replace(settings, zones=(*settings.zones, old))
        strut = next(a for a in edited.assignments if a.role == 'strut')
        edited = assign_member_zone(edited, 'strut', strut.member_id, 'DZ-OLD')
        self.commit(edited)
        state = json.loads(json.dumps(self.session.serialize_review_state()))
        stale = replace(self.session.world_result,
                        initial_design_geometry_policy=('dxf_initial_design', 2, 0, 100))
        resumed = self.open(state, stale)
        self.assertIsNone(resumed.world_result)  # old policy: rebuild, not reuse
        resumed.recognize(self.roles)
        self.assertEqual(resumed.support_design_state.settings, edited)
        self.assertEqual(len([z for z in resumed.support_design_state.settings.zones if z.elevation_mm == 0]), 2)
        self.assertFalse(resumed.missing_elevations())

    def test_double_waler_children_keep_exact_values_instead_of_parent_bootstrap(self):
        from tests.test_double_waler_state import DoubleWalerParentLifecycleTests
        from dxf_import.member_elevations import elevation_identity
        from bracing_optimizer.domain.member_design import MemberDesignZone
        fixture = DoubleWalerParentLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        session = DXFReviewWorkflow(fixture.importer, fixture.path,
            support_design_enabled=True, support_design_version=2)
        roles = {'WALER':'waler', 'STRUT':'strut'}
        session.recognize(roles)
        children = fixture.children(session.world_result)
        self.assertEqual(len(children), 2)
        keys = {elevation_identity('waler', member) for member in children}
        self.assertEqual(len(keys), 2)
        settings = session.support_design_state.settings
        self.assertTrue(keys.issubset({a.member_id for a in settings.assignments}))
        settings = replace(settings, zones=(*settings.zones, MemberDesignZone('manual', 'manual', 300)))
        settings = assign_member_zone(settings, 'waler', elevation_identity('waler', children[0]), 'manual')
        session.set_support_design_settings(settings, expected_revision=session.revision,
            source_fingerprint=session._current_source_fingerprint())
        saved = session.serialize_review_state()
        resumed = DXFReviewWorkflow(fixture.importer, fixture.path, initial_state=saved, resume_review=True,
            support_design_enabled=True, support_design_version=2)
        resumed.recognize(roles)
        self.assertEqual(resumed.support_design_state.settings, settings)
        self.assertEqual({resumed.elevation('waler', m.id).value_mm for m in fixture.children(resumed.world_result)}, {0,300})


if __name__ == '__main__':
    unittest.main()
