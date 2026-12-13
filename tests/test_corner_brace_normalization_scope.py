from dataclasses import FrozenInstanceError, replace
import gc
import weakref
from unittest.mock import patch

import ezdxf
from ezdxf.addons.drawing.properties import RenderContext
from ezdxf.math import Matrix44

from dxf_import.importer import DXFImporter
from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.recognition import _GeometryGroup, _Primitive
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import ExcludedSource, SourceManualOverride
from types import SimpleNamespace
import unittest

from dxf_import.corner_brace_scope import (
    _CornerBraceLeafScope,
    _CornerBraceOperationScope,
    _CornerBraceScopeDecision,
    _assess_corner_brace_scope,
)


class ScopeRecordTests(unittest.TestCase):
    def test_records_do_not_survive_operation_or_constructor_failure(self):
        def operation():
            record = _CornerBraceLeafScope("corner_brace:A", leaf_handle="A")
            reference = weakref.ref(record)
            with self.assertRaises(TypeError):
                replace(record, proofs=(("bad", {}),))
            return reference
        reference = operation()
        gc.collect()
        self.assertIsNone(reference())

    def test_missing_context_never_defaults_to_auto_only_or_proved(self):
        operation = _CornerBraceOperationScope("corner_brace:A")
        self.assertEqual("unknown", operation.authority)
        self.assertEqual("unknown", operation.elevation_status)
        self.assertFalse(operation.complete)
        decision = _CornerBraceScopeDecision(operation.root_key)
        self.assertFalse(decision.proved)
        self.assertIn("missing_operation_context", decision.reasons)

    def test_records_are_frozen_and_do_not_share_operation_state(self):
        first = _CornerBraceOperationScope("corner_brace:A")
        second = replace(first, authority="protected", protected_references=(("manual", "A"),))
        with self.assertRaises(FrozenInstanceError):
            first.authority = "auto-only"
        self.assertEqual("unknown", first.authority)
        self.assertEqual("protected", second.authority)
        self.assertIsNot(first, second)

    def test_nested_mutable_payloads_and_live_objects_are_rejected(self):
        for constructor, kwargs in (
            (_CornerBraceLeafScope, {"instance_path": ["A"]}),
            (_CornerBraceLeafScope, {"style": (("bad", {}),)}),
            (_CornerBraceOperationScope, {"protected_references": (("manual", object()),)}),
            (_CornerBraceScopeDecision, {"proofs": []}),
        ):
            with self.subTest(constructor=constructor, kwargs=kwargs):
                with self.assertRaises(TypeError):
                    constructor("corner_brace:A", **kwargs)


