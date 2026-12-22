# Design

## 閱讀導航

- **現在必讀**：「方案摘要」「決策對照」，以及 D1～D3。
- **改第三項（排除與暫停重開）前閱讀**：D3、D4、「風險」。
- **需要時再讀**：「不採用的做法」；若內容摘要的試寫結果與原算法不同，回頭讀 D2 的「等價條件」。

## 方案摘要

```text
套用（排除／LISP／改高程）
  └─ build_problem_records
       └─ 每則「角撐接不上」說明 ──→ 共用同一次 evaluate_corner_brace_connections（D1）

開啟雙路視窗（每一步都比對設定基準）
  └─ evidence_signature ──→ 直接產生相同字串再取雜湊，不再反覆轉字串排序（D2）

排除／還原來源提交
  └─ plan_source_exclusion_change
       ├─ 暫存結果補做與重新辨識相同的整理（D3）
       └─ 整張重新辨識的成果標上 INITIAL_DESIGN_POLICY（D4）
            └─ 暫停重開：_valid_initial_world_result 依既有條件沿用
```

三項各自獨立，可以分開實作與驗證。名詞對照：
- **問題清單** = `build_problem_records()` 的輸出 `ProblemRecord`。
- **角撐連接檢查** = `waler_contact_adjustment.evaluate_corner_brace_connections()`。
- **設定基準** = `pair_settings_transaction.settings_baseline()`，內部呼叫 `waler_pair_permission_context.evidence_signature()`。
- **整理步驟** = `DXFReviewWorkflow._rebuild_derived_state()`。
- **成果版本標記** = `DXFImportResult.initial_design_geometry_policy`。

## 決策對照

| Decision | 內容 | 對應 spec | Task |
|---|---|---|---|
| D1 | 問題清單內共用一次角撐連接檢查 | 不改行為；受「顯示重算必須重用既有 helper」約束 | 1.1、1.2 |
| D2 | 內容摘要改為等價的快速算法 | 不改行為；受「證據重用須保留完整依賴及交易目前性」約束 | 2.1、2.2 |
| D3 | 排除／還原提交補做整理步驟 | 「排除後畫面必須反映同一份目前結果」新增段落與兩個 Scenario | 3.1、3.2 |
| D4 | 整張重新辨識的成果標上成果版本標記 | 「相同來源重開必須保留暫存成果」新增段落與三個 Scenario | 3.3、3.4 |

## 現況

- `build_problem_records()` 逐則訊息呼叫 `_project_problem_description()`。遇到 `CORNER_BRACE_CONNECTION_INVALID` 時，每則都呼叫一次 `evaluate_corner_brace_connections(result, tolerances)`，再找出 `evaluation.message == message` 的那一筆。Y29 一次排除套用約 33 次、LISP 補線約 32 次，剖析中占套用時間約一半（`tmp/speed-up-review-apply_20261222/prof_before.txt`）。
- `evidence_signature()` 先把整個值轉成巢狀 tuple（`_frozen`），對 Mapping 與 set 以 `repr` 排序，最後再對整體取 `repr` 與 SHA-256。Mapping 排序時對每個項目整串 `repr`，越深的子樹被轉字串越多次。開啟雙路視窗時，`double_support_settings_draft()` 與 `require_settings_baseline()` 共算 3 次設定基準，每次涵蓋整個 Workflow（約 430 萬個節點，`prof_pair.txt`）。
- `_adopt_source_exclusion_plan()` 直接採用 `plan_source_exclusion_change()` 的暫存結果，沒有經過 `_rebuild_derived_state()`。設計模式下構件的 `material_spec_source` 因此由 `design_zone` 變為空字串，訊息順序也與重新辨識不同（`resume_diff.txt`、`resume_diff2.txt`）。
- `initial_design_geometry_policy` 只在 `recognize()`（`review_workflow.py` 約 1776 行）設定。排除、還原、改高程都經 `_recognize_staged()` 產生新成果，沒有這個標記；暫停重開時 `_valid_initial_world_result()` 因此不沿用，整張重新辨識。

## Decisions

### D1：問題清單內共用一次角撐連接檢查

在 `build_problem_records()` 的一次呼叫內，第一次需要角撐連接說明時才呼叫 `evaluate_corner_brace_connections()`，結果交給後續每則訊息使用。沒有這類訊息時完全不檢查。

- 共用範圍只限同一次 `build_problem_records()` 呼叫、同一個 `result` 與 `tolerances`。不跨呼叫、不存入 Workflow、不寫入存檔。
- `_project_problem_description()` 保留原本的參數與單獨呼叫時的行為，只增加一個可選的已算結果參數；其他呼叫端不變。
- `evaluate_corner_brace_connections()` 不修改 `result`（docstring 已載明），所以同一份輸入共用結果與逐則重算相同。

其他投影（`project_strut_terminal_ambiguity` 等）在剖析中不顯著，不在本案處理。

### D2：內容摘要改為等價的快速算法

`evidence_signature()` 改為一次走訪就直接產生與 `repr(_frozen(value))` 逐字相同的字串，再取 SHA-256：

