# DXF 圍令第一層／第二層分組提案

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 使用方式改了什麼？ | 本文件「快速摘要」至「不變事項」 | 先確認操作與範圍 |
| P0 現在必讀 | 兩組代表什麼、舊預設怎麼接續？ | 本文件「What Changes」「範圍與相容性」 | 確認分組、材料及舊資料邊界 |
| P0 現在必讀 | 跨組完全重疊能否正式匯入？ | 本文件「本次能力邊界（現在必讀）」 | 分組成功仍可能被既有工程 blocker 阻擋；本次不保證上下完全重疊案例可匯入 |
| P1 實作前閱讀 | 如何實作及驗收？ | [design.md](design.md) D1～D5；[分組 spec](specs/dxf-waler-level-groups/spec.md) 全部 Requirements；[顯示 delta](specs/dxf-review-layer-visibility/spec.md) 閱讀導航；[tasks.md](tasks.md) | 依責任與依賴實作 |
| P2 需要時再讀 | 既有材料與重疊規則為何？ | `openspec/specs/dxf-rc-waler-hatch-recognition/spec.md` 的 HATCH 分類／人工覆寫；`openspec/specs/dxf-waler-overlap-diagnostics/spec.md` 的競爭阻擋；`docs/WORKFLOW.md` §5 | 遇到材料、重建或歧義才追查 |

本次先不用看 Solver 搜尋／評分、Jack、支撐分區、中心高程及同高程連接的其他 change；本次不調整這些行為。

## 快速摘要

- 同一開挖支撐層內可能有上下兩組圍令；現在只有「圍令」用途，無法保留兩組分類。
- 將用途顯示為「圍令（第一層）」與「圍令（第二層）」。本提案稱此分類為「圍令分組」；它不是 DXF 圖層名稱、開挖樓層或數值高程。Y1A、Y29、Y05 的原圍令預設全部歸第一層。
- 兩組共用既有圍令辨識、HATCH RC、寬度材料配對及人工覆寫流程；兩組都可包含 RC 或鋼圍令。
- Review 可按組篩選，Preview 可獨立顯示／隱藏兩組；編號先配置第一層，再接續第二層，分組可供暫停續作與後續高程 change 使用。
- **採保守方案：跨組完全重疊的來源會分別保留、可在 Review 定位，但既有 duplicate／overlap／competition／contact-face blocker 仍有效；本次不保證可完成正式匯入。** 高程證據、同高程連接隔離與 Project 輸入欄位不在本次範圍。

用詞固定為：來源「用途」是 `waler`／`waler_secondary`；兩者的「工程角色」都是 `waler`；「圍令組別」是第一層／第二層；Preview 以兩個獨立「顯示項目」控制兩組，不增加第九個工程角色。

## 現況與目標

| 項目 | 現況 | 目標 |
| --- | --- | --- |
| 圖層用途 | 一個「圍令」 | 第一層／第二層兩個用途；一個 DXF 圖層仍只選一種用途 |
| 材料 | HATCH 自動 RC，其他來源依既有寬度配對，可人工修改 | 兩組沿用同一流程，不由組別決定材料 |
| 分組保存 | 只有共同 Waler 角色 | 保存每個來源圖層的圍令組別，重建後仍可辨識 |
| 檢視 | 共用圍令清單類別與開關 | 清單可分組，預覽有兩個獨立開關；顯示摘要為九項 |
| 圍令編號 | 原單一用途內依既有順序配置 W1、W2… | 第一層先編完，第二層接續；各組內維持既有排序 |
| 案例預設 | Y1A／Y29／Y05 指定「圍令」 | 原指定全部為第一層，第二層須明確指定 |

## 主要流程

1. 選擇 DXF，既有案例的圍令圖層預設為第一層；需要第二組時，由使用者將相應圖層設為第二層。
2. 兩組共用來源擷取與幾何正規化；所有可能吸收、取代、刪除等價來源或合併來源的步驟都限制在組內，再合併供既有工程檢核。依現行會建立 Waler model 的 collection 先編第一層、再編第二層；無 model 的待修來源不占 W* 號碼。
3. 在 Review 分組篩選、檢查或人工修改；在 Preview 分別切換兩組工程線與來源外框。
4. 暫停、重新辨識、續作或隨專案保存時保留 DXF 分組；完成匯入仍輸出既有 Waler Project rows。

