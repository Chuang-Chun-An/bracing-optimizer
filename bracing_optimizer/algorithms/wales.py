from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from math import inf
from typing import Callable, Dict, List, Optional, Tuple

from bracing_optimizer.domain.material_rules import (
    MaterialLengthRules,
    MaterialRatioTargets,
    analyze_material_ratios,
    classify_length as classify_material_length,
)
from bracing_optimizer.algorithms.solver_search import DEFAULT_SEARCH_POLICY
from bracing_optimizer.algorithms.cancellation import CancellationToken
from bracing_optimizer.domain.waler_constraints import (
    WALER_JOINT_CLEARANCE_MM, waler_joint_has_clearance,
)

evaluate_count = 0
evaluate_total_time = 0.0
allocate_call_count = 0
allocate_total_time = 0.0

DEBUG = False
logger = print

WALER_MAX_GAP = 150
WALER_TAIL_ADJUSTMENTS = (0, 100, 150, 200, 300)
WALER_MAX_TAIL_SHORTFALL = max(WALER_TAIL_ADJUSTMENTS) + WALER_MAX_GAP

ISSUE_STEEL_TOTAL_SHORT = "steel-total-short"
ISSUE_STEEL_TOTAL_LONG = "steel-total-long"
ISSUE_JOINT_CLEARANCE = "joint-clearance"
ISSUE_SEGMENT_BELOW_MINIMUM = "segment-below-minimum"
ISSUE_SEGMENT_ABOVE_MAXIMUM = "segment-above-maximum"
ISSUE_SEGMENT_NOT_PURCHASABLE = "segment-not-purchasable"
ISSUE_ALLOCATION_UNAVAILABLE = "allocation-unavailable"


@dataclass(frozen=True)
class WalerTailResolution:
    """Canonical completion of one Waler Steel endpoint."""

    steel_length: int
    tail_adjustment: int
    gap: int


