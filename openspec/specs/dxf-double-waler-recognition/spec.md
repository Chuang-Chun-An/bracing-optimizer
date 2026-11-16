# dxf-double-waler-recognition Specification

## 閱讀導航

- **P0 現在必讀**：「寬度分流」「對稱拆分」「每支來源資格」。
- **P1 實作前閱讀**：「來源方向」「子構件身分」「工程線權限」「來源生命週期」及[接觸面](../dxf-waler-contact-face-recognition/spec.md)、[散線](../dxf-waler-loose-line-recognition/spec.md)及[拓撲](../dxf-waler-source-topology-recovery/spec.md)主規格。
- **P2 需要時再讀**：「實圖驗收」及 [共用配置主規格](../double-waler-shared-layout/spec.md)。支撐 Solver 與 Jack 搜尋可先跳過。

## Purpose

定義在保留既有 DXF 圍令來源分組與用途隔離的前提下，如何由寬組來源的對稱幾何唯一辨識兩支實體圍令、保留各自來源及工程線權限，並使配對、解除及來源恢復具有一致且可驗證的行為。

分類：寬度、對稱及分流是 DXF Recognition Engineering Policy；工程連接仍依既有工程資格；來源身分及恢復是資料契約。

## Requirements

### Requirement: 寬度分流不得改變既有來源分組

系統 SHALL 保留既有 geometry/source grouping、root／layer／usage scope、高程與人工資料保護。在局部單支 rail pair collapse 前，系統 SHALL 量測同一合法來源組中覆蓋主要共同縱向範圍的來源長線之整體正交橫向範圍 W；`W >= 700.0 mm` SHALL 觸發雙圍令辨識嘗試，`W < 700.0 mm` SHALL 維持原路徑。W MUST NOT 使用局部候選的 source_width、世界 X/Y 包圍框、斜端板長度或支撐端點距離替代。沒有唯一主要方向或可靠全長證據時 MUST NOT 猜測 W。

達門檻 MUST NOT 直接證明雙圍令。系統 MUST NOT 為湊門檻跨 root 借線、修改原分組、吸收被略過／排除／受保護獨立來源，或用材料／member 關係選擇拆分。既有可靠單一 HATCH／MLINE／完整單構件 envelope SHALL 保留其 authority；僅有對稱中心線不足以將其強拆。雙圍令失敗時只有原路徑本身唯一可靠的單支 outcome 可保留；多解／證據不足 MUST 保持原阻擋，不回退任選局部 pair。

#### Scenario: 門檻包含等號
- **WHEN** 其他條件相同且整組 W 為 699.999、700.0 或 700.001 mm
- **THEN** 前者 SHALL 不觸發，後兩者 SHALL 觸發嘗試；三者均不得僅以 W 宣告雙圍令成立

#### Scenario: 局部寬度不遮蔽整組寬度
- **WHEN** `1272` 的整組主要長線範圍為 828 mm，但舊局部候選回報 442 mm
- **THEN** 系統 SHALL 以 828 mm 進行分流，不以 442 mm 略過

#### Scenario: 短細節不放大觸發寬度
- **WHEN** 一條超出構件的短線未涵蓋主要縱向範圍
- **THEN** 系統 MUST NOT 因該線擴張 W 或取得對稱支持

#### Scenario: 可靠寬單支保持單支
- **WHEN** 800 mm RC HATCH 已唯一證明單一實體，或兩支分屬不同 root／合法來源組
- **THEN** 系統 MUST NOT 僅因寬度或鄰近將來源改造成一組雙圍令

### Requirement: 對稱拆分須區分緊貼與有限間隙

系統 SHALL 先從整組完整縱向長線找可靠整體對稱軸，沿用散線已成立的全長資格：主要線長度至少 100 mm、共同正長區間、兩端投影差各 `<=5 mm`、全長間距變化 `<=1 mm`、鏡射誤差 `<=1 mm`，並正規化重複表示與非等價最大匹配。這些數值作為本雙圍令路徑的具名來源政策，不修改其他來源共用容差。

