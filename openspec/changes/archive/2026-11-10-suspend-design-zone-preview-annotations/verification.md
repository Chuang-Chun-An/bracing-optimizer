# 實作驗證紀錄（2026-11-10）

## 閱讀導航

- **P0 現在必讀（3 項）**：「驗證摘要」「未完成與已知問題」「規格對照」。
- **P1 實作前閱讀／核對驗收依據**：[tasks.md](tasks.md) 4.2；[design.md](design.md) D4；[delta spec](specs/design-zone-preview-annotations/spec.md) S1 的同名來源文字情境。
- **P2 需要時再讀／可先跳過**：「測試證據」「畫面證據」的完整 logs 與截圖；保留核心的算法細節不需重讀。

## 驗證摘要

| 面向 | 結果 |
| --- | --- |
| 完整性 | 13／13 項任務完成；同名來源文字原生目視補驗已通過 |
| 正確性 | S1～S4 的程式與整合測試已落實；Review、Main embedded／popout、PNG／JPEG 已檢視 |
| 一致性 | D1～D4 的入口停用、原內容 fit、核心保留與獨立測試策略符合設計 |
| OpenSpec 格式 | `openspec validate suspend-design-zone-preview-annotations --strict` 通過 |
| 整體判定 | 程式套用與功能驗收完成；既有 repository boundary 錯誤仍保留，不能宣稱整個 repository 測試全綠；封存核對詳見末節 |

## 規格對照

| Requirement | 實作與證據 |
| --- | --- |
| S1 所有入口停用 | `main.py::_render_preview_surface()` 不再呼叫 projection／installer；DXF 標註刷新僅清理。Main／Review 測試以核心 mock 拋錯保護且檢查實際零標註。PNG／JPEG 與 recovery export-only 已實際寫出。舊模式不需轉換。 |
| S2 無專用留白 | Main 移除標註 facts 加點與額外 fit；DXF 移除標註專用 fit。正常內容 bounds、長短區名、反覆全圖、preserve-view 及原生 scene fit 一次的測試通過。一般 padding 與 aspect 造成的正常空白保留。 |
| S3 生命週期 | Main 在清 axes 前 dispose／remove 舊 zone artist 並清引用；DXF 清專用 layer 與 facts／blocks／layouts。重繪、改派、來源變更、篩選、zoom、重開、popout／恢復及 Pause／Resume 測試通過。 |
| S4 正式狀態 | 純顯示與匯出使用 state snapshot 保護；v2／既有分區保存往返、命中、選取、結果與 surface 生命周期測試通過。沒有新增 schema、偏好、開關或工程／Solver 修改。 |

同名構件標籤的 Main renderer 測試與同名來源文字的 Canvas 專用 layer 清理測試通過；原生來源文字目視案例亦已完成，確認既有來源文字仍可見而分區專用圖層為空。

## 測試證據

- 最近測試：三個標註模組共 42 項通過，見 [focused.log](../../../../tmp/suspend-zone-annotations/focused.log)。PowerShell 原生 stderr 重導向使該次 shell 回報非零，但 unittest log 明確為 `OK`；後續使用直接檔案 runner 取得正式 exit code。
- 原生 GUI：`tests.test_member_design_preview_gui` 共 3 項通過，無 skip，含 Y1A、設定更新、Pause／Resume 及單次幾何 fit，見 [native.log](../../../../tmp/suspend-zone-annotations/native.log)。沙箱不能初始化 Tcl，原生測試改於主機環境執行；未修改 Python／Tcl 安裝或專案 runtime 設定。
- 最終回歸：`.venv/Scripts/python.exe tmp/suspend-zone-annotations/run_regression.py` 執行 12 個指定模組共 176 項，175 通過、1 error、無 skip，約 478.7 秒，見 [summary](../../../../tmp/suspend-zone-annotations/regression-summary.json) 與 [log](../../../../tmp/suspend-zone-annotations/regression.log)。包含全部三類 boundary tests；錯誤詳見下一節。
- 補充：v2 `tests.test_member_design_roundtrip` 與更新後 `tests.test_dxf_design_zone_annotations` 共 14 項通過，見 [supplement.log](../../../../tmp/suspend-zone-annotations/supplement.log)。上述測試集合有重複，不相加宣稱 unique test 數。
- 原生 viewport 比較曾出現約 `10^-12 mm` 浮點差異；新增的比較改為 `assertAlmostEqual(..., places=8)` 後通過，沒有調降既有工程限制或無關 assertions。
- 續作僅修正一次性驗收腳本的 resize／fit 順序，沒有修改產品程式。再次執行 `.venv/Scripts/python.exe -m unittest tests.test_dxf_design_zone_annotations -q`，6 項通過；未重跑沒有新變動的完整回歸集合。

## 畫面證據

以 repository 的 Y1A 實案建立一次性 Review／Project 記憶體資料，沒有保存正式 Project。數量為 4 支圍令、15 支支撐、16 支斜撐；相關角撐、托梁、中間柱仍依既有流程繪製。

| 畫面 | 證據與觀察 |
| --- | --- |
| Review | [review-window.png](../../../../tmp/suspend-zone-annotations/review-window.png)：原先上方大斜線與左右重複區名消失；原始尺寸、TYPE 文字、構件與編號仍在。 |
| Main embedded | [main-embedded-window.png](../../../../tmp/suspend-zone-annotations/main-embedded-window.png)：構件、編號及圖例保留，沒有分區標註。 |
| Main popout | [main-popout-window.png](../../../../tmp/suspend-zone-annotations/main-popout-window.png)：實際操作切換後畫面維持無標註；正常視野轉移／aspect 空白保留。 |
| PNG／JPEG | [y1a.png](../../../../tmp/suspend-zone-annotations/y1a.png)、[y1a.jpg](../../../../tmp/suspend-zone-annotations/y1a.jpg)：1320×864，均已目視確認無分區標註。 |
| 成果範例 | [results-sample.png](../../../../tmp/suspend-zone-annotations/results-sample.png)：既有人工 fixture 的材料排列、長度與接點標示仍正常，不宣稱為 Y1A 實際求解成果。 |
| 同名來源文字 | [same-name-source-window.png](../../../../tmp/suspend-zone-annotations/same-name-source-window.png)：原生 Review 顯示來源「一般構件分區1」文字，沒有自動範圍線、端點短記號或分區圖層圖元。 |

