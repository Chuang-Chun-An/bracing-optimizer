from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from dxf_import.models import (
    Brace,
    DXFImportError,
    DXFImportResult,
    ExcludedSource,
    GeometryTolerances,
    ReviewItem,
    SourceGeometry,
    Strut,
    ValidationMessage,
    Waler,
)
from dxf_import.source_engineering_line_repair import (
    SourceEngineeringLineRepairTarget,
    build_source_engineering_line_target,
    rebuild_source_engineering_line_member,
    resolve_source_engineering_line_baseline,
    resolve_source_repair_occupancy,
    stage_source_engineering_line_member,
)
from dxf_import.source_exclusion import (
    capture_manual_overrides,
    excluded_source_from_mapping,
    excluded_source_from_review_item,
    excluded_source_to_mapping,
    manual_override_to_mapping,
    manual_overrides_from_review_state,
    replay_manual_overrides,
)
from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from bracing_optimizer.infrastructure.project_persistence import PROJECT_SCHEMA_VERSION


def waler(identifier: str = "W1", handles=("A",), **changes) -> Waler:
    values = dict(
        id=identifier,
        start=(0.0, 0.0),
        end=(1000.0, 0.0),
        source_layer="W",
        source_handles=handles,
        source_entity_types=("LINE",),
        recognition_method="test",
        centerline_computed=False,
        source_width=0.0,
        confidence=1.0,
        contact_face_state="provisional",
    )
    values.update(changes)
    return Waler(**values)


def strut(identifier: str = "S1", handles=("A",), **changes) -> Strut:
    values = dict(
        id=identifier,
        start=(0.0, 0.0),
        end=(1000.0, 0.0),
        source_layer="S",
        source_handles=handles,
        source_entity_types=("INSERT",),
        recognition_method="test",
        centerline_computed=False,
        source_width=0.0,
        from_waler="",
        to_waler="",
        confidence=1.0,
    )
    values.update(changes)
    return Strut(**values)


def brace(identifier: str = "B1", handles=("A",), **changes) -> Brace:
    values = dict(
        id=identifier,
        start=(0.0, 0.0),
        end=(1000.0, 0.0),
        source_layer="B",
        source_handles=handles,
        source_entity_types=("HATCH",),
        recognition_method="test",
        centerline_computed=False,
        source_width=0.0,
        from_waler="",
        to_waler="",
        confidence=1.0,
    )
    values.update(changes)
    return Brace(**values)


def result(**changes) -> DXFImportResult:
    values = dict(
        source_path="drawing.dxf",
        layer_names=(),
        selected_layers={},
        layer_info=(),
        walers=(),
        struts=(),
        braces=(),
        entity_debug=(),
        messages=(),
        source_entity_counts={},
        source_fingerprint="FACE",
    )
    values.update(changes)
    return DXFImportResult(**values)


