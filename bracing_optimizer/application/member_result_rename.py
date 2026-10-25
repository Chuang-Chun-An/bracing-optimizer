"""Explicit, namespace-aware transfer of the member references inventoried in D9.

Historical prose and material/source identities are never string-replaced.
An extension with no known reference contract rejects the transaction.
"""

from __future__ import annotations

import copy
import dataclasses
import re

from bracing_optimizer.algorithms.solver_search import SolverDiagnostics
from bracing_optimizer.algorithms.support import JackComparison
from bracing_optimizer.algorithms.waler_global import WalerGlobalDiagnostics
from .support_comparison import COMPARISON_KEYS

STRUT_SCALARS = {"support_id", "member_id", "first_member_id", "second_member_id", "reference_member_id"}
UNIT_SCALARS = {"unit_id", "first_unit_id", "second_unit_id"}
STRUT_LISTS = {"member_ids", "first_member_ids", "second_member_ids"}
UNIT_LISTS = {"unit_ids"}
WALER_LISTS = {"changed_waler_ids", "failed_waler_ids"}
MEMBER_LISTS = {"affected_component_ids", "current_member_ids", "retained_member_ids",
                "evaluated_member_ids", "affected_member_ids"}
WALER_MAPS = {"raw_candidate_counts_by_waler", "retained_candidate_counts_by_waler", "waler_facts"}
STRUT_MAPS = {"support_visibility", "support_plan_origins"}
MEMBER_MAPS = {"component_candidate_counts"}
TEXT_FIELDS = {"reason", "message", "messages", "main_issue_message", "escalation_reasons",
               "selection_reason", "summary", "errors", "warnings", "issues", "detail", "details", "violations",
               "invalid_reason_counts"}
NON_MEMBER_MAPS = {"breakdown", "score_breakdown", "issue_counts", "spec_usage", "spec_breakdown",
                   "pattern_usage", "material_concentration_spec_usage", "layout_selection_counts",
                   "material_style_distribution_after_selection", "material_style_distribution_before_selection",
                   "jack_center_groups_after_topn", "jack_center_groups_before_topn",
                   "terminal_jack_center_distribution", "material_histogram_distribution",
                   "max_steel_length_distribution", "max_steel_length_distribution_after_selection",
                   "max_steel_length_distribution_before_selection", "selection_counts",
                   "under_4000_state_distribution", "max_pattern_usage_state_distribution",
                   "pattern_concentration_state_distribution", "actual_region_counts", "counts"}
