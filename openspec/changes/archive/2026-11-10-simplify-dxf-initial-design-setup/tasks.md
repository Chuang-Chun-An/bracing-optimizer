# 實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「範圍」「不變事項」；本檔各組的「實作前閱讀」。不需先通讀所有 main specs。
- **P1 實作前閱讀**：依下表讀對應 Decision 與 delta Requirement；若準備改受 Solver Safety 保護的檔案，先讀 `docs/SOLVER.md` 與對應測試。本 change 原則上不需改那些 Solver 檔案。
- **P2 需要時再讀**：歷史分區只參考 `32ad37a:dxf_import/initial_zoning.py`，不得直接恢復其等長限制；Solver 評分與輸出排版可先跳過。

## 實作前閱讀

| 任務組 | proposal／design | 直接相關規格 |
| --- | --- | --- |
| 1、2 | proposal「既有規格衝突」；design D1、D2、D5 | 初始設定「新來源」「普通設定」「不得覆蓋」；member-center-elevations |
| 3 | proposal「不變事項」；design D3 | 接觸面與 member-elevation-connections 的全部 deltas |
| 4 | design D4「可重用的 facts」「第一級～第三級」「Y1A」 | support-adjacency 的可靠 topology、無 topology 唯一集合、距離不拆、tie、方向鏈與模式 scenarios |
| 5 | design D2、D5 | 初始設定「原子」「圖面資訊」「無特殊提醒」；型式與圍令分組 deltas |
| 6 | design D1、D6、D7、「相容性與導入」 | 初始設定「不得覆蓋」「原子交接」；既有 persistence／recovery 相關條款 |
| 7 | proposal「驗收重點」；design「Architecture Alignment」「驗證方式」 | 全部 change deltas 與本檔已完成項目的證據 |

依組序實作與 focused tests；失敗先定位，不修改未經本 change 授權的工程規則。各 checkbox 的檢核是未來實作完成條件，規劃完成不勾選。

## 1. 建立具體回歸基線

- [x] 1.1 在 `tests/test_dxf_member_design.py`／新的初始設定實檔測試加入正式 v2 Y1A 回歸：不先手動填分區或高程，驗證 4 Waler／15 Strut、有效初始設定、空材料及 DXF hash 不變；先記錄目前失敗原因與舊模式對照，不能放寬 assertion 或改 DXF fixture。（初始設定「新來源」；D1、D2）
- [x] 1.2 加入第二層 100 mm／member 0 mm 的小型來源 fixture，驗證未來可選目標最外實體面、但沒有跨高程 From／To、forbidden points 或 member endpoint 調整；同時保留無證據與兩側衝突失敗案例，先記錄現況。（高程連接與接觸面 deltas；D3）

## 2. 準備新來源初值與正常設計資料

- [x] 2.1 在 `dxf_import/` 建立小型純初始化規劃服務及 immutable 輸入／輸出，為確定新來源產生第一層／一般構件 0、第二層 100 mm；接入 `ElevationContext` 的有界初始化 port，既有 records、unavailable／recovery flags 優先。用單元測試驗證 100 mm 顯示單位、缺值不被全域補零及不同 source／usage 不錯套。（初始設定「新來源」「不得覆蓋」；D1）
- [x] 2.2 對正式 source subjects 產生正常 `MemberDesignSettings`：支撐分區引用空材料支撐型式、其他一般 0 mm 區、第二層 100 mm 區及托梁獨立 0；測試 role slot 合法、型式全空、只有圍令的區可存在、無 phantom members／多重歸屬。（初始設定「普通設定」；member-center-elevations、圍令分組 deltas；D2、D5）
- [x] 2.3 用既有 source catalogue／accepted subjects／完整 split 或 double identities 決定初始化資格，加入明確清空、舊 paused 缺值、排除還原、碰撞及 changed-content 未映射的否定測試；驗證新來源可補齊、既有缺設定不被當新來源，無新增 wire-format 欄位。（初始設定「不得覆蓋」；D1、D6）

## 3. 隔離平面判側與正式連接權限

