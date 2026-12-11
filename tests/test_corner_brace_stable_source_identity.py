"""Physical identity is not a recursive envelope of saved review bookkeeping."""
from dataclasses import replace
import unittest

from dxf_import.corner_brace_scope import (
    _physical_source_scope_identity, _scope_mapping_authority_known, _assess_corner_brace_scope,
)
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import SourceManualOverride
from dxf_import.recognition import _corner_brace_geometry_support_from_group
from tests.test_corner_brace_replay_trace import importer_fixture


def _self_referencing_repair(handle):
    """A template repair whose subject and selected template share one root, as on real Y1A CD52C."""
    from dxf_import.models import CornerBraceRepairProvenance, CornerBraceRepairReference, CornerBraceRepairSubjectKey
    subject = CornerBraceRepairSubjectKey('F' * 64, (handle,), 'recognized', '[[0,0],[60,60]]')
    template = CornerBraceRepairReference(replace(subject, base_geometry_key='[[60,60],[120,0]]'),
                                          'CB2', 'automatic_primary')
    return CornerBraceRepairProvenance(subject, (0., 0.), (60., 60.), 'waler:W', 'strut:S', (template,),
                                       selected_template_reference=template, transfer_mode='mirrored',
                                       reference_waler_offset_mm=0., reference_strut_station_mm=0.)


