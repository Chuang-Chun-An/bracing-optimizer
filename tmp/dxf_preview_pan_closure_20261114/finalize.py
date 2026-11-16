"""Close authorized product tasks only after the current evidence gates pass."""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
OLD=ROOT/'tmp/dxf_preview_pan_closure_20261113'
CHANGE=ROOT/'openspec/changes/optimize-dxf-preview-pan'
fresh=json.loads((OUT/'final-foreground.json').read_text(encoding='utf-8'))
boundary=json.loads((OUT/'boundaries.json').read_text(encoding='utf-8'))
manual=json.loads((OLD/'manual-ux.json').read_text(encoding='utf-8'))
assert fresh['run']==429 and not fresh['errors'] and not fresh['skipped']
assert len(fresh['failures'])==1
assert 'test_diagnostic_code_inventory_has_one_explicit_description_source' in fresh['failures'][0][0]
assert boundary['run']==16 and not boundary['failures'] and not boundary['skipped']
assert len(boundary['errors'])==1 and 'U+FEFF' in boundary['errors'][0][1]
assert manual['accepted'] and manual['all_requested_scenarios_checked']
observations=[json.loads(line) for line in (OUT/'foreground-observations.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(observations)==32
for before,after in zip(observations[::2],observations[1::2]):
    assert (before['case'],before['state'],before['action'])==(after['case'],after['state'],after['action'])
    assert before['foreground']['hwnd'] and before['foreground']['hwnd']==after['foreground']['hwnd']
validation=json.loads((OUT/'strict-preclose.json').read_text(encoding='utf-8'))
assert validation['exit_code']==0

disposition={
    'date':'2026-11-14','status':'WARNING / historical intermittent assertion, not reproduced in latest full suite',
    'blocking_current_pan_delivery':False,'historical_root_cause':'unknown; not claimed fixed',
    'previous_failure_preserved':'tmp/dxf_preview_pan_closure_20261113/final.json',
    'latest_full_suite':'tmp/dxf_preview_pan_closure_20261114/final-foreground.json',
    'same_test_source_and_assertions':True,'current_full_case_passed':True,
    'observed_pairs_unchanged':16,'read_only_observation':True,
    'previous_isolated_results':'current and pre-pan each 3 independent passes',
    'reason':'Current full sequence passes all pan/layout focus assertions, manual current-version UX is accepted, and no reproducible product defect is established. Keep historical failure and unknown cause as a warning; never relabel the failed run as passed.',
    'revisit_if':'Reproducible foreground transfer or user-reported focus regression is found; do not add a new framework to close this change.'}
(OUT/'foreground-disposition.json').write_text(json.dumps(disposition,ensure_ascii=False,indent=2),encoding='utf-8')

p=CHANGE/'tasks.md'
s=p.read_text(encoding='utf-8')
for task in ('9.4','5.5'):
    assert f'- [ ] {task} ' in s
    s=s.replace(f'- [ ] {task} ',f'- [x] {task} ',1)
s=re.sub(r'2026-11-14 進度 \*\*45/47\*\*：[^\n]+',
'''2026-11-14 進度 **47/47 active checkboxes**：目前版本全部人工情境已接受，最新完整回歸通過 foreground 原 assertion，16 組前後觀測一致；舊失敗及未知原因保留 WARNING，不宣稱修復。3.5／9.4／5.5 完成，strict validation 與 implementation verification 見 verification-report 開頭。七項 Rejected／Deferred 研究仍未通過／未執行，不算完成產品，也不自動 archive。''',s,count=1)
p.write_text(s,encoding='utf-8')

final='''## 最終驗證結論（2026-11-14）

| 面向 | 結果 |
| --- | --- |
| Completeness | **47/47 active checkboxes**；6 requirements／21 scenarios 有實作、測試／量測或目前版本人工證據。11.2／11.3 rejected、14.1～14.5 deferred，以原編號非 checkbox 保留，沒有勾成完成產品 |
| Correctness | 目前 M1／cursor／M2 10%／8ms 保留；58 focused native 通過、Y1A 5 路徑／72 motions 正常 renderer 獨立等價通過；目前版本人工完整情境接受 |
| Final regression | 最新原 14 模組 **429 run、428 pass、1 既有診斷清冊 failure、0 error／skip**；pan／layout／focus 原 assertions 通過，沒有降 assertion、刪 test 或跳過新失敗 |
| Boundary | 最新 **16 run、15 pass、1 既有 tmp BOM error、0 skip**；沒有排除工作目錄掃描或改讀碼方式 |
| Coherence | 正式基線與 proposal／spec／D1～D7／tasks／兩份報告一致；工程數值未達保留 known limitation，D8～D10 rejected、D11 deferred、M3 未觸發 |
| Strict validation | 2026-11-14 指定 strict／no-interactive 命令 exit 0；最終文件更新後再次核對，結果見 strict-validation-result.json |

**本次 apply 產品工作已完成，可進入後續 archive 流程；本輪不執行 archive 或 sync。Implementation verification 無 CRITICAL，以下 WARNING 全部保留。**這不是全 repository 測試全綠，也不是 33／50 ms 效能達標。

### 目前版本人工接受

2026-11-14 使用者針對目前 M2＋8ms 回覆：**「已檢查全部情境，體驗可接受，未發現上述問題」**。涵蓋全圖持續、放大跨 prepared 區域、快速反向、大跳、release／立即第二次手勢、角色／高程篩選、selection 與至少一工具。確認持續與收尾停頓可接受，沒有漏圖／回跳／hit 錯位／操作破壞。[原始回覆與版本](../../../tmp/dxf_preview_pan_closure_20261113/manual-ux.json)；使用者回報不冒充代理觀察、錄影或數值達標。

### Foreground disposition：保留歷史警告，非未實作產品

11 月 13 日 `not-created/keyboard` 的全域 foreground HWND assertion 曾失敗；原始 failure、兩次程序異常與所有重跑紀錄完整保留。相同案例在目前／pre-pan 各三次獨立程序通過後，本輪再以**原 429-case 完整順序及原 assertions**核對，該案例與所有 layout／pan focus cases 通過；只增加唯讀 HWND／PID 歸屬紀錄，沒有等待、重新聚焦、修正狀態或攔截 assertion。

32 次讀取／16 組前後 HWND 相同，包含原 `not-created/keyboard`；觀測顯示桌面前景可以屬於測試程序以外，Tk 內部焦點與桌面全域前景不能混為一談。**這不能反推前次失敗原因，也沒有宣稱修復。**依目前完整回歸、獨立對照、未改 source 與實際 UX 證據，沒有成立可重現的 pan correctness defect；前次失敗列為歷史 intermittent foreground WARNING，不改記 pass、不增加通用焦點 framework。若後續重現或使用者回報操作搶焦點，須重新當 correctness 問題處理。[disposition](../../../tmp/dxf_preview_pan_closure_20261114/foreground-disposition.json)、[32 筆觀測](../../../tmp/dxf_preview_pan_closure_20261114/foreground-observations.jsonl)、[16 組對照](../../../tmp/dxf_preview_pan_closure_20261114/foreground-pairs.json)。

### WARNING／已知限制

- 診斷清冊仍多出 `WALER_CONTACT_GEOMETRY_POLICY`，與 apply 前既有失敗相同；未改 producer／清冊或工程規則。
- 全目錄 boundary 仍因既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 UTF-8 BOM/U+FEFF 失敗一例；沒有新架構違反的證據，未以排除／刪檔讓測試變綠。
- 33 ms median／50 ms p95／原始配對改善至少 75% **未達**。最新 benchmark 仍是 11 月 13 日三程序 sustained median **305.515／256.816／231.900 ms**，與舊同版 65～67 ms 不同；差異及歷史 ready +24% 原因未知。原始數字、首步／ready／release／資源全部保留，不用已接受 UX 改寫數據，也不把 Tk drain 稱為 FPS。
- 前兩次帶額外定時 thread dump 的程序曾 access violation；原 log 保留。取消診斷用定時 dump 後的原 suite 完成，不能因此宣稱根因已解決。舊 foreground failure 亦保留如上。

### 驗證證據與 scope

[最新完整回歸](../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.json)、[原 log](../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.log)、[最新 boundary](../../../tmp/dxf_preview_pan_closure_20261114/boundaries.json)、[58 focused](../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json)、[Y1A 72-step 等價](../../../tmp/dxf_preview_pan_closure_20261113/product-equality.json)、[三程序 benchmark](../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json)。重複 tests 不加總為獨立通過數。

[Implementation verification](../../../tmp/dxf_preview_pan_closure_20261114/implementation-verification.json) 逐條映射 6 requirements／21 scenarios，核對原 tests hashes、產品 hashes、manual reply、raw hashes、目前 checkboxes 及七個 research dispositions。Completeness／Correctness／Coherence 無新增產品 CRITICAL；WARNING 不抹除。正式資料測試採真實 Workflow／ProjectDataModel 與最小 Main owner，不冒充完整 Main 人工驗收。

本輪沒有 production／tests／build／package 變更；只記錄人工回覆、必要 foreground／boundary 回歸、disposition 與完成狀態。前輪 Architecture／Workflow 的已驗證 ownership／lifecycle 最小更新保留，Domain／Solver 未改。所有當前 product／test bytes 與前輪證據相同；沒有 C extension、依賴、backend、Git state mutation、sync 或 archive。

'''
p=CHANGE/'verification-report.md'
s=p.read_text(encoding='utf-8')
s=s.replace('# optimize-dxf-preview-pan：階段技術驗證','# optimize-dxf-preview-pan：實作驗證（完成，保留警告）',1)
s=s.replace('**P0 現在必讀**：「驗證結論」「未完成項目」。本輪只看開頭「本次產品收尾決策／本輪驗證」；D8～D11 歷史可先跳過。','**P0 現在必讀**：「最終驗證結論」「WARNING／已知限制」；後面的收尾中／D8～D11 歷史可先跳過。',1)
idx=s.index('## 本輪驗證（')
s=s[:idx]+final+'## 收尾中階段快照（最終驗證前，非目前判定）\n\n'+s[idx:]
p.write_text(s,encoding='utf-8')

p=CHANGE/'performance-report.md'
s=p.read_text(encoding='utf-8')
s=s.replace('# DXF pan：M1、游標與 M2 實測（尚未結案）','# DXF pan：M1、游標與 M2 實測（產品收尾完成；工程目標未達）',1)
s=s.replace('**測試**：[focused-native]', '**11 月 13 日測試快照（保留失敗，不代表最新結果）**：[focused-native]',1)
s=s.replace('其二是 `not-created/keyboard` 的 foreground HWND 由 66060 變 65926，', '其二是 `not-created/keyboard` 的 foreground HWND 由 66060 變 65926，',1)
s=s.replace('原因未證實，仍列未解 regression，不宣稱整套全綠。', '原因未證實；11 月 14 日 disposition 見下方，這次失敗不改記 pass。',1)
s=s.replace('現行 benchmark／分段證據及目前版本人工 UX 已完成；foreground 回歸仍在釐清，本次 apply 尚未完成，不自動 archive。',
'''現行 benchmark／分段證據與目前版本人工 UX 已完成。2026-11-14 最新完整回歸 429 run、428 pass、1 既有清冊 failure，foreground 原 assertions 通過；16 組唯讀前後觀測一致。前次 foreground 失敗根因仍未知、保留 WARNING，不宣稱修復；[最新結果](../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.json) 與 [disposition](../../../tmp/dxf_preview_pan_closure_20261114/foreground-disposition.json) 完整保留。本次 apply 已完成、工程數值未達、沒有全綠宣稱，未自動 archive。''',1)
p.write_text(s,encoding='utf-8')

p=CHANGE/'proposal.md'
s=p.read_text(encoding='utf-8').replace('## 快速摘要\n\n','''## 快速摘要

- **目前產品收尾（2026-11-14）**：M1＋cursor parent＋M2 每側 10%＋8ms 正式保留；目前版本全部人工情境接受，47/47 active tasks 完成。最新回歸通過 pan／layout 原 assertions，既有清冊／BOM 與歷史 foreground 警告保留；33／50／75% 工程目標未達。詳見 verification-report 最終結論，不自動 archive。

''',1)
p.write_text(s,encoding='utf-8')
p=CHANGE/'design.md'
s=p.read_text(encoding='utf-8').replace('2026-11-14 使用者已確認全部人工 UX 情境可接受，foreground regression disposition 仍待完成；',
    '2026-11-14 使用者已確認全部人工 UX 情境可接受；最新完整回歸通過 foreground 原 assertions，歷史失敗根因未知並保留 WARNING，47/47 active tasks 完成；',1)
p.write_text(s,encoding='utf-8')
print('Closed 9.4/5.5 after evidence gates; historical failures and deferred research preserved. No archive.')
