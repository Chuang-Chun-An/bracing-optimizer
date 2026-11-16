"""One ordered replay adapter shared by Resume and source restoration."""

from __future__ import annotations

import copy
from dataclasses import replace

from .elevation_context import ElevationContext
from .models import DXFImportError, DXFImportResult, GeometryTolerances, ValidationMessage
from .waler_identity import waler_subject_identity
from .waler_split import committed_split_facts, validate_split_distance
from .waler_split_operations import apply_node_input, create_split_children
from .waler_split_relations import (
    rebuild_split_relations, validate_preserved_double_supports, validate_preserved_relations,
    validate_preserved_corner_relations,
    validate_preserved_forbidden_points,
)
from .waler_split_state import WalerSplitState


def _context(owner):
    return ElevationContext(tuple(owner.records.values()), source_bindings=tuple(owner.source_bindings.items()))


def _project_saved_node(baseline, candidate, member_id, node, tolerances):
    dimensions = (node.original_backfill_mm, node.adopted_backfill_mm, node.original_width_mm, node.adopted_width_mm)
    if all(value is not None for value in dimensions) and (
            node.selection_source == "waler_contact_adjustment" or dimensions[0] != dimensions[1] or dimensions[2] != dimensions[3]):
        from .waler_contact_adjustment import plan_waler_contact_adjustment
        plan = plan_waler_contact_adjustment(candidate, member_id,
            original_backfill_mm=dimensions[0], adopted_backfill_mm=dimensions[1],
            original_waler_width_mm=dimensions[2], adopted_waler_width_mm=dimensions[3], tolerances=tolerances)
        candidate = plan.proposed_result
        baseline = candidate
    from .waler_engineering_line_repair import _rebuild_manual_terminal_state
    target = next(member for member in candidate.walers if member.id == member_id)
    return _rebuild_manual_terminal_state(baseline, candidate, tuple(sorted(target.source_handles)),
                                          tolerances, target.split_subject).result


def _withdraw_failed_parent(result, target_subject):
    parents = tuple(member for member in result.walers if waler_subject_identity(member) == target_subject)
    if len(parents) != 1:
        return result
    parent = parents[0]
    catalogue = tuple((role, member) for role, member in result.source_member_catalogue
        if role != "waler" or waler_subject_identity(member) != target_subject)
    def withdraw(member, role):
        pair = tuple("" if identifier == parent.id else identifier for identifier in (member.from_waler, member.to_waler))
        if role == "brace" and pair != (member.from_waler, member.to_waler):
            pair = ("", "")
        return replace(member, from_waler=pair[0], to_waler=pair[1])
    return replace(result, walers=tuple(member for member in result.walers if member.id != parent.id),
        struts=tuple(withdraw(member, "strut") for member in result.struts),
        braces=tuple(withdraw(member, "brace") for member in result.braces),
        source_member_catalogue=(*catalogue, ("waler", parent)),
        waler_contact_reviews=tuple(review for review in result.waler_contact_reviews if review.waler_id != parent.id))


