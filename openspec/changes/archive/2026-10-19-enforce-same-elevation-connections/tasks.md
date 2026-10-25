# 同高程連接實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「前置依賴與已確認決策」；本文件第 1 組；本文件「實作前閱讀」中自己正在處理的一列。
- **P1 實作前閱讀**：依下表讀對應 design Decision 與 requirement，再讀該任務列出的 current code／tests，不需從頭讀所有 DXF specs。
- **P2 需要時再讀**：原幾何／材料／Solver 規格只在改到該入口時追查；沒有修改搜尋政策時可先跳過搜尋細節。planning complete 不代表 implementation 或前置依賴完成。

## 實作前閱讀

所有組別先讀 proposal「範圍」「不變事項」。以下「連接 spec」指 [member-elevation-connections](specs/member-elevation-connections/spec.md)。本 change 保持單一 change，tasks 1～9 同一階段按相依順序實施，不拆分、不建立後續 change；每個 task 與相鄰測試一起完成後再進下組。

| 組別 | design | spec 與開始條件 |
| --- | --- | --- |
| 1 前置 | 背景、Architecture Alignment | proposal「前置依賴」；前置 change 已完成驗證才可實作本 change |
| 2 高程初值 | D1 | 連接「同高程」「中間柱」；persistence delta「構件生命週期」 |
| 3 早期辨識 | D2 | 連接「來源與構件」「候選與方向證據」；分組 delta |
| 4 Review | D4 | 連接「既有關係」「Review 自動關係」「輔助構件」；高程工程確認簽章 |
| 5 Project 限制 | D3、D7 | 連接「人工與來源限制」「Main 指定連接」；schema「選用高程關聯來源」 |
| 6 驗證 | D5 | 連接「全案驗證」「分區」「修改造成同高程重複」 |
| 7 編輯交易 | D6 | 連接「高程修改」；前置 engineering-input-change-impact／partial-result-lifecycle contracts |
| 8 歷史結果 | D7 | 連接「歷史成果」；schema「成果高程規則證據」 |
| 9 回歸與文件 | D8 | 各組 scenarios、proposal scope；AGENTS.md 的文件更新與驗證要求 |

## 1. 確認前置契約與接續基線

- [x] 1.1 依本 change design「背景與已查證現況」的 R1 接續基線核對：高程輸入已完成；成果失效已有 34/34、Main／Application 實作及驗證紀錄，但完整回歸保留已在 apply 前重現的 1 個 DXF mappingproxy error，不宣稱全套全綠；單支重算仍 0/24。實作開始時再核對其 impact plan／effects／rename／runtime API 與 D6 一致，更新實際狀態，不代做別的 change 或把本 change 分期。
- [x] 1.2 依 design 現況表重新核對受影響 creation、recognition、constraint、builder、manual／cache／single-support 入口及對應 tests；把入口清單與規格對照納入實作驗證紀錄，發現前置契約衝突先回報，不自行改需求或代做別的 change。

## 2. 純高程資格與真正新建初值

- [x] 2.1 在 Domain 既有 member elevation boundary 增加 pure 同高程必要條件；用等值、差 1 mm、正負零、missing、requires_review、bool／float 非法輸入測試證明無 epsilon／平面 tolerance。
- [x] 2.2 在 manual／CAD add、fresh DXF 首次合格來源建立等明確 creation boundary 設零，更新 `test_project_member_elevations`／`test_member_elevation_workflows`；驗證 load／resume 舊缺值不補零、update／rename 保留、delete-readd 給新零。
- [x] 2.3 保留 Review no-key session、collision、移組、人工 subject 失配、dormant／recovery 的安全狀態；以 `test_dxf_member_elevations` 證明預設零不解除既有須明確重設的 gate，四組歷史／勾選不被補造。

## 3. 高程介入來源整合與候選之前

- [x] 3.1 在 importer／recognition 建立 design D2 的無損合格來源清冊與明確代表／constituent provenance，讓個別高程入口可定位獨立來源；建立來源／evidence 到唯一 canonical assignment 的明確綁定，正式構件及接觸面不得讀取不同數值。測試初次零值整合後明確選來源可原子分離且保留剩餘來源，空白／同值不分離，未形成構件的 raw geometry／boundary 不被造為 member。
- [x] 3.2 將來源及人工幾何 identity 恢復、高程 reconcile 提前至高程相依 consolidation 前，更新暫停／cache／rebuild 路徑；用無 cache 續作、W* 重編、manual replay、Beam slot 與 changed fingerprint 測試不靠 ID／座標猜值。
- [x] 3.3 在 connected LINE merge、HATCH suppression、outline／rail／centerline consolidation 與各角色候選 dedup 使用高程分區，同時保留 Waler group／原 source scopes；逐步測試同高程基線、不同高程完全重疊、unknown 不共用 bucket、跨組永不合併。
- [x] 3.4 讓 Waler contextual spans、terminal relations、unique／competing side evidence、候選點來源先套同高程資格，再判距離／唯一性／XY 合併；測試排除另一平面後唯一、同平面仍多解、原單向接觸面規則維持。
- [x] 3.5 依既有 source keys 保存已存在獨立 subjects 的保護資訊，重建／Pause／Resume 不合併因改高程才重複的 members；測試 W1／W2 改同平面仍各存在、回報 duplicate，初次合法 boundary 去重仍成立。