軸上確有覆蓋主要共同長度、在數值幾何精度內共線的來源長線，且兩側各自成立一支時，該實體線 SHALL 為兩子構件的共用邊界，間隙為 0。軸上「接近」但不共線的線 MUST NOT 被 1 mm 鏡射容差吸附成共用邊界。沒有合格軸上線時，系統 SHALL 尋找軸兩側的對稱內緣；兩內緣的來源支持正交間隙 g SHALL 在整段共同範圍滿足 `0 <= g <= 50.0 mm`，不可互穿。緊貼但缺少可證明共用邊界時 MUST NOT 憑空補線。兩種路徑均 MUST 證明唯一的兩支分解；軸上單一中心線、短細節、較高支持數以外的任意 tie-break 均不能單獨證明緊貼。

#### Scenario: 緊貼共用完整長線
- **WHEN** 整組對稱軸上有完整來源長線，兩側各能建立唯一可靠圍令
- **THEN** 系統 SHALL 以該線作共用邊界並提交 g=0 的兩支分解

#### Scenario: 間隙包含 50 mm
- **WHEN** 合格對稱內緣的最大間隙為 50.0 mm
- **THEN** 系統 SHALL 通過間隙條件；若為 50.001 mm 則不得自動建立雙圍令

#### Scenario: 短軸上線不當接縫
- **WHEN** 20 m 主要範圍中央只有 1 m 軸上細節
- **THEN** 該細節 MUST NOT 當成全長緊貼邊界，亦不得製造缺少的內緣

#### Scenario: 對稱或拆分多解
- **WHEN** 兩個最高 authority 的對稱／匹配結果導致不同外緣、子構件或來源歸屬
- **THEN** 系統 SHALL 保留可定位歧義，MUST NOT 依 ID、handle、輸入順序或浮點微差選擇

### Requirement: 每支來源資格不得由材料一致性替代

拆出的每支 SHALL 各有來源支持的有限兩側外緣、配置軸及正交實測寬度 `250.0 <= width <= 467.0 mm`，均含等號。兩支外框不得互相重疊，唯可共享緊貼接縫；不得採用跨過整組對稱軸、侵入另一支的 442 mm 等錯配。細部歸屬 SHALL 在完整分解及競爭解析後決定，不能先吞掉其他可能構件。

系統 MUST NOT 在辨識／配對階段要求兩支已有相同材料、型式名稱或材料標準寬度，亦不得強制同步規格。每支原材料唯一匹配／人工設定仍獨立處理；配對層不新增空白或不一致 blocker，最終一致性由 Main 驗證及計算 gate 處理。

#### Scenario: 單支寬度兩端合格
- **WHEN** 對列舉出的單一子構件評估寬度，實測為 250.0 或 467.0 mm
- **THEN** 系統 SHALL 通過該支寬度單項檢查；249.999 或 467.001 mm 不通過；整組仍須獨立通過 ≥700 mm 等全部條件

#### Scenario: 配對不先同步材料
- **WHEN** 兩子構件幾何可靠，但規格空白或各自設定不同合法規格
- **THEN** 系統 SHALL 保留幾何配對與各自設定，不因 pair-level 規格一致性阻擋辨識或自動改值

### Requirement: 來源方向須在建立兩支工程線時統一

唯一合法的兩支分解成立後，系統 SHALL 由來源組已證明的無向主軸決定一次共同方向，沿既有幾何端點正規化次序（WCS 端點 tuple 字典序）固定正向，將兩支各自有限工程線均按此方向輸出。接觸面 finalization、重建及 Project row conversion SHALL 保留對應起端／尾端；座標系轉換須一起轉換有向端點，不另按 member 順序選方向。此步驟只交換端點表示，不移動任何實體 geometry、不建立共同世界起點，亦不產生 connection 或 forbidden points。

