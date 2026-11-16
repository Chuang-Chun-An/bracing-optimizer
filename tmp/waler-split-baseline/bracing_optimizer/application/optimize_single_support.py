"""Retained Phase 1 candidates filtered against a fixed checked-neighbor session."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from uuid import uuid4
from typing import Callable, MutableMapping

from bracing_optimizer.algorithms import solver_search, support
from bracing_optimizer.algorithms.cancellation import CancellationToken
from bracing_optimizer.application.single_support_input import SingleSupportInput
from bracing_optimizer.application.support_candidate_pool import load_support_candidate_pool


MAX_SINGLE_SUPPORT_CANDIDATES = 100
MAX_SINGLE_SUPPORT_RESULTS = 5


@dataclass(frozen=True)
class SingleSupportNeighborCheck:
    relation: str
    member_ids: tuple[str, ...]
    sources: tuple[tuple[str, str], ...]
    status: str
    distance: float | None
    valid: bool
    comparisons: tuple[support.JackComparison, ...] = ()


@dataclass(frozen=True)
class SingleSupportCandidate:
    unit: support.SupportUnitCandidate
    support_id: str
    checks: tuple[SingleSupportNeighborCheck, ...]

    @property
    def plan(self) -> support.SupportPlan:
        return next(plan for plan in self.unit.plans if plan.support_id == self.support_id)

    @property
    def signature(self) -> tuple:
        return support.shared_layout_signature(self.plan)

    @property
    def minimum_distance(self) -> float | None:
        return min((pair.distance for check in self.checks for pair in check.comparisons), default=None)


@dataclass(frozen=True)
class SingleSupportSearchCounts:
    retained_by_member: tuple[tuple[str, int], ...]
    shared_layout_count: int
    invalid_candidate_count: int
    spacing_rejected_count: int
    unique_feasible_count: int
    returned_count: int

    @property
    def retained_count(self) -> int:
        return sum(count for _identifier, count in self.retained_by_member)


@dataclass(frozen=True)
class OptimizeSingleSupportResult:
    input: SingleSupportInput
    candidates: tuple[SingleSupportCandidate, ...]
    counts: SingleSupportSearchCounts
    candidate_cache_updates: dict[object, object]
    adoption_event_id: str = field(default_factory=lambda: str(uuid4()), compare=False)

    @property
    def message(self) -> str:
        if self.candidates:
            return f"本輪找到 {self.counts.unique_feasible_count} 個合法排列，顯示前 {len(self.candidates)} 個。"
        if not self.counts.retained_count:
            reason = "原候選池沒有方案"
        elif not self.counts.shared_layout_count:
            reason = "沒有兩支皆合法的共同排列" if self.input.target.require_shared_layout else "沒有符合自身條件的候選"
        else:
            reason = "候選未通過已勾鄰支 Jack 投影間距"
        return f"本輪搜尋未找到符合條件的方案（{reason}）。原成果保持不變。"


def check_single_support_candidate(
    request: SingleSupportInput, candidate: support.SupportUnitCandidate,
    cancellation_token: CancellationToken | None = None,
) -> SingleSupportCandidate:
    """Use the certified physical Cartesian-pair evaluator; never persist checks."""
    checks = []
    for neighbor in request.neighbors:
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        if neighbor.unit is None:
            checks.append(SingleSupportNeighborCheck(neighbor.relation, (), (), "no_neighbor", None, True))
            continue
        first, second = ((neighbor.unit, candidate) if neighbor.relation == "前側"
                         else (candidate, neighbor.unit))
        outcome = support.evaluate_support_unit_pair(first, second)
        checks.append(SingleSupportNeighborCheck(
            neighbor.relation, neighbor.member_ids, neighbor.sources, outcome.status,
            outcome.distance, outcome.valid, outcome.comparisons,
        ))
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
    return SingleSupportCandidate(candidate, request.support_id, tuple(checks))


def preflight_single_support(
    request: SingleSupportInput, cancellation_token: CancellationToken | None = None,
) -> None:
    # Automatic gates apply to the target unit, never to fixed saved neighbors.
    issues = []
    for config in request.target.configs:
        for region in config.target_jack_regions:
            if region > support.get_jack_region_count(config.pile_centers):
                issues.append(f"支撐 {config.support_id} 目標區域 {region} 不可達。")
        issues.extend(issue.message for issue in support.preflight_required_joints(
            config, cancellation_token, required_positions=tuple(
                slot.position for member in config.required_joint_contexts or (config,)
                for slot in member.required_joints if slot.position is not None),
        ))
        if config.material_spec and not config.steel_lengths:
            issues.append(f"支撐 {config.support_id} 的材料規格沒有可購買料長。")
    if issues:
        raise ValueError("；".join(issues))


class OptimizeSingleSupport:
    def __init__(
        self, candidate_cache: MutableMapping[object, object], *,
        search_policy: solver_search.SolverSearchPolicy = solver_search.DEFAULT_SEARCH_POLICY,
    ) -> None:
        self.candidate_cache = candidate_cache
        self.search_policy = search_policy

    def execute(
        self, request: SingleSupportInput, *,
        on_progress: Callable[[str], None] | None = None,
        logger: Callable | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> OptimizeSingleSupportResult:
        if cancellation_token is not None:
            cancellation_token.raise_if_cancelled()
        preflight_single_support(request, cancellation_token)
        working_cache = copy.deepcopy(dict(self.candidate_cache))
        staged_updates: dict[object, object] = {}
        by_member = {}
        retained = []
        invalid_count = 0
        support.set_logger(logger)
        support.random.seed(self.search_policy.support_phase1_random_seed)
        try:
            for config in request.target.configs:
                if cancellation_token is not None:
                    cancellation_token.raise_if_cancelled()
                if on_progress is not None:
                    on_progress(f"正在產生支撐 {config.support_id} 候選方案……")
                pool, _diagnostics = load_support_candidate_pool(
                    config, working_cache, staged_updates,
                    policy=self.search_policy, cancellation_token=cancellation_token,
                )
                retained_pool = pool[:MAX_SINGLE_SUPPORT_CANDIDATES]
                retained.append((config.support_id, len(retained_pool)))
                unique = {}
                for plan in retained_pool:
                    if not plan.valid or plan.reason or not support.plan_matches_jack_targets(config, plan):
                        invalid_count += 1
                        continue
                    cloned = support.clone_plan_with_support_id(
                        plan, config.support_id, material_spec=config.material_spec,
                        shared_layout_group=config.shared_layout_group,
                    )
                    signature = support.shared_layout_signature(cloned)
                    if signature not in unique or cloned.score < unique[signature].score:
                        unique[signature] = cloned
                by_member[config.support_id] = list(unique.values())
            units = support.assemble_support_unit_candidates(
                request.target.unit_id, by_member,
                require_shared_layout=request.target.require_shared_layout,
                common_frame=request.zone.adjacency_contract.common_frame,
            )
            if on_progress is not None:
                on_progress(f"已保留 {len(units)} 個完整排列，正在檢查已勾鄰支……")
            feasible = []
            rejected = 0
            for unit in units:
                checked = check_single_support_candidate(request, unit, cancellation_token)
                if all(check.valid for check in checked.checks):
                    feasible.append(checked)
                else:
                    rejected += 1
            feasible.sort(key=lambda candidate: (candidate.plan.score, candidate.signature))
            selected = tuple(feasible[:MAX_SINGLE_SUPPORT_RESULTS])
            if cancellation_token is not None:
                cancellation_token.raise_if_cancelled()
            return OptimizeSingleSupportResult(
                request, selected,
                SingleSupportSearchCounts(tuple(retained), len(units), invalid_count,
                                          rejected, len(feasible), len(selected)),
                copy.deepcopy(staged_updates),
            )
        finally:
            support.set_logger(None)
