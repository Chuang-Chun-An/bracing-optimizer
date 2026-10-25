"""Finalize only after the full suite contains no new failing tests."""
import json
from pathlib import Path
import re

root=Path('tmp/enforce_same_elevation_connections')
full=json.loads((root/'full-regression-final.json').read_text(encoding='utf-8'))
baseline='WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic'
assert full['tests'] >= 2377, full
assert full['failures']==0 and full['unexpected_successes']==0, full
assert all(record['test'].endswith(baseline) and 'mappingproxy' in record['traceback']
           for record in full['error_details']), full
assert full['errors']==len(full['error_details']) <= 1, full

coverage=json.loads((root/'spec-coverage.json').read_text(encoding='utf-8'))
assert (coverage['active_requirement_count'],coverage['scenario_count'])==(24,79)
coverage['status']='verified: implementation and grouped scenario/test evidence reviewed; full-suite results recorded'
(root/'spec-coverage.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

tasks=Path('openspec/changes/enforce-same-elevation-connections/tasks.md')
text=tasks.read_text(encoding='utf-8')
for number in ('9.2','9.4'):
    text=text.replace(f'- [ ] {number} ',f'- [x] {number} ')
boxes=re.findall(r'^- \[([^]]*)\]',text,re.M)
assert len(boxes)==41 and all(box.strip().lower()=='x' for box in boxes)
tasks.write_text(text,encoding='utf-8')

path=root/'verification.json'
report=json.loads(path.read_text(encoding='utf-8'))
report['full_regression_final']=full
report['completed_tasks']=41
report['implementation_complete']=True
report['single_support']={
    'status':'Implemented and archived; full-project elevation gate integrated and tested',
    'archive':'openspec/changes/archive/2026-10-18-add-single-support-reoptimization',
    'paths':['main.py:_open_single_support_solver',
             'bracing_optimizer/application/single_support_input.py:SingleSupportInputBuilder.build',
             'bracing_optimizer/application/single_support_adoption.py:stage_single_support_adoption']}
report['predecessor']['entry_path']='main.py:_commit_engineering_row -> EngineeringInputEditing.prepare -> stage_result_changes; shared atomic effects/runtime contract retained'
report['apply_status']='complete: 41/41; strict validation and full suite completed; no archive or main-spec sync'
report['remaining_regression_issues']=([
    'One pre-existing DXF mappingproxy deepcopy error, reproduced before this change; no new test failures'
] if full['errors'] else [])
report['recovery_decision']['status']='A approved; artifacts, implementation and focused/full regression verified'
report['strict_validation']={'command':'openspec validate enforce-same-elevation-connections --strict',
                             'result':'passed before final task completion; rerun after completion for final CLI evidence'}
path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

review_path=root/'implementation-review.md'
review=review_path.read_text(encoding='utf-8')
review=review.replace('目前狀態：39/41；使用者已選 A，復原配對實作與 focused tests 完成，最後全套回歸執行中。下列對照不代表完整回歸已通過或可以封存。',
    '目前狀態：41/41；A 已實作並完成 focused／完整回歸與規格對照。本 change 無新增測試失敗；已知前置基線問題另列，不宣稱全套全綠。未封存、未同步主規格。' if full['errors'] else
    '目前狀態：41/41；A 已實作，focused／完整回歸與規格對照完成。未封存、未同步主規格。')
review=review.replace('目前 39/41 tasks，9.2、9.4 等待完整回歸及最終審查。','41/41 tasks，9.2、9.4 已執行完整回歸與最終審查。')
review=review.replace('- **未完成**：9.2／9.4 尚未勾選；最後全套回歸仍在執行，不能以格式驗證當作 apply 完成。',
    '- **任務完成**：9.2／9.4 已完成；沒有未決產品選擇或本 change 新增測試失敗。')
review=review.replace('- `openspec validate enforce-same-elevation-connections --strict` 已通過；最終行為驗證仍待完成，尚不適合封存。',
    '- `openspec validate enforce-same-elevation-connections --strict` 已通過；完成後再核對 CLI 顯示 41/41。保留已知基線問題，未執行 archive／主規格同步。')
review+='\n## 最後驗證結果\n\n'
review+=f"全套 {full['tests']} 項：{full['passed']} 通過、{full['skipped']} skip、{full['failures']} failure、{full['errors']} error，含 discovery 共 {full['seconds']:.3f} 秒。命令等價 README 的 `python -B -m unittest discover -s tests -v`，UTF-8 完整日誌及逐筆錯誤見 `full-regression-final.log`／`full-regression-final.json`。\n\n"
review+='| 維度 | 結果 |\n| --- | --- |\n| 完整性 | 41/41 tasks、24 requirements、79 scenarios |\n| 正確性 | 規則與分組測試對照完成，來源配對不恢復工程效果 |\n| 一致性 | 單一 change／同一階段，層次 ownership 與原交易契約維持，未調整 Solver 搜尋／評分 |\n\n'
review+='Critical：無本 change 未完成項目。Warning：前置 mappingproxy deepcopy 基線錯誤仍存在；另有 Y1A 實際雙高程資料未提供的驗證界線，維持誠實紀錄，不以合成案例冒充。\n' if full['errors'] else 'Critical：無。Y1A 實際雙高程資料未提供的驗證界線仍保留。\n'
review_path.write_text(review,encoding='utf-8')

decision_path=root/'recovery-design-review.md'
decision=decision_path.read_text(encoding='utf-8')
decision=decision.replace('使用者於 2026-10-19 選 A，已更新同一 change artifacts 並完成實作及 focused 驗證；完整回歸執行中。以下保留問題來源與選項，其他同高程、Column、材料及 Solver 搜尋政策均不在本問題內。',
    '使用者於 2026-10-19 選 A，已更新同一 change artifacts 並完成實作及驗證。以下保留問題來源與選項，其他同高程、Column、材料及 Solver 搜尋政策均不在本問題內。')
decision=decision.replace('使用者明確回覆 A；原始來源幾何備援已實作，來源配對與高程／工程效果分開，focused 驗證通過，完整回歸執行中。',
    '使用者明確回覆 A；原始來源幾何備援已實作，來源配對與高程／工程效果分開，focused 與完整回歸完成。')
decision_path.write_text(decision,encoding='utf-8')
print(json.dumps({key:full[key] for key in ('tests','passed','skipped','failures','errors','seconds')}))