- 每個子樹只轉一次字串；Mapping 與 set 的排序鍵就是該項目已產生的字串，等於原本 `repr` 的結果。
- tuple 字串照 Python 規則組成，包括單一元素的 `(x,)`。
- dataclass 欄位清單（排除 `NOT_OPERATION_EVIDENCE`）依型別快取；快取的是欄位名稱，不是內容。
- 判斷順序與錯誤和 `_frozen` 相同：dataclass → Enum → Mapping → tuple／list → set → 非有限浮點數報錯 → 基本型別 → 其他型別報錯。

**等價條件**：對同一個值，新算法的雜湊必須與原算法相同。實作時保留原算法作為測試對照，涵蓋 Y29 各階段審查狀態、Y05 狀態與邊界型別（單一元素 tuple、空容器、Enum、bool、IntEnum、巢狀 Mapping、set、`NOT_OPERATION_EVIDENCE` 欄位、非有限浮點數）。

不改變呼叫次數，不以物件身分、revision 或舊摘要代替內容比對，符合 `dxf-double-waler-settings`「證據重用須保留完整依賴及交易目前性」。試寫版本在 Y29 最終狀態結果相同，時間 9.6 → 3.2 秒（`proto_sig.py`）。

### D3：排除／還原提交補做整理步驟

`plan_source_exclusion_change()` 取得 `_recognize_staged()` 的結果後，在私有的 Workflow 複本上執行與 `_recognize_current()` 提交時相同的 `_rebuild_derived_state()`，再用整理後的 `world_result`、`result`、`problem_records`、`review_items` 組成 `SourceExclusionPlan`。

- 整理在預覽（plan）階段完成，所以預覽看到的內容、提交後的內容、重開後的內容是同一份。
- 複本只用來計算，任何失敗都不改變 live Workflow，維持「來源排除提交必須原子且綁定 revision」。
- `_adopt_source_exclusion_plan()` 仍只做指派，不另加計算。
- 不新建第二套整理邏輯，直接呼叫既有 `_rebuild_derived_state()`。

### D4：整張重新辨識的成果標上成果版本標記

把 `initial_design_geometry_policy=INITIAL_DESIGN_POLICY` 的設定，從 `recognize()` 移到所有路徑共用的 `_recognize_staged_with_trace()` 結尾，且只在設計模式下設定，與現行 `recognize()` 的條件相同。

- 第一次辨識的結果不變：`recognize()` 原本就設定同一個值。
- 排除、還原、改高程的成果改為帶有標記，暫停重開時才可能沿用。其他沿用條件（角撐快取、接觸面政策、雙圍令狀態、來源指紋、圖層分類、排除清單、切割、確認等）完全不變。
- **只在結果等同重新辨識時才標記**：D3 完成前，排除路徑的結果與重新辨識不同，所以 D4 必須在 D3 之後實作。實作前以 Y29 各階段比對「沿用」與「重新辨識」的狀態、問題清單、訊息與材料標記；有任何差異就不標記該路徑並回報。

`INITIAL_DESIGN_POLICY` 的版本號不變：它代表初始設定的規則版本，本案沒有改這套規則。

## Architecture Alignment

- 沿用既有 Architecture。三項都在 `dxf_import/` 子系統內：D1 在 validation（診斷投影），D2 在 operation context helper，D3、D4 在 `review_workflow.py`（Application workflow）。
- 依賴方向不變，不新增模組。
- **Single source of truth**：問題清單仍由當次 `result` 產生，共用結果只活在一次呼叫內；排除後的正式結果與重開後的結果都來自 `_recognize_staged()` 加 `_rebuild_derived_state()`，不再有兩種版本。

## 相容性與存檔

- 存檔格式不變。`initial_design_geometry_policy` 是 `compare=False` 的執行期欄位，不寫入存檔。
- 舊版程式產生的暫存成果沒有標記，仍會重新辨識。
- 內容摘要只用於同一次操作內的比對，不保存；即使字串相同，也不影響存檔。

## 不採用的做法

- **在雙路視窗記住設定基準，第二、三次直接沿用**：規格明文禁止用物件身分或舊摘要代替內容比對。
- **以物件身分快取摘要**：同上；frozen dataclass 仍可能被 `object.__setattr__` 改動。
- **LISP 補線採用時不再完整重算**：那是確認預覽後沒有被改過的安全檢查，使用者確認保留。
- **只把成果版本標記加到排除結果，不修整理步驟**：會把材料標記為空的狀態沿用下去，使用者已決定一起修。
- **跨呼叫快取角撐連接檢查**：需要另外證明輸入完全相同，收益不大。

## 風險

- **D3 讓預覽變慢**：多做一次整理步驟（Y29 估計數秒），但 D1 節省的時間大得多；實作後量測。
- **D3 可能改變既有測試看到的排除結果**：材料來源與訊息順序會變成重新辨識的結果。若既有測試的斷言要改，屬 Level 2，需跨模型審查，且不得放寬檢查。
- **D4 可能讓不該沿用的成果被沿用**：以 Y29 各階段比對與既有暫停重開測試把關；沿用條件本身不改。
