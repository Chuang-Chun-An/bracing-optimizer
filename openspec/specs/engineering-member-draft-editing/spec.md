# 工程構件整筆草稿與套用

## 閱讀導航

- **P0 現在必讀（3 項）**：「工程欄位必須共用單筆草稿」「套用必須驗證最終完整草稿」「整筆套用必須保留既有原子交易」。
- **P1 實作前閱讀**：子設定與表格、離開守衛、方向／ID 例外及「既有資料問題不得冒充未套用修改」；原 R1～R6 仍依前六項 Requirement 順序對應。交易影響見 [engineering-input-change-impact](../engineering-input-change-impact/spec.md)，驗證入口見 [main-project-validation](../main-project-validation/spec.md)。
- **P2 需要時再讀**：[原實作設計](../../changes/archive/2026-10-20-edit-engineering-members-atomically/design.md) D1～D5。可先跳過 Solver 搜尋／評分、DXF 辨識、匯出與未實作的錯誤標色提案。
- **規則分類**：Workflow／Implementation Detail；不新增 Engineering Hard Constraint、Solver Preference 或 Heuristic。

## Purpose

讓主畫面圍令、支撐與斜撐的相互關聯欄位先形成同一筆尚未套用的草稿，再由使用者明確套用並一次採用，使修改順序不再讓中間狀態提前改變正式資料、成果或快取，並保留既有工程驗證與未完成資料可編輯政策。

## Requirements

### Requirement: 工程欄位必須共用單筆草稿

Main SHALL 對選定的一筆 Waler／Strut／Brace 提供同一份草稿與「套用」「取消修改」操作。草稿 SHALL 包含該筆所有既有可編輯工程欄位及中心高程；Strut SHALL 同時包含 JackCount、完整 TargetJackRegions、三槽 RequiredJoints、柱／托梁位置及四個角撐長度。Enter、Tab、失焦、選單選取 MUST NOT 提交 Project。草稿可暫時不完整或跨欄矛盾；變更時 SHALL 清楚顯示「尚未套用」，MUST NOT 將草稿當作已套用值。系統 SHALL 同時只編輯一個工程構件，切換前依離開處理要求收尾。

草稿建立／修改／取消 MUST NOT 改正式 input、member elevations、results、visibility、cache、Solver snapshot、DXF state、計算時間或 project dirty；正式預覽及材料統計 SHALL 繼續讀正式資料，不能偷用草稿。草稿長度等局部說明 MAY 讀草稿，但 SHALL 明示未套用。

#### Scenario: 同時修改一般欄位與設定
- **WHEN** 使用者修改 S5 的起終點、Jack 目標、斷點與高程，但尚未按套用
- **THEN** 所有輸入 SHALL 留在同一草稿，正式資料與副作用 state SHALL 原樣保留，畫面 SHALL 標示尚未套用

#### Scenario: 取消修改
- **WHEN** 使用者按取消修改
- **THEN** SHALL 放棄整筆草稿並載入目前正式值，MUST NOT 回滾期間外部已合法提交的新資料

### Requirement: 套用必須驗證最終完整草稿

系統 SHALL 在明確套用時先收集並解析全部草稿，以最終欄位值互相比對，MUST NOT 逐欄與舊 row 比較後提交。既有數字格式、有限值、ID 唯一性、兩端圍令不得相同、位置格式、Jack 完整設定、三槽斷點型別／配對／重複與範圍檢查 SHALL 延用。斷點範圍 SHALL 使用同次草稿的新有效 L_nom，啟用值仍為整數且滿足 0<r<L_nom；高程沿用既有 m parser／空白與未設定語意。

可在不執行 Solver 下一次列出多項可安全判定的輸入問題；無法解析上游值時 MUST NOT 猜數值或捏造下游錯誤。任一編輯層錯誤 SHALL 拒絕整筆、保留完整可修正草稿並以文字指出問題，不發布部分有效欄位。MUST NOT 因整筆套用新增全案基本合法性或求解準備 gate；原可編輯／保存的缺漏或暫時無效分區仍 SHALL 允許依既有編輯規則採用。未改動的既有缺漏欄位 SHALL 保留原編輯容許，MUST NOT 對全部欄位新增必填要求而阻止逐步補完新建構件。

