# dxf-waler-splitting Specification Delta

## 閱讀導航

- **現在必讀**：「共享來源的角撐必須逐筆唯一轉接」完整 Requirement；它定義同一 DXF source handle 產生多支 CornerBrace 時，切割應放行或拒絕的邊界。
- **修改切割／取消／重播時閱讀**：Scenario「切割、取消與重播使用相同逐筆語意」；三條路徑不得各自建立不同的角撐身分規則。
- **本次可以先跳過**：主規格的材料搜尋、完成匯入 row contract、雙路支撐細節與 UI 操作；既有「切點必須通過長度與禁止點檢查」仍完整適用，本 delta 不修改 `>= 300 mm` Engineering Hard Constraint。

## ADDED Requirements

### Requirement: 共享來源的角撐必須逐筆唯一轉接

當同一個真實 DXF source identity 合法產生多支 CornerBrace 時，系統 SHALL 將 source identity 視為來源追溯證據，不得將它單獨視為 CornerBrace 構件身分或正式關係身分。Gate 2 SHALL 對切割前每一筆 committed CornerBrace relation，依不受顯示 ID 或集合順序影響的完整 relation preservation evidence，在 staged children 中 exact matching 到恰好一筆語意等價關係。此 evidence 是 transient preservation proof，不是永久 relation key，也不進入 persistence。

逐筆工程證據 SHALL 保護原 CornerBrace source、Strut source 與 terminal、正確 Waler child，以及既有 Waler attachment、Strut attachment、fixed length 與 strut-hole station；既有數值比較語意 MUST 保持不變，不得因本 requirement 新增 rounding、容差或 proximity fallback。多筆 relation 共享 source identity 本身 MUST NOT 構成歧義；若任一 committed relation 缺少、出現多筆語意等價候選、改指錯誤 child，或任一受保護工程事實改變，系統 MUST 拒絕完整 mutation，並保留提交前 Parent、children／history、關係、設定、高程、確認及 revision。

#### Scenario: 同來源雙角撐各自唯一保留

- **WHEN** 一個 Parent Waler 上有兩筆有效 CornerBrace relations，兩支 CornerBrace 共享同一 source identity，但各自具有不同且完整的逐筆工程證據，且切點通過 Gate 0、Gate 1 與其餘 Gate 2 檢查
- **THEN** 系統 SHALL 將兩筆 relation 各自唯一轉接到正確 Waler child
- **AND** MUST NOT 只因兩支 CornerBrace 共享 source identity 而回報「既有有效角撐限制無法完整轉接」或拒絕切割

#### Scenario: Y1A W2 的 28000 mm 不受共享來源假歧義阻擋

- **WHEN** 使用 Y1A 既有工程資料對 W2 從目前起點輸入 28000 mm，該距離已通過長度與所有 committed 禁止點避讓，而 CB27、CB28 等 sibling CornerBrace relations 可依逐筆工程證據各自唯一保留
- **THEN** 系統 SHALL 允許流程繼續完成其餘 Gate 2 檢查
- **AND** MUST NOT 只因 sibling CornerBraces 共享 raw source handles 而拒絕切割

#### Scenario: 真實重複或遺失仍拒絕整筆 mutation

- **WHEN** 任一 committed CornerBrace relation 在 staged state 中沒有完整 evidence 相同的候選，或有兩筆以上完整 evidence 相同的候選，或其目標 child 與切割前轉接 authority 不一致；受保護接點、fixed length 或 strut-hole station 改變時可表現為零候選，且不要求與 relation 完全遺失使用不同 diagnostics
- **THEN** 系統 MUST 拒絕完整 mutation
- **AND** Parent、既有關係、history、設定、高程、確認及 revision MUST 保持提交前狀態

#### Scenario: 顯示編號或集合順序不授予關係身分

- **WHEN** same-fingerprint 重建使 CornerBrace 顯示 ID 或來源遍歷順序改變，但每筆 committed relation 的來源與工程證據仍可唯一對應
- **THEN** 系統 SHALL 恢復相同逐筆關係與切割結果
- **AND** MUST NOT 依顯示 ID、list index 或最近距離猜測對應關係

#### Scenario: 切割、取消與重播使用相同逐筆語意

- **WHEN** 相同的共享來源 CornerBrace relations 分別經過新切割、最後切割取消或 same-fingerprint replay
- **THEN** 三條路徑 SHALL 使用相同的逐筆唯一轉接與受保護工程事實語意
- **AND** 任一路徑都 MUST NOT 以 raw source identity 單獨取代 CornerBrace relation identity
