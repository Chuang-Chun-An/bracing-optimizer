"""Current cut validation after edits and before normalized Project handoff."""

from __future__ import annotations

import math
from dataclasses import replace

from bracing_optimizer.domain.waler_constraints import waler_joint_has_clearance
from .models import DXFImportError, DXFImportResult, GeometryTolerances, ValidationMessage, normalize_project_coordinate
from .waler_identity import waler_subject_identity
from .waler_split import committed_split_facts, world_line

ACTIVE_CUT_INVALID = "ACTIVE_WALER_CUT_INVALID"


def active_cut_messages(result: DXFImportResult, tolerances: GeometryTolerances, *, project_input=False) -> tuple[ValidationMessage, ...]:
    state = result.waler_splits
    if not state.operations:
        return ()
    clean = replace(result, messages=tuple(message for message in result.messages if message.code != ACTIVE_CUT_INVALID))
    members = {waler_subject_identity(member): member for member in clean.walers}
    descendants = {operation.target_subject: operation.children for operation in state.operations if operation.status == "active"}
    excluded = {source.identity for source in result.excluded_sources}
    messages = []
    for operation in state.operations:
        if operation.status != "active" or operation.root_source_key in excluded:
            continue
        left, right = operation.children
        while left in descendants:
            left = descendants[left][1]
        while right in descendants:
            right = descendants[right][0]
        pair = (members.get(left), members.get(right))
        reason = ""
        if any(member is None for member in pair):
            reason = "切口缺少有效葉節點或完整血緣。"
        elif world_line(pair[0])[1] != world_line(pair[1])[0]:
            reason = "切口兩側目前的正式線端點不再相接。"
        else:
            for index, member in enumerate(pair):
                facts = committed_split_facts(clean, member.id, tolerances, state=state)
                if not facts.assessment.eligible:
                    reason = "；".join(facts.assessment.reasons)
                    break
                if facts.length_mm < tolerances.minimum_component_length_mm:
                    reason = "目前子段短於最短構件長度。"
                    break
                endpoint = (int(round(facts.length_mm)) if project_input else facts.length_mm) if index == 0 else 0
                if any(not waler_joint_has_clearance(endpoint, point.reference.station_mm) for point in facts.forbidden_points):
                    reason = "目前切口距有效禁止點不足 300 mm。"
                    break
        if reason:
            messages.append(ValidationMessage("error", ACTIVE_CUT_INVALID,
                "圍令切割需修正或取消：" + reason, "waler", tuple(operation.root_source_key[6:].split("|")),
                tuple(member.id for member in pair if member is not None)))
    return tuple(messages)


def revalidate_active_cuts(result: DXFImportResult, tolerances: GeometryTolerances) -> DXFImportResult:
    retained = tuple(message for message in result.messages if message.code != ACTIVE_CUT_INVALID)
    return replace(result, messages=(*retained, *active_cut_messages(result, tolerances)))


def validate_normalized_waler_cuts(result: DXFImportResult) -> None:
    if not result.waler_splits.operations:
        return
    def normalized(member):
        start = tuple(normalize_project_coordinate(v) for v in member.start)
        end = tuple(normalize_project_coordinate(v) for v in member.end)
        return replace(member, start=start, end=end, world_start=start, world_end=end, local_start=start, local_end=end)
    stage = replace(result, walers=tuple(map(normalized, result.walers)), struts=tuple(map(normalized, result.struts)),
                    braces=tuple(map(normalized, result.braces)))
    messages = active_cut_messages(stage, result.waler_split_tolerances or GeometryTolerances(), project_input=True)
    if messages:
        raise DXFImportError("正式座標正規化後切口不合法，不能完成匯入：" + "；".join(message.message for message in messages))