## 不變事項

材料分類與人工覆寫、各種來源的幾何規則及容差、正式接觸面規則、來源排除／確認安全性、Project row contract、Solver 與成果輸出均維持原 contract。顯示或清單篩選不會排除來源、解除 blocking 或改變連接。

## 本次能力邊界（現在必讀）

本 change 建立 DXF 來源分組、保存、Review 檢視及 Preview 顯示；不同組即使平面軸線／外框等價，也保留各自 canonical source identity、組別與可定位診斷，不跨組 suppression／merge／absorb／deduplicate。尤其第二層 HATCH 不能吞掉第一層等價 LINE／outline 來源。

完成組內來源整合後，兩組聯集仍照既有 duplicate engineering member、重大共線 overlap、terminal competition、contact-face 及其他工程驗證處理。符合既有 error／critical 條件時仍阻止完成 Review／正式匯入；符合 warning-only 條件時仍只警告。**不同組本身沒有工程豁免權**，不得降 severity、略過 validation、任選來源或自動連接。

因此，兩組來源已分別保存，但工程檢核仍阻擋，是合法的分組成功結果，不是分組失敗或來源遺失。Review 應同時呈現原 diagnostics 與「分組已保留；本功能尚未提供高程／同高程連接隔離，組別不能解除既有工程阻擋」的說明；不能暗示只要填高程就一定會合法。

本次不保證典型上下完全重疊的兩組能正式匯入。未來只有具足夠工程證據的高程／連接 change 才能明確決定這類阻擋如何處理，本 change 不先加入 group-based engineering exemption。

## Why

同一支撐層的上下兩組圍令不一定分別對應 RC 與鋼材，使用材料命名用途會混淆工程分組。需要先建立材料無關的兩組分類與檢視入口，再由另一個 change 處理中心高程及連接條件。

## What Changes

- 以「圍令（第一層）」取代用途清單中的「圍令」，新增「圍令（第二層）」；原有 `waler` 資料與程式入口繼續代表第一層。
- 兩組共用 Waler 工程角色；辨識結果、Review 來源與重建流程能依來源圖層查回組別。
- 所有 destructive source consolidation 都以組別隔離，包含 HATCH 等價外框 suppression、LINE 群組合併、outline／centerline 整合及 candidate 去重；工程驗證仍在兩組聯集上進行。
- 保持既有 W* lifecycle，只為現行即將建立 Waler model 的 collection 加上第一層在前、第二層在後的順序。第一層此類物件有 N 支時，第二層從 W(N+1) 接續；無 model 的失敗／排除來源不占號，仍留有 model 的 provisional／blocking 圍令會占號。新增／改組後重新辨識可能改變後續編號，人工決策與引用依來源重驗。
- Review 清單增加第一層／第二層篩選，保留查看全部圍令的入口；Preview 的圍令開關拆成兩項，既有單行摘要、批次操作與命中控制同步擴為九項。
- 延續原案例預設、舊 Review 的第一層語意與本機顯示偏好；不提升 Project 或 Review state 版本。

## 範圍與相容性

**In Scope**：DXF 用途分類、兩組共用辨識及跨組來源保留、DXF 分組持久化、Review 篩選、Preview 顯示／命中、既有預設與相容性、對應測試及完成後的長期文件更新。

**Out of Scope**：中心高程、同高程連接、依組別限制 Strut／Brace／其他構件連接、主畫面分組欄位或檢視、Project row／Domain／Solver DTO 改版、Project migration、材料規則變更、匯出圖層分組、同一 DXF 圖層內逐構件分組。

舊 `waler` 保持第一層，不需推測、補建或轉換 Project rows。Y29 含 `Y29_test.dxf` 與 `y29第一層.dxf` 兩份預設，兩者原指定均歸第一層。對本機舊 `waler` 顯示偏好，保留第一層原值；新增第二層缺少偏好時預設顯示。

