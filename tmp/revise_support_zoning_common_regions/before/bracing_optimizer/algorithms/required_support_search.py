"""Bounded full-piece search for required joints; the empty-input solver is untouched."""

from __future__ import annotations

import heapq
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Sequence

from bracing_optimizer.algorithms import support as core
from bracing_optimizer.algorithms.cancellation import CancellationToken
from bracing_optimizer.domain.support_required_joints import evaluate_required_joints


def contexts(config: core.SupportConfig) -> tuple[core.SupportConfig, ...]:
    return tuple(sorted(config.required_joint_contexts, key=lambda item: item.support_id)) or (config,)


def context_key(config: core.SupportConfig) -> tuple:
    return tuple((item.support_id, item.total_length, tuple(item.pile_centers), tuple(item.waler_centers),
        item.jack_count, item.target_jack_regions, core.normalize_waler_type(item.from_waler_type),
        core.normalize_waler_type(item.to_waler_type), tuple(core.configured_steel_lengths(item)),
        tuple(sorted((setting.position, setting.jack_side) for setting in item.required_joints if setting.position is not None)))
        for item in contexts(config))


@dataclass(frozen=True)
class PrefixState:
    context: tuple
    prefix: tuple[tuple[str, int], ...]
    mode: str
    shim: int
    pending_jack: bool = False
    remaining: tuple[int, ...] | None = None

    @property
    def station(self) -> int:
        return sum(length for _, length in self.prefix)


def initial_states(config: core.SupportConfig, shim_sizes: Sequence[int], remaining=None) -> list[PrefixState]:
    key = context_key(config)
    members = contexts(config)
    modes = set()
    for ctx in members:
        ft, tt = core.normalize_waler_type(ctx.from_waler_type), core.normalize_waler_type(ctx.to_waler_type)
        lane_modes = ({"from", "to"} if ft == tt == "RC" else {"from"} if ft == "RC" else {"to"} if tt == "RC" else {"near"})
        modes = lane_modes if not modes else modes & lane_modes
    states = []
    for shim in shim_sizes:
        for mode in sorted(modes) if shim else ("none",):
            states.append(PrefixState(key, (), mode, shim, remaining=remaining))
    return states


def state_sort_key(state: PrefixState) -> tuple:
    steel = tuple(length for kind, length in state.prefix if kind == "steel")
    return (core._steel_order_state_penalty(steel), len(state.prefix), state.prefix,
            state.mode, state.shim, state.pending_jack, state.remaining or ())


def advance(state: PrefixState, kind: str, length: int) -> PrefixState:
    remaining = state.remaining
    if kind == "steel" and remaining is not None:
        values = list(remaining)
        values.remove(length)
        remaining = tuple(values)
    pending = kind == "shim" and state.mode == "near" and (not state.prefix or state.prefix[-1][0] != "jack")
    return PrefixState(state.context, state.prefix+((kind,length),), state.mode, state.shim, pending, remaining)


def actions(state: PrefixState, config: core.SupportConfig, steel: Sequence[int]) -> list[tuple[str,int]]:
    prefix = state.prefix
    counts = Counter(kind for kind, _ in prefix)
    if state.mode == "to" and counts["shim"]:
        return []
    if state.mode == "from" and not prefix:
        return [("shim",state.shim)]
    options = []
    if counts["jack"] < config.jack_count:
        last_jack = max((i for i,(kind,_) in enumerate(prefix) if kind == "jack"),default=-1)
        if last_jack < 0 or any(kind == "steel" for kind,_ in prefix[last_jack+1:]):
            options.append(("jack",core.JACK_LENGTH))
    if state.pending_jack:
        return options
    if counts["steel"] < core.SUPPORT_DP_MAX_STEEL_PIECES:
        allowed = sorted(set(state.remaining)) if state.remaining is not None else steel
        options.extend(("steel", length) for length in allowed if length > 0)
    if state.shim and not counts["shim"]:
        if state.mode == "near" and (counts["jack"] < config.jack_count or prefix and prefix[-1][0] == "jack"):
            options.append(("shim",state.shim))
        elif state.mode == "to" and counts["jack"] == config.jack_count and prefix and prefix[-1][0] == "steel":
            options.append(("shim",state.shim))
    return options


