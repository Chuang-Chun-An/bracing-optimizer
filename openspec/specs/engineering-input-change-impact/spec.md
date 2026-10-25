# 工程資訊修改影響與確認

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「先驗證完整修改並識別無變更」、「依修改前後的有效相依輸入決定影響」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義圍令、支撐及斜撐工程資訊修改時的影響推導、成果清除及修改前確認，使使用者能在正式資料變動前看見實際代價並取消，同時保留相依輸入未改變的自動或人工成果，且不改動既有工程限制與求解政策。

## Requirements

### Requirement: 先驗證完整修改並識別無變更

系統 SHALL 在正式修改前解析完整構件草稿，合併一般欄位、高程、Jack 完整設定與必要斷點，沿現有整筆套用、最終跨欄驗證及數值正規化判斷 no-op。失焦、Enter、選單及子設定不得發布中間正式 row。無效、取消、no-op 或 staging 失敗 SHALL 保留資料、全部歷史、驗證、dirty、cache、時間與 operation 資格。不因新成果驗證而在編輯時新增 Solver 幾何／方向／可達性門檻；格式可保存但暫時工程無效者仍可提交。雙路編輯不得自動改 partner 的工程欄位；同構件明確改名引用同步仍沿原契約。

#### Scenario: 同次新長度與斷點
- **WHEN** 使用者修改長度及必要斷點並按套用
- **THEN** SHALL 以同份最終草稿驗證範圍；提交則保留所有歷史並標待驗證，取消則整筆不變

#### Scenario: 正規化後無變更
- **WHEN** 最終草稿與原輸入語意相同
- **THEN** SHALL 不新增失效提示、不取消 Solver、不清 cache 或更動 dirty

#### Scenario: 等價數值與未變設定
- **WHEN** 正規化後的座標值與舊值相同，且整筆含高程、Jack／必要斷點的設定均未改變
- **THEN** SHALL 視為 no-op，資料、全部歷史、驗證、dirty、cache 與操作資格完全不變。

#### Scenario: 完整設定中任一值不合法
- **WHEN** 必要斷點任一槽或 Jack 完整設定無法通過既有編輯驗證
- **THEN** SHALL 拒絕整筆草稿，其他有效欄位也不提交，所有正式資料／驗證不變。

#### Scenario: 暫時無效分區
- **WHEN** 修改可通過既有欄位驗證，但造成求解時的方向／幾何 gate 不成立
- **THEN** SHALL 允許通過既有編輯驗證的草稿提交，保留所有方案並標待驗證，不自動拆分或清除。

#### Scenario: 完整最終設定一次套用
- **WHEN** 同時修改兩端圍令、座標、高程及斷點，最終草稿通過編輯驗證後按套用
- **THEN** SHALL 以同份最終草稿驗證、原子提交；失敗／取消／no-op 保留全部正式狀態，成功實質修改保留排列與勾選並標待驗證。

### Requirement: 依修改前後的有效相依輸入決定影響

成果影響政策 SHALL 改為：任何有效實質工程／材料輸入修改均保留全部已保存排列與勾選，統一把當前單支及組合驗證標待驗證，不再依逐欄相依矩陣清除某些方案。純備註、無工程用途的來源文字及同構件改名 SHALL 保留驗證適用性；改名同步已確認引用。長度、stations、端型、材料、高程、分區及 shared 關係改變的實際工程合法性 SHALL 留給明確的結果驗證依當前條件判斷，不在修改過程中自動重新檢核、搜尋、補料、轉向或縮放。此政策適用 Main 整筆、CAD、材料設定及具／不具設計分區 v1 的專案；DXF Review 尚未匯入的草稿不視為正式成果修改。

**Reason**: 已實作設定路徑另有 v1 換料即重驗、改派拆容器及 legacy 清除，單純取代原通用清除矩陣不足以阻止旁路。

**Migration**: 所有正式設定／工程／材料 mutation 改接統一保留＋pending API，移除即時材料 issues 重驗與容器拆分；設定清冊、入口、寬度、resolver、正式匯入交接保持。

#### Scenario: 斜撐修改改變圍令禁接點
- **WHEN** 斜撐正式幾何修改成功
- **THEN** 圍令與支撐歷史 SHALL 全數保留及原樣勾選，驗證標待更新；不得先刪相關圍令方案

#### Scenario: RC 或材料規格變更
- **WHEN** 圍令 Steel／RC 互換，或支撐材料設定改變
- **THEN** SHALL 保留排列與歷史，讓下一次驗證依目前資格、端型及料長回報問題，不自動重新搜尋

