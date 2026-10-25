# DXF 預覽顯示控制精簡提案

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 改完會看到什麼？ | 本文件「快速摘要」、「現況與目標」 |
| P0 現在必讀 | 操作如何改變？ | 本文件「主要流程」 |
| P0 現在必讀 | 本次做到哪裡？ | 本文件「不變事項」、「In Scope／Out of Scope」 |
| P1 實作前閱讀 | 如何沿用目前 UI 狀態？ | [design.md](design.md) 白箱證據、角色寫入點 inventory、決策 D0～D4；[delta spec](specs/dxf-review-layer-visibility/spec.md) 全部 Requirements；[tasks.md](tasks.md) 對應任務群組 |
| P2 需要時再讀 | 為什麼隱藏後仍可能看到選取提示？ | [現行 spec](../../../specs/dxf-review-layer-visibility/spec.md)「選取與錯誤定位可保留最小聚焦提示」、「Candidate／temporary overlay 只保留既有工具語意」 |

本次可先跳過 DXF 辨識、材料、Solver、成果匯出與 Project schema specs；不修改那些行為。「角色」在本提案指圍令、支撐等八種顯示分類，不是 DXF 原始圖層名稱。

「新的 Review」在本 change 指新建 Dialog／Workflow 的一次 **live Review session**，不是新的檔案、fingerprint 或 Project。現行 Main 不跨 live session 重用 Dialog；Pause 結束目前 session，Resume 即使沿用同一 fingerprint 的 result cache，也建立新的 Dialog／Workflow。

## 快速摘要

- 現況：九個顯示開關固定展開成三排，佔用圖面上方空間。
- 目標：預設只顯示一行「顯示項目」按鈕、已開啟角色數量與獨立的「原始外框」開關。
- 需要調整時展開同一視窗內的面板，以「工程構件／背景參考」分組，提供全部顯示與全部隱藏。
- 保留八種角色、既有顯示偏好、工程規則與 Review 資料；本次只調整預覽介面。

## 現況與目標

| 現況 | 目標 |
| --- | --- |
| 九個勾選框固定三排，外框與角色混排 | 收合時一行摘要，原始外框獨立可操作 |
| 所有項目同一層級 | 展開後六種工程構件與兩種背景參考分組 |
| 逐一勾選才能全開／全關 | 兩個批次按鈕切換八種角色，外框設定維持原值 |
| 群組外框長期佔據上方區域 | 輕量 Frame、留白與細分隔線，保留文字名稱 |

收合示意（數字取自實際開關狀態）：

```text
[顯示項目 ▾]  已顯示 8/8    ☑ 原始外框
```

展開示意：

```text
[顯示項目 ▴]  已顯示 8/8    ☑ 原始外框
工程構件
☑ 圍令    ☑ 支撐    ☑ 斜撐
☑ 中間柱  ☑ 托梁    ☑ 角撐
背景參考
☑ 連續壁  ☑ 輔助線
[全部顯示] [全部隱藏]
原始外框：疊加工程構件的 DXF 來源外框。
```

「已顯示 N/8」表示開啟的角色數，不表示圖上實際構件數；即使某角色沒有構件仍計入開關狀態。收合面板不代表隱藏圖面內容。

## 主要流程

1. 新建 Dialog 的 live Review session（包括 Pause 後 Resume），只在 Dialog 建構入口初始化為收合；角色與外框照既有本機偏好恢復，摘要由最終八個角色值計算。
2. 使用者可直接切換原始外框；需要角色控制時點「顯示項目」展開。
3. 逐項切換或使用全部顯示／隱藏，摘要即時更新，圖面沿用既有可見性與命中規則。
4. 再次收合以釋放空間；先處理面板內的鍵盤焦點，再隱藏內容。同一 live session 的 Preview iconify／deiconify、重繪、selection 同步與 snapshot 更新，都保留原本展開或收合狀態。
5. Pause 關閉舊 Dialog；Resume 在新的 Dialog 預設收合，但仍讀取已於既有 Pause 保存時機寫入的角色與外框偏好。初始化收合本身不要求重繪、fit、dirty 或保存。

