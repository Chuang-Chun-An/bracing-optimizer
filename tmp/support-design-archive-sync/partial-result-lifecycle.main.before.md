# 部分成果與整體狀態生命週期

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「單支布局與整體判定分開」、「缺失支撐不使其餘布局消失」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義工程資訊修改後仍可使用的逐支成果，如何與已失效的分區工程檢核、全域搜尋結論分開呈現及保存，並確保快取、計算時間、背景求解與可見方案在同一生命週期下保持一致，避免部分成果被誤當完整解或被不必要清除。

## Requirements

### Requirement: 單支布局與整體判定分開

系統 SHALL 分開表達每個保存方案的目前單支合法性、目前勾選範圍完整性、組合工程檢核與搜尋來源。輸入實質修改後各方案與組合待驗證；只改勾選後組合待驗證，單支目前判定不因此變動。只保留最新驗證與原因，不建立可回看的歷次 verdict；原搜尋分數／批次不得當成目前合法性或目前最優的證明。純改名只轉移引用不重驗。

#### Scenario: 改目標區域
- **WHEN** 只修改 TargetJackRegions
- **THEN** SHALL 保留排列並標待驗證，下一次工程驗證不把 target mismatch 升級成人工 hard constraint

#### Scenario: 工程與搜尋效果不同
- **WHEN** 只改 TargetJackRegions，完整布局仍存在且局部工程與跨支撐比較輸入均未變
- **THEN** SHALL 保留所有排列，輸入變更先待驗證；再次工程檢查不將搜尋 targets 當人工硬限制，不沿用舊搜尋結論。

#### Scenario: 全部布局仍在但幾何比較改變
- **WHEN** 支撐平移／轉動沒有改變局部工程輸入，但改變分區比較 frame 或投影位置
- **THEN** SHALL 保留布局與勾選、標待驗證，不顯示舊跨構件距離或用零距離代替未知。

### Requirement: 缺失支撐不使其餘布局消失

沒有勾選方案的正式成員 SHALL 顯示未完成；其餘歷史、選用、材料及輸出保留。按完整 Project 幾何建立鄰接，不跨過仍存在但未完成的 B 比較 A／C。分區變動 SHALL 以目前 membership 顯示方案，保留批次原來源與排列，但整份驗證標待更新。未分區的單支仍可保留，整區判定顯示無法完成。刪除構件後移除其歷史；其餘成員以新的正式成員集合於下一次驗證建立鄰接，不把已刪構件永遠當缺口。

#### Scenario: B 仍存在但未勾
- **WHEN** A／B／C 同區且 B 未勾
- **THEN** SHALL 標 B 未完成、A–B／B–C 未完成，不檢查 A–C

#### Scenario: B 真正刪除
- **WHEN** B 已從工程資料與歷史刪除
- **THEN** SHALL 標待驗證；下次按目前正式幾何重建鄰接，不留下 B 的幽靈方案或缺失引用

#### Scenario: S2 清除後保留 S1 與 S3
- **WHEN** S1／S2／S3 同區，S2 仍存在但沒有勾選方案
- **THEN** SHALL 標 S2 未完成及兩側 boundary 未完成，保留 S1／S3 方案與選用，不 bridge S1–S3。

#### Scenario: 只改 Zoning
- **WHEN** S1 從 Z1 改 Z2 或改為未分區，其局部工程及共同布局契約未變
- **THEN** SHALL 保留方案、人工來源與勾選，顯示於目前分區，整份驗證待更新，不自動補新區其餘布局。

#### Scenario: S1 改派至已有完整結果的 Z2
- **WHEN** S1 由 Z1 改派至已有完整結果的 Z2，S1 局部布局輸入未變
- **THEN** SHALL 保留 S1 與兩區其他歷史／選用、整份驗證待更新，不沿 Z2 原完整通過。

### Requirement: 支撐布局來源須逐支記錄且不得猜測