#### Scenario: 改變連接對象
- **WHEN** S1 或 B1 的 FromWaler 由 W1 改 W2
- **THEN** SHALL 保留本支與原／新連接圍令全部歷史，整份驗證待更新；下次依目前投影禁接點與端型判定，不以文字 ID 不同先清結果。

#### Scenario: 幾何修改未改有效禁接點
- **WHEN** 斜撐端點修改後，某相關圍令的有效投影去重禁接點集合及其餘輸入仍相同
- **THEN** SHALL 保留全部歷史／勾選；實質工程修改仍整份待驗證，不再以相依差異決定清除範圍。

#### Scenario: RC 類型變更
- **WHEN** W1 從 Steel 改為 RC，導致相連支撐的端型工程輸入變更
- **THEN** SHALL 保留 W1 及相連支撐歷史、標待驗證，下一次分別報目前鋼配置資格及端部規則；不得自動新算 RC。

#### Scenario: 備註及關聯來源文字
- **WHEN** 只改圍令 Remark，或只改未被工程／Solver 使用的 AssociatedColumnIDs／AssociatedBeamIDs
- **THEN** SHALL 只更新必要資料與 dirty，歷史、驗證適用性、cache 及 Solver 資格保留。

#### Scenario: 只修改目標 Jack 區域
- **WHEN** JackCount、有效柱位及其餘工程輸入未變，只有 TargetJackRegions 改變
- **THEN** SHALL 保留排列、整份驗證待更新；再次工程檢查不因 target mismatch 判人工 hard constraint 失敗。

#### Scenario: 型式材料更換保留人工布局
- **WHEN** T01 甲改乙使 S1 人工方案的 3000 mm 料長不再可用
- **THEN** SHALL 保留人工排列與全部勾選、只 pending，不即時標料長違規；按結果驗證後才回報

#### Scenario: 同次另改長度不能套用材料例外
- **WHEN** 同一次有效修改同時改 S1 材料與長度
- **THEN** SHALL 依統一政策保留全部方案／勾選並 pending，不回走原長度 shared closure 清除，也不執行材料重驗

#### Scenario: legacy 逐支換料仍按原政策清除
- **WHEN** legacy 缺設定區塊，以原 Main 材料欄位改 S1
- **THEN** SHALL 保留原編輯方式但取代本 scenario 舊清除預期，保留全部方案與勾選並 pending，不建立 v1 設定

### Requirement: 雙路支撐依共同布局單位處理

雙路的工程契約仍依目前完整兩 lane、merged piles、必要接點及共同排列驗證。修改其中一支工程條件、改組或解除關係 SHALL 保留兩支各自全部歷史，標待驗證，不按舊 shared closure 清除方案，也不改另一支輸入。真正刪除其中一支只刪該實體構件歷史；存留 partner 的不完整關係由驗證回報。人工共同排列確認仍須依 editor 契約原子更新必要兩 lane。

#### Scenario: 一個 lane 改柱位
- **WHEN** S1／S2 屬同一雙路，S1 柱位修改成功
- **THEN** 兩 lane 歷史與勾選 SHALL 保留，驗證待更新，不先清除任一 lane

#### Scenario: 一個 lane 修改柱位
- **WHEN** G1 的 S1 柱位修改改變兩 lane 的 merged piles
- **THEN** SHALL 保留 S1／S2 共同排列的全部歷史與選用、標待驗證，不刪任何 lane 或其他群組。

#### Scenario: 改變群組成員
- **WHEN** 某支的 SharedLayoutGroup 修改改變原群組及目標群組的共同布局契約
- **THEN** SHALL 保留原／新群組全部現存歷史，當前驗證待更新；不修改 partner 輸入或代選排列。

### Requirement: 有成果變更時先顯示實際影響

一般工程修改既然不清方案，SHALL 以結果頁常駐待驗證提示取代原「將清除方案」確認，不逐次彈出清除清單，不隱式執行結果驗證。既有草稿套用／捨棄／返回及真正刪除構件的確認仍保留。真正刪除確認 SHALL 明確列出將刪除構件及其全部方案數，包含隱藏與人工方案；不得把其他構件的待驗證描述為連帶刪除。

#### Scenario: 一般輸入修改
- **WHEN** 使用者成功套用新的 Jack 數量
- **THEN** SHALL 保留方案並顯示待驗證，不彈「清除該區結果」確認或自動驗證

