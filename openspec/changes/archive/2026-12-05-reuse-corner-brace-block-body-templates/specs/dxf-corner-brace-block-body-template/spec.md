# 同圖塊角撐本體模板

## 閱讀導航

- **P0 現在必讀**：T1 資格、T3 每實例來源、T5 當地檢查與 fallback、T7 驗收。
- **P1 實作前閱讀／條件式閱讀**：模板建立讀 T2／T4；人工、Review、Resume 讀 T6；接線見[設計 D1–D6](../../design.md)。
- **P2 需要時再讀／可先跳過**：本 change 的 core／visible-support／scope／body-selection deltas；非模板路徑的 25 mm、完整度排序與 Ownership 演算法沿原規格。

## Purpose

定義同一次辨識中，同一份 CAD 圖塊的第一個合格實例建立角撐本體模板，其他合格實例沿用其局部幾何，同時各自保留原始有限來源、權限與當地工程連接。此能力明確區分允許差異的本體量測、不可共用的來源授權，以及效能與正確性驗收。

## ADDED Requirements

### Requirement: T1 模板僅可共用同一次操作內已證明相同的圖塊內容

本能力 SHALL 屬 DXF recognition policy 與 operation-local Implementation Detail，不改 Solver。模板資格 SHALL 依當次實際圖塊定義及內容、原 leaf 身分、有效 style／visibility、完整實例 path／transform、當次 source fingerprint 與政策依賴證明；MUST NOT 僅憑名稱、名義型號、同 leaf handle、幾何相近、兩個未知值或過往圖檔紀錄判斷。

第一版 SHALL 僅啟用可證明單一來源單位、頂層且不含 nested INSERT／clipping／陣列／未知來源的完整 automatic root。變換 SHALL 僅限有限的 XY 平移與繞標準 Z 軸旋轉，x/y/z scale 各自嚴格等於正 `1.0`、extrusion 為 `(0,0,1)`；其他變換 SHALL 回原完整流程，不降低原辨識能力。不同 INSERT 的 root／elevation owner／authority 永不合併；各實例自己完整、active、auto-only 的 scope SHALL 每次重新確認。Protected／pending／excluded／unknown、composite 與散線 SHALL 保持原路徑。

模板建立順序 SHALL 採原檔固定遍歷順序中第一個完整通過資格的實例，並記錄其原來源身分。不得依 handle 數值、型號或 Y05 名單選特例；重新排序 DXF 可能改變模板建立者，SHALL 記錄並依 T7 驗收，不宣稱首例政策仍與逐 root 量測完全相同。

#### Scenario: 同名但內容不同
- **WHEN** 圖塊名稱相同但定義、leaf／幾何／有效樣式、可見性或當次內容已改變
- **THEN** 系統 MUST 不命中舊模板，SHALL 回原完整流程或為新內容重新建立合格模板

#### Scenario: 同圖塊但某支被人工保護
- **WHEN** 其他實例已有模板，而目前實例涉及人工 target、排除、高程待確認或未知 authority
- **THEN** 系統 MUST 保留目前實例的原保護及原路徑，不借用第一支的 auto-only proof

#### Scenario: 圖塊有兩個來源單位或未支援變換
- **WHEN** 完整分組證明有多支角撐、分組不唯一，或實例有 nested／reflection／scale／clipping
- **THEN** 系統 SHALL 不使用本版模板；原完整流程仍可辨識其多個本體，MUST NOT 強留一支

### Requirement: T2 模板必須由第一個完整合格本體建立

模板建立者 SHALL 走原完整 finite-support、合法 windows／pairs／Bodies 列舉、admission、分組及完整度排名。只有已證明單一單位、唯一 active winner、目前唯一有限關係及原 Terminal／Ownership 資格通過的本體才 SHALL 發布模板。Singleton 的 unproved contour 是否可成立 SHALL 沿原規則，不新增端板完整或 Ownership 必須 proved 的 gate。

模板 SHALL 保存選中本體的局部中心軸／方向、width、有限範圍，以及 selected 支持對原圖塊 leaf／有限區間的索引。不得保存第一支的 owner、活的 scope proof、Waler／Strut 身分或接點作為後續實例的決策。第一支的原 raw WCS 值 MUST 不被 inverse transform 改寫；局部化只產生私有派生模板。

