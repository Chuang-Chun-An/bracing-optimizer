"""Application services for validating and recalculating edited Solver plans."""

from __future__ import annotations
from bracing_optimizer.application.support_comparison import (
    complete_common_result, support_comparison_view, saved_neighbor_checks,
)

import copy
import math
from collections import Counter
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from bracing_optimizer.algorithms import support, wales
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import (
    InventoryLookup, SupportInputBuilder, validate_waler_forbidden_points,
)


_SUPPORT_JACK_REGION_PENALTY_WEIGHT = (
    support.SUPPORT_JACK_REGION_PENALTY_WEIGHT
)


@dataclass(frozen=True)
class SupportEditOptions:
    """Engineering options exposed to the support-plan editor."""

    piece_types: tuple[str, ...]
    steel_lengths: tuple[int, ...]
    shim_lengths: tuple[int, ...]
    jack_length: int
    default_steel_length: int
    default_shim_length: int


@dataclass(frozen=True)
class SupportPieceValidation:
    """Validation outcome for one ordered support-piece layout."""

    valid: bool
    issue_code: str = ""
    message: str = ""


@dataclass(frozen=True)
class SupportPlanAnalysis:
    """Solver-derived facts needed to present one support plan."""

    short_count: int
    short_steel_threshold: int
    short_penalty_weight: float
    joint_count: int
    joint_penalty_weight: float
    target_gap: int
    gap_penalty_weight: float
    quality_score: float
    region_group_penalty: float
    material_ratio_penalty: float
    group_penalty: float
    ranking_score: float
    minimum_jack_distance: float
    jack_region_penalty_weight: float
    neighbor_status: str = "no_neighbor"


@dataclass(frozen=True)
class SupportGlobalAnalysis:
    """Solver-derived facts needed to present one global support result."""

    counts: dict[str, object]
    ratios: dict[str, object]
    targets: dict[str, object]
    classified_total: int
    ratio_deviation: float
    material_ratio_weight: float
    material_ratio_penalty: float
    jack_region_penalty: float
    min_jack_distance: float | None
    minimum_jack_distance: float
    jack_distance_ok: bool | None
    spacing_status: str = "no_neighbor"


@dataclass(frozen=True)
class SupportEditContext:
    """Read-only data required to open the support-plan editor."""

    plan: Any
    config: Any
    options: SupportEditOptions


@dataclass(frozen=True)
class SupportPlanEditResult:
    """Staged replacement produced by one support-plan edit."""

    changed: bool
    solution: Any
    plan: Any
    updated_support_ids: tuple[str, ...]
    validation: SupportPieceValidation
    neighbor_checks: tuple[dict, ...]
    analysis: SupportPlanAnalysis
    complete_assessment: bool = True


@dataclass(frozen=True)
class SupportPlanEditBaseline:
    """Target-scoped committed state captured when a Support editor opens."""

    support_id: str
    shared_layout_group: str
    members: tuple[
        tuple[str, str, tuple[tuple[str, int], ...]],
        ...,
    ]
    required_joint_settings: tuple[tuple[str, tuple], ...] = ()
    engineering_context: tuple = ()


@dataclass(frozen=True)
class WalerPlanEditResult:
    """Staged replacement produced by one Waler-plan edit."""

    changed: bool
    result: dict
    plan: dict
    paired_results: tuple[tuple[str, dict], ...] = ()
    pair_baseline: tuple = ()


@dataclass(frozen=True)
class WalerPlanEditBaseline:
    """Target-scoped committed state captured when a Waler editor opens."""

    result_id: str
    identity: tuple[object, ...]
    segments: tuple[int, ...]
    recalculation_context: tuple[object, ...]


