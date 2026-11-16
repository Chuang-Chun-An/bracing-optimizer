"""Publish closure evidence, retaining earlier measurements and failures."""
from pathlib import Path
import hashlib
import json
import statistics

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
CHANGE = ROOT/'openspec/changes/optimize-dxf-preview-pan'
data = json.loads((OUT/'product-summary.json').read_text(encoding='utf-8'))
assert len(data['runs']) == 3
old = json.loads((ROOT/'tmp/dxf_preview_pan_investigation/timer8-product-final/after-1.json').read_text(encoding='utf-8'))
for run in data['runs']:
    raw = json.loads((OUT/f"product-{run['run']}.json").read_text(encoding='utf-8'))
    assert raw['source_hashes'] == old['source_hashes']
    assert raw['tool_hashes'] == old['tool_hashes']
    assert raw['source_sha256'] == old['source_sha256']
    assert raw['canvas'] == old['canvas'] and raw['scaling'] == old['scaling']
    assert raw['formal_state_equal'] and not raw['callback_errors']

def values(group: str, key: str) -> str:
    return '／'.join(f"{next(p for p in run['paths'] if p['group']==group)[key]:.3f}" for run in data['runs'])

prefix = '../../../tmp/dxf_preview_pan_closure_20261113/'
equality_file = OUT/'product-equality.json'
equality = json.loads(equality_file.read_text(encoding='utf-8')) if equality_file.exists() else None
if equality:
    assert equality['formal_state_equal'] and not equality['callback_errors']
    assert sum(len(p['samples']) for p in equality['prepared_probe']) == 72
    assert all(p['verify_each'] for p in equality['prepared_probe'])
    equality_text = f'[現行產品獨立等價]({prefix}product-equality.json)：5 路徑／72 motions 逐步與停用 preparation 的正常 full renderer 比對 native 種類／座標／樣式／tags／順序及三類 hits，正式 serialization 相等、callback errors=[]。此診斷時間不列入 benchmark。'
else:
    equality_text = '目前版本 Y1A 的 72-step 正常 renderer 獨立等價仍在執行，不宣告通過。'

section = '''### 本輪證據狀態

2026-11-13 只驗證已採用 M1／cursor／M2 每側 10%／8ms，不執行任何新候選。三個獨立程序使用未改的 `--product-pan-probe --rounds 1`；每程序 sustained 首步外 20 次，另列一般跨界、dense、大跳各 3 次及 reverse 42 次（median/p95 去首步）。[執行入口](../../../tmp/dxf_preview_pan_closure_20261113/run_product.py)、[summary](../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json) 保存原始 command、raw SHA、source／工具 SHA；原始 [1](../../../tmp/dxf_preview_pan_closure_20261113/product-1.json)、[2](../../../tmp/dxf_preview_pan_closure_20261113/product-2.json)、[3](../../../tmp/dxf_preview_pan_closure_20261113/product-3.json) 不覆寫既有配對。

四份產品 source、五份工具 SHA、Y1A hash、Python 3.12.6 x64／Tcl-Tk 8.6.13、Windows build、Tk scaling 1.334646962233169、Canvas 1000×600、bounds、roles／elevation／selection／mode 與 11 月 11 日最後產品 raw 相同。**本輪結果明顯較慢，不能繼續以舊 65～67 ms 作為最新成績，也不能在缺乏同時段舊版對照下歸因為程式 regression 或某種系統原因。**讀檔／辨識與 cached Dialog 也變慢；只記錄差異，不擴張效能研究或新增架構。

單位 ms，三個程序依序列出；這是工具 input-to-applied／Tk drain，不是螢幕 FPS：

| 指標 | 程序 1／2／3 |
| --- | --- |
'''
for label, group, key in [
    ('Sustained median','sustained','median_ms'),('Sustained p95','sustained','p95_ms'),
    ('Sustained max','sustained','max_ms'),('全圖 press-to-first','sustained','first_step_ms'),
    ('全圖 press drain','sustained','press_drain_ms'),('全圖路徑 ready','sustained','ready_ms'),
    ('全圖 release','sustained','release_ms'),('一般 recenter median','recenter','median_ms'),
    ('Dense median','dense','median_ms'),('Large-jump median','large_jump','median_ms'),
    ('Reverse median','reverse','median_ms'),('Reverse p95','reverse','p95_ms')]:
    section += f'| {label} | {values(group,key)} |\n'
