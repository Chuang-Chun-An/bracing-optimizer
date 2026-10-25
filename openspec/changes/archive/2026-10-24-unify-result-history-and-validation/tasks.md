# 實作任務

## 閱讀導航

- **P0 現在必讀**：proposal「快速摘要」「不變事項」與下表本組閱讀項目。所有 checkbox 代表尚未實作，不因規劃完成勾選。
- **P1 實作前閱讀**：依序完成第 1～9 組，所屬 spec Requirements 與 design Decision 必讀。
- **P2 需要時再讀**：第 10 組回歸／長期文件；可先跳過其他組的 UI 與 exporter 細節。

## 實作前閱讀

| 組 | Proposal | Design | Spec Requirements |
|---|---|---|---|
| 1 | 現況與目標、Impact | D1、D7 | 歷史「每次成功加入」「原子性」；schema「歷史格式」「結構與工程分離」 |
| 2 | 主要流程 4～5、不變事項 | D2、D3 | 結果驗證全篇；高程「全案驗證與所有計算入口」例外 |
| 3 | 主要流程 1～2 | D1、D4 | 歷史「加入直接勾選」；global／RC／single-support 採用 deltas |
| 4 | BREAKING、相依與取代 | D4 實際 call-path 表、D8 R1／R2 | 工程影響、高程修改、lifecycle runtime、設定成果政策取代 Requirements |
| 5 | 人工覆寫及刪除決定 | D5 | 兩個 editor deltas；歷史「人工確認覆寫」 |
| 6 | 單支圍令 Before／After | D5、D3 | single-waler-candidate-selection 全篇；single-support session／baseline |
| 7 | 雙頁籤與改勾提示 | D2、D5 | 歷史「結果頁」「切換方案」「整批選用」 |
| 8 | 保存相容範圍 | D7／D7.1、D8 R3 | schema 全篇，尤其 retained_design_source v1 適配；歷史「刪除」與 typed 改名 |
| 9 | 附狀態允許匯出 | D6 | result-validation 輸出、Excel／DXF deltas |
| 10 | 全頁 scope 核對 | D8、D9、風險 | 已實作 delta scenarios，不需讀無關 specs |

## 1. 正式成果模型與結構契約

- [x] 1.0 在修改任何既有成果路徑前，以現有 `SupportDesignMaterialChangesTests.setUp/change`、`SupportDesignRegroupingTests.setUp/shared/prepare` 及 `SupportDesignRoundtripTests.payload` 凍結 schema 4 舊格式 fixture（D7.1／R3）；驗證包含 `support_design_settings` v1、材料問題、跨區 shared、四個拆分容器／兩個不同 set_id、hidden／manual 來源，並通過原 serializer／contract。此為後續 8.6～8.8 的固定舊輸入，不用改接後的 prepare 假造舊格式。
- [x] 1.1 在 `ProjectResultModel` 建立單一 plan／batch／selected／latest-validation contract（D1、D7）；新增資料模型測試，驗證同構件多歷史、唯一或零勾選、相同排列不同事件保留、同事件重送冪等及壞引用拒絕。
- [x] 1.2 保存 Support／Waler 完整 actual pieces（含已選尾塊），提供唯讀舊形狀 adapter 並將 mutation 集中 Application（D1）；以 `test_project_results` 與新增契約測試證明沒有可獨立漂移的第二份 visible／排列來源。
- [x] 1.3 在 `support_result_contract.py`／新歷史 contract 分開結構與目前工程相容性（schema delta）；測試 stale piles／group／JackCount／RequiredJoints 可保留，NaN、壞 piece index、未知 owner／plan／batch 仍拒絕，不能為保留歷史降低內部一致性 assertion。

## 2. 統一結果驗證核心

- [x] 2.1 實作 Application 驗證 snapshot／freshness／latest result（D2），以 `test_result_validation` 覆蓋兩個觸發、穩定 issues、過時完成丟棄、規則版本過時 pending 與非預期錯誤不發布部分綠燈。
- [x] 2.2 建立窄的目前工程 context 解析，重用 source contribution／高程／材料來源（D3）；測試無關缺值不掩蓋可評估構件、必要關係未知不得通過，原搜尋／Editor 全案 gate 保持。
- [x] 2.3 固定 Support pieces 呼叫既有 evaluator，收集所有 Jack／Shim／接點／料長／Gap／高程問題（result-validation 各方案）；用現有 `test_plan_editing`／Jack／RequiredJoints 邊界案例證明不改排列、不以 targets 作人工 hard constraint。
- [x] 2.4 固定 Waler actual tail 與 Steel 順序，重用共用工程核心的純檢查，必要時窄化拆出 tail validator（D3）；以 300 mm 等號、小數 5700.4 禁接點、料長與新長度需換塊才合法的案例，驗證不偷偷換尾塊，automatic／manual 原 score 相容。
- [x] 2.5 從當前所有分區幾何及唯一勾選重建完整組合（D3），測試 499.9／500、多 Jack 全 pairs、跨 local region、shared 全 physical lanes、signed direction／5°／tie／numeric-unresolved、跨區不比，沿原規則不改權重。
- [x] 2.6 實作 completeness／known violations 分離（驗證缺失規格），測試 B 存在未勾時不 bridge A–C、hidden 歷史不補 B、一個完整 unit 無 pair 為不適用、缺失與其他違規同時顯示，刪 B 後才依新幾何建鄰接。

