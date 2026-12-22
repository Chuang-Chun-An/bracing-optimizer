# 設計：角撐辨識熱點改寫加速

## 閱讀導航

- **P0 現在必讀**：「改寫項目 W1–W4」、「結果相同的保證方式」。
- **P1 實作前閱讀**：「量測方式」、「風險」。
- **P2 需要時再讀**：「調查紀錄」。
- **可先跳過**：「不採用的做法」。

## 調查紀錄

量測環境：本機，`DXFReviewWorkflow.recognize`，啟用設計資料第二版。剖析腳本在 `tmp/y05_init_speedup_20261214/profile_init.py`，計時腳本在 `time_init.py`。

- 不加剖析器的實測：第三層 106.6 秒，第一層 45.9 秒。
- 加剖析器後約慢 3–4 倍，以下比例只能當相對參考。

第三層剖析（總計 435 秒）的主要累計時間：

| 區塊 | 累計秒數 | 說明 |
|---|---|---|
| `_stage_source_candidates` → `_tolerant_support_bundle_from_group` | 121 | 支撐線整理（產生 49 秒）＋稽核（66 秒） |
| 稽核中 `possible()` | 32 | 77,252 次呼叫，每次都重算代表線的 min／max |
| `_corner_brace_body_provenance_valid` | 87 | 證據重驗；屬「共用核對」，使用者決定不做 |
| `_canonical_finite_ownership` → `build_finite_source_graph` | 35 | 828,785 次交點查詢、1.7M 次 `point_on_segment` |
| `_immutable_scope_value` | 32 | 1,094 萬次遞迴；其中 `dataclasses.fields` 7 秒 |
| `_check_immutable.check` | 17 | 686 萬次遞迴 |
| CAD 圖塊展開 | 29 | 使用者決定不做 |
| 雙圍令 prepare | 17 | 約 4%，原 C3／C4 不做 |

## 改寫項目 W1–W4

### W1 稽核兩兩比對先算範圍

位置：`corner_brace_support_audit._audit_tolerant_support` 的 `possible(member, rep)`。

- 現況：每次呼叫都對代表線的 `exact_line` 求 min／max；`exact_line` 是每次重算 Fraction 的 property。
- 改寫：進入迴圈前，對每條 exact support 一次算好 `exact_line` 與「範圍 ± EPS」，`possible` 改查表。
- 判斷式不變（仍只用範圍框，不加入產生端的外積篩選），以維持稽核與產生端彼此獨立。

### W2 不可變值檢查查欄位表

位置：`corner_brace_visible_support._immutable_scope_value`。

- 純量判斷改用 `type(value) in` 預先建立的 frozenset。
- 允許的紀錄型別：
  - 依**確切型別**查一份模組層級的欄位名稱表，表在第一次遇到該型別時以 `fields()` 建立；
  - 子類別仍走原本的 `isinstance` ＋ `fields()` 路徑。
- 遞迴範圍、走訪順序與拋出的 TypeError 不變。

### W3 scope 不可變檢查調整判斷順序

位置：`corner_brace_scope._check_immutable`。

- `check()` 先判斷 `value is None` 或 `type(value) in (str, bool, int, float)`，直接返回，之後才做 `isinstance(tuple)`。
  - 這些確切型別都不是 tuple，也不是 `_CornerBraceOperationScope`，所以結果不變。
- `fields(record)` 改用與 W2 相同方式的欄位名稱表（同樣限確切型別，子類別走原路徑）。

### W4 端板來源圖的範圍框預篩

位置：`corner_brace_end_plate_geometry.build_finite_source_graph`。

- 新增具名常數 `_JUNCTION_PREFILTER_MARGIN_MM = 1.0`。它遠大於 `SOURCE_PRECISION_MM`（1e-6 mm）加上浮點誤差（座標約 1e6 mm 時誤差小於 1e-9 mm）。
- 兩兩求交點時：每條線的範圍框只算一次。兩框在 x 或 y 方向的間距大於 margin，就不呼叫 `query`，視為沒有交點。
  - 理由：`finite_junctions` 只回傳與兩線距離都 ≤ 精度的點。範圍框相距 > margin 時不可能有這種點。