單筆套用 SHALL 只對本構件的完整輸入執行編輯層格式、範圍及內部關聯檢查；既有 ID 唯一性、stale 與交易一致性保護仍 SHALL 保留。雙路群組完整性與兩 lane 的 JackCount／TargetJackRegions 共同契約、共同有效柱位及必要斷點等共同布局資格 MUST NOT 成為編輯層 gate；兩 lane 可暫時不一致，既有全案驗證／計算 SHALL 如實回報違反其既有規則的問題並阻擋計算，而非阻止繼續修改另一支。不同 raw ColumnPositions 與 own RequiredJoints MUST NOT 被新增要求完全相等，既有柱位聯集／各 lane own 槽位語意 SHALL 保留。

解除或修改一支時，原雙路相關成果 SHALL 沿修改前後既有 shared closure 納入成果影響確認與處理，MUST NOT 自動修改另一支的工程欄位；明確 ID 改名所需的既有引用同步例外仍依「整筆編輯不得隱含轉換工程方向或其他構件」處理。本案不新增 partner 一致性拒絕；全案驗證與 Solver input 既有 partner gate SHALL 保留。

本構件可確定的內部合理性 SHALL 在單筆套用檢查：Waler／Strut／Brace 四個座標皆有效時，長度 L SHALL 大於 0；Strut 的 ColumnPositions／BeamPositions 每個已填數字 p SHALL 滿足 p>=0，且有效 L>0 時 SHALL 滿足 p<=L，0 與 L 邊界均允許。數字列表仍允許小數 station，MUST NOT 因此新增整數化或捨入。必要斷點仍依既有 rounded L_nom 使用嚴格 0<r<L_nom，不把兩種邊界混為相同。

上述檢查 SHALL 使用完整草稿的新座標與新位置。缺漏或無效座標時 MUST NOT 以舊長度、零或猜測長度製造越界錯誤；可確定的負位置、格式錯誤仍 SHALL 回報。原本允許且未改動的空欄 SHALL 保留漸進補完語意；填滿但零長、負位置或已知超長均不得以未完成為由採用。非 no-op 的整筆套用 SHALL 檢查本筆所有可判定條件，即使矛盾數值原本已存在且本次只改備註，也須同筆修正後才能提交；原正式資料仍可不修改而保存／檢視。

單筆套用 MUST NOT 檢查圍令引用存在性、跨構件平面／高程資格、材料表存在性、分區共同幾何、雙路完整性／partner 契約、有效目標區域存在性或斷點側別與目標方向；這些 SHALL 留給全案基本驗證或計算準備。ID 唯一性與引用同步安全、stale 及交易保護仍為套用的必要例外。位置重複的既有 warning MUST NOT 在本層升級為拒絕。

#### Scenario: S5 手動完成兩端交換
- **WHEN** 原 S5 為 W6→W5，使用者在草稿依任意順序改為 W5→W6，並完成起終點座標交換後套用
- **THEN** SHALL 只檢查最終兩端與座標，不因修改途中暫時兩端相同而拒絕，不新增自動交換功能

#### Scenario: 以同次新長度檢查斷點
- **WHEN** 原 L_nom=10000、新草稿 L_nom=8000，使用者同時將斷點9000改為7000並套用
- **THEN** SHALL 使用新長度驗證7000並進入既有影響流程；若仍為9000 SHALL 整筆拒絕，不先提交座標

#### Scenario: 多項輸入失敗
- **WHEN** StartX 無法解析，且其中一個斷點槽輸入非整數
- **THEN** SHALL 保留全部輸入並指出這兩項可確定錯誤，MUST NOT 用假定長度再報斷點越界

#### Scenario: 未完成構件可逐步補完
- **WHEN** 新建構件仍有原流程允許留白的欄位，使用者本次只補部分資料並套用
- **THEN** SHALL 依既有編輯容許採用，不因其他未改空欄而新增全案必填 gate；既有編輯層已禁止的非法修改仍拒絕