- [x] 3.1 在 `waler_contact_face.py`／`recognition.py` 用 typed outcomes 分開 planar side query 與同高程 formal terminal topology，共用原有限 relation／body vector helper；驗證跨高程證據只選目標 envelope 外緣、保留原已選 identity，不污染 `waler_terminal_topology`／Brace verdict。（接觸面「先建立關係」「單一 truth」；D3）
- [x] 3.2 擴充 `tests/test_dxf_waler_contact_face_recognition.py`、`test_dxf_elevation_relations.py`／相關高程測試，涵蓋原 unique-first、相反 competing、兩側 authoritative 衝突、無證據、法向退化、起終點反向及有限幾何不合格；驗證只取消判側的高程篩選，原 direct／extension 門檻不變。（接觸面「支撐側」；高程連接「正式候選與平面判側」；D3）
- [x] 3.3 以整合測試驗證同 XY 的 0／100 mm Waler 不造成假正式競爭，跨高程證據不產生 CandidatePoint 採用、forbidden points、Beam／CornerBrace association；重跑雙圍令及人工正式化回歸，驗證 paired／manual authority 未被覆蓋。（高程連接「同高程」與接觸面「單一 truth」；D3）

## 4. 建立可編輯初始支撐分區

- [x] 4.1 在 DXF 純規劃服務定義可靠 topology 輸入 port：只接正式同高程、identity／有限幾何已通過的兩端 Waler subjects；同 subjects pair 可直接比對，只有可靠 mapping 才接受不同 subjects 的 chain 等價。用同 pair／不同 pair、From／To 反向、缺 mapping、未解 candidates 及 D3 side-only 注入測試驗證分流；不得把顯示 IDs、contact-face 或 nearest Waler 當 topology。（support-adjacency 第一級與「判側證據不得成為分區 topology」；D4）
- [x] 4.2 重用 `support_adjacency` 的全組軸向資格、common／row direction、unit projection 與 tie facts，實作「完整集合唯一才合併，否則競爭 units 自行成區」fallback，不直接呼叫依賴已存在 Zoning 的整個 Solver builder。驗證無 topology 四支平行可同區、遠距離集合不因遠拆、長短／縱向錯開不加門檻；不得以距離／密度／bbox／gap factor／nearest cluster 先選候選集合，亦不修改 Domain 或 Solver。（support-adjacency 第二級與距離 scenarios；D4）
- [x] 4.3 加入 5.000／5.001°、1.000／1.001 mm、0°／4°／8°、互斥歸屬、橫向 tie 但縱向遠隔、entity 重排／改 ID／端點反向測試；方向鏈無其他 facts 時三 units 各自成區，tie 不靠回傳陣列順序解開，沒有 first-fit／多數票或最少區數猜測，不新增預設警告、不偷偷反轉 Strut endpoints。（support-adjacency 第三級與邊界 scenarios；D4）
- [x] 4.4 處理正式雙路 unit 與孤立 Strut：已接受雙 lane 作不可拆 unit、代表位置沿 lane 中點平均；pending／未正式接受者按普通 Struts，不改 partner／origin／layout 或工程資格。驗證 legacy／v1 保留留白、v2 自動分區；調整 `tests/test_dxf_initial_zoning.py` 為模式別契約，保留原 legacy／人工修改保護與 shared 內部限制，不能整批刪測試。（support-adjacency 模式／雙路／孤立 scenarios；D4）

## 5. 接入一次 Review 發布與工程資訊

- [x] 5.1 將初始 context、辨識、設定建構、投影、人工重播及派生驗證接入 `review_workflow.py` staged transaction；對後出現的可靠輔助 subject 做有界單調補齊。用 failure injection 驗證每一階段出錯／stale 都不部分發布，成功時解析值與初始值相符，重試不多建分區／型式。（初始設定「原子且可重現」；D2）
- [x] 5.2 接上 collision-safe 自動名稱配置及只讀 Project 保留名稱 context，沿原 `support_design_import.py` mapping 交接；測試 Append 保留既有清冊、Replace 使用新清冊、自訂碰撞仍整筆拒絕，Review 的設定不被 Project ID 重寫。（初始設定「普通設定」「原子交接」；D5）
- [x] 5.3 在設計材料投影前保留可取得的來源材料判讀、圖面寬度及 provenance；工程資訊顯示來源量測與空白設計材料。以 HATCH RC、一般 350 mm 來源及未知寬度測試不自動選料、不吸附寬度，UI 原無法比較／正常型式選料仍有效。（初始設定「圖面判讀」；圍令分組「材料規則」；D5）
- [x] 5.4 使用 `tests/test_member_design_settings_gui.py`／Review GUI 測試驗證初始分區／型式可正常編輯、保留初值無額外確認／warning／強制開窗；原必要構件確認與真實 blocking 仍可見，`completion_status()` 沒有預設豁免分支。（初始設定「無特殊提醒」；support-design-zone-settings 交接；D2、D5）