def resolve_waler_steel_target(
    required_length: int,
    *,
    steel_step: int = 500,
) -> Tuple[int, int]:
    """Return the unchanged GA endpoint and its raw Waler shortfall.

    Candidate generation retains its existing fixed-step endpoint so search
    policy and candidate counts do not change.  Tail completion is resolved
    separately by :func:`resolve_waler_tail`.
    """

    normalized_required = int(round(required_length))
    if normalized_required < 0:
        raise ValueError("required_length must not be negative")
    if steel_step <= 0:
        raise ValueError("steel_step must be positive")
    steel_length = (normalized_required // steel_step) * steel_step
    return steel_length, normalized_required - steel_length


def resolve_waler_tail(
    required_length: int,
    *,
    steel_length: Optional[int] = None,
    adjustment_options: Tuple[int, ...] = WALER_TAIL_ADJUSTMENTS,
    max_gap: int = WALER_MAX_GAP,
    steel_step: int = 500,
) -> Optional[WalerTailResolution]:
    """Resolve one deterministic Steel + adjustment + Gap completion.

    A shortfall already within ``max_gap`` never uses an adjustment block.
    Otherwise the smallest non-zero adjustment that leaves a legal Gap wins.
    ``None`` is a normal engineering no-solution result.
    """

    normalized_required = int(round(required_length))
    normalized_max_gap = int(round(max_gap))
    normalized_step = int(round(steel_step))
    normalized_adjustments = tuple(
        int(round(value)) for value in adjustment_options
    )

    if normalized_required < 0:
        raise ValueError("required_length must not be negative")
    if normalized_max_gap < 0:
        raise ValueError("max_gap must not be negative")
    if normalized_step <= 0:
        raise ValueError("steel_step must be positive")
    if not normalized_adjustments or 0 not in normalized_adjustments:
        raise ValueError("adjustment_options must include zero")
    if any(value < 0 for value in normalized_adjustments):
        raise ValueError("adjustment_options must not contain negative values")

    if steel_length is None:
        normalized_steel = (
            normalized_required // normalized_step
        ) * normalized_step
    else:
        normalized_steel = int(round(steel_length))
        if normalized_steel < 0:
            raise ValueError("steel_length must not be negative")

    shortfall = normalized_required - normalized_steel
    if shortfall < 0:
        return None
    if shortfall <= normalized_max_gap:
        return WalerTailResolution(normalized_steel, 0, shortfall)

    for adjustment in sorted(set(normalized_adjustments) - {0}):
        gap = shortfall - adjustment
        if 0 <= gap <= normalized_max_gap:
            return WalerTailResolution(normalized_steel, adjustment, gap)
    return None


def debug_print(*args) -> None:
    if DEBUG:
        print(*args)


def set_logger(func) -> None:
    global logger
    logger = func


def generate_candidate_joint_points(
    total_length: int,
    min_piece_length: int,
    step: int = 500,
) -> List[int]:
    """Generate candidate joint positions every `step` from min_piece_length to total_length - min_piece_length."""
    if total_length < 2 * min_piece_length:
        return []
    return list(range(min_piece_length, total_length - min_piece_length + 1, step))

# =========================
# 1. 設定區
# =========================

@dataclass
class Config:
    # 幾何需求
    total_length: int
    support_points: List[int | float]
    candidate_joint_points: List[int] = field(default_factory=list)

    # 長度限制
    min_piece_length: int = 1000
    preferred_min_piece_length: int = 4000
    max_piece_length: int = 10000
    joint_clearance_to_support: int = WALER_JOINT_CLEARANCE_MM
    candidate_joint_step: int = 500
    purchasable_lengths: Optional[List[int]] = None
    max_gap: int = WALER_MAX_GAP
    steel_target_length: int = field(init=False)
    tail_adjustment: int = field(init=False)
    tail_gap: int = field(init=False)

    # 短/中/長段分類範圍
    short_segment_min: int = 4000
    short_segment_max: int = 6000
    mid_segment_min: int = 6000
    mid_segment_max: int = 8000
    long_segment_min: int = 8000
    long_segment_max: int = 10000

    # 最佳段長比例設定
    short_segment_ratio_target: float = 0.2
    mid_segment_ratio_target: float = 0.5
    long_segment_ratio_target: float = 0.3
    ratio_penalty_weight: float = 100_000



    # GA 參數
    population_size: int = DEFAULT_SEARCH_POLICY.waler_search_stages[0].population_size
    generations: int = DEFAULT_SEARCH_POLICY.waler_search_stages[0].generations
    crossover_rate: float = 0.85
    mutation_rate: float = 0.08
    elite_size: int = 8
    tournament_k: int = 4

    def __post_init__(self) -> None:
        tail_resolution = resolve_waler_tail(
            self.total_length,
            max_gap=self.max_gap,
            steel_step=self.candidate_joint_step,
        )
        if tail_resolution is None:
            self.steel_target_length, raw_shortfall = resolve_waler_steel_target(
                self.total_length,
                steel_step=self.candidate_joint_step,
            )
            self.tail_adjustment = 0
            self.tail_gap = raw_shortfall
        else:
            self.steel_target_length = tail_resolution.steel_length
            self.tail_adjustment = tail_resolution.tail_adjustment
            self.tail_gap = tail_resolution.gap

        if not self.candidate_joint_points:
            self.candidate_joint_points = generate_candidate_joint_points(
                self.steel_target_length,
                self.min_piece_length,
                self.candidate_joint_step,
            )

        if self.purchasable_lengths is None:
            self.purchasable_lengths = list(range(
                self.min_piece_length,
                self.max_piece_length + 1,
                self.candidate_joint_step,
            ))
        else:
            self.purchasable_lengths = list(self.purchasable_lengths)

    # 輸出
    top_n: int = 5


@dataclass(frozen=True)
class WalerPlanIssue:
    """Runtime-only issue identity and normalized facts."""

    code: str
    facts: Tuple[Tuple[str, object], ...] = ()

    def fact(self, name: str) -> Optional[object]:
        return next((value for key, value in self.facts if key == name), None)


@dataclass(frozen=True)
class WalerPlanEvaluation:
    """Typed core result shared by automatic and manual Waler workflows."""

    valid: bool
    segments: Tuple[int, ...]
    joints: Tuple[int, ...]
    tail_adjustment: Optional[int]
    gap: Optional[int]
    issues: Tuple[WalerPlanIssue, ...]
    assignments: Optional[Tuple[Dict, ...]]
    total_waste: Optional[int]
    buy_count: Optional[int]
    distinct_groups: Optional[int]
    length_variation: Optional[int]
    under_4000_segment_count: Optional[int]
    segment_counts: Optional[Dict[str, int]]
    segment_ratios: Optional[Dict[str, float]]
    ratio_penalty: Optional[float]
    joint_count: int
    local_score: Optional[float]

# =========================
# 2. 基本工具函式
# =========================

def classify_length(length: int, cfg: Config) -> str:
    """把段長分類成 short / mid / long。

    依據目標區間:
    - short: 4000 <= len < 6000
    - mid: 6000 <= len <= 8000
    - long: 8000 < len <= 10000
    """
    return classify_material_length(length, _material_length_rules(cfg))


def _material_length_rules(cfg: Config) -> MaterialLengthRules:
    """Adapt legacy Waler config fields to the shared material policy."""

    return MaterialLengthRules(
        short_min=cfg.short_segment_min,
        short_max=cfg.short_segment_max,
        mid_min=cfg.mid_segment_min,
        mid_max=cfg.mid_segment_max,
        long_min=cfg.long_segment_min,
        long_max=cfg.long_segment_max,
    )


def is_joint_allowed(point: int, cfg: Config) -> bool:
    """檢查接頭位置是否離支撐點太近。"""
    for support in cfg.support_points:
        if not waler_joint_has_clearance(point, support, cfg.joint_clearance_to_support):
            return False
    return True


def _waler_issue(code: str, **facts: object) -> WalerPlanIssue:
    normalized_facts = []
    for name, value in facts.items():
        normalized_value: object
        if name == "forbidden_point":
            normalized_value = value
        elif isinstance(value, (tuple, list)):
            normalized_value = tuple(int(item) for item in value)
        else:
            normalized_value = int(value)
        normalized_facts.append((name, normalized_value))
    return WalerPlanIssue(
        code=code,
        facts=tuple(normalized_facts),
    )


def _scan_waler_plan_issues(
    joints: List[int],
    segments: List[int],
    cfg: Config,
    *,
    required_length: int,
    issue_sink: Optional[Callable[[WalerPlanIssue], None]],
) -> bool:
    """Scan hard constraints once, optionally emitting every issue in order."""

    normalized_required = int(round(required_length))
    actual_steel_length = sum(segments)
    maximum_complete_shortfall = max(WALER_TAIL_ADJUSTMENTS) + cfg.max_gap
    minimum_steel_length = max(
        0,
        normalized_required - maximum_complete_shortfall,
    )
    has_issue = False

    if actual_steel_length > normalized_required:
        has_issue = True
        if issue_sink is None:
            return True
        issue_sink(
            _waler_issue(
                ISSUE_STEEL_TOTAL_LONG,
                required_length=normalized_required,
                actual_steel_length=actual_steel_length,
            )
        )
    elif resolve_waler_tail(
        normalized_required,
        steel_length=actual_steel_length,
        adjustment_options=WALER_TAIL_ADJUSTMENTS,
        max_gap=cfg.max_gap,
        steel_step=cfg.candidate_joint_step,
    ) is None:
        has_issue = True
        if issue_sink is None:
            return True
        issue_sink(
            _waler_issue(
                ISSUE_STEEL_TOTAL_SHORT,
                required_length=normalized_required,
                minimum_steel_length=minimum_steel_length,
                maximum_complete_shortfall=maximum_complete_shortfall,
                legal_adjustments=WALER_TAIL_ADJUSTMENTS,
                max_gap=cfg.max_gap,
                actual_steel_length=actual_steel_length,
            )
        )

    for joint_index, joint in enumerate(joints):
        for forbidden_index, forbidden_point in enumerate(cfg.support_points):
            if not waler_joint_has_clearance(joint, forbidden_point, cfg.joint_clearance_to_support):
                has_issue = True
                if issue_sink is None:
                    return True
                issue_sink(
                    _waler_issue(
                        ISSUE_JOINT_CLEARANCE,
                        joint_index=joint_index,
                        joint_position=joint,
                        forbidden_index=forbidden_index,
                        forbidden_point=forbidden_point,
                        clearance=cfg.joint_clearance_to_support,
                    )
                )
                # Preserve the historical automatic penalty cardinality: one
                # clearance issue per joint even if forbidden ranges overlap.
                break

    allowed_lengths = set(cfg.purchasable_lengths)
    for segment_index, segment in enumerate(segments):
        if segment < cfg.min_piece_length:
            has_issue = True
            if issue_sink is None:
                return True
            issue_sink(
                _waler_issue(
                    ISSUE_SEGMENT_BELOW_MINIMUM,
                    segment_index=segment_index,
                    segment_length=segment,
                    minimum_length=cfg.min_piece_length,
                )
            )
        if segment > cfg.max_piece_length:
            has_issue = True
            if issue_sink is None:
                return True
            issue_sink(
                _waler_issue(
                    ISSUE_SEGMENT_ABOVE_MAXIMUM,
                    segment_index=segment_index,
                    segment_length=segment,
                    maximum_length=cfg.max_piece_length,
                )
            )
        if segment not in allowed_lengths:
            has_issue = True
            if issue_sink is None:
                return True
            issue_sink(
                _waler_issue(
                    ISSUE_SEGMENT_NOT_PURCHASABLE,
                    segment_index=segment_index,
                    segment_length=segment,
                )
            )

    return has_issue


def _collect_waler_plan_issues(
    joints: List[int],
    segments: List[int],
    cfg: Config,
    *,
    required_length: int,
) -> List[WalerPlanIssue]:
    """Collect every hard issue for plan evaluation and diagnostics."""

    issues: List[WalerPlanIssue] = []
    _scan_waler_plan_issues(
        joints,
        segments,
        cfg,
        required_length=required_length,
        issue_sink=issues.append,
    )
    return issues


def _has_waler_plan_issue(
    joints: List[int],
    segments: List[int],
    cfg: Config,
    *,
    required_length: int,
) -> bool:
    """Return whether a repair probe has any hard issue, without projection."""

    return _scan_waler_plan_issues(
        joints,
        segments,
        cfg,
        required_length=required_length,
        issue_sink=None,
    )


def format_automatic_waler_issue(issue: WalerPlanIssue) -> str:
    """Project one structured issue to the established Solver error style."""

    if issue.code == ISSUE_STEEL_TOTAL_SHORT:
        return (
            f"鋼材總長 {issue.fact('actual_steel_length')} 小於允許下限 "
            f"{issue.fact('minimum_steel_length')}"
        )
    if issue.code == ISSUE_STEEL_TOTAL_LONG:
        return (
            f"鋼材總長 {issue.fact('actual_steel_length')} 大於需求長度 "
            f"{issue.fact('required_length')}"
        )
    if issue.code == ISSUE_JOINT_CLEARANCE:
        return f"接頭 {issue.fact('joint_position')} 距支撐過近"
    if issue.code == ISSUE_SEGMENT_BELOW_MINIMUM:
        return (
            f"段長 {issue.fact('segment_length')} 小於最短限制 "
            f"{issue.fact('minimum_length')}"
        )
    if issue.code == ISSUE_SEGMENT_ABOVE_MAXIMUM:
        return (
            f"段長 {issue.fact('segment_length')} 大於最長限制 "
            f"{issue.fact('maximum_length')}"
        )
    if issue.code == ISSUE_SEGMENT_NOT_PURCHASABLE:
        return f"段長 {issue.fact('segment_length')} 不在可用材料長度清單中"
    if issue.code == ISSUE_ALLOCATION_UNAVAILABLE:
        return "無法配料，可能無合適庫存或可購買長度"
    return issue.code


def expand_stock_items(stock_items: List[Dict]) -> List[Dict]:
    """
    把庫存展開成單支清單。
    例如:
    [{"id":"A2", "length":9500, "qty":2}]
    ->
    [{"stock_id":"A2#1","stock_group":"A2","stock_length":9500},
     {"stock_id":"A2#2","stock_group":"A2","stock_length":9500}]
    """
    inventory = []
    for item in stock_items:
        item_id = item.get("id", str(item["length"]))
        length = item["length"]
        qty = item["qty"]
        for i in range(qty):
            inventory.append(
                {
                    "stock_id": f"{item_id}#{i+1}",
                    "stock_group": item_id,
                    "stock_length": length,
                }
            )
    return inventory


# =========================
# 3. 染色體 <-> 分段
# =========================

def decode_individual(individual: List[int], cfg: Config) -> Tuple[List[int], List[int]]:
    """
    染色體 = 每個候選點是否選為接頭 (0/1)
    回傳:
    - joints: 真正採用的接頭位置
    - segments: 分段長度
    """
    selected_joints = []

    for gene, point in zip(individual, cfg.candidate_joint_points):
        if gene == 1:
            selected_joints.append(point)

    selected_joints = sorted(set(selected_joints))

    # 加入終點，方便算 segment
    all_points = [0] + selected_joints + [cfg.steel_target_length]

    segments = []
    for i in range(len(all_points) - 1):
        segments.append(all_points[i + 1] - all_points[i])

    return selected_joints, segments


def validate_segments(joints: List[int], segments: List[int], cfg: Config) -> Tuple[bool, List[str]]:
    """
    驗證是否符合基本規則。
    回傳:
    - 是否有效
    - 錯誤訊息清單
    """
    issues = _collect_waler_plan_issues(
        joints,
        segments,
        cfg,
        required_length=cfg.total_length,
    )
    errors = [format_automatic_waler_issue(issue) for issue in issues]
    return not issues, errors


# =========================
# 4. 配料與評分
# =========================

def segment_ratio_summary(
    segments: List[int],
    cfg: Config,
) -> Tuple[Dict[str, int], Dict[str, float]]:
    """回傳 short/mid/long 的數量與段數比例。"""
    analysis = analyze_material_ratios(
        segments,
        MaterialRatioTargets(
            short=cfg.short_segment_ratio_target,
            mid=cfg.mid_segment_ratio_target,
            long=cfg.long_segment_ratio_target,
        ),
        weight=cfg.ratio_penalty_weight,
        rules=_material_length_rules(cfg),
    )
    return analysis.counts, analysis.ratios


def calculate_ratio_penalty(
    segments: List[int],
    cfg: Config,
) -> Tuple[float, Dict[str, float]]:
    """計算分段比例與比例懲罰。"""
    analysis = analyze_material_ratios(
        segments,
        MaterialRatioTargets(
            short=cfg.short_segment_ratio_target,
            mid=cfg.mid_segment_ratio_target,
            long=cfg.long_segment_ratio_target,
        ),
        weight=cfg.ratio_penalty_weight,
        rules=_material_length_rules(cfg),
    )
    return analysis.penalty, analysis.ratios


def allocate_stock_best_fit(
    segments: List[int],
    stock_items: List[Dict],
    purchasable_lengths: List[int],
) -> Optional[Dict]:
    """
    用 best-fit 把每段配到庫存料。
    規則:
    - 每段配一支料
    - 料長必須 >= 段長
    - 優先使用庫存；若庫存不夠則可購買補足

    回傳:
    {
      "assignments": [...],
      "total_waste": ...,           # 仍可計算但不作為評分
      "total_bought": ...,
      "distinct_groups": ..., 
      "length_variation": ..., 
    }
    """
    inventory = expand_stock_items(stock_items)
    used = [False] * len(inventory)

    global allocate_call_count, allocate_total_time
    allocate_start = time.perf_counter()
    assignments = []
    total_waste = 0
    total_bought = 0
    available_lengths = sorted(purchasable_lengths)

    # 先配長段
    for seg in sorted(segments, reverse=True):
        best_idx = next(
            (i for i, stock in enumerate(inventory)
             if not used[i] and stock["stock_length"] == seg),
            None,
        )

        if best_idx is not None:
            used[best_idx] = True
            chosen = inventory[best_idx]
            bought = False
        else:
            if seg not in available_lengths:
                allocate_elapsed = time.perf_counter() - allocate_start
                allocate_call_count += 1
                allocate_total_time += allocate_elapsed
                return None
            total_bought += 1
            chosen = {
                "stock_id": f"BUY-{seg}#{total_bought}",
                "stock_group": f"A{seg}",
                "stock_length": seg,
            }
            bought = True

        assignments.append(
            {
                "segment_length": seg,
                "stock_id": chosen["stock_id"],
                "stock_group": chosen["stock_group"],
                "stock_length": chosen["stock_length"],
                "waste": chosen["stock_length"] - seg,
                "bought": bought,
            }
        )
        total_waste += chosen["stock_length"] - seg

    assignments.sort(key=lambda x: x["segment_length"], reverse=True)

    stock_lengths = [a["stock_length"] for a in assignments]
    distinct_groups = len({a["stock_group"] for a in assignments})
    length_variation = max(stock_lengths) - min(stock_lengths) if stock_lengths else 0

    under_4000_segment_count = sum(1 for seg in segments if seg < 4000)

    allocate_elapsed = time.perf_counter() - allocate_start
    allocate_call_count += 1
    allocate_total_time += allocate_elapsed
    return {
        "assignments": assignments,
        "total_waste": total_waste,
        "total_bought": total_bought,
        "distinct_groups": distinct_groups,
        "length_variation": length_variation,
        "under_4000_segment_count": under_4000_segment_count,
    }


def evaluate_waler_plan(
    segments: List[int],
    joints: List[int],
    cfg: Config,
    stock_items: List[Dict],
    *,
    required_length: Optional[int] = None,
) -> WalerPlanEvaluation:
    """Evaluate one already-decoded Waler plan without search behavior."""

    normalized_segments = [int(round(value)) for value in segments]
    normalized_joints = [int(round(value)) for value in joints]
    resolved_required_length = (
        cfg.total_length
        if required_length is None
        else int(round(required_length))
    )
    tail_resolution = resolve_waler_tail(
        resolved_required_length,
        steel_length=sum(normalized_segments),
        adjustment_options=WALER_TAIL_ADJUSTMENTS,
        max_gap=cfg.max_gap,
        steel_step=cfg.candidate_joint_step,
    )
    issues = _collect_waler_plan_issues(
        normalized_joints,
        normalized_segments,
        cfg,
        required_length=resolved_required_length,
    )
    joint_count = len(normalized_joints)

    # Every issue collected above is a hard legality issue.  Preserve the full
    # issue list, but do not fabricate allocation or score diagnostics for a
    # plan that cannot proceed to material allocation.
    if issues:
        return WalerPlanEvaluation(
            valid=False,
            segments=tuple(normalized_segments),
            joints=tuple(normalized_joints),
            tail_adjustment=(
                None
                if tail_resolution is None
                else tail_resolution.tail_adjustment
            ),
            gap=None if tail_resolution is None else tail_resolution.gap,
            issues=tuple(issues),
            assignments=None,
            total_waste=None,
            buy_count=None,
            distinct_groups=None,
            length_variation=None,
            under_4000_segment_count=None,
            segment_counts=None,
            segment_ratios=None,
            ratio_penalty=None,
            joint_count=joint_count,
            local_score=None,
        )

    allocation = allocate_stock_best_fit(
        normalized_segments,
        stock_items,
        cfg.purchasable_lengths,
    )
    if allocation is None:
        issues.append(_waler_issue(ISSUE_ALLOCATION_UNAVAILABLE))
        return WalerPlanEvaluation(
            valid=False,
            segments=tuple(normalized_segments),
            joints=tuple(normalized_joints),
            tail_adjustment=tail_resolution.tail_adjustment,
            gap=tail_resolution.gap,
            issues=tuple(issues),
            assignments=None,
            total_waste=None,
            buy_count=None,
            distinct_groups=None,
            length_variation=None,
            under_4000_segment_count=None,
            segment_counts=None,
            segment_ratios=None,
            ratio_penalty=None,
            joint_count=joint_count,
            local_score=None,
        )

    buy_count = allocation["total_bought"]
    distinct_groups = allocation["distinct_groups"]
    length_variation = allocation["length_variation"]
    under_4000_segment_count = allocation["under_4000_segment_count"]
    ratio_analysis = analyze_material_ratios(
        normalized_segments,
        MaterialRatioTargets(
            short=cfg.short_segment_ratio_target,
            mid=cfg.mid_segment_ratio_target,
            long=cfg.long_segment_ratio_target,
        ),
        weight=cfg.ratio_penalty_weight,
        rules=_material_length_rules(cfg),
    )
    ratio_penalty = ratio_analysis.penalty

    # Preserve the established numeric types and operation order exactly.
    local_score = (
        buy_count * 100_000
        + ratio_penalty
        + under_4000_segment_count * 100_000
        + distinct_groups * 5_000
        + length_variation
        + joint_count * 1000
    )

    return WalerPlanEvaluation(
        valid=not issues,
        segments=tuple(normalized_segments),
        joints=tuple(normalized_joints),
        tail_adjustment=tail_resolution.tail_adjustment,
        gap=tail_resolution.gap,
        issues=tuple(issues),
        assignments=tuple(allocation["assignments"]),
        total_waste=allocation["total_waste"],
        buy_count=buy_count,
        distinct_groups=distinct_groups,
        length_variation=length_variation,
        under_4000_segment_count=under_4000_segment_count,
        segment_counts=ratio_analysis.counts,
        segment_ratios=ratio_analysis.ratios,
        ratio_penalty=ratio_penalty,
        joint_count=joint_count,
        local_score=local_score,
    )


def evaluate_individual(
    individual: List[int],
    cfg: Config,
    stock_items: List[Dict]
) -> Dict:
    global evaluate_count, evaluate_total_time
    evaluate_start = time.perf_counter()
    """
    評估個體，回傳完整結果。
    score 越低越好。
    """
    joints, segments = decode_individual(individual, cfg)
    evaluation = evaluate_waler_plan(
        segments,
        joints,
        cfg,
        stock_items,
        required_length=cfg.total_length,
    )

    non_allocation_issues = [
        issue
        for issue in evaluation.issues
        if issue.code != ISSUE_ALLOCATION_UNAVAILABLE
    ]
    if not evaluation.valid and non_allocation_issues:
        errors = [
            format_automatic_waler_issue(issue)
            for issue in non_allocation_issues
        ]
        result = {
            "individual": individual[:],
            "joints": joints,
            "segments": segments,
            "tail_adjustment": evaluation.tail_adjustment,
            "gap": evaluation.gap,
            "valid": False,
            "errors": errors,
            "assignments": [],
            "total_waste": None,
            "ratio_penalty": None,
            "joint_count": len(joints),
            "score": 1_000_000 + 50_000 * len(errors),
        }
    elif not evaluation.valid:
        result = {
            "individual": individual[:],
            "joints": joints,
            "segments": segments,
            "tail_adjustment": evaluation.tail_adjustment,
            "gap": evaluation.gap,
            "valid": False,
            "errors": ["無法配料，可能無合適庫存或可購買長度"],
            "assignments": [],
            "total_waste": None,
            "buy_count": None,
            "distinct_groups": None,
            "length_variation": None,
            "joint_count": len(joints),
            "score": 800_000 + len(joints) * 1000,
        }
    else:
        result = {
            "individual": individual[:],
            "joints": joints,
            "segments": segments,
            "tail_adjustment": evaluation.tail_adjustment,
            "gap": evaluation.gap,
            "valid": True,
            "errors": [],
            "assignments": list(evaluation.assignments or ()),
            "total_waste": evaluation.total_waste,
            "buy_count": evaluation.buy_count,
            "distinct_groups": evaluation.distinct_groups,
            "length_variation": evaluation.length_variation,
            "under_4000_segment_count": (
                evaluation.under_4000_segment_count
            ),
            "segment_ratios": evaluation.segment_ratios,
            "ratio_penalty": evaluation.ratio_penalty,
            "joint_count": evaluation.joint_count,
            "score": evaluation.local_score,
        }

    evaluate_elapsed = time.perf_counter() - evaluate_start
    evaluate_count += 1
    evaluate_total_time += evaluate_elapsed
    return result


# =========================
# 5. GA 運算
# =========================

def repair_individual(individual: List[int], cfg: Config, max_iters: int = 80) -> List[int]:
    """
    修補個體：
    1. 先修硬違規（支撐、太短、太長）
    2. 再修「雖然合法但過短」的段（例如 < preferred_min_piece_length）
    3. 最後嘗試簡化接頭數
    """

    hard_min = cfg.min_piece_length
    preferred_min = getattr(cfg, "preferred_min_piece_length", cfg.min_piece_length)
    hard_max = cfg.max_piece_length

    selected = [p for gene, p in zip(individual, cfg.candidate_joint_points) if gene == 1]
    selected = sorted(set(selected))

    def to_individual(selected_joints: List[int]) -> List[int]:
        joint_set = set(selected_joints)
        return [1 if p in joint_set else 0 for p in cfg.candidate_joint_points]

    def get_points(selected_joints: List[int]) -> List[int]:
        return [0] + selected_joints + [cfg.steel_target_length]

    def get_segments(selected_joints: List[int]) -> List[int]:
        pts = get_points(selected_joints)
        return [pts[i + 1] - pts[i] for i in range(len(pts) - 1)]

    def is_valid_selected(selected_joints: List[int]) -> bool:
        test_ind = to_individual(selected_joints)
        joints, segments = decode_individual(test_ind, cfg)
        return not _has_waler_plan_issue(
            joints,
            segments,
            cfg,
            required_length=cfg.total_length,
        )

    def count_preferred_short(selected_joints: List[int]) -> int:
        return sum(1 for seg in get_segments(selected_joints) if seg < preferred_min)

    def remove_invalid_support_joints(selected_joints: List[int]) -> List[int]:
        return [p for p in selected_joints if is_joint_allowed(p, cfg)]

    def try_remove_joint(selected_joints: List[int], joint_to_remove: int) -> Optional[List[int]]:
        new_selected = [p for p in selected_joints if p != joint_to_remove]
        if is_valid_selected(new_selected):
            return new_selected
        return None

    def fix_hard_short_once(selected_joints: List[int]) -> Tuple[List[int], bool]:
        """
        修真正違規的短段（seg < hard_min）
        """
        points = get_points(selected_joints)

        for i in range(len(points) - 1):
            seg = points[i + 1] - points[i]
            if seg < hard_min:
                candidates = []

                # 刪右邊界接頭
                if 0 < i + 1 < len(points) - 1:
                    right_joint = points[i + 1]
                    merged_len = points[i + 2] - points[i] if i + 2 < len(points) else None
                    if merged_len is not None and hard_min <= merged_len <= hard_max:
                        new_selected = [p for p in selected_joints if p != right_joint]
                        if is_valid_selected(new_selected):
                            candidates.append((abs(merged_len - preferred_min), new_selected))

                # 刪左邊界接頭
                if 0 < i < len(points) - 1:
                    left_joint = points[i]
                    merged_len = points[i + 1] - points[i - 1]
                    if hard_min <= merged_len <= hard_max:
                        new_selected = [p for p in selected_joints if p != left_joint]
                        if is_valid_selected(new_selected):
                            candidates.append((abs(merged_len - preferred_min), new_selected))

                if candidates:
                    candidates.sort(key=lambda x: x[0])
                    return candidates[0][1], True

                return selected_joints, False

        return selected_joints, False

    def fix_hard_long_once(selected_joints: List[int]) -> Tuple[List[int], bool]:
        """
        修真正違規的長段（seg > hard_max）
        """
        points = get_points(selected_joints)

        for i in range(len(points) - 1):
            left = points[i]
            right = points[i + 1]
            seg = right - left

            if seg > hard_max:
                candidates = []

                for p in cfg.candidate_joint_points:
                    if p <= left or p >= right:
                        continue
                    if p in selected_joints:
                        continue
                    if not is_joint_allowed(p, cfg):
                        continue

                    left_seg = p - left
                    right_seg = right - p

                    if hard_min <= left_seg <= hard_max and hard_min <= right_seg <= hard_max:
                        new_selected = sorted(selected_joints + [p])
                        if is_valid_selected(new_selected):
                            # 優先：減少 < preferred_min 的段數
                            short_count = count_preferred_short(new_selected)
                            midpoint_pen = abs(p - (left + right) / 2)
                            candidates.append((short_count, midpoint_pen, new_selected))

                if candidates:
                    candidates.sort(key=lambda x: (x[0], x[1]))
                    return candidates[0][2], True

                return selected_joints, False

        return selected_joints, False

    def improve_preferred_short_once(selected_joints: List[int]) -> Tuple[List[int], bool]:
        """
        修「雖然合法，但小於 preferred_min」的段。
        主要做法：優先嘗試刪掉相鄰接頭來合併。
        """
        points = get_points(selected_joints)
        current_short_count = count_preferred_short(selected_joints)

        best_candidate = None
        best_short_count = current_short_count

        for i in range(len(points) - 1):
            seg = points[i + 1] - points[i]

            if hard_min <= seg < preferred_min:
                # 刪右邊界接頭
                if 0 < i + 1 < len(points) - 1:
                    right_joint = points[i + 1]
                    new_selected = [p for p in selected_joints if p != right_joint]
                    if is_valid_selected(new_selected):
                        new_short_count = count_preferred_short(new_selected)
                        if new_short_count < best_short_count:
                            best_short_count = new_short_count
                            best_candidate = new_selected

                # 刪左邊界接頭
                if 0 < i < len(points) - 1:
                    left_joint = points[i]
                    new_selected = [p for p in selected_joints if p != left_joint]
                    if is_valid_selected(new_selected):
                        new_short_count = count_preferred_short(new_selected)
                        if new_short_count < best_short_count:
                            best_short_count = new_short_count
                            best_candidate = new_selected

        if best_candidate is not None:
            return best_candidate, True

        return selected_joints, False

    def simplify_joints_once(selected_joints: List[int]) -> Tuple[List[int], bool]:
        """
        如果沒有硬違規，也沒有 preferred short，可以試著減少接頭數。
        刪掉一個接頭後若仍合法，且不增加 preferred short，就接受。
        """
        current_short_count = count_preferred_short(selected_joints)

        for joint in selected_joints:
            new_selected = [p for p in selected_joints if p != joint]
            if is_valid_selected(new_selected):
                new_short_count = count_preferred_short(new_selected)
                if new_short_count <= current_short_count:
                    return new_selected, True

        return selected_joints, False

    # -------------------------------------------------
    # 主流程
    # -------------------------------------------------
    selected = remove_invalid_support_joints(selected)

    for _ in range(max_iters):
        changed = False

        # 1. 先修硬違規
        selected, did_fix = fix_hard_short_once(selected)
        if did_fix:
            changed = True
            continue

        selected, did_fix = fix_hard_long_once(selected)
        if did_fix:
            changed = True
            continue

        # 2. 再修 preferred short（例如 < 4000）
        selected, did_fix = improve_preferred_short_once(selected)
        if did_fix:
            changed = True
            continue

        # 3. 如果已合法且沒有 preferred short，就試著減少接頭
        if is_valid_selected(selected) and count_preferred_short(selected) == 0:
            selected, did_fix = simplify_joints_once(selected)
            if did_fix:
                changed = True
                continue

        if not changed:
            break

    if is_valid_selected(selected):
        return to_individual(selected)

    return build_valid_individual(cfg)


def is_joint_path_feasible(cfg: Config) -> bool:
    """Return True if there is any feasible joint path from 0 to total length."""
    valid_points = [
        p
        for p in cfg.candidate_joint_points
        if is_joint_allowed(p, cfg)
    ]
    nodes = [0] + sorted(valid_points) + [cfg.steel_target_length]
    allowed_lengths = set(cfg.purchasable_lengths)

    visited = [False] * len(nodes)
    visited[0] = True
    stack = [0]

    while stack:
        i = stack.pop()
        start = nodes[i]
        for j in range(i + 1, len(nodes)):
            seg = nodes[j] - start
            if seg > cfg.max_piece_length:
                break
            if cfg.min_piece_length <= seg <= cfg.max_piece_length and seg in allowed_lengths:
                if not visited[j]:
                    visited[j] = True
                    stack.append(j)

    return visited[-1]


def find_valid_joint_sequence(cfg: Config, randomize: bool = False) -> Optional[List[int]]:
    debug_print("DEBUG: ENTER FIND_VALID_JOINT_SEQUENCE")
    points = sorted(
        p
        for p in cfg.candidate_joint_points
        if is_joint_allowed(p, cfg)
    )
    target = cfg.steel_target_length
    nodes = [0] + points + [target]
    n = len(nodes)

    # 初始可行路徑只允許用可用材料長度組成。
    allowed_lengths = set(cfg.purchasable_lengths)

    neighbors = []
    for i, pos in enumerate(nodes):
        next_nodes = []
        for j in range(i + 1, n):
            seg = nodes[j] - pos
            if cfg.min_piece_length <= seg <= cfg.max_piece_length and seg in allowed_lengths:
                next_nodes.append(j)
            elif seg > cfg.max_piece_length:
                break
        neighbors.append(next_nodes)

    branch_counts = [len(x) for x in neighbors]
    visit_count = [0]
    memo: Dict[int, Optional[List[int]]] = {}

    debug_print(f"nodes = {len(nodes)}")
    if branch_counts:
        debug_print(f"avg_branch = {sum(branch_counts)/len(branch_counts):.2f}")
        debug_print(f"max_branch = {max(branch_counts)}")
        debug_print(f"min_branch = {min(branch_counts)}")

    def dfs(idx: int) -> Optional[List[int]]:
        if idx in memo:
            return memo[idx]

        visit_count[0] += 1
        if visit_count[0] % 10000 == 0:
            debug_print(f"DFS visit count = {visit_count[0]}")
        if visit_count[0] > 1000000:
            debug_print("DFS visit count exceeded 1000000, aborting search")
            memo[idx] = None
            return None

        if idx == n - 1:
            result = [nodes[idx]]
            memo[idx] = result
            return result

        next_indices = neighbors[idx][:]
        if randomize:
            next_indices = random.sample(neighbors[idx], len(neighbors[idx]))

        result: Optional[List[int]] = None
        for j in next_indices:
            path = dfs(j)
            if path is not None:
                result = [nodes[idx]] + path
                break

        memo[idx] = result
        return result

    debug_print("START DFS")
    path = dfs(0)
    debug_print("END DFS")
    debug_print(f"DFS total visits = {visit_count[0]}")
    debug_print(f"memo size = {len(memo)}")
    if path is None:
        debug_print("DFS FAILED")
        return None
    debug_print(f"DFS SUCCESS, path length = {len(path)}")
    if path[-1] != target:
        return None
    return [p for p in path[1:-1]]


def build_valid_individual(cfg: Config, max_attempts: int = 100) -> List[int]:
    debug_print("build_valid_individual start")
    if not is_joint_path_feasible(cfg):
        debug_print("DEBUG: no feasible joint path for current config, aborting early")
        return [0] * len(cfg.candidate_joint_points)
    func_start = time.perf_counter()
    debug_print("DEBUG: ENTER BUILD_VALID_INDIVIDUAL")
    for attempt in range(1, max_attempts + 1):
        start = time.perf_counter()
        selected = find_valid_joint_sequence(cfg, randomize=True)
        elapsed = time.perf_counter() - start
        if selected is not None:
            debug_print(
                f"DEBUG: build_valid_individual success on attempt {attempt}/{max_attempts} "
                f"(find_valid_joint_sequence {elapsed:.2f}s)"
            )
            result = [1 if p in selected else 0 for p in cfg.candidate_joint_points]
            debug_print(f"build_valid_individual elapsed {time.perf_counter() - func_start:.6f}s")
            return result
        if attempt % 10 == 0:
            debug_print(
                f"DEBUG: build_valid_individual still searching after {attempt} attempts "
                f"(last attempt {elapsed:.2f}s)"
            )

    debug_print("DEBUG: build_valid_individual randomized search exhausted, trying deterministic fallback")
    start = time.perf_counter()
    selected = find_valid_joint_sequence(cfg, randomize=False)
    elapsed = time.perf_counter() - start
    if selected is not None:
        debug_print(f"DEBUG: build_valid_individual fallback success (find_valid_joint_sequence {elapsed:.2f}s)")
        result = [1 if p in selected else 0 for p in cfg.candidate_joint_points]
        debug_print(f"build_valid_individual elapsed {time.perf_counter() - func_start:.6f}s")
        return result

    debug_print("DEBUG: build_valid_individual failed, returning empty individual")
    result = [0] * len(cfg.candidate_joint_points)
    debug_print(f"build_valid_individual elapsed {time.perf_counter() - func_start:.6f}s")
    return result


def create_individual(cfg: Config) -> List[int]:
    """建立一個合法的初始個體。"""
    debug_print("create_individual start")
    func_start = time.perf_counter()
    debug_print("DEBUG: ENTER CREATE_INDIVIDUAL")
    start = time.perf_counter()
    raw = build_valid_individual(cfg)
    built_elapsed = time.perf_counter() - start
    debug_print(f"DEBUG: create_individual built raw individual in {built_elapsed:.2f}s")
    start_repair = time.perf_counter()
    repaired = repair_individual(raw, cfg)
    repair_elapsed = time.perf_counter() - start_repair
    debug_print(f"DEBUG: repair_individual completed in {repair_elapsed:.2f}s")
    total_elapsed = time.perf_counter() - func_start
    debug_print("create_individual end")
    debug_print(f"create_individual elapsed {total_elapsed:.6f}s")
    return repaired


def initial_population(
    cfg: Config,
    cancellation_token: CancellationToken | None = None,
) -> List[List[int]]:
    debug_print("INITIAL POPULATION START")
    pop: List[List[int]] = []
    start = time.perf_counter()
    for i in range(cfg.population_size):
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        debug_print(f"DEBUG: CREATE INDIVIDUAL {i+1}/{cfg.population_size}")
        pop.append(create_individual(cfg))
    elapsed = time.perf_counter() - start
    logger(
        f"初始族群建立完成：數量={len(pop)}，"
        f"耗時={elapsed:.6f} 秒"
    )
    return pop


def tournament_selection(
    population: List[List[int]],
    evaluated: List[Dict],
    k: int
) -> List[int]:
    """
    Tournament selection，分數低者勝。
    """
    idxs = random.sample(range(len(population)), k)
    best_idx = min(idxs, key=lambda i: evaluated[i]["score"])
    return population[best_idx][:]


def crossover(parent1: List[int], parent2: List[int], rate: float) -> Tuple[List[int], List[int]]:
    """
    單點交配。
    """
    if random.random() > rate or len(parent1) <= 1:
        return parent1[:], parent2[:]

    cut = random.randint(1, len(parent1) - 1)
    child1 = parent1[:cut] + parent2[cut:]
    child2 = parent2[:cut] + parent1[cut:]

    return child1, child2


def mutate(individual: List[int], rate: float) -> List[int]:
    """
    位元翻轉突變。
    """
    mutated = individual[:]
    for i in range(len(mutated)):
        if random.random() < rate:
            mutated[i] = 1 - mutated[i]
    return mutated


def _reset_performance_counters() -> None:
    global evaluate_count, evaluate_total_time, allocate_call_count, allocate_total_time

    evaluate_count = 0
    evaluate_total_time = 0.0
    allocate_call_count = 0
    allocate_total_time = 0.0


def _run_generations(
    population: List[List[int]],
    cfg: Config,
    stock_items: List[Dict],
    generation_count: int,
    start_generation: int,
    history_out: Optional[List[Dict]] = None,
    cancellation_token: CancellationToken | None = None,
) -> Tuple[List[List[int]], List[Dict]]:
    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    evaluated_for_population = [
        evaluate_individual(individual, cfg, stock_items)
        for individual in population
    ]

    for generation_offset in range(generation_count):
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        gen_start = time.perf_counter()
        sorted_evaluated = sorted(
            evaluated_for_population,
            key=lambda x: x["score"],
        )

        # Elite 保留
        elite_individuals = [
            item["individual"][:]
            for item in sorted_evaluated[: cfg.elite_size]
        ]

        # 建新族群
        new_population = elite_individuals[:]

        while len(new_population) < cfg.population_size:
            parent1 = tournament_selection(population, evaluated_for_population, cfg.tournament_k)
            parent2 = tournament_selection(population, evaluated_for_population, cfg.tournament_k)

            child1, child2 = crossover(parent1, parent2, cfg.crossover_rate)
            child1 = mutate(child1, cfg.mutation_rate)
            child2 = mutate(child2, cfg.mutation_rate)

            child1 = repair_individual(child1, cfg)
            child2 = repair_individual(child2, cfg)

            new_population.append(child1)
            if len(new_population) < cfg.population_size:
                new_population.append(child2)

        population = new_population
        evaluated_for_population = [
            evaluate_individual(individual, cfg, stock_items)
            for individual in population
        ]
        best = min(evaluated_for_population, key=lambda item: item["score"])
        current_generation = start_generation + generation_offset + 1

        if history_out is not None:
            valid_items = [
                item
                for item in evaluated_for_population
                if item.get("valid")
            ]
            valid_signatures = {
                (
                    tuple(item.get("segments", []) or []),
                    tuple(item.get("joints", []) or []),
                )
                for item in valid_items
            }
            best_valid = min(
                valid_items,
                key=lambda item: item["score"],
                default=None,
            )
            history_out.append({
                "generation": current_generation,
                "best_score": float(best["score"]),
                "best_valid_score": (
                    None
                    if best_valid is None
                    else float(best_valid["score"])
                ),
                "valid_solution_count": len(valid_items),
                "unique_valid_solution_count": len(valid_signatures),
            })

        logger(
            f"第 {current_generation:>3} 代："
            f"最佳分數={best['score']:.2f}，"
            f"有效={'是' if best['valid'] else '否'}，"
            f"最佳方案分段={best['segments']}，"
            f"耗時={time.perf_counter() - gen_start:.6f} 秒"
        )
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()

    return population, evaluated_for_population


def _log_performance_statistics() -> None:
    avg_evaluate = evaluate_total_time / evaluate_count if evaluate_count > 0 else 0.0
    avg_allocate = allocate_total_time / allocate_call_count if allocate_call_count > 0 else 0.0
    logger(
        "評估統計："
        f"次數={evaluate_count}，總耗時={evaluate_total_time:.6f} 秒，"
        f"平均耗時={avg_evaluate:.6f} 秒"
    )
    logger(
        "配料統計："
        f"次數={allocate_call_count}，總耗時={allocate_total_time:.6f} 秒，"
        f"平均耗時={avg_allocate:.6f} 秒"
    )


def _result_tail_values(item: Dict, cfg: Config) -> Tuple[int, int]:
    """Read canonical evaluator fields, with a legacy/synthetic fallback."""

    tail_adjustment = item.get("tail_adjustment")
    gap = item.get("gap")
    if tail_adjustment is not None and gap is not None:
        return int(tail_adjustment), int(gap)

    steel_length = sum(item.get("segments", []) or [])
    resolution = resolve_waler_tail(
        cfg.total_length,
        steel_length=steel_length,
        adjustment_options=WALER_TAIL_ADJUSTMENTS,
        max_gap=cfg.max_gap,
        steel_step=cfg.candidate_joint_step,
    )
    if resolution is not None:
        return resolution.tail_adjustment, resolution.gap
    return 0, cfg.total_length - steel_length


def _waler_result_signature(item: Dict, cfg: Config) -> Tuple[object, ...]:
    """Canonical uniqueness signature for a formal Waler result."""

    tail_adjustment, gap = _result_tail_values(item, cfg)
    return (
        tuple(item.get("segments", []) or []),
        tuple(item.get("joints", []) or []),
        tail_adjustment,
        gap,
    )


def _top_results(
    final_evaluated: List[Dict],
    cfg: Config,
    *,
    retain_all_final_results: bool = False,
    cancellation_token: CancellationToken | None = None,
) -> List[Dict]:
    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    candidates = final_evaluated

    # 優先只保留有效方案；若沒有任何有效方案，再退回所有方案
    valid_evaluated = [item for item in candidates if item["valid"]]
    if valid_evaluated:
        candidates = valid_evaluated

    # 去重：使用完整正式幾何簽章，不只比較材料長度。
    unique = {}
    for item in candidates:
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        key = _waler_result_signature(item, cfg)
        if key not in unique or item["score"] < unique[key]["score"]:
            unique[key] = item

    results = list(unique.values())
    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    results.sort(key=lambda x: (x["score"], _waler_result_signature(x, cfg)))
    top_results = []
    retained_results = results if retain_all_final_results else results[: cfg.top_n]
    for item in retained_results:
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        enriched = dict(item)
        pieces = [
            ("steel", length)
            for length in item.get("segments", [])
        ]
        steel_length = sum(item.get("segments", []) or [])
        tail_adjustment, gap = _result_tail_values(item, cfg)
        if tail_adjustment:
            pieces.append(("shim", tail_adjustment))
        enriched.update(
            required_length=cfg.total_length,
            steel_length=steel_length,
            tail_adjustment=tail_adjustment,
            gap=gap,
            pieces=pieces,
        )
        top_results.append(enriched)
    if top_results:
        logger(
            f"最終方案摘要：方案數={len(top_results)}，"
            f"最佳分數={top_results[0]['score']:.2f}，"
            f"最佳方案有效={'是' if top_results[0]['valid'] else '否'}"
        )
    else:
        logger("最終方案摘要：方案數=0")
    return top_results


def evolve(
    cfg: Config,
    stock_items: List[Dict],
    seed: int = DEFAULT_SEARCH_POLICY.waler_search_stages[0].random_seed,
    diagnostics_out: Optional[Dict[str, object]] = None,
    cancellation_token: CancellationToken | None = None,
    retain_all_final_results: bool = False,
) -> List[Dict]:
    """建立初始族群並執行 cfg.generations 代。"""
    _reset_performance_counters()
    debug_print("DEBUG: ENTER EVOLVE")
    random.seed(seed)
    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    debug_print("DEBUG: START INITIAL_POPULATION")
    population = initial_population(cfg, cancellation_token=cancellation_token)
    debug_print("DEBUG: END INITIAL_POPULATION")

    generation_history: List[Dict] = []
    population, final_evaluated = _run_generations(
        population,
        cfg,
        stock_items,
        cfg.generations,
        start_generation=0,
        history_out=generation_history,
        cancellation_token=cancellation_token,
    )

    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    _log_performance_statistics()
    results = _top_results(
        final_evaluated,
        cfg,
        retain_all_final_results=retain_all_final_results,
        cancellation_token=cancellation_token,
    )
    if cancellation_token is not None:
        cancellation_token.raise_if_cancelled()
    if diagnostics_out is not None:
        valid_items = [item for item in final_evaluated if item.get("valid")]
        unique_valid_signatures = {
            _waler_result_signature(item, cfg)
            for item in valid_items
        }
        diagnostics_out.clear()
        diagnostics_out.update({
            "candidate_count": len(final_evaluated),
            "valid_candidate_count": len(valid_items),
            "unique_valid_solution_count": len(unique_valid_signatures),
            "generation_history": generation_history,
            "best_score_history": [
                float(record["best_valid_score"])
                if record.get("best_valid_score") is not None
                else float(record["best_score"])
                for record in generation_history
            ],
            "result_count": len(results),
            "seed": int(seed),
            "generations": int(cfg.generations),
            "population_size": int(cfg.population_size),
        })
    return results


# =========================
# 診斷工具
# =========================

def build_neighbors(cfg: Config) -> Tuple[List[int], List[List[int]]]:
    """
    建立節點與鄰接表。
    nodes: [0] + 候選接頭點 + [終點]
    neighbors[i]: 從 nodes[i] 出發，可以合法跳到哪些下一個節點索引
    """
    points = sorted(cfg.candidate_joint_points)
    target = cfg.steel_target_length
    nodes = [0] + points + [target]
    n = len(nodes)

    allowed_lengths = set(cfg.purchasable_lengths)

    neighbors: List[List[int]] = []
    for i, pos in enumerate(nodes):
        next_nodes = []
        for j in range(i + 1, n):
            seg = nodes[j] - pos
            if cfg.min_piece_length <= seg <= cfg.max_piece_length and seg in allowed_lengths:
                next_nodes.append(j)
            elif seg > cfg.max_piece_length:
                break
        neighbors.append(next_nodes)

    return nodes, neighbors


def diagnose_search_space(cfg: Config, stock_items: List[Dict], sample_population_size: int = 120) -> None:
    
    """
    診斷搜尋空間與初始族群狀況。
    """
    print("\n" + "=" * 100)
    print("搜尋空間診斷報告")
    print("=" * 100)

    # -------------------------------------------------
    # 1. 候選點 / 合法點
    # -------------------------------------------------
    total_candidate_points = len(cfg.candidate_joint_points)
    valid_joint_points = [p for p in cfg.candidate_joint_points if is_joint_allowed(p, cfg)]
    valid_candidate_points = len(valid_joint_points)

    print(f"總長度 total_length: {cfg.total_length}")
    print(f"可用材料長度: {sorted(cfg.purchasable_lengths)}")
    print(f"候選接頭點總數: {total_candidate_points}")
    print(f"合法接頭點總數(通過支撐距離限制): {valid_candidate_points}")

    if total_candidate_points > 0:
        valid_ratio = valid_candidate_points / total_candidate_points
        print(f"合法接頭點比例: {valid_ratio:.2%}")
    else:
        print("合法接頭點比例: 無法計算（候選點為 0）")

    # -------------------------------------------------
    # 2. 分支數診斷（不含支撐點限制的鄰接圖）
    # 注意：這裡使用 candidate_joint_points 建圖
    # 真正是否合法還要靠 validate_segments 再判斷
    # -------------------------------------------------
    nodes, neighbors = build_neighbors(cfg)

    branch_counts = [len(x) for x in neighbors[:-1]]  # 最後一個終點通常沒有下一步
    if branch_counts:
        avg_branch = sum(branch_counts) / len(branch_counts)
        max_branch = max(branch_counts)
        min_branch = min(branch_counts)

        print("\n[分支數統計]")
        print(f"節點總數(含起點與終點): {len(nodes)}")
        print(f"平均分支數: {avg_branch:.2f}")
        print(f"最大分支數: {max_branch}")
        print(f"最小分支數: {min_branch}")

        # 你也可以看有多少節點是死路
        dead_end_count = sum(1 for c in branch_counts if c == 0)
        print(f"死路節點數(沒有合法下一步): {dead_end_count}")
    else:
        print("\n[分支數統計]")
        print("沒有可分析的節點。")

    # -------------------------------------------------
    # 3. 初始族群診斷
    # -------------------------------------------------
    print("\n[初始族群診斷]")
    raw_population = [build_valid_individual(cfg) for _ in range(sample_population_size)]
    repaired_population = [repair_individual(ind, cfg) for ind in raw_population]

    raw_eval = [evaluate_individual(ind, cfg, stock_items) for ind in raw_population]
    repaired_eval = [evaluate_individual(ind, cfg, stock_items) for ind in repaired_population]

    raw_valid = sum(1 for x in raw_eval if x["valid"])
    repaired_valid = sum(1 for x in repaired_eval if x["valid"])

    print(f"repair 前有效率: {raw_valid / sample_population_size:.2%}")
    print(f"repair 後有效率: {repaired_valid / sample_population_size:.2%}")

    sample_population = [create_individual(cfg) for _ in range(sample_population_size)]
    evaluated = [evaluate_individual(ind, cfg, stock_items) for ind in sample_population]

    # 有效方案比例
    valid_count = sum(1 for item in evaluated if item["valid"])
    print(f"抽樣初始族群數量: {sample_population_size}")
    print(f"有效方案數量: {valid_count}")
    print(f"有效方案比例: {valid_count / sample_population_size:.2%}")

    # 不同分段方案數量（看多樣性）
    unique_segments = {tuple(item["segments"]) for item in evaluated}
    print(f"不同分段方案數量(去重後): {len(unique_segments)}")
    print(f"分段多樣性比例: {len(unique_segments) / sample_population_size:.2%}")

    # 分數統計
    scores = [item["score"] for item in evaluated]
    if scores:
        best_score = min(scores)
        worst_score = max(scores)
        avg_score = sum(scores) / len(scores)

        print("\n[初始族群分數統計]")
        print(f"最佳分數(best): {best_score:.2f}")
        print(f"平均分數(avg): {avg_score:.2f}")
        print(f"最差分數(worst): {worst_score:.2f}")

    # 接頭數統計
    joint_counts = [item["joint_count"] for item in evaluated]
    if joint_counts:
        avg_joint_count = sum(joint_counts) / len(joint_counts)
        print("\n[初始族群接頭數統計]")
        print(f"最少接頭數: {min(joint_counts)}")
        print(f"平均接頭數: {avg_joint_count:.2f}")
        print(f"最多接頭數: {max(joint_counts)}")

    # 顯示前幾個不同方案
    print("\n[初始族群前 10 個不同分段方案（依分數排序）]")
    unique_best = {}
    for item in evaluated:
        key = tuple(item["segments"])
        if key not in unique_best or item["score"] < unique_best[key]["score"]:
            unique_best[key] = item

    preview = list(unique_best.values())
    preview.sort(key=lambda x: x["score"])

    for i, item in enumerate(preview[:10], start=1):
        valid_segments = all(seg in cfg.purchasable_lengths for seg in item['segments'])
        print(
            f"{i:>2}. valid={item['valid']}, "
            f"score={item['score']:.2f}, "
            f"joint_count={item['joint_count']}, "
            f"segments={item['segments']}, "
            f"all_segments_valid={valid_segments}"
        )

    valid_top10 = all(
        all(seg in cfg.purchasable_lengths for seg in item['segments'])
        for item in preview[:10]
    )
    print(f"前 10 個不同方案的段長是否全部在可用材料長度中: {valid_top10}")
    print("=" * 100 + "\n")

# =========================
# 6. 輸出
# =========================

def print_results(results: List[Dict]) -> None:
    if not results:
        print("找不到結果。")
        return

    for i, r in enumerate(results, start=1):
        print("=" * 90)
        print(f"方案 {i}")
        print(f"是否有效: {r['valid']}")
        print(f"分段長度: {r['segments']}")
        print(f"接頭位置: {r['joints']}")
        print(f"接頭數量: {r['joint_count']}")

        print(f"購買數量: {r.get('buy_count', 0)}")
        print(f"短段 (<4000) 數: {r.get('under_4000_segment_count', 0)}")
        print(f"使用料種數: {r.get('distinct_groups', 0)}")
        print(f"料長變化: {r.get('length_variation', 0)} mm")
        ratios = r.get("segment_ratios", {"short": 0, "mid": 0, "long": 0})
        print(
            f"段長比例: 短段 {ratios['short']:.0%}, 中段 {ratios['mid']:.0%}, 長段 {ratios['long']:.0%}"
        )
        print(f"比例懲罰: {r.get('ratio_penalty', 0):.2f}")
        print(f"綜合分數: {r['score']:.2f}")

        if r["errors"]:
            print("錯誤/警告:")
            for err in r["errors"]:
                print(f"  - {err}")

        if r["assignments"]:
            print("材料配置:")
            for a in r["assignments"]:
                source = "購買" if a.get("bought") else "庫存"
                print(
                    f"  段長 {a['segment_length']:>5} mm "
                    f"<- {source} {a['stock_id']} / {a['stock_group']} "
                    f"({a['stock_length']:>5} mm)"
                )
