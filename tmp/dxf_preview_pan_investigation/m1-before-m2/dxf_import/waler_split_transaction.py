"""Workflow staging adapters for atomic Waler split and LIFO cancellation."""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, replace
from typing import Any
from uuid import uuid4

from .elevation_context import ElevationContext
from .member_elevations import ElevationRecord
from .models import DXFImportError, DXFImportResult
from .waler_identity import waler_subject_identity
from .waler_split import (
    PreSplitProtectionFacts, ProtectedDoubleSupport, ProtectedTerminalRelation,
    committed_split_facts, effective_double_supports, evidence_signature, validate_split_distance,
)
from .waler_split_operations import create_split_children, restore_last_parent, update_leaf_inputs
from .waler_split_relations import (
    RelationTransfer, rebuild_split_relations, validate_preserved_double_supports, validate_preserved_relations,
    validate_preserved_corner_relations,
    validate_preserved_forbidden_points,
)


@dataclass(frozen=True)
class PostSplitStagedFacts:
    child_subjects: tuple[str, ...]
    child_facts: tuple[PreSplitProtectionFacts, ...]
    transfers: tuple[RelationTransfer, ...]


@dataclass(frozen=True)
class PreCancelProtectionFacts:
    child_subjects: tuple[str, str]
    current_child_facts: tuple[PreSplitProtectionFacts, ...]
    effective_double_supports: tuple[ProtectedDoubleSupport, ...]
    history_signature: str
    revision: int
    source_fingerprint: str
    owner_signature: str


@dataclass(frozen=True)
class WalerSplitPlan:
    token: str
    member_id: str
    distance_mm: float
    pre: PreSplitProtectionFacts
    post: PostSplitStagedFacts
    prepared: Any
    staged_signature: str


@dataclass(frozen=True)
class WalerSplitCancelPlan:
    token: str
    pre: PreCancelProtectionFacts
    restored_parent_id: str
    prepared: Any
    staged_signature: str


def staged_projection_signature(prepared) -> str:
    return evidence_signature((asdict(prepared.world_result), asdict(prepared.result),
        prepared.member_elevations.to_data(), [asdict(item) for item in prepared.review_items],
        [asdict(record) for record in prepared.problem_records], prepared.review_confirmations,
        prepared.support_design_state.to_data() if getattr(prepared, "support_design_state", None) is not None else None))


def _context(elevations) -> ElevationContext:
    return ElevationContext(tuple(elevations.records.values()),
        source_bindings=tuple(elevations.source_bindings.items()),
        session_values=tuple(elevations.session_values.items()))


def _prepared(workflow, world, elevations, state):
    prepared = copy.copy(workflow)
    from .member_design_projection import split_design_state
    prepared.support_design_state = split_design_state(getattr(workflow, "support_design_state", None), workflow.waler_splits, state)
    prepared.world_result = replace(world, waler_splits=state, elevation_context=_context(elevations),
                                    waler_split_tolerances=workflow.importer.tolerances)
    prepared.excluded_sources = world.excluded_sources
    prepared.member_elevations = elevations
    prepared.waler_splits = state
    prepared.candidate_point_store = copy.deepcopy(workflow.candidate_point_store)
    prepared._rebuild_derived_state(rebuild_associations=False)
    return prepared


