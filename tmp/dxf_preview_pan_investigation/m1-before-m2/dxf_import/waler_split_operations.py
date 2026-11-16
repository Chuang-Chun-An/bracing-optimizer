"""Pure construction of split leaves and their owned, replayable inputs."""

from __future__ import annotations

import math
from dataclasses import replace
from uuid import uuid4

from .models import DXFImportResult, SourceManualOverride, Waler, WalerContactReviewState
from .waler_identity import WalerSubjectKey, waler_subject_identity
from .waler_split import PreSplitProtectionFacts, split_point, world_line
from .waler_split_state import WalerNodeInput, WalerRootEvidence, WalerSplitOperation, WalerSplitState


def capture_node_input(result: DXFImportResult, member: Waler) -> WalerNodeInput:
    review = next((item for item in result.waler_contact_reviews if item.waler_id == member.id), None)
    return WalerNodeInput(waler_subject_identity(member), *world_line(member), member.material_spec,
        member.material_spec_source, member.selection_source, member.contact_face_state,
        member.engineering_line_authority, member.source_width, member.source_width_state,
        review.baseline_contact_start if review else None, review.baseline_contact_end if review else None,
        review.support_normal_world if review else None,
        review.original_backfill_mm if review else None, review.adopted_backfill_mm if review else None,
        review.original_waler_width_mm if review else None, review.adopted_waler_width_mm if review else None,
        review.waler_outer_start if review else None, review.waler_outer_end if review else None,
        review.continuous_wall_inner_start if review else None, review.continuous_wall_inner_end if review else None,
        review.continuous_wall_source_handle if review else "", review.backfill_recognition_method if review else "")


def update_leaf_inputs(state: WalerSplitState, result: DXFImportResult) -> WalerSplitState:
    if not state.operations:
        return state
    inputs = {node.subject: node for node in state.node_inputs}
    for member in result.walers:
        key = waler_subject_identity(member)
        if key in state.active_subjects:
            inputs[key] = capture_node_input(result, member)
    return replace(state, node_inputs=tuple(inputs.values()))


def _line_member(member: Waler, start, end, **changes) -> Waler:
    return replace(member, start=start, end=end, world_start=start, world_end=end,
                   local_start=start, local_end=end, candidate_points=(), line_candidates=(),
                   selected_candidate_id="", selected_start_point_id="", selected_end_point_id="",
                   recommended_start_point_id="", recommended_end_point_id="", **changes)


def _interpolate(start, end, ratio):
    return (start[0] + (end[0] - start[0]) * ratio, start[1] + (end[1] - start[1]) * ratio)