class CommonSourceRepairIdentityTests(unittest.TestCase):
    def test_target_normalizes_role_handles_and_requires_common_identity(self):
        occupancy = resolve_source_repair_occupancy(result(), "STRUT", ("b", "A", "a"))
        target = SourceEngineeringLineRepairTarget(
            "STRUT",
            ("b", "A", "a"),
            base_revision=2,
            source_fingerprint="face",
            occupancy_signature=occupancy.signature,
        )
        self.assertEqual((target.role, target.source_handles, target.root_identity),
                         ("strut", ("A", "B"), "strut:A|B"))
        self.assertTrue(target.is_source_create)
        for role, handles in (("corner_brace", ("A",)), ("strut", ())):
            with self.subTest(role=role), self.assertRaises(ValueError):
                resolve_source_repair_occupancy(result(), role, handles)

    def test_zero_owner_creates_without_geometry_catalogue_or_elevation(self):
        for role in ("waler", "strut", "brace"):
            with self.subTest(role=role):
                occupancy = resolve_source_repair_occupancy(result(), role, ("A",))
                self.assertEqual(occupancy.mode, "create")
                target = build_source_engineering_line_target(
                    result(), role, ("A",), base_revision=0,
                )
                self.assertTrue(target.is_source_create)

    def test_unique_same_role_exact_owner_updates(self):
        cases = (
            ("waler", {"walers": (waler(),)}, "W1"),
            ("strut", {"struts": (strut(),)}, "S1"),
            ("brace", {"braces": (brace(),)}, "B1"),
        )
        for role, changes, identifier in cases:
            with self.subTest(role=role):
                occupancy = resolve_source_repair_occupancy(result(**changes), role, ("a",))
                self.assertEqual((occupancy.mode, occupancy.target_member_id),
                                 ("update", identifier))
                target = build_source_engineering_line_target(
                    result(**changes), role, ("A",), base_revision=3,
                )
                self.assertEqual(target.member_id, identifier)

    def test_cross_role_partial_overlap_multi_owner_and_exclusion_reject(self):
        cases = (
            result(struts=(strut(handles=("A",)),)),
            result(braces=(brace("B1", ("A", "B")),)),
            result(struts=(strut("S1"), strut("S2"))),
            result(excluded_sources=(ExcludedSource("brace", ("A",)),)),
        )
        for index, current in enumerate(cases):
            with self.subTest(index=index):
                occupancy = resolve_source_repair_occupancy(current, "brace", ("A",))
                self.assertEqual(occupancy.mode, "reject")
                self.assertTrue(occupancy.conflicts)

    def test_multi_handle_identity_is_not_split(self):
        current = result(struts=(strut(handles=("B", "A")),))
        occupancy = resolve_source_repair_occupancy(current, "strut", ("a", "b"))
        self.assertEqual(occupancy.mode, "update")
        self.assertEqual(occupancy.source_handles, ("A", "B"))
        self.assertEqual(occupancy.owners[0].source_handles, ("A", "B"))

    def test_catalogue_and_geometry_are_supporting_not_occupancy(self):
        catalogue = (("brace", brace("T1")), ("brace", brace("T2")))
        geometries = (
            SourceGeometry("brace", "A", ((0.0, 0.0), (1.0, 0.0)), False, "B", "INSERT"),
        )
        occupancy = resolve_source_repair_occupancy(
            result(source_member_catalogue=catalogue, source_geometry=geometries),
            "brace",
            ("A",),
        )
        self.assertEqual(occupancy.mode, "create")
        self.assertIn("source_catalogue_rows:2", occupancy.supporting_facts)
        self.assertIn("source_geometry_handles:A", occupancy.supporting_facts)

    def test_entity_type_never_enters_occupancy_decision(self):
        signatures = set()
        for entity_type in ("LINE", "INSERT", "MLINE", "HATCH", "LWPOLYLINE"):
            geometry = SourceGeometry(
                "brace", "A", ((0.0, 0.0), (1.0, 0.0)), False, "B", entity_type,
            )
            occupancy = resolve_source_repair_occupancy(
                result(source_geometry=(geometry,)), "brace", ("A",),
            )
            self.assertEqual(occupancy.mode, "create")
            signatures.add(occupancy.signature)
        # The provenance projection is the same because entity kind is not an
        # occupancy authority.
        self.assertEqual(len(signatures), 1)

    def test_waler_child_update_requires_explicit_subject(self):
        root = "waler:A"
        first = WalerSubjectKey.fresh(root)
        second = WalerSubjectKey.fresh(root)
        current = result(walers=(
            waler("W1", split_subject=first),
            waler("W2", split_subject=second),
        ))
        self.assertEqual(
            resolve_source_repair_occupancy(current, "waler", ("A",)).mode,
            "reject",
        )
        occupancy = resolve_source_repair_occupancy(
            current,
            "waler",
            ("A",),
            requested_member_id="W1",
            waler_subject=first,
        )
        self.assertEqual((occupancy.mode, occupancy.target_member_id), ("update", "W1"))


