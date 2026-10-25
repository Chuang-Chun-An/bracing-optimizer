# 工程資訊修改影響與確認

## 閱讀導航

- **P0 現在必讀（3 項）**：「依修改前後的有效相依輸入決定影響」「有成果變更時先顯示實際影響」「取消與未接受的修改保留正式狀態」。先理解清除邊界與確認時機。
- **P1 實作前閱讀**：處理支撐時讀「雙路支撐依共同布局單位處理」及 ../partial-result-lifecycle/spec.md「支撐布局來源須逐支記錄且不得猜測」；處理欄位入口時讀「先驗證完整修改並識別無變更」「構件重新命名須原子轉移成果與全部已確認引用」。搭配 ../../changes/archive/2026-10-18-scope-engineering-result-invalidation/design.md D1～D3 的完整欄位矩陣。
- **P2 需要時再讀**：交易與 stale 讀最後兩條；cache、時間與畫面見 ../partial-result-lifecycle/spec.md。可先跳過 DXF、CAD 與同高程連接規格。

## Purpose

定義圍令、支撐及斜撐工程資訊修改時的影響推導、成果清除及修改前確認，使使用者能在正式資料變動前看見實際代價並取消，同時保留相依輸入未改變的自動或人工成果，且不改動既有工程限制與求解政策。

## Requirements

### Requirement: 先驗證完整修改並識別無變更

系統 SHALL 在修改正式資料前，先解析並驗證本次完整工程資訊 draft，並以既有欄位正規化語意判斷 no-op。Main 一般工程欄位、中心高程、Jack 數量／完整目標及三槽必要斷點 SHALL 合成同一筆完整構件草稿，只有整筆「套用」才一次驗證及採用，不發布中間 row。最終跨欄驗證 SHALL 使用同份草稿，不依輸入順序與舊欄位比較後提交；斷點範圍 SHALL 以同次新幾何的既有 L_nom 判斷。失焦、Enter、選單、Jack 子設定完成及斷點輸入 MUST NOT 獨立提交。輸入失敗或 no-op MUST NOT 清除成果、修改 cache、dirty flag／reason、計算時間、DXF binding、Solver operation 資格或正式成果畫面，也 MUST NOT 顯示成果清除確認。編輯驗證 MUST NOT 另加求解前的方向、幾何、局部目標可達性 gate；既有可編輯／保存的暫時無效資料 SHALL 仍可修改。

雙路群組完整性與partner共同契約 MUST NOT 作為單筆編輯gate；允許逐筆解除群組及逐筆修改Jack設定等輸入，違反既有共同契約者由全案驗證／計算回報並阻擋。解除或修改一支時 SHALL 以修改前後既有shared closure處理原雙路成果effects，MUST NOT 自動修改另一支工程欄位。明確ID改名的已確認引用同步 SHALL 沿主規格「構件重新命名須原子轉移成果與全部已確認引用」保留，不受禁止隱含修改限制。

#### Scenario: 等價數值與未變設定
- **WHEN** 正規化後的座標值與舊值相同，且整筆含高程、Jack／必要斷點的設定均未改變
- **THEN** SHALL 視為 no-op，保留全部正式狀態且不顯示成果清除確認

#### Scenario: 完整設定中任一值不合法
- **WHEN** 必要斷點任一槽或 Jack 完整設定無法通過既有編輯驗證
- **THEN** SHALL 拒絕整次修改，不採用其餘有效欄位，不顯示成果清除確認

#### Scenario: 暫時無效分區
- **WHEN** 修改可通過既有欄位驗證，但造成求解時的方向／幾何 gate 不成立
- **THEN** SHALL 允許依本規格確認修改，不自動分區或改布局；相依整體檢核 SHALL 不再宣稱有效

#### Scenario: 完整最終設定一次套用
- **WHEN** 同時修改兩端圍令、座標、高程及斷點，最終草稿通過編輯驗證後按套用
- **THEN** SHALL 以整份差異推導成果影響並原子採用，取消則全部保留原正式值，不分欄清除成果

### Requirement: 依修改前後的有效相依輸入決定影響

系統 SHALL 同時使用舊與新資料追查構件關係，再比較實際工程布局、顯示定位、評估與搜尋所需輸入。只有布局工程輸入或共同布局必要契約變動的方案 SHALL 被清除；明確改名依 A＋A1 轉移同構件成果與引用，MUST NOT 視為 layout facts 或連接對象改變，也 MUST NOT 單獨使整體 applicability 失效；搜尋偏好與整體評估效果 SHALL 與單支工程有效性分開。MUST NOT 預設「只清同 ID」、整個分區全刪或全域圍令全部清除。受影響方案 SHALL 直接清除，MUST NOT 為保留它而自動重新檢核、重新搜尋、轉向、縮放或修改人工布局。

