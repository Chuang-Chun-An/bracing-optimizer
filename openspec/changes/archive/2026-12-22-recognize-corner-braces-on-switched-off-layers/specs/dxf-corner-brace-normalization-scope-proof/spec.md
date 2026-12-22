## 閱讀導航

- **必讀**：R2 的「隱藏狀態」段落，以及最後五個 Scenario（Visibility 不同、整個來源關閉、部分關閉、凍結、單獨隱藏）。只有這些是本案的變更。
- **條件式閱讀**：改到圖塊或 layer 0 繼承時，讀「多層Block與layer0繼承」。
- **可先跳過**：R2 其餘線型、去重與 gap 規則，原文照錄，沒有修改。

## MODIFIED Requirements

### Requirement: R2 有效layer與style／visibility必須依實際繼承解析

系統 SHALL 記錄 nested Block 每個 leaf 的 effective layer／usage／role、顯式與 BYLAYER／BYBLOCK／parent 繼承、resolved style 及 visibility 與 producer。未知、placeholder、unsupported 或矛盾屬性 MUST NOT 被當成相同；不同 role／usage／visibility 不得合併。

同一可靠既有來源組的不同已解析 color／linetype／pattern／lineweight／scale SHALL 可完整提供同一核心的候選分析，MUST NOT 要求整組共同 style 或所有 style 差異均被重畫吸收。Exact duplicate／reverse／covered／partial overlap／exact adjacency SHALL 按 visible R2 的原精確閉區間規則去重；近似去重 SHALL 逐 member 對最終既有代表通過同 R2 全部硬條件，MUST NOT 因僅同組或 style 已解析而自動通過。其餘真實來源／owner／權限邊界、lineage／transform、visibility 與 coverage 仍 MUST 完整；每份原 style／partitions／raw mapping SHALL 保留，不改寫成共同 style。

未通過幾何去重的有效支持 SHALL 原樣保留，與去重結果共同進入完整分析；此結果本身 MUST NOT 被當成整組來源無效。原 DXF LINE 的 resolved pattern SHALL 視為顯示屬性，不重新產生不存在的 dash fragments／gap；真正分離原線的正 gap MUST 保留，不以虛線型態補齊。MUST NOT 按 linetype 名稱指定本體、端板、hidden 或輔助角色。

Metadata SHALL 不改 layer 分類、增刪實體、重繪或改 geometry；不得依 linetype 名稱特判、把未知 style 清成已知，或由一對近線宣稱整體安全。既有來源格式 SHALL 補齊實際繼承／展開轉接；真正缺項依 R5 保留原來源與具名未解，不再觸發舊算法。

隱藏狀態 SHALL 分開記錄圖層關閉（off）、圖層凍結（frozen）與圖元或上層圖塊設為隱藏（invisible），不得只留下「看不見」。同一來源 root 的全部 leaf 都只因圖層關閉而隱藏，且其有效圖層已被指定為角撐時，SHALL 使用與圖層開啟時相同的來源資格與辨識流程；圖層關閉本身 MUST NOT 成為拒絕理由。此放行 MUST NOT 把 leaf 記錄成可見。含凍結、設為隱藏、無法解析，或同時有開啟與關閉 leaf 的來源 MUST 維持未解並依 R5 回報。此為 DXF recognition policy，不是 Engineering Hard Constraint。

#### Scenario: 多層Block與layer0繼承
- **WHEN** leaf 經多層 INSERT 或 layer0 繼承
- **THEN** SHALL 保存完整 parent 鏈與有效解析結果，不只讀最外層 layer

#### Scenario: 已解析patterned重畫的狹義證明
- **WHEN** 某組 resolved patterned 重畫通過 exact 或 visible R2 的直接代表證明，其餘真實來源邊界完整
- **THEN** SHALL 只對該組去重並保留原 style／raw coverage；其他有效支持仍參與完整分析，不要求整 root style 差異全部吸收，不依名稱給特殊權限

#### Scenario: 同組實線與獨立虛線共同辨識
- **WHEN** 可靠同組包含已解析實線型與 patterned 線，部分線彼此不重疊、不能去重
- **THEN** SHALL 保留全部有限支持與原屬性，交同一核心完整分析候選；MUST NOT 因 mixed-style 拒絕整組、丟棄 patterned 或先只取舊 selected 本體線

#### Scenario: 顯示pattern與實際gap分開
- **WHEN** 一條原 LINE 使用非空顯示 pattern，另有實際由兩條原線構成且相隔正 gap 的輸入
- **THEN** 前者 SHALL 使用原 LINE 的有限起終點幾何，後者 MUST 保留 gap；不得把前者拆成顯示 dash 來增減支持，也不得把後者補成整線

#### Scenario: 未知style不能靠近線解除
- **WHEN** style／visibility 仍缺失或矛盾，即使幾何接近
- **THEN** MUST NOT 進行未證明的來源合併；SHALL 回報實際缺項並保留原資料，不以舊辨識成功掩蓋

#### Scenario: BYLAYER與BYBLOCK有明確解析
- **WHEN** layer table 與 parent properties 足以解析繼承或顯式 style
- **THEN** SHALL 保存實際 effective style 與來源，不把 placeholder 當 resolved；所有生命週期使用同一來源轉接規則。

#### Scenario: Visibility不同或無法證明
- **WHEN** leaf 具有不同 visibility、frozen／invisible 或 clipping／style 缺項
- **THEN** SHALL 保留差異與具名缺項並依 R5 處理，不改原 geometry、不以未知值相等授予合併或改走舊辨識。

#### Scenario: 整個來源在關閉的圖層
- **WHEN** 被指定為角撐的圖層為關閉，來源的全部 leaf 都只因此隱藏，其餘來源條件與圖層開啟時相同
- **THEN** 辨識出的角撐、連接與診斷 SHALL 與圖層開啟時相同；唯一允許的差異是內部來源證據與識別碼記錄的「不可見」
- **AND** MUST NOT 因圖層關閉產生 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`
- **AND** leaf 證據 SHALL 仍記錄為不可見，且原因為圖層關閉

#### Scenario: 同一來源部分關閉
- **WHEN** 同一來源同時有開啟圖層與關閉圖層上的 leaf
- **THEN** SHALL 保留整個來源並回報未解，MUST NOT 只採用看得見的部分，也不得合併兩者

#### Scenario: 圖層凍結
- **WHEN** 來源的有效圖層或任一上層圖塊的圖層為凍結，不論是否同時關閉
- **THEN** SHALL 維持 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤，不建立正式角撐

#### Scenario: 圖元單獨設為隱藏
- **WHEN** leaf 或任一上層圖塊設為隱藏，不論圖層是否開啟
- **THEN** SHALL 維持 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤，不建立正式角撐