#### Scenario: 雙路群組可逐筆解除
- **WHEN** 合法 S1、S2 同屬 G1，使用者先清空 S1 的 SharedLayoutGroup 並按整筆套用，其餘本構件編輯輸入合法
- **THEN** SHALL 允許 S1 套用，S2 的工程欄位保持原值；原雙路相關成果沿既有 shared closure 納入影響，全案驗證 SHALL 回報 G1 成員不足且計算入口阻擋
- **AND** 使用者接著清空 S2 的群組並套用 SHALL 允許；G1 成員不足問題 SHALL 解除，其他既有工程／求解檢查仍獨立適用

#### Scenario: 雙路Jack設定可逐筆改成相同配置
- **WHEN** 合法 S2a、S2b 同屬一組，初始均 1/[2] 且有第4個有效 local region；使用者先把 S2a 的 JackCount／TargetJackRegions 改為 2/[2,4] 並整筆套用，群組不變
- **THEN** SHALL 允許 S2a 套用，不替 S2b 改工程欄位；原雙路相關成果沿既有 shared closure 納入影響，全案驗證 SHALL 回報雙路 Jack 設定不一致並阻擋計算
- **AND** 使用者接著把 S2b 改成 2/[2,4] 並套用 SHALL 允許；設定不一致問題 SHALL 解除，不因此保證整體材料布局有解

#### Scenario: 座標齊全的零長構件
- **WHEN** 任一 Waler／Strut／Brace 最終四個座標有效且起終點相同
- **THEN** SHALL 拒絕整筆套用、保留草稿與原正式狀態，指出長度必須大於零

#### Scenario: 柱位與托梁位置的含端點邊界
- **WHEN** Strut 最終 L=10000，各測 p=-1、0、10000、10001 的柱位或托梁位置
- **THEN** -1 與 10001 SHALL 拒絕；0 與 10000 SHALL 通過本範圍條件，其他規則仍獨立適用

#### Scenario: 同次縮短與位置修改
- **WHEN** L 由 10000 改為 8000，原柱位或托梁 9000 同筆改成 7000
- **THEN** SHALL 以新長度檢查並允許；若仍保留 9000 SHALL 整筆拒絕，不先採用座標

#### Scenario: 不能解析長度時仍回報確定問題
- **WHEN** StartX 無法解析，同筆柱位 -1、必要斷點 9000，且其餘斷點型別合法
- **THEN** SHALL 回報座標與負位置錯誤，不捏造 9000 的長度越界或 fallback 至舊幾何

#### Scenario: 已有不合理值需要同筆修正
- **WHEN** 舊正式構件 L=10000 且柱位12000，使用者只改備註後按套用
- **THEN** SHALL 拒絕本次整筆修改並保留草稿，提示柱位越界；同筆修正為7000後才可套用，MUST NOT 改原檔或其他構件

### Requirement: 整筆套用必須保留既有原子交易

通過編輯驗證後 SHALL 對整筆最終資料推導一次有效相依差異，沿既有工程修改確認、stale／rebase、局部成果清除及 cache／DXF／dirty 交易提交。中心高程與 row 欄位 SHALL 在同一交易採用。無外部相關變動時，使用者一次套用最多 SHALL 看到一次彙整成果影響確認；確認期間 effects 改變仍 SHALL 依既有政策重新確認。

草稿 SHALL 綁定建立時的原構件身份與相關正式基準；目標已刪除、移位導致列身份不同或相關正式輸入已變更 SHALL 拒絕過時草稿，不覆寫目前資料，不因套用當下重新擷取 baseline 而漏判。無關成果／visibility 更新 SHALL 沿既有 rebase 保留。錯誤、取消確認或 stale SHALL 保留正式狀態與可修正草稿；no-op SHALL 不確認、不 dirty、不清成果／cache。成功後 SHALL 以新正式值重建乾淨草稿並刷新相關顯示；提交後投影失敗 SHALL 沿既有 projection-stale 政策，不部分回滾。

#### Scenario: 一次套用與一次確認
- **WHEN** 使用者同時修改座標、高程及斷點並接受未發生外部變動的成果影響摘要
- **THEN** SHALL 一次確認後原子提交全部變更及對應 effects，MUST NOT 各欄分開清成果

#### Scenario: 確認取消或全部無變更
- **WHEN** 使用者取消成果影響確認，或整筆正規化後與正式資料相等
- **THEN** 取消 SHALL 保留草稿且不提交；no-op SHALL 返回乾淨狀態，兩者均不產生正式副作用