## 不變事項

- 沒有有效偏好時八種角色仍預設全部顯示；外框也沿用目前預設與保存值。
- 各角色仍可獨立切換；原始外框只控制工程來源疊加，背景參考不受其總開關影響。
- 顯示切換不改 DXF 用途設定、辨識、診斷、確認、排除、Project、Solver 或 dirty state。
- 保留選取／錯誤聚焦例外、工具提示、命中規則與縮放平移；不因操作自動 fit。
- Preview 最小尺寸仍為 640×480，預設 geometry 與既有本機偏好格式、保存時機維持原樣。
- 摘要不是另一份角色真相，外框與選取／聚焦／工具提示不計入 N；批次操作的最終角色 map 仍於既有 UI preference 保存時機寫入。
- 全開／全關若已達成，允許依八個角色值修正摘要，但不執行 visibility callback、命中失效或 render request。
- 展開／收合不取消 active tool、不改工程聚焦例外、不新增 Escape 或全域 Space／Return binding；收合內容離開 Tab 導覽。

## Why

目前顯示選項長期展開，降低圖面的可用空間，也讓外框與角色控制的用途不易區分。將較少使用的角色設定收合，能減少畫面負擔並保持調整入口清楚。

## What Changes

- 增加單行摘要、可收合分組面板與角色批次操作。
- 將「疊加工程原始外框」簡稱為「原始外框」，展開面板提供完整用途說明。
- 改用留白與分隔線，不增加圖示系統、配色設定或新顯示分類。

### In Scope

DXF Review Preview 的顯示控制布局、摘要、收合生命週期、角色批次操作、鍵盤與最小尺寸驗證，以及對應測試。

### Out of Scope

DXF「圖層 ✓」用途設定視窗、辨識、角色用途分類、render eligibility、來源排除、工程 selection／focus 契約、candidate／temporary overlay 契約、hit testing、Review 真相、Solver、dirty state、renderer architecture、整體主視窗改版、角色搜尋、自訂顯示預設集，以及 Project／paused Review schema、本機偏好格式與原保存時機、Preview geometry 格式。只調整本控制區的 Tk 鍵盤焦點行為，沿用既有工程聚焦與命中投影。

## Capabilities

### New Capabilities

無；沿用現有顯示控制 capability。

### Modified Capabilities

- `dxf-review-layer-visibility`：新增摘要與收合分組控制、角色批次操作；調整完整角色入口與最小工作區的規格以明確允許展開後操作。

## Impact

- 主要影響 `dxf_import/dialog.py` 的顯示控制建置及回呼；重用 `role_visibility_vars`、`show_source_var` 與目前顯示更新流程。
- `preview_visibility_controls` 明確限定為 **canonical visibility value controls registry**：只有 `show_source` 與八個角色 checkbuttons；toggle、摘要、批次按鈕、組名、分隔線及說明文字不登記其中。
- 主要測試為 `tests/test_dxf_preview_visibility.py`；既有固定三排布局 assertion 需改為新介面契約，工程／來源篩選 assertions 保留。
- 無新套件、公開 API 或資料格式改變；沿用既有 Architecture，不改 Domain、Solver 或正式 Review workflow truth，無需先改寫長期文件。
- 本提案選定「同視窗內展開、當次 Review 保留展開狀態」。字距與分隔線樣式屬實作選擇；若在 640×480 或 Windows 字型縮放下無法保留可操作圖面，應重新評估布局並回報，不提高既有最小尺寸。

規劃修訂階段只完成白箱檢查、四份 planning artifacts 與 strict validation，當時未實作或執行 Windows Tk 驗證。後續已由使用者明確授權 apply；目前實作／驗證進度以 [tasks.md](tasks.md) 與其證據連結為準，不自動 sync 或 archive。