section += '\n首步包含工具刻意的約 16.7 ms producer 間隔。所有路徑的 first-step／ready／press／release、逐步 CPU／wall、max、memory 與 full 次數保留於 summary/raw；跨區 3 次小樣本不報 p95。\n\n'
section += '| 路徑 | 每程序 motion FULL／輸入數 | 三程序 max ms | peak native items |\n| --- | --- | --- | --- |\n'
for group in ('sustained','recenter','dense','large_jump','reverse'):
    rows = [next(p for p in run['paths'] if p['group']==group) for run in data['runs']]
    count = 21 if group=='sustained' else 42 if group=='reverse' else 3
    assert len({p['motion_full'] for p in rows}) == 1
    section += f"| {group} | {rows[0]['motion_full']}/{count} | {max(p['max_ms'] for p in rows):.3f} | {rows[0]['peak_items']} |\n"
section += '\n15 個路徑正式 serialization 相等、callback errors=[]、每次 release FULL=1；sustained motion FULL=0。prepared 範圍／圖元峰值與舊版相同，未回退 M2 或 8ms。三程序累積 process peak working set MiB：'+ '／'.join(f"{run['paths'][0]['memory']['peak_working_set']/1024**2:.3f}" for run in data['runs'])+'；這不是 prepared 私有配置量，不以跨日峰值相減證明 32 MiB guard。資源釋放與 budget／ratio／異常 fallback 由本輪 native fixtures 核對。\n\n'
section += '| 初始化 ms | 程序 1／2／3 |\n| --- | --- |\n'
for title,key in [('初次讀檔＋辨識（分列）','read_and_recognize_ms'),('Cached Dialog 至 ready','cached_dialog_to_ready_ms')]:
    section += f"| {title} | "+'／'.join(f"{run['setup'][key]:.3f}" for run in data['runs'])+' |\n'
section += '\n各 raw 的 `setup_trace` 保存 Dialog／widget、snapshot、restore／座標投影、正常 full 與 Tk drain 的 nested inclusive／exclusive 時間。只比較同一時間線，不相加 medians；本輪 motion 主量測沒有內部 flush timestamps，不拿舊 8ms 診斷的約 7～8 ms flush／49～55 ms 後段冒充目前分解。歷史 ready +24% 根因仍未知，未假裝修復。\n\n'+equality_text+'\n\n'
section += '''**測試**：[focused-native](../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json) 58/58、無 skip；[boundary](../../../tmp/dxf_preview_pan_closure_20261113/boundaries.json) 16 run、15 pass、1 既有 tmp UTF-8 BOM error；[final regression](../../../tmp/dxf_preview_pan_closure_20261113/final.json) 429 run、427 pass、2 failure、無 skip。其一為既有診斷代碼清冊；其二是 `not-created/keyboard` 的 foreground HWND 由 66060 變 65926，該案例的 selection／focus assertions 已通過。相同案例在目前版及保存的 pre-pan 子系統各 3 個獨立程序均通過（[對照](../../../tmp/dxf_preview_pan_closure_20261113/focus-comparison.json)）；原因未證實，仍列未解 regression，不宣稱整套全綠。

兩次啟用額外 60 秒定時 thread dump 的完整執行曾在不同既有案例異常終止，access violation 記錄保留於 [attempt1](../../../tmp/dxf_preview_pan_closure_20261113/final-attempt1-native-crash.log)／[attempt2](../../../tmp/dxf_preview_pan_closure_20261113/final-attempt2-native-crash.log)。第三次只移除診斷用定時 dump，fatal crash reporting、全部測試模組／順序／assertions 不變，429 cases 跑完；這不證明崩潰根因已解決。第一輪沙箱 Tcl 初始化失敗的 32 tests／3 類別 skipped 亦保留於 focused.log，不計為 GUI 通過。

**人工 UX**：M2＋8ms 目前版本的全圖／放大／跨界／反向／大跳／release／立即第二次手勢／角色及高程／selection／至少一工具，尚待實際使用者回覆。原生合成事件、圖元等價及先前 16ms 回饋均不能代替這項接受結果。新量測的較高延遲與 release 尾端須一起評估，不能僅因初始數值目標改列限制就宣告體驗可接受。

**Disposition**：33／50／75% 初始目標仍未達；已採用產品保留，D8／D9／D10 rejected、D11 deferred 且 technical feasibility／adoption 未成立、M3 未觸發。沒有新增 C extension、依賴、backend 或打包變更。現行 benchmark／分段證據完成不等於人工 UX 或未解 regression 已通過；本次 apply 尚未完成，不自動 archive。

'''
p=CHANGE/'performance-report.md'
text=p.read_text(encoding='utf-8')
start=text.index('### 本輪證據狀態')
end=text.index('## 歷史：M1 階段結論',start)
p.write_text(text[:start]+section+text[end:],encoding='utf-8')

