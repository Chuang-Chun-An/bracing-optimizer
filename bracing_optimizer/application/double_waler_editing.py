"""One shared Editor draft over two exact historical Waler records."""
from __future__ import annotations

import copy

from .optimize_waler_pair import build_waler_pair_input
from .waler_shared_link import validate_waler_shared_link


def paired_editor_context(service, result_id: str):
    if service.project_results is None:
        raise ValueError("雙圍令 Editor 需要完整成果清冊，不能只編輯半組。")
    model = copy.deepcopy(service.project_results)
    history = model.enable_history()
    record = history.plan_records.get(result_id)
    if record is None or record.member_kind != "waler":
        raise ValueError("雙圍令歷史方案無法唯一對應。")
    context = build_waler_pair_input(service.project_data, record.member_id)
    link = record.calculation.get("shared_layout_candidate")
    if context is None or link is None or set(validate_waler_shared_link(link)["member_ids"]) != set(context.member_ids):
        raise ValueError("雙圍令歷史缺少可靠的共同候選對應，請先重新計算。")
    records = tuple(plan for plan in history.plan_records.values() if plan.batch_id == record.batch_id
                    and plan.member_kind == "waler" and plan.member_id in context.member_ids
                    and plan.calculation.get("shared_layout_candidate") == link)
    if len(records) != 2 or {plan.member_id for plan in records} != set(context.member_ids):
        raise ValueError("雙圍令伙伴歷史缺失，禁止猜配或只更新半組。")
    records = tuple(sorted(records, key=lambda plan: context.member_ids.index(plan.member_id)))
    fingerprint = (context.signature, tuple((plan.plan_id, plan.revision, plan.pieces) for plan in records),
                   tuple((identifier, history.selected_plan_ids.get(("waler", identifier))) for identifier in context.member_ids))
    projected = model.history_items(service.project_data)
    return context, records, tuple(projected[plan.plan_id]["result"] for plan in records), fingerprint


def stage_paired_waler_edit(service, result_id: str, result, segments):
    from .plan_editing import WalerPlanEditResult
    context, records, originals, fingerprint = paired_editor_context(service, result_id)
    normalized = service._normalize_segments(segments)
    if all(normalized == tuple(length for kind, length in record.pieces if kind == "steel") for record in records):
        view = copy.deepcopy(result.get("selected_plan", {}))
        view["paired_gaps"] = tuple((original["waler_id"], original.get("selected_plan", {}).get("gap")) for original in originals)
        return WalerPlanEditResult(False, result, view)
    replacements = []
    ratios = result.get("ratio_targets") or result.get("selected_plan", {}).get("ratio_targets")
    for item, record, original in zip(context.inputs, records, originals):
        own_context = {**original, "waler_id": item.waler_id, "required_length": item.total_length,
                       "material_spec": item.material_spec, "forbidden_points": list(item.forbidden_points)}
        plan = service.recalculate(original.get("selected_plan", {}), normalized, ratios,
                                   waler_id=item.waler_id, result_context=own_context)
        replacement = copy.deepcopy(own_context)
        replacement.update(selected_plan=plan, ratio_targets=ratios or plan.get("ratio_targets"), manual_modified=True)
        replacements.append((record.plan_id, replacement))
    own = next(replacement for key, replacement in replacements if key == result_id)
    view = copy.deepcopy(own["selected_plan"])
    errors = [f"{replacement['waler_id']}：{message}" for _, replacement in replacements
              for message in replacement["selected_plan"].get("legality", {}).get("violations", ())]
    tails = {replacement["selected_plan"].get("tail_adjustment") for _, replacement in replacements}
    if len(tails) != 1:
        errors.append("兩支 canonical 尾端調整不同，此 draft 不是共同合法配置。")
        for _, replacement in replacements:
            plan = replacement["selected_plan"]
            plan["valid"] = False
            legality = plan.setdefault("legality", {})
            legality["valid"] = False
            legality["violations"] = [*legality.get("violations", ()), errors[-1]]
    if errors:
        view["valid"] = False
        view["legality"] = {**view.get("legality", {}), "valid": False, "violations": errors,
                            "summary": "；".join(errors)}
    view["paired_gaps"] = tuple((replacement["waler_id"], replacement["selected_plan"].get("gap"))
                                for _, replacement in replacements)
    return WalerPlanEditResult(True, own, view, tuple(replacements), fingerprint)


def stage_paired_waler_history_edit(data, results, key, staged):
    from .manual_result_history import ManualHistoryEdit, _publish_single_verdicts
    from .plan_editing import WalerPlanEditing
    from .result_history_projection import waler_layout
    from .result_validation import ensure_validation_fresh
    from datetime import datetime
    service = WalerPlanEditing(data, project_results=results)
    context, records, originals, fingerprint = paired_editor_context(service, key)
    if fingerprint != staged.pair_baseline:
        raise ValueError("雙圍令伙伴工程或歷史已改變，舊 Editor draft 未提交。")
    original = originals[context.member_ids.index(next(record.member_id for record in records if record.plan_id == key))]
    fresh = stage_paired_waler_edit(service, key, original, staged.plan["segments"])
    if not fresh.changed:
        return ManualHistoryEdit(False, results, key)
    model = copy.deepcopy(results)
    ensure_validation_fresh(data, model)
    changed, verdicts = False, {}
    timestamp = datetime.now().isoformat(timespec="seconds")
    for plan_id, replacement in fresh.paired_results:
        identifier = replacement["waler_id"]
        layout = waler_layout(identifier, replacement, origin="manual")
        layout["calculation"]["manual_modified_at"] = timestamp
        changed = model.overwrite_plan(plan_id, layout["pieces"], calculation=layout["calculation"]) or changed
        plan = replacement["selected_plan"]
        legality = plan.get("legality", {})
        messages = list(legality.get("violations") or plan.get("errors") or ())
        passed = legality.get("valid", plan.get("valid")) is True
        verdicts[plan_id] = {"state": "passed" if passed else "failed" if messages else "not_evaluable",
            "issues": [{"code": "waler_editor_issue", "message": message, "facts": {"waler_id": identifier}}
                       for message in messages], "reason": "；".join(messages), "gap": plan.get("gap"),
            "joints": list(plan.get("joints", ())), "material_spec": replacement.get("material_spec", "")}
    if not changed:
        return ManualHistoryEdit(False, results, key)
    _publish_single_verdicts(data, model, verdicts)
    return ManualHistoryEdit(True, model, key)