系統 SHALL 為目前每個已保存的 physical Support 布局提供「自動產生」「人工修改」「來源未知」的來源投影。來源屬成果 Workflow metadata，與工程合法性、score、分區完整性及搜尋判定分開，MUST NOT 影響保留／清除資格或改變工程／材料政策。新 Support Solver 結果成功正式採用時 SHALL 將該次實際採用的各支布局標為自動產生；人工布局有實際變更並成功確認採用時 SHALL 僅將實際更新的 target／shared members 標為人工修改。標記描述目前布局最近一次正式產生／修改來源，不是永久的曾人工修改歷史。

既有來源在單純查看、取消、關閉、no-op、失敗、stale completion 或只更新衍生診斷時 MUST 保持不變。工程修改保留或搬移布局時 SHALL 保留其來源；明確 ID 改名 SHALL 只原子轉移來源 key、保留來源值，不視為新人工採用或新自動布局；來源欄位原缺省時仍缺省。清除布局時 SHALL 移除對應的 active 來源紀錄。來源缺少的舊布局 SHALL 投影為未知，MUST NOT 從布局、合法性、分數、diagnostics 或其他構件的來源推測。Open／Save／Save As MUST NOT 為此回填或升級舊來源；以後有可靠的正式採用事件時才能記錄該次來源。

#### Scenario: 新求解成功採用
- **WHEN** 新 Support 求解結果成功提交，包括相容候選 cache 命中後的正常求解採用
- **THEN** SHALL 將本次實際採用的布局逐支標為自動產生；失敗或 stale 結果不得改標目前來源

#### Scenario: 人工修改一支或 shared 單位
- **WHEN** 使用者確認有實際布局差異的 Support draft，正式更新 S1 或共同布局單位的 members
- **THEN** SHALL 僅將該次正式更新的各支標為人工修改，無關支撐原來源維持，不以 zone-level 標記取代逐支資訊

#### Scenario: 無來源的舊成果
- **WHEN** 載入相容的既有 Support 成果而沒有逐支來源 metadata
- **THEN** SHALL 保留原布局、verdict、時間及 dirty state，來源顯示未知，不猜成自動方案；單純保存亦不回填來源

#### Scenario: 布局搬移與清除
- **WHEN** S1 布局因 Zoning 改派而保留搬移，或因工程輸入改變而清除
- **THEN** 保留搬移 SHALL 原樣帶走該支來源；清除 SHALL 移除該來源 entry，不能留給其他構件使用

#### Scenario: 自動結果取代原人工布局
- **WHEN** 後續正常 Support 求解成功採用並依既有替換範圍取代原人工布局
- **THEN** SHALL 將新布局標為自動產生，不因該構件曾人工修改而永久維持人工標記

### Requirement: 所有畫面及輸出使用同一成果狀態

雙頁籤、詳細資訊、材料摘要、主／獨立預覽、Editor 及所有輸出 SHALL 讀取唯一方案／選用來源與同一份目前驗證。待驗證不得以舊 valid bool 顯示通過；單支不合法、組合違規、缺失與無法驗證分別呈現。可解析結果的匯出不得因這些狀態增加門檻或自動重驗。勾選及一般工程修改不顯示歷史 verdict。

**Reason**: 已實作換料會更新 saved 材料問題／verdict 並立即投影，與本次只顯示目前新鮮判定衝突。

**Migration**: 改料後各投影使用目前有效材料與 pending，不重新套舊 valid／reason；材料問題只由統一結果驗證產生。

#### Scenario: 未驗證結果匯出
- **WHEN** 改勾方案後尚未按驗證便匯出
- **THEN** 輸出 SHALL 標待驗證並保持與畫面相同的選用範圍，不讀舊容器的全區通過

#### Scenario: 保留的人工布局可輸出
- **WHEN** 分區只剩未受影響的可見人工布局
- **THEN** SHALL 按目前勾選輸出可解析人工排列並附當前狀態；缺失不把其他單支改判 invalid。

