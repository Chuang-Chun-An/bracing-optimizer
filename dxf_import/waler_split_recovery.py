"""Quarantine split intent across fingerprints; never retarget child inputs."""

from __future__ import annotations

from dataclasses import replace

from .source_exclusion import canonical_source_identity
from .waler_split_state import WalerSplitState


def quarantine_waler_splits(state: WalerSplitState, matches) -> WalerSplitState:
    exact = {canonical_source_identity("waler", match.saved_handles)
             for match in matches if match.role == "waler" and match.saved_handles == match.candidate_handles}
    return replace(state, operations=tuple(replace(operation,
        status="requires_review" if operation.root_source_key in exact else "disabled",
        reason="來源內容已變更，舊切割僅供檢視／取消；請重新輸入距離。"
               if operation.root_source_key in exact else "原來源不再 exact 對應，舊切割已停用且不移轉設定。")
        for operation in state.operations))
