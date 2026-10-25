# 千斤頂設定介面實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「現況與目標／不變事項」、本文件「實作前閱讀」、準備執行的單一任務組。
- **P1 實作前閱讀**：依下表閱讀對應的 [design.md](design.md) Decision 及 [delta spec](specs/support-jack-configuration/spec.md) Requirement；每組完成聚焦測試後再前進。
- **P2 需要時再讀**：成果確認對照 `docs/WORKFLOW.md` §6；數量／正規化對照主規格 `openspec/specs/support-jack-configuration/spec.md` 對應段落。Solver scoring、DXF／輸出規格本次可先跳過。

## 實作前閱讀

下文以 R1～R4 作閱讀索引，實際規格標題以 delta spec 為準：R1「主畫面必須以摘要提供單一千斤頂設定入口」、R2「設定表單必須依數量顯示完整目標欄位」、R3「設定互動必須保留完整套用與原正式資料」、R4「設定介面必須具備一致版面與鍵盤操作」。

| 任務組 | Proposal 段落 | Design Decision | Spec Requirement／重點 scenario |
|---|---|---|---|
| 1 摘要與入口 | 現況與目標、不變事項 | D1 | R1；三種摘要、切換／無選取、表格入口 |
| 2 緊湊表單 | 主要流程、In Scope | D2、D4 | R2、R4；初次第二欄空白、往返切換、鍵盤與版面 |
| 3 完整套用整合 | 不變事項、主要流程 4～5 | D3 | R3；非法、no-op、取消確認、stale、成功刷新 |
| 4 整合驗證 | Out of Scope、Impact | D1～D4、驗證策略 | R1～R4；全部 scenario 與原 scope |

動手前以目前工作樹重新讀取本組受影響函式，保留原有未提交修改；這不是重新探索全 repository 的任務。以下全部為待實作項目，本提案階段不勾選完成。

## 1. 主畫面摘要與單一入口

- [ ] 1.1 在 `main.py::_create_strut_tab` 將詳情兩個數值按鈕替換為「千斤頂配置」唯讀摘要及「設定…」，維持 Zoning 獨立、表格原欄位與雙擊入口；驗證 R1 的 `1/[2]`、`2/[2,4]`、`2/[2,2]` 三種顯示皆完整且無重複設定按鈕。
- [ ] 1.2 調整 `main.py` 的 `_load_strut_detail`、`_set_strut_detail_enabled`、選取清除及原 vars／widgets 使用點，讓摘要只讀正式 row；補充一般詳情儲存說明的千斤頂明確套用例外。驗證 R1 切換 A→B→無選取時無殘留摘要、入口正確停用，其他一般欄位仍可載入／提交／Esc 還原。
- [ ] 1.3 新增 `tests/test_support_jack_settings_gui.py` 的真實 Tk setup／callbacks cleanup，完成 1.1～1.2 及 `_begin_cell_edit` 兩個表格入口的行為測試；執行 `.\.venv\Scripts\python.exe -m unittest tests.test_support_jack_settings_gui -v`，確認摘要與入口案例通過後進入第 2 組。

## 2. 緊湊設定表單與草稿切換

- [ ] 2.1 在 `main.py::_open_strut_jack_settings` 建立左對齊 grid 表單、支撐編號、「1 支／2 支」單選、等寬目標 Entry、灰字短說明及右下取消／套用；加入 R2 開啟單／雙支載入與 R4 可見文案測試，驗證無初始空錯誤占位，欄位與標題符合 spec。
- [ ] 2.2 讓第二組標籤與輸入整列依數量隱藏／顯示，同次往返保留第二字串、初次增加時留空；加入 R2 對應測試，驗證切換及失焦不改正式 row、results、cache、dirty，隱藏列不占位或接受焦點。
- [ ] 2.3 收集草稿時依數量只取必要欄位；加入「2→1 套用後重開→2 第二欄為空」及保留本次第二草稿的 Tk 測試，驗證完整目標個數等於最終數量且無自動猜測／幾何範圍限制。
- [ ] 2.4 依 D4 加入局部按鈕強調、第一目標初始焦點、Tab／方向鍵／空白鍵與目標 Entry Enter 操作、Esc 取消、長文字換行及內容尺寸調整；測試 R4 隱藏欄跳焦點、Entry Enter 僅套用一次、取消鍵盤操作不誤套用，並重跑聚焦 GUI 測試通過。

## 3. 完整套用與既有成果流程整合

- [ ] 3.1 保留 `main.py` 的 `_commit_strut_jack_settings` → Application staging → `_commit_engineering_row` 路徑及 baseline 檢查；在新 GUI 測試加入 R3 空白／0／負數／小數／文字、row 改變／替換／消失及三種關閉入口，驗證拒絕／取消後正式 row、成果、cache、dirty 無本次草稿副作用。
- [ ] 3.2 加入 R3 重複與反序目標、直接 no-op、真正變更後摘要／表格更新，以及實際成果影響確認接受／取消的整合測試；確認取消成果確認保留可修正草稿，成功只沿既有採用流程一次更新，不自行新增結果失效邏輯。
- [ ] 3.3 正確區分當次 no-op 與先前取消狀態；新增「成果確認取消→草稿改回正式值→再次套用」測試，驗證不再次確認、正常關窗且 row／results／cache／dirty 不變。執行聚焦 GUI 測試與 `tests.test_support_plural_workflows`，確認 R3 保護條件通過。

## 4. 最終回歸、視覺驗收與實作核對

- [ ] 4.1 執行 `.\.venv\Scripts\python.exe -m unittest tests.test_support_jack_settings_gui tests.test_support_jack_configuration tests.test_support_plural_workflows tests.test_engineering_edit_gui tests.test_engineering_input_change_impact tests.test_presentation_module_boundaries tests.test_application_domain_boundaries -v`；確認介面整合、原資料契約與分層回歸通過，記錄結果，Tk skip 不視為 GUI 驗證完成。
- [ ] 4.2 在 Windows 實際 100%／150% 顯示縮放分別檢視主畫面三種摘要，以及單支、雙支、長支撐編號、驗證錯誤與取消確認後狀態；依 R4 確認對齊、焦點、換行、內容伸縮及 footer 可操作，記錄縮放、環境及截圖路徑至本 change 的 `verification.md`。如環境無法驗證，明列未驗證而不勾選完成；新增此文件時也須提供 P0／P1／P2 閱讀導航。
- [ ] 4.3 實作通過後在 `docs/WORKFLOW.md` §6 補充千斤頂摘要入口及明確套用的操作說明，保留原一次提交／成果影響語意；核對未改寫 Domain、Solver、Architecture、schema 或其他 UI 流程，文件描述與 R1～R3 一致。
- [ ] 4.4 執行 OpenSpec implementation verification，逐項對照 R1～R4 scenarios、D1～D4、tasks 及 proposal scope，並執行 `openspec validate polish-support-jack-settings --strict --no-interactive`；記錄完成項目與已知限制，確認只有本 change 授權的程式／測試／文件差異，不以規劃 artifact 存在取代實作驗證。
