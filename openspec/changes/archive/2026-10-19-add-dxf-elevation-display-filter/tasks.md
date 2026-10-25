# DXF 高程顯示篩選實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「不變事項」「決策狀態」；[design.md](design.md)「決策對照」D1～D6；下表本次 task group 對應的 delta Requirements。
- **P1 實作前閱讀**：開始每組前按下表讀直接相關原始碼與測試，不需重讀所有 specs。
- **P2 需要時再讀**：主 visibility／error-selection 規格及 Architecture §3.6、§6。可先跳過 Solver、材料、工程連接與匯出規格；本 change 不修改它們。

## 實作前閱讀

| Task group | Proposal／Design | 本 change delta Requirement | 直接相關程式／測試 |
| --- | --- | --- | --- |
| 1 | Proposal「現況與目標」「決策狀態」「目前整合基線」；D1、D3 | 高程以實際值單選篩選圖面；工程來源須使用可追溯的高程顯示投影 | snapshot／`source_member_catalogue`／`member_elevations.py` 的 resolved reading；`test_dxf_elevation_sources.py`、既有高程與 visibility 測試 |
| 2 | Proposal「主要流程」「不變事項」；D2、D3、D6 | 高程篩選須保留參考內容並組合既有顯示資格；工程來源／單選 Requirement；MODIFIED「工程構件與來源外框使用一致的角色篩選」 | `dialog.py` Preview 控制、member/source predicate、source style、snapshot 同步；visibility／layout tests |
| 3 | Proposal「主要流程」§3～4；D4、D5 | 跨高程定位只暫時顯示目前對象；高程切換與更新須保持互動及生命週期一致 | `dialog.py` overlay／hit stamp／hover／fit／scheduler；`preview.py` 與工具相關測試 |
| 4 | Proposal「不變事項」「決策狀態」；D2、D5、D6 | 高程顯示不得改變任何清單或工程狀態；互動及生命週期 Requirement | 既有清單／偏好／Pause／Resume 的測試入口，只觀察、不改其行為 |
| 5 | Proposal scope；全部相關 Design／delta Requirements | 六項新增與一項修訂 Requirement 的完整驗收 | 本文件測試命令、規劃與實作差異、Architecture／Workflow 對應段落 |

共同限制：所有清單維持原樣，既有或後續其他 change 不是改動清單的授權。保留工作樹的既有變更。每組完成先跑該組 focused tests，通過後再進入下一組。不得以修改清單、Domain／Solver 或放寬斷言解決篩選問題。

## 1. 建立純高程顯示投影

- [x] 1.1 依 D1 在 DXF Preview 內部建立小型型別化單選／純投影 helper（可用 `dxf_import/preview_visibility.py`），只讀目前構件、`source_member_catalogue` 與 snapshot 的 resolved 高程，不另解 `source_bindings` 或用 fresh context 補零；新增 `tests/test_dxf_preview_elevation_filter.py` 驗證全部／未設定／exact、catalogue-only 有效值、正負零、舊檔／續作缺值、精確相等、排序去重、個別例外及 requires_review，且資料不被修改。（單選 Requirement）
- [x] 1.2 依 D3 先以合格來源候選、再以目前構件的明確 provenance 建立顯示索引；用獨立來源、共用 paired Beam、只存在清冊的有效來源、無對應來源、歷史記錄與 canonical／alias 改值分離測試，確認無效候選不向較大 owner 借值、來源聯集不帶出其他軸線，也不按圖層／幾何／ID 格式猜配。（工程來源 Requirement）
- [x] 1.3 執行新純投影測試及 `test_member_elevation.py`、`test_dxf_member_elevations.py`、`test_dxf_elevation_context.py`、`test_dxf_elevation_sources.py` focused regression，記錄命令與結果，確認重用正式 reading，不新增 Tk／Workflow mutation、連接判定或 package-root API 依賴。（D1、D3）

## 2. 接入 Preview 控制、基礎構件與來源

