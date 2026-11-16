"""Read-only current result status for the UI and output adapters."""
from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .result_history import CalculationBatch

STATE_LABELS = {"pending": "待驗證", "passed": "通過", "failed": "不合法",
                "not_evaluable": "無法完成驗證", "incomplete": "未完成",
                "not_applicable": "不適用"}


BATCH_SOURCE_LABELS = {"single-support": "單支支撐", "single-waler": "單支圍令", "zone-support": "全區支撐",
                       "global-waler": "全區圍令", "legacy-import": "既有成果"}


def batch_source_label(batch: CalculationBatch) -> str:
    """Show the saved calculation scope, never infer it from current owners."""
    scope = batch.provenance.get("waler_solve_scope")
    if scope is not None:
        return f"分區圍令／{scope['zone_name_at_calculation']}"
    return BATCH_SOURCE_LABELS[batch.source]


def status_text(verdict):
    return STATE_LABELS.get(verdict.get("state"), "待驗證")


def verdict_reason(verdict):
    """Display every available current issue without inventing an evaluation."""
    reason = str(verdict.get("reason", "") or "").strip()
    messages = [issue.get("message", "") for issue in verdict.get("issues", [])]
    messages.extend(verdict.get("not_evaluable_reasons", []))
    for message in messages:
        if message and message not in reason:
            reason = "；".join(filter(None, (reason, message)))
    if not reason and verdict.get("state") == "failed":
        return "未提供不合法原因"
    return reason


@dataclass(frozen=True)
class ResultStatusRow:
    member_kind: str
    member_id: str
    plan_id: str | None
    state: str
    reason: str


def status_rows(data, results):
    history = results.enable_history()
    selected = history.selected_plan_ids
    verdicts = history.current_validation["plans"]
    rows = []
    for kind, members, field in (("waler", data.walers, "WalerID"), ("support", data.struts, "StrutID")):
        for row in members:
            identifier = str(row[field])
            key = selected.get((kind, identifier))
            if key:
                verdict = verdicts[key]
            elif kind == "waler" and str(row.get("material_spec", "")).strip().upper() == "RC":
                verdict = {"state": "not_applicable", "reason": "RC 不需鋼圍令配置"}
            elif (kind, identifier) in history.legacy_selection_conflicts:
                verdict = {"state": "incomplete", "reason": "舊檔有多個勾選方案，請明確選擇一案"}
            else:
                verdict = {"state": "incomplete", "reason": "尚未勾選方案"}
            rows.append(ResultStatusRow(kind, identifier, key, verdict["state"], verdict_reason(verdict)))
    return tuple(rows)


def validation_details(results):
    """All current scopes and physical pair identities, with no evaluation."""
    current = results.current_validation
    combo = current["combination"]
    lines = [f"目前組合：{status_text(combo)}", verdict_reason(combo)]
    for scope in combo.get("scopes", []):
        lines.append(f"\n分區 {scope['zoning']}：{status_text(scope)}")
        for boundary in scope.get("boundaries", []):
            lines.append(f"{boundary['first_unit_id']} ↔ {boundary.get('second_unit_id') or '無外部鄰支'}：{boundary['status']}")
            for pair in boundary.get("comparisons", []):
                lines.append(f"  {pair['first_member_id']} 材料 #{pair['first_piece_index'] + 1} ↔ "
                             f"{pair['second_member_id']} 材料 #{pair['second_piece_index'] + 1}："
                             f"{pair['distance']:g} mm（{'通過' if pair['valid'] else '未通過'}）")
    for key, verdict in current["plans"].items():
        record = results.plan_records[key]
        lines.append(f"\n{record.member_id}／批次 {results.batches[record.batch_id].sequence}：{status_text(verdict)}")
        lines.append(verdict_reason(verdict))
        for issue in verdict.get("issues", []):
            lines.append(f"  {issue.get('message', '')}；{issue.get('facts', {})}")
    return "\n".join(lines)
