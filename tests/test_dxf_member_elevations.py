from dataclasses import replace
from types import SimpleNamespace
import unittest

from dxf_import.member_elevations import MemberElevations, elevation_identity, elevation_subjects
from dxf_import.models import Beam, Brace, Column, CoordinateSystem, CornerBrace, DXFImportResult, ExcludedSource, Strut, Waler
from dxf_import.models import DXFImportError, GeometryTolerances
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.review_confirmation import review_confirmation_signature
from dxf_import.waler_loose_line_recognition import waler_loose_policy_signature


def waler(identifier="W1", handle="HW", layer="WALER"):
    return Waler(identifier, (0., 0.), (1000., 0.), layer, (handle,), ("LINE",), "existing_centerline", False, 300., 1.)


def result(**changes):
    base = DXFImportResult("probe.dxf", (), {}, (), (), (), (), (), (), {}, source_fingerprint="SAME",
                           waler_loose_geometry_policy=waler_loose_policy_signature(),
                           waler_loose_geometry_tolerances=GeometryTolerances())
    return replace(base, **changes)


class ElevationGroupingTests(unittest.TestCase):
    def test_fresh_defaults_do_not_fill_resume_or_safety_states(self):
        current = result(walers=(waler(),))
        fresh = workflow(current)
        self.assertEqual(fresh.elevation("waler", "W1").value_mm, 0)
        saved = fresh.serialize_review_state()
        saved.pop("center_elevations", None)
        restored = workflow(current, initial_state=saved)
        self.assertIsNone(restored.elevation("waler", "W1").value_mm)
        state = MemberElevations()
        state.reconcile(result(walers=(waler(), replace(waler(), id="W2"))))
        state.initialize_fresh_subjects()
        self.assertTrue(all(state.reading("waler", identifier).requires_review for identifier in ("W1", "W2")))
        self.assertEqual(state.records, {})
        no_key = MemberElevations()
        no_key.reconcile(result(walers=(replace(waler(), source_handles=()),)))
        no_key.initialize_fresh_subjects()
        self.assertTrue(no_key.reading("waler", "W1").requires_review)
    def test_first_second_only_and_legacy_use_source_classification(self):
        for classification, expected in (({}, "primary_support"), ({"WALER": "waler"}, "primary_support"), ({"WALER": "waler_secondary"}, "secondary_waler")):
            subject, = elevation_subjects(result(walers=(waler(),), layer_classification=classification))
            self.assertEqual(subject.group, expected)
        first = waler("W10", "H1", "FIRST")
        second = waler("W1", "H2", "SECOND")
        subjects = elevation_subjects(result(walers=(first, second), layer_classification={"FIRST": "waler", "SECOND": "waler_secondary"}))
        self.assertEqual([s.group for s in subjects], ["primary_support", "secondary_waler"])

    def test_ignore_missing_classification_and_column_are_not_reclassified(self):
        for classification in ({"WALER": "ignore"}, {"OTHER": "waler"}, {"WALER": "strut"}):
            subject, = elevation_subjects(result(walers=(waler(),), layer_classification=classification))
            self.assertIsNone(subject.group)
            self.assertIn("W1", subject.error)
        column = Column("C1", (0., 0.), (1., 1.), "C", ("HC",), ("LINE",), "line", False, 0., 1.)
        self.assertEqual(elevation_subjects(result(columns=(column,))), ())

    def test_existing_beam_slots_and_strut_sources_are_independent(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_layer="B", source_handles=("HB",), source_entity_types=("INSERT",), recognition_method="bim_joist", centerline_computed=True, source_width=0., confidence=1., joist_assembly_key="HB")
        first, second = Beam(id="BM1", joist_axis_slot=0, **common), Beam(id="BM2", joist_axis_slot=1, **common)
        self.assertNotEqual(elevation_identity("beam", first), elevation_identity("beam", second))
        self.assertEqual(elevation_identity("beam", first), elevation_identity("beam", replace(first, id="BM9")))
        self.assertIsNone(elevation_identity("waler", replace(waler(), source_handles=())))

    def test_multiple_layers_of_same_group_do_not_expand_other_members(self):
        current = result(walers=(waler("W1", "H1", "A"), waler("W2", "H2", "B"), waler("W3", "H3", "C")),
                         layer_classification={"A": "waler", "B": "waler", "C": "waler_secondary"})
        state = MemberElevations()
        state.reconcile(current)
        state.set_groups({"secondary_waler": "-4.000"})
        self.assertIsNone(state.reading("waler", "W1").value_mm)
        self.assertIsNone(state.reading("waler", "W2").value_mm)
        self.assertEqual(state.reading("waler", "W3").value_mm, -4000)


