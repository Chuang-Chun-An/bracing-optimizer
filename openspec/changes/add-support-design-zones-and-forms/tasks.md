# 支撐設計分區與型式實作任務

## 閱讀導航

- **P0 現在必讀（2 項）**：[proposal.md](proposal.md)「快速摘要／In Scope／Out of Scope」及本頁「實作前閱讀」。本頁未勾選項目都是後續實作，規劃完成不表示功能已完成。
- **P1 實作前閱讀**：各任務組對應 design Decision 與下表 spec Requirement；只讀即將處理的模組及測試。
- **P2 需要時再讀**：背景計算、shared 保存與舊檔邊界見 design D5～D7；Review 來源／保存見 D9。Waler 搜尋、舊檔轉換、新輸出欄位可先跳過。

## 實作前閱讀

下表的「設定／impact／lifecycle／validation／保存」分別指本 change `specs/` 下 `support-design-zone-settings`、`engineering-input-change-impact`、`partial-result-lifecycle`、`main-project-validation`、`project-schema-compatibility` 的 spec.md。

| 任務組 | Proposal 段落 | Design | 必讀 Requirement |
|---|---|---|---|
| 1 模型 | 現況與目標、不變事項 | D1、D7～D8 | 設定「分區與型式必須有明確關係」「專案模式必須以設定區塊明確分流」「辨識寬度與設計寬度必須分開呈現」；保存新設定條款 |
| 2 交易與引用 | 主要流程、In Scope | D3、D6、D9 | 設定「設定引用與刪除必須保持一致」「設定必須以完整草稿一次套用」「只有正式且無阻擋錯誤的支撐能加入分區」 |
| 3 材料成果 | 快速摘要第 5 點 | D4 | 設定「材料變更必須同步既有成果」；impact 修改條款；lifecycle「材料同步不得偽造重新計算結論」 |
| 4 分區成果 | 現況與目標、主要流程 | D5 | lifecycle「設計分區變更必須保留每個方案的身分與布局」；保存完整 shared 條款 |
| 5 介面與輸入 | 主要流程第 1～7 步 | D1～D3、D8～D9 | 設定雙入口／雙清單、加入資格、兩種寬度、相同材料來源及模式分流條款 |
| 6 計算與驗證 | 不變事項、Out of Scope | D6、D8～D9 | validation 新增條款；lifecycle 背景計算及材料狀態；設定寬差非阻擋 |
| 7 保存整合 | In Scope／Out of Scope | D7、D9 | 保存全部 delta，特別是 legacy 編輯模式與 Review 往返；設定「Review 設定必須隨正式匯入交接」 |
| 8 完整驗證 | 全頁 scope 與重新評估條件 | Architecture Alignment、風險與取捨 | 各組涉及的 scenarios；主規格既有 boundary／solver regressions |

實作依第 1～8 組順序推進，每組先完成其 focused tests。第 2 組建立交易骨架與基本取消／過期／原子性契約；完整換料及改派效果分別於第 3、4 組實作，兩者完成後才執行 4.5 的 Project 交易整合測試。第 5 組 GUI 流程測試使用明確建立的 v1／已採用 Project 測例；真正 Review→Project 附加／取代與保存串接於第 7 組驗證，第 8 組再跑完整 GUI 往返。

## 1. 設定模型與單一資料來源