class SourceEngineeringLineFactoryTests(unittest.TestCase):
    def stage(self, current, role, handles=("A",), start=(0.0, 0.0), end=(1000.0, 0.0)):
        target = build_source_engineering_line_target(
            current, role, handles, base_revision=0,
        )
        return stage_source_engineering_line_member(
            current, target, start, end, GeometryTolerances(),
        )

    def test_minimum_baseline_keeps_optional_provenance_without_using_geometry(self):
        for entity_type in ("LINE", "INSERT", "NESTED_INSERT", "MLINE", "HATCH", "LWPOLYLINE"):
            with self.subTest(entity_type=entity_type):
                current = result(source_geometry=(SourceGeometry(
                    "strut", "A", ((90.0, 90.0), (91.0, 91.0)), False,
                    "S-RAW", entity_type,
                ),))
                target = build_source_engineering_line_target(
                    current, "strut", ("A",), base_revision=4,
                )
                baseline = resolve_source_engineering_line_baseline(current, target)
                staged, member = stage_source_engineering_line_member(
                    current, target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
                )
                self.assertEqual(baseline.source_entity_types, (entity_type,))
                self.assertEqual((member.start, member.end), ((0.0, 0.0), (1000.0, 0.0)))
                self.assertNotEqual(member.start, (90.0, 90.0))
                self.assertEqual(len(staged.struts), 1)

    def test_three_role_create_keeps_unknown_facts_and_review_blocker(self):
        for role, collection in (("waler", "walers"), ("strut", "struts"), ("brace", "braces")):
            with self.subTest(role=role):
                current = result()
                staged, member = self.stage(current, role)
                self.assertEqual(len(getattr(staged, collection)), 1)
                self.assertEqual(member.source_handles, ("A",))
                self.assertEqual(member.selection_source, "cad_manual")
                self.assertEqual(member.source_width_state, "unknown")
                self.assertEqual(member.source_width, 0.0)
                self.assertEqual((member.world_start, member.world_end),
                                 ((0.0, 0.0), (1000.0, 0.0)))
                if isinstance(member, Waler):
                    self.assertEqual(member.engineering_line_authority, "manual_repair")
                    self.assertEqual(member.contact_face_state, "formal")
                    self.assertEqual(member.material_spec, "")
                elif isinstance(member, Strut):
                    self.assertEqual((member.from_waler, member.to_waler), ("", ""))
                    self.assertEqual(member.material_spec, "")
                    self.assertFalse(member.terminal_topology_authoritative)
                else:
                    self.assertEqual((member.from_waler, member.to_waler), ("", ""))
                    self.assertFalse(member.has_formal_connection)
                self.assertFalse(staged.can_import)
                self.assertIn(
                    "ELEVATION_RELATION_REQUIRES_REVIEW",
                    {message.code for message in staged.messages},
                )
                with self.assertRaises(DXFImportError):
                    staged.to_project_rows()

    def test_non_line_waler_and_failed_block_brace_use_the_same_factory(self):
        cases = (
            ("waler", "INSERT", "WALER_RECOGNITION_FAILED", "walers"),
            ("brace", "HATCH", "BRACE_BLOCK_CENTERLINE_FAILED", "braces"),
        )
        for role, entity_type, code, collection in cases:
            with self.subTest(role=role):
                current = result(
                    source_geometry=(SourceGeometry(
                        role, "A", ((50.0, 50.0), (60.0, 60.0)), False,
                        role.upper(), entity_type,
                    ),),
                    messages=(ValidationMessage(
                        "error", code, "failed source", role, ("A",), (),
                    ),),
                )
                staged, member = self.stage(current, role)
                self.assertEqual(len(getattr(staged, collection)), 1)
                self.assertEqual(member.source_entity_types, (entity_type,))
                self.assertEqual((member.start, member.end),
                                 ((0.0, 0.0), (1000.0, 0.0)))

    def test_update_uses_same_member_and_clears_old_derived_relations(self):
        current = result(struts=(strut(
            from_waler="W1",
            to_waler="W2",
            associated_columns=("C1",),
            terminal_topology_authoritative=True,
        ),))
        staged, member = self.stage(
            current, "strut", start=(0.0, 100.0), end=(1000.0, 100.0),
        )
        self.assertEqual(len(staged.struts), 1)
        self.assertEqual(member.id, "S1")
        self.assertEqual((member.from_waler, member.to_waler), ("", ""))
        self.assertEqual(member.associated_columns, ())
        self.assertFalse(member.terminal_topology_authoritative)

    def test_staged_allocator_does_not_mutate_live_or_split_multi_handle_source(self):
        current = result(struts=(strut("S1", handles=("X",)),))
        staged, member = self.stage(current, "strut", handles=("B", "A"))
        self.assertEqual(member.id, "S2")
        self.assertEqual(member.source_handles, ("A", "B"))
        self.assertEqual(tuple(item.id for item in current.struts), ("S1",))
        self.assertEqual(tuple(item.id for item in staged.struts), ("S1", "S2"))

    def test_explicit_waler_child_update_preserves_subject_without_third_member(self):
        root = "waler:A"
        first = WalerSubjectKey.fresh(root)
        second = WalerSubjectKey.fresh(root)
        current = result(walers=(
            waler("W1", split_subject=first),
            waler("W2", split_subject=second),
        ))
        target = build_source_engineering_line_target(
            current,
            "waler",
            ("A",),
            base_revision=0,
            member_id="W1",
            waler_subject=first,
        )
        staged, member = stage_source_engineering_line_member(
            current,
            target,
            (0.0, 100.0),
            (1000.0, 100.0),
            GeometryTolerances(),
        )
        self.assertEqual(len(staged.walers), 2)
        self.assertEqual(member.id, "W1")
        self.assertEqual(member.split_subject, first)
        self.assertEqual(staged.walers[1].split_subject, second)

    def test_invalid_cad_line_fails_before_member_creation(self):
        current = result()
        target = build_source_engineering_line_target(
            current, "brace", ("A",), base_revision=0,
        )
        for end in ((0.0, 0.0), (50.0, 0.0), (float("nan"), 0.0)):
            with self.subTest(end=end), self.assertRaises(DXFImportError):
                stage_source_engineering_line_member(
                    current, target, (0.0, 0.0), end, GeometryTolerances(),
                )
        self.assertEqual(current.braces, ())

    def test_rebuild_can_renumber_display_id_without_changing_source_authority(self):
        empty = result()
        occupied_id = result(struts=(strut("S1", handles=("OTHER",)),))
        first_target = build_source_engineering_line_target(
            empty, "strut", ("B", "A"), base_revision=0,
        )
        second_target = build_source_engineering_line_target(
            occupied_id, "strut", ("A", "B"), base_revision=0,
        )
        first, first_member = stage_source_engineering_line_member(
            empty, first_target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
        )
        second, second_member = stage_source_engineering_line_member(
            occupied_id, second_target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
        )
        self.assertEqual(first_target.root_identity, second_target.root_identity)
        self.assertEqual(first_target.occupancy_signature, second_target.occupancy_signature)
        self.assertEqual((first_member.id, second_member.id), ("S1", "S2"))
        self.assertEqual(first_member.source_handles, second_member.source_handles)
        self.assertEqual((first_member.from_waler, first_member.to_waler), ("", ""))
        self.assertEqual((second_member.from_waler, second_member.to_waler), ("", ""))
        self.assertFalse(first.can_import)
        self.assertFalse(second.can_import)

    def test_full_rebuild_accepts_current_blocker_without_false_zero_connection(self):
        for role, collection, forbidden in (
            ("strut", "struts", "STRUT_NOT_CONNECTED"),
            ("brace", "braces", "BRACE_NOT_CONNECTED"),
        ):
            with self.subTest(role=role):
                current = result()
                target = build_source_engineering_line_target(
                    current, role, ("A",), base_revision=0,
                )
                rebuilt, member = rebuild_source_engineering_line_member(
                    current,
                    target,
                    (0.0, 0.0),
                    (1000.0, 0.0),
                    GeometryTolerances(),
                )
                self.assertEqual(len(getattr(rebuilt, collection)), 1)
                self.assertEqual(member.selection_source, "cad_manual")
                codes = {message.code for message in rebuilt.messages}
                self.assertIn("ELEVATION_RELATION_REQUIRES_REVIEW", codes)
                self.assertNotIn(forbidden, codes)
                self.assertFalse(rebuilt.can_import)

    def test_diagnostic_replacement_is_exact_role_source_and_explicit_producer(self):
        messages = (
            ValidationMessage(
                "error", "BRACE_CENTERLINE_FAILED", "target", "brace", ("A",), (),
            ),
            ValidationMessage(
                "error", "BRACE_CENTERLINE_FAILED", "other source", "brace", ("B",), (),
            ),
            ValidationMessage(
                "error", "STRUT_CENTERLINE_FAILED", "other role", "strut", ("A",), (),
            ),
            ValidationMessage(
                "error", "ELEVATION_RELATION_REQUIRES_REVIEW", "current", "brace", ("A",), (),
            ),
            ValidationMessage(
                "error", "BRACE_UNKNOWN_GEOMETRY_TEXT", "unknown producer", "brace", ("A",), (),
            ),
        )
        current = result(messages=messages)
        target = build_source_engineering_line_target(
            current, "brace", ("A",), base_revision=0,
        )
        rebuilt, _member = rebuild_source_engineering_line_member(
            current,
            target,
            (0.0, 0.0),
            (1000.0, 0.0),
            GeometryTolerances(),
        )
        retained = {(item.role, item.source_handles, item.code) for item in rebuilt.messages}
        self.assertNotIn(("brace", ("A",), "BRACE_CENTERLINE_FAILED"), retained)
        self.assertIn(("brace", ("B",), "BRACE_CENTERLINE_FAILED"), retained)
        self.assertIn(("strut", ("A",), "STRUT_CENTERLINE_FAILED"), retained)
        self.assertIn(("brace", ("A",), "ELEVATION_RELATION_REQUIRES_REVIEW"), retained)
        self.assertIn(("brace", ("A",), "BRACE_UNKNOWN_GEOMETRY_TEXT"), retained)

    def test_existing_and_source_created_strut_share_the_same_full_rebuild(self):
        geometry = (SourceGeometry(
            "strut", "A", ((20.0, 20.0), (30.0, 30.0)), False,
            "S", "INSERT",
        ),)
        created_input = result(source_geometry=geometry)
        updated_input = result(
            struts=(strut("S1", handles=("A",)),),
            source_geometry=geometry,
        )
        created_target = build_source_engineering_line_target(
            created_input, "strut", ("A",), base_revision=0,
        )
        updated_target = build_source_engineering_line_target(
            updated_input, "strut", ("A",), base_revision=0,
        )
        created, _ = rebuild_source_engineering_line_member(
            created_input, created_target, (0.0, 0.0), (1000.0, 0.0),
            GeometryTolerances(),
        )
        updated, _ = rebuild_source_engineering_line_member(
            updated_input, updated_target, (0.0, 0.0), (1000.0, 0.0),
            GeometryTolerances(),
        )
        self.assertEqual(created.struts, updated.struts)
        self.assertEqual(created.component_associations, updated.component_associations)
        self.assertEqual(created.double_support_candidates, updated.double_support_candidates)
        self.assertEqual(created.messages, updated.messages)

    def test_connection_verdict_is_produced_after_elevation_becomes_active(self):
        root = "strut:A"
        context = ElevationContext(records=(ElevationRecord(
            root, "strut", root, "primary_support", 1000,
        ),))
        current = result(elevation_context=context)
        target = build_source_engineering_line_target(
            current, "strut", ("A",), base_revision=0,
        )
        rebuilt, _ = rebuild_source_engineering_line_member(
            current, target, (0.0, 0.0), (1000.0, 0.0),
            GeometryTolerances(),
        )
        codes = {message.code for message in rebuilt.messages}
        self.assertNotIn("ELEVATION_RELATION_REQUIRES_REVIEW", codes)
        self.assertIn("STRUT_NOT_CONNECTED", codes)

    def test_failed_block_brace_replaces_only_geometry_and_can_be_repaired_again(self):
        source = ("642",)
        current = result(
            messages=(
                ValidationMessage("error", "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE", "extent", "brace", source),
                ValidationMessage("error", "BRACE_BODY_WIDTH_TOO_SMALL", "width", "brace", source),
                ValidationMessage("error", "BRACE_CENTERLINE_FAILED", "axis", "brace", source),
                ValidationMessage("error", "ELEVATION_RELATION_REQUIRES_REVIEW", "elevation", "brace", source),
            ),
        )
        target = build_source_engineering_line_target(
            current, "brace", source, base_revision=0,
        )
        repaired, member = rebuild_source_engineering_line_member(
            current, target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
        )
        self.assertEqual(len(repaired.braces), 1)
        codes = {message.code for message in repaired.messages}
        self.assertFalse({
            "BIM_BLOCK_WHOLE_EXTENT_UNRELIABLE",
            "BRACE_BODY_WIDTH_TOO_SMALL",
            "BRACE_CENTERLINE_FAILED",
        } & codes)
        self.assertIn("ELEVATION_RELATION_REQUIRES_REVIEW", codes)
        self.assertNotIn("BRACE_NOT_CONNECTED", codes)

        update_target = build_source_engineering_line_target(
            repaired, "brace", source, base_revision=1,
        )
        readopted, updated = rebuild_source_engineering_line_member(
            repaired, update_target, (0.0, 100.0), (1000.0, 100.0),
            GeometryTolerances(),
        )
        self.assertEqual(len(readopted.braces), 1)
        self.assertEqual(updated.id, member.id)
        self.assertEqual(updated.world_start, (0.0, 100.0))

    def test_source_created_brace_uses_current_extension_limit(self):
        brace_root = "brace:A"

        def prepared(left_x, right_x):
            walers = (
                waler("W1", handles=("H1",), start=(left_x, -500.0), end=(left_x, 500.0),
                      contact_face_state="formal"),
                waler("W2", handles=("H2",), start=(right_x, -500.0), end=(right_x, 500.0),
                      contact_face_state="formal"),
            )
            records = (
                ElevationRecord(brace_root, "brace", brace_root, "brace", 1000),
                ElevationRecord("waler:H1", "waler", "waler:H1", "G", 1000),
                ElevationRecord("waler:H2", "waler", "waler:H2", "G", 1000),
            )
            return result(walers=walers, elevation_context=ElevationContext(records=records))

        within = prepared(-100.0, 1100.0)
        target = build_source_engineering_line_target(
            within, "brace", ("A",), base_revision=0,
        )
        rebuilt, member = rebuild_source_engineering_line_member(
            within, target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
        )
        self.assertEqual((member.from_waler, member.to_waler), ("W1", "W2"))
        self.assertTrue(member.has_formal_connection)

        outside = prepared(-700.0, 1700.0)
        target = build_source_engineering_line_target(
            outside, "brace", ("A",), base_revision=0,
        )
        rebuilt, member = rebuild_source_engineering_line_member(
            outside, target, (0.0, 0.0), (1000.0, 0.0), GeometryTolerances(),
        )
        self.assertFalse(member.has_formal_connection)
        self.assertIn("BRACE_NOT_CONNECTED", {message.code for message in rebuilt.messages})