class ElevationCommandTests(unittest.TestCase):
    def setUp(self):
        self.state = MemberElevations()
        self.current = result(walers=(waler(), waler("W2", "H2", "SECOND")),
                              layer_classification={"WALER": "waler", "SECOND": "waler_secondary"})
        self.state.reconcile(self.current)

    def test_batch_reapplies_same_history_over_individual_exception(self):
        self.state.set_groups({"primary_support": "-3.500"})
        self.state.set_individual("waler", "W1", "-3.700")
        self.assertEqual(self.state.group_values_mm["primary_support"], -3500)
        outcome = self.state.set_groups({"primary_support": "-3.500"})
        self.assertTrue(outcome.changed)
        self.assertEqual(outcome.changed_subjects, (("waler", "W1"),))
        self.assertEqual(self.state.reading("waler", "W1").value_mm, -3500)
        self.assertIsNone(self.state.reading("waler", "W2").value_mm)
        self.assertFalse(self.state.set_groups({"primary_support": "-3.500"}).changed)

    def test_invalid_second_group_and_blank_are_atomic(self):
        self.state.set_individual("waler", "W1", "0")
        before = self.state.to_data()
        with self.assertRaises(ValueError):
            self.state.set_groups({"primary_support": "1", "secondary_waler": ""})
        self.assertEqual(self.state.to_data(), before)
        self.assertFalse(self.state.set_individual("waler", "W1", " ").changed)
        self.assertEqual(self.state.reading("waler", "W1").value_mm, 0)
        self.assertFalse(self.state.set_groups({}).changed)

    def test_bad_classification_blocks_batch_and_individual(self):
        self.state.reconcile(replace(self.current, layer_classification={"SECOND": "waler_secondary"}))
        before = self.state.to_data()
        with self.assertRaisesRegex(ValueError, "W1"):
            self.state.set_groups({"secondary_waler": "2"})
        with self.assertRaisesRegex(ValueError, "W1"):
            self.state.set_individual("waler", "W1", "2")
        self.assertEqual(self.state.to_data(), before)

    def test_individual_only_has_no_group_history_prerequisite(self):
        for subject in self.state.subjects:
            self.state.set_individual(subject.role, subject.member_id, "-3")
        self.assertFalse(self.state.missing())
        self.assertTrue(all(v is None for v in self.state.group_values_mm.values()))


def workflow(current, **kwargs):
    importer = SimpleNamespace(source_fingerprint=current.source_fingerprint, layer_names=(),
                               tolerances=GeometryTolerances(), convert=lambda **kw: current)
    return DXFReviewWorkflow(importer, "probe.dxf", initial_world_result=current, **kwargs)


