# Design：清掉沒人用的程式，讓長期跳過的測試恢復執行

## 閱讀導航

- **現在必讀**：D1（Y29 圖來源）、D2（關閉的圖層）、D4（刪除判準）。
- **做到該項再讀**：D3（過時的測試）、D5（專案重播與另存比較）、附錄 A、附錄 B。

## 方案摘要

先恢復測試，再刪程式。測試只改「去哪裡讀圖」與已過時的檢查；程式只刪沒有正式呼叫者的部分。

## 決策對照

| 決策 | 影響的 task | 相關規格 |
|---|---|---|
| D1 單一圖檔來源 | 1.1、1.2 | `regression-test-baseline`「測試必須能在乾淨取出目錄執行」 |
| D2 只在記憶體打開圖層 | 1.3 | `dxf-corner-brace-normalization-scope-proof` R2 |
| D3 過時測試逐項舉證 | 2.1、2.2 | `regression-test-baseline`「更新測試預期值必須有證據且經使用者同意」 |
| D4 刪除判準 | 3.1～3.3 | 同上；`design-zone-preview-annotations` S4（保留標註核心） |
| D5 專案重播與另存比較 | 1.4、1.5 | `regression-test-baseline` |

## Architecture Alignment

沿用既有架構，不改 layer 責任或依賴方向。受影響的正式程式只在 `dxf_import/`，且只有刪除。沒有持久化格式變更；存檔讀取流程不經過被刪的程式。

## 決策

### D1 測試改讀已納入版本的 Y29 專案圖

`tests/sample_dxf_assets.py` 的 `Y29_DXF_PATH` 改指 `assets/project_cases/Y29車站第一層支撐/source/source.dxf`。這是唯一定義；`test_double_support.py` 自己組出的 `PROJECT_ROOT / "Y29_test.dxf"` 改用同一個常數。`SAMPLE_DXF_PATHS`（範例圖清單）不變。

證據：
- 該檔與刪除前的 `assets/sample_dxf/Y29_test.dxf` 在 git 中是同一個 blob `3ea32f3e`。
- 2026-12-21 以此檔試跑 43 個測試：35 通過、6 失敗、2 錯誤，共 269 秒。

這些測試都明確傳入圖層對照，不依檔名選預設，所以檔名改變沒有影響。圖檔已納入版本，因此同時移除這些測試的「檔案不存在就跳過」條件；圖檔日後若不見，測試會直接失敗，不再默默跳過。

不採用：把 `Y29_test.dxf` 加回 `assets/sample_dxf/`（違反使用者 2026-12-14 決定與 `release-package-assets`）；全部刪除（失去真實圖面檢查）。

### D2 角撐測試在記憶體中打開圖層

圖中「角撐」圖層為關閉（顏色值 −2）。規格要求看不見的來源不得採用，所以直接辨識得到 0 支、82 則 `visibility_unresolved`。

`Y29CornerBraceDuplicateWalerRegressionTests` 讀檔後，在記憶體中對該圖層呼叫 `on()` 再辨識，不寫回檔案。試驗結果：52 支角撐、82 筆本體、52 筆關係。原圖（圖層關閉）得到 0 支的行為另加一個測試，把現行規則固定下來。

### D3 內容過時的測試

每項修改前先記錄：最早失敗的提交、行為改變來源、符合哪條規格。修改既有 assertion 屬 Level 2，交 Codex 審查。

