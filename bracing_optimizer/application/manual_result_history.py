"""Targeted manual overwrite of canonical plans, with no combination evaluation."""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
from datetime import datetime

from .project_results import ProjectResultModel
from .result_history_projection import support_layout, waler_layout
from .result_validation import ensure_validation_fresh, validation_proof


@dataclass(frozen=True)
class ManualHistoryEdit:
    changed: bool
    project_results: ProjectResultModel
    view_key: str


def _view(model: ProjectResultModel, key: str) -> tuple[str, dict]:
    """Resolve only an explicit legacy source identity; never join candidates."""
    if model._history is not None:
        item = model.result_items.get(key)
        if item is None:
            raise ValueError("所編輯方案已移除，請重新開啟編輯器。")
        return key, item
    original = model.result_items.get(key)
    if original is None:
        raise ValueError("所編輯方案已移除。")
    from .support_design_sources import source_key
    if original["type"] == "support" and source_key(original) is not None:
        token = ["retained", source_key(original)]
    else:
        selection = original.get("lifecycle", {}).get("global_selection_provenance")
        token = ["global", selection["selection_id"]] if selection else ["container", key]
    identifier = model.waler_result_identity(key, original) if original["type"] == "waler" else None
    model.enable_history()
    batches = [batch for batch in model.batches.values() if batch.provenance.get("legacy_source") == token]
    if len(batches) != 1:
        raise ValueError("舊來源無法唯一對應既有批次。")
    target = batches[0].batch_id if identifier is None else next(
        record.plan_id for record in model.plan_records.values()
        if record.batch_id == batches[0].batch_id and record.member == ("waler", identifier))
    return target, model.result_items[target]


def _publish_single_verdicts(data, model, verdicts) -> None:
    value = model.current_validation
    value["plans"].update(verdicts)
    value["proof"] = validation_proof(data, model.enable_history())
    model.enable_history().replace_validation(value)
    model.refresh_history_projection(data)
    model.persisted_payload = model.to_payload([])


def stage_support_history_edit(data, results, key: str, staged) -> ManualHistoryEdit:
    if not staged.changed:
        return ManualHistoryEdit(False, results, key)
    model = copy.deepcopy(results)
    key, item = _view(model, key)
    ensure_validation_fresh(data, model)
    ids = item.get("plan_ids", {})
    replacements = {plan.support_id: plan for plan in staged.solution.plans}
    targets = tuple(staged.updated_support_ids)
    if not targets or any(identifier not in ids or identifier not in replacements for identifier in targets):
        raise ValueError("人工修改未對應同一批次的完整方案。")
    for identifier in targets:
        row = next((row for row in data.struts if row.get("StrutID") == identifier), None)
        if row is None:
            raise ValueError("所編輯構件已移除。")
        group = str(row.get("SharedLayoutGroup", "") or "").strip()
        if group:
            members = {row["StrutID"] for row in data.struts if str(row.get("SharedLayoutGroup", "") or "").strip() == group}
            if len(members) != 2 or not members <= set(targets) or not members <= set(ids):
                raise ValueError("雙路編輯單位不完整，不能從其他批次猜補。")
    changed, verdicts = False, {}
    for identifier in targets:
        plan = replacements[identifier]
        calculation = support_layout(plan, origin="manual", scope=str(next(row for row in data.struts if row["StrutID"] == identifier).get("Zoning", "")))["calculation"]
        calculation["manual_modified_at"] = datetime.now().isoformat(timespec="seconds")
        changed = model.overwrite_plan(ids[identifier], plan.pieces, calculation=calculation) or changed
        issues = [asdict(issue) for issue in plan.validation_issues]
        unknown = list(plan.not_evaluable_checks)
        state = "failed" if issues else "not_evaluable" if unknown or not plan.valid else "passed"
        from bracing_optimizer.algorithms import support
        verdicts[ids[identifier]] = {"state": state, "issues": issues, "reason": plan.reason,
            "not_evaluable_reasons": unknown, "gap": plan.gap, "joints": list(plan.joints),
            "material_spec": plan.material_spec, "jack_placements": support.placement_details(plan)}
    if not changed:
        return ManualHistoryEdit(False, results, key)
    _publish_single_verdicts(data, model, verdicts)
    return ManualHistoryEdit(True, model, key)


def stage_waler_history_edit(data, results, key: str, staged) -> ManualHistoryEdit:
    if not staged.changed:
        return ManualHistoryEdit(False, results, key)
    if staged.paired_results:
        from .double_waler_editing import stage_paired_waler_history_edit
        return stage_paired_waler_history_edit(data, results, key, staged)
    if any(str(row.get("WalerID", "")).strip() == staged.result.get("waler_id")
           and row.get("SharedLayoutGroup") for row in data.walers):
        raise ValueError("目前圍令已屬於共同配置組，舊單支 draft 不能只更新半組。")
    model = copy.deepcopy(results)
    key, item = _view(model, key)
    ensure_validation_fresh(data, model)
    identifier = staged.result["waler_id"]
    if item.get("type") != "waler" or model.plan_records[key].member != ("waler", identifier):
        raise ValueError("人工圍令修改的目標已變更。")
    layout = waler_layout(identifier, staged.result, origin="manual")
    layout["calculation"]["manual_modified_at"] = datetime.now().isoformat(timespec="seconds")
    if not model.overwrite_plan(key, layout["pieces"], calculation=layout["calculation"]):
        return ManualHistoryEdit(False, results, key)
    plan = staged.result["selected_plan"]
    legality = plan.get("legality", {})
    messages = list(legality.get("violations") or plan.get("errors") or [])
    passed = legality.get("valid", plan.get("valid")) is True
    verdict = {"state": "passed" if passed else "failed" if messages else "not_evaluable",
               "issues": [{"code": "waler_editor_issue", "message": message, "facts": {"waler_id": identifier}} for message in messages],
               "reason": "；".join(messages) if messages else "" if passed else "無法確認人工配置的工程判定。",
               "gap": plan.get("gap"), "joints": list(plan.get("joints", [])),
               "material_spec": staged.result.get("material_spec", "")}
    _publish_single_verdicts(data, model, {key: verdict})
    return ManualHistoryEdit(True, model, key)