## 4. Review 既有關係、輔助構件與人工決策重驗

- [x] 4.1 在 connect／candidate selection／manual replay／Waler adjustment 等入口檢查既有 committed pair 與新候選，保持 Brace 兩端原子性；測試單端失效不留 forbidden point／新正式 row，Main 原 row 不被此路徑刪除。
- [x] 4.2 更新 generic Beam crossing、Beam–Brace contact、Joist context／原 crossings／pair eligibility；以 `test_dxf_bim_joist_recognition` 等測試不同高程舊 crossing 撤銷、pair 不降 generic fallback、518±5／midpoint±2 等原邊界及 Brace contact 不產生 Strut station。
- [x] 4.3 更新 CornerBrace attachment 與 Double Support 候選／已接受 pair；測試 target 三者同高程、失效 pair 撤銷 shared effects、兩 Beam slot 不串值，不自動重選人工配對。
- [x] 4.4 保留 Column association／repair 全部既有規則，明確區分跨高程模板／occlusion 的證據權限；以 Column 歧義／第三競爭者、跨高程合格模板及遮蔽案例證明不新增連接豁免。
- [x] 4.5 將 Review 高程批次／個別修改改為完整 stage→關係重驗→採用，保留自動重配與明確人工 target 失效待確認的區別；測試取消／非法／stale 不動 metadata、world result、decisions、confirmation 或 dirty。
- [x] 4.6 更新 review confirmation signature 與 paired assembly payload，納入 rule version、各有效高程與關係資格，保留其他 facts／group discriminator；測試舊簽章不升級、單一 slot 變更重驗、純組歷史不撤確認。
- [x] 4.7 更新 duplicate／overlap／competition 的高程適用集合與跨組說明，保持 canonical diagnostics；測試不同高程無誤 blocker、同高程 severity／blocking 基線不變、篩選／Preview 不改真相。

## 5. Project 衍生限制來源與重建

- [x] 5.1 建立 design D3 的 typed constraint source records 與純投影，新 DXF apply 記錄可追溯來源；未附 engineering_constraint_sources 的既有 BeamPositions／四個角撐長度照原值驗證／計算，不設 unknown blocker 或高程資格檢查。測試多來源同 station、零角撐無限制、Beam station 0 及無來源 scalar，不從 Associated IDs 猜來源。
- [x] 5.2 在同次 DXF Apply mapping 建立正式 host／Waler／auxiliary 對應及必要來源 facts，整合 Project metadata；測試 Append ID collision 不串來源、不覆蓋既有人工 rows／高程，完成後不重開 Review。
- [x] 5.3 在 Main host 高程／幾何／指定 Waler 改變時重建可信 DXF contributions，保留人工條件、撤銷失效效果；測試舊快照不能覆寫 current rows／IDs／高程、corner 聚合重算及相同 station 其他來源仍保留。
- [x] 5.4 將 Main／CAD 對既有 scalar 的有效寫入同步至已記錄 contributions，避免舊自動資料覆蓋人工新值或復活 CAD 已清零角撐；測試 CAD BeamPositions 寫入／反向換算、端點變動四長度清零及未變保留。未附來源舊值不要求重新指定，相同數值沿原 no-op，取消／選取／顯示不補 metadata，不改 CAD 成果失效／ACK 政策。
- [x] 5.5 實作舊輔助條件直接沿用相容政策，移除 legacy 唯一來源證明／恢復及 unknown 待確認／gate；以缺來源的非空 BeamPositions／四長度測試原值保留、通過原數值／範圍檢查後照常參與支撐／圍令及人工重算，不作其高程檢查、不要求重新指定，正式 Waler／Strut／Brace 缺高程仍阻擋。
- [x] 5.6 將選用 constraint metadata 接入嚴格 decode／encode／Save 前引用驗證，與正式 rename／delete／row replacement 原子同步；Review 另保存並嚴格驗證選用 source_bindings v1，測試 canonical 編輯及明確來源分離無 cache 續作、非法版本／型別／引用／鏈結／循環／重複數值拒絕、未知欄位保護及有效 Open／Save／Save As round-trip，schema 4／Review 2／row shape 不變。

## 6. 全案驗證與計算旁路