[qa-metrics.json](../../../../tmp/suspend-zone-annotations/qa-metrics.json) 記錄 Tk 約 96.095 DPI、Review canvas 1084×538、Main popout canvas 1184×678、零 zone items／artist、viewport 與零 callback errors。Review／Main embedded 截圖約 1377×940，popout 截圖約 1502×970；截圖含作業系統顯示縮放與視窗邊框，不能直接視為 logical canvas 大小。

前段 Computer Use 曾發生授權逾時與未取得正確目標的擷取，沒有把那些畫面作為驗收證據保存。使用者之後明確同意將驗收視窗切至前景，才取得正確截圖。當次使用者以實體 Esc 停止後，已停止操作；續作時使用者再明確回答「重新授權啟動及操作驗收視窗」，才恢復原生驗收。

## 未完成與已知問題

### 已解決：同名來源文字原生驗收腳本的時序問題

補充腳本 `tmp/suspend-zone-annotations/same_name_qa.py` 原先修改視窗 geometry 後，尚未讓 Tk 處理新 canvas 尺寸就執行 fit。隨後的 resize 保留倍率，導致來源文字的 Y=6200 落在當時視野上緣約 Y=6104.506 之外，因此沒有產生該文字的 Canvas 圖元。DXF 來源文字本身、auxiliary 角色、中文內容與既有繪製路徑均正確，沒有發現產品按區名刪除來源文字。

腳本改為先完成 `root.update()`，再重設全圖並重建 scene；未修改產品的 viewport 或顯示規則。重建後來源位置落在 `[-3930.667, 13930.667] × [-1116, 7316]` 的視野內，native canvas 中存在該來源文字、zone items=0，目視確認通過。見 [same-name-metrics.json](../../../../tmp/suspend-zone-annotations/same-name-metrics.json)：canvas 884×468，約 96.095 DPI；截圖 1127×852（含 OS 縮放與視窗邊框）。原腳本 assertion 曾失敗的歷史保留於本段，最新重跑的 `same-name-errors.log` 為空。

### WARNING：既有暫存腳本 BOM 阻擋全 repository boundary 測試

`tests.test_dxf_module_boundaries.DXFModuleBoundaryTests.test_repository_uses_owner_modules_instead_of_package_root` 掃描所有 `.py`，以 `utf-8` 讀取後 `ast.parse(str)`，遇到既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 U+FEFF 而 error，沒有完成整個 repository 的 owner-import assertion。

以本輪修改前的正式檔案重播同一測試，得到相同 error，見 [boundary-baseline.log](../../../../tmp/suspend-zone-annotations/boundary-baseline.log)。另以 Python 原生 source bytes parsing 檢查 `main.py`、`bracing_optimizer/` 與 `dxf_import/` 的正式程式 owner imports 通過；這是補充證據，不冒稱原 repository-wide test 已通過。本案沒有改動該暫存腳本、排除掃描路徑或放寬 boundary assertions。封存時再執行原測試，仍於約 13.674 秒遇到同一 U+FEFF 錯誤；依已有基線對照，列為本次功能範圍外的既有警告，不列為本次實作失敗或已修復事項。

## 範圍與文件核對

相對本輪 baseline，既有檔案的變更限於 `main.py`、`dxf_import/dialog.py`、三個對應測試檔、Architecture／Workflow 的標註段落與本 change 的 tasks；另新增本紀錄與 `tmp/suspend-zone-annotations/` 測試證據。五個標註核心模組的 hash 保持不變，保留全部核心函式；Domain／Algorithms／schema／依賴及既有工程資料沒有修改。

Architecture／Workflow 已描述目前入口停用、核心保留與原資料契約。沒有執行 Git mutation 或 Solver 調整。沒有量測速度提升百分比；僅以整合測試確認正常入口確實略過標註計算與專用 fit。

## 封存核對（2026-11-10）

- 使用者明確要求 archive；4 份必要 artifacts 與 13／13 tasks 完成。本次功能與原生畫面驗收通過，沒有未解的本次功能錯誤。
- 主規格已同步：完整加入 S1～S4 共 12 個情境，移除 R1～R7，並更新 Purpose／閱讀導航；逐段核對新增條文與 delta 完全一致、舊條文均已移除，沒有遺留 delta operation headers。詳見 [同步對照](../../../../tmp/suspend-zone-annotations/archive-sync-report.json)。
- `openspec validate --specs --strict`：71 份主規格通過、0 失敗；本 change 的 strict validation 亦通過。
- Archive operation guidance 要求驗證通過並避免把既有失敗當作成功；本次以功能驗收通過作為封存依據，同時保留上列 repository 掃描錯誤，不將它視為測試成功。這是範圍判斷，不代表全庫已無失敗，亦不為封存順便修改無關暫存腳本或測試規則。
- 已移至 `openspec/changes/archive/2026-11-10-suspend-design-zone-preview-annotations/`，保留 `.openspec.yaml`，並修正封存後的外部相對連結。專案 development-history updater 回報 `updated`，已新增開發歷程條目；未執行 Git mutation。