#### Scenario: CAD 更新同一筆構件
- **WHEN** 草稿建立後 CAD 或其他流程已合法更新同一構件，再套用舊草稿
- **THEN** SHALL 拒絕並提示重新載入，不覆寫外部修改、不將舊草稿寫到新佔用該列的構件

### Requirement: 子設定與表格編輯不得繞過整筆草稿

原獨立「套用斷點」按鈕 SHALL 移除；三槽欄位仍直接可編輯，Enter／Esc SHALL 依整筆草稿鍵盤說明處理，MUST NOT 單獨提交或偷偷還原部分正式設定。Jack 設定子視窗 SHALL 沿既有顯隱／完整目標驗證，主要操作改為「完成設定」，只更新父草稿；取消／Esc／關閉 SHALL 只放棄本次子視窗變更，保留父草稿其他修改。Jack 摘要 SHALL 顯示目前草稿並明示未套用，不能宣稱已更新 Project。

工程表格的編輯／雙擊入口 SHALL 導向同一構件草稿；結束 cell editor 只結束輸入，不提交 Project。表格正式值與正式預覽仍讀正式資料，詳情草稿 SHALL 能看到剛輸入的值。該列在表格本身 SHALL 有持續可見的「未套用」文字、圖示或等價標記，不僅在詳情／短暫status顯示，且 MUST NOT 依賴另一change的錯誤標色；成功套用／no-op／取消修改 SHALL 清除，失敗保留。切換到另一列需先處理舊草稿，標記 MUST NOT 串列；表格 Jack 欄雙擊 SHALL 開啟同一草稿的設定子視窗。

#### Scenario: 完成 Jack 子設定後仍未套用
- **WHEN** 使用者已改 EndY，又在 Jack 子視窗完成2支／目標[4,2]
- **THEN** 父草稿 SHALL 包含 EndY 及canonical目標[2,4]，正式資料 SHALL 仍未改變，只有父層套用會提交

#### Scenario: 斷點無獨立提交入口
- **WHEN** 使用者修改三槽或在斷點欄位按 Enter、Tab、離開焦點
- **THEN** SHALL 僅更新草稿，介面 MUST NOT 出現可單獨提交三槽的套用斷點按鈕

#### Scenario: Inline草稿在表格本列有未套用標記
- **WHEN** 使用者修改工程inline欄位並結束cell editor，但尚未整筆套用
- **THEN** 本列 SHALL 在表格持續顯示可見的未套用標記，正式儲存格值及預覽保持正式資料，詳情可見草稿；標記不依賴錯誤顏色
- **AND** 套用成功或取消修改 SHALL 清除該列標記；失敗 SHALL 保留，切到其他列 MUST NOT 把標記帶錯列

### Requirement: 離開或使用工程資料前必須處理未套用草稿

切換構件／工程頁籤、啟動會替換或修改工程資料的新增／刪除／排序／DXF採用／專案操作，以及儲存、另存、驗證、計算、關閉前，若有變動草稿 SHALL 提供「套用後繼續」「放棄修改後繼續」「留在編輯」三種語意。選擇套用 SHALL 經同一整筆提交流程，成功後才繼續；錯誤、stale、成果確認取消或仍在提交中 SHALL 停止原操作並保留草稿。選擇放棄 SHALL 明確丟棄整筆草稿後才用目前正式值繼續；留在編輯 SHALL 不執行原操作。不存在草稿變動 SHALL 不增加提示。

一般欄位、Jack、斷點與高程 MUST NOT 在 save／validate／solver 收尾時各自自動提交。專案尚未儲存的既有導航守衛 SHALL 在草稿處理後照常生效，MUST NOT 將「套用」誤當成檔案已儲存。未完成的 Jack 子表單 SHALL 先要求完成或取消子表單，MUST NOT 遺失其輸入直接執行外層操作。

草稿守衛對話框開啟時 SHALL 以「套用後繼續」為預設按鈕，Enter SHALL 啟動此操作；Esc SHALL 等同「留在編輯」。鍵盤套用仍 SHALL 經完整編輯驗證與既有成果影響確認，MUST NOT 繞過gate或觸發放棄修改。此規則不更改Jack子視窗及既有成果確認視窗的鍵盤契約。