def prefix_allowed(state: PrefixState, previous: PrefixState, members, positions, diagnostics: Counter) -> bool:
    start, end = previous.station, state.station
    kind, length = state.prefix[-1]
    for r in positions:
        if start < r < end:
            diagnostics["required_crossing_pruned"] += 1
            return False
        if r == start and (not previous.prefix or "steel" not in (previous.prefix[-1][0],kind)):
            diagnostics["required_kind_pruned"] += 1
            return False
    for ctx in members:
        if core.forbidden_piece_joint_hits(list(state.prefix),ctx):
            diagnostics["engineering_prefix_pruned"] += 1
            return False
        if kind == "jack":
            ordinal = sum(k == "jack" for k,_ in previous.prefix)
            region = core.get_jack_region_id(start+length/2,ctx.pile_centers)
            if region != ctx.target_jack_regions[ordinal]:
                diagnostics["target_prefix_pruned"] += 1
                return False
        facts = evaluate_required_joints(ctx.required_joints,state.prefix,ctx.pile_centers,ctx.total_length)
        if facts.side_issues:
            diagnostics["required_side_pruned"] += 1
            return False
    return True


def complete_plan(state: PrefixState, config: core.SupportConfig, members, diagnostics: Counter | None = None) -> core.SupportPlan | None:
    counts = Counter(kind for kind,_ in state.prefix)
    if state.pending_jack or counts["jack"] != config.jack_count or counts["shim"] != bool(state.shim) or not counts["steel"]:
        return None
    if state.remaining:
        return None
    plans = [core.evaluate_single_support(ctx,list(state.prefix)) for ctx in members]
    if not all(plan.valid for plan in plans):
        if diagnostics is not None:
            diagnostics["complete_engineering_invalid"] += 1
        return None
    if not all(core.plan_matches_jack_targets(ctx,plan) for ctx,plan in zip(members,plans)):
        if diagnostics is not None:
            diagnostics["complete_target_mismatch"] += 1
        return None
    return core.evaluate_single_support(config,list(state.prefix))


def retain(states, limit: int, diagnostics: Counter, *, witness=(), scope="dp") -> list[PrefixState]:
    unique = dict.fromkeys(states)
    diagnostics["identity_duplicates"] += len(states)-len(unique)
    def seeded(state):
        return bool(witness and state.prefix == witness[:len(state.prefix)]
                    and (state.mode != "from" or witness[0][0] == "shim")
                    and (state.mode != "to" or witness[-1][0] == "shim"))
    ordered = sorted(unique,key=lambda state: (0 if seeded(state) else 1,state_sort_key(state)))
    diagnostics["capacity_pruned"] += max(0,len(ordered)-limit)
    diagnostics[f"{scope}_capacity_pruned"] += max(0,len(ordered)-limit)
    return ordered[:limit]