- [x] 1.1 建立共用不可變設定值與純驗證，Application 提供 resolver／ProjectDataModel ownership，Review 使用純 contract 不依賴 Main；以 `test_support_design_settings.py` 驗證同名型式不合併、多區引用、分區重名拒絕、form_id 未選與未知引用不同。
- [x] 1.2 保留 Strut row shape；僅有效 v1 以 Zoning 作唯一 membership、material_spec 作受控投影，legacy 保留逐支欄位；測試 v1 未分區／未選型式顯示空白、型式材料空白可解析、row 投影矛盾被拒絕，不建立第二份 member_ids。
- [x] 1.3 在新專案建立／clone／資料替換邊界明確區分有效 v1、缺區塊 legacy 與不合法區塊；測試所有新專案含手動建立空 v1、載入 legacy 不補區塊、空 v1 不等於 legacy、deepcopy 不共用清單，不自動推導舊 rows 或變更現行五種 table contract。
- [x] 1.4 把既有 HxB 平面寬度解析抽至共用 pure helper、保留 DXF 原入口委派，加入具名 1 mm 比較與 immutable match／mismatch／not_comparable projection；測 H400×200→200、差值恰 1／1.1 mm、未取整比較、空白／無法解析／非有限值，既有材料辨識測試維持。

## 2. 設定草稿交易與引用管理

- [x] 2.1 以 support_design_editing 建立 Project 設定編輯 prepared outcome 的驗證／提交管線，先驗證最終清冊及批次 membership；在 `test_support_design_editing.py` 覆蓋基本取消、關閉、no-op、staging failure、過時 baseline 皆無正式副作用，Main 不經 Review command 提交。具體換料／改派成果 effects 依第 3、4 組接入，完整整合驗收留到 4.5，不在本組預先實作後續行為。
- [x] 2.2 擴充 MaterialSpecEditing 的型式引用計數、材料定義改名及刪除／改用途保護；在 `test_material_spec_editing.py` 驗證無分區使用的型式仍算引用、用途隔離、同用途 rename 同步 forms／rows／成果且不誤改 Waler。
- [x] 2.3 實作分區／型式改名及引用中刪除保護，按最終草稿判定是否仍有引用；測試重名分區、空名稱、刪除被引用設定被拒絕，純型式改名不改材料／布局／時間。
- [x] 2.4 接既有成果影響確認、dirty、snapshot 及 projection guard；在 `test_project_state_transactions.py`／新交易測試覆蓋確認取消、較新成果、提交前失敗與提交後 UI failure，驗證新舊狀態不混合。
- [x] 2.5 在 DXFReviewWorkflow／純 design_zones helper 建立正式 Strut 加入資格及 source-bound assignment，snapshot 只讀投影；新增 `test_dxf_review_design_zones.py` 覆蓋 recognized 且無 error／critical 即可加入，未人工確認／別處有錯／一般 warning／缺寬度仍可，歧義／排除／阻擋者不可，命令提交重新檢查。
- [x] 2.6 以 Review revision／fingerprint stage 並一次提交兩頁設定，重新辨識／排除／復原後重驗資格，已指派但失效者保留待處理且可移出；測 source 身分重綁、同編號不同來源不繼承、過期草稿拒絕，子視窗確定／取消均不提前修改 Current Project，不假造人工確認。

## 3. 換材料保留布局並同步成果

- [x] 3.1 對所有受影響 Support plans 同步目前材料，重用既有 material lookup 與 layout validator 更新材料相依 issues；新增 `test_support_design_result_changes.py`，覆蓋甲→乙保留 pieces／Jack／Gap／接點及 3000 mm 不可用問題，不呼叫搜尋。
- [x] 3.2 覆蓋人工／自動／未知來源、隱藏及多個成果容器，保留逐支來源、可見性與時間；測試所有版本皆同步規格，材料摘要只統計原可見版本但改用新規格。
- [x] 3.3 完成材料問題恢復、空白 fallback、非空無料長及雙 Jack 可購買隔離 Steel 的相依檢核；測試甲→乙→丙不殘留舊材料問題、不清其他 Jack／必要接點問題，不把未知檢核猜成合法。
- [x] 3.4 在工程修改 planner 加僅有效 v1 適用的窄範圍保留例外及歷史評分投影；在既有 engineering／plan editing 測試驗證同次長度、柱位、端型或 shared 修改仍按原政策處理，材料同步不偽造新分數／時間或搜尋穩定；另以相同甲→乙操作對照 legacy 逐支換料仍按原材料變更政策清除成果。

