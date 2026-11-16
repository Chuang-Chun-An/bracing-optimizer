"""One retain/pending policy for accepted input transactions and typed renames."""

from __future__ import annotations

import copy
from dataclasses import dataclass
import json

from .member_result_rename import transfer_member_references, UnknownMemberReference
from .result_history import ResultHistory
from .result_validation import semantic_input, validation_proof, ensure_validation_fresh


def owners(data) -> set[tuple[str, str]]:
    return {(kind, str(row.get(field, "") or "").strip())
            for table, field, kind in (("struts", "StrutID", "support"), ("walers", "WalerID", "waler"))
            for row in data.rows(table)}


def rename_history(history: ResultHistory, table: str, old: str, new: str, before, after) -> ResultHistory:
    """Transfer inventoried references only; IDs and historical prose stay stable."""
    kind = {"walers": "waler", "struts": "support", "braces": "brace"}[table]
    records = history.plan_records
    if any(record.member == (kind, new) for record in records.values()):
        raise ValueError(f"成果已有目標構件引用：{new}")
    shared = {record.calculation.get("shared_layout_group") for record in records.values()
              if record.member_kind == "support" and record.calculation.get("shared_layout_group")}
    ordinary = {record.member_id for record in records.values()
                if record.member_kind == "support" and not record.calculation.get("shared_layout_group")}
    def transfer(value, owner_kind, field=""):
        return transfer_member_references(value, owner_kind, table, old, new,
                                           shared_unit_ids=shared, ordinary_unit_ids=ordinary, field=field)
    def ref(value, owner_kind):
        return new if owner_kind == kind and value == old else value
    def issues(values, owner_kind):
        output = copy.deepcopy(values)
        for issue in output:
            facts = issue.get("facts", {})
            own_member = facts.pop("member_id", None)
            issue["facts"] = transfer(facts, owner_kind)
            if own_member is not None:
                issue["facts"]["member_id"] = ref(own_member, owner_kind)
            if issue["code"] == "jack_spacing":
                from bracing_optimizer.algorithms.support import MIN_JACK_DISTANCE_BETWEEN_SUPPORTS
                facts = issue["facts"]
                issue["message"] = (f"{facts['first_member_id']}／{facts['second_member_id']} Jack 間距 "
                                    f"{facts['distance']:g} mm 小於 {MIN_JACK_DISTANCE_BETWEEN_SUPPORTS} mm。")
        return output
    data = history.to_data()
    for key, value in data["plan_records"].items():
        record = records[key]
        value["member_id"] = ref(value["member_id"], record.member_kind)
        calculation = value["calculation"]
        shared_link = calculation.pop("shared_layout_candidate", None)
        plan_meta = calculation.pop("waler_plan", None)
        value["calculation"] = transfer(calculation, record.member_kind)
        if shared_link is not None:
            from .waler_shared_link import validate_waler_shared_link
            shared_link = validate_waler_shared_link(shared_link)
            shared_link["member_ids"] = [ref(identifier, "waler") for identifier in shared_link["member_ids"]]
            value["calculation"]["shared_layout_candidate"] = shared_link
        if plan_meta is not None:
            value["calculation"]["waler_plan"] = transfer(plan_meta, "waler", "selected_plan")
    for batch in data["batches"].values():
        provenance = batch["provenance"]
        if set(provenance) - {"legacy_source", "global_selection", "diagnostics", "support_calculations"}:
            raise UnknownMemberReference("批次來源含未確認的正式引用格式。")
        if "global_selection" in provenance:
            provenance["global_selection"] = transfer(provenance["global_selection"], "waler")
        if "diagnostics" in provenance:
            provenance["diagnostics"] = transfer(provenance["diagnostics"], "waler", "global_search_diagnostics")
        for calculation in provenance.get("support_calculations", []):
            if not isinstance(calculation, dict) or set(calculation) - {"source_label", "total_score", "search_diagnostics"}:
                raise UnknownMemberReference("支撐計算來源含未確認的正式引用格式。")
            calculation["search_diagnostics"] = transfer(calculation.get("search_diagnostics", {}), "support", "search_diagnostics")
    for field in ("selected_plan_ids", "legacy_selection_conflicts"):
        for entry in data[field]:
            entry["member_id"] = ref(entry["member_id"], entry["member_kind"])
    current = data["current_validation"]
    proof = current.pop("proof", None)
    for key, value in current["plans"].items():
        value["issues"] = issues(value["issues"], records[key].member_kind)
    combination = current["combination"]
    for field in ("missing_members", "selection_conflicts"):
        for entry in combination.get(field, []):
            entry["member_id"] = ref(entry["member_id"], entry["member_kind"])
    # Application-only member_id facts currently occur in Waler tail/RC issues;
    # Support core issues use explicit support_id and boundary member fields.
    combination["issues"] = [issues([issue], "waler" if issue["code"].startswith(("invalid_actual_", "rc_configuration_", "waler_shared_")) else "support")[0]
                             for issue in combination["issues"]]
    for scope in combination.get("scopes", []):
        scope["missing_members"] = [ref(identifier, "support") for identifier in scope["missing_members"]]
        scope["issues"] = issues(scope["issues"], "support")
        scope["boundaries"] = transfer(scope["boundaries"], "support")
    if combination["state"] != "pending":
        combination["reason"] = "；".join(
            [issue["message"] for issue in combination["issues"]]
            + combination.get("not_evaluable_reasons", [])
            + (["未完成：" + "、".join(entry["member_id"] for entry in combination.get("missing_members", []))]
               if combination.get("missing_members") else []))
    restored = ResultHistory.from_data(data)
    if proof is not None and proof == validation_proof(before, history):
        value = restored.current_validation
        value["proof"] = validation_proof(after, restored)
        restored.replace_validation(value)
    return restored