class SourceEngineeringLineWorkflowTests(unittest.TestCase):
    def workflow(self):
        importer = SimpleNamespace(
            source_fingerprint="FACE",
            tolerances=GeometryTolerances(),
            layer_names=(),
        )
        return DXFReviewWorkflow(
            importer,
            "drawing.dxf",
            initial_world_result=result(),
        )

    def test_plan_is_pure_commit_accepts_blocker_and_readoption_updates_same_member(self):
        workflow = self.workflow()
        target = build_source_engineering_line_target(
            workflow.world_result, "strut", ("A",), base_revision=workflow.revision,
        )
        before_world = workflow.world_result
        before_revision = workflow.revision
        plan = workflow.plan_source_engineering_line_repair(
            target,
            (0.0, 0.0),
            (1000.0, 0.0),
            request_adoption_id="REQ:1",
        )
        self.assertIs(workflow.world_result, before_world)
        self.assertEqual(workflow.revision, before_revision)
        self.assertEqual(len(plan.world_result.struts), 1)
        self.assertFalse(plan.world_result.can_import)

        mutation = workflow.commit_source_engineering_line_repair(
            plan, request_adoption_id="REQ:1",
        )
        self.assertTrue(mutation.changed)
        self.assertEqual(workflow.revision, before_revision + 1)
        self.assertEqual(len(workflow.world_result.struts), 1)
        first_id = workflow.world_result.struts[0].id
        committed_state = workflow.__dict__.copy()
        with self.assertRaises(DXFImportError):
            workflow.commit_source_engineering_line_repair(
                plan, request_adoption_id="REQ:1",
            )
        self.assertEqual(workflow.__dict__, committed_state)

        update_target = build_source_engineering_line_target(
            workflow.world_result,
            "strut",
            ("A",),
            base_revision=workflow.revision,
        )
        update = workflow.plan_source_engineering_line_repair(
            update_target,
            (0.0, 100.0),
            (1000.0, 100.0),
            request_adoption_id="REQ:2",
        )
        workflow.commit_source_engineering_line_repair(
            update, request_adoption_id="REQ:2",
        )
        self.assertEqual(len(workflow.world_result.struts), 1)
        self.assertEqual(workflow.world_result.struts[0].id, first_id)
        self.assertEqual(workflow.world_result.struts[0].world_start, (0.0, 100.0))

    def test_stale_tampered_and_late_failure_leave_live_state_unchanged(self):
        workflow = self.workflow()
        target = build_source_engineering_line_target(
            workflow.world_result, "brace", ("A",), base_revision=workflow.revision,
        )
        plan = workflow.plan_source_engineering_line_repair(
            target,
            (0.0, 0.0),
            (1000.0, 0.0),
            request_adoption_id="REQ",
        )
        before = workflow.__dict__.copy()
        tampered = replace(
            plan,
            world_result=replace(plan.world_result, messages=()),
        )
        with self.assertRaises(DXFImportError):
            workflow.commit_source_engineering_line_repair(
                tampered, request_adoption_id="REQ",
            )
        self.assertEqual(workflow.__dict__, before)

        with patch.object(workflow, "_mutation_result", side_effect=RuntimeError("late")):
            with self.assertRaisesRegex(RuntimeError, "late"):
                workflow.commit_source_engineering_line_repair(
                    plan, request_adoption_id="REQ",
                )
        self.assertEqual(workflow.__dict__, before)

    def test_common_waler_rebuild_matches_established_source_formalization(self):
        from tests.test_dxf_waler_source_repair import result as legacy_result
        from dxf_import.waler_engineering_line_repair import (
            formalize_waler_source_engineering_line,
        )
        from dxf_import.waler_source_repair import resolve_waler_source_baseline

        current = legacy_result()
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        established = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 100.0), (1000.0, 100.0),
        )
        target = build_source_engineering_line_target(
            current, "waler", ("A",), base_revision=0,
        )
        common, _member = rebuild_source_engineering_line_member(
            current,
            target,
            (0.0, 100.0),
            (1000.0, 100.0),
            GeometryTolerances(),
        )
        self.assertEqual(common.walers, established.walers)
        self.assertEqual(common.struts, established.struts)
        self.assertEqual(common.braces, established.braces)
        self.assertEqual(common.component_associations, established.component_associations)
        self.assertEqual(common.double_support_candidates, established.double_support_candidates)
        self.assertEqual(common.messages, established.messages)