class StableSourceIdentityTests(unittest.TestCase):
    def setUp(self):
        self.workflow, self.root, self.roles = importer_fixture()
        self.identity = 'corner_brace:' + self.root.dxf.handle
        self.group, = self.workflow.importer._geometry_groups('corner_brace', 'S-BEAM', (self.root,), [], [],
                                                             _scope_usages=self.roles)

    def facts(self, context=None, *, overrides=()):
        scopes = self.workflow._corner_brace_scope_context(self.roles, context or ElevationContext(fresh=True),
                                                         (), overrides)
        bundle, reasons = _corner_brace_geometry_support_from_group(self.group, scopes)
        self.assertEqual((), reasons)
        return bundle, scopes[0], _physical_source_scope_identity(bundle.raw, scopes[0], 'F'*64)

    def test_saved_record_owner_status_confirmation_and_material_only_do_not_change_target(self):
        bundle, scope, expected = self.facts()
        physical_record = '["' + self.identity + '","BODY-PHYSICAL-V1:old-inspectable-payload"]'
        for status in ('active', 'requires_review', 'dormant'):
            record = ElevationRecord(physical_record, 'corner_brace', self.identity,
                                     'primary_support', 1375, status, 'original')
            current, actual, key = self.facts(ElevationContext(records=(record,),
                source_bindings=((self.identity, record.identity),),
                preserved_subjects=frozenset((self.identity,))))
            self.assertEqual(expected, key)
            self.assertEqual(record.identity, actual.elevation_owner)
            self.assertEqual(status, actual.elevation_status)
            self.assertEqual('protected', actual.authority)
            self.assertTrue(current.proof.adoption_reasons)
            self.assertNotIn(physical_record, repr(key))
        self.workflow.review_confirmations = {physical_record: 'original-confirmation'}
        self.assertEqual(expected, self.facts()[2])
        self.workflow.review_confirmations.clear()
        material = SourceManualOverride('corner_brace', (self.root.dxf.handle,),
                                        has_material_spec=True, material_spec='original')
        self.assertEqual(expected, self.facts(overrides=(material,))[2])
        self.assertEqual((), bundle.proof.adoption_reasons)

    def test_real_foreign_owner_and_actual_manual_targets_remain_distinct(self):
        bundle, scope, expected = self.facts()
        for current in (replace(scope, elevation_owner='corner_brace:FOREIGN'),
                        replace(scope, authority='protected', protected_references=(('repair_reference', 'corner_brace:OTHER'),),
                                target_owners=('corner_brace:OTHER',))):
            self.assertNotEqual(expected, _physical_source_scope_identity(bundle.raw, current, 'F'*64))
        self.assertNotEqual(expected, _physical_source_scope_identity(bundle.raw, scope, 'E'*64))

    def test_repair_naming_this_root_protects_it_without_changing_its_physical_target(self):
        # Saving a repair whose subject/template is this very root must not
        # re-key it, or its elevation/design owner is orphaned on Resume.
        bundle, scope, expected = self.facts()
        for kinds in ((('repair_reference', self.identity),),
                      (('saved_repair_reference', self.identity),),
                      (('repair_reference', self.identity), ('saved_repair_reference', self.identity))):
            current = replace(scope, authority='protected', protected_references=kinds,
                              target_owners=(self.identity,))
            self.assertEqual(expected, _physical_source_scope_identity(bundle.raw, current, 'F'*64))
        for kind in ('repair_reference', 'saved_repair_reference'):
            foreign = replace(scope, authority='protected', protected_references=((kind, 'corner_brace:OTHER'),),
                              target_owners=('corner_brace:OTHER',))
            self.assertNotEqual(expected, _physical_source_scope_identity(bundle.raw, foreign, 'F'*64))

    def test_real_saved_template_repair_keeps_the_referenced_root_identity(self):
        override = SourceManualOverride('corner_brace', (self.root.dxf.handle,))
        with_repair = replace(override, corner_brace_repair=_self_referencing_repair(self.root.dxf.handle))
        _bundle, plain_scope, expected = self.facts(overrides=(override,))
        _bundle, scope, actual = self.facts(overrides=(with_repair,))
        self.assertIn(('repair_reference', self.identity), scope.protected_references)
        self.assertEqual(expected, actual)

    def test_saved_formal_and_catalogue_records_of_one_source_prove_its_owner_without_picking(self):
        # Legacy-elevation saves keep a formal and a catalogue Body record per
        # root; Resume must read the same source owner as the fresh pass.
        _bundle, _scope, expected = self.facts()
        def records(statuses, values=(-3500, -3500)):
            return tuple(ElevationRecord(f'["{self.identity}","{kind}"]', 'corner_brace', self.identity,
                                         'primary_support', value, status, '')
                         for kind, value, status in zip(('BODY-PHYSICAL-V1:a', 'CORE-BODY:b'), values, statuses))
        for status in ('active', 'dormant', 'requires_review'):
            _bundle, scope, key = self.facts(ElevationContext(records=records((status, status))))
            self.assertEqual((self.identity, status), (scope.elevation_owner, scope.elevation_status))
            self.assertIn('exact source', dict(scope.proofs)['elevation'])
            self.assertEqual(expected, key)
        # Records that disagree would need a choice: no owner is picked.
        for disagreeing in (records(('active', 'requires_review')),
                            records(('active', 'active'), values=(0, 100))):
            _bundle, mixed, _key = self.facts(ElevationContext(records=disagreeing))
            self.assertIsNone(mixed.elevation_owner)
            self.assertEqual('unknown', mixed.elevation_status)

    def test_unknown_authority_can_describe_geometry_but_cannot_map_manual_or_elevation(self):
        bundle, scope, expected = self.facts()
        current = replace(scope, authority='unknown', complete=False,
                          proofs=tuple((key, '' if key in {'authority', 'target'} else value)
                                       for key, value in scope.proofs))
        assessment = _assess_corner_brace_scope(self.group.key, tuple(sorted(self.group.handles)),
            tuple(p.scope_evidence for p in self.group.primitives), (current,))
        self.assertTrue(assessment.geometry_proved)
        self.assertFalse(assessment.proved)
        self.assertFalse(_scope_mapping_authority_known(current))
        self.assertEqual(expected, _physical_source_scope_identity(bundle.raw, current, 'F'*64))

    def test_producer_reference_text_is_not_a_new_physical_owner_but_old_proof_cannot_be_reused(self):
        bundle, scope, expected = self.facts()
        current = replace(scope, proofs=tuple((key, 'same-source-new-producer-reference' if key == 'authority' else value)
                                             for key, value in scope.proofs))
        self.assertEqual(expected, _physical_source_scope_identity(bundle.raw, current, 'F'*64))
        self.assertNotEqual(bundle.proof, _assess_corner_brace_scope(self.group.key, tuple(sorted(self.group.handles)),
            tuple(p.scope_evidence for p in self.group.primitives), (current,)))