- [x] 2.1 依 D6 在 `dialog.py` 既有 Preview 顯示控制旁增加獨立精簡高程列與唯讀單選，不改原角色列或任何清單；新增 fake-widget 測試，驗證預設全部、完整選項、數值／文字分離、角色收合時仍可選取及原角色摘要不變。（單選／互動 Requirement）
- [x] 2.2 依 D2 將共用 predicate 接到 `_member_is_base_visible()`／member style、標籤與診斷樣式，保留 Column、連續壁、輔助線原開關；新增交叉測試，確認高程與角色取交集、全部顯示／隱藏不重設高程、不復活 excluded／ignore 內容。（參考內容 Requirement）
- [x] 2.3 依 D3 同步 `_visible_preview_source_geometry()`、source text 與 `_update_source_layer_visibility()` 的實際 Canvas state；新增測試證明外框／文字與工程圖面一致、共用來源只出現一次、角色／外框切換不能重新開啟非匹配來源。（工程來源 Requirement）
- [x] 2.4 在原 snapshot 採用／Preview projection 路徑刷新選項、來源索引及 scene，不改工程命令或其清單流程。測試 canonical 改值、來源明確分離／重整合、批次設定、來源排除、changed-source recovery、未設定轉有效值及 exact 零匹配保留；幾何／清冊／ID 改變後移除舊來源圖元、標籤與命中，必要時由原 scheduler 合併 `FULL_SCENE` 的純 Preview render，不借道 `_refresh_result_views` 新增清單刷新。取消／失敗不改正式狀態或選值。（D3、D5／單選／互動／清單不變 Requirement）
- [x] 2.5 執行新高程顯示測試與既有 `test_dxf_preview_visibility.py`、`test_dxf_review_layout.py`，確認所有角色、兩組圍令、外框、摘要與原工作區契約維持；逐項驗證 MODIFIED Requirement 的四個原 scenario 在適用高程前提下仍成立，並補角色／外框皆開但高程不匹配時全隱藏、切回全部恢復原效果的案例。（D2、D3、D6／MODIFIED 角色與外框 Requirement）

## 3. 接入跨高程定位與一致的圖面互動

- [x] 3.1 依 D4 只在 Preview overlay 路徑支援被篩掉的選定構件與原 focus 來源；對 `associated::` overlays 另套關聯對象自身高程，更新時清除舊提示。測試選定支撐不帶出其他高程 Beam、關聯 Column 仍按原參考規則、切回全部保持原關聯效果，解除／切換選取清除前一例外；不改清單 handler、不自動切高程。（跨高程定位 Requirement）
- [x] 3.2 依 D4、D5 更新來源命中 stamp／失效與工程 hit lines／hover，使實際高程變更即使 result identity 不變也能失效；在 Preview 投影遮蔽不再可見的 `hovered_component_id` 高亮與 component tooltip，不改清單 hover 或靠新 mouse-motion 才清理。測試滑鼠未移動時舊提示當次消失、合法選取高亮仍保留、隱藏不可命中、聚焦來源與工具候選命中優先序不變。（跨高程定位／互動 Requirement）
- [x] 3.3 將可見內容查詢與明確 fit 連到相同投影；以固定 viewport 測試切換保留 zoom／pan、明確 fit 只含可見與必要定位內容，零可見內容不失敗。（互動 Requirement）
- [x] 3.4 依 D5 在目前 scene 仍有效時，以原 scheduler 的 `COMPONENT_LAYER` 與必要 `TEMP_LINE` 刷新 Preview，利用工程層既有 overlay 更新；scene 因已提交工程修改過期時，走 2.4 的純 Preview 完整投影。不由顯示高程回呼發送 `COMPONENT_SELECTION`、`CANDIDATE_SELECTION`、`HOVER`、`CANDIDATE_LAYER`、`TREE_SELECTION` 或 `DETAIL_PANEL`。測試來源 state、關聯與 member hover 更新，active tool／合法候選／暫時提示／Escape 保留，不新增清單／面板更新；與真實選取 flags 合併時原事件仍處理一次。（D5／跨高程定位／清單不變 Requirement）
- [x] 3.5 執行高程顯示／visibility 及對應 Review 工具 focused tests，覆蓋繪製、來源 state、標籤、命中、hover、fit 的同一案例，避免只測單一 predicate。（D4、D5）

