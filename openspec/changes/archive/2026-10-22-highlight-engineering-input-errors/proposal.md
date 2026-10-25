# 工程資訊錯誤欄位顏色提示

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 哪裡會標色、是否改工程規則？ | 本文件「快速摘要」「現況與目標」「不變事項」 |
| P1 實作前閱讀 | 錯誤如何對應欄位、何時清除？ | [design.md](design.md) D1～D4；[錯誤提示規格](specs/engineering-input-error-presentation/spec.md) 全部 Requirements；[tasks.md](tasks.md)「實作前閱讀」 |
| P2 需要時再讀 | 已完成哪些功能、草稿與正式資料如何區分？ | 下方「已完成的基礎」；[構件草稿主規格](../../../specs/engineering-member-draft-editing/spec.md)「套用必須驗證最終完整草稿」「既有資料問題不得冒充未套用修改」；[全案驗證主規格](../../../specs/main-project-validation/spec.md)「驗證資料與計算前必須共用同一檢查報告」「計算準備問題只阻擋受影響的操作」 |

可先跳過 DXF Review、Solver 搜尋／評分、圖面標記、匯出與所有自動修正工具。「標色」指問題欄位或所屬設定區塊的可見狀態，不靠顏色取代文字原因。「草稿」是尚未整筆套用的單一構件輸入；「正式資料」是已套用的 Project。「分區」是支撐求解群組（Zoning），「千斤頂目標區域」是該支撐沿起點到終點、依中間柱切分的局部區域，兩者使用不同欄位。

## 快速摘要

- 在「工程配置」的圍令／支撐／斜撐頁，右側詳細資訊的套用錯誤目前以面板下方文字呈現；「驗證資料」已有分級報告與左側錯誤列標記，但缺少右側欄位／槽位標色。
- 對偵測到的既有錯誤，以紅色標記對應欄位並顯示原因；警告／求解準備問題使用不同的提示色及文字。
- 同時涵蓋整筆套用失敗的草稿，以及「驗證資料」／求解前檢查的正式資料；多欄關聯問題標出相關欄位。
- 修正後重新檢查並移除已解決標記，保留尚未解決問題；不自動改值、不新增拒絕條件。
- 整筆套用、千斤頂設定改版、斷點方向檢查及本構件／全案驗證分工均已完成；本案只補問題定位、顏色與提示生命週期，不重做這些功能。

## 已完成的基礎

2026-10-22 重新檢視目前程式與主規格後，確認以下 change 已歸檔。行為以對應主規格為準，歸檔文件僅在需要追溯決策時閱讀。

| 已完成 change | 本案沿用的行為 |
| --- | --- |
| [edit-engineering-members-atomically](../2026-10-20-edit-engineering-members-atomically/proposal.md) | 同一筆草稿、整筆套用／取消、三選離開守衛與原子交易 |
| [polish-support-jack-settings](../2026-10-20-polish-support-jack-settings/proposal.md) | 千斤頂唯讀摘要與單一設定入口；子視窗「完成設定」只更新母層草稿 |
| [validate-support-jack-side-targets](../2026-10-20-validate-support-jack-side-targets/proposal.md) | 斷點側別與目標方向的基本錯誤；既有槽位事實與規則 |
| [separate-member-and-project-validation](../2026-10-20-separate-member-and-project-validation/proposal.md) | 本構件合理性檢查、共用全案報告及依操作範圍阻擋的準備問題 |

## 現況與目標

| 情境 | 現況 | 目標 |
| --- | --- | --- |
| 座標等數字欄位填入文字、位置清單格式錯誤 | 整筆套用拒絕，詳情下方顯示文字 | 問題輸入框標紅並保留具體原因 |
| 四座標有效但構件零長；柱位／托梁位置為負或超長 | 已在單筆套用及全案檢查，仍以文字為主 | 標示相關座標或位置欄位，說明數值關係，不新增規則 |
| 兩端圍令相同 | 整筆套用以文字指出錯誤 | 起點、終點圍令同時標示，說明兩欄關係 |
| 斷點／Jack 目標方向衝突 | 全案已有基本錯誤；報告尚未完整保留槽號定位 | 將既有槽位事實傳到畫面，標示該槽與 Jack 摘要／子表單 |
| 全案有其他構件錯誤或雙路設定不一致 | 錯誤列標紅、報告列原因；雙路仍可逐筆修改 | 保留列提示，選取後顯示欄位定位；不以標色阻止逐筆套用 |
| 目標區域不存在、未指定分區等準備問題 | 共用報告已指出受影響計算 | 對應欄位以提示色呈現並保留影響範圍，不擴大阻擋 |
| 舊正式資料有錯但使用者未修改 | 已區分「有錯」與「有修改」，不憑舊錯新增草稿守衛 | 正式資料問題可標示，但不因此顯示尚未套用或新增守衛 |

