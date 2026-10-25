# 千斤頂設定介面設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「摘要由正式 row 投影」、D2「表單保存獨立草稿」、D3「沿用既有完整提交流程」。動機與 scope 先讀 [proposal.md](proposal.md)「現況與目標／不變事項」。
- **P1 實作前閱讀**：D4「局部樣式與可操作版面」、本文件「驗證策略」，以及 [delta spec](specs/support-jack-configuration/spec.md) 四項 Requirement；任務映射見 [tasks.md](tasks.md)。
- **P2 需要時再讀**：遇到成果影響確認時讀 `docs/WORKFLOW.md` §6 與 `main.py::_commit_engineering_row`；遇到分層問題讀 `docs/ARCHITECTURE.md` §3.1／§3.2／§6。Solver 實作、DXF、輸出及全域主題可先跳過。

## 方案摘要

沿用 `main.py` 的 ttk 表單及既有 Application boundary，只替換詳情區入口與彈窗內的 Presentation。摘要讀正式 row；彈窗以開啟時 row 的深拷貝建立草稿；明確套用後呼叫既有完整驗證與工程修改流程。

```text
主畫面詳情                     設定彈窗（雙支示意）
千斤頂配置                     千斤頂設定
2 支 · 目標第 2、4 區 [設定…]   支撐 S13

                               數量          ( ) 1 支  (●) 2 支
                               目標區域 1    [ 2             ]
                               目標區域 2    [ 4             ]

                               可填寫相同區域，套用時依區域編號排序。
                                               [取消] [套用]
```

「正式 row」是 Project 目前採用的支撐輸入，仍為唯一資料來源；「摘要」是其顯示投影；「草稿」是僅在彈窗存活期間存在的 `StringVar`。目標槽位 1／2 用於輸入，不識別永久 Jack，亦不與斷點槽位對應。目標欄位採文字輸入；上方線框不是幾何區域選單。

## 決策對照

| Decision | 對應 spec Requirement | 對應任務 |
|---|---|---|
| D1 摘要由正式 row 投影 | 「主畫面必須以摘要提供單一千斤頂設定入口」 | 1.1～1.3 |
| D2 表單保存獨立草稿 | 「設定表單必須依數量顯示完整目標欄位」 | 2.1～2.3 |
| D3 沿用既有完整提交流程 | 「設定互動必須保留完整套用與原正式資料」 | 3.1～3.3 |
| D4 局部樣式與可操作版面 | 「設定介面必須具備一致版面與鍵盤操作」 | 2.4、4.1～4.4 |

## 背景與現有實作

動機見 proposal 的 Why。已唯讀檢查的相關實作如下：

- `_create_strut_tab` 的 `add_section` 將 `JackCount`、`TargetJackRegions` 各建為 `ttk.Button`，同指向 `_open_strut_jack_settings`。`_load_strut_detail` 遍歷欄位變數，`_set_strut_detail_enabled` 遍歷 widgets。
- `_open_strut_jack_settings` 以 `pack` 垂直排列數量下拉及兩個目標 Entry，僅停用第二欄；以 baseline 深拷貝檢查 row 是否變更。
- `_commit_strut_jack_settings` 呼叫 Application 的 `stage_support_jack_configuration` 正規化完整設定，只有真變更才交給 `_commit_engineering_row`。後者保有既有成果影響確認及原子採用流程。
- `_begin_cell_edit` 對上述兩欄已特判開啟完整設定，應保留。其他欄位仍依現有失焦／Enter 流程提交。
- `tests/test_support_jack_configuration.py` 已涵蓋 canonical 排序與保留重複；`tests/test_support_plural_workflows.py` 已涵蓋完整套用、非法及 no-op；`tests/test_engineering_edit_gui.py` 已有真實 Tk、成果影響及清理 callbacks 的測試模式。

本次需要 design 的原因是：合併入口後的顯示投影、隱藏第二欄的草稿保留及既有取消／no-op 整合，須先確定技術決策，避免外觀修改改變提交行為。

## 設計目標與邊界

讓顯示投影與一般即時儲存欄位的生命週期清楚分離，保留現有提交 boundary。局部新增小型 helper 可用於格式化摘要或切換欄位，不為單一功能建立通用表單框架，也不要求搬移既有類別。範圍以 proposal 的 In Scope／Out of Scope 為準。

## 設計決策

### D1：摘要由正式 row 投影