## 4. 驗證清單不變、工程隔離與 session 邊界

- [x] 4.1 在既有 fake／整合測試中捕捉所有清單的 rows、欄位、排序、既有篩選、selection、hover tags、scroll 與布局，切換全部／未設定／exact 並完成 idle flush 後逐項比對；分別 spy `_rebuild_candidate_tree`、`_update_candidate_tree_rows`、`_sync_tree_selections_from_state`、`_sync_candidate_tree_hover`、`_update_selected_member_panel`、`_update_candidate_detail_panel`，驗證隔離高程切換零新增呼叫且不新增編輯提交。另以合併真實選取／工程事件及原 FocusOut 提交比較原流程仍執行一次，不用阻止原事件換取零副作用。（D5／清單不變 Requirement）
- [x] 4.2 對隔離的純顯示切換比對正式高程、result、清冊、綁定、ReviewItems、確認、問題 severity／blocking、完成資格、dirty 與保存 payload；隱藏 blocker 仍阻擋，篩選不呼叫辨識、mutation 或 Solver。另驗真實高程命令可依現行規則重建關係／確認與診斷，filter 只消費採用結果、不撤回新工程狀態，也不把目前單選值傳入連接或候選演算法。（清單不變 Requirement）
- [x] 4.3 依 D6 新增 session lifecycle 測試：同 session Preview 隱藏再開保留選值，Pause 後 memory／disk Resume 都預設全部；舊缺值與 changed-source requires_review 不被顯示投影補零，合法 owner／來源查詢沿既有恢復規則。高程選值不進本機 preference／paused／Project，原角色及外框偏好仍按原時機保存。（互動 Requirement）
- [x] 4.4 在實際 Tk Preview 的 `640×480` 最小尺寸驗證收合／展開、高程下拉及原控制可操作、Tab 導覽與全域按鍵不變，並以兩高程加背景／問題案例確認清單完全不變與跨高程定位；記錄驗證步驟與可重現證據，不提高最小尺寸。（互動／清單不變 Requirement）

## 5. 回歸、文件與完成度驗證

- [x] 5.1 執行下列 final regression，記錄命令、測試數、結果及任何限制；先修正本 change 的 regression，不修改無關工程規則或清單。範圍包括 DXF Preview／Review／工具／高程、module boundaries 及主預覽隔離。（六項新增與一項修訂 Requirements）
- [x] 5.2 實作驗證後在 `docs/ARCHITECTURE.md` §6 與 `docs/WORKFLOW.md` DXF Review 段落最小補充 Preview session 高程顯示 state／操作，不把未實作行為寫成既成事實；確認 Domain、Solver、schema 與其他 change 文件無需修改。（Architecture Alignment／D6）
- [x] 5.3 執行 `openspec validate add-dxf-elevation-display-filter --strict`，並用 OpenSpec verify workflow 對照 proposal scope、七項 delta Requirements、D1～D6 與實際證據，確認 MODIFIED 與 ADDED 合併後一致、不存在清單變更、未測行為或擅自擴張；只在實作／驗證完成後勾選對應 tasks。（OpenSpec implementation verification）

Final regression commands（PowerShell，repository root）：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_dxf_preview*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_dxf*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_member_elevation*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_project_member_elevations.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*boundaries.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_main_preview_popout.py" -v
openspec validate add-dxf-elevation-display-filter --strict
```

第一條是進入 final regression 前的 focused gate；若同一版本已通過且沒有後續變更，不需為記錄而重跑。`test_dxf*.py` 已包含新高程來源／綁定與關係測試，其餘依 scope 完成一次。先讀 proposal「目前整合基線」，若前置 change 已同步／封存則沿其最新主規格，不覆寫前置實作或回復舊高程無工程用途的限定。Checkbox 只在相應實作及驗證完成後勾選；驗證結果與既有失敗另記錄於本次 verification report。
