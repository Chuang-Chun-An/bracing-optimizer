# 構件套用檢查分層

## 閱讀導航

- **P0 現在必讀**：「套用必須驗證最終完整草稿」新增的本構件長度與位置邊界。
- **P1 實作前閱讀**：全部 scenarios 及「既有資料問題不得冒充未套用修改」；[design.md](../../design.md) D1、D4；tasks 第 1、3 組。
- **P2 需要時再讀**：前置整筆套用案的交易與 ID 引用同步 Requirement；可先跳過錯誤顏色、DXF 辨識及 Solver 搜尋。
- **規則分類**：Workflow／Implementation Detail，提前既有工程邊界的檢查時機，不改 Engineering Hard Constraint 的數值。
- **前置**：本 MODIFIED 標題目前來自 `edit-engineering-members-atomically`；須先將該案同步至主規格，本案不得建立同名第二份主規格或跳過前置。

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: 既有資料問題不得冒充未套用修改

系統 SHALL 分辨草稿是否真的改變與草稿是否通過驗證。載入既有零長、越界或缺漏構件但未修改時，MUST NOT 僅因新增檢查失敗就標成未套用或攔住切換／保存／全案驗證。取消修改 SHALL 回復目前正式值並清除未套用狀態，即使正式值仍有待修正問題；全案驗證仍 SHALL 如實回報問題。無實質變更的套用 SHALL 不改正式資料、不顯示成果確認、不 dirty 或清 cache，也不得宣稱該構件已通過工程驗證。真正修改過但非法的草稿 SHALL 保留待套用狀態並沿既有守衛處理。

#### Scenario: 舊問題不是新修改
- **WHEN** 開啟已有越界柱位的構件但未更改任何輸入，再切換列或執行驗證
- **THEN** MUST NOT 因解析失敗新增未套用守衛；全案檢查仍 SHALL 顯示該問題

#### Scenario: 取消後可離開非法舊資料
- **WHEN** 舊構件有零長問題，使用者修改備註、套用失敗後按取消修改
- **THEN** SHALL 清除草稿修改狀態並允許離開或保存既有正式資料，不循環要求修正才能取消