def create_split_children(
    result: DXFImportResult, facts: PreSplitProtectionFacts, distance_mm: float,
    state: WalerSplitState, *, operation: WalerSplitOperation | None = None,
) -> tuple[DXFImportResult, WalerSplitState, tuple[Waler, Waler]]:
    """Gate 2 factory. Caller must finish both pre-mutation gates first."""
    parent = next(member for member in result.walers if waler_subject_identity(member) == facts.parent_subject)
    state = update_leaf_inputs(state, result)
    inputs = {node.subject: node for node in state.node_inputs}
    inputs[facts.parent_subject] = capture_node_input(result, parent)
    roots = {root.root_source_key: root for root in state.roots}
    if facts.root_source_key not in roots:
        from .member_elevations import member_group
        original = tuple(member for role, member in result.source_member_catalogue if role == "waler"
                         and waler_subject_identity(member) == facts.root_source_key)
        source_line = world_line(original[0]) if len(original) == 1 else world_line(parent)
        roots[facts.root_source_key] = WalerRootEvidence(facts.root_source_key, facts.source_fingerprint,
            *source_line, parent.source_layer, member_group(result, "waler", parent) or "")
    if operation is None:
        subjects = (WalerSubjectKey.fresh(facts.root_source_key), WalerSubjectKey.fresh(facts.root_source_key))
        operation = WalerSplitOperation(str(uuid4()), facts.source_fingerprint, facts.root_source_key,
            facts.parent_subject, tuple(subject.node_id for subject in subjects), distance_mm,
            facts.parent_subject, facts.parent_subject)
    else:
        subjects = tuple(WalerSubjectKey(operation.root_source_key, node) for node in operation.child_node_ids)
        if (operation.target_subject != facts.parent_subject or operation.distance_mm != distance_mm
                or operation.source_fingerprint != facts.source_fingerprint):
            raise ValueError("保存的切割操作與已驗證父段不一致。")
    cut = split_point(facts, distance_mm)
    used = {member.id for collection in (result.walers, result.struts, result.braces, result.columns, result.beams, result.corner_braces)
            for member in collection}
    identifiers = []
    for suffix in ("A", "B"):
        identifier = parent.id + suffix
        while identifier in used:
            identifier += suffix
        used.add(identifier)
        identifiers.append(identifier)
    children = tuple(_line_member(parent, *line, id=identifier, split_subject=subject)
        for line, identifier, subject in zip(((facts.parent_line[0], cut), (cut, facts.parent_line[1])), identifiers, subjects))
    old_review = next((review for review in result.waler_contact_reviews if review.waler_id == parent.id), None)
    reviews = tuple(review for review in result.waler_contact_reviews if review.waler_id != parent.id)
    if old_review is not None:
        ratio = distance_mm / facts.length_mm
        baseline_cut = _interpolate(old_review.baseline_contact_start, old_review.baseline_contact_end, ratio)
        def physical_interval(start, end, index):
            if start is None or end is None:
                return start, end
            middle = _interpolate(start, end, ratio)
            return (start, middle) if index == 0 else (middle, end)
        for index, (child, line) in enumerate(zip(children,
                ((old_review.baseline_contact_start, baseline_cut), (baseline_cut, old_review.baseline_contact_end)))):
            outer = physical_interval(old_review.waler_outer_start, old_review.waler_outer_end, index)
            wall = physical_interval(old_review.continuous_wall_inner_start, old_review.continuous_wall_inner_end, index)
            reviews += (replace(old_review, waler_id=child.id, baseline_contact_start=line[0], baseline_contact_end=line[1],
                waler_outer_start=outer[0], waler_outer_end=outer[1],
                continuous_wall_inner_start=wall[0], continuous_wall_inner_end=wall[1]),)
    stage = replace(result, walers=tuple(child for member in result.walers
        for child in (children if member is parent else (member,))), waler_contact_reviews=reviews)
    for child in children:
        inputs[waler_subject_identity(child)] = capture_node_input(stage, child)
    next_state = WalerSplitState((*state.operations, operation), tuple(roots.values()), tuple(inputs.values()))
    stage = replace(stage, waler_splits=next_state)
    return stage, next_state, children


def apply_node_input(result: DXFImportResult, member: Waler, node: WalerNodeInput) -> DXFImportResult:
    if waler_subject_identity(member) != node.subject:
        raise ValueError("節點輸入與目標圍令不同。")
    replacement = _line_member(member, node.start, node.end, material_spec=node.material_spec,
        material_spec_source=node.material_spec_source, selection_source=node.selection_source,
        contact_face_state=node.contact_face_state, engineering_line_authority=node.engineering_line_authority,
        source_width=node.source_width, source_width_state=node.source_width_state)
    reviews = tuple(review for review in result.waler_contact_reviews if review.waler_id != member.id)
    if node.baseline_start is not None and node.baseline_end is not None:
        reviews += (WalerContactReviewState(member.id, node.baseline_start, node.baseline_end, node.support_normal,
            node.original_backfill_mm, node.adopted_backfill_mm, node.original_width_mm, node.adopted_width_mm,
            node.outer_start, node.outer_end, node.wall_start, node.wall_end, node.wall_source_handle,
            node.backfill_recognition_method),)
    return replace(result, walers=tuple(replacement if item.id == member.id else item for item in result.walers),
                   waler_contact_reviews=reviews)