#### Scenario: 舊 diagnostics 與距離
- **WHEN** 原完整分區評估不再適用
- **THEN** SHALL 只展示最新狀態與原因，不把舊最小距離、完整 score／搜尋穩定作目前判定，不增加歷次 verdict 頁。

#### Scenario: 新材料不符同步所有現有投影
- **WHEN** 甲改乙後 S1 原排列含乙不可用料長
- **THEN** 全部投影 SHALL 使用目前乙來源並標待驗證，不在設定提交時產生新合法性；明確驗證後才一致呈現該材料問題

### Requirement: 有成果 effects 才使全部 Solver snapshot 失效

有效工程輸入修改造成保存成果驗證失效、真正刪除歷史或其他既有正式成果 effects 時，SHALL 沿保守全量策略使全部 open／running Solver snapshots stale 並合作式取消 running executions；不因改為保留排列而允許舊 worker 提交。通知須在完整 staging 及正式資格屏障後發出，listener 失敗不造成部分提交。無成果 effects 的純改名／備註／no-op／取消維持既有模態序列化與 CAD 獨立取消政策，不藉本次引入 scoped cancellation。單純查看、改勾選與結果驗證不當作工程修改而重跑／取消搜尋；相依 candidate Apply 仍須通過其選用 baseline。

#### Scenario: 改長度但不刪方案
- **WHEN** 工程修改使目前驗證待更新，即使所有方案保留
- **THEN** 舊 Solver 快照 SHALL 全量作廢，晚到 completion 不得新增方案／批次、回寫 cache 或復活舊驗證

#### Scenario: 修改 W1 有成果 effects 時全部 Solver 失效
- **WHEN** 使用者接受 W1 修改，實際清除其成果或撤銷某整體判定，而 Z2 Support 也正在執行
- **THEN** SHALL 保留全部歷史，但讓所有 open snapshots stale 並合作取消全部 running，不以未刪布局豁免。

#### Scenario: 全取消後成功 callback 晚到
- **WHEN** snapshot 已失效，worker 之後回傳 valid 結果、diagnostics 或 cache updates
- **THEN** SHALL 丟棄全部正式副作用，不回填方案、批次、cache、時間或驗證。

#### Scenario: 取消通知的 listener 失敗
- **WHEN** 有成果 effects 的交易完成資格屏障及正式提交，某個 listener 在取消通知期間拋出例外
- **THEN** SHALL 保留一致的新 input／pending、繼續其餘通知並啟用 projection guard，不部分回滾。

#### Scenario: 純改名或 Remark
- **WHEN** 純改名只轉移同構件引用，或只改 Remark，沒有方案清除／applicability 失效
- **THEN** SHALL 保持 Solver 資格、cache 及驗證適用性，改名只同步已確認引用，不彈清除確認。

#### Scenario: 取消或無變更
- **WHEN** 修改取消、無效、no-op 或 staging 失敗
- **THEN** SHALL 保留正式 state、operation 資格與 cache，不設定取消 token。

### Requirement: 兩類 runtime 快取只在接受成果 effects 後清空

已接受工程修改使保存驗證過時或真正刪除歷史時，SHALL 同時清空 Support candidate cache 與 Waler memory，沿舊 worker 回寫守衛阻止補回。純查看、改勾選、驗證、匯出、取消、no-op、備註與純改名不清 cache；無既有成果 effects 時沿原序列化及快取 key 政策。不新增通用 cache 框架或改搜尋 key／評分。結果驗證不得把本次評估當成候選 cache。

#### Scenario: 驗證而非搜尋
- **WHEN** 使用者按結果驗證
- **THEN** 兩類搜尋 cache SHALL 保持原值；驗證只更新當前判定

#### Scenario: 有成果 effects 清空兩類快取
- **WHEN** 修改已接受且會移除 S1 方案或使 Z1／全域圍令整體判定失效
- **THEN** SHALL 工程修改使保存驗證過時或真正刪歷史時同時清兩類 runtime cache，布局保留。