- 節點切分時：`point_on_segment(node, line)` 只對位於該線範圍框 ± margin 內的節點測試。
  - 理由：`point_on_segment` 為真時，節點必在範圍框 ± 精度內。
- 迴圈順序、`split_points` 內容、`query` 回傳值的使用方式不變。memo 的依賴檢查與輸入檢查不變；只是少查不可能有結果的配對。

## 結果相同的保證方式

1. **差異測試**：新增 `tests/test_corner_brace_hot_path_equivalence.py`。
   - 在測試中保留 W1–W4 改寫前的參考寫法（逐字複製原函式）。
   - 以合成輸入比對改寫前後輸出完全相同。合成輸入包含：
     - 重疊、反向重複與包含關係；
     - 相距很遠的線；
     - 剛好在精度邊界與 margin 邊界的線；
     - 平行與垂直線；
     - 端點相接的線。
   - 加入竄改情境：欄位替換成 list、子類別含可變值。改寫後拋出的例外與稽核結果與改寫前相同。
   - 加入固定種子的隨機案例（數千組）。產生器刻意混合：
     - 重疊與相接；
     - 精度與 margin 邊界 ± 微小值；
     - 極遠、極短與大座標（約 1e6 mm）；
     - 整數與非整數座標。
     避免只驗證手寫時想到的情況。
2. **範例圖完整比對**：改寫前的 commit 建一個 worktree，與改寫後各自辨識 `assets/sample_dxf/` 全部 5 份範例圖，輸出：
   - 構件；
   - 角撐本體；
   - 連接；
   - 訊息；
   - 診斷；
   - 序列化 payload。

   兩邊必須逐項相同。
3. 既有角撐相關模組與全套測試維持通過；已知失敗清單不變。

## 量測方式（使用者選擇簡化對照）

- 改前、改後各跑 3 次。每次都在新程序中執行，兩版交替（A B A B A B）。
- 只計 `recognize` 牆鐘時間，取中位數。
- 全部 5 份範例圖都量。第四層的工作副本在本機有修改，只讀取，不 commit；改前改後都用同一份檔案。
- 通過條件：
  - Y05 第三層有加速；
  - 任何一份都不得比改寫前慢超過 5%。

## 防止過擬合

- 改寫只改算法，不得依圖名、圖塊名、構件數、座標範圍或特定範例圖的特徵分支。
- 唯一的新常數 `_JUNCTION_PREFILTER_MARGIN_MM` 由 `SOURCE_PRECISION_MM` 與浮點誤差推導，程式註解需寫明推導依據，不依量測調整。
- 熱點只由 Y05 剖析挑出，因此以「全部範例圖不得變慢」作為反向檢查。若某份變慢，回頭撤回或修正造成的那一項，不以其他圖的加速抵銷。
- 原始數據保留在 `tmp/y05_init_speedup_20261214/`，結論寫入 tasks.md 的驗收紀錄。

## 風險

- **W4 預篩過度排除**：margin 取 1 mm，比精度大約一百萬倍，並以邊界測試驗證。
- **W2／W3 欄位表與子類別**：只對確切型別使用欄位表，子類別走原路徑，以竄改測試驗證。
- **加速不如預期**：剖析加成會放大純 Python 小函式的比例，實際可能低於預估。依 proposal 的重新評估條件回報。

## 不採用的做法

- 同一次辨識內共用證據重驗結果（約占剖析 20%）：使用者決定不做。
- `_FiniteSupport.exact_line` 改成快取屬性：被竄改的物件可能因此使用過期值，與既有防竄改設計衝突。
- `_resolved_scope_style` 的 `ast.literal_eval` 改用全域快取：主規格限制 cache；收益約 1%。
- 把 W1 改用產生端的外積篩選：會讓稽核依賴產生端的推導，削弱兩者彼此獨立的設計。