def restore_last_parent(result: DXFImportResult, state: WalerSplitState) -> tuple[DXFImportResult, WalerSplitState, Waler | None]:
    if not state.operations:
        return result, state, None
    state = update_leaf_inputs(state, result)
    operation = state.operations[-1]
    remaining_root = any(item.root_source_key == operation.root_source_key for item in state.operations[:-1])
    if not remaining_root:
        from .source_exclusion import canonical_source_identity
        result = replace(result, messages=tuple(message for message in result.messages if not (
            message.code.startswith("WALER_SPLIT_") and message.role == "waler"
            and canonical_source_identity("waler", message.source_handles) == operation.root_source_key)))
    inputs = {node.subject: node for node in state.node_inputs if node.subject not in operation.children}
    operations = state.operations[:-1]
    roots_in_use = {item.root_source_key for item in operations}
    roots = tuple(root for root in state.roots if root.root_source_key in roots_in_use)
    parent_input = inputs[operation.target_subject]
    if operation.root_source_key not in roots_in_use:
        inputs.pop(operation.root_source_key)
    next_state = WalerSplitState(operations, roots, tuple(inputs.values()))
    children = tuple(member for member in result.walers if waler_subject_identity(member) in operation.children)
    if not children:
        templates = tuple(member for role, member in result.source_member_catalogue if role == "waler"
                          and waler_subject_identity(member) == operation.target_subject)
        if (operation.status == "requires_review" and operation.source_fingerprint == result.source_fingerprint
                and len(templates) == 1 and not any(source.identity == operation.root_source_key for source in result.excluded_sources)
                and not any(waler_subject_identity(member) == operation.target_subject for member in result.walers)):
            parent = templates[0]
            used = {member.id for collection in (result.walers, result.struts, result.braces, result.columns, result.beams, result.corner_braces)
                    for member in collection}
            identifier = parent.id + "P"
            while identifier in used:
                identifier += "P"
            parent = replace(parent, id=identifier)
            stage = replace(result, walers=(*result.walers, parent), waler_splits=next_state)
            stage = apply_node_input(stage, parent, parent_input)
            return stage, next_state, next(member for member in stage.walers if member.id == parent.id)
        # Excluded/quarantined intent cancellation never reactivates geometry.
        exclusions = result.excluded_sources
        if (operation.target_subject == operation.root_source_key and operation.status == "dormant"
                and operation.source_fingerprint == result.source_fingerprint):
            override = source_override_for_node(parent_input, operation.root_source_key)
            exclusions = tuple(replace(source, manual_override=override) if source.identity == operation.root_source_key
                               else source for source in exclusions)
        return replace(result, waler_splits=next_state, excluded_sources=exclusions), next_state, None
    if len(children) != 2:
        raise ValueError("取消切割時找不到完整的兩個有效子段。")
    child = children[0]
    subject = None if operation.target_subject == operation.root_source_key else WalerSubjectKey.parse(operation.target_subject)
    used = {member.id for collection in (result.walers, result.struts, result.braces, result.columns, result.beams, result.corner_braces)
            for member in collection}
    identifier = child.id + "P"
    while identifier in used:
        identifier += "P"
    parent = _line_member(child, parent_input.start, parent_input.end, id=identifier, split_subject=subject)
    walers = []
    inserted = False
    for member in result.walers:
        if waler_subject_identity(member) in operation.children:
            if not inserted:
                walers.append(parent)
                inserted = True
        else:
            walers.append(member)
    stage = replace(result, walers=tuple(walers), waler_splits=next_state,
                    waler_contact_reviews=tuple(review for review in result.waler_contact_reviews
                        if review.waler_id not in {member.id for member in children}))
    stage = apply_node_input(stage, parent, parent_input)
    parent = next(member for member in stage.walers if member.id == parent.id)
    return stage, next_state, parent


def source_override_for_node(node: WalerNodeInput, root_source_key: str) -> SourceManualOverride:
    geometry_source = node.selection_source if node.selection_source in {"cad_manual", "manual_candidate_points"} else ""
    if node.engineering_line_authority == "manual_repair" and not geometry_source:
        geometry_source = "cad_manual"
    start, end = node.start, node.end
    if node.baseline_start is not None and node.baseline_end is not None:
        start, end = node.baseline_start, node.baseline_end
    has_contact = any(value is not None for value in (node.original_backfill_mm, node.adopted_backfill_mm,
                                                     node.original_width_mm, node.adopted_width_mm))
    return SourceManualOverride(role="waler", source_handles=tuple(root_source_key[6:].split("|")),
        has_material_spec=node.material_spec_source == "manual", material_spec=node.material_spec,
        geometry_selection_source=geometry_source, geometry_coordinate_space="baseline_wcs" if geometry_source else "",
        world_start=start if geometry_source else None, world_end=end if geometry_source else None,
        waler_engineering_line_formalized=node.engineering_line_authority == "manual_repair",
        has_waler_contact_input=has_contact, original_backfill_mm=node.original_backfill_mm,
        adopted_backfill_mm=node.adopted_backfill_mm, original_waler_width_mm=node.original_width_mm,
        adopted_waler_width_mm=node.adopted_width_mm)
