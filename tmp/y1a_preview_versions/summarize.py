import json
from pathlib import Path
import statistics

folder = Path(__file__).resolve().parent
old = json.loads((folder/'v3_paired.json').read_text(encoding='utf-8'))
current = json.loads((folder/'current_paired.json').read_text(encoding='utf-8'))
for key in ('source_sha256', 'canvas_size', 'tk_patchlevel', 'tk_scaling', 'roles', 'member_counts', 'bounds'):
    assert old[key] == current[key], key
assert len(old['rounds']) == 6 and len(current['rounds']) == 12
assert not old['callback_errors'] and not current['callback_errors']
base = old['summary']['normal']['median_ms']
normal = current['summary']['normal']['median_ms']
control = current['summary']['without-zone-annotations']['median_ms']
rows = []
for label, owner, variant in (('第三版首次發布（32ad37a）', old, 'normal'),
        ('目前版（已含上輪效能修正）', current, 'normal'),
        ('目前版，量測時暫停分區標註', current, 'without-zone-annotations')):
    summary = owner['summary'][variant]
    rows.append(f"| {label} | {summary['median_ms']:.1f} ms | {summary['p95_ms']:.1f} ms | {summary['median_ms']/base:.2f} 倍 | {summary['samples']} |")
round_rows = []
ratios = []
for i in range(1, 7):
    a = next(r for r in old['rounds'] if r['round'] == i)['median_ms']
    b = next(r for r in current['rounds'] if r['round'] == i and r['variant'] == 'normal')['median_ms']
    c = next(r for r in current['rounds'] if r['round'] == i and r['variant'] != 'normal')['median_ms']
    ratios.append(b/a)
    round_rows.append(f'| {i} | {a:.1f} | {b:.1f} | {c:.1f} | {b/a:.2f} |')
report = f'''# Y1A DXF 預覽：第三版首次發布與目前版的拖曳量測

日期：2026-11-10（Asia/Taipei）

## 結果

目前版每次拖曳重繪耗時中位數為第三版的 **{normal/base:.2f} 倍**，增加 **{(normal/base-1)*100:.1f}%**。以每組配對中位數比值再取中位數，結果為 **{statistics.median(ratios):.2f} 倍**。

| 版本／量測條件 | 重繪中位數 | P95 | 耗時／第三版 | 樣本數 |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

暫停分區標註後，目前版耗時減少 {(1-control/normal)*100:.1f}%，但仍為第三版的 {control/base:.2f} 倍。這個控制組表示標註佔部分額外成本；其餘差異尚未逐項定位，不能僅由此測試歸因到高程、可見性或其他單一功能。暫停標註僅是量測時替換繪製 callback，不是新增使用者選項。

## 第三版的依據與重現條件

- 首次第三版提交：`32ad37ac354685ba9f7791775a24669c31016229`，2026-10-07 23:03:16 +08:00，提交名稱「第三版_求解流程、DXF審查與專案狀態一致性強化」，`pyproject.toml` 為 3.0.0。
- 從 Git archive 在 `v3_32ad37a/` 隔離還原該版來源，未 checkout、切換或修改目前產品原始碼。
- 相同 Y1A 檔案：目前與第三版的 Git blob 均為 `28cf83690b48cd1a58ff43b439e775d85ec8204a`；本次輸入 SHA-256：`{old['source_sha256']}`。
- 同一 Python／Tk／套件環境重新執行兩版原始碼，不是回推當時電腦的歷史實測。Python：`{old['python'].splitlines()[0]}`；Tk {old['tk_patchlevel']}，scaling {old['tk_scaling']}；ezdxf 1.4.4、matplotlib 3.11.1。
- 固定畫布 1000 × 600 px、相同圖層角色與世界座標視野，bounds = `{old['bounds']}`；均顯示來源／輔助內容。不是讓兩版各自 fit 後採不同可見範圍。
- 辨識構件數一致：圍令 4、支撐 15、斜撐 16、托梁 20、中間柱 30、角撐 52。第三版及目前無標註控制組均為 1449 個 Canvas 圖元；目前正常組為 1545 個。
- 讀檔、辨識、開窗與首次繪製不計時。各輪先暖機，再用相同起點、每步 (8, 3) px、共 12 次中鍵拖曳，計時涵蓋事件處理、idle flush 與原生 Tk 繪製。每輪確認完整 scene rebuild 恰 12 次，無 callback error。
- 兩版都先準備好，交替測六輪；奇數輪先舊後新，偶數輪先新後舊。每次測量前將該預覽提到前方。現在版的正常／控制組亦交替順序。

## 每輪重繪中位數（ms）

| 輪次 | 第三版 | 目前正常 | 目前無分區標註 | 正常／第三版 |
|---|---:|---:|---:|---:|
{chr(10).join(round_rows)}

## 解讀限制與檔案

不同輪次仍有環境波動，以上是固定視野的重複量測結果，不是所有縮放比例、選取內容與機器的通用速度保證。不含來源辨識、開啟時間、滑鼠 hover 或縮放手勢。上一輪 0.89 秒採用另一預覽視野與當時負載，不能和本次跨版數據混算。

初步分開啟動版本的量測發現舊版前後中位數 317.4／197.8 ms 不一致，因此最終採用上述交替量測，初步結果未納入最終數值。

- 原始資料：[第三版](v3_paired.json)、[目前版](current_paired.json)、[執行紀錄](paired.log)。
- 重現：[alternate.py](alternate.py) 啟動兩個隔離 process，呼叫 [benchmark.py](benchmark.py)；使用既有測試 Tk runtime 的相對 `TCL_LIBRARY`／`TK_LIBRARY` 環境設定。
- 本次只產生量測腳本、舊版副本與報告，未進一步修改產品程式。
'''
(folder/'report.md').write_text(report, encoding='utf-8')
print(json.dumps(dict(v3_ms=base, current_ms=normal, current_control_ms=control,
    time_ratio=normal/base, added_time_pct=(normal/base-1)*100,
    paired_round_ratio=statistics.median(ratios), report=str(folder/'report.md')), ensure_ascii=False, indent=2))
