# Spec Delta

## 閱讀導航

- **P0 現在必讀（1項）**：「自動配置只依各支局部目標而跨支撐比較不分區域」。
- **P1 實作前閱讀**：兩項MODIFIED，及`../support-adjacency/spec.md`全部physical pairs；`../../design.md` D2～D4。
- **P2 需要時再讀**：REMOVED替代緣由；既有count／separation／cache／scoring條款未在本delta修改，仍完整適用。

## ADDED Requirements

### Requirement: 自動配置只依各支局部目標而跨支撐比較不分區域

Engineering Hard Constraint：自動候選 SHALL 具有設定的JackCount，全部local actual regions的multiset符合該支自己的canonical TargetJackRegions。目標須存在於既有local effective piles切分的範圍；不存在 SHALL 提供明確local輸入錯誤並在local生成／cache使用前拒絕。Ordinary跨支撐 SHALL 不要求JackCount、targets或任何共同區域相同；不得因missing column、多共同boundary、column chain或目標無唯一共同mapping拒絕或後置filter。Shared內部既有相同count／canonical local targets、共用ordered pieces／全部local centers及local merged piles條件 SHALL 保持。所有跨unit比較 SHALL 使用actual projected全部Cartesian pairs，不依target／local region／ordinal。人工可離開自動targets但仍檢查全部actual spacing及原工程規則；geometry／numeric不可評估保留舊結果。

#### Scenario: 單Jack局部目標獨立

- **WHEN** A的target=[1]、B=[3]，各target存在且local候選符合
- **THEN** SHALL 可進全域搜尋；全部actual投影pair仍須>=500，不要求跨支撐同區

#### Scenario: 不同count可以相鄰

- **WHEN** A count2 targets=[1,3]、B count1 target=[2]且各自local有效
- **THEN** SHALL 各自生成並比較2actual pairs，不做strict max-count subset或ordinal配對

#### Scenario: 重複local targets仍約束全部Jack

- **WHEN** count2 targets=[2,2]
- **THEN** SHALL 兩Jack各在local2並符合既有中隔Steel；重複個數不去重，不轉common multiset

#### Scenario: 不存在的local目標仍拒絕

- **WHEN** 支撐沒有柱卻設定target=[2]
- **THEN** SHALL 在local搜尋／cache使用前以目標不存在拒絕，不能因取消common gate就忽略local輸入錯誤

#### Scenario: Y1A兩支都選第2區

- **WHEN** S13／S14各自local2存在但原共同柱列映射不唯一
- **THEN** SHALL 可進各自local搜尋，再以actual centers全pairs決定spacing；不承諾其他工程條件必有解

#### Scenario: 取消後置共同目標filter

- **WHEN** local候選已符合自己的target，但原共同map會一對多或共同actual multiset不同
- **THEN** SHALL 保留該local候選供新投影assembly，不以COMMON_TARGET_CANDIDATE_MISMATCH丟棄

#### Scenario: shared局部要求保留

- **WHEN** shared兩lane count或canonical local targets不同
- **THEN** SHALL 按既有shared輸入契約拒絕，不把ordinary獨立目標擴張成shared可不一致

#### Scenario: 人工跨local目標仍比較

- **WHEN** 人工移Jack至自己的target外且layout可解析
- **THEN** SHALL 不因target本身invalid，仍比較全部actual投影pairs；不足500按可解析engineering-invalid確認流程

#### Scenario: 失敗不提交部分新成果

- **WHEN** local target錯誤、保留geometry／shared gate失敗或數值無法認證
- **THEN** SHALL 保留舊result／來源，不改input或提交僅marker的半成品

## MODIFIED Requirements

### Requirement: 人工編輯與輸出必須呈現全部千斤頂

輸入畫面 SHALL 區分每支JackCount、canonical local target槽位與Zoning。結果／人工editor／Solver summary SHALL 列全部Jack local位置／actual local region、獨立target multiset及全部相鄰actual投影comparisons；區域不同不是不適用。人工editor SHALL 重用正式validator／pair evaluator並維持draft／confirm／cancel／stale／no-op及可解析engineering-invalid保存。預覽／Excel／材料／DXF SHALL 按實體pieces完整呈現，shared每lane各計一份，來源標示不取代工程警示。

#### Scenario: 雙路雙 Jack 材料與符號

- **WHEN** shared兩lane各2Jack且結果可見
- **THEN** 材料／Excel SHALL 計4Jack，DXF4個正確定位Jack reference；不只計unit一份

#### Scenario: 只改第二支的人工確認

- **WHEN** 只改第二Jack後確認，完整staging且未stale
- **THEN** SHALL 視為真正變更，重算全部actual投影pairs／score／diagnostics再提交；取消或改回全部原pieces仍按cancel／no-op

#### Scenario: Engineering-invalid 結果仍可匯出

- **WHEN** 使用者確認可解析但工程invalid的雙Jack並匯出
- **THEN** SHALL 完整呈現全部pieces與invalid reason／warning及來源，不為匯出重跑Solver或改verdict

### Requirement: 目標區域 multiset 不建立永久 Jack identity

TargetJackRegions SHALL 保留multiplicity與canonical排序，槽位不識別永久實體Jack。Shared兩lane仍須相同canonical local target multiset；result piece_index只識別當前ordered collection。不再建立共同target multiset或永久common Jack／target identity，不反轉或回寫local targets／placements。跨unit SHALL 使用全部actual physical投影pairs，不以local region相等／ordinal配對。人工移動後用全部actual位置重建比較，不重寫formal targets。RequiredJoints沿原三槽position／side與空槽identity，不隨target排序／壓縮；cache等價reuse仍重建當前slot facts。

#### Scenario: 輸入順序正規化與 persisted 拒絕

- **WHEN** 完整合法draft輸入targets[4,2]
- **THEN** SHALL 一次canonical採用[2,4]；persisted loader遇[4,2]仍拒絕而不修復排序

#### Scenario: 重複區域

- **WHEN** count2 targets=[2,2]
- **THEN** SHALL 保留兩個local2目標，各Jack在local2且隔合法Steel；不建或去重common target multiset

#### Scenario: 人工移動改變 ordinal

- **WHEN** 人工移動pieces改變Jack順序／piece_index
- **THEN** ordinal SHALL 隨當前local station順序，formal target multiset不改

#### Scenario: 共同對應不建立永久 Jack 身份

- **WHEN** local targets[2,2]或人工移Jack跨越原共同boundary
- **THEN** SHALL 保留local targets／placements，以全部投影facts比較，不建common mapping／永久Jack identity，不用fact數改每laneJackCount

#### Scenario: 目標排序不重排必要接點槽位

- **WHEN** local targets從[4,2]正規化為[2,4]而RequiredJoints三槽未排序
- **THEN** SHALL 保留必要position／side／空槽配對；不按target ordinal重排／複製required facts，等價cache仍重建slot identity

## REMOVED Requirements

### Requirement: 自動配置逐支符合目標而人工配置使用實際區域

**Reason**: 共同目標映射、strict群組目標與不同共同區域不比較均已取消。

**Migration**: 由「自動配置只依各支局部目標而跨支撐比較不分區域」取代；已保存舊成果照其來源保留。