# Recording and checking the new raw is complete; accepting first-step UX is not.
p=CHANGE/'tasks.md'
text=p.read_text(encoding='utf-8').replace('- [ ] 6.2 ','- [x] 6.2 ',1)
p.write_text(text,encoding='utf-8')

vsection='''## 本輪驗證（2026-11-13）

| 面向 | 結果 |
| --- | --- |
| Completeness | 44/47 active checkboxes；3.5／9.4／5.5 保持未完成。原 11.2／11.3 為 rejected 未通過，14.1～14.5 deferred 未執行，以原編號非 checkbox 保留，沒有算成完成產品 |
| Correctness | 6 requirements 有產品實作；20 個原有 scenarios 有測試／量測映射，新增目前產品人工 scenario 尚待回覆。58 focused 全通過、無 skip；Y1A 最新獨立正常 renderer 等價見下方 |
| Coherence | 正式產品 M1／cursor／M2 每側 10%／8ms 未回退；D8～D10 rejected、D11 deferred、M3 未觸發。未達工程目標保留，未加入新架構 |
| Regression | 429 run、427 pass、2 failure；boundary 16 run、15 pass、1 既有 error。不是全綠；原 assertions、fixtures、掃描範圍與失敗紀錄保留 |
| OpenSpec strict validation | 本輪文件更新後執行，結果寫入本節；格式合法不能取代人工／regression 驗收 |

**結論：目前尚不具備 apply 完成／archive 條件。**必要剩餘是目前 M2＋8ms 人工 UX／首步收尾接受，以及未解 foreground 回歸的 disposition；5.5 保持開啟。數值目標未達、D11 未執行或 M3 未觸發不是這個結論的理由。

### CRITICAL：保留的本次完成 gate

- **3.5、9.4**：最新三程序完整量測已完成，sustained median 305.515／256.816／231.900 ms，p95 365.984／300.499／369.544 ms；舊 65～67 ms 為 11 月 11 日相同產品的歷史配對，不能作為這輪實測成績。首步／ready／release 與初始化分列於 performance-report；實際接受結果尚未取得。
- **9.4、5.5**：完整回歸出現一次 `test_not_created_preview_matrix` foreground HWND assertion 失敗；目前版／pre-pan 各三輪獨立同案例通過，selection／focus 在原失敗中也通過，但仍不能由此證明原因或直接忽略新失敗。沒有確認 pan correctness regression，也尚未將此例標為已解決。
- **5.5**：需整合上述接受／disposition 後再宣告 implementation verification 完成；不把 incomplete checkbox 勾成已完成。

### 已完成與證據

- [Focused native](../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json)：58/58，無 skip；涵蓋三類非空 hits／新舊座標、filters／focus／工具、queued dirty／release／latest／no-extra-full、budget／mapping／ratio fallback、Pause-Resume／destroy／session、正式 serialization／dirty／草稿／清單／偏好、無 recognition／Solver、annotation dormant 與資源釋放。
- [全目錄 boundary](../../../tmp/dxf_preview_pan_closure_20261113/boundaries.json)：16 run、15 pass；唯一 error 為既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 BOM/U+FEFF，與前輪相同。未改讀碼、刪檔、排除掃描或降低 assertion。
- [Final regression](../../../tmp/dxf_preview_pan_closure_20261113/final.json)：完整原 14 模組／429 cases，無 skip。既有 `WALER_CONTACT_GEOMETRY_POLICY` 診斷清冊失敗保留；foreground 新失敗的完整 trace 與六次獨立比較保留，不能說 429 全過。原生 focused 與 final 重複 cases 不累加為獨立總數。
- '''+equality_text+'''
- [Current benchmark](../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json)：三獨立程序／15 路徑，所有正式資料相等、無 callback errors；motion FULL 0／0／1／1／7，release 每路徑 1，peak native 1449／485／200／485／485。source／工具 SHA、環境／場景核對及全部負面數字見 performance-report。
- **6.2** 完成現行時間線／分段證據核對與限制記錄；未回溯的歷史 ready 原因不冒充修復。**5.4** 在實作與本輪測試後，最小更新 Architecture 的 owner／純 Presentation helper 及 Workflow 的現行 pan／prepared／fallback／release／lifecycle；Domain／Solver 未改。查看 [docs scoped diff](../../../tmp/dxf_preview_pan_closure_20261113/docs-scoped.diff)。

### WARNING：限制與診斷執行紀錄

33／50／75% 未達及剩餘 native/event、歷史 ready +24%、首步／尾端波動維持 known limitation，不要求新架構。這輪明顯較慢的原因未知；不能只依四份 source SHA 相同就認定系統原因或認定 UX 可接受。Tk drain 不是實際 FPS。

兩次帶額外定時 thread dump 的完整程序曾 access violation；保留全部原 log。相同 suite／順序／assertions 取消定時 dump後跑完，不以此證明根因。首次受沙箱 Tcl 初始化影響而 skipped 的 native classes 不計驗收通過。未改 production／tests 來讓執行成功。

### Implementation verification 方法與 scope

依 `openspec-verify-change` 的 Completeness／Correctness／Coherence 逐條核對 proposal、6 requirements／21 scenarios、D1～D7 已採用方案、tasks 及兩份報告；[scenario 到 test／raw 的映射](../../../tmp/dxf_preview_pan_closure_20261113/implementation-verification.json) 另外列明 incomplete gate。Source mapping 不能代替執行或人工接受。主要產品路徑：`preview.py::RenderScheduler`、`preview_pan.py::PanGesture/PanCoverage/PreparedPanScene`、`dialog.py::_start_canvas_pan/_apply_preview_pan/_end_canvas_pan/_interrupt_preview_pan/_before_preview_render_request/_rebuild_preview_scene`。

本輪 production files／tests／既有 tools／build/package 設定均未改；本輪只調整六份 change 文件、兩份長期 docs，以及 tmp 的必要 runner／raw／log／驗證輸出。初始雜湊核對見 before.json／implementation-verification.json；工作樹原有其他大量差異不算本輪修改。D8～D11 歷史與負面 raw 均保留，沒有 C extension、產品新依賴、Git state mutation、sync 或 archive。

'''
p=CHANGE/'verification-report.md'
text=p.read_text(encoding='utf-8')
start=text.index('## 本輪驗證（')
end=text.index('## 2026-11-11 歷史階段快照',start)
p.write_text(text[:start]+vsection+text[end:],encoding='utf-8')
print('Updated current performance and verification; kept 3.5/9.4/5.5 pending. Task 6.2 complete.')
