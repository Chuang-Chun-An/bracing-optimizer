"""Stage the exact result effects of an engineering impact plan."""

from __future__ import annotations

import copy
import json
from uuid import uuid4

from .engineering_facts import member_id
from .engineering_input_editing import PreparedEngineeringEdit
from .member_result_rename import rename_result_items
from .project_results import ProjectResultModel
from .result_lifecycle import (
    RETAINED_UNZONED_PREFIX, assessment_view, ensure_lifecycle, invalidate, retained_ids,
    validate_lifecycles,
)
from .solver_input_builder import InventoryLookup, UNLIMITED_INVENTORY_QTY


def _scope(key: str, item: dict) -> str:
    return item.get("lifecycle", {}).get("scope_key", key)


def _members(data, scope: str) -> list[str]:
    return sorted(member_id(row, "struts") for row in data.struts
                  if str(row.get("Zoning", "") or "").strip() == scope)


def _origin(item: dict, identifier: str) -> str:
    if item.get("type") == "waler":
        return "manual" if item["result"].get("manual_modified") else "unknown"
    return item.get("lifecycle", {}).get("support_plan_origins", {}).get(identifier, "unknown")


def stage_result_changes(plan, source: ProjectResultModel) -> PreparedEngineeringEdit:
    from .elevation_rule_evidence import validate_item_evidence
    for item in source.result_items.values():
        if 'elevation_rule_evidence' in item:
            validate_item_evidence(item['elevation_rule_evidence'], item)
    staged = copy.deepcopy(source)
    if not plan.changed:
        return PreparedEngineeringEdit(plan, staged, (), ())
    if plan.rename:
        staged.result_items = rename_result_items(staged.result_items, *plan.rename)
    items = staged.result_items
    before_items = copy.deepcopy(items)
    removed = []
    statuses = []
    affected_walers = set(plan.affected_walers)
    affected_supports = set(plan.affected_supports)
    # Determine affected cohorts before dropping the participant's own item.
    cohorts = set()
    legacy_global_changed = False
    for item in items.values():
        if item.get("type") != "waler" or not item["result"].get("global_selected"):
            continue
        provenance = item.get("lifecycle", {}).get("global_selection_provenance")
        if provenance and affected_walers.intersection(provenance["participant_ids"]):
            cohorts.add(provenance["selection_id"])
        elif not provenance and plan.global_inputs_changed:
            legacy_global_changed = True
    # A Steel/RC transition changes the whole eligible set, including a member
    # that was excluded from the original selection.
    eligibility_changed = any(
        (str(old.get("material_spec", "") or "").strip().casefold() == "rc")
        != (str(new.get("material_spec", "") or "").strip().casefold() == "rc")
        for old, new in zip(plan.aligned_before.walers, plan.project_data.walers)
    )
    for key, item in list(items.items()):
        if item.get("type") == "waler":
            identifier = ProjectResultModel.waler_result_identity(key, item)
            if identifier in affected_walers:
                removed.append((key, identifier, _origin(item, identifier)))
                del items[key]
                continue
            provenance = item.get("lifecycle", {}).get("global_selection_provenance")
            global_changed = item["result"].get("global_selected") and (
                eligibility_changed or (provenance and provenance["selection_id"] in cohorts)
                or (not provenance and legacy_global_changed))
            if global_changed and invalidate(item, identifier, [identifier], affected_walers,
                                             engineering=False, optimization=True):
                statuses.append(f"{key}:optimization")
        elif item.get("type") == "support":
            original_plans = item["result"].plans
            deleting = [member for member in original_plans if member.support_id in affected_supports]
            if deleting:
                ensure_lifecycle(item, _scope(key, item), _members(plan.project_data, _scope(key, item)))
                for member in deleting:
                    removed.append((key, member.support_id, _origin(item, member.support_id)))
                item["result"].plans = [member for member in original_plans if member.support_id not in affected_supports]
                if "support_visibility" in item:
                    item["support_visibility"] = {identifier: visible for identifier, visible in item["support_visibility"].items()
                                                  if identifier not in affected_supports}
                from .elevation_rule_evidence import prune_elevation_evidence
                prune_elevation_evidence(item)
            if not item["result"].plans:
                del items[key]

    current_rows = {member_id(row, "struts"): row for row in plan.project_data.struts}
    for key, item in list(items.items()):
        if item.get("type") != "support":
            continue
        scope = _scope(key, item)
        for member in list(item["result"].plans):
            target_scope = str(current_rows[member.support_id].get("Zoning", "") or "").strip()
            if target_scope == scope:
                continue
            origin_map = item.get("lifecycle", {}).get("support_plan_origins")
            origin = _origin(item, member.support_id)
            visible = bool(item.get("visible", True)) and item.get("support_visibility", {}).get(member.support_id, True)
            ensure_lifecycle(item, scope, _members(plan.project_data, scope))
            target_key = next((candidate for candidate, value in items.items()
                               if value.get("type") == "support" and _scope(candidate, value) == target_scope), None)
            if target_key is None:
                target_key = target_scope if target_scope and target_scope not in items else RETAINED_UNZONED_PREFIX + str(uuid4())
                zoning_names = {str(row.get("Zoning", "") or "").strip() for row in plan.project_data.struts}
                while target_key in items or (target_key != target_scope and target_key in zoning_names):
                    target_key = RETAINED_UNZONED_PREFIX + str(uuid4())
                items[target_key] = copy.deepcopy(item)
                target = items[target_key]
                target["result"].plans = []
                target["visible"] = True
                target["support_visibility"] = {}
                target["lifecycle"]["scope_key"] = target_scope
                target["lifecycle"]["scope_kind"] = "support_zoning" if target_scope else "retained_unzoned"
                target["lifecycle"].pop("support_plan_origins", None)
            target = items[target_key]
            if member.support_id in retained_ids(target):
                raise ValueError(f"目標分區已有支撐成果：{member.support_id}")
            ensure_lifecycle(target, target_scope, _members(plan.project_data, target_scope))
            target["result"].plans.append(member)
            evidence = item.get('elevation_rule_evidence')
            if evidence is not None:
                record = next((record for record in evidence['members'] if record['member_id'] == member.support_id), None)
                if record is not None:
                    target_evidence = target.setdefault('elevation_rule_evidence', {
                        'format_version':1, 'rule_version':evidence['rule_version'], 'members':[]})
                    target_evidence['members'] = [entry for entry in target_evidence['members'] if entry['member_id'] != member.support_id]
                    target_evidence['members'].append(copy.deepcopy(record))
            target.setdefault("support_visibility", {})[member.support_id] = visible
            item["result"].plans.remove(member)
            item.get("support_visibility", {}).pop(member.support_id, None)
            if origin_map is not None or "support_plan_origins" in target["lifecycle"]:
                origins = target["lifecycle"].setdefault("support_plan_origins", {})
                for identifier in retained_ids(target):
                    origins.setdefault(identifier, "unknown")
                origins[member.support_id] = origin
            if origin_map is not None:
                origin_map.pop(member.support_id, None)
        if not item["result"].plans:
            del items[key]

    for key, item in items.items():
        if item.get("type") != "support":
            continue
        from .elevation_rule_evidence import prune_elevation_evidence
        prune_elevation_evidence(item)
        scope = _scope(key, item)
        engineering = scope in plan.engineering_zones
        optimization = scope in plan.optimization_zones or engineering
        if engineering or optimization:
            previous = assessment_view(item)
            invalidate(item, scope, _members(plan.project_data, scope), affected_supports,
                       engineering=engineering, optimization=optimization)
            if engineering and previous.engineering_applicable:
                statuses.append(f"{key}:engineering")
            if optimization and previous.optimization_applicable:
                statuses.append(f"{key}:optimization")
        elif "lifecycle" in item:
            ensure_lifecycle(item, scope, _members(plan.project_data, scope))

    if source.result_items and not items:
        staged.last_calculated_time = None
    usage = staged.collect_visible_material_usage()
    lookup = InventoryLookup(plan.project_data.inventory)
    summary = staged.build_material_summary(usage, lookup.quantity, unlimited_quantity=UNLIMITED_INVENTORY_QTY)
    staged.persisted_payload = staged.to_payload(summary)
    validate_lifecycles(plan.project_data.to_case_data(), staged.persisted_payload)
    from .engineering_facts import shared_closure
    from .support_result_contract import validate_support_result_contract
    for key, item in items.items():
        if item.get("type") != "support":
            continue
        needed = shared_closure(plan.project_data, set(retained_ids(item)))
        inputs = plan.project_data.to_case_data()
        inputs["struts"] = [row for row in inputs["struts"] if member_id(row, "struts") in needed]
        validate_support_result_contract(inputs, {"best_solution": {"result_items": [
            ProjectResultModel.serialize_result_item(key, item)]}})
    # The acknowledgement token includes removed layouts, not only IDs/counts:
    # a newer manual plan under the same identity must be shown again.
    baseline = []
    for key, identifier, origin in sorted(removed):
        item = before_items[key]
        payload = (ProjectResultModel.serialize_support_plan(next(member for member in item["result"].plans
                                                                  if member.support_id == identifier))
                   if item["type"] == "support" else item["result"])
        baseline.append((key, identifier, origin, json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False)))
    hidden = tuple((key, identifier, not before_items[key].get("visible", True)
                    or not before_items[key].get("support_visibility", {}).get(identifier, True))
                   for key, identifier, _origin_value in sorted(removed))
    return PreparedEngineeringEdit(plan, staged, tuple(sorted(removed)), tuple(sorted(statuses)), tuple(baseline), hidden)