VALUE_FIELDS = set("""
version scope_kind scope_key engineering_assessment optimization_assessment selection_id
global_selection_provenance input_signature global_ratio_targets search_policy cache_token id
total_length forbidden_points material_spec stock_items purchasable_lengths policy_id policy_version
plans pieces joints gap jack_placements validation_issues not_evaluable_checks score valid pile_centers
waler_centers breakdown shared_layout_group total_score single_score_total jack_region_penalty
material_ratio_penalty material_ratio_analysis material_ratio_targets material_ratio_weight min_jack_distance
support_comparison_semantics support_common_assessment evidence_version complete unit_records boundary_records
jack_facts minimum_mm minimum_pair_ids applicable_pair_count adjacency_units adjacency_pairs comparisons
world_point outside_physical_coverage
shared_context first second minimum_distance region_difference region_penalty
first_piece_index second_piece_index piece_index common_center local_center center common_region local_region
region_id distance valid status common_projected local_region common_region predicate raw_value refined_value
error_bound_mm method precision_digits verdict first_jack_placements second_jack_placements jack_centers
jack_regions jack_region_ids min_jack_distance_between_supports required_joints position jack_side slot
contexts side_evaluations effective_positions target_slot targets facts code actual_value tolerance
member_directions member_waler_pairs maximum_region required_joint_rule_version prefix_bucket_semantics
phase2_failed counts reasons decision config diagnostics candidates actual_valid_count sufficient
shared_candidate_count jack_placement_mismatches jack_placement_sequences stage_history stopping_reason
joint_count shortage_penalty gap_penalty steel_lengths jack_count target_jack_regions from_waler_type to_waler_type
assignments best_score best_score_history best_valid_score bought buy_count candidate_count distinct_groups
generation generation_history generations individual length_variation long mid population_size ratio_penalty
result_count seed segment_length segment_ratios segments short stock_group stock_id stock_length
tail_adjustment total_bought total_waste under_4000_segment_count unique_valid_solution_count
valid_candidate_count valid_solution_count waste algorithm_version cumulative_state_count exact_search
final_objective final_state_count max_active_state_count merged_state_count out pruning_type
raw_candidate_count retained_candidate_count_after_signature_merge shared_inventory_optimized target_ratio
transition_count waler_count solution_summary total_short total_mid total_long total_out short_ratio mid_ratio
long_ratio ratio_deviation total_out_distance_mm changed_waler_count ratio_targets segment_counts
global_candidate_rank global_local_regret global_material_counts global_out_distance_mm legality adjustment
tail gap_breakdown joint_clearance min_piece_length max_piece_length required_length option_index
manual_modified global_selected result_series search_diagnostics global_search_diagnostics selected_plan
qty length label name type source stage beam_width precision_digits pruning_was_active result_is_stable
actual_count actual_region_counts after_selection after_topn beam_state_count_after_pruning
beam_state_count_before_adding_support before_selection before_topn best_state_score bucket_count
candidate_count_after_topn candidate_count_before_topn candidate_index centers classified_total
combination_count complete_layout_before_validation_count complete_legal_layout_count count cut_region
discarded_legal_target_layout_details discarded_legal_target_region_count
discarded_legal_target_region_no_under_4000_count discarded_rank discarded_stage distinct_material_spec_count
distinct_steel_length_count dominant_terminal_jack_center dominant_terminal_jack_ratio excess expected_count
final_candidate_count generated_state_count has_no_under_4000_candidate hits invalid_penalty jack jack_bucket_count
jack_center_bucket_size jack_center_groups_after_topn jack_center_groups_before_topn jack_edge_penalty jack_indices
jack_length jack_marginal_coverage jack_shim_order joint_penalty joint_positions layout_selection_counts layout_signature
layouts_truncated_by_max_layouts_per_combo length_combination_selection length_combination_selection_strategy
lowest_single_score material_concentration_analysis material_concentration_penalty material_concentration_spec_usage
material_concentration_threshold material_concentration_weight material_histogram_distribution material_ratio_counts
material_ratio_values material_style_count material_style_count_after_selection material_style_count_before_selection
material_style_distribution_after_selection material_style_distribution_before_selection max_pattern_usage
max_pattern_usage_state_distribution max_steel_combination_count max_steel_length_distribution
max_steel_length_distribution_after_selection max_steel_length_distribution_before_selection min_adjacent_jack_distance
min_adjacent_jack_distance_margin min_candidate_pool_size min_candidates_per_jack_bucket min_candidates_per_material_style
min_no_under_4000_candidates min_processed_steel_combinations min_retained_no_under_4000_candidates
min_unique_jack_centers min_unique_material_styles no_under_4000_count no_under_4000_count_after_topn
no_under_4000_count_before_topn ordinal out_count pair_evaluations pattern pattern_concentration
pattern_concentration_state_distribution pattern_kind_count pattern_usage penalty prefix_jack_max prefix_jack_min
processed_steel_combination_count pruned_partial_state_count ratio ratios raw_complete_layout_count raw_layout_count
raw_partial_state_count reference_center reference_piece_index remainder required_position retained_layouts returned_candidates
score_breakdown score_top selected_by_jack_bucket_guarantee selected_by_material_style_guarantee
selected_by_max_layouts_per_combo_count selected_by_no_under_4000_guarantee selected_by_score_fill
selected_combination_count selected_legal_target_region_count selection_counts selection_strategy shim shim_length shim_lengths
short_penalty short_steel_penalty side single_score slot_index spacing_status spec_breakdown spec_usage state_count steel
steel_3500_count steel_category_count_pattern_count_after_topn steel_category_count_pattern_count_before_topn
steel_combination_count steel_order steel_pattern steps strategy support_count support_index target_region
target_region_legal_layout_count target_region_legal_no_under_4000_count target_region_mismatch_count target_region_mismatches_by_slot
target_valid_candidate_count terminal_jack_center_count terminal_jack_center_distribution terminal_jack_center_over_50_percent
threshold total_combination_count total_steel_count under_4000_count under_4000_state_distribution under_4000_steel_count
unexplored_steel_combination_count unique_jack_center_count unique_plan_signature_count unique_steel_order_count_after_topn
unique_steel_order_count_before_topn unique_steel_pattern_count unique_steel_pattern_count_after_topn
unique_steel_pattern_count_before_topn unit_count valid_layout_count valid_pairs weight worst_state_score
candidate_pool_valid_count combinations_processed layouts_generated required_joint_preflight_issues settings side_facts
stop_reason valid_before_region valid_region_matched witness required_joint_contexts effective_required_positions
required_joint_evaluations actual_region end left_kind left_piece_index right_kind right_piece_index start
current_length current_region neighbor_region ok region_penalty_weight relation steel_length
random_seed result_count_after_stage_solution_merge tail_score_improvement
scope candidate_rank group_id max_gap manual_modified_at
""".split()) | {field.name for field in dataclasses.fields(SolverDiagnostics)} | {field.name for field in dataclasses.fields(JackComparison)}


class UnknownMemberReference(ValueError):
    pass