- [x] 6.1 擴充 `ProjectDataValidator.validate` 的全案正式構件高程、指定關係、已記錄可追溯 DXF 限制及同高程 duplicate issues，接入 Main `validate_data()`；測試 Waler／Strut／Brace 全空／混合缺值都失敗、Column 豁免、非空 IDs 不同高程定位。另驗證舊 BeamPositions／四長度缺來源或其高程不新增 blocker、不要求重新指定，原數值／範圍規則及既有允許留白語意維持。
- [x] 6.2 分開公開計算 gate 與內部局部事實投影，讓 engineering_facts 的 scoped copies 攜帶對應高程／來源 metadata；測試無關缺值不阻止正常編輯／保存／effects 分析，但直接公開 builder 計算同樣被全案 gate 阻止。
- [x] 6.3 在 Support／Waler builders／optimize entry 使用已驗證 Project 與有效限制，維持 Brace 原子禁接點；測試 non-strict mapping、單根／單區選取無法跳過全案缺值，原同高程幾何輸入保持等價。
- [x] 6.4 將所有 Solver Dialog 建快照、cache 使用及結果採用、Support／Waler 人工 Editor 初始化／重算／Confirm 接入相同 gate／stale 契約；測試失敗不啟 worker、不採候選、不改舊結果／cache／時間／dirty，純歷史查看仍可用。
- [x] 6.5 若 single-support change 已 apply，整合其啟動／套用 gate；未 apply 則驗證共用入口契約並於紀錄列出接續要求，不實作其候選搜尋。以實際存在入口的測試證明單支功能不能豁免全案 gate。
- [x] 6.6 用混合高程 Zoning、合法各自 Waler、相同與不同高程 SharedLayoutGroup 測試，證明不新增同高程分區 gate／自動拆組，原 Jack 相鄰與方向規則不變。

## 7. 高程修改接入相關成果失效交易

- [x] 7.1 擴充前置 impact plan 的 elevation draft 與有效關係資格 facts，追查 old＋new Waler／Strut／Brace dependencies 與 shared closure；測試同 ID／同長度但資格失效仍有 effects，孤立高程數字改變不因 raw 值全刪。
- [x] 7.2 將 Main 高程欄位提交接入完整 prepared edit 與修改前確認，列出 hidden／manual／unknown origin、保留方案與整體狀態；測試清除範圍準確、取消保留全部、pure height 不使 DXF／XY binding stale。
- [x] 7.3 沿前置契約只於接受且有 committed 成果 effects 時全 snapshots stale／取消全部 running／清兩類 cache；測試無 effects、no-op／非法／cancel 不動 runtime，晚到 callback 不恢復舊結果或 cache。
- [x] 7.4 實作 stale effects 重核、atomic metadata／result／dirty 採用與 projection-stale 恢復；測試等待期間較新 state 不被回滾、擴大 effects 必須重確認、commit 後 UI failure 保持一致 state。
- [x] 7.5 完整驗證高程修改後同平面 duplicate 的 Main 與 Review 流程；測試兩既有 IDs／rows／來源保留、可保存、驗證／求解拒絕，成果 effects 不擴大為無關全案清除。

## 8. 歷史成果與高程規則證據

- [x] 8.1 在正式結果模型／採用服務建立 versioned 高程規則證據，與 Waler 各布局／Support 實際 lanes、rename／delete 同步；測試自動與人工成功採用只更新實際範圍、no-op／stale／失敗不改證據，舊缺省不補造。
- [x] 8.2 在 result lifecycle 共同投影加入「尚未依高程規則驗證」，串接成果樹／details／summary／preview；測試與原合法性、部分成果、整體適用性分開，舊 pieces／verdict／score／時間保留。
- [x] 8.3 將相同狀態接入 Excel／DXF／圖片輸出與 persistence strict validation；測試舊結果仍可依既有選取規則匯出、Open／Save／validate 不重算或升級證據、非法證據拒絕、輸出不新增未授權確認。

## 9. 整合回歸、文件及 OpenSpec 驗證

9.2 同階段納入已選 A 的 changed-fingerprint 原始來源幾何備援：兩次 matching 皆驗證完整相同來源、角色／用途與逐段幾何；加入無關圖層可復原、真實位移／不完整／非法／移組／多解拒絕、舊高程及人工關係效果不恢復與失敗不改 live state 的測試。沿既有容差及唯一性，不新增後續 change；完成 focused 後再執行全套回歸並記錄原有基線錯誤。

- [x] 9.1 執行各組 focused tests，新增工程案例「上排 RC Waler 接 Brace、下排鋼 Waler 接 Strut」及反向合法材料組合測試；驗證僅依高程與既有幾何、不新增材料種類配對，來源完全重疊仍各自保留。若 Y1A 實際資料含上下兩層圍令，使用該實際資料驗證不誤合併、不誤連接；若沒有則如實記錄，不假設存在或造資料冒充實際案例。
- [x] 9.2 執行 architecture／DXF boundary、Project persistence／transaction、Main editing、人工 Editor／export 與 Support／Waler Solver regression tests；確認原同高程案例、幾何與搜尋參數基線不回歸，記錄實際命令與結果。
- [x] 9.3 在實作驗證後更新 `docs/DOMAIN.md` 的同高程硬條件及例外、`docs/ARCHITECTURE.md` 的來源／證據 owner、`docs/WORKFLOW.md` 的重驗／確認／舊成果、`docs/SOLVER.md` 的輸入 gate；核對不把規劃或搜尋政策誤寫成已變更。
- [x] 9.4 執行 `openspec validate enforce-same-elevation-connections --strict`，逐項比對 implementation 與 specs／tasks／proposal scope，完成 OpenSpec implementation verification；回報未解事項與前置依賴狀態，不以格式驗證取代行為驗證，不在未完成時封存。