- 在基本資訊原兩列位置改為局部 Frame，顯示「千斤頂配置」、唯讀摘要及「設定…」。`Zoning` 仍維持原獨立欄位。
- 摘要格式化直接接受目前 row 的 `JackCount` 與 `TargetJackRegions`，逐項轉成文字；不以 set 去重、不推算 actual placements、不排序修復正式資料。
- 使用獨立的摘要 `StringVar`／按鈕引用，不把合併摘要偽裝成可寫入的 Project 欄位。若原欄位變數仍被既有路徑使用，可保留作正式 row 投影，不能成為另一份可提交設定。
- `_load_strut_detail`、成功套用後的詳情刷新、清除選取與 `_set_strut_detail_enabled` 一併處理摘要及入口狀態；無有效選取顯示「尚未選取支撐」。
- 保留 `_begin_cell_edit` 特判。檢查 `strut_detail_widgets`／`strut_detail_vars` 的使用點，移除舊兩按鈕時不可讓一般詳情提交、還原或選取處理存取不存在 widget。
- 詳情區目前的「每個欄位…立即儲存」說明補上千斤頂須開啟設定後明確套用的例外；其餘欄位行為保持。

**取捨**：保留兩個純數值按鈕無法解決入口辨識；直接側欄編輯會引入另一組草稿及套用操作，屬方案 B，未採用。

### D2：表單保存獨立草稿

- 沿用 Toplevel、`transient` 與 modal grab；內容改用 Frame／`grid`，兩個 `ttk.Radiobutton` 共用數量變數。
- baseline 深拷貝仍以開啟該列時的正式 row 為準。載入正式數量及目標；一支時第二變數初始化空字串。
- 第二組標籤與 Entry 包在同一容器，數量為 1 時 `grid_remove`，為 2 時恢復。移除的是整列占位；焦點如在即將隱藏的 Entry，移到仍可見的數量控制或第一欄。
- 切換僅影響可見性，不重設本次已輸入的第二字串，不觸碰 Project。首次選 2 保留空白，讓既有 required 檢查提示；套用 1 時只收集第一值。關閉後草稿及隱藏值一併銷毀。
- 區域仍為 `ttk.Entry`，保留正整數文字解析與 Application 驗證。未發現可直接重用且不改求解 gate 的 UI 區域選項契約，故此 change 不引入唯讀下拉、最大區號或 Presentation 幾何公式。

**取捨**：固定顯示停用第二欄會保留使用者指出的空白問題；切換即清空第二值會造成同次操作的無謂資料遺失；依柱數新增限定選單會擴張驗證範圍，均未採用。

### D3：沿用既有完整提交流程

```text
套用 → 核對 baseline／列仍存在 → 解析可見欄位
     → _commit_strut_jack_settings
     → stage_support_jack_configuration
     → no-op，或 _commit_engineering_row 的既有確認／採用
     → 成功關閉並刷新摘要；錯誤／取消則留在草稿
```

- 不直接賦值正式 row、dirty、results 或 caches。UI 只解析字串，Domain／Application 繼續擁有數量及完整目標正規化規則。
- 點「取消」、Esc 與 WM close 共用關閉／放棄草稿路徑。失焦或數量單選均不提交；目標 Entry 的 Enter 綁定同一套用函式並回傳 `break`，避免重複觸發。
- 將當次結果依序分清：非法／stale、成果確認取消、canonical no-op、已提交。尤其取消一次後改回原正式值再次套用，不可誤用前次 `_last_engineering_edit_status == 'cancelled'` 將 no-op 留在表單；當次狀態判斷需與既有 helper 一致。
- 套用前保留 baseline equality 及有效 index 檢查；row 改變或消失時顯示重新開啟提示，不能以目前選取列替代原編輯對象。
- 成果確認取消留窗並保留草稿；完整成功及 no-op 關窗。真正變更後沿 `_load_strut_detail` 及既有 commit projection 更新摘要／表格，避免自行再做成果失效。
- 必要斷點、人工成果編輯器、Solver summary／diagnostics 不改動，也不在摘要中重建任何 Jack placement 或工程判斷。

**取捨**：單欄即時儲存或在單選時先改 count 會公開不完整設定；繞過既有修改確認會改變成果生命週期，均未採用。

### D4：局部樣式與可操作版面