class LeafProducerTests(unittest.TestCase):
    @staticmethod
    def fixture():
        document = ezdxf.new("R2010")
        document.layers.add("S-BEAM", color=3, lineweight=50)
        leaf = document.blocks.new("LEAF")
        line = leaf.add_line((0, 0, 0), (600, 0, 0),
                             dxfattribs={"layer": "0", "color": 0, "lineweight": -2,
                                         "linetype": "BYBLOCK"})
        middle = document.blocks.new("MIDDLE")
        inner = middle.add_blockref("LEAF", (20, 30, 2),
                                    dxfattribs={"layer": "0", "color": 0, "rotation": 15})
        root = document.modelspace().add_blockref("MIDDLE", (1000, 2000, 5),
                dxfattribs={"layer": "S-BEAM", "color": 1, "rotation": 30,
                            "xscale": -2, "yscale": 2})
        return document, root, inner, line

    @staticmethod
    def extract(document, entity, *, metadata=True, importer=None, usages=None):
        importer = importer or DXFImporter("unused.dxf")
        importer._document = document
        handle = str(entity.dxf.handle)
        group = _GeometryGroup("corner_brace:"+handle, "corner_brace", "S-BEAM",
                               [], {handle}, set(), [], root_handle=handle,
                               root_entity_type=entity.dxftype())
        debug, geometry, leaves = [], [], []
        kwargs = ({"_scope_leaves": leaves, "_scope_resolver": RenderContext(document),
                   "_scope_usages": usages or {"S-BEAM": "corner_brace"}} if metadata else {})
        importer._extract_entity(entity, group, debug, geometry, handle, **kwargs)
        return group, tuple(debug), tuple(geometry), tuple(e for _, e in leaves)

    def test_nested_layer_style_instance_lineage_and_transform(self):
        document, root, inner, line = self.fixture()
        group, debug, geometry, scopes = self.extract(document, root)
        original = self.extract(document, root, metadata=False)
        self.assertEqual((group, debug, geometry), original[:3])
        scope, = scopes
        self.assertEqual((root.dxf.handle, inner.dxf.handle, line.dxf.handle), scope.instance_path)
        self.assertEqual("S-BEAM", scope.effective_layer)
        self.assertEqual("corner_brace", scope.usage)
        self.assertEqual("corner_brace", scope.role)
        self.assertEqual("#ff0000", dict(scope.style)["color"].lower())
        self.assertTrue(scope.visible)
        self.assertEqual((), scope.issues)
        world_insert = next(root.virtual_entities())
        self.assertEqual(tuple(world_insert.matrix44()), scope.transform)
        matrix = Matrix44(scope.transform)
        transformed = matrix.transform(line.dxf.end)
        self.assertAlmostEqual(geometry[0].points[-1][0], transformed.x, places=8)
        self.assertAlmostEqual(geometry[0].points[-1][1], transformed.y, places=8)
        self.assertEqual((7.0, 7.0), scope.world_z)

    def test_explicit_and_bylayer_styles_are_not_placeholders(self):
        document, root, _, line = self.fixture()
        line.dxf.color = 256
        line.dxf.lineweight = -1
        line.dxf.linetype = "BYLAYER"
        scope, = self.extract(document, root)[3]
        self.assertEqual("#00ff00", dict(scope.style)["color"].lower())
        self.assertIn("color=256", dict(scope.proofs)["style"])
        line.dxf.color = 4
        explicit, = self.extract(document, root)[3]
        self.assertNotEqual(scope.style, explicit.style)
        self.assertIn("color=4", dict(explicit.proofs)["style"])

    def test_visibility_and_unresolved_layer_are_described_not_filtered(self):
        document, root, _, line = self.fixture()
        line.dxf.invisible = 1
        hidden = self.extract(document, root)
        self.assertFalse(hidden[3][0].visible)
        self.assertEqual(1, len(hidden[2]))
        line.dxf.invisible = 0
        document.layers.get("S-BEAM").off()
        self.assertFalse(self.extract(document, root)[3][0].visible)
        document.layers.get("S-BEAM").on()
        document.layers.get("S-BEAM").freeze()
        self.assertFalse(self.extract(document, root)[3][0].visible)
        document.layers.get("S-BEAM").thaw()
        line.dxf.layer = "MISSING_LAYER"
        unresolved = self.extract(document, root)
        self.assertIn("metadata_conflict", unresolved[3][0].issues)
        self.assertEqual(unresolved[:3], self.extract(document, root, metadata=False)[:3])

    def test_reused_definition_has_distinct_instance_path(self):
        document, root, _, _ = self.fixture()
        other = document.modelspace().add_blockref("MIDDLE", (1000, 2000, 5),
                                                  dxfattribs={"layer": "S-BEAM"})
        first, = self.extract(document, root)[3]
        second, = self.extract(document, other)[3]
        self.assertEqual(first.leaf_handle, second.leaf_handle)
        self.assertNotEqual(first.instance_path, second.instance_path)

    def test_explicit_child_usage_and_dashed_style_are_not_root_defaults(self):
        document,root,_,line=self.fixture()
        document.layers.add("OTHER",color=4)
        line.dxf.layer="OTHER"
        scope,=self.extract(document,root,usages={"S-BEAM":"corner_brace","OTHER":"brace"})[3]
        self.assertEqual("OTHER",scope.effective_layer)
        self.assertEqual("brace",scope.role)
        document.linetypes.add("SCOPE_DASH",pattern=[0.6,0.3,-0.3])
        line.dxf.linetype="SCOPE_DASH"
        scope,=self.extract(document,root,usages={"S-BEAM":"corner_brace","OTHER":"brace"})[3]
        self.assertNotIn("style_unresolved",scope.issues)
        self.assertEqual('SCOPE_DASH', dict(scope.style)['linetype'])
        self.assertNotEqual('()', dict(scope.style)['pattern'])
        self.assertEqual('brace', scope.role)  # Style does not erase actual usage.

    def test_minsert_instance_coverage_is_unproved_without_expanding_more_geometry(self):
        document,root,_,_=self.fixture()
        root.dxf.column_count=2
        root.dxf.column_spacing=1000
        current=self.extract(document,root)
        self.assertIn("leaf_path_unproved",current[3][0].issues)
        self.assertEqual(current[:3],self.extract(document,root,metadata=False)[:3])

    def test_metadata_exception_does_not_change_geometry_or_debug(self):
        document, root, _, _ = self.fixture()
        baseline = self.extract(document, root, metadata=False)
        with patch.object(DXFImporter, "_corner_brace_leaf_scope", side_effect=RuntimeError("metadata")):
            current = self.extract(document, root)
        self.assertEqual(baseline[:3], current[:3])
        self.assertIn("metadata_conflict", current[3][0].issues)

    def test_existing_geometry_exception_is_not_hidden_by_metadata(self):
        document, root, _, _ = self.fixture()
        with patch("dxf_import.importer._point", side_effect=ValueError("geometry")):
            before = self.extract(document, root, metadata=False)
            after = self.extract(document, root)
        self.assertEqual(before[:3], after[:3])
        self.assertEqual("error", after[1][-1].status)

    def test_missing_lineage_clipping_and_nonplanar_z_remain_unproved(self):
        document, root, _, line = self.fixture()
        root.new_extension_dict()
        self.assertIn("visibility_unresolved", self.extract(document, root)[3][0].issues)
        line.dxf.end = (600, 0, 1)
        self.assertIn("transform_or_z_unproved", self.extract(document, root)[3][0].issues)
        orphan = ezdxf.entities.Line.new(dxfattribs={"start": (0, 0), "end": (600, 0)})
        group = _GeometryGroup("corner_brace:A", "corner_brace", "S-BEAM", [], {"A"}, set(), [], root_handle="A")
        importer = DXFImporter("unused.dxf"); importer._document = document
        scope = importer._corner_brace_leaf_scope(orphan, group, (), RenderContext(document), {"S-BEAM": "corner_brace"})
        self.assertIn("leaf_path_unproved", scope.issues)