## 3. 所有計算入口統一追加及直接勾選

- [x] 3.1 修改 `stage_single_waler_result`／Main 採用為單一明確選中案，保留舊 global／single／manual（歷史、候選 specs）；更新 `test_waler_global_apply` 中 Top 5 全加入／重跑覆蓋案例為只新增一案並選用，保留 failure assertions。
- [x] 3.2 分區支撐成功採用改新增整批，涵蓋各 member 新案直接勾選（D1）；以 `test_project_results`／新增 history integration 驗證同區兩次各保留、區外不動、錯誤不留半批。
- [x] 3.3 全域圍令成功自動新增批次並選用，移除破壞性覆蓋確認及 RC history cleanup（global／RC deltas）；更新原相關測試，保留 registry／ACK、atomic commit 與 UI failure 保留新 state 的驗證。
- [x] 3.4 單支支撐採用改成追加目標／完整 shared，移除替換容器選擇及相同排列新計算 no-op（single-support delta）；測試首次、重算、原 hidden 目標直接勾選、同排列另次保留、neighbor snapshot stale 與重送冪等。
- [x] 3.5 在四類成功 adoption 後統一排程一次完整驗證（D2），用 spy 證明每事件只有一次、預覽／零候選／失敗不觸發；驗證失敗仍保留成功新增方案與勾選。

## 4. 工程修改保留、刪除清理及執行守衛

- [x] 4.1 將 `engineering_input_editing`／`engineering_result_changes` 的逐欄刪方案改整份 pending，保留草稿驗證與 typed 改名（D4）；更新 `test_engineering_input_change_impact`／`test_engineering_result_changes`，驗證長度、柱梁、端型、材料、高程、雙路與分區均保留所有歷史／選用，取消／no-op 全不變。
- [x] 4.2 接通 MaterialSpec／庫存、CAD、Main 完整 draft 與已實作分區設定的成果 adapter（D4 call-path 表、D8 R2）；包含 `_commit_support_design_edit`、`SupportDesignEditing.prepare/_prepare_results` 與 `EngineeringInputEditing.prepare` 的 v1 分支，測試全部只進統一保留／pending API，不隱式全驗、不 table-wide reset，備註與純改名保持驗證。
- [x] 4.3 真正刪除構件時列全部歷史範圍，原子刪 plan／selected／validation 並修剪 batches（歷史刪除規格）；測試取消、確認期間新增方案、空 batch 移除、同 ID 重建無歷史、刪一 lane 不刪存留 partner。
- [x] 4.4 保留全量 Solver stale／合作取消／兩類 cache 清空及 ACK／projection guards，觸發依 pending effects 接續（lifecycle delta）；執行 cancellation／operation gate／CAD integration 測試，驗證 listener 失敗不部分 commit、晚到 worker 不新增歷史或 cache。
- [x] 4.5 移除一般修改的成果清除確認，保留未提交草稿三選守衛及真正刪除確認（工程影響規格）；GUI 測試有效修改只出現常駐待驗證，失效資料仍可依既有編輯／保存規則處理。
- [x] 4.6 移除 `stage_design_result_changes` 執行 `sync_design_materials/_sync_material` 的 mutation 旁路，保留現有 resolver／row 材料投影及純摘要責任（D4、材料變更 delta）；改寫 `test_support_design_result_changes.py` 的舊立即 issue 重驗預期，證明改材料／可用料長及乙→丙修復都只 pending、plans／selected 不變、沒有 `validate_support_layout`／`evaluate_single_support` 呼叫或立即新增／移除材料 issues。按明確結果驗證後才產生 `invalid_steel_length`／`invalid_jack_separation` 或修復判定。
- [x] 4.7 移除 runtime `regroup_design_results` 的 buckets 拆容器與 retained source 產生，改接單一 plans／batches／selected API（D4、D8）；改寫 `test_support_design_regrouping.py` 的拆分預期，證明單支／多支改派、移出、暫時 shared 跨區與修回只更新目前歸屬＋pending，所有 plan_id／batch_id／選用不變、不產生新容器／set_id／lane 副本、不重驗工程；純穩定 zone ID 改名保留非工程修改例外。
- [x] 4.8 移除 schema 5 人工／單支路徑對 `support_source_view`／`source_container_keys`／`consolidate_edited_source` 的寫入及拼容器依賴，僅 legacy adapter 可讀 v1 來源（D4、D7.1）；以 `test_support_design_regrouping` 現有 source-view／manual-confirm 案例改驗 normalized API，證明未回走舊容器整併，原子 shared／取消／stale 保護維持。

