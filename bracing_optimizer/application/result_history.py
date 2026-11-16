"""Canonical per-member layouts, adoption batches and current validation.

No GUI, persistence IO, engineering evaluation or candidate search occurs here.
Layout tuples and JSON-encoded provenance make records immutable; read projections
cannot change the authoritative history by retaining a nested mutable reference.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, replace
import json
import hashlib
import math
from typing import Any, Iterable, Mapping, Sequence
from uuid import uuid4
from bracing_optimizer.algorithms.support import SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM


HISTORY_FORMAT_VERSION = 1
MEMBER_KINDS = frozenset({"support", "waler"})
BATCH_SOURCES = frozenset({"single-support", "single-waler", "zone-support", "global-waler", "legacy-import"})
PLAN_STATES = frozenset({"pending", "passed", "failed", "not_evaluable"})
COMBINATION_STATES = PLAN_STATES | {"incomplete"}
MemberRef = tuple[str, str]
Piece = tuple[str, int | float]


def member_ref(kind: str, identifier: str) -> MemberRef:
    if not isinstance(kind, str) or kind not in MEMBER_KINDS or not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("成果構件種類或編號無效。")
    return kind, identifier


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必須為非空字串。")
    return value


def _json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError("成果資料含非法型別或非有限數值。") from exc


def normalize_pieces(value: Sequence, kind: str) -> tuple[Piece, ...]:
    if not isinstance(value, (tuple, list)) or not value:
        raise ValueError("成果必須包含完整的實際材料排列。")
    allowed = {"steel", "shim", "jack"} if kind == "support" else {"steel", "shim"}
    pieces = []
    for piece in value:
        if not isinstance(piece, (tuple, list)) or len(piece) != 2 or not isinstance(piece[0], str) or piece[0] not in allowed:
            raise ValueError("成果材料種類或排列結構無效。")
        length = piece[1]
        if isinstance(length, bool) or not isinstance(length, (int, float)) or not math.isfinite(length) or length <= 0:
            raise ValueError("成果材料長度必須為有限正數。")
        pieces.append((piece[0], length))
    return tuple(pieces)


def pending(reason: str = "請執行結果驗證") -> dict:
    return {"state": "pending", "issues": [], "reason": reason}


@dataclass(frozen=True)
class PlanRecord:
    plan_id: str
    member_kind: str
    member_id: str
    batch_id: str
    pieces: tuple[Piece, ...]
    origin: str = "automatic"
    revision: int = 1
    calculation_json: str = "{}"

    @property
    def member(self) -> MemberRef:
        return self.member_kind, self.member_id

    @property
    def calculation(self) -> dict:
        return json.loads(self.calculation_json)

    @property
    def layout_signature(self) -> str:
        pieces = [(kind, int(length) if isinstance(length, float) and length.is_integer() else length)
                  for kind, length in self.pieces]
        value = {"member": self.member, "pieces": pieces, "revision": self.revision}
        return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()

    def to_data(self) -> dict:
        return {"plan_id": self.plan_id, "member_kind": self.member_kind, "member_id": self.member_id,
                "batch_id": self.batch_id, "pieces": [list(piece) for piece in self.pieces],
                "origin": self.origin, "revision": self.revision, "calculation": self.calculation}

    @classmethod
    def from_data(cls, value: Mapping) -> PlanRecord:
        if not isinstance(value, Mapping):
            raise ValueError("方案結構無效。")
        kind, identifier = member_ref(value.get("member_kind"), value.get("member_id"))
        origin = value.get("origin")
        revision = value.get("revision")
        if not isinstance(origin, str) or origin not in {"automatic", "manual", "unknown"} or type(revision) is not int or revision < 1:
            raise ValueError("方案來源或 revision 無效。")
        calculation = value.get("calculation")
        if not isinstance(calculation, dict):
            raise ValueError("方案來源資料無效。")
        if "shared_layout_candidate" in calculation:
            from .waler_shared_link import validate_waler_shared_link
            if kind != "waler":
                raise ValueError("雙圍令候選 link 只能附於圍令方案。")
            validate_waler_shared_link(calculation["shared_layout_candidate"], member_id=value.get("member_id"))
        # The complete actual layout has one writable representation only.
        if any(key in calculation for key in ("pieces", "segments", "assignments", "selected_plan", "retained_design_source", "shared_layout_plans")):
            raise ValueError("方案來源資料不可另存一份材料排列或舊容器。")
        for field in ("joints", "jack_placements", "gap", "steel_length", "tail_adjustment"):
            if field in calculation:
                raise ValueError("衍生布局不可作為另一份可寫來源。")
        for field in ("pile_centers", "waler_centers", "forbidden_points"):
            if field in calculation and (not isinstance(calculation[field], list) or any(
                    isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number)
                    for number in calculation[field])):
                raise ValueError("歷史位置事實須為有限數值清單。")
        if "shared_layout_group" in calculation and not isinstance(calculation["shared_layout_group"], str):
            raise ValueError("歷史 shared 來源型別無效。")
        if "waler_plan" in calculation:
            source = calculation["waler_plan"]
            if not isinstance(source, dict) or any(field in source for field in (
                    "pieces", "segments", "assignments", "selected_plan", "tail_adjustment", "joints", "gap", "steel_length")):
                raise ValueError("圍令來源不可保存另一份排列。")
        return cls(_identifier(value.get("plan_id"), "plan_id"), kind, identifier,
                   _identifier(value.get("batch_id"), "batch_id"), normalize_pieces(value.get("pieces"), kind),
                   origin, revision, _json(calculation))


@dataclass(frozen=True)
class CalculationBatch:
    batch_id: str
    source: str
    sequence: int
    plan_ids: tuple[str, ...]
    event_id: str
    calculated_at: str | None = None
    provenance_json: str = "{}"

    @property
    def provenance(self) -> dict:
        return json.loads(self.provenance_json)

    def to_data(self) -> dict:
        return {"batch_id": self.batch_id, "source": self.source, "sequence": self.sequence,
                "plan_ids": list(self.plan_ids), "event_id": self.event_id,
                "calculated_at": self.calculated_at, "provenance": self.provenance}

    @classmethod
    def from_data(cls, value: Mapping) -> CalculationBatch:
        if not isinstance(value, Mapping):
            raise ValueError("計算批次結構無效。")
        sequence, ids = value.get("sequence"), value.get("plan_ids")
        if (not isinstance(value.get("source"), str) or value.get("source") not in BATCH_SOURCES or type(sequence) is not int or sequence < 1
                or not isinstance(ids, list) or not ids
                or any(not isinstance(key, str) or not key for key in ids) or len(ids) != len(set(ids))):
            raise ValueError("計算批次來源、順序或方案引用無效。")
        time = value.get("calculated_at")
        if time is not None and not isinstance(time, str):
            raise ValueError("計算時間型別無效。")
        provenance = value.get("provenance")
        if not isinstance(provenance, dict):
            raise ValueError("計算來源資料無效。")
        if "global_selection" in provenance:
            from .result_lifecycle import validate_global_provenance
            validate_global_provenance(provenance["global_selection"])
        if "waler_solve_scope" in provenance:
            scope = provenance["waler_solve_scope"]
            if (value["source"] != "global-waler" or "global_selection" not in provenance
                    or not isinstance(scope, dict)
                    or set(scope) != {"version", "mode", "zone_name_at_calculation"}
                    or type(scope["version"]) is not int or scope["version"] != 1
                    or scope["mode"] != "design-zone"
                    or not isinstance(scope["zone_name_at_calculation"], str)
                    or not scope["zone_name_at_calculation"].strip()):
                raise ValueError("圍令分區計算來源格式無效。")
        return cls(_identifier(value.get("batch_id"), "batch_id"), value["source"], sequence,
                   tuple(ids), _identifier(value.get("event_id"), "event_id"), time, _json(provenance))


class ResultHistory:
    """The one authoritative history; mutations are atomic application actions."""

    def __init__(self) -> None:
        self._plans: dict[str, PlanRecord] = {}
        self._batches: dict[str, CalculationBatch] = {}
        self._selected: dict[MemberRef, str] = {}
        self._conflicts: dict[MemberRef, tuple[str, ...]] = {}
        self._validation: dict = {"plans": {}, "combination": pending()}

    def __eq__(self, other: object) -> bool:
        return isinstance(other, ResultHistory) and self.to_data() == other.to_data()

    @property
    def plan_records(self) -> dict[str, PlanRecord]:
        return dict(self._plans)

    @property
    def batches(self) -> dict[str, CalculationBatch]:
        return dict(self._batches)

    @property
    def selected_plan_ids(self) -> dict[MemberRef, str]:
        return dict(self._selected)

    @property
    def legacy_selection_conflicts(self) -> dict[MemberRef, tuple[str, ...]]:
        return dict(self._conflicts)

    @property
    def current_validation(self) -> dict:
        return copy.deepcopy(self._validation)

    def adopt(self, layouts: Sequence[Mapping], *, source: str, event_id: str,
              calculated_at: str | None = None, provenance: Mapping | None = None) -> str:
        """Append one adopted event, selecting every newly supplied member."""
        _identifier(event_id, "event_id")
        existing = next((batch for batch in self._batches.values() if batch.event_id == event_id), None)
        if existing is not None:
            return existing.batch_id
        if source not in BATCH_SOURCES or not layouts:
            raise ValueError("沒有可加入的計算成果或來源無效。")
        batch_id = str(uuid4())
        if batch_id in self._batches:
            raise ValueError("新批次身分已被占用，未加入任何方案。")
        records = [PlanRecord.from_data({"plan_id": str(uuid4()), "batch_id": batch_id,
                                        "origin": "automatic", "revision": 1, "calculation": {}, **dict(value)})
                   for value in layouts]
        refs = [plan.member for plan in records]
        if len(refs) != len(set(refs)) or len({plan.plan_id for plan in records}) != len(records):
            raise ValueError("同一批次的構件或方案重複。")
        if any(plan.plan_id in self._plans or plan.batch_id != batch_id for plan in records):
            raise ValueError("新方案身分或批次引用衝突。")
        batch = CalculationBatch.from_data({"batch_id": batch_id, "source": source,
            "sequence": max((b.sequence for b in self._batches.values()), default=0) + 1,
            "plan_ids": [record.plan_id for record in records], "event_id": event_id,
            "calculated_at": calculated_at, "provenance": dict(provenance or {})})
        self._batches[batch_id] = batch
        for record in records:
            self._plans[record.plan_id] = record
            self._selected[record.member] = record.plan_id
            self._conflicts.pop(record.member, None)
            self._validation["plans"][record.plan_id] = pending()
            if "proof" in self._validation:
                self._validation["proof"]["plan_signatures"][record.plan_id] = record.layout_signature
        self._validation["combination"] = pending("新方案已加入，請執行結果驗證")
        return batch_id

    def select(self, member: MemberRef, plan_id: str | None) -> bool:
        member_ref(*member)
        if plan_id is not None and (plan_id not in self._plans or self._plans[plan_id].member != member):
            raise ValueError("選用方案不存在或不屬於該構件。")
        if self._selected.get(member) == plan_id and member not in self._conflicts:
            return False
        if plan_id is None:
            self._selected.pop(member, None)
        else:
            self._selected[member] = plan_id
        self._conflicts.pop(member, None)
        self._validation["combination"] = pending("選用方案已變更，請執行結果驗證")
        return True

    def select_batch(self, batch_id: str) -> bool:
        batch = self._batches.get(batch_id)
        if batch is None or any(key not in self._plans for key in batch.plan_ids):
            raise ValueError("批次不存在或方案引用損壞。")
        records = [self._plans[key] for key in batch.plan_ids]
        if len({plan.member for plan in records}) != len(records):
            raise ValueError("批次包含重複構件，無法選用。")
        changed = False
        for record in records:
            changed = self.select(record.member, record.plan_id) or changed
        return changed

    def overwrite(self, plan_id: str, pieces: Sequence, *, calculation: Mapping | None = None) -> bool:
        record = self._plans[plan_id]
        normalized = normalize_pieces(pieces, record.member_kind)
        if normalized == record.pieces:
            return False
        updated = replace(record, pieces=normalized, origin="manual", revision=record.revision + 1,
                          calculation_json=record.calculation_json if calculation is None else _json(dict(calculation)))
        updated = PlanRecord.from_data(updated.to_data())
        self._plans[plan_id] = updated
        self._validation["plans"][plan_id] = pending("方案已人工修改，請執行結果驗證")
        if self._selected.get(record.member) == plan_id:
            self._validation["combination"] = pending("選用方案已修改，請執行結果驗證")
        return True

    def mark_pending(self, reason: str = "輸入條件已變更，請執行結果驗證") -> None:
        self._validation = {"plans": {key: pending(reason) for key in self._plans}, "combination": pending(reason)}

    def replace_validation(self, validation: Mapping) -> None:
        validated = ResultHistory.from_data({**self.to_data(), "current_validation": dict(validation)})
        self._validation = validated.current_validation

    def delete_member(self, member: MemberRef) -> tuple[str, ...]:
        ids = tuple(key for key, record in self._plans.items() if record.member == member)
        for key in ids:
            del self._plans[key]
        self._selected.pop(member, None)
        self._conflicts.pop(member, None)
        for key, batch in list(self._batches.items()):
            remaining = tuple(plan_id for plan_id in batch.plan_ids if plan_id not in ids)
            if remaining:
                self._batches[key] = replace(batch, plan_ids=remaining)
            else:
                del self._batches[key]
        self.mark_pending("構件已刪除，請執行結果驗證")
        return ids

    def to_data(self) -> dict:
        return {"format_version": HISTORY_FORMAT_VERSION,
                "plan_records": {key: record.to_data() for key, record in self._plans.items()},
                "batches": {key: batch.to_data() for key, batch in self._batches.items()},
                "selected_plan_ids": [{"member_kind": kind, "member_id": identifier, "plan_id": key}
                                      for (kind, identifier), key in sorted(self._selected.items())],
                "legacy_selection_conflicts": [{"member_kind": kind, "member_id": identifier, "plan_ids": list(ids)}
                                               for (kind, identifier), ids in sorted(self._conflicts.items())],
                "current_validation": self.current_validation}

    @classmethod
    def from_data(cls, value: Mapping, *, owners: Iterable[MemberRef] | None = None) -> ResultHistory:
        if not isinstance(value, Mapping) or type(value.get("format_version")) is not int or value["format_version"] != 1:
            raise ValueError("未知成果歷史格式版本。")
        if value.get("last_calculated_time") is not None and not isinstance(value["last_calculated_time"], str):
            raise ValueError("最後求解時間型別無效。")
        plans, batches = value.get("plan_records"), value.get("batches")
        if not isinstance(plans, dict) or not isinstance(batches, dict):
            raise ValueError("方案及批次必須為清冊。")
        history = cls()
        history._plans = {key: PlanRecord.from_data(data) for key, data in plans.items()}
        history._batches = {key: CalculationBatch.from_data(data) for key, data in batches.items()}
        if any(key != record.plan_id for key, record in history._plans.items()) or any(key != batch.batch_id for key, batch in history._batches.items()):
            raise ValueError("成果清冊身分與鍵值矛盾。")
        known = set(owners) if owners is not None else None
        linked = []
        for batch in history._batches.values():
            refs = []
            for key in batch.plan_ids:
                record = history._plans.get(key)
                if record is None or record.batch_id != batch.batch_id:
                    raise ValueError("批次方案引用無效。")
                linked.append(key)
                refs.append(record.member)
            if len(refs) != len(set(refs)):
                raise ValueError("同一批次包含重複構件。")
        if set(linked) != set(plans) or len(linked) != len(plans):
            raise ValueError("方案必須且只能屬於一個批次。")
        if known is not None and any(record.member not in known for record in history._plans.values()):
            raise ValueError("成果引用不存在的正式構件。")
        if len({batch.event_id for batch in history._batches.values()}) != len(batches) or len({batch.sequence for batch in history._batches.values()}) != len(batches):
            raise ValueError("計算事件或批次順序重複。")
        for field, target in (("selected_plan_ids", history._selected), ("legacy_selection_conflicts", history._conflicts)):
            entries = value.get(field)
            if not isinstance(entries, list):
                raise ValueError("選用或衝突清單型別無效。")
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError("選用引用格式無效。")
                ref = member_ref(entry.get("member_kind"), entry.get("member_id"))
                ids = [entry.get("plan_id")] if field == "selected_plan_ids" else entry.get("plan_ids")
                if not isinstance(ids, list) or not ids or any(not isinstance(key, str) for key in ids) or len(ids) != len(set(ids)):
                    raise ValueError("選用引用格式無效。")
                if ref in target or any(key not in plans or history._plans[key].member != ref for key in ids):
                    raise ValueError("選用不唯一或指向未知／其他構件方案。")
                if field == "legacy_selection_conflicts" and len(ids) < 2:
                    raise ValueError("舊多選衝突須包含至少兩案。")
                target[ref] = ids[0] if field == "selected_plan_ids" else tuple(ids)
        if set(history._selected) & set(history._conflicts):
            raise ValueError("衝突構件不可同時有唯一選用。")
        validation = value.get("current_validation")
        _json(validation)
        if not isinstance(validation, dict) or not isinstance(validation.get("plans"), dict) or not isinstance(validation.get("combination"), dict):
            raise ValueError("目前驗證格式無效。")
        if set(validation["plans"]) != set(plans):
            raise ValueError("目前驗證方案引用不完整。")
        for verdict in validation["plans"].values():
            cls._validate_verdict(verdict, PLAN_STATES)
        for key, verdict in validation["plans"].items():
            placements = verdict.get("jack_placements")
            if placements is not None:
                cls._validate_placements(history._plans[key], placements)
        cls._validate_verdict(validation["combination"], COMBINATION_STATES)
        cls._validate_current_references(validation, known, history._plans)
        if "validated_at" in validation and not isinstance(validation["validated_at"], str):
            raise ValueError("目前驗證時間型別無效。")
        if "proof" in validation:
            proof = validation["proof"]
            if (not isinstance(proof, dict) or type(proof.get("format_version")) is not int
                    or proof["format_version"] != 1 or not isinstance(proof.get("rule_version"), str)
                    or not isinstance(proof.get("input_signature"), str)
                    or not isinstance(proof.get("selection_signature"), str)
                    or not isinstance(proof.get("plan_signatures"), dict)
                    or set(proof["plan_signatures"]) != set(plans)
                    or any(not isinstance(signature, str) for signature in proof["plan_signatures"].values())):
                raise ValueError("驗證適用證明的版本、型別或方案引用無效。")
        history._validation = copy.deepcopy(validation)
        return history

    @staticmethod
    def _validate_verdict(value: Any, states: frozenset) -> None:
        if (not isinstance(value, dict) or not isinstance(value.get("state"), str) or value.get("state") not in states
                or not isinstance(value.get("issues"), list)
                or not isinstance(value.get("reason", ""), str)):
            raise ValueError("驗證狀態或原因型別無效。")
        for issue in value["issues"]:
            if (not isinstance(issue, dict) or not isinstance(issue.get("code"), str) or not issue["code"]
                    or not isinstance(issue.get("message"), str) or not isinstance(issue.get("facts"), dict)):
                raise ValueError("目前驗證問題格式無效。")
        if "not_evaluable_reasons" in value and (not isinstance(value["not_evaluable_reasons"], list)
                or any(not isinstance(reason, str) for reason in value["not_evaluable_reasons"])):
            raise ValueError("無法驗證原因格式無效。")

    @classmethod
    def _validate_current_references(cls, current: dict, owners: set[MemberRef] | None, records: Mapping) -> None:
        def check_ref(kind, identifier):
            ref = member_ref(kind, identifier)
            if owners is not None and ref not in owners:
                raise ValueError("目前驗證引用不存在的正式構件。")

        def check_issue_facts(verdict, kind=None):
            for issue in verdict["issues"]:
                facts = issue["facts"]
                for field, reference_kind in (("support_id", "support"), ("first_member_id", "support"),
                                               ("second_member_id", "support"), ("waler_id", "waler")):
                    if field in facts:
                        check_ref(reference_kind, facts[field])
                if "member_id" in facts and owners is not None:
                    identifier = facts["member_id"]
                    if not isinstance(identifier, str) or not any(
                            (candidate, identifier) in owners for candidate in ((kind,) if kind else MEMBER_KINDS)):
                        raise ValueError("目前驗證問題引用不存在的正式構件。")
        for key, verdict in current["plans"].items():
            check_issue_facts(verdict, records[key].member_kind)
        check_issue_facts(current["combination"])
        combo = current["combination"]
        for field in ("missing_members", "selection_conflicts"):
            entries = combo.get(field, [])
            if not isinstance(entries, list):
                raise ValueError("目前驗證構件清單型別無效。")
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError("目前驗證構件引用型別無效。")
                check_ref(entry.get("member_kind"), entry.get("member_id"))
                if field == "selection_conflicts":
                    ids = entry.get("plan_ids")
                    if (not isinstance(ids, list) or any(not isinstance(key, str) or key not in records
                            or records[key].member != (entry["member_kind"], entry["member_id"]) for key in ids)):
                        raise ValueError("目前驗證的多選引用無效。")
        scopes = combo.get("scopes", [])
        if not isinstance(scopes, list):
            raise ValueError("目前驗證分區型別無效。")
        for scope in scopes:
            cls._validate_verdict(scope, COMBINATION_STATES)
            if not isinstance(scope.get("zoning"), str) or not isinstance(scope.get("missing_members"), list):
                raise ValueError("目前驗證分區資訊型別無效。")
            for identifier in scope["missing_members"]:
                check_ref("support", identifier)
            if not isinstance(scope.get("boundaries"), list):
                raise ValueError("目前驗證邊界資訊型別無效。")
            for boundary in scope["boundaries"]:
                if not isinstance(boundary, dict) or not isinstance(boundary.get("comparisons"), list):
                    raise ValueError("目前驗證配對資訊型別無效。")
                for pair in boundary["comparisons"]:
                    if not isinstance(pair, dict):
                        raise ValueError("目前驗證配對型別無效。")
                    for side in ("first", "second"):
                        check_ref("support", pair.get(f"{side}_member_id"))
                        index = pair.get(f"{side}_piece_index")
                        if type(index) is not int or index < 0:
                            raise ValueError("目前驗證 Jack 身分型別無效。")
                    distance = pair.get("distance")
                    if (type(distance) not in (int, float) or not math.isfinite(distance)
                            or distance < 0 or type(pair.get("valid")) is not bool):
                        raise ValueError("目前驗證配對距離型別無效。")

    @staticmethod
    def _validate_placements(record: PlanRecord, placements: Any) -> None:
        if not isinstance(placements, list):
            raise ValueError("Jack facts 必須是清單。")
        expected = []
        station = 0
        for index, (kind, length) in enumerate(record.pieces):
            if kind == "jack":
                expected.append((index, station + length / 2))
            station += length
        if len(expected) != len(placements):
            raise ValueError("Jack facts 與實際材料數量矛盾。")
        for (index, center), placement in zip(expected, placements):
            if (not isinstance(placement, dict) or type(placement.get("piece_index")) is not int
                    or placement["piece_index"] != index or isinstance(placement.get("center"), bool)
                    or not isinstance(placement.get("center"), (int, float))
                    or not math.isfinite(placement["center"]) or abs(placement["center"] - center) > SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM):
                raise ValueError("Jack piece index 或 center 與實際排列矛盾。")