## 4. 分區改派、改名與完整雙路保留

- [x] 4.1 按穩定 zone id 原子改名 rows、結果 scope／keys 及明確正式引用；測試多方案、可見性、來源、判定保留及 key 碰撞整筆拒絕，歷史 diagnostics 原文不替換。
- [x] 4.2 實作批次 membership 搬移與未分區保留，依原來源＋目標分區分開容器；在 `test_engineering_result_lifecycle.py`／新成果測試覆蓋多來源同支不覆寫、不任取第一個，原／新區整體判定失效且保留每筆排列。
- [x] 4.3 增加選用 retained_design_source v1，擴充全結果 shared 完整性檢查；測試僅改派一 lane 可保留兩 lane、按原來源跨容器驗證，缺 lane／混合來源／重複引用／piles 矛盾仍拒絕。
- [x] 4.4 驗證雙路跨區後手動修回同區及單支／人工 Editor 的讀取行為；測試未修前只有提示並阻擋計算，修回不刪布局、不任選方案、不產生 lane 副本，保留每個原方案身分。
- [x] 4.5 第 3 組與 4.1～4.4 完成後，新增 Project 設定服務整合測試（Main 提交契約，原 2.7）：以已採用的 v1 Project 測 T01 材料甲→乙同步所有既有成果、建立分區並改派皆走同一 prepared outcome／成果確認／snapshot 與 cache 政策；覆蓋取消、過時草稿及失敗原子性，歷史 Review 設定不變、所有正式 Strut 可加入，不依賴尚未完成的 GUI 或第 7 組匯入串接。

## 5. Review／Main 雙入口、同頁左右清單與寬度面板

- [x] 5.1 在共用 Presentation 建立同一個兩頁模態視窗元件及純驗證，注入獨立 Review／Project adapter 與各自草稿；測預設頁、重名型式識別、材料可空白、兩頁共用草稿、Review command 只改 Review、Main Project 交易只改 Project，取消皆不提交且無共享可變狀態。
- [x] 5.2 在分區頁直接加入左右清單、搜尋、多選及中間箭頭：Review 左側限具辨識資格者，Main 左側接受所有正式 Strut（含手動／CAD，無 DXF 辨識 gate）；右側可查看／移出失效既有指派。測跨區／未分區移入、清空、搜尋及切區保留草稿、無選取不動作、單 lane 不帶 partner、無另開視窗或額外未指派專區。
- [x] 5.3 保留 `dxf_import/dialog.py`「高程」右側入口，並在 Main「工程配置 → 支撐」工具列「單支支撐配置」左側新增「設計分區與型式」；以 Review／Main GUI 與 layout 測試驗證同元件、正確資料來源、按鈕順序、focus／關閉守衛、v1 Review 未人工確認仍可操作，以及 legacy Main 隱藏入口、Review 新入口停用並提示需建立新專案但不阻擋原匯入、空 v1 Main 顯示入口。
- [x] 5.4 在有效 v1 的手動／DXF／CAD adoption 邊界採相同材料來源；測手動／CAD 新增留白、DXF 明確設定被帶入而未指派者留白、幾何更新保留原區，不能用新支撐預設沖掉 Review 歸屬；legacy 仍沿原逐支輸入，原始辨識材料／來源寬度 metadata 不被覆寫，不新增第二次匯入流程或隱含 legacy 升級。
- [x] 5.5 調整 DXF 支撐資訊面板：DXF 資訊顯示程式辨識寬度，工程資料顯示分區／型式／材料／唯讀設計寬度及黃色兩值／差值；Main 僅在能可靠對應目前 Strut 的 DXF 來源寬度存在時比較，無 DXF／缺來源顯示無法比較。測 350 對 400、恰 1 mm、缺值／空材料、切區刷新及不猜綁來源，不改來源幾何或其他構件寬度行為。
- [x] 5.6 有效 v1 的 Main 分區下拉與唯讀型式／材料沿同一 resolver；開啟管理入口前沿既有整筆工程草稿三選守衛，提交走 support_design_editing 的成果確認與 Project 交易。在 `test_main_project_editing.py`／GUI 測試覆蓋三種選擇、確認取消、目前材料一致、snapshot／cache 效果，以及 completed Review 不被當成目前歸屬或同步對象。
- [x] 5.7 新增匯入後 Main GUI 流程測試：開啟共用兩頁視窗把 T01 材料甲→乙並確認成果同步；另建立分區、左右箭頭改派並確認 Project 歸屬更新／布局保留／舊新區判定失效，Review 歷史設定均不變；驗證取消與重新開啟呈現正式 Project 設定。
- [x] 5.8 新增無 DXF 手動新專案 GUI 流程：空 v1 顯示 Main 入口、所有正式 Strut 可選、建立型式與分區並指派、寬度顯示無法比較；補齊原工程必填值後能依分區計算，不依賴 Review 或 DXF metadata。
- [x] 5.9 新增 legacy Main 編輯測試：無設定區塊載入後入口隱藏、Zoning 可自由輸入、material_spec 可逐支編輯，換料仍觸發原成果清除；儲存重開保持此模式，不誤套 v1 唯讀／分區清冊 gate 或材料保留例外。