相同 WCS geometry 下，原始 LINE start/end、source iteration、handle order、child／candidate 第一第二支、顯示 ID 或使用者點選順序 MUST NOT 改變共同方向及對應實體排列。單純整組正反表示 SHALL 正規化為同一來源結果，不作兩個不同 endpoint correspondence；來源無向主軸、構件分解或實體端點證據真正不唯一時仍依原來源歧義規則保守失敗。雙側無連接不另要求支撐證據來選起向。本規則不新增旋轉後尾側不變性要求，Main 正式方向編輯另依共用配置規格處理。

#### Scenario: 來源反向及順序不改變起終方向
- **WHEN** 相同來源組的 W1 LINE 為 left→right、W2 為 right→left，或再反轉任一來源 LINE、交換 entity／child 順序，來源幾何等價且可靠
- **THEN** 系統 SHALL 在建立兩支工程線時統一同一正規化方向，Project rows 保留兩支對應起端與尾端，不因來源表示反轉其中一支的物理排列

#### Scenario: 無連接的對稱組仍能決定方向
- **WHEN** 兩支分解及無向主軸可靠、兩側均無有效或待解關係，整組可用相反方向表示
- **THEN** 系統 SHALL 以幾何正規化選定起向並保留合法雙圍令，不因整組可一起反向而產生歧義 blocker

### Requirement: 子構件身分須區別共同來源與工程分組

同一來源組成功分解 SHALL 一次產生兩支獨立可選 Waler 與一筆自動配對。兩支 MUST 各有穩定的子構件 identity，至少區分 exact parent source、可驗證幾何分量及原用途／高程資格；共同 parent root handles 不得使兩支被 dedup、視為高程身分碰撞或被錯套同一人工決策。顯示 W*／組號 MUST NOT 作永久來源身分。

共用接縫可作兩支 evidence，原始 DXF 不修改；兩份實體材料各自計數。Main 的共用配置組 MUST 與來源第一／第二層用途、DXF assembly identity 分開。人工對 parent 作 source exclusion／restore SHALL 維持 parent 原子範圍，不能留下半支來源；解除共用配對則不刪除或合併子構件。

#### Scenario: 同 root 兩支均保留
- **WHEN** 同一 INSERT 產生兩子構件且來源 handles 相同
- **THEN** 兩支 SHALL 仍有各自 ID、來源選取及高程 subject，不得被當重複來源消去

#### Scenario: 重新編號與反向不誤綁
- **WHEN** 只改 source iteration、LINE 方向或顯示 W*，幾何及來源等價
- **THEN** 子構件、人工設定及解除決策 SHALL 對應同一實體；不得按新 W* 搬移舊決定

### Requirement: 工程線權限須支援零或單側連接

雙圍令 geometry outcome SHALL 先於下游關係成立；系統 MUST NOT 以「另一支沒有關係」反推來源拆分。建立 member terminal relation 時，只有已符合原有限交點、來源、方向及高程資格的子構件才能比較。尚未有 authoritative identity 的 terminal，若沿 terminal 朝 member 本體的來源方向有唯一先遇到的合法實體表面，SHALL 連接該較近子構件；近遠無法可靠區分、既有身份已定或幾何不合格時 MUST NOT 以最近距離改派或強選。

只有單側具有有效正式支撐／斜撐／角撐關係時，無連接者 SHALL 依同一接觸側方向選取自身實體外緣，來源為配對衍生權限，不複製連接、forbidden points 或支撐資料。兩側均無有效連接且無 pending／未解關係時，系統 SHALL 允許兩支以各自來源對稱配置軸完成材料配置；它們 MUST NOT 被標為已證明的實體接觸面或被用作新 terminal 的假 contact evidence。新關係出現時 SHALL 重新建立真實接觸面。

若兩支均有上述關係，幾何配對 SHALL 保留、各支合法真實接觸仍保留，求解資格依共用配置規格阻擋；系統不得為解除 blocker 而改派／刪除其中一支的真實關係。pending 關係 MUST NOT 被當成「無連接」。

