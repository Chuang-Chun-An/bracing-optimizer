"""Snapshot-based current result validation, independent of search and UI."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
from typing import Callable, Mapping

from .result_history import ResultHistory, pending


RESULT_VALIDATION_RULE_VERSION = "fixed-layout-v1"
SIGNATURE_VERSION = 1


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _digest(value) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def semantic_input(data) -> dict:
    """Canonical effective input; UI remarks never invalidate engineering."""
    rows = data.to_case_data()
    from .solver_input_builder import to_number, parse_position_list
    from .project_validation import STRUT_BRACE_LENGTH_FIELDS
    numeric_fields = {"StartX", "StartY", "EndX", "EndY", "Length", "Qty"} | {field for field, _label in STRUT_BRACE_LENGTH_FIELDS}
    for table in rows:
        rows[table] = [{key: value for key, value in row.items() if key not in {"Remark", "AssociatedColumnIDs", "AssociatedBeamIDs"}}
                       for row in rows[table]]
        for row in rows[table]:
            for key, value in list(row.items()):
                if key in numeric_fields and to_number(value) is not None:
                    row[key] = to_number(value)
                elif key in {"ColumnPositions", "BeamPositions"}:
                    positions, error = parse_position_list(value)
                    if error is None:
                        row[key] = positions
    rows["member_elevations"] = copy.deepcopy(data.member_elevations)
    sources = data.engineering_constraint_sources
    rows["engineering_constraint_sources"] = sources.to_data() if sources is not None else None
    settings = data.support_design_settings
    if settings is None:
        rows["support_design_settings"] = None
    else:
        settings_data = settings.to_data()
        zone_ids = {zone.name: zone.id for zone in settings.zones}
        for row in rows["struts"]:
            row["Zoning"] = zone_ids.get(row.get("Zoning", ""), row.get("Zoning", ""))
        for zone in settings_data["zones"]:
            zone.pop("name", None)
        for form in settings_data["forms"]:
            form.pop("name", None)
        rows["support_design_settings"] = settings_data
    return rows


def validation_proof(data, history: ResultHistory, *, rule_version: str = RESULT_VALIDATION_RULE_VERSION) -> dict:
    return {"format_version": SIGNATURE_VERSION, "rule_version": rule_version,
            "input_signature": _digest(semantic_input(data)),
            "plan_signatures": {key: record.layout_signature for key, record in history.plan_records.items()},
            "selection_signature": _digest({"selected": sorted((kind, identifier, key) for (kind, identifier), key in history.selected_plan_ids.items()),
                                            "conflicts": sorted((kind, identifier, ids) for (kind, identifier), ids in history.legacy_selection_conflicts.items())})}


@dataclass(frozen=True)
class ResultValidationSnapshot:
    project_data: object = field(repr=False, compare=False)
    history_json: str
    proof_json: str

    @property
    def history(self) -> ResultHistory:
        return ResultHistory.from_data(json.loads(self.history_json))

    @property
    def proof(self) -> dict:
        return json.loads(self.proof_json)


@dataclass(frozen=True)
class ResultValidationOutcome:
    proof_json: str
    validation_json: str

    @property
    def validation(self) -> dict:
        return json.loads(self.validation_json)


class ValidateProjectResults:
    """Prepare once, evaluate off-thread, commit only to the same semantic state."""

    def __init__(self, *, plan_validator: Callable | None = None, combination_validator: Callable | None = None):
        self._plan_validator = plan_validator
        self._combination_validator = combination_validator

    def snapshot(self, data, results) -> ResultValidationSnapshot:
        project = copy.deepcopy(data)
        history = results.enable_history()
        return ResultValidationSnapshot(project, _canonical(history.to_data()), _canonical(validation_proof(project, history)))

    def evaluate(self, snapshot: ResultValidationSnapshot) -> ResultValidationOutcome:
        history = snapshot.history
        if self._plan_validator is None or self._combination_validator is None:
            from .result_validation_engineering import validate_plan, validate_combination
        plan_validator = self._plan_validator if self._plan_validator is not None else validate_plan
        combination_validator = self._combination_validator if self._combination_validator is not None else validate_combination
        plans = {}
        for key, record in history.plan_records.items():
            plans[key] = plan_validator(snapshot.project_data, record)
        combination = combination_validator(snapshot.project_data, history, plans)
        value = {"plans": plans, "combination": combination, "proof": snapshot.proof,
                 "validated_at": datetime.now().isoformat(timespec="seconds")}
        # Validate every reference/type before permitting any partial publication.
        ResultHistory.from_data({**history.to_data(), "current_validation": value})
        return ResultValidationOutcome(snapshot.proof_json, _canonical(value))

    def commit(self, data, results, outcome: ResultValidationOutcome) -> bool:
        history = results.enable_history()
        if _canonical(validation_proof(data, history)) != outcome.proof_json:
            return False
        history.replace_validation(outcome.validation)
        return True

    def run(self, data, results) -> bool:
        snapshot = self.snapshot(data, results)
        outcome = self.evaluate(snapshot)
        return self.commit(data, results, outcome)


def ensure_validation_fresh(data, results) -> bool:
    """No evaluator: a missing/outdated applicable proof becomes pending."""
    history = results.enable_history()
    value = history.current_validation
    proof = value.get("proof")
    current = validation_proof(data, history)
    if proof == current:
        return True
    if (not proof and value["combination"]["state"] == "pending"
            and all(verdict["state"] == "pending" for verdict in value["plans"].values())):
        return False
    if not proof or any(proof.get(field) != current[field] for field in ("format_version", "rule_version", "input_signature")):
        history.mark_pending("結果尚未驗證或適用條件已變更，請執行結果驗證")
        return False
    changed = {key for key, signature in current["plan_signatures"].items()
               if proof["plan_signatures"].get(key) != signature}
    for key in changed:
        value["plans"][key] = pending("方案已變更，請執行結果驗證")
    if (proof["selection_signature"] != current["selection_signature"]
            or changed.intersection(history.selected_plan_ids.values())):
        value["combination"] = pending("選用方案已變更，請執行結果驗證")
    value["proof"] = current
    history.replace_validation(value)
    return False