圍令 SHALL 使用自身長度／材料／可用料長與採購評估輸入，以及支撐／斜撐在該圍令上有效投影後的去重禁接點。支撐 SHALL 使用自身有效長度、有效柱／梁 stations、端部 RC／Steel 類型、材料、JackCount、必要接點與共同布局條件。世界幾何影響定位與分區比較，但沒有改變局部布局工程輸入時 SHALL 保留原布局並使相依整體評估失效。純備註或目前沒有工程用途的關聯識別資料 SHALL 不清除成果。

#### Scenario: 改變連接對象
- **WHEN** S1 或 B1 的 FromWaler 由 W1 改 W2
- **THEN** SHALL 同時比較 W1 與 W2 修改前後的有效禁接點；只清除有效圍令布局輸入變動者的全部既有方案
- **AND** S1 自身是否清除 SHALL 另依端型與 shared 等實際契約判斷，不因文字 ID 不同一律清除

#### Scenario: 幾何修改未改有效禁接點
- **WHEN** 斜撐端點修改後，某相關圍令的有效投影去重禁接點集合及其餘輸入仍相同
- **THEN** SHALL 保留該圍令方案，不因「有連接」就清除

#### Scenario: RC 類型變更
- **WHEN** W1 從 Steel 改為 RC，導致相連支撐的端型工程輸入變更
- **THEN** SHALL 清除 W1 鋼圍令成果及那些支撐的受影響布局，並向共同布局相依者擴展；無關支撐與圍令 SHALL 保留

#### Scenario: 備註及關聯來源文字
- **WHEN** 只改圍令 Remark，或只改未被工程／Solver 使用的 AssociatedColumnIDs／AssociatedBeamIDs
- **THEN** SHALL 保留成果、cache 及 Solver operation 資格；正常保存資料、標記 dirty 並更新必要顯示

#### Scenario: 只修改目標 Jack 區域
- **WHEN** JackCount、有效柱位及其餘工程輸入未變，只有 TargetJackRegions 改變
- **THEN** SHALL 保留現有自動與人工布局的工程 verdict，標示相依候選搜尋結論不再適用；有既有成果狀態失效 effects 且接受時 SHALL 全取消 Solver／清兩類 cache，沒有成果 effects 則不動 runtime；MUST NOT 把 target mismatch 當成人工 hard constraint

### Requirement: 雙路支撐依共同布局單位處理

雙路支撐 SHALL 以修改前與修改後群組 members、effective merged piles、兩 lane 必要接點 contexts、精確 Waler 關係及共同布局契約推導影響。任一 lane 的布局工程輸入或共同布局契約變動須清除布局時，SHALL 一起清除該受影響共同布局單位的已保存 lanes，不能保存半組或複製另一 lane 的 verdict。MUST NOT 因同一 Zoning 就清除無關普通支撐或其他雙路群組。

#### Scenario: 一個 lane 修改柱位
- **WHEN** G1 的 S1 柱位修改改變兩 lane 的 merged piles
- **THEN** SHALL 清除 S1 與 S2 共同布局成果，保留同區其餘單支／群組成果，確認窗 SHALL 說明共同柱位相依

#### Scenario: 改變群組成員
- **WHEN** 某支的 SharedLayoutGroup 修改改變原群組及目標群組的共同布局契約
- **THEN** SHALL 考慮原、新群組全部 members，但只清除契約受到影響的共同布局單位，不保留來源不一致或缺 lane 的 shared 成果

### Requirement: 有成果變更時先顯示實際影響

有效且非 no-op 的修改若會移除任何 committed 方案，或使已保存的整體工程／搜尋結論失去適用性，系統 MUST 在正式變動前顯示可取消的確認。摘要 SHALL 列出修改欄位、直接與間接受影響構件、將清除的方案及人工修改識別、只變更狀態的分區／全域選擇、原因及保留範圍；不得僅顯示「結果已失效」。列表 SHALL 包含隱藏方案，數量 SHALL 與實際提交相符。沒有成果 effects 時 MUST NOT 顯示成果清除確認、取消 Solver 或清 cache；純改名的引用改寫 SHALL 列於非阻擋的資訊摘要。有成果 effects 且接受時，SHALL 明示全部 Solver snapshots 失效、取消 running executions 與清空兩類 runtime cache。