class WorkflowScopeTests(unittest.TestCase):
    def fixture(self):
        document, root, _, _ = LeafProducerTests.fixture()
        importer = DXFImporter("unused.dxf")
        importer._document = document
        importer._source_fingerprint = "F"*64
        workflow = DXFReviewWorkflow(importer, importer.file_path)
        return workflow, root

    def snapshot(self, workflow, context=None, exclusions=(), overrides=()):
        return workflow._corner_brace_scope_context({"S-BEAM": "corner_brace"},
            context or ElevationContext(fresh=True), exclusions, overrides)

    def test_complete_fresh_snapshot_has_explicit_owner_not_drawing_z(self):
        workflow, root = self.fixture()
        result, = self.snapshot(workflow)
        self.assertTrue(result.complete)
        self.assertEqual("auto-only", result.authority)
        self.assertEqual("corner_brace:"+root.dxf.handle, result.elevation_owner)
        self.assertIn("explicit ElevationContext.fresh", dict(result.proofs)["elevation"])
        self.assertEqual("active", result.activity)
        unknown, = self.snapshot(workflow, ElevationContext())
        self.assertIsNone(unknown.elevation_owner)
        self.assertEqual("unknown", unknown.elevation_status)

    def test_elevation_records_are_protected_and_keep_original_owner_status(self):
        workflow, root = self.fixture()
        identity = "corner_brace:"+root.dxf.handle
        record = ElevationRecord(identity=identity, source_identity=identity, role="corner_brace",
                                 group="primary_support", value_mm=1375, status="requires_review", reason="original")
        result, = self.snapshot(workflow, ElevationContext(records=(record,)))
        self.assertEqual("protected", result.authority)
        self.assertEqual("requires_review", result.elevation_status)
        self.assertEqual(record.identity, result.elevation_owner)
        self.assertEqual(1375, record.value_mm)
        self.assertEqual("original", record.reason)

    def test_conflicting_or_missing_initial_elevation_is_not_last_write_wins(self):
        workflow,root=self.fixture()
        identity="corner_brace:"+root.dxf.handle
        for values in (((identity,1375),(identity,2000)),((identity,None),),((identity,True),)):
            with self.subTest(values=values):
                decision,=self.snapshot(workflow,ElevationContext(initial_source_values=values))
                self.assertIsNone(decision.elevation_owner)
                self.assertEqual("unknown",decision.elevation_status)
                self.assertIn("metadata_conflict",decision.issues)

    def test_manual_pending_excluded_and_confirmation_never_become_auto_only(self):
        workflow, root = self.fixture()
        identity = "corner_brace:"+root.dxf.handle
        override = SourceManualOverride("corner_brace", (root.dxf.handle,), has_material_spec=True, material_spec="original")
        decision, = self.snapshot(workflow, overrides=(override,))
        self.assertEqual("protected", decision.authority)
        excluded = ExcludedSource("corner_brace", (root.dxf.handle,), manual_override=override)
        decision, = self.snapshot(workflow, exclusions=(excluded,))
        self.assertEqual("excluded", decision.activity)
        self.assertEqual("protected", decision.authority)
        workflow.review_confirmations = {identity:"original-signature"}
        decision, = self.snapshot(workflow)
        self.assertEqual("protected", decision.authority)
        workflow.review_confirmations.clear()
        # Reading the public draft property could mutate it: inspect the backing facts only.
        draft = SimpleNamespace(identities=(identity,), state="original")
        workflow._pending_source_exclusion_draft = draft
        decision, = self.snapshot(workflow)
        self.assertEqual("protected", decision.authority)
        self.assertEqual("original", draft.state)

    def test_malformed_saved_reference_keeps_authority_unknown(self):
        workflow, _ = self.fixture()
        workflow.initial_state_matches_source = True
        workflow.initial_state = {"manual_overrides": [None]}
        decision, = self.snapshot(workflow)
        self.assertFalse(decision.complete)
        self.assertEqual("unknown", decision.authority)
        self.assertEqual({"manual_overrides": [None]}, workflow.initial_state)

    def test_saved_nested_repair_references_protect_referenced_root(self):
        workflow,root=self.fixture()
        other=workflow.importer.document.modelspace().add_line((0,0),(600,0),dxfattribs={"layer":"S-BEAM"})
        workflow.initial_state_matches_source=True
        workflow.initial_state={"manual_overrides":[{"role":"corner_brace","source_handles":[root.dxf.handle],
            "corner_brace_repair":{"subject_key":{"source_handles":[root.dxf.handle]},
                "automatic_primary_references":[{"subject_key":{"source_handles":[other.dxf.handle]}}]}}]}
        decisions=self.snapshot(workflow)
        self.assertTrue(all(d.authority=="protected" for d in decisions))
        workflow.initial_state["manual_overrides"][0]["corner_brace_repair"]["automatic_primary_references"]=[None]
        decisions=self.snapshot(workflow)
        other_decision=next(d for d in decisions if d.source_handles==(other.dxf.handle,))
        self.assertEqual("unknown",other_decision.authority)
        self.assertFalse(other_decision.complete)

    def test_reference_reaching_no_current_root_leaves_every_root_unchanged(self):
        # Y29: a confirmed CornerBrace layer re-mapped to another usage; its
        # confirmations now name existing non-CornerBrace sources only.
        workflow, root = self.fixture()
        off = workflow.importer.document.modelspace().add_line((0, 0), (600, 0), dxfattribs={"layer": "OTHER"})
        baseline, = self.snapshot(workflow)
        workflow.review_confirmations = {"corner_brace:" + off.dxf.handle: "original-signature"}
        decision, = self.snapshot(workflow)
        self.assertEqual(baseline, decision)
        self.assertTrue(decision.complete)
        self.assertEqual("auto-only", decision.authority)

    def test_partial_reference_makes_only_the_reached_root_unknown(self):
        workflow, root = self.fixture()
        msp = workflow.importer.document.modelspace()
        peer = msp.add_line((0, 0), (600, 0), dxfattribs={"layer": "S-BEAM"})
        off = msp.add_line((0, 0), (600, 0), dxfattribs={"layer": "OTHER"})
        override = SourceManualOverride("corner_brace", (root.dxf.handle, off.dxf.handle), has_material_spec=True)
        decisions = {d.source_handles: d for d in self.snapshot(workflow, overrides=(override,))}
        reached = decisions[(root.dxf.handle,)]
        self.assertFalse(reached.complete)
        self.assertEqual("protected", reached.authority)
        self.assertEqual("", dict(reached.proofs)["authority"])
        untouched = decisions[(peer.dxf.handle,)]
        self.assertTrue(untouched.complete)
        self.assertEqual("auto-only", untouched.authority)

    def test_reference_to_unlocatable_source_keeps_whole_review_unknown(self):
        workflow, root = self.fixture()
        workflow.review_confirmations = {"corner_brace:FFFFFF": "original-signature"}
        decision, = self.snapshot(workflow)
        self.assertFalse(decision.complete)
        self.assertEqual("unknown", decision.authority)

    def test_nonunique_manual_target_and_conflicting_binding_are_not_guessed(self):
        workflow, root = self.fixture()
        other = workflow.importer.document.modelspace().add_line((0, 0), (600, 0), dxfattribs={"layer":"S-BEAM"})
        override = SourceManualOverride("corner_brace", (root.dxf.handle,other.dxf.handle), has_material_spec=True)
        decisions = self.snapshot(workflow, overrides=(override,))
        self.assertEqual(2, len(decisions))
        self.assertTrue(all(d.authority=="protected" and "partition_nonunique" in d.issues for d in decisions))
        identity = "corner_brace:"+root.dxf.handle
        context = ElevationContext(source_bindings=((identity,"corner_brace:X"),(identity,"corner_brace:Y")))
        root_decision = next(d for d in self.snapshot(workflow,context) if d.root_key==identity)
        self.assertIn("metadata_conflict", root_decision.issues)

    def test_snapshot_and_metadata_helper_failure_do_not_modify_workflow(self):
        workflow, _ = self.fixture()
        before = dict(workflow.__dict__)
        first = self.snapshot(workflow)
        second = self.snapshot(workflow)
        self.assertEqual(first,second)
        self.assertIsNot(first,second)
        self.assertEqual(before,workflow.__dict__)

    def test_staged_convert_forwards_context_and_helper_failure_is_named_without_publication(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        workflow, _ = self.fixture()
        document = workflow.importer.document
        for layer in ("WALER", "STRUT"):
            document.layers.add(layer)
        document.modelspace().add_line((0,-1000),(2000,-1000),dxfattribs={"layer":"WALER"})
        document.modelspace().add_line((500,0),(500,1000),dxfattribs={"layer":"STRUT"})
        roles={"S-BEAM":"corner_brace","WALER":"waler","STRUT":"strut"}
        original_convert=workflow.importer.convert
        with patch.object(workflow.importer,"convert",wraps=original_convert) as forwarding:
            workflow.recognize(roles)
        context=forwarding.call_args.kwargs["_corner_brace_scope_context"]
        self.assertEqual(1,len(context))
        self.assertTrue(context[0].complete)
        self.assertEqual("auto-only",context[0].authority)
        other=DXFReviewWorkflow(workflow.importer,workflow.file_path)
        before = dict(other.__dict__)
        with patch.object(other,"_corner_brace_scope_context",side_effect=RuntimeError("metadata")), \
                patch.object(_CornerBraceRecognitionOperation, 'candidates',
                             _CornerBraceRecognitionOperation._stage_source_candidates), \
                patch('dxf_import.recognition._corner_brace_candidates_from_group',
                      side_effect=AssertionError('metadata failure cannot retry old recognizer')):
            staged, _ = other._recognize_staged((), layer_roles=roles)
        self.assertEqual(before, other.__dict__)
        self.assertIsNone(other.world_result)
        self.assertEqual((), staged.corner_braces)
        messages = tuple(m for m in staged.messages if m.code == 'CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED')
        self.assertEqual(1, len(messages))
        self.assertIn('missing_operation_context', messages[0].message)
        self.assertEqual(workflow.world_result.source_geometry, staged.source_geometry)
        self.assertFalse(staged.can_import)


class ScopeCarrierTests(unittest.TestCase):
    def test_old_constructor_equality_repr_geometry_and_order_are_unchanged(self):
        primitive = _Primitive([(0.0,-0.0),(600.0,0.0)],False,"LINE","A")
        metadata = _CornerBraceLeafScope("corner_brace:A",leaf_handle="A")
        described = replace(primitive,scope_evidence=metadata)
        self.assertEqual(primitive,described)
        self.assertEqual(repr(primitive),repr(described))
        self.assertEqual(primitive.segments(),described.segments())
        group = _GeometryGroup("corner_brace:A","corner_brace","S-BEAM",[primitive],{"A"},{"LINE"},[])
        changed = replace(group,scope_evidence=_CornerBraceScopeDecision(group.key))
        self.assertEqual(group,changed)
        self.assertEqual(repr(group),repr(changed))
        self.assertIs(primitive.points,described.points)

    def test_geometry_groups_carry_leaf_facts_without_altering_catalogue(self):
        document,root,_,_=LeafProducerTests.fixture()
        importer=DXFImporter("unused.dxf");importer._document=document
        debug,geometry=[],[]
        groups=importer._geometry_groups("corner_brace","S-BEAM",(root,),debug,geometry,
                                        _scope_usages={"S-BEAM":"corner_brace"})
        self.assertIsNotNone(groups[0].primitives[0].scope_evidence)
        self.assertEqual(groups[0].key,groups[0].primitives[0].scope_evidence.root_key)
        legacy=LeafProducerTests.extract(document,root,metadata=False)
        self.assertEqual(tuple(debug),legacy[1])
        self.assertEqual(tuple(geometry),legacy[2])
        self.assertEqual(groups[0],legacy[0])


class ScopeEligibilityTests(unittest.TestCase):
    def fixture(self):
        workflow,root=WorkflowScopeTests().fixture()
        contexts=WorkflowScopeTests().snapshot(workflow)
        importer=workflow.importer
        group,=importer._geometry_groups("corner_brace","S-BEAM",(root,),[],[],
                                         _scope_usages={"S-BEAM":"corner_brace"})
        return workflow,group,contexts

    @staticmethod
    def assess(group,contexts):
        return _assess_corner_brace_scope(group.key,tuple(sorted(group.handles)),
            tuple(p.scope_evidence for p in group.primitives),contexts)

    def test_complete_proof_from_real_producers_is_positive(self):
        _,group,contexts=self.fixture()
        decision=self.assess(group,contexts)
        self.assertTrue(decision.proved,decision.reasons)
        self.assertEqual((),decision.reasons)
        self.assertEqual(1,len(decision.partitions))
        self.assertTrue(all(source for _,source in decision.proofs))

    def test_none_empty_and_duplicate_context_never_prove_scope(self):
        _,group,contexts=self.fixture()
        for context in (None,(),(contexts[0],contexts[0])):
            with self.subTest(context=context):
                decision=self.assess(group,context)
                self.assertFalse(decision.proved)
                self.assertIn("missing_operation_context",decision.reasons)

    def test_each_missing_leaf_proof_prevents_proved(self):
        _,group,contexts=self.fixture()
        leaf=group.primitives[0].scope_evidence
        for key,_ in leaf.proofs:
            with self.subTest(key=key):
                group.primitives[0].scope_evidence=replace(leaf,proofs=tuple(p for p in leaf.proofs if p[0]!=key))
                self.assertFalse(self.assess(group,contexts).proved)

    def test_each_unknown_protected_or_excluded_context_is_fallback(self):
        _,group,contexts=self.fixture()
        original=contexts[0]
        cases=(
            ({"complete":False},"missing_operation_context"),
            ({"authority":"unknown"},"authority_unknown"),
            ({"authority":"protected"},"protected_authority"),
            ({"protected_references":(("pending","old target"),)},"protected_authority"),
            ({"target_owners":("manual target",)},"protected_authority"),
            ({"activity":"excluded"},"excluded_source_owner"),
            ({"activity":"unknown"},"source_activity_unproved"),
            ({"activity_owner":None},"source_activity_unproved"),
            ({"elevation_owner":None},"elevation_owner_unproved"),
            ({"elevation_status":"requires_review"},"elevation_status_unproved"),
            ({"issues":("partition_nonunique",)},"partition_nonunique"),
        )
        for kwargs,reason in cases:
            with self.subTest(kwargs=kwargs):
                decision=self.assess(group,(replace(original,**kwargs),))
                self.assertFalse(decision.proved)
                self.assertIn(reason,decision.reasons)

    def test_metadata_conflicts_are_not_last_write_wins(self):
        _,group,contexts=self.fixture()
        leaf=group.primitives[0].scope_evidence
        group.primitives[0].scope_evidence=replace(leaf,proofs=(*leaf.proofs,("style","different producer")))
        decision=self.assess(group,contexts)
        self.assertFalse(decision.proved)
        self.assertIn("metadata_conflict",decision.reasons)
        group.primitives[0].scope_evidence=leaf
        context=replace(contexts[0],proofs=(*contexts[0].proofs,("authority","different owner")))
        self.assertIn("metadata_conflict",self.assess(group,(context,)).reasons)

    def test_missing_copied_or_constituent_metadata_cannot_promote_root(self):
        _,group,contexts=self.fixture()
        leaf=group.primitives[0].scope_evidence
        missing=replace(group.primitives[0],scope_evidence=None)
        group.primitives.append(missing)
        decision=self.assess(group,contexts)
        self.assertFalse(decision.proved)
        self.assertIn("leaf_path_unproved",decision.reasons)
        group.primitives.pop()
        foreign=replace(group.primitives[0],scope_evidence=replace(leaf,root_key="corner_brace:OTHER"))
        mixed=replace(group,primitives=[*group.primitives,foreign],constituent_groups=(group,))
        self.assertFalse(self.assess(mixed,contexts).proved)
        self.assertEqual(1,len(group.primitives))

    def test_no_none_layer_geometry_or_z_substitutes_for_scope(self):
        _,group,contexts=self.fixture()
        leaf=group.primitives[0].scope_evidence
        for kwargs in ({"effective_layer":None},{"usage":None},{"role":"strut"},
                       {"style":(("color","BYLAYER"),)},{"visible":None},
                       {"visible":False},{"transform":()},{"world_z":()},
                       {"world_z":(0.0,1.0)},{"instance_path":("OTHER",leaf.leaf_handle)}):
            with self.subTest(kwargs=kwargs):
                group.primitives[0].scope_evidence=replace(leaf,**kwargs)
                self.assertFalse(self.assess(group,contexts).proved)

    def test_entity_order_and_signed_zero_preserve_proof_projection(self):
        _,group,contexts=self.fixture()
        leaf=group.primitives[0].scope_evidence
        other=replace(leaf,world_z=(-0.0,-0.0))
        first=replace(leaf,world_z=(0.0,0.0))
        group.primitives=[replace(group.primitives[0],scope_evidence=first),
                          replace(group.primitives[0],scope_evidence=other)]
        before=self.assess(group,contexts)
        group.primitives.reverse()
        after=self.assess(group,contexts)
        self.assertTrue(before.proved,before.reasons)
        self.assertEqual(before,after)

    def test_distinct_visibility_style_elevation_plane_and_usage_keep_partitions(self):
        _,group,contexts=self.fixture()
        primitive=group.primitives[0];leaf=primitive.scope_evidence
        for kwargs in ({"visible":False},{"effective_layer":"OTHER"},{"usage":"brace"},
                       {"world_z":(17.0,17.0)},{"style":tuple((k,"#123456" if k=="color" else v) for k,v in leaf.style)}):
            with self.subTest(kwargs=kwargs):
                changed=replace(primitive,scope_evidence=replace(leaf,**kwargs))
                group.primitives=[primitive,changed]
                decision=self.assess(group,contexts)
                self.assertFalse(decision.proved)
                self.assertEqual(2,len(decision.partitions))
                self.assertIn("distinct_scope_partitions",decision.reasons)

    def test_proved_unknown_and_protected_all_enter_the_same_unified_core(self):
        workflow,group,contexts=self.fixture()
        document=workflow.importer.document
        for layer in ("WALER","STRUT"):document.layers.add(layer)
        document.modelspace().add_line((0,-1000),(2000,-1000),dxfattribs={"layer":"WALER"})
        document.modelspace().add_line((500,0),(500,1000),dxfattribs={"layer":"STRUT"})
        roles={"WALER":"waler","STRUT":"strut","S-BEAM":"corner_brace"}
        import dxf_import.corner_brace_recognition as core
        import dxf_import.recognition as recognition
        results=[]; routes=[]
        cases=(
            (contexts, ()),
            ((replace(contexts[0],authority="unknown"),),
             ("CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED",)),
            ((replace(contexts[0],authority="protected",
                      target_owners=("saved-body-owner",)),),
             ("CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED",)),
        )
        for context, expected_messages in cases:
            with self.subTest(context=context), \
                    _CornerBraceReplayOperation(
                        source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                    _CornerBraceRecognitionOperation(owner,context) as operation, \
                    patch.object(core,"_build_canonical_geometry",
                                 wraps=core._build_canonical_geometry) as build, \
                    patch.object(recognition,"_corner_brace_candidates_from_group",
                                 side_effect=AssertionError("retired recognizer forbidden")) as retired:
                result=workflow.importer.convert(
                    layer_roles=roles,
                    _corner_brace_scope_context=context,
                    _corner_brace_trace_sink=owner,
                    _corner_brace_routes=operation,
                )
                route,=operation.canonical
                self.assertEqual("canonical",route.route)
                self.assertEqual(1,route.canonical_calls)
                self.assertGreaterEqual(build.call_count,1)
                retired.assert_not_called()
                self.assertEqual(expected_messages,tuple(
                    message.code for message in result.messages
                    if message.code=="CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED"
                ))
                results.append(result)
                routes.append(route)
        reference=results[0]
        for result in results[1:]:
            self.assertEqual(reference.source_geometry,result.source_geometry)
            self.assertEqual(reference.corner_brace_body_evidence,
                             result.corner_brace_body_evidence)
            self.assertEqual(reference.corner_braces,result.corner_braces)
            self.assertEqual(reference.corner_brace_connections,
                             result.corner_brace_connections)
        self.assertEqual([True,False,False],[route.proof.original.proved
            if hasattr(route.proof,"original") else route.proof.proved for route in routes])
        self.assertNotIn("scope_evidence",str(reference.to_debug_dict()))


if __name__ == "__main__":
    unittest.main()