#### Scenario: 刪除含人工歷史的構件
- **WHEN** 準備刪除有三個方案、其中一個人工方案的 S1
- **THEN** 確認內容 SHALL 列明三個歷史都會刪除；取消保持原資料

#### Scenario: 清除人工方案前確認
- **WHEN** 一般工程修改使人工／隱藏方案需要重驗，或使用者真正刪除該構件
- **THEN** SHALL 一般修改保留所有自動／人工／隱藏方案，只顯示待驗證提示、不彈清除確認；真正刪構件才列明全部歷史範圍並確認。

#### Scenario: 只有整體狀態失效
- **WHEN** 支撐幾何僅改變全區比較 frame，全部局部布局仍有效
- **THEN** SHALL 保留所有布局及勾選、提示待驗證，不說全部方案將刪除，不自動檢核。

#### Scenario: 舊支撐來源未知
- **WHEN** 將清除的 S1 成果沒有可靠的逐支來源紀錄
- **THEN** SHALL 保留未知來源且不猜人工／自動；一般修改保留歷史，真正刪除確認須包含全部未知來源方案。

#### Scenario: 沒有既有成果
- **WHEN** 修改有效而沒有 committed 方案或適用中的整體結論需要清除／失效
- **THEN** SHALL 正常提交有效工程資料，不建方案／批次或假驗證，不彈清除確認；無 effects 的 runtime 沿既有模態政策。

### Requirement: 取消與未接受的修改保留正式狀態

取消、關閉、staging 失敗、無效或過時提案被拒絕 SHALL 不改輸入、歷史、勾選、當前驗證、cache、時間、DXF 狀態與 dirty。不得先標待驗證、清歷史或取消 worker 再詢問。期間其他合法提交的新 state SHALL 保留，不回復舊快照。

#### Scenario: 已 dirty 的專案取消刪除
- **WHEN** 使用者取消刪除構件
- **THEN** SHALL 保留全部歷史、驗證及原 dirty reason，不新增刪除或失效副作用

#### Scenario: 原本已 dirty 時取消
- **WHEN** Project 已有未儲存修改，使用者在本次影響確認按取消
- **THEN** SHALL 保留原 dirty flag／reason、全部歷史與驗證，不新增本次副作用。

#### Scenario: 取消期間有新成果
- **WHEN** 確認窗開啟期間另一仍有效 Solver 成功提交成果，使用者取消本次工程修改
- **THEN** SHALL 保留期間合法新增的較新方案／批次，不回滾至提案舊快照。

### Requirement: 確認須提交仍有效的同一份影響計畫

刪除或其他須確認的正式修改 SHALL 在提交前重驗目標、全部待刪方案及引用仍與顯示計畫一致；新增歷史或範圍改變時 SHALL 重新列明確認，不把先前同意套到更大刪除範圍。一般非破壞性修改 SHALL 重新 staging 完整資料與待驗證 outcome。所有方案／批次／選用／cache／DXF／dirty effects 須一次提交；commit 後顯示失敗不回滾。

#### Scenario: 等待刪除確認時新增方案
- **WHEN** 原確認列三案，但提交前同構件已有第四案
- **THEN** SHALL 拒絕原刪除計畫，重新顯示四案範圍，不靜默刪除新案

#### Scenario: 接受前清除清單已變
- **WHEN** 真正刪除確認期間該構件新增了另一個歷史方案
- **THEN** SHALL 若待刪構件多了歷史，拒絕舊確認、重新列明實際範圍，不把原同意套到新增方案。

#### Scenario: Commit 後顯示失敗
- **WHEN** 完整工程修改已提交，但成果樹或預覽刷新失敗
- **THEN** SHALL 保留完整已提交 state 並啟用 projection guard，不回滾或部分重新提交。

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

### Requirement: 真正刪除才移除全部構件歷史

刪除工程構件 SHALL 沿 result-history-selection 的交易規則刪除該構件所有方案、勾選、驗證與批次引用；其他構件歷史保留並標待驗證。相同文字 ID 日後重建不得恢復已刪歷史。純改名 SHALL 轉移全部歷史與新格式引用，保持方案身分，不視為刪除。

#### Scenario: 改名與刪除不同
- **WHEN** W1 明確改名為 W1A
- **THEN** SHALL 轉移方案／批次／選用／當前驗證引用及連接引用，不刪其歷史；真正刪除 W1A 才移除全部相關方案