第一個實例不合格、沒有 admitted winner、同分或後續被既有 gate 阻擋時 SHALL 不發布模板；後續實例可依完整流程成為第一個合格建立者。模板建立者的當次來源／定義失效時，依賴它的尚未提交結果 SHALL 失效，不採用過期模板。

#### Scenario: 第一個實例連接失敗
- **WHEN** 固定遍歷中的第一個實例找不到唯一合法本體或當地關係不成立
- **THEN** 系統 SHALL 保存該實例的原 unresolved 結果，不將失敗本體發布為模板；下一個實例仍可完整辨識

#### Scenario: 成功建立模板
- **WHEN** 第一個合格實例完整通過原選擇與工程資格
- **THEN** 系統 SHALL 保存其局部本體及來源索引供本 operation 使用，並保持該實例自身的完整計算證據

### Requirement: T3 每個實例必須建立並完整檢核自己的有限來源一次

每個 INSERT SHALL 由目前 Importer 原始 rows 建立自己的 raw／physical supports／coverage／style 吸收證據，並在第一次供 consumer 使用前完整檢核一次。完整檢核 SHALL 獨立覆蓋實際 raw membership、exact union／任意正 gap、直接近似代表與 deterministic 選擇、atomic coverage、原 bits／方向／ordering／lineage、resolved style、root／scope 與目前 owner；不能只驗 token、類別、producer 自報摘要或只驗 selected Body。

同 root、同一份實際 immutable 資料與相同依賴的後續使用 SHALL 可重用已通過的結構檢核，MUST NOT 為相同資料再次完整執行投影 producer。每次使用仍 SHALL 驗證 active operation、source fingerprint、當前 scope／authority／elevation／activity、實際引用與政策依賴；逐 Body 的 selected IDs、有限區間、terminal carrier/cut 及 witness 查詢仍 SHALL 保留。

跨 root MUST 不共用已驗證的 supports／coverage／scope／權限。不同實例即使圖塊相同，也 MUST 使用自己原 WCS binary64 幾何判定正 gap 與有限覆蓋。新資料、context／依賴漂移、關閉／abort、未知型別或非預期 exception MUST 不命中舊檢核；正確性錯誤 SHALL 停止 staged 採用，不能轉成成功 fallback。生命週期結束 SHALL 釋放模板、共享檢核與 live 引用。

#### Scenario: 同一實例被多個 consumer 使用
- **WHEN** 輸入 bundle／context 的實際 immutable 引用及所有 live 依賴保持相同
- **THEN** 系統 SHALL 只重用當次已完整檢核的 root 事實；後續不得完整重建該投影，逐 Body 與當下授權仍檢查

#### Scenario: 平移令第一支的極小 gap 捨入成零
- **WHEN** 同一局部圖塊的端點為 50 與 `nextafter(50,+inf)`，第一支在大平移後端點同值，而第二支仍有正 gap
- **THEN** 第二支 SHALL 依自己的原 WCS 支持保留該 gap，不得搬用第一支的連續支持或計入 gap 長度

#### Scenario: 檢核失敗或 foreign owner
- **WHEN** 原始 bits、coverage、representative、context、operation、fingerprint 或依賴不符
- **THEN** 系統 MUST 拒絕該共享檢核；corrupt evidence／非預期錯誤 SHALL 沿 staged failure 保護既有 live state，不回傳成功或默認有效

### Requirement: T4 後續實例只重用本體幾何並重新綁定來源

符合 T1–T3 的後續實例 SHALL 直接由局部模板轉換出其本體 frame、midline、width 與有限範圍，省略該實例的完整本體搜尋／分組排名。模板建立者與 fallback 仍 SHALL 遵守原完整列舉，25 mm validity 與 maximality 演算法 MUST 不改。

每個實例 SHALL 依實際 leaf／instance path 及原有限區間，將模板 selected 支持索引唯一對回自己的 raw／physical supports／finite pieces。其 sources／track references／Body identity SHALL 屬目前 root，不保留第一支的工程 IDs／handles。不能用 nearest、相似幾何或 traversal ordinal 代替來源證明；實際 selected witnesses 可分成不同數量的 finite pieces，任何正 gap 與片段有限權限 SHALL 保留，不按第一支的分段或 alias 集合強行合併。

