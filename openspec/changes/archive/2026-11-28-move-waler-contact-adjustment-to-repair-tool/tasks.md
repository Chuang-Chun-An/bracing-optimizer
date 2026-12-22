# Tasks

## 實作前閱讀

依工作群組閱讀必要內容；未列入「現在必讀」的文件可先跳過，等修改範圍確定後再讀。

| 工作群組 | 現在必讀（P0） | 實作前閱讀（P1） | 需要時再讀（P2） |
|---|---|---|---|
| 1. 共用寬度比較 | `proposal.md` 的「快速摘要」；`design.md` D2、D3 | `specs/support-design-zone-settings/spec.md` 的修改需求 | 既有 `openspec/specs/support-design-zone-settings/spec.md` |
| 2. 修改工具入口與視窗 | `design.md` D1、D4；`specs/dxf-waler-contact-adjustment/spec.md` 的修改工具進入需求 | `specs/dxf-review-engineering-data-presentation/spec.md` | 既有 `openspec/specs/dxf-waler-contact-adjustment/spec.md` |
| 3. 工程資料與提醒 | `design.md` D2、D3；三份 delta spec 的寬度顯示與提醒情境 | `proposal.md` 的 In Scope／Out of Scope | `docs/DOMAIN.md` 的型鋼寬度說明 |
| 4. 預覽、套用與重播 | `design.md` D4、D5；既有 Waler 接觸位置規格的預覽、原子套用與重播需求 | `specs/dxf-waler-contact-adjustment/spec.md` | `docs/WORKFLOW.md` 的 DXF Review 流程 |
| 5. 驗證與文件 | `design.md` D6；三份 delta spec 的全部 Scenario | `proposal.md` 的 Impact 與範圍 | `docs/ARCHITECTURE.md`（只有責任邊界實際改變時才更新） |

## 1. 建立共用寬度比較規則

- [x] 1.1 在 `bracing_optimizer/domain/section_width.py` 新增不綁定支撐名稱的寬度差異比較函式，集中使用既有 `1.0 mm` 容許值，並保留 `compare_support_width` 的相容入口；以單元測試覆蓋差值等於 `1.0 mm`、大於 `1.0 mm`、非有限值、零值與負值。
- [x] 1.2 將既有支撐寬度比較呼叫端接到共用函式，確認原有支撐顯示、文字與警示門檻沒有改變；執行既有支撐寬度相關測試。

## 2. 將圍令接觸位置調整移入修改工具

- [x] 2.1 在 `dxf_import/dialog.py` 的修改工具區新增「圍令接觸位置調整」入口，只在目前選到具有接觸檢查資料的正式 Waler 時允許開啟；新增 GUI 測試覆蓋可用、停用與不適用選取狀態。
- [x] 2.2 將現有背填與圍令寬度四欄位移入單一專用工具視窗，顯示圖面值與採用值，並在開啟時固定目標 Waler；移除一般工程資料區內可編輯的背填與寬度控制，新增測試確認既有採用值會載入且不會因開窗被重設或再次套用。
- [x] 2.3 完成工具視窗生命週期：同時只保留一個視窗、主畫面選取改變不會重定目標、取消或關閉不修改狀態，並清除屬於該工具的預覽覆蓋；新增對應 GUI 測試。

## 3. 顯示唯讀圖面寬度與兩類提醒

- [x] 3.1 在一般工程資料區顯示 Waler 的唯讀圖面寬度及其設計型式比較結果；可靠且唯一的正值來源才顯示數字，未知、非有限、非正值或來源有歧義時顯示無法判定，且不得猜測或寫回狀態；新增顯示測試。
- [x] 3.2 在修改工具以共用比較函式分別計算「圖面寬度 vs 採用寬度」及「圖面寬度 vs 設計型式寬度」，用黃色非阻擋提醒呈現；新增測試覆蓋兩個提醒同時出現、差值等於 `1.0 mm` 不提醒、差值 `1.1 mm` 提醒，以及採用值不得取代圖面值作為設計比較基準。
- [x] 3.3 驗證提醒不會阻擋預覽、套用、匯入或後續計算，也不會自動同步材料、幾何或採用值，且不會新增 Solver／DXF 診斷錯誤；以整合測試確認狀態在純顯示提醒時保持不變。

## 4. 接回既有預覽、套用與重播流程

- [x] 4.1 調整 UI 預覽與套用事件，使其使用工具開啟時固定的 Waler ID，仍呼叫既有 `DXFReviewWorkflow` 規劃與原子套用流程；測試預覽不改正式狀態、草稿變更會使舊預覽失效，以及套用前會依最新正式狀態重新規劃。
- [x] 4.2 確認暫停／恢復與既有資料重播後，工具顯示已儲存的圖面值與採用值，且不會重複位移 Waler 或相鄰 Strut；補強 `tests/test_dxf_waler_contact_adjustment.py` 的重播與冪等情境。
- [x] 4.3 處理工具開啟後目標被刪除、失效或不再符合正式 Waler 條件的情況：預覽與套用應安全拒絕並顯示可理解訊息，不得留下部分幾何或部分狀態；新增失效目標測試。

## 5. 更新長期文件並完成驗證

- [x] 5.1 更新 `docs/DOMAIN.md`，說明 Waler 的圖面寬度、採用寬度與設計型式寬度三種語意及兩項非阻擋比較；更新 `docs/WORKFLOW.md` 的修改工具入口、固定目標、預覽與套用流程。只有實作確實改變模組責任時才更新 `docs/ARCHITECTURE.md`。
- [x] 5.2 執行最接近修改的測試：`tests.test_dxf_waler_contact_adjustment`、`tests.test_dxf_initial_design_gui`、`tests.test_dxf_material_recognition`、`tests.test_member_design_preview_gui`，並修正所有回歸。
- [x] 5.3 若新增或移動跨層 import，執行 `tests.test_dxf_module_boundaries`；無跨層 import 變動時，記錄不需執行的依據。
- [x] 5.4 擴大執行 DXF Review 相關回歸測試，至少包含 review items、review workflow、暫停／恢復與匯入完成流程，確認提醒不改變匯入結果或 Solver 輸入。
- [x] 5.5 執行 `openspec validate move-waler-contact-adjustment-to-repair-tool --strict`，並以 `$openspec-verify-change`（或等價的 OpenSpec verify workflow）逐項核對 proposal、design、三份 delta spec 與本任務清單後，再進入封存流程。
