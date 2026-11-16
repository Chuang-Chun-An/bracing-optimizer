"""Check closure evidence and record scenario coverage without altering tests."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
CHANGE = ROOT / 'openspec/changes/optimize-dxf-preview-pan'
MAPPING = {
    '一般連續拖動': ['test_fast_path_matches_normal_scene_and_all_three_nonempty_hits'],
    '高頻移動與最後位置': ['test_latest_input_and_release_win_without_replaying_old_callbacks'],
    '第一幀與跨界成本須納入驗收': ['product-summary.json'],
    '目前產品的人工拖曳收尾驗收': ['manual-ux.json'],
    '放開位置尚未被最後一次移動處理': ['test_release_before_timer_is_single_final_normalization'],
    '重複結束或無位移': ['test_repeated_release_before_full_keeps_the_first_release_target', 'test_no_motion_does_not_add_full_or_change_drafts'],
    '收尾與真實場景更新同時發生': ['test_each_scene_dirty_invalidates_pending_pan_without_losing_other_updates', 'test_queued_source_style_and_pan_use_latest_target'],
    '邊界仍有完整 coverage': ['test_inclusive_long_line_empty_and_unknown', 'test_crossing_line_and_empty_scene_do_not_depend_only_on_region_rectangle'],
    'Coverage 不足時受控完整重畫': ['test_coverage_crossing_rebuilds_before_move_and_rebases_without_jump'],
    'Recenter 前後收到更多輸入': ['test_coverage_crossing_rebuilds_before_move_and_rebases_without_jump', 'test_release_before_timer_is_single_final_normalization'],
    '大幅移動與長時間反覆拖動': ['test_reverse_motion_and_repeated_gestures_have_no_item_growth', 'test_repeated_gestures_release_old_prepared_collections'],
    '新位置可命中而舊位置不殘留': ['test_new_hit_positions_are_valid_and_old_positions_are_stale'],
    '場景集合不變時使用位移更新命中': ['test_fast_path_matches_normal_scene_and_all_three_nonempty_hits'],
    '被篩選內容與聚焦例外': ['test_filters_focus_and_pick_modes_remain_equivalent_during_pan', 'test_direct_visibility_never_exposes_preloaded_geometry'],
    '在既有工具模式中平移': ['test_filters_and_repair_tools_remain_equivalent_with_prepared_scene', 'test_hover_cleanup_preserves_pick_draft_and_later_escape'],
    '拖動中篩選或幾何改變': ['test_visibility_change_invalidates_old_motion_and_preserves_latest_target'],
    '縮放或 resize 中斷平移': ['test_resize_fit_and_replacement_discard_late_release'],
    '畫布外放開與失焦': ['test_real_bindings_coalesce_and_release_outside_canvas', 'test_internal_and_external_focus_have_different_cleanup'],
    '隱藏後再開與銷毀': ['test_iconify_preserves_latest_target_and_remaps_without_replay', 'test_destroy_with_pending_timer_and_focus_is_safe'],
    '正常拖動與中斷無正式資料副作用': ['test_real_review_project_and_dirty_remain_unchanged_without_workflow_or_ui_refresh'],
    '新 session 不復用舊快取': ['test_resume_uses_new_disposable_scene_and_ignores_old_work'],
}
spec = (CHANGE / 'specs/dxf-review-preview-pan/spec.md').read_text(encoding='utf-8')
scenarios = re.findall(r'^#### Scenario: (.+)$', spec, re.M)
assert set(scenarios) == set(MAPPING), set(scenarios) ^ set(MAPPING)
definitions = {}
for path in (ROOT / 'tests').glob('test_dxf_preview_pan*.py'):
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            definitions[node.name] = f'{path.relative_to(ROOT)}:{node.lineno}'
coverage = {}
for scenario in scenarios:
    coverage[scenario] = [definitions[item] if item.startswith('test_') else str(OUT.relative_to(ROOT)/item)
                          for item in MAPPING[scenario]]
before = json.loads((OUT/'before.json').read_text(encoding='utf-8'))
changed = [name for name, digest in before.items()
           if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest]
product_changed = [name for name in changed if name.startswith(('dxf_import', 'bracing_optimizer', 'tests', 'tools'))]
assert not product_changed, product_changed
tasks = (CHANGE/'tasks.md').read_text(encoding='utf-8')
unchecked = re.findall(r'^- \[ \] (.+)$', tasks, re.M)
checks = re.findall(r'^- \[([ xX])\] (.+)$', tasks, re.M)
critical = [f'Incomplete product task: {item}' for item in unchecked]
warnings = []
for name in ('focused-native', 'final', 'boundaries'):
    p = OUT/f'{name}.json'
    if not p.exists():
        critical.append(f'Missing suite result: {name}')
        continue
    data = json.loads(p.read_text(encoding='utf-8'))
    if data['skipped']:
        critical.append(f'Skipped required tests: {name}')
    for test, trace in data['failures'] + data['errors']:
        if 'test_diagnostic_code_inventory_has_one_explicit_description_source' in test:
            warnings.append(f'Existing diagnostic inventory failure: {test}')
        elif name == 'boundaries' and 'U+FEFF' in trace:
            warnings.append(f'Existing tmp BOM prevents one full-repository AST boundary scan: {test}')
        else:
            critical.append(f'Unresolved regression failure; not waived by isolated passes: {test}')
    print(name, 'run', data['run'], 'failures', len(data['failures']), 'errors', len(data['errors']), 'skipped', len(data['skipped']))
manual = OUT/'manual-ux.json'
if not manual.exists() or not json.loads(manual.read_text(encoding='utf-8')).get('accepted', False):
    critical.append('Current M2+8ms physical/manual UX acceptance remains pending')
product = OUT/'product-summary.json'
if not product.exists() or len(json.loads(product.read_text(encoding='utf-8'))['runs']) != 3:
    critical.append('Current product three-process benchmark incomplete')
result = {'requirements': len(re.findall(r'^### Requirement:', spec, re.M)),
          'scenarios': coverage, 'task_count': len(checks),
          'completed_tasks': sum(state.lower() == 'x' for state, _ in checks),
          'critical': critical, 'warnings': warnings, 'changed_existing_files': changed,
          'production_and_tests_unchanged': not product_changed,
          'note': 'A scenario mapping is source/test evidence, not a replacement for running tests or manual acceptance.'}
(OUT/'implementation-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({key: result[key] for key in ('requirements', 'task_count', 'completed_tasks', 'critical')}, ensure_ascii=False))