支撐人工識別 SHALL 依逐支已保存的可靠來源呈現。舊成果缺少來源時 SHALL 顯示「來源未知，可能含人工修改」，MUST NOT 猜成自動或人工，也 MUST NOT 從清除清單省略。來源未知 SHALL 不改變本規格的相依分析、成果保留／清除範圍或確認次數。

#### Scenario: 清除人工方案前確認
- **WHEN** W1 有兩個方案，其中一個為隱藏的人工修改方案，修改將使其布局輸入改變
- **THEN** SHALL 在修改前列出兩個方案、人工識別及清除原因，待接受才清除；無關 W2 人工方案 SHALL 保留

#### Scenario: 只有整體狀態失效
- **WHEN** 支撐幾何僅改變全區比較 frame，全部局部布局仍有效
- **THEN** SHALL 確認「布局保留、原跨支撐檢核／搜尋結論不再適用」，不得說全部布局將被刪除

#### Scenario: 舊支撐來源未知
- **WHEN** 將清除的 S1 成果沒有可靠的逐支來源紀錄
- **THEN** SHALL 在清除確認清單標示 S1「來源未知，可能含人工修改」，不宣稱它是自動方案；取消仍保留完整原成果

#### Scenario: 沒有既有成果
- **WHEN** 修改有效而沒有 committed 方案或適用中的整體結論需要清除／失效
- **THEN** SHALL 在正常工程編輯邊界直接按一致交易採用修改，不顯示成果清除確認，不取消 Solver 或清任一 cache；Solver 開啟前的編輯完成及模態期間晚到 callback 保護 SHALL 依 lifecycle「工程編輯與 Solver snapshot 建立須沿既有模態邊界序列化」，不發明 live ID mapping

### Requirement: 取消與未接受的修改保留正式狀態

取消、關閉確認窗、staging 失敗或過時提案被拒絕時，該修改 MUST NOT 改變正式資料、成果、快取、時間、persisted projection、DXF 狀態、dirty flag／reason 或 operation eligibility。若期間有其他流程合法提交較新 state，丟棄提案 MUST NOT 回滾它。MUST NOT 先清成果、取消 worker 或標 dirty 再詢問。

#### Scenario: 原本已 dirty 時取消
- **WHEN** Project 已有未儲存修改，使用者在本次影響確認按取消
- **THEN** SHALL 保留原資料、全部成果與原 dirty flag／reason，不新增本次副作用

#### Scenario: 取消期間有新成果
- **WHEN** 確認窗開啟期間另一仍有效 Solver 成功提交成果，使用者取消本次工程修改
- **THEN** SHALL 保留該新成果，不回復確認窗開啟時的舊快照

### Requirement: 確認須提交仍有效的同一份影響計畫

接受確認時系統 SHALL 驗證修改目標、相關前後相依資料、將被刪除／變更狀態的成果及引用轉移清單仍符合已顯示計畫。若 effects 或目標已改變，SHALL 拒絕舊計畫，重新產生摘要並取得新確認，不能把原同意套到更大清除範圍。無關可見性等變動 SHALL 以目前 state 合併保留。完整 outcome 成功準備後 SHALL 一次提交資料、結果、cache、lifecycle、DXF effects 與 dirty；畫面失敗 SHALL 遵守既有 projection-stale 規則，不部分回滾。

#### Scenario: 接受前清除清單已變
- **WHEN** 等待確認期間受影響構件新增人工方案，使用者接受原摘要
- **THEN** SHALL 不提交原計畫，重新列出實際 effects 並確認，不默默清除新增人工方案

#### Scenario: Commit 後顯示失敗
- **WHEN** 完整工程修改已提交，但成果樹或預覽刷新失敗
- **THEN** SHALL 保留一致的新資料及成果狀態、標記 projection stale，沿既有恢復入口重建畫面

### Requirement: 構件重新命名須原子轉移成果與全部已確認引用

使用者決定 A＋A1：明確修改 WalerID／StrutID／BraceID SHALL 視為同一構件改名，不是 layout facts、連接對象或全域參與集合的工程變更。系統 SHALL 在同一 staged 交易中依 design D9 的 R3 已確認清單，轉移該構件的成果及所有 member ID keys／references，包括 visibility、support_plan_origins、global selection provenance、lifecycle current／retained／evaluated IDs 與自身高程引用。布局、人工來源、score、工程 verdict、原可見性、engineering／optimization applicability 及原計算時間 SHALL 保持不變；同次修改其他欄位仍 SHALL 按其實際相依輸入判斷 effects。

A1：WalerID 改名時 SHALL 同次把全部引用舊 ID 的 Strut／Brace FromWaler／ToWaler 改成新 ID。這些改寫 SHALL 視為同構件引用同步，MUST NOT 依此清除圍令或支撐成果。確認／資訊摘要 SHALL 列被改寫的構件與欄位；純改名若沒有其他成果 effects SHALL 直接提交，不彈成果清除確認、不取消 Solver、不清兩類 cache。