def replay_waler_splits(result: DXFImportResult, saved: WalerSplitState, elevations,
                         tolerances: GeometryTolerances, *, replay_dependencies=None) -> DXFImportResult:
    if not saved.operations:
        return result
    inputs = {node.subject: node for node in saved.node_inputs}
    prefix = WalerSplitState(roots=saved.roots, node_inputs=tuple(inputs[root.root_source_key] for root in saved.roots))
    owner = copy.deepcopy(elevations)
    child_keys = set(inputs) - {root.root_source_key for root in saved.roots}
    for identity in child_keys:
        owner.records.pop(identity, None)
    excluded = {source.identity for source in result.excluded_sources}
    for root in saved.roots:
        record = owner.records.get(root.root_source_key)
        if record is not None and record.status == "dormant" and root.root_source_key not in excluded:
            owner.records[record.identity] = replace(record, status="active", reason="")
    current = replace(result, elevation_context=_context(owner))
    statuses, blocked, messages = [], set(), []
    for operation in saved.operations:
        root = operation.root_source_key
        if root in excluded:
            evidence = next(item for item in saved.roots if item.root_source_key == root)
            usage = result.layer_classification.get(evidence.source_layer)
            group = "secondary_waler" if usage == "waler_secondary" else "primary_support" if usage == "waler" or not result.layer_classification else None
            if evidence.usage_group and evidence.usage_group != group:
                statuses.append(replace(operation, status="requires_review", reason="原來源用途／層別已變更，舊切割不自動啟用。"))
            else:
                statuses.append(replace(operation, status="dormant", reason="原來源已排除")
                                if operation.status in {"active", "dormant"} else operation)
            continue
        if (operation.source_fingerprint != result.source_fingerprint
                or operation.status in {"requires_review", "disabled"}):
            statuses.append(replace(operation, status="requires_review" if operation.status != "disabled" else "disabled",
                                    reason=operation.reason or "來源已變更，舊切割不自動採用。"))
            blocked.add(root)
            continue
        if root in blocked:
            statuses.append(replace(operation, status="requires_review", reason="前置切割尚未通過重建。"))
            continue
        before_operation, before_prefix, before_owner = current, prefix, copy.deepcopy(owner)
        try:
            matches = tuple(member for member in current.walers if waler_subject_identity(member) == operation.target_subject)
            if len(matches) != 1:
                raise ValueError("找不到唯一切割父段。")
            # Restore only this operation's frozen parent inputs. No later
            # leaf/repair facts can qualify an earlier cut retroactively.
            candidate = apply_node_input(current, matches[0], inputs[operation.parent_input_ref])
            parent_record = elevations.records.get(operation.parent_elevation_ref)
            if parent_record is None:
                raise ValueError("切割父段缺少保存的高程 reference。")
            restored = replace(parent_record, status="active", reason="") if parent_record.status == "dormant" else parent_record
            owner.records[restored.identity] = restored
            candidate = replace(candidate, elevation_context=_context(owner), waler_splits=prefix)
            candidate = _project_saved_node(current, candidate, matches[0].id, inputs[operation.parent_input_ref], tolerances)
            facts = committed_split_facts(candidate, matches[0].id, tolerances, state=prefix)
            distance = validate_split_distance(facts, operation.distance_mm, tolerances.minimum_component_length_mm)
            stage, next_prefix, children = create_split_children(candidate, facts, distance, prefix,
                operation=replace(operation, status="active", reason=""))
            owner.records[restored.identity] = replace(restored, status="dormant", reason="切割期間保留父段高程")
            for child in children:
                identity = waler_subject_identity(child)
                owner.records[identity] = replace(restored, identity=identity)
            stage = replace(stage, elevation_context=_context(owner))
            stage, transfers = rebuild_split_relations(candidate, stage, frozenset({operation.target_subject}),
                frozenset(operation.children), tolerances)
            validate_preserved_relations(facts.required_relations, stage, transfers)
            validate_preserved_corner_relations(facts.required_corners, stage, transfers)
            validate_preserved_double_supports(facts.double_supports, stage, transfers)
            from bracing_optimizer.domain.waler_constraints import waler_joint_has_clearance
            post_points = []
            for index, child in enumerate(children):
                child_facts = committed_split_facts(stage, child.id, tolerances, state=next_prefix)
                post_points.extend(child_facts.forbidden_points)
                if not child_facts.assessment.eligible:
                    raise ValueError("子段有限連接／禁止點尚未完整。")
                endpoint = child_facts.length_mm if index == 0 else 0
                if any(not waler_joint_has_clearance(endpoint, point.reference.station_mm)
                       for point in child_facts.forbidden_points):
                    raise ValueError("重建子段切口距禁止點不足 300 mm。")
            validate_preserved_forbidden_points(facts.forbidden_points, tuple(post_points), transfers)
            if replay_dependencies is not None:
                stage = replay_dependencies(stage)
            current, prefix = stage, next_prefix
            statuses.append(replace(operation, status="active", reason=""))
        except (ValueError, DXFImportError) as exc:
            current, prefix, owner = before_operation, before_prefix, before_owner
            current = _withdraw_failed_parent(current, operation.target_subject)
            blocked.add(root)
            statuses.append(replace(operation, status="requires_review", reason=str(exc)))
            messages.append(ValidationMessage("error", "WALER_SPLIT_REPLAY_REQUIRES_REVIEW",
                f"切割紀錄無法安全重建：{exc}", "waler", tuple(root[6:].split("|"))))
    # Latest active leaf inputs follow the complete validated prefix; they do
    # not become pre-mutation evidence for any earlier operation.
    latest_members = []
    for member in tuple(current.walers):
        identity = waler_subject_identity(member)
        if identity in child_keys and identity in prefix.active_subjects:
            latest_members.append((member.id, identity))
            record = elevations.records.get(identity)
            if record is not None:
                owner.records[identity] = record
    if latest_members:
        current = replace(current, elevation_context=_context(owner))
        for member_id, identity in latest_members:
            before_latest = current
            member = next(member for member in current.walers if member.id == member_id)
            current = apply_node_input(current, member, inputs[identity])
            try:
                current = _project_saved_node(before_latest, current, member_id, inputs[identity], tolerances)
            except (ValueError, DXFImportError) as exc:
                messages.append(ValidationMessage("error", "WALER_SPLIT_NODE_INPUT_REQUIRES_REVIEW",
                    f"子段輸入無法安全重建：{exc}", "waler", member.source_handles, (member.id,)))
    final_state = replace(saved, operations=tuple(statuses))
    for operation in statuses:
        if operation.status in {"requires_review", "disabled"} and operation.root_source_key not in excluded:
            messages.append(ValidationMessage("error", "WALER_SPLIT_REQUIRES_REVIEW",
                operation.reason or "切割紀錄尚未確認，不能完成匯入。", "waler",
                tuple(operation.root_source_key[6:].split("|"))))
    # The original owner keeps invalid/dormant records as well as current ones.
    # No value is guessed from group history or silently discarded.
    return replace(current, waler_splits=final_state,
        waler_split_tolerances=tolerances,
        elevation_context=replace(result.elevation_context, records=tuple(elevations.records.values()))
            if result.elevation_context is not None else _context(elevations),
        messages=(*current.messages, *messages))