**角撐（4 個）**：圖層打開後，`4C` 的結果是 `CORNER_BRACE_BODY_UNRESOLVED`，原因 `multiple_finite_relationships`。舊測試期待 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED` 與兩個可選的修補候選。
- `test_both_active_walers_preserve_body_diagnostics_without_connection`：改為檢查目前的訊息代碼、原因與「不建立連接」，其餘檢查保留。
- `test_relationship_selection_apply_uses_only_selected_waler_identity`：試跑時顯示通過，但候選清單是空的，迴圈沒有執行，屬於空轉。
- `test_relationship_selection_replays_only_the_saved_body_and_relationship`、`test_relationship_selection_rejects_tampered_preview_atomically`：候選清單為空而出錯。

後三個檢查的是「人工選擇後只套用選到的那支」「保存後重播不變」「預覽被竄改就整筆拒絕」。這些要求仍有效，先在 `test_dxf_corner_brace_repair.py` 找仍執行的等價測試；有等價才刪除，否則改用能產生候選的合成圖保留。若追查發現 `4C` 本來就該提供候選，屬程式問題，停止並回報。

**y29 第一層 W7（2 個）**：`d460ce38`（2026-12-10）更新圖檔後，W7 的 `16AA71`、`16AA72`、`16AA73`、`19C33A` 不存在。W3、W4、W6 的檢查照舊；W7 的檢查改用舊圖那四條線的座標做成合成資料，保留 0.008952 mm 與 1.5 mm 缺口、以及 1.491 mm 間距變化被拒絕的檢查。規格寫的是「等價 geometry」，所以不需改規格。

### D4 刪除判準

必須同時成立才刪：
1. `dxf_import/`、`bracing_optimizer/`、`main.py`、`tools/`、打包設定都沒有引用，字串與動態引用也沒有；
2. 不是套件公開介面，也沒有規格要求保留；
3. 用到它的測試，每一個都已改接正式函式，或已指出仍執行的等價測試。

薄包裝的測試改接正式函式時，輸入與預期值不變。刪除前後各取四份範例圖（y29 第一層、Y05 第一層、Y05 第三層、Y1A）的辨識快照，必須完全相同。

### D5 專案重播與另存比較

`test_dxf_source_exclusion_fixture_regression.py` 的 `PROJECT_CASES` 改指 `assets/project_cases`。試跑：兩個 Y29 測試通過（各 52、60 秒），一個 Y05 測試通過，`test_s14_exclusion_replays_stable_references_and_same_target_entities` 尚未試跑，`test_paired_joist_exclusion_matches_full_validation_oracle` 用了 795 秒 CPU 仍未結束，已中止。最後這個加上寫明原因的 skip，記入清單，列為待查。它目前在正式驗證中本來就跳過，所以沒有降低保護。

`test_compare_source_saveas_dimension_block_and_full_export` 需要的 `source_配置標註.dxf` 從未納入版本。拿掉第五份「完整匯出」的比較，前四份照舊。試跑結果符合原本的檢查：原圖 0 個問題，其餘三份各 12 個且相同，錯誤代碼都是 202。這會少一項比較，但該測試目前完全沒有執行；完整匯出的正確性由現有匯出測試負責，實作時須指出是哪些測試，指不出來就保留原測試。

## 風險

| 風險 | 對策 |
|---|---|
| 發行包的 Y29 專案日後更換圖檔 | 測試會直接失敗並指出原因；在 `sample_dxf_assets.py` 註明兩者共用 |
| 全套驗證變久 | 43 個測試循序約 4.5 分鐘、重播約 2 分鐘以上，平行執行會攤開；驗收時記錄實際時間 |
| 誤刪仍有用的程式 | D4 三項判準、快照比對、Codex 只讀審查 |

相容性：不影響舊存檔。復原方式：還原提交。

## 附錄 A：28 個候選的處理

**刪除（14 個）**

| 名稱（`dxf_import/`） | 用到的測試 | 測試處理 |
|---|---|---|
| `recognition._CornerBraceRailHypothesis` | 無 | — |
| `recognition._corner_brace_rail_separation` | 無 | — |
| `waler_identity.waler_root_identity` | 無 | — |
| `recognition.rectangle_centerline` | 1 | 改接 `outline_centerline` |
| `joist_recognition.column_midpoint_is_eligible` | 1 | 改接 `joist_column_midpoint_is_eligible` |
| `brace_waler_connection.elevation_blocked_brace_endpoints` | 1 處 | 改用 `brace_endpoint_blockers` 檢查同一件事 |
| `waler_loose_line_recognition.eligible_loose_line_pairs` | 2 | 改接 `measure_loose_line_pair` |
| `waler_loose_line_recognition.matching_outcomes_are_equivalent` | 1 | 直接比較 `NormalizedMatchingOutcome` |
| `candidate_points.select_engineering_line` | 3 | 改用正式的 `add_cad_candidate_points` 與 `apply_candidate_point_selection` |
| `models.parse_coordinate_origin` | 1 | 刪除；目前沒有輸入原點文字的畫面 |
| `validation.build_validation_overview`（含 `models.ValidationOverviewItem`） | 2 | 拿掉摘要清單的檢查，同測試內其他檢查保留 |
| `material_recognition.restore_manual_material_specs_from_debug` | 4 | 改測正式的人工決定保存／重播 |
| `waler_contact_adjustment.restore_waler_contact_review_from_debug` | 1 | 同上 |
| `recognition._finalize_contextual_strut_waler_spans` | 2 | 改測正式的 `_apply_terminal_resolutions`；診斷代碼仍由它產生，不需移除 |

另刪除 `recognition.py` 中 `_CornerBraceBodyProvenanceView.raw_sources`、`_corner_brace_body_provenance_view(_raw_sources=...)` 與 `_corner_brace_body_provenance_valid` 的對應判斷。兩處正式呼叫都沒有傳入，預設值為空；刪除後的條件等同空值時的現行條件。

**保留（14 個）**

| 名稱 | 理由 |
|---|---|
| `__init__.__getattr__`、`__init__.__dir__` | Python 自動呼叫，掃描誤判 |
| `importer.import_dxf`、`importer.read_dxf_layers` | 套件公開介面，`dxf-import-package-boundary` 有規定 |
| `validation.assert_problem_code_catalog_complete` | 檢查問題代碼清單完整性的防呆 |
| `corner_brace_body_disposition.project_corner_brace_body_dispositions` | 明定的調查用匯出 |
| `recognition._corner_brace_finite_core_from_group`、`recognition._corner_brace_visible_support_from_group` | 多個角撐核心測試的入口 |
| `waler_source_repair.build_waler_source_target` | 建立正式流程所收的資料型別，5 個流程測試依賴 |
| `zone_annotation_rendering` 的 5 個函式 | 規格要求暫停顯示但保留核心 |

## 附錄 B：54 個跳過的測試

| 組別 | 數量 | 處理 | 試跑 |
|---|---:|---|---|
| Y29 圖，內容不變 | 34 | 只改圖檔來源 | 全部通過 |
| Y29 角撐，只需打開圖層 | 3 | D2 | 全部通過 |
| Y29 角撐，內容過時 | 4 | D3 | 1 失敗、2 錯誤、1 空轉 |
| y29 第一層 W7 | 2 | D3 | 2 失敗（圖上已無 W7 四條線） |
| 專案重播 | 4 | D5 | 3 通過、1 待試 |
| 專案重播（太慢） | 1 | 維持跳過 | 超過 13 分鐘，已中止 |
| 另存 DXF 比較 | 1 | D5 | 前四份符合 |
| `FullCanonicalDiagnosticOracleTests` | 5 | 刪除；由同檔的 `CurrentY05ThirdFloorDiagnosticBaselineTests` 取代 | — |

34 個的分布：圍令接觸面 16、雙支撐 9、圖塊辨識 2、輸入 2、審查流程 2、托梁 1、來源排除 1、圍令拓撲 1。

刪除 5 個停用測試時，`tests/corner_brace_diagnostic_oracle.py` 只移除不再有人用的部分；`_pair_registry`、`_candidate_measurement_inputs`、`_refine_canonical_views`、`_oracle_candidate_dispatch` 仍有其他測試使用，須保留。