def discover_combinations(config: core.SupportConfig, diagnostics: Counter, token: CancellationToken | None):
    members = contexts(config)
    upper = min(ctx.total_length-core.SUPPORT_MIN_GAP for ctx in members)
    lower = max(ctx.total_length-core.MAX_GAP for ctx in members)
    steel = sorted(set.intersection(*(set(core.configured_steel_lengths(ctx)) for ctx in members)))
    positions = sorted({item.position for ctx in members for item in ctx.required_joints if item.position is not None})
    buckets = {0:initial_states(config,core.SHIM_LENGTHS)}
    queue, queued = [0], {0}
    combos = {}
    while queue:
        if token is not None:
            token.raise_if_cancelled()
        amount = heapq.heappop(queue)
        states = buckets.pop(amount)
        diagnostics["peak_retained_states_per_sum"] = max(diagnostics["peak_retained_states_per_sum"],len(states))
        incoming = defaultdict(list)
        for state in states:
            if amount >= lower:
                plan = complete_plan(state,config,members,diagnostics)
                if plan is not None:
                    lengths = sorted(length for kind,length in state.prefix if kind == "steel")
                    key = (tuple(lengths),state.shim,plan.gap)
                    combo = {"steel_lengths":lengths,"shim":state.shim,"gap":plan.gap,
                             "score":core.calculate_length_combination_prescore(lengths,state.shim,plan.gap,config.jack_count),
                             "witness":state.prefix}
                    if key not in combos or state_sort_key(state) < combos[key][0]:
                        combos[key] = (state_sort_key(state),combo)
                    diagnostics["dp_complete_witnesses"] += 1
            for kind,length in actions(state,config,steel):
                diagnostics["raw_partial_state_count"] += 1
                if amount+length > upper:
                    diagnostics["sum_bound_pruned"] += 1
                    continue
                candidate = advance(state,kind,length)
                if prefix_allowed(candidate,state,members,positions,diagnostics):
                    incoming[amount+length].append(candidate)
        for destination, expanded in incoming.items():
            buckets[destination] = retain([*buckets.get(destination,()),*expanded],core.SUPPORT_DP_MAX_STATES_PER_SUM,diagnostics)
            if destination not in queued:
                queued.add(destination)
                heapq.heappush(queue,destination)
    return [item[1] for item in combos.values()]


def fixed_combo_beam(config: core.SupportConfig, combo: dict, beam_width: int, diagnostics: Counter,
                     token: CancellationToken | None) -> list[core.SupportPlan]:
    members = contexts(config)
    positions = sorted({item.position for ctx in members for item in ctx.required_joints if item.position is not None})
    target = config.total_length-combo["gap"]
    witness = combo["witness"]
    beam = initial_states(config,[combo["shim"]],tuple(combo["steel_lengths"]))
    beam = retain(beam,beam_width,diagnostics,witness=witness,scope="beam")
    for _ in range(len(witness)):
        if token is not None:
            token.raise_if_cancelled()
        expanded = []
        for state in beam:
            for kind,length in actions(state,config,()):
                diagnostics["raw_partial_state_count"] += 1
                if state.station+length > target:
                    diagnostics["sum_bound_pruned"] += 1
                    continue
                candidate = advance(state,kind,length)
                if prefix_allowed(candidate,state,members,positions,diagnostics):
                    expanded.append(candidate)
        beam = retain(expanded,beam_width,diagnostics,witness=witness,scope="beam")
        if not beam:
            break
    plans = {}
    for state in beam:
        if state.station == target:
            plan = complete_plan(state,config,members,diagnostics)
            if plan is not None:
                plans[state.prefix] = plan
    return list(plans.values())


def refresh_required_diagnostics(config: core.SupportConfig, record: dict) -> None:
    """Rebuild source slot facts on cache reuse without changing the input rows."""
    members = contexts(config)
    inner = record.setdefault("diagnostics", {})
    inner["required_joint_rule_version"] = "required_joints_nominal_v1"
    inner["required_joint_contexts"] = [
        {"support_id": ctx.support_id, "total_length": ctx.total_length,
         "settings": [{"slot_index": slot, "position": item.position, "side": item.jack_side,
                       "cut_region": core.get_jack_region_id(item.position, ctx.pile_centers)}
                      for slot, item in enumerate(ctx.required_joints) if item.position is not None]}
        for ctx in members
    ]
    inner["effective_required_positions"] = sorted({item.position for ctx in members for item in ctx.required_joints if item.position is not None})
    inner["required_joint_evaluations"] = [
        {"support_id": ctx.support_id, "pieces": list(plan.pieces),
         "side_facts": list(evaluate_required_joints(ctx.required_joints, plan.pieces, ctx.pile_centers, ctx.total_length).facts)}
        for plan in record.get("returned_candidates", ()) for ctx in members
    ]