## 5. 人工編輯直接覆寫

- [x] 5.1 Support Editor 確認覆寫原 plan ID／batch，保留勾選、no-op／cancel／target baseline；取消其正式採用自動全區重驗（Support editor delta）；以 `test_plan_editing`／`test_engineering_result_lifecycle` 覆蓋普通／shared、invalid 可保存與其他歷史保留。
- [x] 5.2 Waler Editor 同案覆寫並保留人工明確改配置時的既有 tail resolver，不增加 batch／版本（Waler editor delta）；測試未勾歷史修改不搶選用、stale 拒絕、原案回復 no-op、組合只 pending。
- [x] 5.3 驗證兩 Editor 的 draft 單支評估只更新當前編輯範圍，完整組合需明確按鈕（D2）；以 evaluator spy 確認確認不呼叫完整組合搜尋／驗證，方案數與計算批次數不變。

## 6. 單支圍令候選與支撐一致

- [x] 6.1 對照 `SingleSupportSolverDialog` 實作圍令候選 Treeview → 單一 Canvas → details → 底部操作（候選規格）；新增真 Tk smoke，驗證最多五列、首案預選、點列後圖塊／明細／Apply 同案與不足／零案處理。
- [x] 6.2 拆開 Waler Run／memory load／display 與正式採用 callback，只 Apply 一案後關閉（D5）；測試切候選、載記憶、取消與關閉不改正式 model／dirty／時間，五選一只保存一個。
- [x] 6.3 保留 running close、busy lease、stale listener、operation／mutation guard（候選 snapshot 規格）；執行 solver-dialog close／operation gate 測試，確認改小數禁接點後拒絕舊 Apply，不回寫歷史或 cache。

## 7. 結果雙頁籤與提示

- [x] 7.1 將 Main 結果頁改為「構件總覽」「計算紀錄」，依 D5 草圖投影全部 Waler／Strut、RC 不適用、未完成、方案數及來源；GUI 測試未算構件仍出現、Tree row selection／換頁不改勾選。
- [x] 7.2 構件選取顯示歷史列表、材料圖塊及目前單支／組合原因，加入結果驗證按鈕與常駐 pending banner（歷史／驗證 specs）；測試不顯示歷次 verdict、已知違規與缺失同時可讀。
- [x] 7.3 實作逐支勾選／解除及「選用此批方案」Application action，batch 現用數由同一 selected map 派生（歷史規格）；測試十支批次九支現用、批外不變、人工覆寫內容標記、刪除成員不復原、連續改勾零次全驗。
- [x] 7.4 接通主／popout 預覽與材料摘要至唯一 selected/current-status 投影（D6）；測試 no-op refresh 不啟動驗證、UI 失敗 guard 可重投影兩頁、pending 不顯示舊綠燈。

## 8. 保存、載入與版本相容