## 6. 求解準備與成果投影整合

- [x] 6.1 僅對有效 v1 整合 project_checks／readiness／builders 的新設定解析及範圍，保留空材料 fallback；在 `test_project_validation.py`、`test_solver_input_builder.py` 覆蓋未選型式與空材料不同、其他區未準備不擋本區、無料長沿原 gate，legacy 沿原 Zoning／逐支材料驗證且不新增型式 gate。
- [x] 6.2 將雙路跨區提示接主畫面驗證及所有既有計算 gate；測試訊息包含兩 IDs／分區、重複驗證唯讀、不自動選區、不允許不同區同型式繞過，方向 5°／排序 1 mm／Jack 500 mm 邊界及高程政策不變。
- [x] 6.3 更新有效 v1 的成果樹、詳細資訊、材料摘要、人工編輯及既有合法性投影，統一顯示新材料問題／整區需重算／歷史分數；在 `test_project_results.py`、plan editing 及既有 Excel／DXF regression 驗證資料來源一致、legacy 沿原政策，不新增輸出欄位或門檻。
- [x] 6.4 在 `test_solver_dialog_operation_gate.py` 與 candidate-cache 測試覆蓋有成果 effects 後舊 callback／cache 不可回寫、無 effects 保留原政策，cache 命中 clone 使用目前材料；核對首次單支計算 change 的實際合併狀態，不重定義其入口資格。
- [x] 6.5 在 Review confirmation／完成匯入及 Main 計算 gate 測寬差黃色 warning 不阻擋、不改 verdict／來源／時間，與 error／critical、實際料長不符明確分開；人工確認的既有最後 gate 維持，不因可加入而自動通過。

## 7. 新資料保存與整合往返