模板幾何 SHALL 為本體量測的單一決策來源；目前 root 有限證據 SHALL 為 source authority、visible union、junction／contour／Ownership 的單一來源。兩者 SHALL 明確分開，MUST NOT 讓模板 centerline／rail extent 偽裝成 raw physical support 或擴張其覆蓋。來源不能唯一對回或出現未證明獨立單位時 SHALL 回完整流程。

#### Scenario: 相同圖塊但 supports 數量不同
- **WHEN** 第一支有 29 supports、後續實例有 32 supports，且其 selected leaf／有限區間仍可唯一證明
- **THEN** 系統 SHALL 保留後續實例的 32 supports 與來源圖，只重用本體幾何；MUST NOT 複製第一支的 29-support bundle

#### Scenario: 原始來源未唯一對應
- **WHEN** 模板 selected 支持無法由目前實例的完整 leaf 路徑與有限來源唯一證明
- **THEN** 系統 SHALL 撤銷該實例模板結果並完整辨識，不借用第一支 witness 或猜配人工 target

### Requirement: T5 每支必須重新通過當地工程檢查並有單次完整 fallback

每個套用實例 SHALL 以自己的真實 finite support intervals，在模板 body frame 內依目前唯一 Waler／Strut span 計算可見長度，不直接複製第一支 visible lengths／admission。每支 SHALL 重新列舉有限關係並通過原 width、唯一關係、slenderness、每端 extension、visible-length gates，重新求交取得自己的接點及工程長度。Terminal、完整當地來源圖、Ownership、正式關係重驗、人工與高程 gates SHALL 依原政策逐實例執行。

任何預期的模板資格／來源映射／當地 admission 或 Terminal／Ownership／formalization gate 失敗，系統 SHALL 清除該實例暫存結果並以原完整流程重算一次，不能試下一個模板 winner 或排除原 winner 後挑下一名。完整流程仍失敗時 SHALL 保存原 unresolved／diagnostics 與真實 owner／handles；不能因其他實例已成功而解除阻擋。Fallback SHALL 使用已有效的本 root 來源證據，不為 fallback 無條件重建相同投影；非預期 correctness failure 依 T3 停止交易。

#### Scenario: 同圖塊放在不同圍令旁
- **WHEN** 幾何模板可用，但目前實例位於其他 Waler／Strut 位置
- **THEN** 系統 SHALL 重新取得當地唯一關係與交點，不沿用第一支的接點、D、formal ID 或高程

#### Scenario: 套用本體被當地 gate 阻擋
- **WHEN** 模板本體 admission、Ownership 或正式化不能成立
- **THEN** 系統 SHALL 完整重算目前 root 一次，讓原排名與 blocker 政策決定結果；MUST NOT 刪診斷或輪試落選 Body 消除問題

### Requirement: T6 候選紀錄與人工資料必須如實保留當次語意

模板建立者與完整 fallback SHALL 保存其完整 hypotheses／admission／disposition ledger。成功套用者 SHALL 保存實際套用的 Body、當次准入／歸屬／關係結果、模板來源對應及全部原始來源；MUST NOT 偽造未列舉的 RailTracks／pairs／Bodies，將未計算候選標為落選、證明不存在，或強行維持舊 602 筆數。由完整 fallback 發現的真正多解與反證 SHALL 保留。

各實例 SHALL 有自己的工程 identity／diagnostic owner／handles 與 deterministic ordering，不能以第一支 identity 作人工 alias。Manual／protected／pending／excluded／高程／confirmation／保存 target 及 Resume／Recovery 資料 MUST 保持；無唯一來源與當前工程關係映射時 SHALL requires-review，不猜配。當次模板與檢核證據 MUST 不進 Project／Review／debug serializer，不加 schema／persistent alias／cross-operation cache。舊政策派生 cache SHALL 經既有 runtime guard 隔離重建，不改原 saved corpus。

#### Scenario: 模板實例沒有重算舊候選
- **WHEN** 某實例成功使用一個模板 Body，舊完整流程曾列出多個 hypotheses
- **THEN** 系統 SHALL 如實記錄本次模板 Body 與計算範圍，不捏造舊候選、停止原因或「皆已排除」的證明