- [x] 8.1 實作 Project schema 5／result format 1 的序列化、hydration 與嚴格引用檢查（D7）；`test_project_persistence`／schema 測試覆蓋全部歷史、batch、選用、pending／failed／incomplete 與最新驗證往返，不執行 evaluator。
- [x] 8.2 實作舊相容檔記憶體適配，保留可解析 actual pieces／來源／原時間，標既有成果與待驗證（D7）；測試不猜次數／時間、不寫檔／dirty、舊 Top 5 留五案、不恢復原已覆蓋歷史。
- [x] 8.3 舊多選以待解 conflict 保存全部案，新 selected map 仍唯一（schema 多選規格）；測試無自動代選、可另存再開並手動解決，新格式壞引用／未知版本／NaN 全拒絕且保留目前 state。
- [x] 8.4 擴充 typed 改名引用至 plan／batch／selected／freshness 與 legacy provenance（工程影響／schema）；測試純改名保持判定、未知正式引用拒絕、歷史文字不全文取代、刪除後沒有懸空引用。
- [x] 8.5 保持 JSON／managed DXF temporary verify／atomic replace／backup 及 failure rollback；執行 persistence／project transaction tests，驗證新格式 staging 失敗不破壞目的檔及 recovery artifact。
- [x] 8.6 使用 task 1.0 從現有 Python fixtures 凍結的 schema 4 payload，驗證含 `retained_design_source={format_version:1,set_id}` 的拆分容器全部可載入（D7.1／schema delta）；同 set_id 跨不同 Zoning 一律對應同一既有成果批次、逐 member 一案，不同 set_id 保持不同批次，即使排列相同；保留 hidden／manual／時間缺省與實際選用，不猜算過幾次，latest validation 為 pending。
- [x] 8.7 用既有 `test_metadata_round_trip_is_complete_and_unknown_version_fails`、`test_cross_zone_shared_sources_and_independent_candidates_survive_roundtrip` 及其 fixture 變體，測 v1 未知版本／bool 版本／空 set_id／重複 member／missing lane／混來源 shared／矛盾 pieces 全拒絕，且 adapter 不呼叫換料重驗／regroup／搜尋（D7.1）；保留必要結構 assertion，不能用放寬 v1 欄位型別來讓舊檔通過。
- [x] 8.8 schema 4 適配後 Save／Save As 寫 schema 5，遞迴確認成果 payload 不再含 `retained_design_source`，但 `support_design_settings` v1 的 form／zone ID、名稱、引用、材料、空值與 Project／Review 各自清冊完整原值保留；重開維持同批次／方案／選用／pending，不拆容器、不自動重驗、不重做匯入 mapping，未成功保存前不改原檔或 dirty（D7.1）。

## 9. 附狀態輸出

- [x] 9.1 Excel 加入目前單支／組合狀態與全部原因、缺失清單摘要（Excel delta），測試合法、invalid、pending、incomplete 混合及多材料列一致，不執行 evaluator／多加確認。
- [x] 9.2 DXF 沿原 invalid layer 加狀態註記與組合摘要，兩模式同一投影、CJK／anchor／碰撞與重讀檢查（DXF delta）；測試缺 B 不畫材料、shared 各 lane 警告完整、pending 不冒充 invalid。
- [x] 9.3 將 DXF 工程長度不符與結構／定位錯誤分離，保留 actual station／pieces、不縮放裁切（D6）；測試長度改後超長／短缺可匯出附狀態，零長工程線／非有限／缺 WCS／audit 失敗不覆寫目的檔。
- [x] 9.4 完整預覽圖片附目前組合摘要、缺失與原因，重用主／popout renderer（result-validation 輸出規格）；檢查輸出圖可辨識狀態、全部構件圖面與既有 viewport／dirty 保護不變。

## 10. 整合、回歸與實作驗證

- [x] 10.1 以「分區→單支→選回整批」「單支→分區」「全域圍令→單支→人工覆寫→輸入修改→驗證→刪構件」建立端到端測試；相同當前 input／selected 必須得相同判定，歷史、勾選、批次現用數與材料符合 specs。
- [x] 10.2 驗證已實作 `add-support-design-zones-and-forms` 的舊成果政策已完整取代（D4、D7.1、D8 R1～R3）：所有列明路徑均無立即材料 issue 重驗、無分區容器拆分／runtime retained source 寫入，v1／legacy 改材料或改派都只保留＋pending；schema 4 v1 retained source 正確轉批次、schema 5 不再寫欄位。設定清冊、入口、寬度比較、resolver、附加／取代匯入及 Review 隔離回歸不變，並保留首次單支與小數禁接點修正；逐條核對 D8 的 11 項衝突契約，不以 sync／archive 尚未完成或分支順序省略取代。
- [x] 10.3 執行最近範圍測試後跑 architecture boundary、Solver regression、GUI close／operation、persistence 與 export suites，最後 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；保留原硬限制與 failure assertions，記錄失敗／skip 原因，不刪測試或降低工程門檻。
- [x] 10.4 實作驗證通過後更新 README／ARCHITECTURE／WORKFLOW／SOLVER 的成果 ownership、驗證與保存 truth，DOMAIN 僅在必要術語說明受影響時更新，不改硬規則；對照本次 scope 確認無無關修改。
- [x] 10.5 執行 `$openspec-verify-change` 對照每個 delta／tasks／proposal，並跑 `openspec validate unify-result-history-and-validation --strict`；記錄完整度、測試證據與已知限制，規劃完成不能當作實作完成或提前 archive。

## 實作驗證結果

50／50 tasks 已完成。完整 `unittest discover -s tests -v` 共 2,777 項，0 failures／0 errors、1 項因缺少外部 `source_配置標註.dxf` fixture 略過；真實 Tcl/Tk GUI 測試有實際執行。OpenSpec 嚴格驗證通過。逐條規格、實作定位、回歸證據與限制見 [verification.md](verification.md)。本次不執行 sync／archive。