def _reference_transfer(table, old, new, shared_unit_ids, ordinary_unit_ids):
    namespace = {"walers": "waler", "struts": "support", "braces": "brace"}[table]
    def scalar(value, kind):
        if kind == namespace and value == new:
            raise ValueError(f"成果已有目標構件引用：{new}")
        return new if kind == namespace and value == old else value

    def unit(value):
        if namespace != "support":
            return value
        if value in shared_unit_ids:
            if value in ordinary_unit_ids and value in (old, new, f"support:{old}", f"support:{new}"):
                raise UnknownMemberReference(f"同名 shared／ordinary unit 引用無法唯一判定：{value}")
            return value
        if value in (new, f"support:{new}"):
            raise ValueError(f"成果已有目標 unit 引用：{new}")
        if value == old:
            return new
        return f"support:{new}" if value == f"support:{old}" else value

    def sequence(values, mapper):
        return type(values)(mapper(value) for value in values)

    def transfer(value, kind: str, path: str, field: str = ""):
        if field in TEXT_FIELDS:
            def historical_text(child):
                return child is None or isinstance(child, str) or (
                    isinstance(child, (tuple, list)) and all(historical_text(part) for part in child))
            if field == "invalid_reason_counts":
                supported = isinstance(value, dict) and all(isinstance(key, str) and type(count) is int
                                                            for key, count in value.items())
            else:
                supported = historical_text(value)
            if not supported:
                raise UnknownMemberReference(f"歷史文字欄位含未確認的結構化引用：{path}")
            return copy.deepcopy(value)
        if field in NON_MEMBER_MAPS:
            # Named score/material/category maps have their own key namespace.
            return copy.deepcopy(value)
        if field in STRUT_SCALARS:
            return scalar(value, "support")
        if field in UNIT_SCALARS:
            return unit(value)
        if field == "waler_id":
            return scalar(value, "waler")
        if field == "scope_key" and kind == "waler":
            return scalar(value, "waler")
        if field in STRUT_LISTS | UNIT_LISTS | WALER_LISTS | MEMBER_LISTS | {"participant_ids"}:
            ref_kind = "support" if field in STRUT_LISTS else "waler" if field in WALER_LISTS | {"participant_ids"} else kind
            mapper = unit if field in UNIT_LISTS else lambda item: scalar(item, ref_kind)
            if ref_kind == namespace and old in value and new in value:
                raise ValueError(f"成果引用目標衝突：{path}/{new}")
            return sequence(value, mapper)
        if field in WALER_MAPS | STRUT_MAPS | MEMBER_MAPS:
            ref_kind = "waler" if field in WALER_MAPS else "support" if field in STRUT_MAPS else kind
            if ref_kind == namespace and old in value and new in value:
                raise ValueError(f"成果引用目標衝突：{path}/{new}")
            return {scalar(key, ref_kind): transfer(item, kind, f"{path}/{key}") for key, item in value.items()}
        if field == "minimum_pair_ids":
            return sequence(value, lambda pair: sequence(pair, lambda endpoint: type(endpoint)(
                (unit(endpoint[0]), scalar(endpoint[1], "support"), endpoint[2]))))
        if field in ("member_directions", "member_waler_pairs"):
            def positions(item):
                output = list(item)
                output[0] = scalar(output[0], "support")
                if field == "member_waler_pairs":
                    output[1:] = [scalar(part, "waler") for part in output[1:]]
                return type(item)(output)
            return sequence(value, positions)
        if dataclasses.is_dataclass(value):
            replacements = {entry.name: transfer(getattr(value, entry.name), kind, f"{path}/{entry.name}", entry.name)
                            for entry in dataclasses.fields(value)}
            return dataclasses.replace(value, **replacements)
        if isinstance(value, (tuple, list)):
            return sequence(value, lambda child: transfer(child, kind, path))
        if isinstance(value, dict):
            if field in ("search_diagnostics", "global_search_diagnostics"):
                root_fields = ({entry.name for entry in dataclasses.fields(WalerGlobalDiagnostics)} | {"solution_summary"}
                               if field == "global_search_diagnostics" else
                               {entry.name for entry in dataclasses.fields(SolverDiagnostics)} | set(COMPARISON_KEYS) | {"best_score"})
                unknown = set(value) - root_fields
                if unknown:
                    raise UnknownMemberReference(f"無法確認診斷引用格式：{path}/{sorted(unknown)[0]}")
            output = {}
            for key, child in value.items():
                if "/selected_plan" in path and key in (STRUT_SCALARS | UNIT_SCALARS | STRUT_LISTS | UNIT_LISTS
                        | WALER_LISTS | MEMBER_LISTS | WALER_MAPS | STRUT_MAPS | MEMBER_MAPS
                        | {"waler_id", "participant_ids", "search_diagnostics", "global_search_diagnostics", "validation_issues"}):
                    raise UnknownMemberReference(f"方案擴充沒有已確認的 member 引用格式：{path}/{key}")
                known = (key in VALUE_FIELDS | TEXT_FIELDS | STRUT_SCALARS | UNIT_SCALARS | STRUT_LISTS |
                         UNIT_LISTS | WALER_LISTS | MEMBER_LISTS | WALER_MAPS | STRUT_MAPS | MEMBER_MAPS |
                         {"waler_id", "participant_ids"})
                if not known:
                    raise UnknownMemberReference(f"無法確認成果引用格式：{path}/{key}；本次改名未提交。")
                output[key] = transfer(child, kind, f"{path}/{key}", key) if known else child
            return output
        return copy.deepcopy(value)

    return transfer