def _number(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _format_number(value) -> str:
    if isinstance(value, (int, float)):
        if float(value).is_integer():
            return str(int(value))
        return f"{value:.1f}"
    return str(value)


class SupportPlanEditing:
    """Re-evaluate a manually edited support plan or support group."""

    def __init__(self, project_data=None, support_input_builder=None):
        self.project_data = project_data
        self.support_input_builder = support_input_builder

    def config_by_id(self, support_id: str):
        if isinstance(self.project_data, ProjectDataModel):
            from .elevation_validation import require_valid_project
            require_valid_project(self.project_data)
        if self.project_data is None or self.support_input_builder is None:
            raise RuntimeError("支撐方案編輯服務缺少 ProjectDataModel 或 SupportInputBuilder。")
        if isinstance(self.project_data, ProjectDataModel) and isinstance(self.support_input_builder, SupportInputBuilder):
            from .engineering_facts import support_config
            return support_config(self.project_data, support_id)
        return self.support_input_builder.build_one(
            self.project_data,
            support_id,
        )

    @staticmethod
    def edit_options(config) -> SupportEditOptions:
        steel_lengths = tuple(support.configured_steel_lengths(config))
        shim_lengths = tuple(int(value) for value in support.SHIM_LENGTHS)
        default_shim_length = (
            150
            if 150 in shim_lengths
            else next((value for value in shim_lengths if value > 0), 0)
        )
        return SupportEditOptions(
            piece_types=("steel", "shim", "jack"),
            steel_lengths=steel_lengths,
            shim_lengths=shim_lengths,
            jack_length=int(support.JACK_LENGTH),
            default_steel_length=(steel_lengths[0] if steel_lengths else 5000),
            default_shim_length=default_shim_length,
        )

    def edit_context(self, solution, support_id: str) -> SupportEditContext:
        support_id = str(support_id or "")
        plan = next(
            (
                item
                for item in list(getattr(solution, "plans", []) or [])
                if str(getattr(item, "support_id", "")) == support_id
            ),
            None,
        )
        config = self.config_by_id(support_id)
        if plan is None or config is None:
            raise ValueError("找不到支撐方案或支撐設定資料。")
        return SupportEditContext(
            plan=plan,
            config=config,
            options=self.edit_options(config),
        )

    def semantic_baseline(
        self,
        solution,
        support_id: str,
    ) -> SupportPlanEditBaseline:
        """Capture only committed Support state that this edit can replace."""

        support_id = str(support_id or "")
        plans = list(getattr(solution, "plans", []) or [])
        target = next(
            (
                plan
                for plan in plans
                if str(getattr(plan, "support_id", "") or "")
                == support_id
            ),
            None,
        )
        if target is None:
            raise ValueError(f"找不到支撐方案 {support_id}。")

        shared_group = str(
            getattr(target, "shared_layout_group", "") or ""
        ).strip()
        members = [
            plan
            for plan in plans
            if (
                str(getattr(plan, "shared_layout_group", "") or "").strip()
                == shared_group
            )
        ] if shared_group else [target]
        if shared_group and len(members) != 2:
            raise ValueError(
                f"雙路支撐群組 {shared_group} 必須恰好包含兩支支撐。"
            )

        member_tokens = []
        for plan in members:
            member_id = str(getattr(plan, "support_id", "") or "")
            try:
                pieces = self._normalize_pieces(
                    getattr(plan, "pieces", ())
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"支撐方案 {member_id} 的構件格式錯誤。"
                ) from exc
            member_tokens.append((member_id, shared_group, pieces))

        return SupportPlanEditBaseline(
            support_id=support_id,
            shared_layout_group=shared_group,
            members=tuple(sorted(member_tokens, key=lambda item: item[0])),
            required_joint_settings=tuple(sorted(
                (member_id, tuple(self.config_by_id(member_id).required_joints))
                for member_id, _group, _pieces in member_tokens
            )),
            engineering_context=self._engineering_context(support_id),
        )

    def _engineering_context(self, support_id: str) -> tuple:
        if not isinstance(self.project_data, ProjectDataModel):
            return ()
        from .engineering_facts import support_layout_facts
        row = next((row for row in self.project_data.struts if str(row.get("StrutID", "")) == support_id), None)
        return (str(row.get("Zoning", "") or ""), support_layout_facts(self.project_data, support_id)) if row else ()

    def semantic_baseline_matches(
        self,
        solution,
        baseline: SupportPlanEditBaseline,
    ) -> bool:
        """Return whether the current committed target still matches baseline."""

        try:
            current = self.semantic_baseline(solution, baseline.support_id)
        except ValueError:
            return False
        return current == baseline

    def _zone_input_for_support(self, support_id: str):
        if (
            self.project_data is None
            or self.support_input_builder is None
            or not hasattr(self.support_input_builder, "build_zone")
            or not hasattr(self.project_data, "struts")
        ):
            return None
        row = next(
            (
                item for item in self.project_data.struts
                if str(item.get("StrutID", "") or "").strip()
                == str(support_id or "").strip()
            ),
            None,
        )
        if row is None:
            raise ValueError(f"找不到支撐 {support_id} 的 Project 幾何資料。")
        zoning = str(row.get("Zoning", "") or "").strip()
        build_geometry = getattr(self.support_input_builder,"build_geometry_zone",self.support_input_builder.build_zone)
        # The public builder validates the original complete Project. Scoping
        # first would lose unrelated gate errors and auxiliary proof hosts.
        data = self.project_data
        return build_geometry(data, zoning)

    @staticmethod
    def _assemble_solution_units(solution, zone_input):
        if zone_input is None:
            return None
        plans_by_id = {
            str(getattr(plan, "support_id", "") or ""): plan
            for plan in list(getattr(solution, "plans", []) or [])
        }
        assembled = []
        for unit in zone_input.units:
            member_plans = {}
            for member_id in unit.member_ids:
                plan = plans_by_id.get(member_id)
                if plan is None:
                    raise ValueError(f"找不到支撐方案 {member_id}。")
                member_plans[member_id] = [plan]
            candidates = support.assemble_support_unit_candidates(
                unit.unit_id,
                member_plans,
                require_shared_layout=unit.require_shared_layout,
                common_frame=zone_input.adjacency_contract.common_frame,
            )
            if len(candidates) != 1:
                raise ValueError(f"支撐單元 {unit.unit_id} 無法建立唯一人工方案。")
            assembled.append(candidates[0])
        return assembled

    @staticmethod
    def _normalize_pieces(
        pieces: Sequence[tuple[str, int]],
    ) -> tuple[tuple[str, int], ...]:
        try:
            normalized = tuple(
                (str(kind).strip().lower(), int(round(float(length))))
                for kind, length in pieces
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("類型或長度格式錯誤") from exc

        if any(
            kind not in ("steel", "shim", "jack") or length <= 0
            for kind, length in normalized
        ):
            raise ValueError("類型或長度格式錯誤")
        return normalized

    @staticmethod
    def _validate_normalized_pieces(
        config,
        normalized: Sequence[tuple[str, int]],
    ) -> SupportPieceValidation:
        layout_validation = support.validate_support_layout(
            config,
            list(normalized),
        )
        if layout_validation.reason_issues:
            issue = layout_validation.reason_issues[0]
            return SupportPieceValidation(
                valid=False,
                issue_code=issue.code,
                message=f"❌ {issue.message}",
            )

        allowed_steel_lengths = support.configured_steel_lengths(config)
        for kind, length in normalized:
            if kind == "steel" and length not in allowed_steel_lengths:
                return SupportPieceValidation(
                    valid=False,
                    issue_code="invalid_steel_length",
                    message=f"❌ 鋼材長度不合法：{length} mm",
                )
        return SupportPieceValidation(valid=True)

    @classmethod
    def validate_pieces(
        cls,
        config,
        pieces: Sequence[tuple[str, int]],
    ) -> SupportPieceValidation:
        try:
            normalized = cls._normalize_pieces(pieces)
        except (TypeError, ValueError):
            return SupportPieceValidation(
                valid=False,
                issue_code="invalid_piece_format",
                message="❌ 類型或長度格式錯誤",
            )
        return cls._validate_normalized_pieces(config, normalized)

    def stage_edit(
        self,
        solution,
        support_id: str,
        pieces: Sequence[tuple[str, int]],
    ) -> SupportPlanEditResult:
        """Stage one manual edit without mutating the source solution."""

        support_id = str(support_id or "")
        context = self.edit_context(solution, support_id)
        try:
            normalized_pieces = self._normalize_pieces(pieces)
        except (TypeError, ValueError) as exc:
            raise ValueError("❌ 類型或長度格式錯誤") from exc
        validation = self._validate_normalized_pieces(
            context.config,
            normalized_pieces,
        )
        source_plans = list(getattr(solution, "plans", []) or [])
        shared_group = str(
            getattr(context.plan, "shared_layout_group", "") or ""
        ).strip()
        target_ids = (
            [
                str(getattr(plan, "support_id", "") or "")
                for plan in source_plans
                if str(
                    getattr(plan, "shared_layout_group", "") or ""
                ).strip() == shared_group
            ]
            if shared_group
            else [support_id]
        )
        if shared_group and len(target_ids) != 2:
            raise ValueError(f"雙路支撐群組 {shared_group} 的方案不完整，必須同批次包含兩支。")
        if isinstance(self.project_data, ProjectDataModel):
            current_row = next((row for row in self.project_data.struts
                                if str(row.get("StrutID", "")) == support_id), None)
            current_group = str((current_row or {}).get("SharedLayoutGroup", "") or "").strip()
            current_members = {str(row.get("StrutID", "")) for row in self.project_data.struts
                               if current_group and str(row.get("SharedLayoutGroup", "") or "").strip() == current_group}
            if current_row is not None and (current_group != shared_group or (current_group and current_members != set(target_ids))):
                raise ValueError("目前共構單位與方案不一致，無法可靠對應必要的兩支方案。")
        source_plans_by_id = {
            str(getattr(plan, "support_id", "") or ""): plan
            for plan in source_plans
        }
        changed = False
        for member_id in target_ids:
            member_plan = source_plans_by_id.get(member_id)
            try:
                current_pieces = self._normalize_pieces(
                    getattr(member_plan, "pieces", ())
                )
            except (TypeError, ValueError):
                changed = True
                break
            if current_pieces != normalized_pieces:
                changed = True
                break

        if not changed:
            # Same-layout confirmation is a snapshot view, not a new common
            # assessment. In particular it must not require new target/geometry
            # gates for an otherwise loadable historical result.
            orientation_guard=getattr(self.support_input_builder,"validate_zone_orientation",None)
            if callable(orientation_guard):
                row=next((row for row in self.project_data.struts if str(row.get("StrutID",""))==support_id),None)
                if row is not None:
                    from .engineering_facts import scoped_zone_data
                    zone = str(row.get("Zoning", "") or "").strip()
                    if zone:
                        orientation_guard(scoped_zone_data(self.project_data, zone), zone)
            neighbor_checks = saved_neighbor_checks(solution,support_id)
            return SupportPlanEditResult(
                changed=False,
                solution=solution,
                plan=context.plan,
                updated_support_ids=(),
                validation=validation,
                neighbor_checks=neighbor_checks,
                analysis=self.analyze_plan(
                    context.plan,
                    neighbor_checks,
                    solution,
                ),
            )

        row = next((row for row in getattr(self.project_data, "struts", ())
                    if str(row.get("StrutID", "")) == support_id), None)
        if row is not None:
            zone = str(row.get("Zoning", "") or "").strip()
            orientation_guard = getattr(self.support_input_builder, "validate_zone_orientation", None)
            if zone and callable(orientation_guard):
                from .engineering_facts import scoped_zone_data
                orientation_guard(scoped_zone_data(self.project_data, zone), zone)

        configs = {}
        for member_id in target_ids:
            config = self.config_by_id(member_id)
            if config is None:
                raise ValueError(f"找不到支撐 {member_id} 的設定資料。")
            configs[member_id] = config

        staged_solution = copy.deepcopy(solution)
        staged_plans = list(getattr(staged_solution, "plans", []) or [])
        updated_ids = []
        for index, plan in enumerate(staged_plans):
            member_id = str(getattr(plan, "support_id", "") or "")
            if member_id not in configs:
                continue
            staged_plans[index] = support.evaluate_single_support(
                configs[member_id],
                list(normalized_pieces),
            )
            updated_ids.append(member_id)
        if not updated_ids:
            raise ValueError(f"找不到支撐方案 {support_id}。")

        staged_solution.plans = staged_plans
        # Draft editing evaluates only the target/shared layouts. Current full
        # combination judgments belong exclusively to ValidateProjectResults.
        edited_plan = next(plan for plan in staged_plans if plan.support_id == support_id)
        return SupportPlanEditResult(
            True, staged_solution, edited_plan, tuple(updated_ids), validation, (),
            self.analyze_plan(edited_plan, (), None), complete_assessment=False,
        )

    @staticmethod
    def analyze_plan(plan, neighbor_checks=None, solution=None) -> SupportPlanAnalysis:
        breakdown = dict(getattr(plan, "breakdown", {}) or {})
        short_penalty = float(breakdown.get("short_penalty", 0.0) or 0.0)
        joint_penalty = float(breakdown.get("joint_penalty", 0.0) or 0.0)
        gap_penalty = float(breakdown.get("gap_penalty", 0.0) or 0.0)
        jack_edge_penalty = float(
            breakdown.get("jack_edge_penalty", 0.0) or 0.0
        )
        invalid_penalty = float(
            breakdown.get("invalid_penalty", 0.0) or 0.0
        )
        short_count = sum(
            1
            for kind, length in list(getattr(plan, "pieces", []) or [])
            if kind == "steel"
            and length < support.SUPPORT_SHORT_STEEL_THRESHOLD
        )
        joint_count = len(getattr(plan, "joints", []) or [])
        quality_score = (
            short_penalty
            + joint_penalty
            + gap_penalty
            + jack_edge_penalty
        )
        region_group_penalty = sum(
            float(item.get("penalty", 0.0) or 0.0)
            for item in neighbor_checks or []
        )
        material_ratio_penalty = (
            float(
                getattr(solution, "material_ratio_penalty", 0.0) or 0.0
            )
            if solution is not None
            else 0.0
        )
        group_penalty = region_group_penalty + material_ratio_penalty
        return SupportPlanAnalysis(
            neighbor_status=("applicable_comparisons" if any(item.get("comparisons") for item in neighbor_checks or [])
                             else "no_actual_jack_pairs" if neighbor_checks else "no_neighbor"),
            short_count=short_count,
            short_steel_threshold=int(support.SUPPORT_SHORT_STEEL_THRESHOLD),
            short_penalty_weight=float(
                support.SUPPORT_SHORT_STEEL_PENALTY_WEIGHT
            ),
            joint_count=joint_count,
            joint_penalty_weight=float(support.SUPPORT_JOINT_PENALTY_WEIGHT),
            target_gap=int(support.TARGET_GAP),
            gap_penalty_weight=float(support.SUPPORT_GAP_PENALTY_WEIGHT),
            quality_score=quality_score,
            region_group_penalty=region_group_penalty,
            material_ratio_penalty=material_ratio_penalty,
            group_penalty=group_penalty,
            ranking_score=quality_score + invalid_penalty + group_penalty,
            minimum_jack_distance=float(
                support.MIN_JACK_DISTANCE_BETWEEN_SUPPORTS
            ),
            jack_region_penalty_weight=float(
                _SUPPORT_JACK_REGION_PENALTY_WEIGHT
            ),
        )

    @staticmethod
    def global_analysis(solution) -> SupportGlobalAnalysis:
        analysis = dict(
            getattr(solution, "material_ratio_analysis", {}) or {}
        )
        min_distance = getattr(solution, "min_jack_distance", None)
        minimum_distance = float(
            support.MIN_JACK_DISTANCE_BETWEEN_SUPPORTS
        )
        view = support_comparison_view('', solution)
        return SupportGlobalAnalysis(
            spacing_status=view.spacing_status,
            counts=dict(analysis.get("counts", {}) or {}),
            ratios=dict(analysis.get("ratios", {}) or {}),
            targets=dict(analysis.get("targets", {}) or {}),
            classified_total=int(analysis.get("classified_total", 0) or 0),
            ratio_deviation=float(
                analysis.get("ratio_deviation", 0.0) or 0.0
            ),
            material_ratio_weight=float(
                analysis.get(
                    "weight",
                    support.SUPPORT_MATERIAL_RATIO_WEIGHT,
                )
                or 0.0
            ),
            material_ratio_penalty=float(
                analysis.get("penalty", 0.0) or 0.0
            ),
            jack_region_penalty=float(
                getattr(solution, "jack_region_penalty", 0.0) or 0.0
            ),
            min_jack_distance=min_distance,
            minimum_jack_distance=minimum_distance,
            jack_distance_ok=view.saved_spacing_verdict,
        )

    @staticmethod
    def recalculate_global_solution(solution, *, unit_candidates=None):
        plans = list(getattr(solution, "plans", []) or [])
        valid = all(
            getattr(plan, "valid", False) and not getattr(plan, "reason", "")
            for plan in plans
        ) and support.shared_layout_groups_valid(plans)
        reasons = []
        if not support.shared_layout_groups_valid(plans):
            reasons.append("雙路支撐群組的材料配置不一致")
        units = list(unit_candidates) if unit_candidates is not None else None
        if units is not None:
            for previous, current in zip(units, units[1:]):
                evaluation = support.evaluate_support_unit_pair(previous, current)
                if not evaluation.valid:
                    valid = False
                    reasons.append(
                        f"{previous.unit_id} 與 {current.unit_id} 千斤頂距離不足"
                    )
        else:
            for previous, current in zip(plans, plans[1:]):
                ok, _penalty = support.pair_penalty(previous, current)
                if not ok:
                    valid = False
                    reasons.append(
                        f"{getattr(previous, 'support_id', '')} 與 "
                        f"{getattr(current, 'support_id', '')} 千斤頂距離不足"
                    )
        recalculated = support.make_global_solution(
            plans,
            material_ratio_targets=(
                getattr(solution, "material_ratio_targets", None)
                or support.default_material_ratio_targets()
            ),
            material_ratio_weight=getattr(
                solution,
                "material_ratio_weight",
                support.SUPPORT_MATERIAL_RATIO_WEIGHT,
            ),
            valid=valid,
            reason="；".join(reasons),
            unit_candidates=units,
        )
        for attribute in (
            "total_score",
            "reason",
            "single_score_total",
            "jack_region_penalty",
            "material_ratio_penalty",
            "material_ratio_analysis",
            "material_ratio_targets",
            "material_ratio_weight",
            "min_jack_distance",
        ):
            setattr(solution, attribute, getattr(recalculated, attribute))
        solution.valid = valid
        if units is not None:
            solution._adjacency_units = units
        solution.group_penalty = (
            recalculated.jack_region_penalty
            + recalculated.material_ratio_penalty
        )
        return solution.group_penalty, reasons

    @staticmethod
    def find_forbidden_zone_hit(plan, config):
        hits = support.forbidden_piece_joint_hits(
            list(getattr(plan, "pieces", []) or []),
            config,
        )
        if hits:
            return hits[0]
        return None

    @staticmethod
    def neighbor_checks(
        solution,
        support_id: str,
        *,
        unit_candidates=None,
    ) -> list[dict]:
        plans = list(getattr(solution, "plans", []) or [])
        if unit_candidates is not None:
            units = list(unit_candidates)
            unit_index = next(
                (
                    index for index, unit in enumerate(units)
                    if str(support_id) in unit.member_ids
                ),
                None,
            )
            if unit_index is None:
                return []
            checks = []
            if unit_index > 0:
                checks.append(SupportPlanEditing._neighbor_unit_check(
                    units[unit_index - 1],
                    units[unit_index],
                    relation="前一支支撐",
                    current_is_second=True,
                ))
            if unit_index + 1 < len(units):
                checks.append(SupportPlanEditing._neighbor_unit_check(
                    units[unit_index],
                    units[unit_index + 1],
                    relation="下一支支撐",
                    current_is_second=False,
                ))
            return checks
        index = next(
            (
                position
                for position, plan in enumerate(plans)
                if str(getattr(plan, "support_id", "")) == str(support_id)
            ),
            None,
        )
        if index is None:
            return []

        checks = []
        current = plans[index]
        previous_index = next(
            (
                position
                for position in range(index - 1, -1, -1)
                if not support.plans_share_layout_group(
                    plans[position],
                    current,
                )
            ),
            None,
        )
        if previous_index is not None:
            checks.append(
                SupportPlanEditing._neighbor_check(
                    plans[previous_index],
                    current,
                    relation="前一支支撐",
                    current_is_second=True,
                )
            )
        next_index = next(
            (
                position
                for position in range(index + 1, len(plans))
                if not support.plans_share_layout_group(
                    current,
                    plans[position],
                )
            ),
            None,
        )
        if next_index is not None:
            checks.append(
                SupportPlanEditing._neighbor_check(
                    current,
                    plans[next_index],
                    relation="下一支支撐",
                    current_is_second=False,
                )
            )
        return checks

    @staticmethod
    def _neighbor_unit_check(
        first,
        second,
        *,
        relation: str,
        current_is_second: bool,
    ):
        evaluation = support.evaluate_support_unit_pair(first, second)
        current = second if current_is_second else first
        neighbor = first if current_is_second else second
        return {
            "relation": relation,
            "support_id": "、".join(neighbor.member_ids),
            "unit_id": neighbor.unit_id,
            "member_ids": neighbor.member_ids,
            "distance": evaluation.distance,
            "ok": evaluation.valid,
            "penalty": float(evaluation.region_penalty),
            "current_region": tuple(item.region_id for item in current.jack_placements),
            "neighbor_region": tuple(item.region_id for item in neighbor.jack_placements),
            "status": evaluation.status,
            "comparisons": tuple(evaluation.comparisons),
            "first_unit_id": evaluation.first_unit_id,
            "second_unit_id": evaluation.second_unit_id,
            "minimum_distance": float(
                support.MIN_JACK_DISTANCE_BETWEEN_SUPPORTS
            ),
            "region_penalty_weight": float(
                support.SUPPORT_JACK_REGION_PENALTY_WEIGHT
            ),
            "region_penalty": float(evaluation.region_penalty),
        }

    @staticmethod
    def _neighbor_check(first, second, *, relation: str, current_is_second: bool):
        return SupportPlanEditing._neighbor_unit_check(
            support._normal_unit_from_plan(first),
            support._normal_unit_from_plan(second),
            relation=relation,
            current_is_second=current_is_second,
        )


class WalerPlanEditing:
    """Re-evaluate one edited Waler result against project data."""

    def __init__(self, project_data: ProjectDataModel, *, project_results=None):
        from .elevation_validation import require_valid_project
        require_valid_project(project_data)
        self.project_data = project_data
        self.inventory = InventoryLookup(project_data.inventory)
        self.project_results = project_results

    def required_length(self, waler_id: str, result=None) -> int | None:
        result = result or {}
        value = result.get("required_length") if isinstance(result, dict) else None
        if value is not None:
            number = _number(value)
            if number is not None:
                return int(round(number))

        row = next(
            (
                item
                for item in self.project_data.walers
                if str(item.get("WalerID", "")).strip()
                == str(waler_id).strip()
            ),
            None,
        )
        if not row:
            return None
        coordinates = tuple(
            _number(row.get(field))
            for field in ("StartX", "StartY", "EndX", "EndY")
        )
        if any(value is None for value in coordinates):
            return None
        start_x, start_y, end_x, end_y = coordinates
        return int(round(math.hypot(end_x - start_x, end_y - start_y)))

    @staticmethod
    def _normalize_segments(segments) -> tuple[int, ...]:
        try:
            normalized = tuple(int(round(float(value))) for value in segments)
        except (TypeError, ValueError) as exc:
            raise ValueError("料長格式錯誤") from exc
        if any(value <= 0 for value in normalized):
            raise ValueError("料長格式錯誤")
        return normalized

    @staticmethod
    def _normalized_ratio_targets(source) -> tuple[float, float, float]:
        source = source or {}

        def value(key, legacy_key, default):
            try:
                return float(source.get(key, source.get(legacy_key, default)))
            except (AttributeError, TypeError, ValueError):
                return default

        return (
            value("short", "short_segment_ratio_target", 0.2),
            value("mid", "mid_segment_ratio_target", 0.5),
            value("long", "long_segment_ratio_target", 0.3),
        )

    def semantic_baseline(
        self,
        result_id: str,
        result: Mapping[str, object],
    ) -> WalerPlanEditBaseline:
        from .elevation_validation import require_valid_project
        require_valid_project(self.project_data)
        """Capture Waler identity, segments, and required recalculation inputs."""

        if not isinstance(result, Mapping):
            raise ValueError("圍令方案資料格式不正確")
        plan = result.get("selected_plan") or {}
        if not isinstance(plan, Mapping):
            raise ValueError("圍令方案資料格式不正確")
        waler_id = str(result.get("waler_id", "") or "").strip()
        material_spec = str(
            result.get("material_spec", plan.get("material_spec", "")) or ""
        ).strip()
        ratio_source = result.get("ratio_targets") or plan.get("ratio_targets")
        ratio_targets = self._normalized_ratio_targets(ratio_source)
        forbidden_points = validate_waler_forbidden_points(
            result.get("forbidden_points") or [], waler_id=waler_id,
        )
        stock_signature = tuple(
            (
                str(item.get("id", "") or ""),
                item.get("length"),
                item.get("qty"),
            )
            for item in self.inventory.stock_items(material_spec, "圍令")
        )
        context = (
            material_spec,
            self.required_length(waler_id, dict(result)),
            forbidden_points,
            int(round(float(result.get("min_piece_length", 1000) or 1000))),
            int(round(float(result.get("max_piece_length", 10000) or 10000))),
            int(round(float(result.get("joint_clearance", 300) or 300))),
            ratio_targets,
            tuple(self.inventory.purchasable_lengths(material_spec, "圍令")),
            stock_signature,
        )
        identity = (
            waler_id,
            result.get("option_index"),
            result.get("result_series"),
            bool(result.get("global_selected", False)),
        )
        row = next((row for row in self.project_data.walers if str(row.get("WalerID", "")).strip() == waler_id), {})
        if row.get("SharedLayoutGroup"):
            from .double_waler_editing import paired_editor_context
            context = (*context, paired_editor_context(self, str(result_id))[3])
        return WalerPlanEditBaseline(
            result_id=str(result_id),
            identity=identity,
            segments=self._normalize_segments(plan.get("segments") or []),
            recalculation_context=context,
        )

    def semantic_baseline_matches(
        self,
        result_id: str,
        result: Mapping[str, object],
        baseline: WalerPlanEditBaseline,
    ) -> bool:
        """Return whether the current committed Waler target matches baseline."""

        try:
            current = self.semantic_baseline(result_id, result)
        except (TypeError, ValueError):
            return False
        return current == baseline

    def stage_edit(self, result, segments, *, result_id: str | None = None) -> WalerPlanEditResult:
        from .elevation_validation import require_valid_project
        require_valid_project(self.project_data)
        """Stage one Waler edit without mutating the committed result."""

        if not isinstance(result, dict):
            raise ValueError("圍令方案資料格式不正確")
        identifier = str(result.get("waler_id", "")).strip()
        if any(str(row.get("WalerID", "")).strip() == identifier and row.get("SharedLayoutGroup")
               for row in self.project_data.walers):
            from .double_waler_editing import stage_paired_waler_edit
            if result_id is None:
                raise ValueError("雙圍令 Editor 缺少確切歷史方案身分。")
            return stage_paired_waler_edit(self, result_id, result, segments)
        base_plan = result.get("selected_plan") or {}
        if not isinstance(base_plan, dict):
            raise ValueError("圍令方案資料格式不正確")
        normalized = self._normalize_segments(segments)
        try:
            current_segments = self._normalize_segments(
                base_plan.get("segments") or []
            )
        except ValueError:
            current_segments = ()
        if normalized == current_segments:
            return WalerPlanEditResult(
                changed=False,
                result=result,
                plan=base_plan,
            )

        waler_id = str(result.get("waler_id", "") or "").strip()
        ratio_targets = (
            result.get("ratio_targets") or base_plan.get("ratio_targets")
        )
        edited_plan = self.recalculate(
            base_plan,
            normalized,
            ratio_targets=ratio_targets,
            waler_id=waler_id,
            result_context=result,
        )
        edited_plan.pop("custom", None)
        staged_result = copy.deepcopy(result)
        staged_result["selected_plan"] = edited_plan
        staged_result["ratio_targets"] = (
            ratio_targets or edited_plan.get("ratio_targets")
        )
        staged_result["manual_modified"] = True
        for legacy_key in ("custom", "custom_label", "source_result_id"):
            staged_result.pop(legacy_key, None)
        return WalerPlanEditResult(
            changed=True,
            result=staged_result,
            plan=edited_plan,
        )

    def recalculate(
        self,
        base_plan,
        segments,
        ratio_targets=None,
        *,
        waler_id=None,
        result_context=None,
    ) -> dict:
        from .elevation_validation import require_valid_project
        require_valid_project(self.project_data)
        base_plan = base_plan or {}
        result_context = result_context or {}
        material_spec = str(
            result_context.get(
                "material_spec",
                base_plan.get("material_spec", ""),
            )
            or ""
        ).strip()
        segments = list(self._normalize_segments(segments))
        joints = []
        position = 0
        for segment in segments[:-1]:
            position += segment
            joints.append(position)

        targets_source = ratio_targets or base_plan.get("ratio_targets") or {}

        def target_value(key, legacy_key, default):
            try:
                value = targets_source.get(
                    key,
                    targets_source.get(legacy_key, default),
                )
                return float(value)
            except (TypeError, ValueError):
                return default

        targets = {
            "short": target_value(
                "short",
                "short_segment_ratio_target",
                0.2,
            ),
            "mid": target_value("mid", "mid_segment_ratio_target", 0.5),
            "long": target_value("long", "long_segment_ratio_target", 0.3),
        }
        purchasable_lengths = self.inventory.purchasable_lengths(
            material_spec,
            "圍令",
        )
        steel_length = sum(segments)
        required_length = (
            self.required_length(waler_id, result_context)
            if waler_id
            else None
        )
        if required_length is None:
            required_length = int(
                round(float(base_plan.get("required_length", steel_length)))
            )

        config = wales.Config(
            total_length=required_length,
            support_points=list(validate_waler_forbidden_points(
                result_context.get("forbidden_points") or [], waler_id=waler_id or "",
            )),
            candidate_joint_points=list(joints),
            min_piece_length=int(round(float(
                result_context.get("min_piece_length", 1000) or 1000
            ))),
            max_piece_length=int(round(float(
                result_context.get("max_piece_length", 10000) or 10000
            ))),
            joint_clearance_to_support=int(round(float(
                result_context.get("joint_clearance", 300) or 300
            ))),
            purchasable_lengths=purchasable_lengths,
            short_segment_ratio_target=targets["short"],
            mid_segment_ratio_target=targets["mid"],
            long_segment_ratio_target=targets["long"],
        )
        evaluation = wales.evaluate_waler_plan(
            segments,
            joints,
            config,
            self.inventory.stock_items(material_spec, "圍令"),
            required_length=required_length,
        )
        pieces = [("steel", length) for length in segments]
        if evaluation.tail_adjustment:
            pieces.append(("shim", evaluation.tail_adjustment))
        issue_codes = {issue.code for issue in evaluation.issues}
        errors = []
        if wales.ISSUE_SEGMENT_NOT_PURCHASABLE in issue_codes:
            errors.append("部分料長不在庫存可購買長度內，材料配置未完成。")
        elif wales.ISSUE_ALLOCATION_UNAVAILABLE in issue_codes:
            errors.append("無法配料，可能無合適庫存或可購買長度")

        plan = copy.deepcopy(base_plan)
        plan.update({
            "joints": joints,
            "segments": segments,
            "assignments": (
                None
                if evaluation.assignments is None
                else list(evaluation.assignments)
            ),
            "total_waste": evaluation.total_waste,
            "buy_count": evaluation.buy_count,
            "distinct_groups": evaluation.distinct_groups,
            "length_variation": evaluation.length_variation,
            "under_4000_segment_count": (
                evaluation.under_4000_segment_count
            ),
            "segment_counts": evaluation.segment_counts,
            "segment_ratios": evaluation.segment_ratios,
            "ratio_targets": targets,
            "ratio_penalty": evaluation.ratio_penalty,
            "joint_count": evaluation.joint_count,
            "score": evaluation.local_score,
            "valid": evaluation.valid,
            "errors": errors,
            "required_length": required_length,
            "steel_length": steel_length,
            "tail_adjustment": evaluation.tail_adjustment,
            "gap": evaluation.gap,
            "pieces": pieces,
        })
        if waler_id:
            legality = self._project_legality(
                evaluation,
                required_length=required_length,
                segments=segments,
                material_spec=material_spec,
            )
            plan["legality"] = legality
            plan["valid"] = bool(legality.get("valid"))
        return plan

    def validate(self, *, waler_id, segments, joints, result=None) -> dict:
        result = result or {}
        required_length = self.required_length(waler_id, result)
        current_length = sum(segments)
        if required_length is None:
            return {
                "valid": False,
                "summary": "❌ 無法取得需求長度",
                "violations": ["無法取得需求長度"],
                "details": ["❌ 無法取得需求長度"],
                "warnings": [],
                "required_length": None,
                "current_length": current_length,
                "tail_adjustment": 0,
                "gap": None,
            }
        forbidden_points = list(validate_waler_forbidden_points(
            result.get("forbidden_points") or [], waler_id=waler_id,
        ))
        joint_clearance = int(
            round(float(result.get("joint_clearance", 300) or 300))
        )
        min_piece_length = int(
            round(float(result.get("min_piece_length", 1000) or 1000))
        )
        max_piece_length = int(
            round(float(result.get("max_piece_length", 10000) or 10000))
        )
        material_spec = str(result.get("material_spec", "") or "").strip()
        purchasable_lengths = self.inventory.purchasable_lengths(
            material_spec,
            "圍令",
        )
        config = wales.Config(
            total_length=required_length,
            support_points=forbidden_points,
            candidate_joint_points=list(joints),
            min_piece_length=min_piece_length,
            max_piece_length=max_piece_length,
            joint_clearance_to_support=joint_clearance,
            purchasable_lengths=purchasable_lengths,
        )
        evaluation = wales.evaluate_waler_plan(
            list(segments),
            list(joints),
            config,
            self.inventory.stock_items(material_spec, "圍令"),
            required_length=required_length,
        )
        return self._project_legality(
            evaluation,
            required_length=required_length,
            segments=list(segments),
            material_spec=material_spec,
        )

    def _project_legality(
        self,
        evaluation: wales.WalerPlanEvaluation,
        *,
        required_length: int,
        segments: list[int],
        material_spec: str,
    ) -> dict:
        current_length = sum(segments)
        violations = []
        details = []

        for issue in evaluation.issues:
            if issue.code == wales.ISSUE_STEEL_TOTAL_SHORT:
                violations.append("鋼材總長不足")
                details.extend([
                    "❌ 鋼材總長不足",
                    f"需求長度：{issue.fact('required_length')} mm",
                    (
                        "允許最短鋼材總長："
                        f"{issue.fact('minimum_steel_length')} mm"
                    ),
                    f"實際鋼材總長：{issue.fact('actual_steel_length')} mm",
                ])
            elif issue.code == wales.ISSUE_STEEL_TOTAL_LONG:
                violations.append("鋼材總長太長")
                details.extend([
                    "❌ 鋼材總長太長",
                    f"需求長度：{issue.fact('required_length')} mm",
                    f"實際鋼材總長：{issue.fact('actual_steel_length')} mm",
                ])
            elif issue.code == wales.ISSUE_JOINT_CLEARANCE:
                joint = issue.fact("joint_position")
                center = issue.fact("forbidden_point")
                clearance = issue.fact("clearance")
                violations.append("接頭落入禁止區")
                details.extend([
                    "❌ 接頭落入禁止區",
                    f"接頭位置：{joint} mm",
                    (
                        f"禁止區：{center - clearance} ~ "
                        f"{center + clearance} mm"
                    ),
                ])
            elif issue.code == wales.ISSUE_SEGMENT_BELOW_MINIMUM:
                message = (
                    f"段長 {issue.fact('segment_length')} 小於最短限制 "
                    f"{issue.fact('minimum_length')}"
                )
                violations.append(message)
                details.append(f"❌ {message}")
            elif issue.code == wales.ISSUE_SEGMENT_ABOVE_MAXIMUM:
                message = (
                    f"段長 {issue.fact('segment_length')} 大於最長限制 "
                    f"{issue.fact('maximum_length')}"
                )
                violations.append(message)
                details.append(f"❌ {message}")
            elif issue.code == wales.ISSUE_SEGMENT_NOT_PURCHASABLE:
                violations.append("無此料長")
                details.extend([
                    "❌ 無此料長",
                    f"段次：{issue.fact('segment_index') + 1}",
                    f"料長：{issue.fact('segment_length')} mm",
                ])
            elif issue.code == wales.ISSUE_ALLOCATION_UNAVAILABLE:
                violations.append("無法配料")
                details.append("❌ 無法配料，可能無合適庫存或可購買長度")

        allowed_lengths = {
            int(length)
            for length in self.inventory.purchasable_lengths(
                material_spec,
                "圍令",
            )
        }
        warnings = []
        for length, required_quantity in sorted(Counter(segments).items()):
            inventory_quantity = self.inventory.quantity(
                material_spec,
                "圍令",
                length,
            )
            if required_quantity > inventory_quantity and length in allowed_lengths:
                warnings.extend([
                    "庫存不足（會以購買數計入分數）",
                    (
                        f"{length} mm：需要 {required_quantity} 根，庫存 "
                        f"{_format_number(inventory_quantity)} 根，不足 "
                        f"{_format_number(required_quantity - inventory_quantity)} 根"
                    ),
                ])

        valid = evaluation.valid
        tail_adjustment = evaluation.tail_adjustment
        gap = evaluation.gap
        if valid:
            summary = "✅ 合法"
            details = [
                "✅ 合法",
                f"需求長度：{required_length} mm",
                f"標準鋼材總長：{current_length} mm",
            ]
            if tail_adjustment:
                details.append(f"尾端調整塊：{tail_adjustment} mm")
            details.extend([
                f"現場處理餘量：{gap} mm",
                "✅ 所有接頭均符合規範",
            ])
        elif len(violations) == 1:
            summary = f"❌ {violations[0]}"
        else:
            summary = f"❌ 共 {len(violations)} 項違規"
            details = [summary] + [
                f"- {violation}" for violation in violations
            ] + details

        return {
            "valid": valid,
            "summary": summary,
            "violations": violations,
            "details": details,
            "warnings": warnings,
            "required_length": required_length,
            "current_length": current_length,
            "tail_adjustment": tail_adjustment,
            "gap": gap,
        }


__all__ = [
    "SupportEditContext",
    "SupportEditOptions",
    "SupportGlobalAnalysis",
    "SupportPieceValidation",
    "SupportPlanAnalysis",
    "SupportPlanEditBaseline",
    "SupportPlanEditing",
    "SupportPlanEditResult",
    "WalerPlanEditBaseline",
    "WalerPlanEditing",
    "WalerPlanEditResult",
]