## 6. 保護重新辨識、保存與來源恢復

- [x] 6.1 在 `review_workflow.py` cache/context identity 納入初始化與判側政策、新來源集合、用途／高程、來源保護及人工決策；測試舊 cache 無標記重建、等價新 cache 可重用、命中 cache 不復活已清空 assignment，不因政策變更重算 completed Project。（接觸面「單一 truth」與初始設定「不得覆蓋」；D6）
- [x] 6.2 對 same-fingerprint Pause／Resume、Project Save／Open 加入 roundtrip：人工改派、改材料、100 改成其他高程、清空或移出都保留；舊 paused 缺值不補零，沒有 schema／Review version 改動。（初始設定生命周期；member-center-elevations 與圍令分組 deltas；D1、D6）
- [x] 6.3 對來源改內容 recovery、排除還原、split／double 子構件及重新編號加入 exact identity 測試，確保未映射／requires_review 不當新來源、parent 不誤套全部 children、同 live session 確定新增集合不重分既有構件。（初始設定「不得覆蓋」；D1、D6）
- [x] 6.4 重跑 `tests/test_member_design_roundtrip.py`、`test_project_service.py`、`test_project_persistence.py`、Review recovery／confirmation 與 legacy／v1 模式測試；測試取消外層匯入、baseline 過期、型式／名稱碰撞及失敗回滾均保留 Current Project 與成果。（初始設定「原子交接」；D2、D5、D6）

- [x] 6.5 依 D7 修正同根來源角撐的逐構件確認身分：沿既有 body／repair subjects 投影，不以顯示 ID 或 ordinal 區分，不改 schema／確認資格；測試 sibling 互不覆寫、真正 subject 碰撞、舊 root 單一安全續用與多支不擴散、重排／改號／Resume 保留、工程資料變更失效，並完成 Y1A 全部確認。

## 7. 實檔驗收、回歸與文件

- [x] 7.1 執行正式 v2 Y1A 全流程：未人工補分區／高程即得到 4 Waler／15 Strut、材料全空且來源量測保留；逐支驗證 S1～S15 的正式 W3→W2 pair、common direction `(0,1)`、唯一排序 S15…S1，十五支由可靠 topology 形成同一初始支撐區，不依賴 topology-missing spatial heuristic，也不把 fixture 5000 mm 間距當門檻。按原要求確認／完成、保存重開核對來源與工程值；另用兩層 fixture 驗證 100 mm 圍令可跨高程判側但零假連接且 D4 不採 side-only 作 topology。記錄 hash、counts、關係及 UI 結果，不改素材。（proposal 驗收重點；D4 Y1A scenario 與其餘核心 deltas）
- [x] 7.2 執行最終影響範圍回歸：初始設計／高程／接觸面／BIM Strut／散線／HATCH／雙圍令／分割／Review／persistence，以及 `test_support_adjacency_geometry`、`test_support_adjacency_phase2`、相關支撐驗證；執行 `test_dxf_module_boundaries`、`test_application_domain_boundaries`、`test_presentation_module_boundaries`。focused 通過後再做完整 `unittest discover -s tests -v` 或專案既有完整回歸入口，記錄已知環境限制，不降低 assertion。（D3、D4、Architecture Alignment）
- [x] 7.3 實作驗證通過後才更新 `docs/DOMAIN.md` 的初始高程／Zoning／判側政策、`docs/WORKFLOW.md` 的初始化與續作；若實際新增模組責任則更新 Architecture，Solver 只更新確實改變的輸入來源說明。長期文件須清楚區分平面判側與正式同高程關係，不寫成全部跨高程可連接。（proposal Impact；D1～D6）
- [x] 7.4 對照八份 deltas、proposal scope 與全部 tasks 做 OpenSpec implementation verification，產出含 P0／P1／P2 導航的 `verification.md`，列出 scenario→實作→測試證據、未解限制及無不相關修改檢查；執行 `openspec validate simplify-dxf-initial-design-setup --strict`。驗證規格通過不得冒充功能通過；未經後續指示不自行同步 main specs 或 archive。（Definition of Done）
