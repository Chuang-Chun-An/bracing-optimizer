"""Application-owned applicability, coverage and per-plan provenance.

Missing metadata remains missing. Reading a legacy result never manufactures
an assessment, an origin, or a calculation timestamp.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from uuid import UUID, uuid4

from .engineering_facts import member_id
from .solver_input_builder import validate_waler_forbidden_points

LIFECYCLE_VERSION = 1
RETAINED_UNZONED_PREFIX = "__retained_support_"
ORIGINS = frozenset(("automatic", "manual", "unknown"))


@dataclass(frozen=True)
class ResultAssessmentView:
    current_ids: tuple[str, ...]
    retained_ids: tuple[str, ...]
    evaluated_ids: tuple[str, ...]
    engineering_applicable: bool
    optimization_applicable: bool
    origins: tuple[tuple[str, str], ...] = ()
    elevation_status: str = ''
    is_support: bool = False

    @property
    def missing_ids(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.current_ids) - set(self.retained_ids)))

    @property
    def partial(self) -> bool:
        return bool(self.missing_ids)

    @property
    def optimization_label(self) -> str:
        if self.optimization_applicable:
            return "搜尋狀態請見成果詳細資訊"
        return "分區最佳化結論不適用" if self.is_support else "原整體最佳化判定已失效"

    @property
    def label(self) -> str:
        parts = []
        if self.elevation_status:
            parts.append(self.elevation_status)
        if self.missing_ids:
            parts.append("缺少 " + "、".join(self.missing_ids) + " 成果")
        if not self.engineering_applicable:
            parts.append("單支布局保留；原整體工程檢核不再適用" if self.evaluated_ids or not self.is_support
                         else "完整分區工程檢核不適用")
        if not self.optimization_applicable:
            parts.append(self.optimization_label)
        return "；".join(parts)


def retained_ids(item: dict) -> tuple[str, ...]:
    if item.get("type") == "support":
        return tuple(plan.support_id for plan in getattr(item.get("result"), "plans", ()))
    return (str((item.get("result") or {}).get("waler_id", "")),)


def assessment_view(item: dict) -> ResultAssessmentView:
    from .elevation_rule_evidence import elevation_status
    ids = retained_ids(item)
    metadata = item.get("lifecycle", {})
    return ResultAssessmentView(
        tuple(metadata.get("current_member_ids", ids)), ids,
        tuple(metadata.get("evaluated_member_ids", ids)),
        metadata.get("engineering_assessment", "preserved") == "preserved",
        metadata.get("optimization_assessment", "preserved") == "preserved",
        tuple((identifier, metadata.get("support_plan_origins", {}).get(identifier, "unknown"))
              for identifier in ids) if item.get("type") == "support" else (),
        elevation_status(item),
        item.get("type") == "support",
    )


def ensure_lifecycle(item: dict, scope: str, current: tuple[str, ...] | list[str]) -> dict:
    metadata = item.setdefault("lifecycle", {
        "version": LIFECYCLE_VERSION,
        "scope_kind": "support_zoning" if item.get("type") == "support" else "waler",
        "scope_key": scope,
        "current_member_ids": list(current),
        "retained_member_ids": list(retained_ids(item)),
        "evaluated_member_ids": list(retained_ids(item)),
        "engineering_assessment": "preserved",
        "optimization_assessment": "preserved",
        "affected_member_ids": [],
    })
    metadata["current_member_ids"] = list(current)
    metadata["retained_member_ids"] = list(retained_ids(item))
    return metadata


def set_origins(item: dict, identifiers, origin: str, *, scope: str) -> None:
    """Only call for an actual successful Solver/manual adoption."""
    if origin not in ORIGINS:
        raise ValueError("不支援的支撐來源")
    ids = retained_ids(item)
    metadata = ensure_lifecycle(item, scope, ids) if "lifecycle" not in item else item["lifecycle"]
    previous = metadata.get("support_plan_origins", {})
    updated = set(identifiers)
    metadata["support_plan_origins"] = {
        identifier: origin if identifier in updated else previous.get(identifier, "unknown")
        for identifier in ids
    }
    metadata["retained_member_ids"] = list(ids)


def invalidate(item: dict, scope: str, current, affected, *, engineering: bool, optimization: bool) -> bool:
    metadata = ensure_lifecycle(item, scope, current)
    changed = False
    for field, effect in (("engineering_assessment", engineering), ("optimization_assessment", optimization)):
        if effect and metadata[field] != "invalidated":
            metadata[field] = "invalidated"
            changed = True
    metadata["affected_member_ids"] = sorted(set(metadata.get("affected_member_ids", ())) | set(affected))
    if "support_plan_origins" in metadata:
        metadata["support_plan_origins"] = {identifier: metadata["support_plan_origins"].get(identifier, "unknown")
                                            for identifier in retained_ids(item)}
    return changed


def global_provenance(global_result) -> dict:
    from bracing_optimizer.algorithms.solver_search import DEFAULT_SEARCH_POLICY
    records = tuple(global_result.local_result_for(candidate.waler_id)
                    for candidate in global_result.solution.selected_candidates)
    if any(record is None for record in records):
        raise ValueError("全域結果缺少單支求解資料，無法建立來源")
    policy = DEFAULT_SEARCH_POLICY
    policies = []
    for record in records:
        diagnostics = getattr(record.result, "diagnostics", None)
        policy_id = getattr(diagnostics, "policy_id", policy.policy_id)
        policy_version = getattr(diagnostics, "policy_version", policy.policy_version)
        token = getattr(record.result, "search_policy_token", ())
        if not token:
            if (policy_id, policy_version) != (policy.policy_id, policy.policy_version):
                raise ValueError("全域來源缺少實際搜尋 policy token")
            token = policy.cache_token
        policies.append({"id": policy_id, "version": policy_version, "cache_token": _json_value(token)})
    if not policies or any(value != policies[0] for value in policies):
        raise ValueError("全域來源搜尋政策不一致")
    return {
        "version": 1, "selection_id": str(uuid4()),
        "participant_ids": [record.waler_input.waler_id for record in records],
        "input_signature": {
            "version": 1,
            "waler_facts": {record.waler_input.waler_id: {
                "total_length": record.waler_input.total_length,
                "forbidden_points": list(validate_waler_forbidden_points(
                    record.waler_input.forbidden_points, waler_id=record.waler_input.waler_id,
                )),
                "material_spec": record.waler_input.material_spec,
                "stock_items": [dict(stock) for stock in record.waler_input.stock_items],
                "purchasable_lengths": list(record.waler_input.purchasable_lengths),
            } for record in records},
            "global_ratio_targets": dict(getattr(global_result.diagnostics, "target_ratio", {}) or {}),
            "search_policy": policies[0],
        },
    }


def _json_value(value):
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    return copy.deepcopy(value)


def _id_list(value, label: str) -> set[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in value):
        raise ValueError(f"{label} 必須是構件 ID 陣列")
    if len(set(value)) != len(value):
        raise ValueError(f"{label} 含重複構件 ID")
    return set(value)


def _finite_json(value) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_finite_json(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _finite_json(item) for key, item in value.items())
    return value is None or isinstance(value, (str, int, bool))


def validate_lifecycles(input_data: dict, result_payload: dict | None) -> None:
    if not result_payload:
        return
    cohorts = {}
    by_zone: dict[str, set[str]] = {}
    for row in input_data["struts"]:
        by_zone.setdefault(str(row.get("Zoning", "") or "").strip(), set()).add(member_id(row, "struts"))
    waler_ids = {member_id(row, "walers") for row in input_data["walers"]}
    for item in result_payload.get("best_solution", {}).get("result_items", []):
        if "lifecycle" not in item:
            continue
        metadata = item["lifecycle"]
        if not isinstance(metadata, dict) or type(metadata.get("version")) is not int or metadata["version"] != 1:
            raise ValueError("不支援的成果 lifecycle version")
        current = _id_list(metadata.get("current_member_ids"), "current_member_ids")
        retained = _id_list(metadata.get("retained_member_ids"), "retained_member_ids")
        evaluated = _id_list(metadata.get("evaluated_member_ids"), "evaluated_member_ids")
        _id_list(metadata.get("affected_member_ids", []), "affected_member_ids")
        for field in ("engineering_assessment", "optimization_assessment"):
            if metadata.get(field) not in ("preserved", "invalidated"):
                raise ValueError(f"{field} 格式錯誤")
        if metadata["engineering_assessment"] == "preserved" and evaluated != current:
            raise ValueError("目前工程判定與原評估涵蓋範圍不一致")
        if metadata["optimization_assessment"] == "preserved" and metadata["engineering_assessment"] != "preserved":
            raise ValueError("整體工程判定失效時不得宣稱最佳化判定適用")
        if item["type"] == "support":
            scope = metadata.get("scope_key")
            if metadata.get("scope_kind") not in ("support_zoning", "retained_unzoned") or not isinstance(scope, str):
                raise ValueError("Support lifecycle scope 格式錯誤")
            expected = by_zone.get(scope, set())
            actual = [plan["support_id"] for plan in item["result"]["plans"]]
            if current != expected or retained != set(actual) or len(actual) != len(set(actual)) or not retained <= current:
                raise ValueError("Support lifecycle coverage 與 input／plans 不一致")
            if metadata["scope_kind"] == "retained_unzoned" and scope != "":
                raise ValueError("未分區保留容器不得宣稱具名分區")
            origins = metadata.get("support_plan_origins")
            if "support_plan_origins" in metadata and (not isinstance(origins, dict) or set(origins) != retained
                                        or any(not isinstance(value, str) or value not in ORIGINS for value in origins.values())):
                raise ValueError("support_plan_origins 與保留布局不一致")
            if current != retained and metadata["engineering_assessment"] == "preserved":
                raise ValueError("部分成果不得宣稱完整工程判定適用")
        else:
            identifier = str(item["result"].get("waler_id", ""))
            if (metadata.get("scope_kind") != "waler" or metadata.get("scope_key") != identifier
                    or current != {identifier} or retained != current or not current <= waler_ids):
                raise ValueError("Waler lifecycle coverage 錯誤")
        provenance = metadata.get("global_selection_provenance")
        if "global_selection_provenance" not in metadata:
            continue
        if item["type"] != "waler":
            raise ValueError("全域圍令來源不得出現在 Support item")
        participants = validate_global_provenance(provenance)
        if item["result"].get("waler_id") not in participants:
            raise ValueError("selection participants 未涵蓋其成果構件")
        if metadata["optimization_assessment"] == "preserved" and not participants <= waler_ids:
            raise ValueError("目前適用的 selection 不得含已移除的構件引用")
        source = (provenance, metadata["optimization_assessment"])
        previous = cohorts.setdefault(provenance["selection_id"], source)
        if previous != source:
            raise ValueError("同 selection provenance 副本不一致")


def validate_global_provenance(provenance: dict) -> set[str]:
    if not isinstance(provenance, dict) or type(provenance.get("version")) is not int or provenance["version"] != 1:
        raise ValueError("不支援的 selection provenance version")
    if not isinstance(provenance.get("selection_id"), str):
        raise ValueError("selection_id 必須是 UUID 字串")
    UUID(provenance["selection_id"])
    participants = _id_list(provenance.get("participant_ids"), "participant_ids")
    if not participants:
        raise ValueError("selection participants 不可為空")
    signature = provenance.get("input_signature")
    if not isinstance(signature, dict) or type(signature.get("version")) is not int or signature["version"] != 1:
        raise ValueError("input_signature 格式錯誤")
    facts = signature.get("waler_facts")
    if not isinstance(facts, dict) or set(facts) != participants:
        raise ValueError("input_signature 與 participants 不一致")
    for waler_id, fact in facts.items():
        if not isinstance(fact, dict) or set(fact) != {"total_length", "forbidden_points", "material_spec", "stock_items", "purchasable_lengths"}:
            raise ValueError("waler_facts 格式錯誤")
        if type(fact["total_length"]) is not int or not isinstance(fact["material_spec"], str):
            raise ValueError("waler_facts 欄位型別錯誤")
        if any(not isinstance(fact[key], list) for key in ("forbidden_points", "stock_items", "purchasable_lengths")):
            raise ValueError("waler_facts 陣列型別錯誤")
        if fact["total_length"] <= 0:
            raise ValueError("waler_facts 長度／禁接點型別錯誤")
        validate_waler_forbidden_points(fact["forbidden_points"], waler_id=waler_id)
        if any(type(value) is not int or value <= 0 for value in fact["purchasable_lengths"]):
            raise ValueError("waler_facts 料長型別錯誤")
        for stock in fact["stock_items"]:
            if (not isinstance(stock, dict) or set(stock) != {"id", "length", "qty"}
                    or not isinstance(stock["id"], str)
                    or any(type(stock[key]) not in (int, float) or stock[key] <= 0 for key in ("length", "qty"))):
                raise ValueError("waler_facts stock_items 型別錯誤")
    if not _finite_json(signature):
        raise ValueError("input_signature 與 participants 不一致")
    if not isinstance(signature.get("global_ratio_targets"), dict) or not isinstance(signature.get("search_policy"), dict):
        raise ValueError("selection ratio／policy 格式錯誤")
    ratio = signature["global_ratio_targets"]
    policy = signature["search_policy"]
    if set(ratio) != {"short", "mid", "long"} or any(type(value) not in (int, float) or value < 0 for value in ratio.values()):
        raise ValueError("selection ratio 型別錯誤")
    if (not isinstance(policy.get("id"), str) or not policy["id"] or type(policy.get("version")) is not int
            or policy["version"] < 1 or not isinstance(policy.get("cache_token"), list) or not policy["cache_token"]):
        raise ValueError("selection search_policy 型別錯誤")
    return participants