class WorkflowElevationTests(unittest.TestCase):
    def test_current_five_roles_can_be_edited_but_column_and_ambiguous_ids_cannot(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_layer="X",
                      source_entity_types=("LINE",), recognition_method="line",
                      centerline_computed=False, source_width=0., confidence=1.)
        current = result(walers=(waler(),),
            struts=(Strut(id="S1", source_handles=("HS",), from_waler="", to_waler="", **common),),
            braces=(Brace(id="B1", source_handles=("HB",), from_waler="", to_waler="", **common),),
            beams=(Beam(id="BM1", source_handles=("HBM",), **common),),
            corner_braces=(CornerBrace(id="CB1", source_handles=("HCB",), **common),),
            columns=(Column(id="C1", source_handles=("HC",), **common),))
        session = workflow(current)
        for role, identifier in (("waler", "W1"), ("strut", "S1"), ("brace", "B1"),
                                 ("beam", "BM1"), ("corner_brace", "CB1")):
            with self.subTest(role=role):
                session.set_member_elevation(role, identifier, "-3")
                self.assertEqual(session.elevation(role, identifier).value_mm, -3000)
        before = session.serialize_review_state()
        revision = session.revision
        with self.assertRaisesRegex(DXFImportError, "重新選取目前"):
            session.set_member_elevation("column", "C1", "")
        self.assertEqual(session.serialize_review_state(), before)
        self.assertEqual(session.revision, revision)
        ambiguous = workflow(result(walers=(waler(), waler("W1", "OTHER"))))
        before = ambiguous.serialize_review_state()
        with self.assertRaisesRegex(DXFImportError, "重新選取目前"):
            ambiguous.set_member_elevation("waler", "W1", "-3")
        self.assertEqual(ambiguous.serialize_review_state(), before)

    def test_high_changes_and_disk_resume_invalidate_old_plane_confirmations(self):
        current = result(walers=(waler(), waler("W2", "H2", "SECOND")),
            layer_classification={"WALER": "waler", "SECOND": "waler_secondary"})
        session = workflow(current)
        for item in session.review_items:
            session.confirm(item)
        confirmations = dict(session.review_confirmations)
        session.set_elevation_groups({"primary_support": "-3", "secondary_waler": "-4"})
        session.set_member_elevation("waler", "W2", "-4.1")
        resumed = workflow(current, initial_state=session.serialize_review_state(), resume_review=True)
        self.assertTrue(confirmations)
        self.assertEqual(resumed.review_confirmations, {})
        self.assertEqual(resumed.elevation("waler", "W2").value_mm, -4100)

    def test_first_group_restore_renumbers_second_group_without_transferring_height(self):
        current = result(walers=(waler("W1", "H1", "FIRST"), waler("W2", "H2", "SECOND")),
            layer_classification={"FIRST": "waler", "SECOND": "waler_secondary"})
        session = workflow(current)
        session.set_elevation_groups({"primary_support": "-3", "secondary_waler": "-4"})
        rebuilt = replace(current, walers=(current.walers[0], waler("W2", "RESTORED", "FIRST"),
                                           replace(current.walers[1], id="W3")))
        resumed = workflow(rebuilt, initial_state=session.serialize_review_state(), resume_review=True)
        self.assertEqual(resumed.elevation("waler", "W3").value_mm, -4000)
        self.assertIsNone(resumed.elevation("waler", "W2").value_mm)
        self.assertEqual(resumed.missing_elevations()[0][1], "W2")

    def test_batch_and_individual_revalidate_confirmation_without_changing_geometry(self):
        current = result(walers=(waler(), waler("W2", "H2", "SECOND")),
                         layer_classification={"WALER": "waler", "SECOND": "waler_secondary"})
        session = workflow(current)
        for item in session.review_items:
            session.confirm(item)
        signatures = [review_confirmation_signature(session.result, item) for item in session.review_items]
        confirmations = dict(session.review_confirmations)
        problems = session.problem_records
        revision = session.revision
        mutation = session.set_elevation_groups({"primary_support": "-3.5", "secondary_waler": "-4"}, expected_revision=revision)
        self.assertTrue(mutation.changed)
        self.assertCountEqual(mutation.invalidated_confirmations, ("W1", "W2"))
        session.set_member_elevation("waler", "W2", "-4.1")
        self.assertTrue(confirmations)
        self.assertEqual(session.review_confirmations, {})
        self.assertEqual(session.problem_records, problems)
        self.assertNotEqual(signatures, [review_confirmation_signature(session.result, item) for item in session.review_items])
        self.assertEqual([(member.id, member.start, member.end) for member in session.world_result.walers],
                         [(member.id, member.start, member.end) for member in current.walers])
        self.assertEqual(session.snapshot.elevation_values["waler", "W2"].value_mm, -4100)

    def test_stale_requests_blank_and_invalid_batch_preserve_state_and_revision(self):
        session = workflow(result(walers=(waler(),)))
        session.set_member_elevation("waler", "W1", "0")
        before = session.snapshot
        revision = session.revision
        for call in (
            lambda: session.set_member_elevation("waler", "W1", "2", expected_revision=revision-1),
            lambda: session.set_elevation_groups({"primary_support": "1"}, source_fingerprint="CHANGED"),
            lambda: session.set_elevation_groups({"primary_support": "bad"}),
        ):
            with self.assertRaises((DXFImportError, ValueError)):
                call()
            self.assertEqual(session.snapshot, before)
        self.assertFalse(session.set_member_elevation("waler", "W1", "").changed)
        self.assertFalse(session.set_elevation_groups({}).changed)
        self.assertEqual(session.revision, revision)

    def test_primary_batch_covers_waler_strut_corner_and_any_beam_slot_invalidates_confirmation(self):
        common = dict(start=(1000., -1000.), end=(1000., 1000.), source_layer="B", source_handles=("HB",),
                      source_entity_types=("INSERT",), recognition_method="bim_joist", centerline_computed=True,
                      source_width=0., confidence=1., joist_assembly_key="HB")
        beams = (Beam(id="BM1", joist_axis_slot=0, **common),
                 Beam(id="BM2", joist_axis_slot=1,
                      **{**common, 'start': (1518., -1000.), 'end': (1518., 1000.)}))
        strut = Strut("S1", (0., 0.), (5000., 0.), "S", ("HS",), ("LINE",), "line", False, 0., "W1", "W2", 1.)
        corner = CornerBrace("CB1", (0., 0.), (1000., 0.), "C", ("HC",), ("LINE",), "line", False, 0., 1.)
        walers = (replace(waler(), start=(0., -1000.), end=(0., 1000.)),
                  replace(waler('W2', 'HW2'), start=(5000., -1000.), end=(5000., 1000.)))
        column = Column('C1', (1259., -50.), (1259., 50.), 'C', ('COLUMN',), ('LINE',), 'line', False, 0., 1.)
        session = workflow(result(walers=walers, struts=(strut,), corner_braces=(corner,), beams=beams, columns=(column,)))
        session.set_elevation_groups({"primary_support": "-3", "beam": "-3"})
        for role, member_id in (("waler", "W1"), ("strut", "S1"), ("corner_brace", "CB1")):
            self.assertEqual(session.elevation(role, member_id).value_mm, -3000)
        item = next(i for i in session.review_items if i.member_id == "BM1")
        session.confirm(item)
        signatures = dict(session.review_confirmations)
        session.set_member_elevation("beam", "BM1", "-4.5")
        self.assertEqual(session.elevation("beam", "BM2").value_mm, -3000)
        self.assertTrue(signatures)
        self.assertEqual(session.review_confirmations, {})

    def test_pause_disk_resume_renumber_and_coordinate_projection(self):
        session = workflow(result(walers=(waler(),)))
        session.set_member_elevation("waler", "W1", "-3.7")
        saved = session.serialize_review_state()
        renamed = replace(session.world_result, walers=(replace(waler(), id="W9"),))
        resumed = workflow(renamed, initial_state=saved, resume_review=True)
        self.assertEqual(resumed.elevation("waler", "W9").value_mm, -3700)
        self.assertIsNone(resumed.elevation("waler", "W1").value_mm)
        resumed.reapply_coordinate_system("world")
        self.assertEqual(resumed.elevation("waler", "W9").value_mm, -3700)

    def test_manual_formalization_elevation_survives_disk_resume_and_new_automatic_axis(self):
        from dxf_import.waler_engineering_line_repair import formalize_waler_engineering_line
        provisional = replace(waler(), contact_face_state="provisional", source_width_state="unique", centerline_computed=True)
        raw = result(walers=(provisional,))
        manual = formalize_waler_engineering_line(raw, ("HW",), (0., 100.), (1000., 100.), input_kind="cad_manual")
        session = workflow(manual)
        session.set_member_elevation("waler", "W1", "-3.5")
        saved = session.serialize_review_state()
        fresh = replace(raw, walers=(replace(provisional, start=(0., 50.), end=(1000., 50.),
                                            world_start=(0., 50.), world_end=(1000., 50.)),))
        importer = SimpleNamespace(source_fingerprint="SAME", layer_names=(), tolerances=GeometryTolerances(),
                                   convert=lambda **kw: fresh)
        resumed = DXFReviewWorkflow(importer, "probe.dxf", initial_state=saved, resume_review=True)
        resumed.recognize({})
        self.assertEqual(resumed.world_result.walers[0].engineering_line_authority, "manual_repair")
        self.assertEqual(resumed.world_result.walers[0].world_start, (0., 100.))
        self.assertEqual(resumed.elevation("waler", "W1").value_mm, -3500)


