"""Application model for persisted Solver results and material usage."""

from __future__ import annotations

import copy
import math
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Callable, Mapping, Sequence
from collections.abc import Mapping as MappingABC

from bracing_optimizer.algorithms import solver_search, support
from bracing_optimizer.application.support_comparison import (
    ExportSupportProvenance, export_support_provenance, support_comparison_view,
)
from .elevation_rule_evidence import UNVERIFIED_ELEVATION_LABEL
from .result_history import ResultHistory


class _ResultProjection(MappingABC):
    """Detached read-only root, which callers may copy for staging/inspection."""
    def __init__(self, items):
        self._items = items

    def __getitem__(self, key):
        return self._items[key]

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)

    def __deepcopy__(self, memo):
        return copy.deepcopy(self._items, memo)


QuantityLookup = Callable[[str, str, int | float], int | float]


class MaterialDetailBuildError(ValueError):
    """Raised when one visible result contains invalid material piece data."""


@dataclass(frozen=True)
class MaterialDetailRow:
    """One physical material piece selected by a visible result plan."""

    result_id: str
    usage: str
    member_id: str
    zoning: str
    piece_index: int
    material_type: str
    material_spec: str
    length: int | float
    quantity: int = 1
    valid: bool = True
    reasons: tuple[str, ...] = ()
    comparison_provenance: ExportSupportProvenance | None = None
    elevation_status: str = UNVERIFIED_ELEVATION_LABEL
    validation_state: str | None = None
    combination_state: str | None = None
    combination_reason: str = ""


@dataclass(frozen=True)
class ExportLegality:
    """Read-only legality projection for one visible exported member."""

    result_id: str
    member_kind: str
    member_id: str
    valid: bool
    reasons: tuple[str, ...]
    elevation_status: str = UNVERIFIED_ELEVATION_LABEL
    validation_state: str | None = None
    combination_state: str | None = None
    combination_reason: str = ""


@dataclass(frozen=True)
class SolverDiagnosticView:
    """Stable Application projection of Solver search diagnostics."""

    legal_solution_found: bool
    search_was_escalated: bool
    result_is_stable: bool
    search_limit_reached: bool
    main_issue_message: str
    affected_component_ids: tuple[str, ...]
    component_candidate_counts: dict[str, object]


@dataclass(frozen=True)
class GlobalWalerApplyPlan:
    """Staged result-state replacement for one global Waler solution."""

    result_items: dict[str, dict]
    selected_candidates: tuple[Any, ...]
    changed_waler_ids: tuple[str, ...]
    solution: Any
    project_results: Any = None
    changed: bool = True


@dataclass(frozen=True)
class SingleWalerApplyPlan:
    """Staged result-state replacement for one single-Waler solve."""

    result_items: dict[str, dict]
    waler_id: str
    result_count: int
    preserved_global_result: bool
    search_diagnostics: Any
    project_results: Any = None
    changed: bool = True
    member_ids: tuple[str, ...] = ()


