import hashlib
import json
from pathlib import Path
import pstats
import statistics

folder = Path(__file__).resolve().parent
root = folder.parents[1]
read = lambda name: json.loads((folder/name).read_text(encoding='utf-8'))
current, old = read('current_phases.json'), read('v3_phases.json')
experiments, interactions = read('candidates.experiments.json'), read('interactions.experiments.json')
partial, setup = read('partial.experiments.json'), read('interactions.json')['setup']
# Recalculate the derived residual for the UI-only trace. Keep all measured
# wall/CPU values unchanged and subtract exclusive child times only once.
for row in partial['rows']:
    frame = row['frame']
    recorded = frame['phases']
    covered = sum(value['self_wall_ms'] for key,value in recorded.items()
                  if key != 'frame.other_event_dispatch_and_tk_paint')
    remaining = frame['wall_ms']-covered
    recorded['frame.other_event_dispatch_and_tk_paint'] = dict(wall_ms=remaining,self_wall_ms=remaining)
(folder/'partial.experiments.json').write_text(json.dumps(partial,indent=2),encoding='utf-8')
hashes = read('phase-source-hashes.json')
assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items())
assert experiments['formal_state_equal'] and interactions['formal_state_equal']
assert all(check['equal'] for check in experiments['visibility_checks'])
assert all(row['output_and_hits_equal'] for row in experiments['rounds'])
assert all(row['output_equal'] for row in interactions['paced'])
frames = lambda owner: [frame for row in owner['rounds'] if row['variant']=='normal' for frame in row['phases']]
now, before = frames(current), frames(old)
assert len(now)==48 and len(before)==48
average = lambda records,key: statistics.mean(record['phases'].get(key,{}).get('wall_ms',0) for record in records)
total = statistics.mean(frame['wall_ms'] for frame in now)
cpu = statistics.mean(frame['cpu_ms'] for frame in now)
labels = [
('滑鼠平移與排程請求',['navigation']),
('清除舊圖元與初始化',['scene.clear_and_initialize']),
('來源與可見性輸入準備',['scene.source_and_visibility_inputs']),
('全圖／focus 點集準備',['scene.geometry_and_focus_points']),
('界線、縮放與 viewport 計算',['scene.bounds_scale_and_viewport']),
('來源幾何建立',['scene.source_geometry']),
('來源文字建立',['scene.source_text']),
('工程構件與 ID 標籤建立',['scene.engineering_members']),
('候選／選取／工具圖層',['scene.candidates_selection_and_tools']),
('座標軸及資訊框',['scene.coordinate_axis']),
('來源角色／高程可見性套用',['scene.apply_source_visibility']),
('分區標註清理（目前已停用）',['scene.zone_annotations']),
('錯誤來源命中索引',['scene.error_hit_index']),
('圖層排序、統計與來源簽章',['scene.finalize']),
('其餘 Tk 事件、繪製及未包覆工作',['frame.other_event_dispatch_and_tk_paint'])]
table = []
for label,keys in labels:
    value = sum(average(now,key) for key in keys)
    old_value = sum(average(before,key) for key in keys)
    table.append(f'| {label} | {value:.2f} | {100*value/total:.1f}% | {old_value:.2f} |')
assert abs(sum(sum(average(now,key) for key in keys) for _,keys in labels)-total)<1e-6
operation_table = []
for operation,label in [('full_redraw','保持視野完整重繪'),('zoom_in','以畫布中心放大一次'),
        ('resize','原生視窗擴大 16×8 px'),('hover','移入另一構件'),('select_member','切換選取支撐')]:
    rows = [row for row in interactions['interactions'] if row['operation']==operation]
    operation_table.append(f"| {label} | {statistics.median(row['elapsed_ms'] for row in rows):.1f} | {len(rows)} | {sorted(set(row['full_scene_rebuilds'] for row in rows))} |")
experiment_table = []
for case,label in [('baseline','原流程'),('bulk_visibility','依角色批次套用來源可見性'),
        ('cached_projection','每幀共用投影參數'),('both','上述兩項合併'),('retained_pan_prototype','保留圖元並平移，放開後重建')]:
    result = experiments['summary'][case]
    experiment_table.append(f"| {label} | {result['median_ms']:.2f} | {result['mean_ms']:.2f} | {result['samples']} |")
pace_table = []
for case in ('baseline','retained'):
    for row in (r for r in interactions['paced'] if r['case']==case):
        release = f"{row['release_redraw_ms']:.2f}" if row['release_redraw_ms'] is not None else '—'
        pace_table.append(f"| {case} | {row['round']} | {row['first_ms']:.2f} | {row['steady_median_ms']:.2f} | {release} |")
