# 重開審查時保留暫存成果與人工工程線

## 閱讀導航

- **P0 現在必讀（3 項）**：本檔「問題」「現況與目標」「In／Out Scope」。
- **P1 實作前閱讀**：`design.md` D1–D4；`specs/paused-dxf-review-source-relink/spec.md` 新增的 Requirement。
- **P2 需要時再讀**：調查證據 `tmp/review-resume-preservation_20261216/findings.md` A、B、D 節與 `probe_*.py`。
- **可以先跳過**：角撐辨識、雙圍令、Solver 相關 spec 都不受影響。findings.md 的 C、E 節屬另案。

名詞：
- **重開審查（Resume）**：在專案中暫停 DXF 審查，之後繼續。
- **暫存成果**：暫停時留在記憶體中的辨識結果。來源與設定都沒變時，重開可以直接沿用，不必重算。
- **檢查碼（guard）**：附在暫存成果上的摘要碼，記錄這份成果是在什麼設定下算出來的。重開時重算一次，相同才沿用。
- **CAD 人工工程線**：使用者在審查中直接指定構件的兩個端點。

## 問題

KNOWN_FAILING_TESTS §1.2 列出的重開審查失敗中，有三個是程式錯誤，不需要做產品決策：

1. **暫存成果總是被丟掉**：檢查碼在高程整理完成前就先算好；重開時又多算入了存檔時才加的來源別名。兩邊永遠對不上，含角撐的圖每次重開都要重新辨識，GUI 測試看到的畫面也沒有構件。
2. **圍令來源多一個不存在的代碼也被接受**：存檔的人工圍令工程線，來源若多了一個目前圖面沒有的圖元代碼（例如 `FFFF`），重開時照樣建立圍令，並把不存在的代碼記進來源。這違反「人工修改只能依完全相同的來源重播」的既有規則。
3. **手畫的 CAD 工程線重開後變回原位**：存檔時存的是原本自動辨識的線，不是使用者指定的端點，重開後構件退回舊位置。

## 現況與目標

| 情況 | 現況 | 目標 |
|---|---|---|
| 辨識完立刻暫停再重開，來源與設定都沒變 | 暫存成果被丟掉，全部重算 | 沿用暫存成果 |
| 暫停後高程、人工修改、排除或設計設定有變 | 暫存成果被丟掉 | 維持丟掉並重算（不放寬） |
| 人工圍令工程線的來源含不存在的代碼 | 照樣建立圍令 | 不建立，列為待確認 |
| 套用 CAD 人工工程線後存檔、重開 | 退回原線 | 維持使用者指定的端點 |
| 斜撐套用 CAD 線後被延伸接到圍令 | 存使用者的線（不存延伸後端點） | 不變 |

## In Scope

- 檢查碼改為從「存檔後重開會讀回的內容」計算，暫停端與重開端用同一套內容。
- 人工工程線重播前，確認存檔來源的每個代碼都存在於目前圖面。
- 擷取 CAD 人工工程線時，存使用者指定的端點。
- 修改 `test_dxf_waler_loose_line_integration.test_saved_manual_authority_replays_exact_single_source_only` 的輸入建構方式：改經存檔讀取程式（`source_exclusion` 的 row 解析）產生人工修改，不再直接建構只有舊欄位的物件。原因是舊欄位只存在於舊存檔，讀檔時已依 `paused-dxf-review-source-relink`「Canonical row必須嚴格驗證並正規化legacy Waler」轉成新欄位；目前程式中沒有任何路徑會產生「只有舊欄位」的物件。所有 assertion 維持不變。
- 修改 `test_dxf_waler_block_line_suppression.ExistingFirstFloorSourceRegressionTests.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` 的檢查（使用者 2026-12-16 同意）：
  - 原本要求「來源保護無法確認」時，結果與一般辨識完全相同；
  - 改為「角撐以外完全相同，角撐全部以具名的來源權限不完整呈現」。
  - 依據 `dxf-corner-brace-normalization-scope-proof`「Authority 未證明的影響範圍」（使用者 2026-12-11 決策）。真實存檔不會觸發這個狀態（findings.md E 補充）。
- 從 KNOWN_FAILING_TESTS §1.2 移除修好的測試。

## Out of Scope

- findings.md C：雙圍令配對遇到「不知道接哪支圍令的角撐」時被撤銷。使用者 2026-12-16 判定這條規則太嚴，但要修改 `dxf-double-waler-settings` 的既有規則，另開新案。
- findings.md E 的程式行為：維持 12-11 決策，不改程式，只改上述測試。
- 不改 Solver、DXF、範例圖、保存格式欄位；檢查碼本來就不寫入存檔。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `paused-dxf-review-source-relink`：新增一條 Requirement，明定相同來源重開時，暫存成果可沿用的條件，以及人工工程線重播的來源與端點規則。

## Impact

- `dxf_import/review_workflow.py`：檢查碼的計算內容與記錄時機。
- `dxf_import/source_engineering_line_repair.py`（或重播前的檢查）：來源代碼必須存在。
- `dxf_import/source_exclusion.py`：`capture_member_manual_override` 的 CAD 端點取法。
- 測試：3B 兩個 GUI 測試、loose-line、split lifecycle、block line suppression（人工工程線），以及新增的對應測試。
- 長期文件：預期不需更新 DOMAIN／SOLVER／ARCHITECTURE；`docs/KNOWN_FAILING_TESTS.md` 移除已修項目。