@dataclass(init=False)
class ProjectResultModel:
    """Own the data-only result state stored with one project."""

    _legacy_result_items: dict[str, dict] = field(default_factory=dict, repr=False)
    last_calculated_time: str | None = None
    persisted_payload: dict | None = None
    _history: ResultHistory | None = field(default=None, repr=False)
    _history_projection_context: dict = field(default_factory=dict, repr=False, compare=False)

    def __init__(self, result_items=None, last_calculated_time=None, persisted_payload=None, *, _history=None):
        self._legacy_result_items = dict(result_items or {})
        self.last_calculated_time = last_calculated_time
        self.persisted_payload = persisted_payload
        self._history = _history
        self._history_projection_context = {}
        if _history is not None and self._legacy_result_items:
            raise ValueError("成果歷史不能與另一份正式容器資料並存。")

    @property
    def result_items(self):
        if self._history is None:
            return self._legacy_result_items
        from .result_history_projection import project_items
        return _ResultProjection(project_items(self._history, self._history_projection_context))

    @result_items.setter
    def result_items(self, items):
        if self._history is not None:
            raise ValueError("成果投影唯讀，請透過方案／批次 API 修改。")
        self._legacy_result_items = dict(items)

    def enable_history(self) -> ResultHistory:
        """Normalize legacy data once; never retain writable duplicate layouts."""
        if self._history is None:
            from .result_history_projection import import_legacy_items
            history = import_legacy_items(self._legacy_result_items, self.last_calculated_time)
            self._history = history
            self._legacy_result_items = {}
            self.persisted_payload = None
        return self._history

    def history_items(self, project_data=None):
        """Detached display facts; optional current input never changes a verdict."""
        if self._history is None:
            return self._legacy_result_items
        from .result_history_projection import project_items, current_projection_context
        context = self._history_projection_context if project_data is None else current_projection_context(project_data, self._history)
        return _ResultProjection(project_items(self._history, context))

    def refresh_history_projection(self, project_data) -> None:
        if self._history is not None:
            from .result_history_projection import current_projection_context
            self._history_projection_context = current_projection_context(project_data, self._history)

    def select_plan(self, member_kind: str, member_id: str, plan_id: str | None, *, project_data=None) -> bool:
        if member_kind == "waler" and project_data is not None:
            from .double_waler_results import select_waler_shared_history
            staged = copy.deepcopy(self.enable_history())
            changed = select_waler_shared_history(staged, project_data, member_id, plan_id)
            if changed:
                self._history = staged
            return changed
        if member_kind == "waler":
            record = self.enable_history().plan_records.get(plan_id or self.selected_plan_ids.get((member_kind, member_id)))
            if record is not None and record.calculation.get("shared_layout_candidate") is not None:
                raise ValueError("選用雙圍令歷史需要目前完整 Project context。")
        return self.enable_history().select((member_kind, member_id), plan_id)

    def select_batch(self, batch_id: str, *, project_data=None) -> bool:
        if project_data is None:
            history = self.enable_history()
            if any(history.plan_records[key].calculation.get("shared_layout_candidate") is not None
                   for key in history.batches[batch_id].plan_ids):
                raise ValueError("選用雙圍令歷史需要目前完整 Project context。")
            return self.enable_history().select_batch(batch_id)
        staged = copy.deepcopy(self)
        history = staged.enable_history()
        batch = history.batches[batch_id]
        changed = False
        for key in batch.plan_ids:
            record = history.plan_records[key]
            changed = staged.select_plan(*record.member, key, project_data=project_data) or changed
        if changed:
            self._history = staged.enable_history()
        return changed

    def overwrite_plan(self, plan_id: str, pieces, *, calculation=None) -> bool:
        return self.enable_history().overwrite(plan_id, pieces, calculation=calculation)

    def mark_validation_pending(self, reason: str = "輸入條件已變更，請執行結果驗證") -> None:
        self.enable_history().mark_pending(reason)

    def delete_member_history(self, member_kind: str, member_id: str) -> tuple[str, ...]:
        removed = self.enable_history().delete_member((member_kind, member_id))
        if not self.batches:
            self.last_calculated_time = None
        return removed

    @property
    def plan_records(self):
        return self._history.plan_records if self._history is not None else {}

    @property
    def batches(self):
        return self._history.batches if self._history is not None else {}

    @property
    def selected_plan_ids(self):
        return self._history.selected_plan_ids if self._history is not None else {}

    @property
    def current_validation(self):
        return self._history.current_validation if self._history is not None else {"plans": {}, "combination": {"state": "pending", "issues": []}}

    def adopt_batch(self, layouts, *, source: str, event_id: str, calculated_at: str | None = None, provenance=None) -> str:
        """Append an explicitly adopted calculation to the canonical registry."""
        if self._history is None:
            from .result_history_projection import import_legacy_items
            history = import_legacy_items(self._legacy_result_items, self.last_calculated_time)
        else:
            history = self._history
        before = len(history.batches)
        time = calculated_at if calculated_at is not None or source == "legacy-import" else datetime.now().isoformat(timespec="seconds")
        batch_id = history.adopt(layouts, source=source, event_id=event_id,
                                 calculated_at=time, provenance=provenance)
        self._history = history
        self._legacy_result_items = {}
        self.persisted_payload = None
        if len(history.batches) != before:
            self.last_calculated_time = time
        return batch_id

    def support_comparison_view(self, result_id: str):
        item = self.result_items.get(result_id)
        if not item or item.get("type") != "support":
            return None
        return support_comparison_view(result_id, item.get("result"), lifecycle=item.get("lifecycle"))

    def assessment_view(self, result_id: str):
        from .result_lifecycle import assessment_view
        return assessment_view(self.result_items[result_id])

    def visible_support_sources(self, member_ids: Sequence[str], *, project_data=None) -> dict[str, tuple]:
        """Return all checked sources, without silently choosing duplicates."""
        sources: dict[str, list] = {identifier: [] for identifier in member_ids}
        for result_id, item in sorted(self.history_items(project_data).items()):
            if item.get("type") != "support":
                continue
            for plan in getattr(item.get("result"), "plans", ()):
                identifier = getattr(plan, "support_id", None)
                if identifier in sources and self.support_plan_visible(item, identifier):
                    sources[identifier].append((result_id, plan))
        return {identifier: tuple(values) for identifier, values in sources.items()}

    def support_result_containers(self, zoning: str, member_ids: Sequence[str]) -> tuple[str, ...]:
        """Find complete or retained containers belonging to the current zoning."""
        members = set(member_ids)
        matches = []
        seen_sources = set()
        for result_id, item in sorted(self.result_items.items()):
            if item.get("type") != "support":
                continue
            scope = item.get("lifecycle", {}).get("scope_key")
            raw_plans = getattr(item.get("result"), "plans", None)
            plans = tuple(raw_plans) if isinstance(raw_plans, (list, tuple)) else ()
            identifiers = {getattr(plan, "support_id", None) for plan in plans}
            related = scope == zoning or bool(identifiers & members) or scope is None and result_id == zoning
            if not related:
                continue
            if (not plans or any(not isinstance(plan, support.SupportPlan) for plan in plans)
                    or any(not isinstance(identifier, str) or not identifier for identifier in identifiers)
                    or len(identifiers) != len(plans) or not identifiers <= members
                    or scope not in (None, zoning)):
                raise ValueError(f"成果 {result_id} 的支撐資料或分區歸屬無法解析，請先檢查成果。")
            if identifiers and identifiers <= members and (scope is None or scope == zoning):
                from .support_design_sources import source_key
                source = source_key(item)
                token = (source, zoning) if source is not None else (None, result_id)
                if token not in seen_sources:
                    matches.append(result_id)
                    seen_sources.add(token)
        return tuple(matches)

    def support_item_view(self, result_id: str | None) -> dict[str, Any] | None:
        if self._history is not None:
            return self.result_items.get(result_id)
        return copy.deepcopy(self._legacy_result_items.get(result_id))

    @staticmethod
    def waler_result_identity(result_id: str, item: Mapping) -> str:
        """Return the exact Waler ID, including the supported legacy fallback."""

        if not isinstance(item, Mapping) or item.get("type") != "waler":
            return ""
        result = item.get("result")
        if isinstance(result, Mapping):
            explicit_id = str(result.get("waler_id", "") or "").strip()
            if explicit_id:
                return explicit_id
        legacy_id, separator, _suffix = str(result_id or "").partition("-方案")
        return legacy_id.strip() if separator else ""

    @staticmethod
    def serialize_support_plan(plan) -> dict:
        return {
            "support_id": getattr(plan, "support_id", ""),
            "pieces": [
                list(piece) for piece in getattr(plan, "pieces", []) or []
            ],
            "joints": list(getattr(plan, "joints", []) or []),
            "gap": getattr(plan, "gap", 0),
            "jack_placements": support.placement_details(plan),
            "validation_issues": [
                {"code": issue.code, "message": issue.message, "facts": copy.deepcopy(issue.facts)}
                for issue in plan.validation_issues
            ],
            "not_evaluable_checks": list(plan.not_evaluable_checks),
            "score": getattr(plan, "score", 0),
            "valid": bool(getattr(plan, "valid", False)),
            "pile_centers": list(getattr(plan, "pile_centers", []) or []),
            "waler_centers": list(getattr(plan, "waler_centers", []) or []),
            "reason": getattr(plan, "reason", ""),
            "breakdown": dict(getattr(plan, "breakdown", {}) or {}),
            "material_spec": getattr(plan, "material_spec", ""),
            "shared_layout_group": getattr(plan, "shared_layout_group", ""),
        }

    @staticmethod
    def deserialize_support_plan(data: Mapping) -> support.SupportPlan:
        return support.SupportPlan(
            support_id=str(data.get("support_id", "") or ""),
            pieces=[
                (str(piece[0]), piece[1])
                for piece in list(data.get("pieces", []) or [])
                if isinstance(piece, (list, tuple)) and len(piece) == 2
            ],
            joints=list(data.get("joints", []) or []),
            gap=data.get("gap", 0),
            jack_placements=tuple(support.JackPlacement(**item) for item in data["jack_placements"]),
            validation_issues=tuple(support.SupportValidationIssue(
                item["code"], item["message"], copy.deepcopy(item["facts"])
            ) for item in data["validation_issues"]),
            not_evaluable_checks=tuple(data["not_evaluable_checks"]),
            score=data.get("score", 0),
            valid=bool(data.get("valid", False)),
            pile_centers=list(data.get("pile_centers", []) or []),
            waler_centers=list(data.get("waler_centers", []) or []),
            reason=str(data.get("reason", "") or ""),
            breakdown=dict(data.get("breakdown", {}) or {}),
            material_spec=str(data.get("material_spec", "") or ""),
            shared_layout_group=str(
                data.get("shared_layout_group", "") or ""
            ),
        )

    @classmethod
    def serialize_result_item(cls, result_id: str, item: Mapping) -> dict:
        result_type = item.get("type")
        result = item.get("result")
        if result_type == "support":
            serialized_result = {
                "total_score": getattr(result, "total_score", 0),
                "valid": bool(getattr(result, "valid", False)),
                "reason": getattr(result, "reason", ""),
                "single_score_total": getattr(result, "single_score_total", 0),
                "jack_region_penalty": getattr(result, "jack_region_penalty", 0),
                "material_ratio_penalty": getattr(
                    result,
                    "material_ratio_penalty",
                    0,
                ),
                "material_ratio_analysis": copy.deepcopy(
                    getattr(result, "material_ratio_analysis", {}) or {}
                ),
                "material_ratio_targets": copy.deepcopy(
                    getattr(result, "material_ratio_targets", {}) or {}
                ),
                "material_ratio_weight": getattr(
                    result,
                    "material_ratio_weight",
                    support.SUPPORT_MATERIAL_RATIO_WEIGHT,
                ),
                "min_jack_distance": getattr(result, "min_jack_distance", None),
                "search_diagnostics": copy.deepcopy(
                    getattr(result, "search_diagnostics", {}) or {}
                ),
                "plans": [
                    cls.serialize_support_plan(plan)
                    for plan in list(getattr(result, "plans", []) or [])
                ],
            }
        else:
            serialized_result = copy.deepcopy(result)

        payload = {
            "id": result_id,
            "type": result_type,
            "visible": bool(item.get("visible", True)),
            "result": serialized_result,
        }
        if "support_visibility" in item:
            payload["support_visibility"] = copy.deepcopy(
                item.get("support_visibility") or {}
            )
        if "lifecycle" in item:
            payload["lifecycle"] = copy.deepcopy(item["lifecycle"])
        if "retained_design_source" in item:
            payload["retained_design_source"] = copy.deepcopy(item["retained_design_source"])
        if 'elevation_rule_evidence' in item:
            from .elevation_rule_evidence import validate_item_evidence
            payload['elevation_rule_evidence'] = validate_item_evidence(item['elevation_rule_evidence'], item)
        return payload

    @classmethod
    def deserialize_result_item(cls, payload: Mapping) -> dict:
        result_type = payload.get("type")
        result = payload.get("result")
        if result_type == "support" and isinstance(result, Mapping):
            result = support.GlobalSolution(
                plans=[
                    cls.deserialize_support_plan(plan_data)
                    for plan_data in list(result.get("plans", []) or [])
                    if isinstance(plan_data, Mapping)
                ],
                total_score=result.get("total_score", 0),
                valid=bool(result.get("valid", False)),
                reason=str(result.get("reason", "") or ""),
                single_score_total=result.get("single_score_total", 0),
                jack_region_penalty=result.get("jack_region_penalty", 0),
                material_ratio_penalty=result.get("material_ratio_penalty", 0),
                material_ratio_analysis=dict(
                    result.get("material_ratio_analysis", {}) or {}
                ),
                material_ratio_targets=dict(
                    result.get("material_ratio_targets", {}) or {}
                ),
                material_ratio_weight=result.get(
                    "material_ratio_weight",
                    support.SUPPORT_MATERIAL_RATIO_WEIGHT,
                ),
                min_jack_distance=result.get("min_jack_distance", None),
                search_diagnostics=copy.deepcopy(
                    result.get("search_diagnostics", {}) or {}
                ),
            )
        else:
            result = copy.deepcopy(result)

        item = {
            "type": result_type,
            "result": result,
            "visible": bool(payload.get("visible", True)),
        }
        if isinstance(payload.get("support_visibility"), Mapping):
            item["support_visibility"] = copy.deepcopy(
                payload["support_visibility"]
            )
        if "lifecycle" in payload:
            item["lifecycle"] = copy.deepcopy(payload["lifecycle"])
        if "retained_design_source" in payload:
            item["retained_design_source"] = copy.deepcopy(payload["retained_design_source"])
        if 'elevation_rule_evidence' in payload:
            from .elevation_rule_evidence import validate_item_evidence
            item['elevation_rule_evidence'] = validate_item_evidence(payload['elevation_rule_evidence'], item)
        return item

    @classmethod
    def from_payload(cls, payload: Mapping | None) -> "ProjectResultModel":
        if not isinstance(payload, Mapping):
            return cls()
        if "format_version" in payload:
            return cls(last_calculated_time=payload.get("last_calculated_time"),
                       _history=ResultHistory.from_data(payload))
        best_solution = payload.get("best_solution") or {}
        result_items = {}
        if isinstance(best_solution, Mapping):
            for item_payload in list(best_solution.get("result_items", []) or []):
                if not isinstance(item_payload, Mapping):
                    continue
                result_id = str(item_payload.get("id", "") or "").strip()
                if result_id:
                    result_items[result_id] = cls.deserialize_result_item(
                        item_payload
                    )
        return cls(
            result_items=result_items,
            last_calculated_time=payload.get("last_calculated_time"),
            persisted_payload=copy.deepcopy(dict(payload)),
        )

    def to_payload(
        self,
        material_summary: Sequence[Mapping],
        *,
        now: Callable[[], datetime] = datetime.now,
    ) -> dict | None:
        if self._history is not None:
            return {**self._history.to_data(), "last_calculated_time": self.last_calculated_time}
        if not self.result_items:
            return None
        calculated_time = self.last_calculated_time
        return {
            "last_calculated_time": calculated_time,
            "material_summary": copy.deepcopy(list(material_summary)),
            "best_solution": {
                "result_items": [
                    self.serialize_result_item(result_id, item)
                    for result_id, item in sorted(self.result_items.items())
                ],
            },
        }

    def clear(self) -> None:
        self._legacy_result_items.clear()
        if self._history is not None:
            self._history = ResultHistory()
        self.last_calculated_time = None
        self.persisted_payload = None

    @staticmethod
    def solver_diagnostic_view(value) -> SolverDiagnosticView | None:
        """Normalize an algorithm diagnostic into a UI-safe result view."""

        diagnostics = solver_search.SolverDiagnostics.from_dict(value)
        if diagnostics is None:
            return None
        return SolverDiagnosticView(
            legal_solution_found=bool(diagnostics.legal_solution_found),
            search_was_escalated=bool(diagnostics.search_was_escalated),
            result_is_stable=bool(diagnostics.result_is_stable),
            search_limit_reached=bool(diagnostics.search_limit_reached),
            main_issue_message=str(diagnostics.main_issue_message or ""),
            affected_component_ids=tuple(
                str(component_id)
                for component_id in (diagnostics.affected_component_ids or ())
            ),
            component_candidate_counts={
                str(component_id): count
                for component_id, count in (
                    diagnostics.component_candidate_counts or {}
                ).items()
            },
        )

    def store_item(self, result_id: str, result_type: str, result, *, adoption_event_id: str | None = None) -> bool:
        """Append an adopted calculation; result_id is its source label only."""

        result_id = str(result_id).strip()
        if not result_id:
            return False
        from .result_history_projection import support_layout, waler_layout
        from uuid import uuid4
        if result_type == "support":
            layouts = [support_layout(plan, scope=result_id) for plan in result.plans]
            source = "zone-support"
        elif result_type == "waler":
            identifier = self.waler_result_identity(result_id, {"type": "waler", "result": result})
            layouts = [waler_layout(identifier, result)]
            source = "single-waler"
        else:
            raise ValueError("未知成果種類。")
        if not layouts:
            return False
        existing = any(batch.event_id == adoption_event_id for batch in self.batches.values()) if adoption_event_id is not None else False
        self.adopt_batch(layouts, source=source, event_id=adoption_event_id or str(uuid4()))
        if existing:
            return False
        return True

    def mark_updated(
        self,
        material_summary: Sequence[Mapping],
        *,
        now: Callable[[], datetime] = datetime.now,
    ) -> dict | None:
        """Refresh persisted result metadata after an application mutation."""

        self.last_calculated_time = now().isoformat(timespec="seconds")
        self.persisted_payload = self.to_payload(material_summary, now=now)
        return self.persisted_payload

    def stage_waler_global_result(
        self,
        global_result,
        *,
        excluded_waler_ids: Sequence[str] = (),
        project_data=None,
    ) -> GlobalWalerApplyPlan:
        """Validate and stage all result items selected by a global solve."""

        solution = getattr(global_result, "solution", None)
        diagnostics = getattr(global_result, "diagnostics", None)
        if solution is None or not bool(getattr(solution, "valid", False)):
            raise ValueError("全域圍令結果無效，未套用任何成果。")
        from .waler_solve_scope import validate_waler_scope_result
        validate_waler_scope_result(project_data, global_result)
        has_shared = any(candidate.payload.get("shared_layout_candidate") is not None
                         for candidate in solution.selected_candidates)
        if project_data is not None:
            from .double_waler_results import validate_global_waler_pairs
            validate_global_waler_pairs(project_data, global_result)
        elif has_shared:
            raise ValueError("採用雙圍令成果需要目前完整 Project context。")

        selected_candidates = tuple(
            getattr(solution, "selected_candidates", ()) or ()
        )
        selected_ids = [
            str(candidate.waler_id or "").strip()
            for candidate in selected_candidates
        ]
        if (
            not selected_candidates
            or any(not waler_id for waler_id in selected_ids)
            or len(selected_ids) != len(set(selected_ids))
        ):
            raise ValueError("全域圍令結果未對每支圍令提供唯一候選。")

        targets = dict(getattr(diagnostics, "target_ratio", {}) or {})
        raw_global_diagnostics = (
            diagnostics.to_dict()
            if diagnostics is not None and hasattr(diagnostics, "to_dict")
            else copy.deepcopy(diagnostics)
        )
        global_diagnostics = (
            dict(raw_global_diagnostics)
            if isinstance(raw_global_diagnostics, Mapping)
            else {}
        )
        changed_ids = tuple(
            getattr(solution, "changed_waler_ids", ()) or ()
        )
        global_diagnostics["solution_summary"] = {
            "total_short": solution.total_short,
            "total_mid": solution.total_mid,
            "total_long": solution.total_long,
            "total_out": solution.total_out,
            "short_ratio": solution.short_ratio,
            "mid_ratio": solution.mid_ratio,
            "long_ratio": solution.long_ratio,
            "ratio_deviation": solution.ratio_deviation,
            "total_out_distance_mm": solution.total_out_distance_mm,
            "changed_waler_count": solution.changed_waler_count,
            "changed_waler_ids": list(changed_ids),
        }

        staged_items = {}

        from .result_lifecycle import ensure_lifecycle, global_provenance
        provenance = global_provenance(global_result)
        for candidate in selected_candidates:
            record = global_result.local_result_for(candidate.waler_id)
            if record is None:
                raise ValueError(
                    f"全域結果缺少圍令 {candidate.waler_id} 的單支求解資料。"
                )
            waler_input = record.waler_input
            plan = copy.deepcopy(dict(candidate.payload))
            plan["ratio_targets"] = dict(targets)
            plan["segment_counts"] = {
                "short": candidate.short_count,
                "mid": candidate.mid_count,
                "long": candidate.long_count,
            }
            plan["global_candidate_rank"] = candidate.candidate_rank
            plan["global_local_regret"] = candidate.local_regret
            plan["global_material_counts"] = {
                "short": candidate.short_count,
                "mid": candidate.mid_count,
                "long": candidate.long_count,
                "out": candidate.out_count,
            }
            plan["global_out_distance_mm"] = candidate.out_distance_mm
            local_diagnostics = getattr(record.result, "diagnostics", None)
            result_id = f"{candidate.waler_id}-方案{candidate.candidate_rank}"
            staged_items[result_id] = {
                "type": "waler",
                "result": {
                    "waler_id": candidate.waler_id,
                    "option_index": candidate.candidate_rank,
                    "selected_plan": plan,
                    "ratio_targets": dict(targets),
                    "required_length": int(round(waler_input.total_length)),
                    "forbidden_points": list(waler_input.forbidden_points),
                    "joint_clearance": 300,
                    "min_piece_length": 1000,
                    "max_piece_length": 10000,
                    "material_spec": waler_input.material_spec,
                    "search_diagnostics": (
                        local_diagnostics.to_dict()
                        if local_diagnostics is not None
                        and hasattr(local_diagnostics, "to_dict")
                        else copy.deepcopy(local_diagnostics)
                    ),
                    "global_search_diagnostics": copy.deepcopy(
                        global_diagnostics
                    ),
                    "global_selected": True,
                    "result_series": "global",
                },
                "visible": True,
            }
            metadata = ensure_lifecycle(staged_items[result_id], candidate.waler_id, [candidate.waler_id])
            metadata["global_selection_provenance"] = copy.deepcopy(provenance)

        from .result_lifecycle import validate_lifecycles
        validate_lifecycles(
            {"struts": [], "walers": [{"WalerID": identifier} for identifier in selected_ids]},
            {"best_solution": {"result_items": [
                self.serialize_result_item(key, item) for key, item in staged_items.items()
                if item.get("lifecycle", {}).get("global_selection_provenance", {}).get("selection_id")
                == provenance["selection_id"]
            ]}},
        )

        from .result_history_projection import waler_layout
        from uuid import uuid4
        staged_results = copy.deepcopy(self)
        staged_results.enable_history()
        before = len(staged_results.batches)
        event_id = getattr(global_result, "adoption_event_id", None) or str(uuid4())
        layouts = []
        for item in staged_items.values():
            result = copy.deepcopy(item["result"])
            result.pop("global_search_diagnostics", None)
            layouts.append(waler_layout(result["waler_id"], result))
        batch_provenance = {"global_selection": provenance, "diagnostics": global_diagnostics}
        solve_scope = getattr(global_result, "solve_scope", None)
        if solve_scope is not None:
            batch_provenance["waler_solve_scope"] = solve_scope.provenance
        staged_results.adopt_batch(layouts, source="global-waler", event_id=event_id,
                                   provenance=batch_provenance)
        return GlobalWalerApplyPlan(
            result_items=staged_results.result_items,
            selected_candidates=selected_candidates,
            changed_waler_ids=changed_ids,
            solution=solution,
            project_results=staged_results,
            changed=len(staged_results.batches) != before,
        )

    def stage_single_waler_result(
        self,
        result: Mapping,
        walers: Sequence[Mapping],
        *, project_data=None,
    ) -> SingleWalerApplyPlan:
        """Validate and stage the top plans produced for one Waler."""

        waler_id = str(result.get("waler_id", "") or "").strip()
        if not waler_id:
            raise ValueError("錯誤：圍令結果缺少圍令編號")
        grouped = any(str(row.get("WalerID", "")).strip() == waler_id and row.get("SharedLayoutGroup") for row in walers)
        linked = isinstance(result.get("selected_plan"), Mapping) and result["selected_plan"].get("shared_layout_candidate") is not None
        if grouped or linked:
            if project_data is None:
                raise ValueError("採用雙圍令成果需要目前完整 Project context，禁止只更新半組。")
            from .double_waler_results import stage_double_waler_single_result
            return stage_double_waler_single_result(self, project_data, result)

        top_results = result.get("top_results")
        if top_results is None:
            selected_plan = result.get("selected_plan")
            top_results = [selected_plan] if selected_plan else []
        top_results = list(top_results or [])[:5]
        if not top_results:
            raise ValueError(f"錯誤：{waler_id} 沒有可儲存的圍令方案")
        selected = result.get("selected_plan")
        rank = result.get("selected_candidate_index")
        if rank is None and result.get("candidate_rank") is not None:
            if type(result["candidate_rank"]) is not int:
                raise ValueError("圍令候選名次無效。")
            rank = result["candidate_rank"] - 1
        if rank is not None and (type(rank) is not int or not 0 <= rank < 5):
            raise ValueError("圍令候選名次必須在本輪前五案內。")
        if selected is None:
            if rank is not None:
                if type(rank) is not int or not 0 <= rank < len(top_results):
                    raise ValueError("請選擇本輪有效的圍令候選。")
                selected = top_results[rank]
            elif len(top_results) == 1:
                selected = top_results[0]
            else:
                raise ValueError("請先明確選定一個圍令候選，再加入結果。")
        if not isinstance(selected, Mapping):
            raise ValueError("所選圍令候選結構無效。")
        top_results = [selected]

        ratio_targets = result.get("ratio_targets")
        required_length = result.get("required_length")
        forbidden_points = list(result.get("forbidden_points") or [])
        joint_clearance = result.get("joint_clearance", 300)
        min_piece_length = result.get("min_piece_length", 1000)
        max_piece_length = result.get("max_piece_length", 10000)
        search_diagnostics = copy.deepcopy(result.get("search_diagnostics"))
        material_spec = str(result.get("material_spec", "") or "").strip()
        if not material_spec:
            for row in walers:
                if str(row.get("WalerID", "") or "").strip() == waler_id:
                    material_spec = str(
                        row.get("material_spec", "") or ""
                    ).strip()
                    break

        staged_items = copy.deepcopy(dict(self.result_items))
        existing_waler_results = [
            (result_id, item)
            for result_id, item in staged_items.items()
            if self.waler_result_identity(result_id, item) == waler_id
        ]
        has_global_result = any(
            bool(item["result"].get("global_selected"))
            for _result_id, item in existing_waler_results
        )
        staged_items = {}

        for index, plan in enumerate(top_results, start=1):
            result_id = (
                f"{waler_id}-單支方案{index}"
                if has_global_result
                else f"{waler_id}-方案{index}"
            )
            staged_items[result_id] = {
                "type": "waler",
                "result": {
                    "waler_id": waler_id,
                    "option_index": (rank + 1) if rank is not None else index,
                    "candidate_rank": (rank + 1) if rank is not None else index,
                    "selected_plan": plan,
                    "ratio_targets": ratio_targets or plan.get("ratio_targets"),
                    "required_length": required_length,
                    "forbidden_points": forbidden_points,
                    "joint_clearance": joint_clearance,
                    "min_piece_length": min_piece_length,
                    "max_piece_length": max_piece_length,
                    "material_spec": material_spec,
                    "search_diagnostics": search_diagnostics,
                    "result_series": "single" if has_global_result else "",
                },
                "visible": False,
            }

        from .result_history_projection import waler_layout
        from uuid import uuid4
        staged_results = copy.deepcopy(self)
        staged_results.enable_history()
        before = len(staged_results.batches)
        result_data = next(iter(staged_items.values()))["result"]
        result_data["candidate_rank"] = result.get("candidate_rank", (rank + 1) if rank is not None else 1)
        staged_results.adopt_batch([waler_layout(waler_id, result_data)], source="single-waler",
                                   event_id=result.get("adoption_event_id") or str(uuid4()))
        return SingleWalerApplyPlan(
            result_items=staged_results.result_items,
            waler_id=waler_id,
            result_count=len(top_results),
            preserved_global_result=has_global_result,
            search_diagnostics=search_diagnostics,
            project_results=staged_results,
            changed=len(staged_results.batches) != before,
        )

    @staticmethod
    def _ordered_display_reasons(value) -> tuple[str, ...]:
        if value is None:
            candidates = ()
        elif isinstance(value, str):
            candidates = value.splitlines()
        elif isinstance(value, Sequence) and not isinstance(
            value,
            (bytes, bytearray),
        ):
            candidates = value
        else:
            candidates = (value,)

        ordered = []
        seen = set()
        for candidate in candidates:
            text = str(candidate or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            ordered.append(text)
        return tuple(ordered)

    def support_export_provenance(self, result_id, member_id, result=None, *, lifecycle=None):
        source = export_support_provenance(result_id, member_id, result, lifecycle=lifecycle)
        if self._history is not None:
            from .result_status import BATCH_SOURCE_LABELS
            batch = self.batches[result_id]
            source = replace(source, label=f"批次 {batch.sequence}／{BATCH_SOURCE_LABELS[batch.source]}；目前檢核請見成果狀態")
        return source

    def collect_visible_export_legality(self) -> tuple[ExportLegality, ...]:
        """Project committed validity onto each currently visible member."""

        if self._history is not None:
            from .result_status import verdict_reason
            history = self._history
            verdicts = history.current_validation
            combo = verdicts["combination"]
            rows = []
            for ref, key in sorted(history.selected_plan_ids.items()):
                record = history.plan_records[key]
                verdict = verdicts["plans"][key]
                rows.append(ExportLegality(
                    result_id=key if ref[0] == "waler" else record.batch_id,
                    member_kind=ref[0], member_id=ref[1], valid=verdict["state"] == "passed",
                    reasons=(verdict_reason(verdict),) if verdict_reason(verdict) else (),
                    elevation_status="", validation_state=verdict["state"],
                    combination_state=combo["state"], combination_reason=combo.get("reason", "")))
            return tuple(rows)

        from .elevation_rule_evidence import elevation_status
        projections = []
        for result_id, item in self.result_items.items():
            if not item.get("visible", True):
                continue
            result_type = item.get("type")
            result = item.get("result")

            if result_type == "waler" and isinstance(result, Mapping):
                plan = result.get("selected_plan") or {}
                if not isinstance(plan, Mapping):
                    continue
                member_id = str(
                    result.get("waler_id", "")
                    or self.waler_result_identity(result_id, item)
                    or result_id
                ).strip()
                if not member_id:
                    continue
                legality = plan.get("legality") or {}
                if not isinstance(legality, Mapping):
                    legality = {}
                valid = bool(
                    legality["valid"]
                    if "valid" in legality
                    else plan.get("valid", False)
                )
                raw_reasons = (
                    legality.get("violations")
                    if "violations" in legality
                    else plan.get("errors")
                )
                reasons = self._ordered_display_reasons(raw_reasons)
                projections.append(ExportLegality(
                    result_id=str(result_id),
                    member_kind="waler",
                    member_id=member_id,
                    elevation_status=elevation_status(item, member_id),
                    valid=valid,
                    reasons=(
                        ()
                        if valid
                        else reasons or ("未提供不合法原因",)
                    ),
                ))
                continue

            if result_type != "support" or result is None:
                continue
            support_visibility = item.get("support_visibility")
            for plan in list(getattr(result, "plans", []) or []):
                member_id = str(
                    getattr(plan, "support_id", "") or ""
                ).strip()
                if not member_id:
                    continue
                is_visible = (
                    bool(support_visibility.get(member_id, True))
                    if isinstance(support_visibility, Mapping)
                    and member_id in support_visibility
                    else bool(item.get("visible", True))
                )
                if not is_visible:
                    continue
                reasons = self._ordered_display_reasons(
                    getattr(plan, "reason", "")
                )
                valid = bool(getattr(plan, "valid", False)) and not reasons
                projections.append(ExportLegality(
                    result_id=str(result_id),
                    member_kind="support",
                    member_id=member_id,
                    elevation_status=elevation_status(item, member_id),
                    valid=valid,
                    reasons=(
                        ()
                        if valid
                        else reasons or ("未提供不合法原因",)
                    ),
                ))

        return tuple(sorted(
            projections,
            key=lambda row: (row.member_kind, row.member_id, row.result_id),
        ))

    @staticmethod
    def material_length_key(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number) or number <= 0:
            return None
        return int(number) if number.is_integer() else number

    @staticmethod
    def support_plan_visible(item: dict, support_id: str) -> bool:
        visibility = item.get("support_visibility", {})
        return bool(visibility.get(str(support_id), item.get("visible", True)))

    @classmethod
    def _material_detail_row(
        cls,
        *,
        result_id: str,
        usage: str,
        member_id: str,
        zoning: str,
        piece_index: int,
        material_type,
        material_spec: str,
        value,
        legality: ExportLegality,
        comparison_provenance: ExportSupportProvenance | None = None,
    ) -> MaterialDetailRow:
        length = cls.material_length_key(value)
        if length is None:
            raise MaterialDetailBuildError(
                f"{usage} {member_id} 的第 {piece_index} 段材料長度無效：{value!r}"
            )
        return MaterialDetailRow(
            result_id=str(result_id),
            usage=usage,
            member_id=member_id,
            zoning=zoning,
            piece_index=piece_index,
            material_type=str(material_type or "").strip().lower() or "other",
            material_spec=material_spec,
            length=length,
            valid=legality.valid,
            reasons=legality.reasons,
            comparison_provenance=comparison_provenance,
            elevation_status=legality.elevation_status,
            validation_state=legality.validation_state,
            combination_state=legality.combination_state,
            combination_reason=legality.combination_reason,
        )

    @staticmethod
    def _waler_material_pieces(plan: Mapping) -> list[tuple[object, object]]:
        pieces = list(plan.get("pieces", []) or [])
        if pieces:
            return pieces

        segments = list(plan.get("segments", []) or [])
        if not segments:
            segments = [
                assignment.get("stock_length")
                for assignment in list(plan.get("assignments", []) or [])
                if isinstance(assignment, Mapping)
            ]
        pieces = [("steel", length) for length in segments]
        adjustment = ProjectResultModel.material_length_key(
            plan.get("tail_adjustment", 0)
        )
        if adjustment is not None:
            pieces.append(("shim", adjustment))
        return pieces

    def collect_visible_material_details(
        self,
        legality_rows: Sequence[ExportLegality] | None = None,
    ) -> list[MaterialDetailRow]:
        """Return one row per physical piece in the currently visible plans."""

        if legality_rows is None:
            legality_rows = self.collect_visible_export_legality()
        legality_by_member = {
            (row.result_id, row.member_kind, row.member_id): row
            for row in legality_rows
        }
        details = []
        for result_id, item in sorted(self.result_items.items()):
            if not item.get("visible", True):
                continue
            result = item.get("result")
            if item.get("type") == "waler":
                if not isinstance(result, Mapping):
                    continue
                plan = result.get("selected_plan") or {}
                if not isinstance(plan, Mapping):
                    continue
                member_id = str(
                    result.get("waler_id", "") or result_id
                ).strip()
                material_spec = str(
                    result.get("material_spec", "") or ""
                ).strip()
                legality = legality_by_member.get(
                    (str(result_id), "waler", member_id)
                )
                if legality is None:
                    raise MaterialDetailBuildError(
                        f"圍令 {member_id} 缺少匯出合法性投影"
                    )
                for piece_index, piece in enumerate(
                    self._waler_material_pieces(plan),
                    start=1,
                ):
                    if not isinstance(piece, (list, tuple)) or len(piece) != 2:
                        raise MaterialDetailBuildError(
                            f"圍令 {member_id} 的第 {piece_index} 段材料格式無效：{piece!r}"
                        )
                    piece_type, value = piece
                    details.append(self._material_detail_row(
                        result_id=result_id,
                        usage="圍令",
                        member_id=member_id,
                        zoning="",
                        piece_index=piece_index,
                        material_type=piece_type,
                        material_spec=(
                            material_spec
                            if str(piece_type).strip().lower() == "steel"
                            else ""
                        ),
                        value=value,
                        legality=legality,
                    ))
                continue

            if item.get("type") != "support" or result is None:
                continue
            for plan in list(getattr(result, "plans", []) or []):
                member_id = str(
                    getattr(plan, "support_id", "") or ""
                ).strip()
                if not member_id or not self.support_plan_visible(
                    item,
                    member_id,
                ):
                    continue
                material_spec = str(
                    getattr(plan, "material_spec", "") or ""
                ).strip()
                legality = legality_by_member.get(
                    (str(result_id), "support", member_id)
                )
                if legality is None:
                    raise MaterialDetailBuildError(
                        f"支撐 {member_id} 缺少匯出合法性投影"
                    )
                for piece_index, piece in enumerate(
                    list(getattr(plan, "pieces", []) or []),
                    start=1,
                ):
                    if not isinstance(piece, (list, tuple)) or len(piece) != 2:
                        raise MaterialDetailBuildError(
                            f"支撐 {member_id} 的第 {piece_index} 段材料格式無效：{piece!r}"
                        )
                    piece_type, value = piece
                    details.append(self._material_detail_row(
                        result_id=result_id,
                        usage="支撐",
                        comparison_provenance=self.support_export_provenance(result_id, member_id, result, lifecycle=item.get("lifecycle")),
                        member_id=member_id,
                        zoning=str(item.get("lifecycle", {}).get("scope_key", result_id)),
                        piece_index=piece_index,
                        material_type=piece_type,
                        material_spec=(
                            material_spec
                            if str(piece_type).strip().lower() == "steel"
                            else ""
                        ),
                        value=value,
                        legality=legality,
                    ))
        return details

    def collect_visible_material_usage(self) -> Counter:
        usage = Counter()
        for item in self.result_items.values():
            if not item.get("visible", True):
                continue
            result = item.get("result")
            if item.get("type") == "waler":
                plan = (
                    (result.get("selected_plan") or {})
                    if isinstance(result, dict)
                    else {}
                )
                material_spec = (
                    str((result or {}).get("material_spec", "") or "").strip()
                    if isinstance(result, dict)
                    else ""
                )
                for piece_type, value in self._waler_material_pieces(plan):
                    if str(piece_type).strip().lower() != "steel":
                        continue
                    length = self.material_length_key(value)
                    if length is not None:
                        usage[("圍令", material_spec, length)] += 1
                continue

            if item.get("type") == "support":
                for plan in getattr(result, "plans", []) or []:
                    support_id = str(
                        getattr(plan, "support_id", "") or ""
                    ).strip()
                    if not self.support_plan_visible(item, support_id):
                        continue
                    material_spec = str(
                        getattr(plan, "material_spec", "") or ""
                    ).strip()
                    for piece_type, value in getattr(plan, "pieces", []) or []:
                        if str(piece_type).lower() != "steel":
                            continue
                        length = self.material_length_key(value)
                        if length is not None:
                            usage[("支撐", material_spec, length)] += 1
        return usage

    @classmethod
    def collect_inventory_quantities(cls, rows: Sequence[Mapping]) -> Counter:
        quantities = Counter()
        for row in rows:
            length = cls.material_length_key(row.get("Length"))
            try:
                quantity = float(row.get("Qty"))
            except (TypeError, ValueError):
                continue
            if (
                length is None
                or not math.isfinite(quantity)
                or quantity < 0
            ):
                continue
            quantity = int(quantity) if quantity.is_integer() else quantity
            usage = str(row.get("Usage", "") or "").strip()
            material_spec = str(row.get("Spec", "") or "").strip()
            quantities[(usage, material_spec, length)] += quantity
        return quantities

    @staticmethod
    def build_material_summary(
        usage: Mapping[tuple[str, str, int | float], int | float],
        quantity_lookup: QuantityLookup,
        *,
        unlimited_quantity: int | float,
    ) -> list[dict]:
        summary = []
        for usage_name, material_spec, length in sorted(usage):
            used_quantity = usage[(usage_name, material_spec, length)]
            inventory_quantity = quantity_lookup(
                material_spec,
                usage_name,
                length,
            )
            remaining_quantity = (
                unlimited_quantity
                if not material_spec
                else inventory_quantity - used_quantity
            )
            summary.append({
                "usage": usage_name,
                "material_spec": material_spec,
                "length": length,
                "used_qty": used_quantity,
                "inventory_qty": inventory_quantity,
                "remaining_qty": remaining_quantity,
            })
        return summary

__all__ = [
    "ExportLegality",
    "GlobalWalerApplyPlan",
    "MaterialDetailBuildError",
    "MaterialDetailRow",
    "ProjectResultModel",
    "SingleWalerApplyPlan",
    "SolverDiagnosticView",
]