- 以現有字型及 ttk 主題為基礎，內容 padding 建議 16、列距 8 個 Tk 版面單位；若抽成常數，使用具名 UI 常數。以字型度量及實際 QA 微調，不將像素值當工程規則。
- 標題、支撐編號、表單、說明、按需錯誤、footer 分層；標籤左對齊，目標欄相同寬度。使用欄權重及文字換行，避免固定高度與 `place` 座標。
- footer 右對齊且順序為「取消／套用」。套用透過局部 named ttk style／預設按鈕與焦點辨識強調，維持可讀對比；不切換全域 theme 或修改全域 `TButton`。原生 theme 不保證任意背景色，故不要求固定藍底。
- 初始不顯示空錯誤容器；出錯才加入可換行訊息並依 requested size 更新可用版面。切換數量後視窗隨內容需要調整，維持 footer 可見；不強制使用者拖曳才能看見主要操作。
- 以父視窗為參考定位、限制在可用螢幕內；長編號可換行，必要時允許調整視窗。開啟後焦點置於第一個目標欄位。Tab 順序配合控制項建立順序，隱藏欄不入焦點序列。
- Enter 僅在目標欄位映射為套用，取消按鈕保有正常鍵盤操作；不加入會蓋過取消意圖的視窗全域 Enter handler。

**取捨**：全域換主題或引入 ttkbootstrap／customtkinter 會波及其他畫面及相依套件，超出局部精修；固定視窗尺寸容易在 Windows 顯示縮放下裁切，未採用。

## Architecture Alignment

本 change **沿用既有 Architecture**。依賴方向仍為 Presentation（`main.py`，必要的小型 Presentation helper）→ Application（`stage_support_jack_configuration`／工程輸入修改流程）→ Domain 既有契約。

正式設定的 single source of truth 是 `ProjectDataModel.struts` 的 row；摘要只從已採用 row 格式化，草稿不反向寫入 model。關閉即銷毀草稿，成功則重新讀 row，避免摘要、UI variables 與正式資料 drift。Domain／Algorithms／Infrastructure 不新增 GUI 依賴，無新增 architecture decision。

## 相容性與持久化影響

維持 `JackCount`、`TargetJackRegions` 及 schema 4 原表示；不存摘要文字、草稿、第二欄可見性或 UI 狀態。手動／DXF／CAD 新列預設、雙路驗證、Save／Open、Solver 和所有輸出不變。表格原欄位與雙擊入口保留，因此既有資料與操作可相容。

## 風險與取捨

- 移除詳情兩個 widget 但漏改遍歷路徑 → 逐一檢查現有載入／停用／還原／選取流程，以真實 Tk 覆蓋切換及清除選取。
- 按鈕取得焦點造成其他一般欄位失焦提交 → 保留既有一般詳情行為；GUI 測試須確認 Jack 自身沒有任何中途提交。
- 取消確認後留下舊取消狀態 → 特別驗證「取消確認 → 改回正式值 → no-op 套用」可關窗且不改 state。
- Windows 主題與顯示縮放有字型差異 → 不以固定 RGB／像素截圖當唯一測試，對 100%／150% 的單支、雙支、長錯誤做實機視覺 QA。

## 驗證策略

- 新增 `tests/test_support_jack_settings_gui.py`，沿用真實 Tk setup／callback cleanup；透過公開可見文字、widget 狀態、映射狀態、鍵盤事件及正式資料驗證 delta spec，避免僅比對原始碼或實作結構。
- 覆蓋摘要三例、無選取、表格入口、初次第二欄空白、往返草稿、只套用一個目標、非法輸入、重複／排序、成功刷新、取消三入口、stale／消失、取消確認後 no-op、鍵盤及焦點。成果確認案例使用既有 results fixtures，斷言 row／results／cache／dirty 的前後關係。
- 聚焦測試通過後執行 `test_support_jack_configuration`、`test_support_plural_workflows`、`test_engineering_edit_gui`、`test_engineering_input_change_impact`，並執行 `test_presentation_module_boundaries`、`test_application_domain_boundaries`。本次不改 Solver，不新增搜尋效能或分數基準。
- Windows 100%／150% 實際縮放視覺 QA 與結果記錄是完成條件；僅 `tk scaling` 模擬不足以代表已完成實機縮放驗收。Tk 不可用造成 skip 須列為未完成驗證。

## 交付與回復

以局部程式與測試隨既有桌面啟動方式交付，無 migration 或 feature flag。若需回復，僅回復此 change 介面相關改動，既有 Project 不須轉檔；目前工作樹的其他修改不在回復範圍。實作完成後，僅在 `docs/WORKFLOW.md` §6 補充摘要入口與明確套用的操作描述，不改寫 Domain／Solver／Architecture 長期規則。

## 尚待決定事項

無影響 spec、方案或任務順序的未決問題。最終字型度量、最小寬度及局部主要按鈕樣式，在 D4 的既有主題與視覺驗收條件內決定。