local = {}
for name in ('hover','select_member'):
    rows = [row for row in partial['rows'] if row['operation']==name]
    means = {key:statistics.mean(row['frame']['phases'].get(key,{}).get('wall_ms',0) for row in rows)
             for key in {key for row in rows for key in row['frame']['phases'] if key.startswith('ui.')}}
    wall = statistics.mean(row['elapsed_ms'] for row in rows)
    dispatch = means.get('ui._on_canvas_motion',0)
    flush = means.get('ui.render_flush',0)
    local[name] = dict(total_ms=wall,on_motion_ms=dispatch,flush_ms=flush,
        panel_ms=means.get('ui._update_selected_member_panel',0),other_ms=wall-dispatch-flush)
stats = pstats.Stats(str(folder/'current_phases.pstats')).stats
assert not any('/algorithms/' in key[0].replace('\\','/') for key in stats)
native_counts = {key[2]:value[1]/3 for key,value in stats.items()
                 if '/tkinter/__init__.py' in key[0].replace('\\','/')
                 and key[2] in ('create_line','create_text','_create','itemconfigure','gettags')}
counts = partial['visibility_calls']
report = f'''# Y1A DXF 預覽分段量測與優化方案

日期：2026-11-10（Asia/Taipei）。本次只有隔離量測與原型，**未修改產品程式**。

## 先看結論

1. 拖曳每幀刪除並重新建立約 1449 個圖元，來源／工程幾何建立與 Tk 後續事件／繪製是最大成本。保留既有圖元平移的原型，在有間隔的測試中將後續更新降至約 11～14 ms；第一次移動及放開後完整重建仍有明顯停頓。
2. 最明確的跨版額外工作是逐圖元來源可見性：第三版每幀所有 `itemconfigure` 約 14 次，目前約 1127 次，另有約 1115 次 tags 查詢。批次原型可把「來源可見性這一段」的 1115 次設定＋1115 次查詢，改成 10 次設定＋0 次查詢，並保持本次比對輸出。
3. 切換選取另有面板瓶頸：每次約建立／銷毀 58 個 ttk 控制項；只讀單一高程卻進入整份高程副本、reconcile 與分區解析。應重用已採用的 snapshot 讀值，以及面板列控制項。
4. hover 的命中與高亮 Python 路徑約 10 ms，其餘延遲主要出現在返回 Tk 之後；只優化 nearest-member 搜尋不會處理本輪主要延遲。

## 本輪基準與重要更動

目前 `dxf_import/dialog.py` 在 2026-11-10 21:08 已將 `_rebuild_zone_annotation_layer()` 改為 dormant 清理，並移除初始 annotation fit。本輪尊重這個目前狀態；沒有重新啟用標註。正常與無標註控制組均為 1449 個圖元，上一輪含標註的 1545 個圖元／2.19 倍差距不能直接沿用。

固定同一 Y1A、1000×600 px、相同世界座標視野與圖層、同一 Python 3.12.6／Tk 8.6.13。第三版為 `32ad37a` 的隔離 Git archive 原始碼。現在與舊版交替四輪，每輪十二次中鍵拖曳；目前正常組與第三版各 48 幀。目前無標註控制組另有 48 幀。

本輪環境負載明顯高於前一輪。主要結果是本輪階段分布與反覆工作，不把不同輪的絕對毫秒混算成固定效能保證。主要表為**同一批 48 幀的平均值**，各列相加等於總時間；子階段不重複加總。計時在十餘個敘述群邊界，不在逐圖元迴圈內加 probe。另跑原始函式 cProfile，僅用於呼叫數與熱點佐證，其絕對秒數未用作主表。

## 拖曳每幀時間分解

| 階段 | 目前平均 ms | 目前比例 | 第三版同階段平均 ms |
|---|---:|---:|---:|
{chr(10).join(table)}
| **合計** | **{total:.2f}** | **100%** | **{statistics.mean(f['wall_ms'] for f in before):.2f}** |

目前這批每幀中位數 {current['summary']['normal']['median_ms']:.2f} ms，平均 process CPU 時間約 {cpu:.2f} ms。wall time 含執行中被排程出去的時間。最後一列是 `root.update()` 整體扣掉已包覆的場景階段，包含 Tk paint／事件派送／其他 UI callback／探針邊界等；**不能將該列全部稱作 GPU 顯示耗時**。

### 函式與呼叫數佐證

每幀原生 Canvas 呼叫：`{native_counts}`。另外每幀 `data_to_screen()` 約 2932 次、viewport `scale` 約 3004 次、`_preview_role_tag()` 約 8744 次。

本輪拖曳的三幀 cProfile 中，`build_elevation_projection()` 沒有被重建，表示預覽的高程投影快取已命中；不能把拖曳問題誤描述成每幀重算整份高程。Algorithms／Solver 呼叫為零。

最明確的跨版差異在 `_update_source_layer_visibility()`：目前平均約 {average(now,'scene.apply_source_visibility'):.2f} ms，第三版約 {average(before,'scene.apply_source_visibility'):.2f} ms；額外每幀逐項讀 tags、判定角色、高程與設定 state，有呼叫數佐證。兩版建立線／文字數相同，並不是目前版多辨識一批構件。

## 其他操作矩陣

本表另批量測，每種四次，列的是**中位數**，不是上一張分段平均表的子項，不應互相相減。

| 操作 | 整次中位數 ms | 次數 | 每次 full scene rebuild |
|---|---:|---:|---|
{chr(10).join(operation_table)}

### hover 的詳細路徑（另六次，平均）

- 整次 {local['hover']['total_ms']:.2f} ms。
- `_on_canvas_motion()`：{local['hover']['on_motion_ms']:.2f} ms，包含命中搜尋；局部 render flush：{local['hover']['flush_ms']:.2f} ms。
- 其餘返回 Tk 後的處理／繪製約 {local['hover']['other_ms']:.2f} ms。沒有整圖重建，單靠 full-scene 次數不能解釋這個延遲。
- 後續應隔離高亮改變造成的 native 重畫範圍，評估靜態背景快取與高亮圖層更新；這項尚未做輸出等價的效能原型，不能聲稱已有確定收益。

### 切換選取的詳細路徑（另六次，平均）

- 整次 {local['select_member']['total_ms']:.2f} ms。
- Render flush：{local['select_member']['flush_ms']:.2f} ms，其中 `_update_selected_member_panel()` 約 {local['select_member']['panel_ms']:.2f} ms。
- 其餘 Tk 事件／繪製及未包覆工作約 {local['select_member']['other_ms']:.2f} ms。
- cProfile 的兩次切換建立 116 個 ttk 控制項，並銷毀相同量級的控制項，約每次 58 個。`_update_engineering_data_panel()` 每次 `destroy()` 全部舊列後重建。
- `_engineering_data_rows()` 會透過 `review_workflow.elevation()` 呼叫 `_elevation_state()`：deepcopy 高程 state → reconcile 全部 subjects → `review_design_elevations()`。這是選取時的顯示讀取成本，與拖曳已命中的 Preview 高程快取是不同路徑。

## 隔離原型與驗證

同一 session、三輪正反順序，每種 24 次。下表保留中位數與平均，避免隱藏 outlier。負載波動很大，尤其批次可見性／投影參數方案的第三輪反而變慢；不能只取一輪或只用中位數承諾固定加速比例。

| 原型 | 中位數 ms | 平均 ms | 次數 |
|---|---:|---:|---:|
{chr(10).join(experiment_table)}

批次可見性與共用投影參數原型，在各輪首／末幀核對所有 Canvas 圖元種類、座標、tags、選項及構件／候選／錯誤來源命中線 hash，均相同。可見性另比對外框關閉、隱藏支撐角色、focus 例外及 exact elevation fallback 共五組，全部相同；正式 Review 序列化前後相同。

單獨量「來源可見性」的原生呼叫數：原流程 `{counts['original']}`；批次原型 `{counts['bulk']}`。這是在 `all` 高程模式、無 focus 的結果；非 all 模式暫走原流程，不宣稱這十次呼叫涵蓋任意高程篩選。

### 保留圖元平移：有實際事件間隔的補測

每次送出操作前間隔至少 16.7 ms，再計算 handler＋Tk flush 的處理時間；處理完才送下一次，因此不模擬事件堆積。每種三輪、每輪十二次。**這不是 DWM／螢幕實際呈現幀率測試**。

| 路徑 | 輪次 | 第一步 ms | 後十一個步驟中位數 ms | 放開後完整重建 ms |
|---|---:|---:|---:|---:|
{chr(10).join(pace_table)}

原型第一次移動仍慢，不能只報後續 11～14 ms。放開後仍需一次 1261～1482 ms 左右的完整重建。原型的最終圖元及命中資料與原流程相同，正式 Review 內容不變。這說明「把重建從每個 pan event 移走」對持續拖曳有很大潛力，不代表整個互動已達生產可用。

## 建議實作順序與邊界

### P1：拖曳使用保留圖元的快速路徑

- 穩定場景先保留原生 Canvas items；只改 viewport 並平移世界座標圖層，固定角落資訊框單獨處理。同步轉換構件／候選／錯誤來源的 screen hit records。
- 用有界 overscan buffer；原型為了有限案例直接畫全部來源，正式實作不能無界增加大型 DXF 的圖元數。超出 buffer、縮放、resize、角色／高程／focus 改變、來源或正式幾何／工具狀態改變時，沿原 scheduler 回到完整重建。
- 以目前 snapshot／revision、來源 fingerprint、座標系、scale、畫布大小及 display state 作 cache guard；不得跨 session 或復用舊場景。放開、失去 grab／focus、取消或視窗生命週期結束都要有明確收尾。
- 合併高頻事件，優先顯示最新位置；只在適當時機排一次最終重建。第一步停頓需另行量測、暖機與減少 native 重畫，不宣稱目前已解決。
- 驗收：正常連續拖曳不逐事件 FULL_SCENE；拖出緩衝區不遺漏構件；最後畫面、來源樣式、選取、命中、分區／高程篩選與原流程一致；不改正式 state。

### P2：完整重建中的來源可見性批次化

- 全高程模式可用 `(source_geometry || auxiliary_geometry) && preview_role_*` tag expression 批次設定；限定來源圖層，不能連工程構件一起隱藏。
- 保留 focus 例外。非 all 高程先 fallback，之後若要加速，需以來源 owner／高程索引明確分組。
- 這項工作量縮減已有等價原型；穩定的 wall-time 改善比例仍須在較穩定環境重測。

### P3：切換選取使用已有快照並重用面板列

- 從 `_sync_review_workflow_state()` 已採用的 `_review_snapshot.elevation_values` 讀目前構件的值，核對 revision／對映；不要每點一列就重新讀 `workflow.snapshot`，該 property 本身也會做 `_elevation_state()`。
- 當正式設定／來源／revision 改變才沿既有流程更新 snapshot；缺值、失配、legacy 與未採用草稿仍需沿原契約處理，不以快取繞過工程資格。
- 重用工程資訊列 widget，更新文字值；只有欄位結構／角色改變才重建，清除不再適用的舊列並保持有效焦點／捲動位置。
- 這兩點是由 call graph 與程式確認的建議，尚未量得完成實作後的加速數字。

### P4：後續視量測結果再處理

- 每幀投影參數共用已通過輸出等價，但本次 wall-time 改善不穩定，列為小型輔助優化。
- 界線／全圖點集資料準備只占少量時間，可依 snapshot 快取，不應先把它視為最大的瓶頸。
- hover 後續若仍卡，針對 native Canvas 重畫區域與背景／overlay 策略做獨立原型；選取面板效能則獨立驗證，以免把兩種問題混成同一個 cache。

## 開啟流程單次觀測（不同於每幀重繪）

本輪另一次測到的準備階段：`{ {key:round(value,2) for key,value in setup.items()} }`（ms）。這包含讀檔、辨識／初始設定、以 cached result 建立 Dialog 及第一次 UI restore／預覽 flush，僅單次觀察，不應拿來和跨版每幀時間比較，也不是對讀檔／辨識效能的完整回歸評估。

## 資料、重現與限制

- [分段計畫](phase-plan.md)、[原始目前版分段資料](current_phases.json)、[第三版分段資料](v3_phases.json)、[分段執行紀錄](phases.log)。
- [方案實驗](candidates.experiments.json)、[其他操作／paced pan](interactions.experiments.json)、[局部更新分段](partial.experiments.json)。
- [pan profiler](current_phases.profile.txt)、[hover profiler](hover.profile.txt)、[選取 profiler](select_member.profile.txt)。Profiler 絕對秒數有額外成本，不等於主要表的正常操作耗時。
- [計時插入器](phase_instrumentation.py)、[原型程式](experiments.py)、[其他操作測試](interactions.py)、[局部更新追蹤](partial_profile.py)、[benchmark](benchmark.py)、[交替執行器](alternate.py)。
- 原始產品檔案 SHA-256 記於 [phase-source-hashes.json](phase-source-hashes.json)，結束時再次核對相同；本次沒有修改產品原始碼，也未調整辨識／Solver／工程規則。
- 量測是固定 Y1A、固定視野、目前標註停用的狀態；大型來源、縮放後裁切、實際滑鼠事件堆積、HiDPI／不同顯示驅動與重新啟用標註仍需作驗收案例。原型的輸出比對不等同完整 GUI 視覺驗收或所有邊界測試通過。
'''
(folder/'phase-report.md').write_text(report,encoding='utf-8')
summary = dict(mean_frame_ms=total,mean_cpu_ms=cpu,local_operations=local,
    native_counts=native_counts,visibility_call_counts=counts,
    paced=interactions['paced'],source_hashes_unchanged=True,report=str(folder/'phase-report.md'))
(folder/'phase-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({key:value for key,value in summary.items() if key!='paced'},ensure_ascii=False,indent=2))