class ElevationReplayTests(unittest.TestCase):
    def test_existing_corner_height_survives_explicit_repair_key_adoption_and_resume(self):
        from tests.test_dxf_corner_brace_repair import CornerBraceRepairWorkflowTests
        session, target = CornerBraceRepairWorkflowTests()._workflow()
        session.set_elevation_groups({"primary_support": "-3.5"})
        plan = session.plan_corner_brace_repair(target.key)
        session.commit_corner_brace_repair(plan, plan.candidates[0].id)
        self.assertEqual(session.elevation("corner_brace", target.member_id).value_mm, -3500)
        saved = session.serialize_review_state()
        resumed = workflow(session.world_result, initial_state=saved, resume_review=True)
        self.assertEqual(resumed.elevation("corner_brace", target.member_id).value_mm, -3500)

    def test_replay_reads_durable_repair_key_record_instead_of_empty_pre_repair_owner(self):
        # Resume restores the record that the original commit moved to the
        # repair key; the pre-repair subject has none. Replay must not hide it.
        from dxf_import.corner_brace_repair import apply_corner_brace_repair
        from tests.test_dxf_corner_brace_repair import CornerBraceRepairWorkflowTests
        session, target = CornerBraceRepairWorkflowTests()._workflow()
        session.set_elevation_groups({"primary_support": "-3.5"})
        before, item = session.world_result, session.review_item_by_key(target.key)
        plan = session.plan_corner_brace_repair(target.key)
        candidate_id = plan.candidates[0].id
        tolerances = session.importer.tolerances
        first, first_id = apply_corner_brace_repair(before, item, plan, candidate_id, explicit_adoption=True, tolerances=tolerances)
        first_corner = next(c for c in first.corner_braces if c.id == first_id)
        self.assertEqual(-3500, first.elevation_context.reading("corner_brace", first_corner).value_mm)
        session.commit_corner_brace_repair(plan, candidate_id)
        context = session.world_result.elevation_context
        repaired = next(c for c in session.world_result.corner_braces if c.repair_provenance is not None)
        new_key = context.identity("corner_brace", repaired)
        old_key = context.identity("corner_brace", next(c for c in before.corner_braces if c.id == item.member_id))
        durable = next(r for r in context.records if r.identity == new_key)
        restored = tuple(r for r in before.elevation_context.records if r.identity != old_key) + (durable,)
        replay_world = replace(before, elevation_context=replace(before.elevation_context, records=restored))
        replayed, member_id = apply_corner_brace_repair(replay_world, item, plan, candidate_id, explicit_adoption=True,
                                                       tolerances=tolerances)
        corner = next(c for c in replayed.corner_braces if c.id == member_id)
        self.assertEqual(-3500, replayed.elevation_context.reading("corner_brace", corner).value_mm)
        self.assertNotIn(new_key, dict(replayed.elevation_context.source_bindings))
        self.assertTrue(any(c.corner_brace_id == member_id for c in replayed.corner_brace_connections))

    def test_restore_without_history_or_with_same_history_and_move_group_requires_reset(self):
        current = result(walers=(waler(),))
        for batch in (False, True):
            state = MemberElevations()
            state.reconcile(current)
            if batch:
                state.set_groups({"primary_support": "-3"})
            else:
                state.set_individual("waler", "W1", "-3")
            state.reconcile(result(excluded_sources=(ExcludedSource("waler", ("HW",)),)), rebuilt=True)
            self.assertEqual(state.records["waler:HW"].status, "dormant")
            state = MemberElevations(state.to_data())
            state.reconcile(current, rebuilt=True)
            self.assertEqual(state.reading("waler", "W1").value_mm, -3000)
            state.reconcile(replace(current, layer_classification={"WALER": "waler_secondary"}), rebuilt=True)
            self.assertTrue(state.reading("waler", "W1").requires_review)
            state.set_individual("waler", "W1", "-3")
            self.assertFalse(state.reading("waler", "W1").requires_review)

    def test_collision_rejects_entire_batch_and_formal_and_auxiliary_exports(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_layer="B", source_handles=("HB",),
            source_entity_types=("LINE",), recognition_method="line", centerline_computed=False, source_width=0., confidence=1.)
        original = result(walers=(waler(),), beams=(Beam(id="BM1", **common),))
        session = workflow(original)
        session.set_elevation_groups({"primary_support": "-3", "beam": "-4"})
        collision = replace(original, walers=(waler(), waler("W2")),
            beams=(Beam(id="BM1", **common), Beam(id="BM2", **common)))
        resumed = workflow(collision, initial_state=session.serialize_review_state(), resume_review=True)
        before = resumed.serialize_review_state()
        with self.assertRaisesRegex(ValueError, "碰撞"):
            resumed.set_elevation_groups({"primary_support": "-5", "beam": "-6"})
        self.assertEqual(resumed.serialize_review_state(), before)
        self.assertFalse(before["center_elevations"]["assignments"])
        self.assertEqual(collision.project_elevation_values(before), {"waler": {}, "strut": {}, "brace": {}})
        self.assertEqual(len(resumed.missing_elevations()), 4)

    def test_complete_usage_map_cache_gate_keeps_height_bound_to_source(self):
        current = result(walers=(waler(),), layer_classification={"WALER": "waler_secondary"})
        original = workflow(current)
        original.set_member_elevation("waler", "W1", "-4")
        saved = original.serialize_review_state()
        wrong_cache = replace(current, layer_classification={"WALER": "waler"})
        resumed = workflow(wrong_cache, initial_state=saved, resume_review=True)
        self.assertIsNone(resumed.world_result)
        resumed.importer.convert = lambda **kw: current
        resumed.recognize(saved["layer_classification"])
        self.assertEqual(resumed.elevation("waler", "W1").value_mm, -4000)

    def test_manual_corner_repair_uses_original_subject_key_not_adopted_axis_or_id(self):
        from dxf_import.models import CornerBraceRepairProvenance, CornerBraceRepairSubjectKey
        key = CornerBraceRepairSubjectKey("SAME", ("HC",), "corner_brace", "original-body")
        provenance = CornerBraceRepairProvenance(key, (0., 0.), (1000., 0.), "waler:HW", "strut:HS", ())
        corner = CornerBrace("CB1", (0., 0.), (1000., 0.), "C", ("HC",), ("LINE",), "line", False, 0., 1.,
                             repair_provenance=provenance)
        state = MemberElevations()
        state.reconcile(result(corner_braces=(corner,)))
        state.set_individual("corner_brace", "CB1", "-3.1")
        altered = replace(corner, id="CB9", start=(0., 50.), end=(1000., 50.),
            repair_provenance=replace(provenance, adopted_world_start=(0., 50.), preferred_display_id="CB9"))
        resumed = MemberElevations(state.to_data())
        resumed.reconcile(result(corner_braces=(altered,)), rebuilt=True)
        self.assertEqual(resumed.reading("corner_brace", "CB9").value_mm, -3100)
        changed_subject = replace(altered, repair_provenance=replace(provenance,
            subject_key=replace(key, base_geometry_key="new-body")))
        resumed.reconcile(result(corner_braces=(changed_subject,)), rebuilt=True)
        self.assertTrue(resumed.reading("corner_brace", "CB9").requires_review)
        self.assertIsNone(resumed.reading("corner_brace", "CB9").value_mm)

    def test_recovery_planner_does_not_transfer_height_even_when_geometry_matches(self):
        from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
        from dxf_import.review_recovery import ReviewRecoveryStatus
        session = workflow(result(walers=(waler(),), layer_classification={"WALER": "waler"}))
        session.set_elevation_groups({"primary_support": "-3.5"})
        saved = session.serialize_review_state()
        candidate = replace(session.world_result, source_fingerprint="NEW")
        importer = SimpleNamespace(source_fingerprint="NEW", layer_names=("WALER",),
            tolerances=GeometryTolerances(), convert=lambda **kw: candidate)
        importer.read = lambda: importer
        planner = ReviewRecoveryPlanner(geometry_tolerance_mm=1., ambiguity_tolerance_mm=1.,
            importer_factory=lambda path: importer, workflow_factory=DXFReviewWorkflow)
        recovery = planner.plan("candidate.dxf", "NEW", saved, "BASE")
        self.assertEqual(recovery.status, ReviewRecoveryStatus.COMPATIBLE_RECOVERY_AVAILABLE, recovery)
        recovered = recovery.plan.stage.recovered_state
        restored = workflow(candidate, initial_state=recovered, resume_review=True)
        self.assertTrue(restored.elevation("waler", "W1").requires_review)
        self.assertIsNone(restored.elevation("waler", "W1").value_mm)
        self.assertEqual(restored.snapshot.elevation_group_values_mm["primary_support"], -3500)
        self.assertTrue(any(entry.subject_kind == "center_elevation" for entry in recovery.summary.entries))
        self.assertEqual(saved["center_elevations"]["assignments"][0]["status"], "active")

    def test_double_support_and_paired_beams_resume_by_source_not_order_or_display_id(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_layer="S", source_entity_types=("LINE",),
                      recognition_method="line", centerline_computed=False, source_width=0., confidence=1.)
        struts = tuple(Strut(id=f"S{i}", source_handles=(f"H{i}",), from_waler="W1", to_waler="W2", **common)
                       for i in (1, 2))
        beams = tuple(Beam(id=f"BM{i}", source_handles=("HB",), joist_assembly_key="HB", joist_axis_slot=i, **common)
                      for i in (0, 1))
        current = result(struts=struts, beams=beams)
        session = workflow(current)
        for role, identifier, value in (("strut", "S1", "-3.1"), ("strut", "S2", "-3.2"),
                                        ("beam", "BM0", "-4.1"), ("beam", "BM1", "-4.2")):
            session.set_member_elevation(role, identifier, value)
        rebuilt = replace(current,
            struts=(replace(struts[1], id="S9"), replace(struts[0], id="S8")),
            beams=(replace(beams[1], id="BM9"), replace(beams[0], id="BM8")))
        resumed = workflow(rebuilt, initial_state=session.serialize_review_state(), resume_review=True)
        self.assertEqual([resumed.elevation("strut", i).value_mm for i in ("S8", "S9")], [-3100, -3200])
        self.assertEqual([resumed.elevation("beam", i).value_mm for i in ("BM8", "BM9")], [-4100, -4200])

    def test_all_five_keyless_roles_are_session_only_and_cannot_be_exported(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_layer="X", source_handles=(),
                      source_entity_types=("LINE",), recognition_method="line", centerline_computed=False,
                      source_width=0., confidence=1.)
        current = result(walers=(replace(waler(), source_handles=()),),
            struts=(Strut(id="S1", from_waler="W1", to_waler="W2", **common),),
            braces=(Brace(id="B1", from_waler="W1", to_waler="W2", **common),),
            beams=(Beam(id="BM1", **common),), corner_braces=(CornerBrace(id="CB1", **common),))
        session = workflow(current)
        for subject in session.member_elevations.subjects:
            session.set_member_elevation(subject.role, subject.member_id, "-3")
            reading = session.elevation(subject.role, subject.member_id)
            self.assertTrue(reading.session_only)
            self.assertIn("僅本次有效", reading.reason)
        self.assertFalse(session.missing_elevations())
        saved = session.serialize_review_state()
        self.assertFalse(saved.get("center_elevations", {}).get("assignments"))
        self.assertEqual(current.project_elevation_values(saved), {"waler": {}, "strut": {}, "brace": {}})
        resumed = workflow(current, initial_state=saved, resume_review=True)
        self.assertEqual(len(resumed.missing_elevations()), 5)
        for subject in resumed.member_elevations.subjects:
            self.assertFalse(resumed.set_member_elevation(subject.role, subject.member_id, "").changed)
        self.assertEqual(len(resumed.missing_elevations()), 5)

    def test_unresolved_value_cannot_be_activated_by_excluding_and_restoring(self):
        current = result(walers=(waler(),))
        state = MemberElevations()
        state.reconcile(current)
        state.set_groups({"primary_support": "-3"})
        state = MemberElevations(state.to_data(), source_matches=False)
        state.reconcile(current, rebuilt=True)
        state.reconcile(result(excluded_sources=(ExcludedSource("waler", ("HW",)),)), rebuilt=True)
        state = MemberElevations(state.to_data())
        state.reconcile(current, rebuilt=True)
        self.assertTrue(state.reading("waler", "W1").requires_review)
        self.assertIsNone(state.reading("waler", "W1").value_mm)

    def test_null_invalid_versions_duplicate_records_and_types_are_rejected(self):
        session = workflow(result(walers=(waler(),)))
        session.set_member_elevation("waler", "W1", "-3")
        raw = session.serialize_review_state()["center_elevations"]
        for invalid in ({}, {**raw, "format_version": True}, {**raw, "format_version": 2},
                        {**raw, "assignments": raw["assignments"] * 2},
                        {**raw, "assignments": [{**raw["assignments"][0], "value_mm": False}]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                MemberElevations(invalid)
        with self.assertRaises(ValueError):
            workflow(result(), initial_state={"center_elevations": None})

    def test_disabled_record_survives_save_resume_without_blocking_completion(self):
        session = workflow(result(walers=(waler(),)))
        session.set_member_elevation("waler", "W1", "-3")
        state = session.serialize_review_state()
        absent = workflow(result(), initial_state=state, resume_review=True)
        saved = absent.serialize_review_state()
        record, = saved["center_elevations"]["assignments"]
        self.assertEqual(record["status"], "disabled")
        self.assertTrue(record["reason"])
        resumed = workflow(result(), initial_state=saved, resume_review=True)
        resumed.coordinate_valid = True
        self.assertFalse(resumed.missing_elevations())
        self.assertTrue(resumed.completion_status().can_import)

    def test_dormant_history_conflict_needs_explicit_setting(self):
        current = result(walers=(waler(), waler("W2", "H2")))
        state = MemberElevations()
        state.reconcile(current)
        state.set_groups({"primary_support": "-3.5"})
        excluded = ExcludedSource(role="waler", source_handles=("HW",))
        state.reconcile(replace(current, walers=(current.walers[1],), excluded_sources=(excluded,)), rebuilt=True)
        state.set_groups({"primary_support": "-3.6"})
        state.reconcile(current, rebuilt=True)
        self.assertTrue(state.reading("waler", "W1").requires_review)
        self.assertEqual(state.records["waler:HW"].value_mm, -3500)
        self.assertFalse(state.set_individual("waler", "W1", "").changed)
        state.set_individual("waler", "W1", "-3.5")
        self.assertFalse(state.missing())

    def test_collision_never_selects_a_winner_or_serializes_values(self):
        current = result(walers=(waler(),))
        state = MemberElevations()
        state.reconcile(current)
        state.set_individual("waler", "W1", "-3")
        for members in ((waler(), waler("W2")), (waler("W2"), waler())):
            state.reconcile(replace(current, walers=members), rebuilt=True)
            self.assertEqual(len(state.missing()), 2)
            self.assertFalse(state.to_data()["assignments"])
            with self.assertRaisesRegex(ValueError, "W1|W2"):
                state.set_individual("waler", "W1", "-4")

    def test_missing_subject_disabled_and_reappearing_subject_is_new(self):
        state = MemberElevations()
        current = result(walers=(waler(),))
        state.reconcile(current)
        state.set_individual("waler", "W1", "-3")
        state.reconcile(result(), rebuilt=True)
        self.assertFalse(state.missing())
        self.assertEqual(state.records["waler:HW"].status, "disabled")
        restored = MemberElevations(state.to_data())
        restored.reconcile(current, rebuilt=True)
        self.assertTrue(restored.reading("waler", "W1").requires_review)
        self.assertIsNone(restored.reading("waler", "W1").value_mm)

    def test_keyless_values_are_session_only_and_changed_content_does_not_transfer(self):
        state = MemberElevations()
        current = result(walers=(replace(waler(), source_handles=()),))
        state.reconcile(current)
        state.set_individual("waler", "W1", "-3")
        self.assertTrue(state.reading("waler", "W1").session_only)
        self.assertFalse(state.to_data()["assignments"])
        state.reconcile(current, rebuilt=True)
        self.assertTrue(state.missing())
        current = result(walers=(waler(),))
        state.reconcile(current)
        state.set_groups({"primary_support": "-3"})
        recovered = MemberElevations(state.to_data(), source_matches=False)
        recovered.reconcile(current, rebuilt=True)
        self.assertTrue(recovered.missing())
        self.assertIsNone(recovered.reading("waler", "W1").value_mm)
