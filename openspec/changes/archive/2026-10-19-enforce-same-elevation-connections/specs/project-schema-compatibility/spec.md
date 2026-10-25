# 高程關聯來源及成果證據相容性

## 閱讀導航

- **P0 現在必讀（2 項）**：「選用高程關聯來源須驗證且不得猜測」「成果高程規則證據缺省代表未驗證」。
- **P1 實作前閱讀**：`../../design.md` D3、D7；`../member-elevation-connections/spec.md`「人工與來源限制」「歷史成果」。
- **P2 需要時再讀**：原 capability 的 schema／row／高程區塊驗證；無需修改材料或 Solver 搜尋規格。
- **分類**：Persistence／Workflow contract，不把結構可讀等同工程驗證通過。

## ADDED Requirements

### Requirement: 選用高程關聯來源須驗證且不得猜測

Project SHALL 允許保存有版本的選用工程限制來源資料，描述已記錄的人工／DXF 衍生限制、來源 member 身分及本次匯入到正式 Project 的明確對應；新 DXF apply SHALL 記錄可追溯來源。既有 schema_version 4、Review state 2、input row shape 與整數高程區塊 format_version 1 SHALL 維持；MUST NOT 為此改寫舊 rows 或自動填零。來源資料缺省 SHALL 允許舊檔載入，其非空 BeamPositions／四個角撐長度 SHALL 保留並照常參與原驗證／計算，不作高程資格檢查、不建立 unknown blocker、不要求重新指定或唯一來源證明。理由是 Main 的托梁／角撐位置屬輔助條件，舊檔缺來源或其高程不影響計算資格；正式 Waler／Strut／Brace 自身缺高程仍 SHALL 阻擋全案計算。

已提供區塊 SHALL 完整驗證格式版本、型別、namespace、唯一引用與必要來源證據；未知版本、非法型別、失效正式引用或矛盾的同一輸出來源 MUST 在 hydration 或任何 Save 檔案寫入前拒絕，不丟棄 metadata 繼續。有效資料 SHALL 隨 Open／Save／Save As round-trip 保留；純顯示與序列化 MUST NOT 執行工程重驗或修改正式高程、限制與 dirty。

#### Scenario: 舊檔無來源區塊
- **WHEN** 合法舊檔沒有新增來源資料
- **THEN** SHALL 可開啟並保留非空 BeamPositions／四個角撐長度，通過正式構件高程／關係及原有數值檢查後照原值計算；不要求來源證明／重新指定、不作輔助條件高程資格檢查、不設 unknown blocker，也不猜測或補造來源 metadata

#### Scenario: 非法來源區塊
- **WHEN** 區塊存在但版本未知或正式 host 引用無法唯一對應
- **THEN** SHALL 拒絕載入／保存，保留目前正式 state 及既有檔案，不刪 metadata 假裝成功

### Requirement: 成果高程規則證據缺省代表未驗證

成果 SHALL 以有版本的選用證據記錄高程規則版本及實際採用範圍的工程輸入依據。缺省舊成果 SHALL 可讀、保持原布局／verdict／score／可見性／來源／時間，投影為「尚未依高程規則驗證」，MUST NOT 自動標為非法或已驗證。Open／Save／Save As、單純資料驗證成功 MUST NOT 補造證據或重新計算。

提供的證據 SHALL 驗證結構、版本與正式成果範圍；非法 metadata SHALL 拒絕整筆採用，不能以降級未驗證方式掩蓋損壞。證據 SHALL 隨實際布局保留／刪除／明確改名原子同步，改名只轉移身分引用，不視為新計算。新規則計算成功採用才 SHALL 建立本次實際計算範圍的證據；不升級未參與的舊布局。

#### Scenario: 保存不升級舊結果
- **WHEN** 使用者開啟合法舊成果、保存後重開
- **THEN** SHALL 保持未依高程規則驗證，不修改其 verdict／score／時間或為了保存而啟動工程計算

#### Scenario: 只重算部分範圍
- **WHEN** 新計算正式採用 S1，S9 舊布局依政策保留
- **THEN** SHALL 僅為 S1 寫入此次高程規則證據，S9 仍為未驗證，不以全案資料 gate 已通過升級它