#### Scenario: 無成果 effects 快取完全保留
- **WHEN** 純改名、Remark、no-op、取消或沒有 committed 成果 effects 的修改發生
- **THEN** SHALL 保留原 cache key／value，不以改名或沒有既有成果為由清空、rekey 或建立 alias。

#### Scenario: 改名後按既有 key 與候選投影求解
- **WHEN** 純改名完成且原 Dialog 已關閉，使用者以目前 ID 重新開啟 Solver
- **THEN** SHALL 使用目前 ID／既有 key 語意，命中時沿 clone／refresh 產生目前引用，不因 raw cache 舊 ID 產生舊正式引用。

### Requirement: 工程編輯與 Solver snapshot 建立須沿既有模態邊界序列化

三種 Main Solver 入口 SHALL 在資料驗證、builder 及 snapshot registration 前，先依既有提交語意完成待提交的表格、geometry／Strut detail 與高程編輯及必要的成果確認。取消、驗證失敗、待確認或重入時 SHALL 終止開啟，MUST NOT 建立新 snapshot 或 worker。Jack／RequiredJoints 明確套用的完整 draft MUST NOT 因開啟 Solver 而被靜默套用。SHALL 保留既有模態視窗及 running close policy，不新增計算中返回 Main 修改的功能。

preflight 完成後 SHALL 僅以目前正式資料建立 snapshot；重複 FocusOut SHALL 依同一 request identity／editor baseline 成為 no-op。Solver 模態期間若內部晚到 callback 仍提出另一筆會改 Solver inputs 或 member ID、但沒有成果 effects 的修改，SHALL 在修改驗證邊界拒絕該次提交，保留 draft 及原正式資料、成果、cache、dirty 與 operation；待視窗關閉後由使用者重新提交。MUST NOT 以取消 worker、清 cache 或 rebind snapshot 作替代。有成果 effects 的合法已接受交易仍 SHALL 遵守本 capability 全取消規則；CAD mutation SHALL 維持其既有獨立政策。

#### Scenario: 逐格改名後立即開啟 Solver
- **WHEN** S1→S1A 尚待失焦提交，使用者啟動 Solver
- **THEN** SHALL 先完成 A＋A1 原子改名，再以 S1A 建立輸入／handle；後續重複 FocusOut 不再次提交，成果與兩類 cache 按純改名政策保留

#### Scenario: 工程修改確認取消時不開啟 Solver
- **WHEN** 開啟 Solver 前的編輯完成流程需要成果確認，而使用者取消
- **THEN** SHALL 保留原正式資料及成果，維持未提交編輯，不建立新 snapshot／worker，不清 cache

#### Scenario: 沒有成果時仍先提交工程輸入
- **WHEN** 沒有 committed 成果，使用者修改長度後立即開啟 Solver
- **THEN** SHALL 先提交修改，再建立新長度的 snapshot，不建立舊長度 worker，不因沒有成果而取消 Solver 或清 cache

#### Scenario: 模態期間晚到的另一筆改名
- **WHEN** Solver 已持有 snapshot，內部晚到 callback 提出另一筆無成果 effects 的 ID 改名或有效輸入變更
- **THEN** SHALL 拒絕該次提交、保留 draft 與全部正式 state，不彈成果清除確認、不取消 Solver、不清 cache，不以舊結果回寫已改名的資料；視窗關閉後才可重新提交該修改

### Requirement: 修改與保存不偽造計算時間

工程修改、改勾選、結果驗證、Save／Open 及 refresh SHALL 不變造最後求解時間或批次原時間。每次實際成功計算採用記錄其真實時間；人工 changed confirmation 沿既有修改時間政策但不新增計算批次。舊檔缺時間保持缺值；最後一個有方案批次刪除後 SHALL 清為無求解紀錄。最新驗證可有自己的時間，但不提供歷次 verdict，也不把它當求解時間。