def with_current_source(current: DXFImportResult, role: str, handle: str = "A") -> DXFImportResult:
    """Current drawing facts: saved exact-source replay must prove the source still exists."""
    geometry = SourceGeometry(role, handle, ((0.0, 0.0), (1000.0, 0.0)), False, "L", "LINE")
    return replace(current, source_geometry=(*current.source_geometry, geometry))


class SourceEngineeringLinePersistenceTests(unittest.TestCase):
    def rebuild(self, current, role, handles=("A",), *, start=(0.0, 0.0), end=(1000.0, 0.0)):
        target = build_source_engineering_line_target(
            current, role, handles, base_revision=0,
        )
        return rebuild_source_engineering_line_member(
            current, target, start, end, GeometryTolerances(),
        )

    def connected_brace_base(self):
        brace_root = "brace:A"
        walers = (
            waler(
                "W1", handles=("H1",), start=(-100.0, -500.0),
                end=(-100.0, 500.0), contact_face_state="formal",
            ),
            waler(
                "W2", handles=("H2",), start=(1100.0, -500.0),
                end=(1100.0, 500.0), contact_face_state="formal",
            ),
        )
        records = (
            ElevationRecord(brace_root, "brace", brace_root, "brace", 1000),
            ElevationRecord("waler:H1", "waler", "waler:H1", "G", 1000),
            ElevationRecord("waler:H2", "waler", "waler:H2", "G", 1000),
        )
        return result(
            walers=walers,
            elevation_context=ElevationContext(records=records),
        )

    def test_canonical_intent_round_trips_waler_strut_and_both_brace_states(self):
        cases = []
        for role in ("waler", "strut"):
            rebuilt, member = self.rebuild(result(), role)
            cases.append((role, rebuilt, member, False))
        unresolved, unresolved_brace = self.rebuild(result(), "brace")
        cases.append(("brace", unresolved, unresolved_brace, False))
        connected, connected_brace = self.rebuild(self.connected_brace_base(), "brace")
        cases.append(("brace", connected, connected_brace, True))

        for role, current, member, formal_connection in cases:
            with self.subTest(role=role, formal_connection=formal_connection):
                override = next(
                    item for item in capture_manual_overrides(current)
                    if item.role == role and item.source_handles == ("A",)
                )
                row = manual_override_to_mapping(override)
                self.assertIs(row["source_engineering_line_adopted"], True)
                self.assertNotIn("waler_engineering_line_formalized", row)
                self.assertEqual(row["source_handles"], ("A",))
                self.assertEqual(row["world_start"], (0.0, 0.0))
                self.assertEqual(row["world_end"], (1000.0, 0.0))

                hydrated = manual_overrides_from_review_state({
                    "review_state_version": 2,
                    "manual_overrides": [row],
                })
                self.assertEqual(len(hydrated), 1)
                self.assertIs(hydrated[0].source_engineering_line_adopted, True)
                self.assertEqual(hydrated[0].role, role)
                self.assertEqual(hydrated[0].source_handles, ("A",))
                self.assertEqual(hydrated[0].world_start, (0.0, 0.0))
                self.assertEqual(hydrated[0].world_end, (1000.0, 0.0))

                replay_base = with_current_source(
                    self.connected_brace_base()
                    if role == "brace" and formal_connection
                    else result(),
                    role,
                )
                replayed, report = replay_manual_overrides(replay_base, hydrated)
                replayed_member = next(
                    item for item in (*replayed.walers, *replayed.struts, *replayed.braces)
                    if item.source_handles == ("A",)
                )
                expected_start = (-100.0, 0.0) if formal_connection else (0.0, 0.0)
                expected_end = (1100.0, 0.0) if formal_connection else (1000.0, 0.0)
                self.assertEqual(replayed_member.world_start, expected_start)
                self.assertEqual(replayed_member.world_end, expected_end)
                self.assertEqual(replayed_member.has_formal_connection if role == "brace" else False,
                                 formal_connection)
                self.assertEqual(len(report.preserved), 1)
                self.assertEqual(report.needs_review, ())

    def test_saved_source_replays_only_when_every_handle_exists_in_current_drawing(self):
        rebuilt, _member = self.rebuild(result(), "strut")
        override = capture_manual_overrides(rebuilt)[0]
        cases = {
            "no drawing facts": result(),
            "extra handle absent": with_current_source(result(), "strut"),
        }
        for label, current in cases.items():
            saved = (override if label == "no drawing facts"
                     else replace(override, source_handles=("A", "FFFF")))
            with self.subTest(label=label):
                replayed, report = replay_manual_overrides(current, (saved,))
                self.assertEqual(replayed.struts, ())
                self.assertEqual(len(report.needs_review), 1)
        replayed, report = replay_manual_overrides(with_current_source(result(), "strut"), (override,))
        self.assertEqual(len(replayed.struts), 1)
        self.assertEqual(report.needs_review, ())

    def test_replay_ignores_saved_display_id_and_rebuilds_current_relations(self):
        rebuilt, _member = self.rebuild(result(), "strut")
        override = replace(
            capture_manual_overrides(rebuilt)[0],
            display_id="S99",
        )
        replay_base = with_current_source(result(struts=(strut("S1", handles=("OTHER",)),)), "strut")

        replayed, report = replay_manual_overrides(replay_base, (override,))

        restored = next(item for item in replayed.struts if item.source_handles == ("A",))
        self.assertEqual(restored.id, "S2")
        self.assertNotEqual(restored.id, override.display_id)
        self.assertEqual((restored.from_waler, restored.to_waler), ("", ""))
        self.assertEqual(restored.associated_columns, ())
        self.assertFalse(restored.terminal_topology_authoritative)
        self.assertIn("ELEVATION_RELATION_REQUIRES_REVIEW",
                      {message.code for message in replayed.messages})
        self.assertEqual(len(report.preserved), 1)

    def test_exclusion_captures_canonical_intent_and_restore_reuses_replay(self):
        rebuilt, member = self.rebuild(result(), "brace")
        item = ReviewItem(
            key=f"member:brace:{member.id}",
            display_id=member.id,
            role="brace",
            status="recognized",
            member_id=member.id,
            source_handles=member.source_handles,
            source_layers=(member.source_layer,),
            source_entity_types=member.source_entity_types,
            selection_source=member.selection_source,
            problems=(),
            highest_severity="success",
        )

        excluded = excluded_source_from_review_item(item, rebuilt)
        self.assertIsNotNone(excluded.manual_override)
        self.assertIs(excluded.manual_override.source_engineering_line_adopted, True)
        serialized = excluded_source_to_mapping(excluded)
        self.assertNotIn(
            "waler_engineering_line_formalized",
            serialized["manual_override"],
        )
        hydrated = excluded_source_from_mapping(serialized)
        self.assertIsNotNone(hydrated)
        self.assertIs(hydrated.manual_override.source_engineering_line_adopted, True)

        inactive, disabled = replay_manual_overrides(
            result(excluded_sources=(hydrated,)),
            (hydrated.manual_override,),
        )
        self.assertEqual(inactive.braces, ())
        self.assertEqual(len(disabled.disabled), 1)

        restored, report = replay_manual_overrides(
            with_current_source(result(), "brace"),
            (hydrated.manual_override,),
        )
        self.assertEqual(len(restored.braces), 1)
        self.assertEqual(restored.braces[0].source_handles, ("A",))
        self.assertEqual(restored.excluded_sources, ())
        self.assertEqual(len(report.preserved), 1)

    def test_review_writer_keeps_existing_versions_and_writes_only_canonical_intent(self):
        rebuilt, _member = self.rebuild(result(), "strut")
        importer = SimpleNamespace(
            source_fingerprint="FACE",
            tolerances=GeometryTolerances(),
            layer_names=(),
        )
        workflow = DXFReviewWorkflow(
            importer,
            "drawing.dxf",
            initial_world_result=rebuilt,
        )

        state = workflow.serialize_review_state()

        self.assertEqual(PROJECT_SCHEMA_VERSION, 6)
        self.assertEqual(state["review_state_version"], 2)
        row = next(
            item for item in state["manual_overrides"]
            if item["role"] == "strut" and tuple(item["source_handles"]) == ("A",)
        )
        self.assertIs(row["source_engineering_line_adopted"], True)
        self.assertNotIn("waler_engineering_line_formalized", row)


if __name__ == "__main__":
    unittest.main()
