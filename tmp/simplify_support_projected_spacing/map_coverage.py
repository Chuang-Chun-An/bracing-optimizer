"""Concrete requirement-family evidence; scenarios share integration regressions."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CHANGE = ROOT / 'openspec/changes/simplify-support-projected-spacing'

def ref(path, symbol):
    tree = ast.parse((ROOT / path).read_text(encoding='utf-8-sig'))
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == symbol:
            return {'path': path, 'symbol': symbol, 'line': node.lineno}
    raise AssertionError((path, symbol))

def t(module, *symbols):
    return [ref('tests/test_' + module + '.py', symbol) for symbol in symbols]

def c(module, *symbols):
    return [ref('bracing_optimizer/' + module + '.py', symbol) for symbol in symbols]

frame = c('domain/support_common_regions', 'build_longitudinal_frame', 'project_jack_fact')
builder = c('application/solver_input_builder', '_build_adjacency_contract', 'build_geometry_zone')
pair = c('algorithms/support', 'evaluate_support_unit_pair', '_unit_pair_snapshots', 'build_global_solution', 'fallback_global_solution')
assembly = c('algorithms/support', 'assemble_support_unit_candidates', '_project_support_units')
saved = c('application/support_comparison', '_audit_saved_evidence', 'support_comparison_view', 'saved_neighbor_checks')
producer = c('application/support_comparison', 'complete_common_result')
manual = c('application/plan_editing', 'stage_edit', 'neighbor_checks', 'recalculate_global_solution')
auto = c('application/optimize_support_zone', '_solve', 'execute')
numeric = c('domain/support_projection_numeric', 'compare_projected_spacing', 'compare')

# One entry per ADDED/MODIFIED requirement, in artifact order. These are shared
# regression evidence, not a claim of 143 separate one-scenario test functions.
families = [
 (frame + builder, t('support_projected_spacing', 'ProjectedFrameAndInputTests')),
 (frame + pair, t('support_projected_spacing', 'ProjectedPairTests', 'test_projection_uses_actual_from_and_not_lateral_distance')),
 (pair, t('support_projected_spacing', 'test_shared_actual_lanes_cannot_be_averaged', 'test_global_and_fallback_minimum_use_identical_all_pair_outcomes', 'test_v2_audit_rejects_missing_duplicate_edge_fact_and_minimum_tie')),
 (pair + auto, t('support_adjacency_phase2', 'test_diagnostics_use_the_same_external_pair_set') + t('support_comparison_provenance', 'test_numeric_unresolved_discards_staged_cache_and_manual_staging')),
 (pair + saved, t('support_projected_spacing', 'test_zero_jacks_do_not_bridge_consecutive_units', 'test_marker_versions_and_unknown_raw_values_preserve_semantics') + t('support_comparison_provenance', 'test_complete_applicable_and_no_pair_terminal_evidence')),
 (builder, t('main_project_editing', 'test_main_allows_geometry_invalid_zoning_to_be_edited') + t('project_persistence', 'test_geometry_invalid_shared_zoning_round_trips_as_project_data') + t('solver_input_builder', 'SupportInputBuilderTests')),
 (assembly + frame + pair, t('support_projected_spacing', 'test_shared_merge_targets_and_required_contexts_remain_local', 'test_only_second_shared_center_mismatch_fails_before_projection', 'test_all_products_have_exact_physical_identity_coverage', 'test_shared_actual_lanes_cannot_be_averaged', 'test_finite_manual_outside_coverage_and_reverse_direction_are_projectable') + t('support_common_regions', 'test_shared_is_one_unit_and_reordering_keeps_the_contract')),
 (pair, t('support_adjacency_phase2', 'test_diagnostics_use_the_same_external_pair_set', 'test_shared_external_boundaries_are_counted_once') + t('support_jack_configuration', 'test_cartesian_all_regions_and_boundaries')),
 (auto + pair + assembly, t('optimize_support_zone', 'test_geometry_order_and_cache_hits_produce_same_phase2_result') + t('support_comparison_provenance', 'test_local_cache_hit_reprojects_current_world_geometry') + t('support_projected_spacing', 'test_global_and_fallback_minimum_use_identical_all_pair_outcomes')),
 (manual + pair, t('plan_editing', 'test_manual_recalculation_uses_geometry_contract_and_neighbors', 'test_shared_lane_neighbors_are_only_external_units', 'test_invalid_project_geometry_rejects_staged_edit_transactionally') + t('support_plural_workflows', 'test_manual_target_mismatch_and_second_jack_only_edit')),
 (assembly + auto, t('support_projected_spacing', 'test_eight_current_producer_local_pools_and_cache_keys_are_unchanged') + t('support_required_joints', 'RequiredJointIngressTests', 'RequiredJointPersistenceTests') + t('support_shim_fixture_regression', 'SupportShimRealFixtureRegressionTests')),
 (builder + c('domain/support_adjacency', 'validate_support_orientation'), t('support_jack_configuration', 'JackSolverInputTests') + t('support_plural_workflows', 'test_loaded_noop_neighbor_analysis_still_checks_orientation') + t('project_persistence', 'test_geometry_invalid_shared_zoning_round_trips_as_project_data') + t('plan_editing', 'test_invalid_project_geometry_rejects_staged_edit_transactionally')),
 (saved + manual, t('support_projected_spacing', 'test_real_v1_snapshots_audit_and_roundtrip_without_new_geometry', 'test_changed_v1_manual_edit_upgrades_whole_result_and_noop_preserves_snapshot', 'test_summary_distinguishes_saved_projected_v1_legacy_and_empty_pairs', 'test_excel_and_dxf_mixed_sources_keep_existing_output_boundaries') + t('support_comparison_provenance', 'test_readonly_trial_never_upgrades_saved_marker')),
 (auto + manual, t('main_project_editing', 'test_solver_geometry_preflight_preserves_committed_result') + t('support_required_joints', 'test_unreachable_point_stops_before_cache_lookup_and_generation', 'test_candidate_and_phase2_failure_discard_all_staged_cache_updates') + t('support_comparison_provenance', 'test_numeric_unresolved_discards_staged_cache_and_manual_staging')),
 (numeric + pair + auto, t('support_common_regions', 'ProjectionNumericTests') + t('support_projected_spacing', 'test_disjoint_contact_and_chain_axes_do_not_call_overlap_or_columns', 'test_unresolved_pair_is_not_skipped_or_replaced_with_no_pairs') + t('support_comparison_provenance', 'test_numeric_unresolved_discards_staged_cache_and_manual_staging')),
 (assembly + frame + pair, t('support_projected_spacing', 'test_all_products_have_exact_physical_identity_coverage', 'test_shared_merge_targets_and_required_contexts_remain_local', 'test_only_second_shared_center_mismatch_fails_before_projection', 'test_shared_actual_lanes_cannot_be_averaged', 'test_finite_manual_outside_coverage_and_reverse_direction_are_projectable') + t('support_comparison_provenance', 'test_shared_finite_manual_overlength_layout_is_staged_as_invalid')),
 (frame + builder + assembly, t('support_common_regions', 'CommonColumnAndTargetTests') + t('support_projected_spacing', 'test_eight_current_producer_local_pools_and_cache_keys_are_unchanged') + t('support_comparison_provenance', 'test_local_cache_hit_reprojects_current_world_geometry') + t('support_shim_fixture_regression', 'test_y1a_actual_group_solves_local_targets_and_all_physical_projected_pairs')),
 (c('algorithms/support', 'preflight_required_joints', 'get_support_config_key', 'evaluate_single_support') + c('domain/support_required_joints', 'evaluate_required_joints') + manual, t('support_required_joints', 'RequiredJointSlotTests', 'RequiredJointIngressTests', 'RequiredJointEngineeringTests', 'RequiredJointSearchTests', 'RequiredJointOperationTests', 'RequiredJointManualTests', 'RequiredJointPersistenceTests') + t('support_projected_spacing', 'test_eight_current_producer_local_pools_and_cache_keys_are_unchanged')),
 (frame, t('support_projected_spacing', 'test_projection_uses_actual_from_and_not_lateral_distance', 'test_one_to_two_uses_both_and_actual_projection_not_raw_local') + t('support_common_regions', 'ProjectionNumericTests')),
 (manual + saved, t('support_plural_workflows', 'test_manual_target_mismatch_and_second_jack_only_edit') + t('plan_editing', 'test_support_editing_applies_invalid_engineering_layout_for_review', 'test_support_editing_same_normalized_layout_is_no_op') + t('support_comparison_provenance', 'test_noop_does_not_upgrade_or_rewrite_raw_extensions')),
 (saved + producer, t('support_projected_spacing', 'test_real_v1_snapshots_audit_and_roundtrip_without_new_geometry', 'test_marker_versions_and_unknown_raw_values_preserve_semantics', 'test_mixed_result_model_and_raw_diagnostics_roundtrip_do_not_alias') + t('support_comparison_provenance', 'test_actual_prechange_schema4_payloads_load_without_marker_upgrade') + t('support_required_joints', 'test_storage_requires_three_exact_records_and_never_repairs_them')),
 (producer + auto + manual, t('support_projected_spacing', 'test_changed_v1_manual_edit_upgrades_whole_result_and_noop_preserves_snapshot') + t('support_comparison_provenance', 'test_noop_does_not_upgrade_or_rewrite_raw_extensions', 'test_numeric_unresolved_discards_staged_cache_and_manual_staging', 'test_complete_applicable_and_no_pair_terminal_evidence') + t('optimize_support_zone', 'test_execute_owns_candidate_cache_and_global_search')),
 (producer + saved + c('application/project_results', 'serialize_result_item'), t('support_projected_spacing', 'test_mixed_result_model_and_raw_diagnostics_roundtrip_do_not_alias', 'test_real_v1_snapshots_audit_and_roundtrip_without_new_geometry', 'test_v1_same_and_different_regions_are_not_reaudited_as_v2') + t('support_comparison_provenance', 'test_hydration_serialization_and_deepclone_preserve_raw_without_aliases')),
 (saved + c('application/support_comparison', 'assess_common_units'), t('support_projected_spacing', 'test_marker_versions_and_unknown_raw_values_preserve_semantics', 'test_v2_audit_rejects_missing_duplicate_edge_fact_and_minimum_tie', 'test_v1_same_and_different_regions_are_not_reaudited_as_v2') + t('support_comparison_provenance', 'test_readonly_trial_never_upgrades_saved_marker', 'test_incomplete_or_contradictory_evidence_keeps_common_identity_and_verdict')),
 (c('application/support_comparison', 'export_support_provenance') + c('infrastructure/excel_result_export', 'export') + c('infrastructure/dxf_result_export', '_validate_support_sources'), t('support_projected_spacing', 'ProjectedPresentationAndExportTests') + t('support_comparison_provenance', 'ProvenanceExportTests') + t('excel_result_export', 'test_staged_validation_failure_does_not_replace_destination') + t('dxf_result_export', 'test_legal_results_do_not_create_warning_layer_or_style')),
 (builder + auto + assembly + pair, t('support_jack_configuration', 'test_ordinary_mixed_counts_and_targets_are_preserved', 'test_shared_configuration_equality_includes_multiplicity', 'test_unreachable_target_is_not_a_manual_builder_filter', 'test_complete_target_multiset_and_second_bucket') + t('support_plural_workflows', 'test_unreachable_automatic_target_stops_before_cache_and_generation', 'test_manual_target_mismatch_and_second_jack_only_edit') + t('support_projected_spacing', 'test_eight_current_producer_local_pools_and_cache_keys_are_unchanged') + t('support_shim_fixture_regression', 'test_y1a_actual_group_solves_local_targets_and_all_physical_projected_pairs')),
 (manual + c('application/support_comparison', 'format_local_targets') + pair, t('support_plural_workflows', 'test_save_reopen_material_excel_and_four_dxf_symbols', 'test_manual_target_mismatch_and_second_jack_only_edit', 'test_full_placement_and_issue_display') + t('support_projected_spacing', 'ProjectedPresentationAndExportTests')),
 (c('algorithms/support', 'get_jack_placements') + builder, t('support_jack_configuration', 'JackConfigurationContractTests', 'test_storage_requires_canonical_order', 'test_complete_target_multiset_and_second_bucket') + t('support_required_joints', 'test_fixed_slots_keep_position_side_and_blank_identity', 'test_actual_phase1_cache_key_includes_side_columns_partner_and_slot_equivalence', 'test_side_only_changes_are_stale_and_manual_invalid_still_stages') + t('support_plural_workflows', 'test_manual_target_mismatch_and_second_jack_only_edit')),
]

data = json.loads((OUT / 'scenario_coverage.json').read_text(encoding='utf-8'))
requirements = list(dict.fromkeys(key.split(' / ')[0] for key in data))
assert len(requirements) == len(families) == 28
for key in data:
    code, tests = families[requirements.index(key.split(' / ')[0])]
    data[key] = {
        'status': 'reviewed: implementation and requirement-family regression',
        'implementation': code,
        'test_evidence': tests,
        'coverage_note': 'Shared requirement-family evidence; see cited test bodies/subtests. Not a count of dedicated scenario tests.',
    }
(OUT / 'scenario_coverage.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(requirements)} requirements, {len(data)} scenarios mapped to concrete existing symbols.')