新 ID 空白、重複，或目標成果 key／高程／同 namespace 引用衝突時 SHALL 整次拒絕，MUST NOT 覆蓋、合併衝突或部分轉移。取消、關閉確認、stale、staging／提交前驗證失敗 MUST 保留全部原 state。接受／直接提交前 SHALL 從目前 state 重新 staging，保留較新成果及高程；未設定高程仍未設定，不補 0。MUST NOT 用任意字串替換推測未知引用；無法確定的位置 SHALL 列待確認，於相應 implementation 前釐清，不自行設計 mapping。此為 Workflow／資料一致性要求，不改 Solver 或高程連接規則。

歷史診斷文字與 DXF 原始來源文字 SHALL 原樣保留，允許其中出現舊 ID，MUST NOT 將其當成目前正式 member 引用或做全文替換。未知擴充或 binding 位置若無法確認用途且不能排除承載正式引用，SHALL 在 staging 拒絕整次改名並列明位置，MUST NOT 默認為歷史內容後繼續提交。原資料、成果、引用、高程、時間、dirty、Solver 與 cache SHALL 不變；此驗證拒絕 MUST NOT 彈成果清除確認。已確認不含 member 引用的擴充 SHALL 原值保留。

#### Scenario: 改名保留歷史文字中的舊 ID
- **WHEN** S1 改名為 S1A，歷史診斷文字或原始來源文字仍記載 S1，且所有正式引用均有已確認格式
- **THEN** SHALL 轉移全部正式引用至 S1A，歷史文字原樣保留；不把其中的 S1 視為殘留正式引用，不使成果或整體判定失效

#### Scenario: 未知正式引用在 staging 阻擋改名
- **WHEN** 改名遇到無已確認 schema 的擴充或 binding，無法排除其中承載正式 member 引用
- **THEN** SHALL 拒絕整次修改並列出待確認位置，原 state 全部不變，不以猜測 mapping 部分轉移，不彈成果清除確認、不取消 Solver、不清 cache

#### Scenario: S1 改名保留人工布局與分區狀態
- **WHEN** S1 改為未使用的 S1A，沒有其他工程欄位修改
- **THEN** SHALL 將人工布局、visibility、逐支來源及高程轉至 S1A，保留 Z1 原 engineering／optimization 狀態與時間，不清 partner 或其他成果，不彈成果清除確認

#### Scenario: W1 改名同步所有連接引用
- **WHEN** W1 改為 W1A，S1／S2／B1 的 FromWaler 或 ToWaler 引用 W1
- **THEN** SHALL 同次改為 W1A，轉移 Waler 成果及其 metadata 引用，保留 W1 與 S1／S2 的全部成果、可見性、來源及整體狀態，無清除確認；資訊摘要 SHALL 列出引用改寫

#### Scenario: 新 ID 與既有成果或引用衝突
- **WHEN** 新 ID 已存在，或轉移的成果 key、高程或同 namespace 引用目標衝突
- **THEN** SHALL 拒絕整次修改，原 ID、input 引用、成果、visibility、來源、provenance、lifecycle、高程、cache、時間及 dirty state 全部不變

#### Scenario: 取消或過時提案不轉移任何引用
- **WHEN** 含改名的提案被取消／關閉、stale 或 staging 失敗
- **THEN** SHALL 不轉移 ID、連接引用、成果、visibility、來源、provenance、lifecycle 或高程，也不取消 Solver 或清 cache，不回滾期間其他合法新 state

#### Scenario: 沒有高程的構件重新命名
- **WHEN** Waler、Strut 或 Brace 尚未設定高程而明確改名
- **THEN** SHALL 保持該構件高程未設定，不補 0，無關高程不變；其他已確認成果引用仍依 A＋A1 轉移

#### Scenario: 改名後保存重開
- **WHEN** A＋A1 改名成功後 Save／Open
- **THEN** SHALL 以新 ID 恢復成果、連接、visibility、來源、selection provenance、lifecycle 三個 ID 清單及高程；已確認的正式 member references 不殘留舊 ID，原布局及 applicability 不變

#### Scenario: 改名與其他工程欄位同次修改
- **WHEN** 同一次 draft 包含 ID 改名及長度或材料等實際工程修改
- **THEN** SHALL 先按同構件轉移對齊引用，再對其他欄位依有效輸入比較；清除／狀態失效確認只反映其他欄位 effects，不把改名額外當清除原因