#### Scenario: 修改長度後按驗證保存
- **WHEN** 使用者修改長度、結果驗證並保存
- **THEN** SHALL 保留原批次時間，只保存最新驗證，不能把驗證時間列成新計算紀錄

#### Scenario: 部分失效後保存重開
- **WHEN** 工程修改使目前驗證過時，但全部歷史排列仍保留，使用者保存並重開
- **THEN** SHALL 保留歷史、勾選、待驗證及原計算時間，不把保存／修改時間當新計算時間。

### Requirement: 設計分區變更必須保留每個方案的身分與布局

有效設計分區改派／移出 SHALL 只更新目前正式歸屬與有效材料來源，保留全部 plan_id、batch_id、actual pieces、來源、勾選與原時間，把當前驗證標 pending。不得為顯示新分區而拆分／搬動成果容器、分配新來源 set_id、寫 `retained_design_source` 或合併不同方案。純穩定 zone ID 改名仍在一次交易轉移正式引用並保留非工程修改適用性。暫時 shared 跨區保留各 lane 與批次，資料／求解 gate 回報跨區，結果驗證按目前關係回報問題，不自動移 partner 或修復排列。無歧義引用／結構衝突仍須在 staging 拒絕，不能用刪方案消除。

**Reason**: 上游以拆容器＋同 set 關聯保留身分，會與本次逐構件方案／批次真相重複。

**Migration**: 舊拆分容器只在 schema 4 讀取時按 set_id 轉批次；新 runtime 不再使用容器拆分／拼回關聯，設定及 resolver 保持。

#### Scenario: 純改名保留多個成果
- **WHEN** A 區改名 A1，成員及有效材料不變，已有多個自動／人工方案
- **THEN** SHALL 同次轉移正式引用及顯示，保留 plan／batch／選用與驗證，不拆容器或重驗

#### Scenario: 移入已有同支成果的容器
- **WHEN** 支撐改派到已有該支其他歷史的分區
- **THEN** SHALL 保留各案原身分、批次與勾選，只更新目前歸屬投影＋pending，不搬入／覆寫／合併任何舊容器

#### Scenario: 已有成果的雙路暫時跨區
- **WHEN** G1 的 S1／S2 原共同排列，使用者只把 S1 從 A 移 B
- **THEN** SHALL 保留兩 lane plan／batch／勾選並 pending，不新寫 retained source、不移 S2、不產生副本；完整結果驗證回報目前共同關係問題

### Requirement: 材料同步不得偽造重新計算結論

材料來源更新 SHALL 保留 actual pieces、人工來源與原計算時間，只使最新驗證 pending，不新增／移除材料 issues、改 saved valid／reason 來代表新判定，不重跑工程檢查或搜尋。換回可用料長材料也不能立即恢復綠燈；只有統一結果驗證按目前 resolver 完整檢查所有工程問題後更新判定。v1 與 legacy 成果政策相同。寬度比較仍只作非阻擋黃色提醒，不修改任何成果；Review／Project owner 與匯入一次性交接保持。已有成果驗證失效後仍沿原全量 snapshot 作廢／cache 政策，防止舊 worker 回寫。

**Reason**: 上游只避免重新搜尋，仍會立即重驗／修復材料 issues；本次只允許兩個完整驗證觸發。

**Migration**: 將設定修改的材料 issue 刷新移交統一結果驗證；目前材料標籤可投影更新，但工程合法性必須 pending。

#### Scenario: 修復料長後不假裝重新最佳化
- **WHEN** 乙不含 3000 而丙包含，使用者把材料改成丙
- **THEN** SHALL 只更新來源並 pending，不立即移除材料違規或變合法；明確驗證後才更新當前問題，不宣稱重新最佳化

#### Scenario: 舊 worker 晚到
- **WHEN** 改料已使 operation stale，舊 worker 回傳甲材料候選
- **THEN** SHALL 拒絕其歷史／來源／時間／cache 回寫，保持目前新設定與 pending