## 主要流程

1. 套用失敗讀取既有本構件草稿解析結果；驗證／計算前沿既有草稿守衛，從共用全案報告取得正式資料問題，不自行計算另一套工程規則。
2. 將問題以構件、欄位及必要槽號對應到畫面；保留錯誤／警告／求解準備分級。
3. 在問題欄位顯示顏色及可讀原因；無法精確定位者使用區塊或整筆提示。
4. 修改後以原本構件規則重檢草稿問題；正式關聯結論不套到不同草稿值，必要時標示尚待正式檢查。套用、切換或外部更新後淘汰受影響的過期結果，避免串到其他構件。

## 不變事項

不更動工程合法性、可保存性、求解 gates、Solver 參數或整筆套用交易。顏色是唯讀投影，不提交草稿、不改 dirty／成果／cache，不保存進 Project。基本 error 仍阻擋全部自動計算；warning 不阻擋；準備問題只阻擋其適用操作，不新增套用／Save／Open gate。雙路完整性、partner 設定、跨構件引用／高程、目標存在性與斷點方向仍留在原全案檢查層級，不因標色移入單筆套用。舊錯誤不等同尚未套用修改，no-op 不宣稱工程驗證成功。

## Why

使用者需要直接看見不合理的輸入位置，而不是逐一搜尋面板底部或全案長訊息。沿用同一驗證結果補足定位與顏色，能改善一般工程修改及跨欄問題的修正流程。

## What Changes

### In Scope

- Main 圍令／支撐／斜撐詳情、Jack 設定與三槽斷點的欄位／區塊顏色及文字原因。
- 最小、向後相容的結構化問題定位；支援多欄、槽位及跨構件關聯，不以解析中文訊息猜欄位。
- 草稿套用、明確全案驗證與既有求解前檢查的共用顯示；問題解決／資料改變後的清除與重檢。
- 列標記保留，選取後顯示詳細定位；Windows ttk 主題及縮放的實際視覺驗證。

### Out of Scope

- 新增工程規則、改變編輯／全案／準備檢查分工、放寬或擴大 gate、自動修正、方向對調、群組修改或批次提交。
- 新增即時 Solver、完整搜尋可達性試算、每次按鍵觸發全案計算。
- 表格每個儲存格自行繪製、圖面／DXF Review 錯誤選取、匯出樣式及全站介面改版。

## Capabilities

### New Capabilities

- `engineering-input-error-presentation`：沿既有驗證對工程欄位、關聯設定與構件列提供正確且可清除的顏色／文字提示。

### Modified Capabilities

無。既有驗證規則、結果通道與 gate 保留，本案只增加定位及呈現能力；若擴充 `ValidationIssue`，須維持既有建構／呼叫相容。

## Impact

- 主要程式：Application 的 `engineering_draft.py`、`project_validation.py`、必要的 `elevation_validation.py` 問題產生點，以及 `project_checks.py`／`project_solver_readiness.py` 既有報告與操作範圍；Presentation 的 `member_draft.py`、`main.py` 詳情／Jack／驗證呈現及必要樣式小元件。僅補定位與顯示，不重建報告或驗證框架。
- 既有測試：`test_project_validation_rules.py`、`test_main_project_validation.py`、`test_validation_levels.py`／`test_validation_levels_gui.py`、`test_validation_operation_entries.py`、`test_engineering_member_draft*`、`test_engineering_edit_gui.py`、`test_support_jack_settings_gui.py`；新增定位與視覺呈現驗證。
- Architecture 沿用 Application 提供事實、Presentation 決定顏色；Domain／Solver truth 與 persistence schema 不變。實作後更新必要的 Workflow 呈現說明。
- **既有基礎**：上述四案已完成，不再列為待實作依賴。實作前閱讀現行 `engineering-member-draft-editing`、`main-project-validation`、`support-jack-configuration` 與相關 `support-required-joints` 段落；不重做規則或覆蓋其他 change 的成果。
- 沒有待決產品問題；精確色碼及 ttk 樣式屬 Implementation Choice。2026-10-22 使用者接受以 Windows 原生主題下100%／150% Tk 字體比例截圖作本次視覺驗收，保留原生 DPI 僅125%、未另驗原生100%／150%的限制；細節見 design「本次視覺驗收決定」。