def plan_split(workflow, member_id: str, distance: Any, *, expected_baseline=None) -> WalerSplitPlan:
    workflow.require_no_pending_source_exclusions()
    if workflow.world_result is None or workflow.result is None:
        raise DXFImportError("請先完成 DXF 辨識。")
    world = workflow.world_result
    state = update_leaf_inputs(workflow.waler_splits, world)
    facts = workflow.waler_split_baseline(member_id)
    if expected_baseline is not None and expected_baseline != facts:
        raise ValueError("圍令或必要連接已變更，請關閉後重新開啟切割視窗。")
    # These checks must stay above child creation and relationship rebuilding.
    number = validate_split_distance(facts, distance, workflow.importer.tolerances.minimum_component_length_mm)
    elevations = workflow._elevation_state()
    parent = elevations.records.get(facts.parent_subject)
    if parent is None or parent.status != "active":
        raise ValueError("父段缺少有效高程紀錄，不能切割。")
    stage, state, children = create_split_children(world, facts, number, state)
    elevations.records[facts.parent_subject] = replace(parent, status="dormant", reason="切割期間保留父段高程")
    for child in children:
        key = waler_subject_identity(child)
        elevations.records[key] = replace(parent, identity=key)
    stage = replace(stage, elevation_context=_context(elevations))
    stage, transfers = rebuild_split_relations(world, stage, frozenset({facts.parent_subject}),
        frozenset(waler_subject_identity(child) for child in children), workflow.importer.tolerances)
    validate_preserved_relations(facts.required_relations, stage, transfers)
    validate_preserved_corner_relations(facts.required_corners, stage, transfers)
    validate_preserved_double_supports(facts.double_supports, stage, transfers)
    child_facts = tuple(committed_split_facts(stage, child.id, workflow.importer.tolerances,
        revision=workflow.revision, state=state) for child in children)
    validate_preserved_forbidden_points(facts.forbidden_points,
        tuple(point for child in child_facts for point in child.forbidden_points), transfers)
    for child, child_fact in zip(children, child_facts):
        if not child_fact.assessment.eligible:
            raise ValueError("切割後子段工程關係不完整：" + "；".join(child_fact.assessment.reasons))
        cut_station = child_fact.length_mm if child is children[0] else 0.0
        from bracing_optimizer.domain.waler_constraints import waler_joint_has_clearance
        if any(not waler_joint_has_clearance(cut_station, point.reference.station_mm)
               for point in child_fact.forbidden_points):
            raise ValueError("切割後的新切口距目前禁止點不足 300 mm。")
    prepared = _prepared(workflow, stage, elevations, state)
    return WalerSplitPlan(str(uuid4()), member_id, number, facts,
        PostSplitStagedFacts(tuple(waler_subject_identity(child) for child in children), child_facts, transfers), prepared,
        staged_projection_signature(prepared))


def cancel_facts(workflow) -> PreCancelProtectionFacts:
    state = update_leaf_inputs(workflow.waler_splits, workflow.world_result)
    operation = state.operations[-1]
    children = tuple(member for member in workflow.world_result.walers if waler_subject_identity(member) in operation.children)
    facts = tuple(committed_split_facts(workflow.world_result, child.id, workflow.importer.tolerances,
        revision=workflow.revision, state=state) for child in children)
    # This captures CURRENT evidence. Eligibility failures do not prohibit
    # removing an already invalid cut; only effective dependencies are protected.
    return PreCancelProtectionFacts(operation.children, facts, effective_double_supports(workflow.world_result),
                                   evidence_signature(state.to_dict()), workflow.revision,
                                   workflow.world_result.source_fingerprint,
                                   evidence_signature((workflow._elevation_state().to_data(), asdict(workflow.importer.tolerances))))


def plan_cancel(workflow) -> WalerSplitCancelPlan | None:
    workflow.require_no_pending_source_exclusions()
    if workflow.world_result is None or not workflow.waler_splits.operations:
        return None
    pre = cancel_facts(workflow)
    stage, state, parent = restore_last_parent(workflow.world_result, workflow.waler_splits)
    elevations = workflow._elevation_state()
    for identity in pre.child_subjects:
        elevations.records.pop(identity, None)
        elevations.source_bindings.pop(identity, None)
    if parent is not None:
        identity = waler_subject_identity(parent)
        record = elevations.records.get(identity)
        if record is not None and record.status == "dormant":
            elevations.records[identity] = replace(record, status="active", reason="")
        stage = replace(stage, elevation_context=_context(elevations))
        stage, transfers = rebuild_split_relations(workflow.world_result, stage, frozenset(pre.child_subjects),
            frozenset({identity}), workflow.importer.tolerances)
        required = tuple(relation for fact in pre.current_child_facts for relation in fact.required_relations)
        validate_preserved_relations(required, stage, transfers)
        validate_preserved_corner_relations(tuple(relation for fact in pre.current_child_facts for relation in fact.required_corners),
                                            stage, transfers)
        validate_preserved_double_supports(pre.effective_double_supports, stage, transfers)
    prepared = _prepared(workflow, stage, elevations, state)
    return WalerSplitCancelPlan(str(uuid4()), pre, parent.id if parent is not None else "", prepared,
                               staged_projection_signature(prepared))