def generate_required_candidates(
    config: core.SupportConfig, *, max_combinations: int, final_count: int, beam_width: int,
    max_layouts: int, selection_strategy: str, bucket_size: float, bucket_quota: int,
    style_quota: int, no_short_quota: int, diagnostics_out: dict | None,
    cancellation_token: CancellationToken | None,
) -> list[core.SupportPlan]:
    diagnostic_counts = Counter()
    members = contexts(config)
    positions = tuple(sorted({item.position for ctx in members for item in ctx.required_joints if item.position is not None}))
    preflight = [issue for ctx in members for issue in core.preflight_required_joints(ctx,cancellation_token,required_positions=positions)]
    if preflight:
        if diagnostics_out is not None:
            diagnostics_out.update({"required_joint_preflight_issues":[{"code":item.code,"message":item.message,"facts":item.facts} for item in preflight]})
        return []
    combinations = discover_combinations(config,diagnostic_counts,cancellation_token)
    combinations.sort(key=core.combo_sort_key)
    selected, combo_diagnostics = core.select_diverse_length_combinations(combinations,max_combinations,strategy=selection_strategy)
    pool = {}
    for combo in selected:
        plans = fixed_combo_beam(config,combo,beam_width,diagnostic_counts,cancellation_token)
        diagnostic_counts["raw_complete_layout_count"] += len(plans)
        layouts = core.select_diverse_eligible_layouts(plans,max_layouts_per_combo=max_layouts,jack_center_bucket_size=bucket_size)
        diagnostic_counts["layouts_retained"] += len(layouts)
        diagnostic_counts["layout_retention_pruned"] += len(plans)-len(layouts)
        for plan in layouts:
            pool[tuple(plan.pieces)] = plan
    returned, selected_diagnostics = core.select_diverse_top_candidates(list(pool.values()),final_candidate_count=final_count,
        jack_center_bucket_size=bucket_size,min_candidates_per_jack_bucket=bucket_quota,
        min_candidates_per_material_style=style_quota,min_retained_no_under_4000_candidates=no_short_quota)
    inner = {**dict(diagnostic_counts),"prefix_bucket_semantics":"full_piece_sum","combinations_processed":len(selected),
             "valid_before_region":len(pool),"valid_region_matched":len(pool),"layouts_generated":len(pool),
             "candidate_pool_valid_count":len(pool),"length_combination_selection":combo_diagnostics,
             "stop_reason":"本輪受限制搜尋未找到符合斷點／側別的候選" if not returned else "受限制完整構件搜尋完成",
             **selected_diagnostics}
    for name in ("dp_capacity_pruned", "beam_capacity_pruned", "complete_engineering_invalid", "complete_target_mismatch"):
        inner.setdefault(name, 0)
    inner["pruned_partial_state_count"] = sum(diagnostic_counts[name] for name in (
        "sum_bound_pruned", "capacity_pruned", "required_crossing_pruned", "required_kind_pruned",
        "required_side_pruned", "engineering_prefix_pruned", "target_prefix_pruned"))
    inner["candidate_benchmark"] = core.support_candidate_benchmark_summary(config=config,combination_count=len(selected),
        diagnostics=inner,candidate_pool=list(pool.values()),returned_candidates=returned,jack_center_bucket_size=bucket_size)
    record = {"max_steel_combination_count":max_combinations,"combination_count":len(selected),
              "target_valid_candidate_count":final_count,"final_candidate_count":final_count,"min_candidate_pool_size":final_count,
              "diagnostics":inner,"candidates":list(pool.values()),"retained_layouts":returned[:10],"returned_candidates":returned}
    refresh_required_diagnostics(config, record)
    if diagnostics_out is not None:
        diagnostics_out.clear()
        diagnostics_out.update(record)
    core.log_support_candidate_diagnostics(config,record)
    return returned