Review state 不升版，因保存結構不變，只擴充既有 layer-classification value space 的合法 token。新版必須完整 round-trip `waler_secondary`，不能降為第一層、ignore、unknown 或刪除；真正未知／非法 token 仍按既有分類驗證拒絕，版本相同不代表值合法。沒有 DXF state 的 Project 不補造分組。舊版程式讀取新 token 不在相容保證內，不新增 downgrade migration。

## Capabilities

### New Capabilities

- `dxf-waler-level-groups`：兩組用途、來源分組查詢、辨識一致性、Review 清單與 DXF state 延續。

### Modified Capabilities

- `dxf-review-layer-visibility`：兩個獨立圍令顯示項目、九項摘要／批次操作及舊偏好相容；保留既有外框、focus、工具與視窗契約。

## Impact

受影響模組為 `dxf_import` 的 models／用途對照、importer／recognition、Review workflow／recovery／confirmation、dialog／preview 與對應測試。Infrastructure 繼續以 opaque DXF state 保存分組，不新增 Project 輸入欄位或依賴。

沿用目前架構與依賴方向。實作完成後應更新 `docs/WORKFLOW.md` 的 DXF 操作及 state 語意；`docs/ARCHITECTURE.md` 補充分組與工程角色的責任邊界。Domain 工程規則與 Solver 政策沒有變更，不更新成新的高程規則。

## 限制與後續介面

- 本次採用的技術預設：分組只保存在既有 DXF state，正式 Project rows 不加欄位；第一層與第二層沒有數值標高或自動高度排序。未來高程 change 由 DXF 分組入口查詢組別，不讀取 UI 中文標籤或解析構件 ID。
- 兩組在平面上重疊時，必須保留來源；既有重複工程線、重疊或 terminal competition 仍可能阻止匯入。本次不保證以分組消除連接歧義，隱藏其中一組也不能解除阻擋。
- 若後續要求完成匯入後能在 Main 編輯組別、同一來源圖層分成兩組，或以組別決定工程連接，須重新評估範圍與資料契約，不能於本 change 順帶實作。
- 目前沒有額外待使用者決策的產品問題；上述技術預設與限制均列入本提案供審閱，尚未代表實作已成立。

## Planning status

**READY FOR APPLY** — 只表示規劃文件就緒，不代表功能已實作或 production tests 已通過。

本輪 `openspec validate add-dxf-waler-level-groups --strict` 已通過，之後完成唯讀 planning consistency review：

| 檢核 | 結果 |
| --- | --- |
| Proposal／Design／Specs／Tasks 的跨組重疊能力邊界 | 一致：來源保留及可檢視，既有 blocker 不豁免，不保證正式匯入 |
| W* lifecycle 與 current code／tests | 一致：既有 model materialization collection 才編號；無 model 不占號，仍存在的 provisional／blocking model 占號 |
| `waler_secondary` round-trip 與不升版理由 | 一致：既有結構的合法 value-space 擴充，不能降級；非法值仍驗證，沒有 DXF state 不補造分組 |
| destructive consolidation 的 group boundary | 一致：涵蓋 suppression、LINE merge、outline／centerline／rail、envelope／topology scope 與 candidate dedup，不只最後一關 |
| 分組不等於高程／材料／連接條件或 blocker exemption | 一致：工程角色仍為 Waler，合併後照原工程檢核 |
| all-first 既有辨識／ID／rows | 一致：保留原組內排序及 ID lifecycle；不增加任意 raw-order 的永久 ID 保證 |
| Preview filter／visibility 與 canonical truth | 一致：只有 Presentation 副作用，保留原 blocking、confirmation 與 focus／命中契約 |

本輪只修改指定的五份 planning artifacts，沒有執行 apply、production tests、implementation verification、主規格 sync 或 archive；未修改 production code、tests、主規格、其他 changes、長期 docs、schema／state version、fixtures 或 assets。沒有待決產品／工程問題；跨組完全重疊仍可能 blocking 與既有同鍵排序限制已明列，屬本提案的能力邊界。
