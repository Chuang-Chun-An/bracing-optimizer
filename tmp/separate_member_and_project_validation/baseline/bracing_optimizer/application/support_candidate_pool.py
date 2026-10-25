"""Shared Phase 1 cache/generation coordination; search policies are unchanged."""
from __future__ import annotations

import copy
from typing import MutableMapping

from bracing_optimizer.algorithms import solver_search, support
from bracing_optimizer.algorithms.cancellation import CancellationToken


def load_support_candidate_pool(
    config: support.SupportConfig,
    working_cache: MutableMapping[object, object],
    staged_cache_updates: MutableMapping[object, object],
    *,
    policy: solver_search.SolverSearchPolicy = solver_search.DEFAULT_SEARCH_POLICY,
    cancellation_token: CancellationToken | None = None,
) -> tuple[list[support.SupportPlan], dict]:
    """Return the original retained pool and raw diagnostic record for one config."""
    max_steel_combination_count = policy.support_phase1_length_combination_count
    target_valid_candidate_count = policy.support_phase1_retained_candidate_count
    diagnostic_record = {}
    phase1_beam_width = support.SUPPORT_PHASE1_LAYOUT_BEAM_WIDTH
    max_layouts_per_combo = support.SUPPORT_PHASE1_MAX_LAYOUTS_PER_COMBO
    min_processed_steel_combinations = (
        support.SUPPORT_DEFAULT_MIN_PROCESSED_STEEL_COMBINATIONS
    )
    min_candidate_pool_size = support.SUPPORT_DEFAULT_MIN_CANDIDATE_POOL_SIZE
    min_unique_jack_centers = support.SUPPORT_DEFAULT_MIN_UNIQUE_JACK_CENTERS
    min_no_under_4000_candidates = (
        support.SUPPORT_DEFAULT_MIN_NO_UNDER_4000_CANDIDATES
    )
    min_unique_material_styles = (
        support.SUPPORT_DEFAULT_MIN_UNIQUE_MATERIAL_STYLES
    )
    jack_center_bucket_size = policy.support_phase1_jack_bucket_size
    min_candidates_per_jack_bucket = (
        policy.support_phase1_candidates_per_jack_bucket
    )
    min_candidates_per_material_style = (
        support.SUPPORT_DEFAULT_MIN_CANDIDATES_PER_MATERIAL_STYLE
    )
    min_retained_no_under_4000_candidates = (
        support.SUPPORT_DEFAULT_MIN_RETAINED_NO_UNDER_4000_CANDIDATES
    )
    final_candidate_count = target_valid_candidate_count
    cache_key = support.build_support_candidate_cache_key(
        config,
        max_length_combinations=max_steel_combination_count,
        final_candidate_count=final_candidate_count,
        beam_width=phase1_beam_width,
        max_layouts_per_combo=max_layouts_per_combo,
        min_processed_steel_combinations=min_processed_steel_combinations,
        min_candidate_pool_size=min_candidate_pool_size,
        min_unique_jack_centers=min_unique_jack_centers,
        min_no_under_4000_candidates=min_no_under_4000_candidates,
        min_unique_material_styles=min_unique_material_styles,
        jack_center_bucket_size=jack_center_bucket_size,
        min_candidates_per_jack_bucket=min_candidates_per_jack_bucket,
        min_candidates_per_material_style=min_candidates_per_material_style,
        min_retained_no_under_4000_candidates=(
            min_retained_no_under_4000_candidates
        ),
        solver_search_policy_id=policy.policy_id,
        solver_search_policy_version=policy.policy_version,
    )
    if cache_key not in working_cache:
        support.log(f"產生支撐 {config.support_id} 候選解...")
        generated_candidates = support.generate_single_support_candidates(
            config=config,
            min_candidates=final_candidate_count,
            final_candidate_count=final_candidate_count,
            max_length_combinations=max_steel_combination_count,
            beam_width=phase1_beam_width,
            max_layouts_per_combo=max_layouts_per_combo,
            min_processed_steel_combinations=min_processed_steel_combinations,
            min_candidate_pool_size=min_candidate_pool_size,
            min_unique_jack_centers=min_unique_jack_centers,
            min_no_under_4000_candidates=min_no_under_4000_candidates,
            min_unique_material_styles=min_unique_material_styles,
            jack_center_bucket_size=jack_center_bucket_size,
            min_candidates_per_jack_bucket=min_candidates_per_jack_bucket,
            min_candidates_per_material_style=(
                min_candidates_per_material_style
            ),
            min_retained_no_under_4000_candidates=(
                min_retained_no_under_4000_candidates
            ),
            diagnostics_out=diagnostic_record,
            cancellation_token=cancellation_token,
        )
        cache_entry = {
            "candidates": generated_candidates,
            "diagnostics": diagnostic_record,
        }
        working_cache[cache_key] = cache_entry
        staged_cache_updates[cache_key] = copy.deepcopy(cache_entry)
        candidates = generated_candidates
    else:
        support.log(f"支撐 {config.support_id} 使用本次候選快取。")
        cache_entry = working_cache[cache_key]
        if isinstance(cache_entry, dict):
            candidates = cache_entry.get("candidates", [])
            diagnostic_record = cache_entry.get("diagnostics") or {}
            if diagnostic_record:
                diagnostic_record.setdefault(
                    "max_steel_combination_count",
                    max_steel_combination_count,
                )
                diagnostic_record.setdefault(
                    "target_valid_candidate_count",
                    target_valid_candidate_count,
                )
                diagnostic_record.setdefault(
                    "final_candidate_count",
                    final_candidate_count,
                )
                diagnostic_record.setdefault(
                    "min_candidate_pool_size",
                    min_candidate_pool_size,
                )
                support.log_support_candidate_diagnostics(
                    config,
                    diagnostic_record,
                )
        else:
            candidates = cache_entry
            diagnostic_record = {}

    if support.has_required_joint_constraints(config):
        from bracing_optimizer.algorithms.required_support_search import refresh_required_diagnostics
        refresh_required_diagnostics(config, diagnostic_record)
        refreshed_candidates = []
        for plan in candidates:
            refreshed = support.evaluate_single_support(config, plan.pieces)
            refreshed.selection_reason = getattr(plan, "selection_reason", "")
            refreshed_candidates.append(refreshed)
        candidates = refreshed_candidates

    return candidates, diagnostic_record
