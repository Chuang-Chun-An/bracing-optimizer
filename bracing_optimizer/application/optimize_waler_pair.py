"""Two physical Walers share an ordered layout through their original evaluators."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from typing import Callable

from bracing_optimizer.algorithms import wales
from bracing_optimizer.algorithms.solver_search import SolverDiagnostics
from bracing_optimizer.algorithms.cancellation import CancellationToken
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from .optimize_waler import (GLOBAL_FINAL_POPULATION, SINGLE_TOP_5, OptimizeWaler,
                             OptimizeWalerRequest, OptimizeWalerResult, WalerCandidateRetentionProfile,
                             is_rc_waler_material, WalerOptimizationExcludedError)
from .project_data import ProjectDataModel
from .result_validation_context import CurrentResultContext
from .solver_input_builder import WalerProblemInput
from .waler_group_contract import require_waler_group_contract


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class WalerPairInput:
    """Immutable snapshot; decoded inputs are fresh views, never group truth."""
    group_id: str
    member_ids: tuple[str, str]
    candidate_source_id: str
    group_signature_json: str
    inputs_json: str

    @property
    def inputs(self) -> tuple[WalerProblemInput, WalerProblemInput]:
        values = json.loads(self.inputs_json)
        for value in values:
            for key in ("start_point", "end_point", "forbidden_points", "stock_items", "purchasable_lengths"):
                value[key] = tuple(value[key])
        return tuple(WalerProblemInput(**value) for value in values)

    @property
    def signature(self) -> str:
        return hashlib.sha256(_json((self.group_id, self.member_ids, self.candidate_source_id,
                                    self.group_signature_json, self.inputs_json)).encode("utf-8")).hexdigest()


def build_waler_pair_input(data: ProjectDataModel, identifier: str) -> WalerPairInput | None:
    group = require_waler_group_contract(data, target_ids=frozenset({identifier})).group_for(identifier)
    if group is None:
        return None
    context = CurrentResultContext(data)
    inputs = tuple(context.waler(member_id) for member_id in group.member_ids)
    return WalerPairInput(group.group_id, group.member_ids, group.candidate_source_id,
                          _json(group.signature), _json(tuple(asdict(item) for item in inputs)))


@dataclass(frozen=True)
class WalerPairCandidate:
    input_signature: str
    member_ids: tuple[str, str]
    plans_json: str

    @property
    def plans(self) -> tuple[dict, dict]:
        return tuple(json.loads(self.plans_json))

    @property
    def candidate_id(self) -> str:
        return hashlib.sha256(_json((self.input_signature, self.member_ids, self.plans_json)).encode("utf-8")).hexdigest()

    @property
    def link(self) -> dict:
        return {"version": 1, "candidate_id": self.candidate_id, "member_ids": list(self.member_ids),
                "input_signature": self.input_signature}


@dataclass(frozen=True)
class OptimizeWalerPairRequest:
    input: WalerPairInput
    material_ratio_targets: MaterialRatioTargets


@dataclass(frozen=True)
class OptimizeWalerPairResult:
    candidates: tuple[WalerPairCandidate, ...]
    baseline_result: OptimizeWalerResult
    reason: str = ""

    @property
    def diagnostics(self) -> SolverDiagnostics:
        return replace(self.baseline_result.diagnostics, legal_solution_found=bool(self.candidates),
            infeasibility_proven=False, result_is_stable=bool(self.candidates) and self.baseline_result.diagnostics.result_is_stable,
            valid_candidate_count=len(self.candidates), retained_candidate_count=len(self.candidates),
            unique_solution_count=len(self.candidates),
            affected_component_ids=list(self.candidates[0].member_ids) if self.candidates else [],
            main_issue_message=self.reason or self.baseline_result.diagnostics.main_issue_message)


def _plan_payload(evaluation: wales.WalerPlanEvaluation, required_length: int) -> dict:
    pieces = [("steel", length) for length in evaluation.segments]
    if evaluation.tail_adjustment:
        pieces.append(("shim", evaluation.tail_adjustment))
    return {"segments": list(evaluation.segments), "joints": list(evaluation.joints), "pieces": pieces,
            "steel_length": sum(evaluation.segments), "required_length": required_length,
            "tail_adjustment": evaluation.tail_adjustment, "gap": evaluation.gap,
            "valid": evaluation.valid, "errors": [wales.format_automatic_waler_issue(issue) for issue in evaluation.issues],
            "assignments": list(evaluation.assignments or ()), "total_waste": evaluation.total_waste,
            "buy_count": evaluation.buy_count, "distinct_groups": evaluation.distinct_groups,
            "length_variation": evaluation.length_variation, "under_4000_segment_count": evaluation.under_4000_segment_count,
            "segment_ratios": evaluation.segment_ratios, "ratio_penalty": evaluation.ratio_penalty,
            "joint_count": evaluation.joint_count, "score": evaluation.local_score}


class OptimizeWalerPair:
    CACHE_SCHEMA = "double-waler-shared-layout-v1"

    def __init__(self, optimize_waler_factory: Callable[[], OptimizeWaler] = OptimizeWaler):
        self.optimize_waler_factory = optimize_waler_factory

    def build_cache_key(self, request: OptimizeWalerPairRequest) -> tuple:
        optimizer = self.optimize_waler_factory()
        return (self.CACHE_SCHEMA, request.input.signature, tuple(asdict(request.material_ratio_targets).items()),
                optimizer.search_policy.cache_token)

    def evaluate_order(self, request: OptimizeWalerPairRequest, segments: tuple[int, ...]) -> WalerPairCandidate | None:
        """Evaluate each own station list and canonical tail, without union or mirroring."""
        joints = tuple(sum(segments[:index]) for index in range(1, len(segments)))
        evaluations = []
        for item in request.input.inputs:
            if is_rc_waler_material(item.material_spec):
                raise WalerOptimizationExcludedError(f"圍令 {item.waler_id} 為 RC，不進行材料配置最佳化。")
            cfg = self.optimize_waler_factory()._build_config(OptimizeWalerRequest(item, request.material_ratio_targets))
            evaluations.append(wales.evaluate_waler_plan(list(segments), list(joints), cfg, list(item.stock_items),
                                                         required_length=item.total_length))
        if (not all(evaluation.valid for evaluation in evaluations)
                or evaluations[0].tail_adjustment != evaluations[1].tail_adjustment):
            return None
        plans = tuple(_plan_payload(evaluation, item.total_length)
                      for evaluation, item in zip(evaluations, request.input.inputs))
        return WalerPairCandidate(request.input.signature, request.input.member_ids, _json(plans))

    def execute(self, request: OptimizeWalerPairRequest, *, on_progress=None, logger=None,
                cancellation_token: CancellationToken | None = None,
                retention_profile: WalerCandidateRetentionProfile = SINGLE_TOP_5) -> OptimizeWalerPairResult:
        retention_profile = WalerCandidateRetentionProfile(retention_profile)
        baseline = next(item for item in request.input.inputs if item.waler_id == request.input.candidate_source_id)
        raw = self.optimize_waler_factory().execute(OptimizeWalerRequest(
            replace(baseline, shared_layout_group=""), request.material_ratio_targets),
            on_progress=on_progress, logger=logger, cancellation_token=cancellation_token,
            retention_profile=GLOBAL_FINAL_POPULATION)
        unique = {}
        for payload in raw.solutions:
            if cancellation_token is not None:
                cancellation_token.raise_if_cancelled()
            if not payload.get("valid"):
                continue
            segments = tuple(payload.get("segments", ()))
            if segments in unique:
                continue
            candidate = self.evaluate_order(request, segments)
            if candidate is not None:
                unique[segments] = candidate
        candidates = sorted(unique.values(), key=lambda candidate: (
            sum(plan["score"] for plan in candidate.plans),
            tuple(candidate.plans[0]["segments"]), candidate.plans[0]["tail_adjustment"],
            tuple(plan["gap"] for plan in candidate.plans)))
        if retention_profile is SINGLE_TOP_5:
            candidates = candidates[:raw.config.top_n]
        return OptimizeWalerPairResult(tuple(candidates), raw,
                                      "" if candidates else "本輪未找到共同合法方案。")


class WalerPairSingleAdapter:
    """Expose common candidates through the existing Single dialog contract."""
    def __init__(self, pair_input: WalerPairInput, optimizer: OptimizeWalerPair):
        self.pair_input = pair_input
        self.optimizer = optimizer

    def build_cache_key(self, request: OptimizeWalerRequest) -> tuple:
        return self.optimizer.build_cache_key(OptimizeWalerPairRequest(self.pair_input, request.material_ratio_targets))

    def execute(self, request: OptimizeWalerRequest, **kwargs) -> OptimizeWalerResult:
        result = self.optimizer.execute(OptimizeWalerPairRequest(self.pair_input, request.material_ratio_targets), **kwargs)
        solutions = tuple({**candidate.plans[0], "shared_layout_candidate": candidate.link,
                           "shared_layout_plans": list(candidate.plans)} for candidate in result.candidates)
        cfg = self.optimizer.optimize_waler_factory()._build_config(OptimizeWalerRequest(
            self.pair_input.inputs[0], request.material_ratio_targets))
        return OptimizeWalerResult(solutions, result.diagnostics, cfg,
                                   result.baseline_result.search_policy_token)