def stage_history_input_change(before, after, source, *, rename=None, comparison_before=None):
    """Retain everything, remove only actual deleted owners, then expire verdicts.

    Callers still own input validation, stale checks, barriers and plain commit.
    """
    staged = copy.deepcopy(source)
    history = staged.enable_history()
    had_plans = bool(history.plan_records)
    if rename is not None:
        ensure_validation_fresh(before, staged)
        staged._history = rename_history(staged.enable_history(), *rename, before, after)
        history = staged._history
    removed = []
    renamed_old = {({"walers": "waler", "struts": "support", "braces": "brace"}[rename[0]], rename[1])} if rename else set()
    for member in sorted(owners(before) - owners(after) - renamed_old):
        for key, record in history.plan_records.items():
            if record.member == member:
                removed.append((key, record.member_id, record.origin))
        staged.delete_member_history(*member)
    substantive = semantic_input(comparison_before if comparison_before is not None else before) != semantic_input(after)
    if before.support_design_settings is not None and after.support_design_settings is not None:
        previous = {zone.id: zone.name for zone in before.support_design_settings.zones}
        renamed_zones = {previous[zone.id]: zone.name for zone in after.support_design_settings.zones
                         if zone.id in previous and previous[zone.id] != zone.name}
        if renamed_zones:
            value = history.current_validation
            for scope in value["combination"].get("scopes", []):
                scope["zoning"] = renamed_zones.get(scope["zoning"], scope["zoning"])
            history.replace_validation(value)
    statuses = ()
    if had_plans and (substantive or removed):
        staged.mark_validation_pending()
        statuses = ("全部成果待驗證",)
    staged.refresh_history_projection(after)
    staged.persisted_payload = staged.to_payload([])
    return staged, statuses, tuple(removed)


def deletion_token(data, results, table: str, identifier: str) -> tuple:
    field = {"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table]
    matching = [row for row in data.rows(table) if row.get(field) == identifier]
    if len(matching) != 1:
        raise ValueError("待刪構件已變更、消失或不唯一，請重新選取。")
    kind = {"walers": "waler", "struts": "support", "braces": "brace"}[table]
    if results._history is not None:
        payloads = [record.to_data() for record in results.plan_records.values() if record.member == (kind, identifier)]
    else:
        payloads = []
        for key, item in results.result_items.items():
            if kind == "support" and item.get("type") == "support":
                for plan in item["result"].plans:
                    if plan.support_id == identifier:
                        payloads.append({"source": key, "origin": item.get("lifecycle", {}).get("support_plan_origins", {}).get(identifier, "unknown"),
                                         "plan": results.serialize_support_plan(plan)})
            elif kind == "waler" and results.waler_result_identity(key, item) == identifier:
                payloads.append({"source": key, "result": copy.deepcopy(item["result"])})
    # Ignore selection changes: they do not enlarge the deletion. New/edited
    # layouts or origins do change this token and require a fresh confirmation.
    return (json.dumps(matching[0], sort_keys=True, ensure_ascii=False, allow_nan=False),
            tuple(sorted(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) for value in payloads)))


@dataclass(frozen=True)
class PreparedMemberDeletion:
    token: tuple
    table: str
    identifier: str
    project_data: object
    project_results: object
    removed_plans: tuple
    has_result_effects: bool

    @property
    def manual_count(self) -> int:
        return sum(origin == "manual" for _key, _identifier, origin in self.removed_plans)


def prepare_member_deletion(data, results, table: str, identifier: str) -> PreparedMemberDeletion:
    from .engineering_constraint_projection import stage_member_deletion
    token = deletion_token(data, results, table, identifier)
    field = {"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table]
    index = next(index for index, row in enumerate(data.rows(table)) if row.get(field) == identifier)
    after = stage_member_deletion(data, table, index)
    staged, statuses, removed = stage_history_input_change(data, after, results)
    return PreparedMemberDeletion(token, table, identifier, after, staged, removed, bool(statuses or removed))