- [x] 7.1 在 ProjectService／persistence 寫讀選用 support_design_settings v1 與 retained_design_source v1；在 `test_project_persistence.py`／`test_project_service.py` 覆蓋新資料 Save／Save As／Open、重名型式及未完成設定，所有新專案含手動建立的空 v1 必須保存且不可省略，版本 4 與 row contract 不變。
- [x] 7.2 驗證材料 invalid 成果、暫時跨區雙路及多來源保存往返；測試 loader 不執行 evaluator／Solver、不改 saved verdict／時間、未知版本／矛盾引用／半組或 stale piles 整筆拒絕。
- [x] 7.3 對無新區塊的 legacy 執行載入／clone／編輯／Save／Save As／Open 測試，確認區塊持續缺省、不建型式、不轉換逐支材料、不改 seeded projects，保留自由 Zoning／逐支材料及原換料清除政策。另驗首次匯入／恢復原 paused Review 後附加或取代仍走原材料／rows／成果政策，不新增 Project／Review 清冊；明確測 present null／格式錯誤／未知版本及 legacy 與非缺省新 Review 設定矛盾被拒絕，不回退 legacy，也不加入 migration。
- [x] 7.4 擴充 Review 選用設定序列化／恢復與來源重驗；在 `test_dxf_review_workflow.py`／recovery 測暫停保存恢復、未人工確認指派、來源失效待處理、同名重編號及相容來源恢復不猜綁定，warning 由當前資料重建、不存第二份寬度真相。
- [x] 7.5 在 ProjectService 依 D9 及設定 spec「首次匯入必須依附加或取代交接清冊」完成 v1 的一次性交接：DXF port 同次構件 mapping 加上 form／zone ID 對照，附加保留原清冊／歸屬、撞號另配並同步全部引用、分區 trim／casefold 重名停止交接；取代採用完整 Review 清冊／構件、不殘留舊清冊，兩者保留材料定義／庫存及原整批匯入成果政策。提交前重驗 Project baseline／Review revision／來源及所有 mapping，不回寫 Review，不隱含升級 legacy。
- [x] 7.6 在 `test_project_service.py`／DXF 整合測試覆蓋 T01 同 ID 不同材料、分區 ID 撞號且型式同名同規格、重新配置不占用本批其他 ID、附加保留人工／CAD 支撐設定、分區名稱重複後回 Review 改名重試、取代移除使用中及未使用舊清冊。另測正式 Strut ID 重編仍正確指派、未指派不新增全圖分區 gate、失效指派不丟棄、取消／mapping 失敗／過時 baseline 原子拒絕且不耗正式 ID，修正後可重試；使用 7.1 的保存管線驗證 Project 新 ID／引用與 Review 原 ID 各自 Save／Save As／Open 往返、不再次映射、取代後不復活舊清冊，以及 Main 後續換料／改派不改寫 Review 歷史。

## 8. 回歸、文件與完成度驗證

- [x] 8.1 各組 focused tests 通過後，執行 Application／Presentation／DXF boundary tests，以及支撐 solver、shared、Jack、required-joint、material-ratio、cache 與單支採用回歸；比較同一解析後 Solver input 的候選／分數／間距結果，確認未改 seed、權重、候選數、束寬或搜尋階段。
- [x] 8.2 用 Tkinter 實際從 Review 高程旁與 Main 單支支撐配置左側開啟同元件，驗兩份資料不互同步、左右清單與各自資格、寬度比較／無法比較、黃色提示、同名型式、取消、Main 三選守衛／成果確認、Review 暫停恢復及匯入；涵蓋 Main 先建設定再首次附加／取代、分區重名退回 Review 修正後重試、匯入後換料與改派、無 DXF 新專案分區計算、legacy 原編輯與匯入／新入口狀態及雙路跨區修回，記錄標準視窗尺寸可操作，不以 widget 存在替代流程驗證。
- [x] 8.3 功能驗證後局部更新 README、DOMAIN、ARCHITECTURE、WORKFLOW、SOLVER 的雙入口、獨立 ownership、寬度／1 mm 非阻擋警告、僅 v1 材料保留例外及 legacy 原行為；核對沒有把舊專案導入／新輸出或第二次匯入寫成已完成，也不修改其他 change。
- [x] 8.4 執行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` 與 `openspec validate add-support-design-zones-and-forms --strict`，記錄失敗與環境限制，不刪測試或降低無關 assertions。
- [x] 8.5 使用 openspec-verify-change 對照 proposal scope、五份 delta specs、design 及全部 tasks，確認雙入口、模式分流、工程邊界、交易、保存及 UI 證據齊全後才標完成；本任務不自動 archive 或實作舊專案 migration。
