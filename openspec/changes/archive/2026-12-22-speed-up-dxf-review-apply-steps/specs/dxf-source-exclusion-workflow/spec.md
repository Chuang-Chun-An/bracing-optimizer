## 閱讀導航

- **必讀**：本檔 Requirement 中「成功提交整組來源排除或還原後，正式結果 SHALL 與……重新辨識所得的結果相同」一段，以及最後兩個 Scenario。只有這些是本案的變更。
- **可先跳過**：其餘段落與前六個 Scenario，原文照錄，沒有修改。

## MODIFIED Requirements

### Requirement: 排除後畫面必須反映同一份目前結果

待排除草稿非空時，Review清單與Preview SHALL以不同於正式excluded的明確pending樣式標示對應來源，並顯示pending數量及「尚未重新辨識」狀態。Pending樣式 MUST NOT改變正式ReviewItems、problems、engineering members、connections、completion truth、selection eligibility或hit-test identity；這些工程投影仍 SHALL反映上一次committed result。

成功提交整組來源排除後，Review清單、問題投影、Preview engineering members、正式來源排除樣式、selection、focus、hit index、完成狀態與工程資料 SHALL全部反映同一份committed result，且所有pending樣式與計數 SHALL清除。系統 MUST NOT為減少重繪而保留stale member、stale problem、舊excluded／pending style、舊render-generation hit index或排除前的selectable target。

若原始source geometry與目前viewport bounds未因操作改變，系統 SHALL保留使用者提交前viewport。系統 MAY局部更新changed layers，但局部刷新後的可見工程結果、來源樣式、selection priority與hit-test outcome MUST與正確full refresh等價；若無法安全證明，MUST使用full refresh fallback。

開發者debug內容在未顯示時 SHALL可延後建立，且不得成為pending標記或整組commit完成的前置條件。使用者實際開啟或刷新debug內容時，系統 MUST依目前committed revision產生正式資料；未提交pending可另行標示，但 MUST NOT混入或冒充committed recognition payload。

成功提交整組來源排除或還原後，正式結果 SHALL 與以同樣的排除來源、人工修改、高程及設計設定重新辨識所得的結果相同，包括構件材料來源標記、問題清單內容與排列順序。系統 MUST NOT 因直接採用暫存檢核結果而略過重新辨識後會執行的整理步驟。

此Requirement是Presentation一致性與互動行為，不新增Engineering Hard Constraint、Solver Preference或Temporary Solver Heuristic。

#### Scenario: Pending樣式不改工程truth

- **WHEN** 使用者標記一筆或多筆待排除來源但尚未執行重新辨識
- **THEN** 畫面 SHALL清楚標示pending來源與數量
- **AND** problems、members、relationships、completion status與hit-test identity SHALL仍來自目前committed result

#### Scenario: 成功提交保留 viewport 並更新目前結果

- **WHEN** 整組exclusion commit成功且原始source geometry與viewport bounds未改變
- **THEN** Preview SHALL保留提交前viewport並清除全部pending樣式
- **AND** 構件、問題、正式excluded style、selection／focus與完成狀態 SHALL反映同一份committed result

#### Scenario: 排除後舊 hit target 不得命中

- **WHEN** 整組exclusion commit使一個unresolved source成為正式excluded，或使ReviewItems／可見來源選取資格改變
- **THEN** 先前render generation的source hit index MUST視為失效
- **AND** 後續點擊 MUST使用目前畫面與目前ReviewItems，或安全地不命中
- **AND** MUST NOT選取stale unresolved ReviewItem

#### Scenario: 局部刷新與完整刷新等價

- **WHEN** Presentation判定source geometry未變並使用局部刷新
- **THEN** 使用者可見的正式來源樣式、formal members、problems、selection priority與hit-test outcome SHALL與同一committed result的正確full refresh等價
- **AND** 若等價條件不成立，系統 SHALL使用full refresh fallback

#### Scenario: 開啟 debug 顯示目前 revision

- **WHEN** 使用者在pending存在或整組commit後開啟或刷新developer debug
- **THEN** 正式recognition payload SHALL由目前committed Review revision產生
- **AND** MUST NOT把未提交pending exclusions呈現為已辨識或已正式排除的工程truth

#### Scenario: 隱藏的 developer debug 不阻擋提交

- **WHEN** developer debug目前未顯示且使用者mark／unmark pending或提交整組來源排除
- **THEN** 系統 SHALL完成pending投影或正式Review commit，而不要求先建立完整debug payload
- **AND** hidden debug state MUST NOT改變pending、staging或commit outcome

#### Scenario: 排除後結果等於重新辨識

- **WHEN** 設計模式下整組來源排除提交成功，接著以相同存檔內容重新辨識
- **THEN** 兩者的構件材料來源標記、問題清單內容與順序、訊息與確認狀態 SHALL 相同
- **AND** 提交後 MUST NOT 出現材料來源標記變空、重開後才恢復的情形

#### Scenario: 還原來源後結果等於重新辨識

- **WHEN** 使用者還原先前排除的來源並提交成功
- **THEN** 正式結果 SHALL 與以還原後的排除清單重新辨識所得的結果相同