#### Scenario: 舊人工 target 不可唯一續接
- **WHEN** 舊 Body／track identity 無法依當次原來源與工程關係唯一對回
- **THEN** 系統 SHALL 保留原人工資料及 requires-review，MUST NOT 以模板來源、最近點或 CB 顯示編號猜配

### Requirement: T7 幾何差異與完整效能必須分開驗收

正式接線前 SHALL 以目前核准 DXF、assets、程式／環境保存逐實例舊完整流程與新模板 counterfactual ledger，依 root／原來源／Waler／Strut 工程身分配對。核准驗收 corpus 與新增邊界測例中，width 絕對差、中心軸橫向偏移、當地同角色接點 Euclidean 位移、正式 Waler–Strut 長度絕對差 SHALL 各自 `<=0.5 mm`；本體有限 midline 範圍的長度差 SHALL `<=12.0 mm`，等號包含。橫向偏移 SHALL 比較對照 midline 的無限支持軸，不把本體有限端部的約 12 mm 縱向差誤當 0.5 mm 超界；接點 SHALL 依 Waler／Strut 角色配對，不取最近端點。

這些 SHALL 是 DXF recognition 前後驗收界限，不是 Solver tolerance、支持 union／補 gap、人工 mapping 或 runtime 放寬 gate 的 epsilon。角度、各側實際 visible unions、有限端部位置、Terminal／Ownership／diagnostics 全文／owner／ordering 及所有 source bits SHALL 另外逐筆記錄。不能宣稱相同圖塊即數學保證所有未知案例都在此界限；對新 counterexample 超界 SHALL 停止擴大採用並 review，不自動調大界限。正式執行 MUST NOT 每個模板命中仍完整辨識一次以量誤差；開發隔離 oracle 才做雙流程比對。

Y05 SHALL 保持 76 支 formal 與逐支相同 Waler／Strut identities，原始／manual／elevation 資料不變；允許上述幾何差異及 T6 的候選 ledger 改變。未命中、legacy 與其他未受影響工程資料 SHALL 依原契約逐欄相同。其餘核准樣本若也命中模板 SHALL 同樣逐筆驗幾何界限、相同 formal 數／關係及來源權限，不能只驗 Y05。任何新增真正 blocker／遺失獨立工程結果或 Ownership winner 改變 SHALL 阻止驗收，不以誤差預算自動接受。

效能 SHALL 量測從 DXF read 到 World／Review 完成，至少兩模式各一次 warm-up、五組正式 fresh-process 交錯比較，保存每次 wall／階段 inclusive／self、投影建立與完整檢核次數、模板建立／命中／fallback、各 root 分布、環境／code／asset hash 及對應輸出 ledger。正式正常 wall 與 instrumentation SHALL 分開；一次 root producer 與一次獨立結構檢核 SHALL 分別列數，不把同次檢核中的有限子查詢當重建。純估算、免費 oracle 圖、候選減少或 root 比例 MUST NOT 當加速；約 47 秒包含重複投影，不得再與約 30 秒估算相加。若無穩定完整 wall 改善證據 SHALL 保持 inconclusive，不宣稱效能驗收完成。

#### Scenario: Y05 已知最大差異
- **WHEN** 比對包括 `178D -> 18AE` 的核准 Y05 counterfactual
- **THEN** SHALL 記錄約 1299／1311 mm 的本體有限範圍差與約 0.460 mm 的正式長度差，分別依 12.0／0.5 mm 界限驗收，不宣稱全欄位相同

#### Scenario: 驗收界限等號與上界
- **WHEN** 任一工程幾何差恰 0.5 mm 或本體範圍長度差恰 12.0 mm，或其值為上方一個可表示值
- **THEN** 前者 SHALL 符合差異界限，後者 SHALL 停止該項驗收；來源／hard gates 即使差異較小仍須通過

#### Scenario: 隔離試算很快但完整流程未量測
- **WHEN** 使用免費正確圖或未計入來源重綁／live guards 的試算顯示節省時間
- **THEN** 報告 SHALL 明列為上限或局部模型，MUST NOT 宣稱正式全檔已加速或已由 116.9 秒降至 70 秒
