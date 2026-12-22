# G4 runtime 來源索引窄範圍審查

## 閱讀導航

- **P0 現在必讀**：結論、最小摘要、18B0 實例。
- **P1 實作前閱讀**：[G1／G4／G5](../specs/dxf-corner-brace-body-group-selection/spec.md)、[Design D1／D4／D5](../design.md)。
- **P2 需要時再讀**：`corner_brace_body_selection.py`、`corner_brace_activation.py`、`corner_brace_body_disposition.py` 及既有 Stage B／E 證據。

## 結論

目前辨識計算沒有遺失 raw geometry、來源權限或 tolerant aliases。運算中的 unit plan 保存 `source_ids`、`raw_indices`、`principal_support_ids`；原 bundle 保存 raw 原序、leaf／Block lineage 與 aliases；full-root Ownership 仍使用全部來源。Importer 的原 DXF document 也未改動。

但 `corner_brace_activation._CornerBraceRecognitionOperation.__exit__` 會清除 `_roots`，Replay operation 亦清除 views。結果內每筆 disposition 只留下 opaque `unit_keys`／`selection_proof_kinds`，Body fragments 雖留下 `GEOMETRY:...`、物理線與 root handle，沒有留下該 GEOMETRY source 對原 raw／alias indices 的連接。`SourceGeometry` 保留原 underlay 點、圖層、entity type、root handle，並不保留 leaf handle、Block path 或這次分組的 membership 證明。

因此要重新查明「這筆停止候選為何屬於成功單位」時，現有 result／standalone projector 不能直接還原當次使用的來源對應，須重新抽取與重做投影。這是 **G4 runtime 可調查性的窄缺口**；不是正式工程結果錯誤，也不表示原始 DXF 遺失。人工保存 target 與既有 Importer raw 仍保持原責任。

G4 明定「系統 MUST 保存每個 Body 的原幾何、admission verdict、stop reasons、分組證明、完整度分數、winner／落選原因及原始來源索引」。D1 要求 unit evidence 包含有限來源、所有候選歸類及未歸屬來源；D5 指定「分組與排序 SSoT 是新處置證據」。目前 proof-kind 名稱與不可反解 hash 不能單獨取代這份可查索引。D5 同時規定 unit records 不序列化，因此補充應限於既有 result 的私有、惰性、不可授權 runtime 摘要。

## 最小摘要

建議由既有 plan／bundle 一次產生 frozen 摘要，同 root 的各筆 disposition 共用同一 immutable tuple／摘要物件；不保留 live unit、operation token、context、authority object 或完整 raw geometry。

1. **Root 級來源摘要**：`root_key`；`source_raw_indices: tuple[(original_geometry_source_id, tuple[raw_index, ...]), ...]`；`raw_source_refs: tuple[(raw_index, raw_id, source_handle, leaf_handle, instance_path), ...]`；`unassigned_source_ids`。Raw indices 必須包含 exact atoms 及 tolerant alias contributors，並維持原 bundle raw index 意義。
2. **Unit 級摘要**：直接複製既有 `unit_key`、`source_ids`、`raw_indices`、`principal_support_ids`、`proof_kind`。不重算分組、不保存新 owner；原 per-Body `unit_keys` 已可關聯這些摘要。
3. **每 Body**：`selected_source_ids` 保存左右兩個原 RailTrack 的 GEOMETRY source-ID tuples，並引用上述共享摘要。既有 `body_signature`、admission、scores、reasons、proposed winner 與 final disposition 均保持。

原 Body 已保存全部選定線、區間、方向及 binary64 幾何，無須在摘要再複製一份幾何。Leaf handle／Block path 僅供辨讀原 raw index；不新增來源身分、persistent alias 或 authority。原完整 DXF／source geometry 仍是原始資料來源，摘要只記「這次使用了哪個來源」。`project_candidates` 改 physical Body signature 時不應改掉 original GEOMETRY IDs。

Standalone projector 應輸出上述來源對應，才能在 operation 清除後查回同一份處置。可在輸出中按 root 共用摘要，不必讓每個 Body 重複 140 條 raw geometry；不需建立全域 SourceTable、persistence schema 或跨 operation registry。新摘要本身不得授權 diagnostic 豁免；現有 late success、完整 admission equality 與 unique-unit guards 繼續決定阻擋。

## 18B0 實際可查回範例

既有完整運算證據為 140 raw fragments、32 physical supports、單一 `single_principal_body_core` unit；principal IDs 為 `GEOMETRY:00000008` 與 `GEOMETRY:00000018`。Unit 的 source extent 是全部 32 GEOMETRY IDs，raw extent 是原序 0–139。

正式 winner 的兩側原 RailTracks 分別是 `[18,19,20]` 與 `[05,08,09]`（均為 `GEOMETRY:000000xx`）。它的六個 selected sources 對應下列 raw indices：

| Selected GEOMETRY source | 原 raw indices | 原 leaf handles |
|---|---|---|
| 00000005 | 90, 93 | 1879, 187C |
| 00000008 | 119, 120, 121, 122 | 1896, 1897, 1898, 1899 |
| 00000009 | 133, 134 | 18A4, 18A5 |
| 00000018 | 116, 117, 118, 123 | 1893, 1894, 1895, 189A |
| 00000019 | 136, 137 | 18A7, 18A8 |
| 00000020 | 91, 92 | 187A, 187B |

例如 raw 119 的原 ID 是 `18B0:119:0`，leaf 為 `1896`，Block path 是 `('18B0', '1896')`。摘要可直接回答「GEOMETRY:00000008 使用哪四筆原來源、屬於哪個已證明單位」，而不用猜配坐標、重新跑 tolerant equivalence，或把所有原 raw 塞進 Body。以上均讀自固定 Before／live Stage B 證據，沒有新增工程判斷。

## 現有驗證範圍與必要窄增量

Stage B tests 已驗證 unit 的 raw coverage、exact duplicates／covered fragments、未歸屬來源及 nested reflection／scale 原 lineage；Stage E tests 已驗證 operation 後原 stop payload 可查、late success、diagnostic blockers 與 persistence 排除。Stage F/G 的 capture 在 operation 仍存活時另保存完整 plan／bundle，故已有驗收 ledger 不需改寫。

上述測試尚未證明 operation 清除後 standalone result 可查回 GEOMETRY→raw alias→unit membership；這正是應補的 focused regression。最小新增測試應驗證清除後的 18B0 類型索引／同 root 摘要共享、exact／tolerant aliases、cross-unit 兩側歸類及 unassigned refs、原 Body／admission／diagnostic 不變，以及所有既有 serializer 不輸出新摘要。摘要不應參與新的 cache authority。

本次 review 未修改 production／tests。若接續補 runtime 索引，應清楚區分正在執行完整 suite 的舊 source snapshot，與窄增量新增的 focused／serializer 驗證；不得把尚未重跑的新 exact snapshot 宣稱完整 suite 已驗證。效能結論仍為 inconclusive。
