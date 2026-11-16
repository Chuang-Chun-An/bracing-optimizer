"""Structural split validation for saving/loading, without recognition replay."""

from __future__ import annotations

from typing import Any, Mapping

from .member_elevations import MemberElevations
from .waler_identity import WalerSubjectKey
from .waler_split_state import WalerSplitState


def validate_waler_split_references(review_state: Mapping[str, Any]) -> WalerSplitState:
    if "waler_splits" not in review_state:
        return WalerSplitState()
    if review_state["waler_splits"] is None:
        raise ValueError("waler_splits 不可為 null。")
    state = WalerSplitState.from_dict(review_state["waler_splits"])
    elevations = MemberElevations(review_state.get("center_elevations"))
    fingerprint = review_state.get("source_fingerprint", "")
    for operation in state.operations:
        if operation.status in {"active", "dormant"} and operation.source_fingerprint != fingerprint:
            raise ValueError("切割來源指紋與目前 Review 不一致。")
    classification = review_state.get("layer_classification", {})
    for root in state.roots:
        active = any(operation.root_source_key == root.root_source_key and operation.status in {"active", "dormant"}
                     for operation in state.operations)
        if active and root.usage_group:
            usage = classification.get(root.source_layer) if isinstance(classification, Mapping) else None
            expected = "secondary_waler" if usage == "waler_secondary" else "primary_support" if usage == "waler" or not classification else None
            if expected != root.usage_group:
                raise ValueError("切割原來源用途／層別與保存紀錄不一致。")
    for node in state.node_inputs:
        root = WalerSubjectKey.parse(node.subject).root_source_key if node.subject.startswith("[") else node.subject
        record = elevations.records.get(node.subject)
        if record is None or record.role != "waler" or record.source_identity != root:
            raise ValueError("切割節點缺少相符的高程 owner reference。")
        if node.subject in elevations.source_bindings:
            raise ValueError("切割節點必須各自擁有高程，不能綁定至 root 或其他子段。")
    return state