#### Scenario: 儲存時套用失敗
- **WHEN** 草稿非法，使用者在儲存前選套用後繼續
- **THEN** SHALL 停止儲存，原檔與正式資料不變、草稿保留，MUST NOT 靜默寫入舊值並顯示已儲存

#### Scenario: 驗證前明確放棄
- **WHEN** 使用者按驗證並選放棄修改後繼續
- **THEN** SHALL 清除草稿後驗證目前正式資料，畫面清楚反映草稿已放棄，MUST NOT 宣稱剛才未套用值已通過

#### Scenario: 切換列選擇留在編輯
- **WHEN** 從 S5 切到 S6 時選擇留在編輯
- **THEN** SHALL 維持 S5 的選取與草稿，MUST NOT 將其值寫到 S6

#### Scenario: 草稿守衛的Enter與Esc
- **WHEN** 有變動草稿而開啟守衛，使用者以預設焦點按Enter，或按Esc
- **THEN** Enter SHALL 執行套用後繼續且失敗時停止原操作；Esc SHALL 保留草稿及目前編輯目標、停止原操作，不套用或放棄

### Requirement: 整筆編輯不得隱含轉換工程方向或其他構件

使用者 SHALL 自行輸入最終座標、From／To、station、Jack 目標與side。系統 MUST NOT 因交換兩端而自動鏡射柱／托梁／必要斷點、交換side、替使用者換區域或同步另一支雙路構件。本案 MUST NOT 新增方向對調、群組修改、跨構件ID交換或自動修正工具。已存在且有來源可追溯的輔助條件重建 SHALL 沿原工程交易處理，不冒充本案自動鏡射功能。

**明確ID改名例外**：使用者明確修改WalerID／StrutID／BraceID時，系統 SHALL 沿既有ID／成果／高程及已確認引用同步政策在同一交易更新。WalerID改名 SHALL 同次同步全部Strut／Brace的FromWaler／ToWaler等既有已確認引用；這是同一構件身份更新，不屬本案禁止的隱含工程修改或群組修改工具。MUST NOT 藉例外猜測未知引用、提供跨構件ID交換或自動變更其他工程設定。

#### Scenario: 修改方向後保留手填設定
- **WHEN** 使用者手動改起終點並保留原手填斷點4500／inside，且通過既有編輯驗證
- **THEN** SHALL 保存所填4500／inside，不自動改為L−4500／outside；後續既有全案及求解驗證仍 SHALL 如實報告問題

#### Scenario: Waler改名與其他欄位同筆套用
- **WHEN** 使用者將W1明確改名為未衝突的W1A，並同筆修改另一工程欄位後套用，既有Strut／Brace引用W1
- **THEN** SHALL 在同一交易轉移Waler身份及已確認引用，Strut／Brace的對應FromWaler／ToWaler SHALL 更新為W1A；其他欄位的實際成果effects沿既有政策處理，不把純引用同步算成另一次工程變更
- **AND** 驗證失敗、stale或取消確認 SHALL 不部分改名或同步引用，亦不得因禁止隱含修改而拒絕合法的既有改名政策

### Requirement: 既有資料問題不得冒充未套用修改

系統 SHALL 分辨草稿是否真的改變與草稿是否通過驗證。載入既有零長、越界或缺漏構件但未修改時，MUST NOT 僅因新增檢查失敗就標成未套用或攔住切換／保存／全案驗證。取消修改 SHALL 回復目前正式值並清除未套用狀態，即使正式值仍有待修正問題；全案驗證仍 SHALL 如實回報問題。無實質變更的套用 SHALL 不改正式資料、不顯示成果確認、不 dirty 或清 cache，也不得宣稱該構件已通過工程驗證。真正修改過但非法的草稿 SHALL 保留待套用狀態並沿既有守衛處理。

#### Scenario: 舊問題不是新修改
- **WHEN** 開啟已有越界柱位的構件但未更改任何輸入，再切換列或執行驗證
- **THEN** MUST NOT 因解析失敗新增未套用守衛；全案檢查仍 SHALL 顯示該問題

#### Scenario: 取消後可離開非法舊資料
- **WHEN** 舊構件有零長問題，使用者修改備註、套用失敗後按取消修改
- **THEN** SHALL 清除草稿修改狀態並允許離開或保存既有正式資料，不循環要求修正才能取消