def transfer_member_references(value, kind, table, old, new, *, shared_unit_ids=(), ordinary_unit_ids=(), field=""):
    """Apply the same inventoried R3 contract to canonical calculation facts."""
    transfer = _reference_transfer(table, old, new, set(shared_unit_ids), set(ordinary_unit_ids))
    return transfer(value, kind, "history/" + field, field)


def rename_result_items(items: dict, table: str, old: str, new: str) -> dict:
    namespace = {"walers": "waler", "struts": "support", "braces": "brace"}[table]
    shared_unit_ids: set[str] = set()
    ordinary_unit_ids: set[str] = set()
    def transfer(value, kind, path, field=""):
        return _reference_transfer(table, old, new, shared_unit_ids, ordinary_unit_ids)(value, kind, path, field)

    staged = {}
    for result_id, source in items.items():
        item = copy.deepcopy(source)
        kind = item.get("type", "")
        target_id = result_id
        if kind == "waler":
            payload = item["result"]
            identifier = str(payload.get("waler_id", "") or "")
            if not identifier:
                identifier = result_id.partition("-方案")[0]
            if namespace == "waler" and identifier == old:
                match = re.fullmatch(re.escape(old) + r"(-(?:單支)?方案\d+)", result_id)
                if not match:
                    raise UnknownMemberReference(f"無法確認圍令成果 key 格式：{result_id}")
                target_id = new + match.group(1)
                if target_id in items:
                    raise ValueError(f"成果目標 ID 已存在：{target_id}")
                payload["waler_id"] = old
            item["result"] = transfer(payload, kind, f"result_items/{result_id}/result")
        elif kind == "support":
            result = item["result"]
            shared_unit_ids = {plan.shared_layout_group for plan in result.plans if plan.shared_layout_group}
            ordinary_unit_ids = {plan.support_id for plan in result.plans if not plan.shared_layout_group}
            diagnostics = result.search_diagnostics or {}
            if isinstance(diagnostics, dict):
                common = diagnostics.get("support_common_assessment", {})
                records = list(diagnostics.get("adjacency_units", ()) or ())
                if isinstance(common, dict):
                    records.extend(common.get("unit_records", ()) or ())
                for record in records:
                    if isinstance(record, dict) and isinstance(record.get("member_ids"), (list, tuple)):
                        target = shared_unit_ids if len(record["member_ids"]) > 1 else ordinary_unit_ids
                        target.add(record.get("unit_id"))
            if namespace == "support" and any(plan.support_id == new for plan in result.plans):
                raise ValueError(f"成果已有目標支撐引用：{new}")
            result.plans = [transfer(plan, kind, f"result_items/{result_id}/plans") for plan in result.plans]
            result.search_diagnostics = transfer(result.search_diagnostics, kind, f"result_items/{result_id}/diagnostics", "search_diagnostics")
            if hasattr(result, "_adjacency_units"):
                result._adjacency_units = transfer(result._adjacency_units, kind, f"result_items/{result_id}/units")
        if "support_visibility" in item:
            item["support_visibility"] = transfer(item["support_visibility"], kind, result_id, "support_visibility")
        if "lifecycle" in item:
            item["lifecycle"] = transfer(item["lifecycle"], kind, result_id)
            if kind == "waler" and namespace == "waler" and item["lifecycle"].get("scope_key") == old:
                item["lifecycle"]["scope_key"] = new
        if 'elevation_rule_evidence' in item:
            from .elevation_rule_evidence import validate_item_evidence
            evidence = copy.deepcopy(item['elevation_rule_evidence'])
            for record in evidence['members']:
                role = record['role']
                identifier = record['member_id']
                if role == namespace and identifier == new:
                    raise ValueError(f"成果已有目標構件引用：{new}")
                record['member_id'] = new if role == namespace and identifier == old else identifier
            item['elevation_rule_evidence'] = validate_item_evidence(evidence, item)
        if target_id in staged:
            raise ValueError(f"成果目標 ID 衝突：{target_id}")
        staged[target_id] = item
    return staged