#### Scenario: 最近合法子構件取得連接
- **WHEN** 未定 terminal 對雙圍令具有沿 body 方向可唯一排序的合法實體接觸面
- **THEN** 系統 SHALL 使用靠近支撐的那支及原本的有限交點，不連到後方那支

#### Scenario: 無連接者使用自身外緣
- **WHEN** A 已正式確定接觸側，B 沒有任何支撐／斜撐／角撐關係
- **THEN** B SHALL 使用自身相同側外緣，不得直接複製 A 的 WCS 線或連接

#### Scenario: 兩支都沒有連接
- **WHEN** A／B 無有效或待解關係，來源分解可靠且組合有效
- **THEN** 兩支 SHALL 可完成配置軸，不因無 member side evidence 而單獨阻擋該組；實體 contact-face evidence仍標為不適用

#### Scenario: 無連接配置軸不是接觸證明
- **WHEN** 後續辨識／人工新增 member terminal 接近原配置軸
- **THEN** 系統 SHALL 重新用實體外緣及既有 terminal qualification 建立連接，不以可排料就宣告 contact formal

### Requirement: 來源生命週期須安全保存配對及解除

系統 SHALL 依 exact parent＋兩子構件 identities 保存自動配對的解除決策、工程線權限及必要重建版本。解除後，重新辨識、Pause／Resume、排除／還原不得立即自動復活相同配對；兩支仍保留原始來源及可獨立證明的工程結果，配對借用權限 SHALL 重驗，不能因解除而任意刪除兩支。

same-fingerprint 重建 SHALL 重驗目前幾何、來源資格與保存決策；沒有唯一對應時保留待確認，不用近距離／順序／first-match 猜配。changed-content recovery SHALL 只有同角色、assembly 兩支一對一且符合原 recovery 契約才能轉移，否則明示需重查，不保留舊有效 verdict。舊 parent-only 的人工決策不得任意複製到兩個新子構件；有效既有人工正式化及獨立 subject 的保護優先。Completed Project Open／Save MUST NOT 觸發自動拆分或配對。

#### Scenario: 解除後續作
- **WHEN** 使用者解除自動雙圍令後同 fingerprint 暫停續作
- **THEN** 同組 SHALL 維持解除，兩支保留，不自動重組

#### Scenario: Parent 排除與還原
- **WHEN** 使用者排除或還原共同 parent source
- **THEN** 兩子構件工程效果 SHALL 同步重建，解除決策保留，失配決策不得偷偷改配

#### Scenario: 舊人工單支優先
- **WHEN** parent 已有有效人工正式化／獨立保存 subject，不能唯一映射到新子構件
- **THEN** 系統 SHALL 保留該舊權限或待確認，不以新自動拆分覆寫人工資料

### Requirement: 實圖驗收須依來源而非固定顯示編號

Y05 第三層 `assets/sample_dxf/Y05第三層支撐平面圖.dxf` 的 exact root `1272` SHALL 作為主要 acceptance fixture：主要範圍 X=-39000～39000、Y=7972～8800，組軸 Y=8386、軸上有來源長線，兩子構件寬各 414 mm，間隙 0；比較 SHALL 使用原始精度與既有數值等價，不修改 DXF。

驗收 SHALL 分開來源分解、關係、Review、Project 及求解，不宣稱 W9 一例成功即修復所有角撐。五份既有 DXF SHALL 逐 exact source 比較；只接受可由本案門檻及配對權限解釋的變化，不替換原 fixture 或整份重錄基準。

#### Scenario: 1272 唯一兩支
- **WHEN** 現有 Y05 第三層 root `1272` 進行 fresh recognition
- **THEN** 系統 SHALL 保留兩支 414 mm 子構件及共同來源，不能再用跨軸 442 mm 外框作唯一結果

#### Scenario: 未涉及來源保持
- **WHEN** 原五份 fixture 的其他來源不符合本雙圍令分流或有較高單支 authority
- **THEN** 其原來源／外緣／材料及問題 SHALL 保持，只有可追溯的下游連接影響可另列驗收
