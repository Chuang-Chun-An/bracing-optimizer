# 同高程連接規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「同高程是必要條件而非連接保證」「來源整合須保留高程隔離並取消來源拆分入口」「全案驗證與所有計算入口必須一致」。
- **P1 實作前閱讀**：Review 讀「候選與方向證據」「既有關係」「人工決策」「輔助構件」；Main 讀「指定連接」「人工與來源限制」「高程修改」「歷史成果」。對應 [封存設計](../../changes/archive/2026-10-19-enforce-same-elevation-connections/design.md) D2～D8。
- **P2 需要時再讀**：相關高程輸入／保存、來源恢復、圍令分組及 schema 主規格、原 Brace／Joist／CornerBrace／Column 幾何規格。沒有修改該模組時可先跳過精確幾何門檻；不得以本導航略過適用規則。
- **分類**：同高程必要條件為 Engineering Hard Constraint；關係重驗、交易及歷史成果為 Product／Workflow contract；整數精度與來源紀錄為資料契約。沒有新增 Solver Preference 或 Heuristic。

## Purpose

定義使用者設定的中心高程如何約束來源整合、工程連接、構件關聯與下游限制，並規範高程修改後的關係重驗、全案計算驗證及既有成果適用性，避免不同工程平面的構件因相同 XY 位置而誤合併、誤連接或沿用錯誤限制。

## Requirements

### Requirement: 同高程是必要條件而非連接保證

Waler、Strut、Brace、CornerBrace、Beam 之間的正式連接與工程關聯 SHALL 先要求參與構件有有效中心高程，且保存的整數 mm 完全相等，再依原有適用幾何規則成立。差 `1 mm` 即不同高程；MUST NOT 使用平面距離容差、浮點 epsilon、四捨五入或材料／來源組別代替相等判斷。缺值或 requires_review 值 MUST NOT 視為零或有效同高程，包括雙方皆空白。系統 MUST NOT 因同高程而繞過既有有限範圍、方向、唯一性、材料資料合法性或整支原子條件，也 MUST NOT 新增材料與構件種類的配對限制。

#### Scenario: 完全相等與一毫米差
- **WHEN** 兩支構件分別保存 `-3500/-3500 mm` 或 `-3500/-3501 mm`，且 XY 條件相同
- **THEN** 第一組 SHALL 可繼續幾何檢查，第二組 MUST NOT 建立正式連接或其效果

#### Scenario: 同高程但幾何不成立
- **WHEN** 高程相同，但只有無限延長線交點或存在原有多解
- **THEN** SHALL 維持該關係原有 unresolved／ambiguous 行為，不以高程相同補成連接

#### Scenario: 雙方缺值
- **WHEN** 舊資料兩構件均缺高程
- **THEN** SHALL 保留缺值並提示設定，不認定兩者已滿足工程同高程

### Requirement: 中間柱維持原關聯規則

Column SHALL 不設定高程，其原有幾何、斷面、最近合法對象、歧義修補及雙路關聯規則 SHALL 維持。系統 MUST NOT 對 Column 加高程 gate，也 MUST NOT 因此把它複製關聯至每個高程；原唯一性與競爭限制仍 SHALL 適用。托梁配對使用 Column station 時，Column 本身仍不受高程限制，但各 Beam／Strut 之間 SHALL 符合同高程。

#### Scenario: 不同高程支撐競爭同一柱
- **WHEN** 原有 Column 幾何規則對多支支撐無法唯一判斷
- **THEN** SHALL 依既有歧義規則處理，不依支撐高程分組建立多個新關聯

### Requirement: 來源整合須保留高程隔離並取消來源拆分入口

任何會吸收、刪除、替代或合併獨立工程來源的辨識步驟 SHALL 在作用前使用有效高程隔離，包含 connected LINE merge、HATCH 等價 boundary suppression、outline／rail／centerline consolidation、候選去重與最終工程重複檢查。不同高程的獨立構件 SHALL 分別保留可追溯 identity，即使 XY 完全重合；MUST NOT 先合併再依代表構件高程篩選。未知高程的不同 identity MUST NOT 被猜成相同高程而合併。

既有 Waler 跨組不合併保護及 source／root／layer scope SHALL 繼續生效；高程相同不能授權跨組合併。合法新辨識中同高程、同原來源範圍的等價外框／中心線仍 SHALL 沿用既有去重，不把同一構件的 boundary evidence 製造成額外構件。尚未構成工程構件的任意圖元 MUST NOT 被造假為 member。

系統 MUST NOT 提供透過整合前來源個別高程命令，將初次整合結果拆成不同高程構件的操作。現行使用者可設定的辨識用途分組 SHALL 維持圍令第一層／第二層；其他構件類型 MUST NOT 因本次移除而新增層別或分組入口。不同 CAD 圖層名稱 MUST NOT 自動成為新的用途組別或數值高程，亦 MUST NOT 承諾僅靠圖層名稱不同就不會整合。

既有保存且可依原規則唯一恢復的獨立來源高程、來源綁定及已分離構件 SHALL 繼續恢復及參與隔離；入口移除 MUST NOT 清除、補零、合併或要求重新輸入原有效值。正常構件修改、批次明確覆蓋及既有失效／歧義處理 SHALL 維持原契約。系統 SHALL 保留來源追溯資料；只因開啟、保存或續作而遇到已取消的編輯入口 MUST NOT 變更工程資料或新增 dirty。

#### Scenario: 同組來源在不同高程完全重疊

- **WHEN** 同一角色／組別的兩個獨立可辨識來源已有可恢復的不同有效高程，重跑辨識
- **THEN** SHALL 保留兩支來源及各自高程，不因最後去重、早期 LINE 合併或 HATCH suppression 遺失其一

#### Scenario: 初次整合只對整合後構件設定高程

- **WHEN** 新辨識的同一斜撐外框與中心線具有相同有效高程，並符合原有等價整合規則
- **THEN** SHALL 保留單一構件及兩者來源追溯，使用者只能對整合後構件設定個別高程，MUST NOT 提供來源高程拆分入口

#### Scenario: 圍令跨組在相同高程仍分開

- **WHEN** 兩個獨立圍令來源分別分類為第一層與第二層，XY 重合且高程相同
- **THEN** SHALL 沿原規格分別保留，不跨組合併；仍適用的同高程重複／競爭問題 SHALL 照常回報，組別不豁免工程檢查

#### Scenario: 其他構件不新增圖層隔離保證

- **WHEN** 使用者將兩個不同 CAD 圖層都分類為斜撐
- **THEN** SHALL 沿現有斜撐辨識及去重規則處理，不新增斜撐第一／第二層選項，也不以本次 UI 移除改變原整合範圍

#### Scenario: 舊來源高程及已分離構件可續作

- **WHEN** 舊 paused Review 保存可唯一恢復且不同高程的獨立來源，或保存同一構件的外框／中心線 owner 綁定，使用者開啟、保存及續作
- **THEN** SHALL 按原規則恢復其值、綁定及構件身分，不要求已取消的來源設定操作，不因入口移除產生新構件或重新合併已分離構件
- **AND** 原有失配、碰撞及 requires_review SHALL 依既有契約處理，不以此相容性要求繞過

### Requirement: 候選與方向證據只能使用同高程構件

連接候選、terminal competition、Waler 接觸面判側證據、BIM Strut contextual finite span 與候選點來源 SHALL 在最近、unique／competing、多解及 XY 合併前篩除不同高程對象。不同高程的平面 overlap MUST NOT 單獨造成工程 duplicate／significant-overlap／terminal-competition blocker。相同高程的原有 blockers、severity 與幾何條件 SHALL 維持。

unique evidence 優先、competing evidence 的有限判側權限及 member verdict 不反向撤銷已消費方向證據的單向流程 SHALL 維持。不能連接的不同高程構件 MUST NOT 留下 side-only evidence 影響另一平面；不同 members 中同 XY 的候選點 SHALL 可各自存在。

#### Scenario: 排除其他平面後唯一
- **WHEN** terminal 平面上有兩個合格 Waler，但只有一個與 host 同高程
- **THEN** SHALL 只在同高程集合依原有規則判斷唯一性，不保留另一高程造成的競爭或判側效果

#### Scenario: 同平面仍兩解
- **WHEN** terminal 有兩個同高程且同樣合格的 Waler
- **THEN** SHALL 維持原 ambiguity，不以組別、材料、ID 或列表順序選一個

### Requirement: 既有關係與預先計算結果也必須重驗

高程修改、重新辨識、人工修補 replay、候選點採用、雙路決策、暫停續作、來源恢復及座標重新投影後，系統 SHALL 重驗所有受影響正式關係與衍生效果，而非只過濾新候選。已失效的 committed endpoint pair、Beam crossings／Brace contacts、Joist pair、CornerBrace attachment、雙路 shared effects MUST NOT 以保存 ID、crossing station 或既有「正式」狀態繞過高程檢查。

Brace SHALL 維持兩端原子成立，任一必要端失效即不得留下單端正式 connection／forbidden point；DXF 正式化／完成投影 MUST NOT 由該失效 Brace 產生新正式 Project row。Main 已存在的可編輯 row SHALL 保留並回報不符，不自行刪 row 或重選 IDs。Joist 配對不成立 SHALL 沿用原有 failure／ambiguous 語意，MUST NOT 自動把配對來源降為兩個一般梁 fallback。重新投影 station 不等於關係重驗完成。

#### Scenario: 既有 BIM crossings 不再同高程
- **WHEN** Beam 曾保存合法 crossing，但 Strut 高程後來改變
- **THEN** SHALL 撤銷不合格 crossing 及其 station 效果，重驗 assembly 原有條件，不只對舊 crossing 重新投影

#### Scenario: Brace 只剩一端同高程
- **WHEN** Brace 一端指定 Waler 改到另一高程
- **THEN** SHALL 撤銷整支正式連接效果，不保留另一端的正式禁接點

changed-fingerprint 復原 SHALL 允許以完整可追溯的原始來源幾何證明配對，與正式工程線配對共用原有 recovery 幾何容差與 member 唯一性／ambiguity 規則。此備援 SHALL 要求相同角色、完整且相同的正規化來源集合、來源圖層及有效用途組別，逐一證明全部 source geometry 的有限頂點、closed、entity type 與段數；MUST NOT 以相同 handle、子集合、顯示 ID 或放寬容差取代幾何證據。配對成功只證明復原來源，MUST NOT 恢復或補零高程、升級確認、移轉舊綁定或繞過工程關係待確認。缺段、移組、超容差位移、非法證據與多解 SHALL 保持拒絕或既有待確認行為，失敗不修改 live state。

#### Scenario: 只新增無關圖層仍可準備復原
- **WHEN** fingerprint 改變，但完整原始來源與用途組別未改，正式接觸線因高程待確認而退回暫定中心線
- **THEN** SHALL 可透過原始來源幾何建立唯一復原配對，維持組別；舊高程與工程關係仍待確認，不補零或恢復舊效果

#### Scenario: 相同 handles 但來源幾何改變
- **WHEN** handles 相同，但原始來源移動超過既有 recovery tolerance、缺段、增段、非法或改用途組別，且正式工程線也無法依原規則匹配
- **THEN** MUST NOT 提供原始來源幾何備援或僅靠相同 handles 恢復

#### Scenario: 原始來源配對仍須唯一
- **WHEN** 同一舊構件有多個同等合法來源幾何候選
- **THEN** SHALL 沿用既有 ambiguity 拒絕，不以 ID、清單順序或歷史高程選 winner，且不修改目前正式 state

### Requirement: Review 自動關係可重配但人工指定不得被改選

DXF Review 的自動關係 SHALL 可在高程修改後重新辨識／配對，但仍須通過同高程及原有幾何、唯一性規則。明確人工指定的 member 關係失效時 SHALL 保留決策與來源、撤銷其有效效果、標示待確認及原因，MUST NOT 自動替換為另一個同高程對象。使用者重新指定前 SHALL 不得視為有效確認或完成必要工程條件。

人工幾何起終點不必然代表鎖定特定 Waler identity；原決策若只指定幾何，SHALL 沿用原 replay 語意，以新高程及原幾何推導關係。系統 MUST NOT 將所有人工幾何一律升級為人工鎖定關係，或反向把明確指定關係當成自動關係。

#### Scenario: 自動連接改配另一圍令
- **WHEN** Review 自動關係原對象不同高程，而另一支同高程 Waler 唯一符合原規則
- **THEN** SHALL 可重新配對到新 Waler，重建其相關確認與限制

#### Scenario: 人工指定失效但存在替代
- **WHEN** 明確人工指定 W1 失效，而 W2 為合格替代
- **THEN** SHALL 保留 W1 決策為待確認，不改成 W2、不留下 W1 的正式效果

### Requirement: 輔助構件關聯與修補證據須分清權限

Beam–Strut crossing、Beam–Brace contact、CornerBrace–Strut–Waler attachment 及雙路 Strut 正式配對 SHALL 對參與工程關係的適用 members 要求同高程；其原有有限接觸、角度、距離、寬度、pair spacing／midpoint、精確 Waler identity 及多解規則 SHALL 不變。Beam–Brace contact MUST NOT 因此新增 Strut station 或 Solver constraint。

角撐修補 SHALL 允許使用其他高程的合格參考模板；缺 rail 的遮蔽證據 SHALL 允許其他高程來源線。模板與遮蔽屬圖面證據，MUST NOT 授權跨高程工程連接、放寬原辨識門檻或改寫目標高程。paired Beam 的兩個 slot SHALL 各保留其設定，不為滿足配對而強制同值。

#### Scenario: 跨高程模板修補
- **WHEN** 參考角撐不同高程，但符合既有模板資格
- **THEN** SHALL 可作模板；目標最終連接仍須符合目標、Strut、Waler 同高程

#### Scenario: 雙路接受後一支改高程
- **WHEN** 已接受 pair 中一支改到不同高程
- **THEN** SHALL 撤銷不再成立的正式 shared effects 並要求修正，不自動選另一支補成 pair

### Requirement: Main 指定連接保持 IDs 並回報不符

Main 的 Waler／Strut／Brace 高程變更 SHALL 保留目前指定 FromWaler／ToWaler；不同高程 SHALL 明確指出 host、欄位、指定對象及雙方高程，要求使用者修正。系統 MUST NOT 根據舊 DXF 自動關係或鄰近同高程 Waler 改選 Main IDs。工程資料 SHALL 允許逐次編輯及保存暫時不符合求解條件的狀態，不能要求使用者同時修改所有構件才接受高程。

非空連接 ID SHALL 按既有存在性／幾何規則與新高程條件驗證；既有允許留白的欄位 MUST NOT 藉本 change 改成另一套必填規則。明確 ID rename 仍 SHALL 是同構件引用轉移，不等於改連接或補高程。

#### Scenario: Main 不自動由 W2 換 W7
- **WHEN** S1 指定 W2／W7，修改高程後與其中一支不同平面，附近另有合格 Waler
- **THEN** SHALL 保留 W2／W7 欄位、標出不符並阻止計算，不偷偷重新配對

### Requirement: 人工與來源限制必須有可辨認的高程語意

使用者明確設定的 BeamPositions 與四個角撐端部長度 SHALL 解讀為目前 host Strut 高程上的人工工程條件，隨 host 高程沿用，仍須通過原數值／範圍規則，不要求新建完整 Beam／CornerBrace entity。可追溯 DXF 衍生限制 SHALL 依實際來源構件高程、目前 Project host 幾何與指定 Waler 重建，移除失效效果，保留有效人工條件。

新 DXF apply SHALL 保存可追溯衍生來源及正式 ID mapping；只有明確記錄的 DXF contributions SHALL 隨高程依本規格重建。缺少 `engineering_constraint_sources` 的既有非空 BeamPositions／四個角撐端部長度 SHALL 保留原值並照常參與既有驗證與計算，MUST NOT 標為 unknown blocker、要求使用者重新指定或對它們做高程資格檢查。Main 的托梁／角撐位置屬輔助條件，舊檔缺來源或其高程 SHALL 不影響計算資格；這項例外 MUST NOT 豁免全案 Waler／Strut／Brace 本身缺高程的 gate。

系統 MUST NOT 為舊 scalar 新增唯一來源證明／恢復或 unknown 待確認流程，也 MUST NOT 從 scalar、Associated IDs、相似 station 或歷史快照追猜來源。Main／CAD 修改既有欄位時 SHALL 同步其已記錄 contributions，避免舊自動資料復活已改值／已清除條件；未附來源的相同數值提交 SHALL 沿既有 no-op，不強制回填 metadata。舊 DXF 快照 MUST NOT 覆蓋 Main 後續修改的正式幾何／高程／IDs／輔助條件。

沒有有效 contribution 的空欄位或原有零角撐長度 SHALL 保持無額外限制語意，不因缺來源而新增 blocker；Beam station 的合法零位置 MUST NOT 被誤當成空值。

#### Scenario: 人工托梁位置跟隨 host
- **WHEN** 使用者明確設定 S1 BeamPositions，之後只改 S1 高程
- **THEN** SHALL 保留該人工條件並按目前 host 高程解讀，不要求不存在的 Beam 高程欄位

#### Scenario: DXF 托梁與 host 分離
- **WHEN** 已記錄來源 Beam 高程為零，Main 把 host Strut 改為 `1000 mm`
- **THEN** SHALL 重新投影其有效限制、移除不同高程來源的效果，不保留過時 station，且不動無關人工 station

#### Scenario: 舊 scalar 來源不明
- **WHEN** 舊資料的非空 BeamPositions／四個角撐長度缺少 engineering_constraint_sources，且全案正式構件高程、關係及原有數值／範圍檢查通過
- **THEN** SHALL 保留並直接使用原值驗證／計算，不作其高程資格檢查、不建立 unknown blocker、不要求重新指定或唯一來源證明；歷史成果仍依其原生命週期處理

#### Scenario: 舊輔助條件例外不豁免正式構件高程
- **WHEN** 舊 BeamPositions／角撐長度缺來源，但全案任一 Waler／Strut／Brace 本身缺高程
- **THEN** SHALL 照原值保留輔助條件，仍因該正式構件缺高程阻擋全案驗證／計算，不把兩種缺值混為同一 gate

### Requirement: 全案驗證與所有計算入口必須一致

「驗證資料」與全部圍令單根／全域、支撐分區／單支、自動／cache 採用、人工結果重新計算入口 SHALL 在建立可計算快照及使用候選前，共用全案工程驗證。全案正式 Waler／Strut／Brace SHALL 皆須有有效整數高程，指定工程關係及可追溯 DXF 衍生限制 SHALL 符合本規格；不只驗證目前選取構件／Zoning。Column SHALL 豁免高程；未附來源的舊輔助 scalar SHALL 照原值驗證／計算，不以缺來源或其高程阻擋。沒有獨立 Main auxiliary 編輯器不構成略過已記錄可追溯 DXF 限制重建的理由。

失敗 SHALL 定位正式構件缺值、不符關係或已記錄可追溯限制的問題，不啟動搜尋、使用舊 cache 產生新成果、更新既有 verdict／score／時間或 dirty。MUST NOT 將舊輔助 scalar 未附來源當成此處的來源問題。不新增正式構件高程全空白的計算例外。Open／Save 的結構驗證與求解 gate SHALL 分開；失敗工程資料可修正及保存。資料／高程尚未變更時，舊成果查看、可見性與匯出不受計算 gate 阻擋。

#### Scenario: 只算 W1 但另一支缺值
- **WHEN** W1 合格，但全案另一支 Brace 缺高程，使用者驗證、單根求解或人工結果重算
- **THEN** SHALL 同樣回報該 Brace 缺值並停止計算，保留既有成果

#### Scenario: cache 不是豁免
- **WHEN** 有可命中的候選 cache，但目前全案高程／關係驗證失敗
- **THEN** MUST NOT 採用候選建立新結果或改寫 cache／時間

### Requirement: 分區不新增同高程限制

同一 Zoning SHALL 允許不同高程 Strut，只要各自必要連接符合規則及既有分區幾何 gates；MUST NOT 因高程不同自動拆區、改名或跳過原有 Jack 協調。SharedLayoutGroup 的正式 pair 仍 SHALL 依同高程與既有兩 lane 規則驗證，不把 Zoning 允許混合解讀成允許無效 pair。

#### Scenario: 兩個平面同區
- **WHEN** S1、S2 高程不同，但各與自己同高程 Walers 正確連接且原分區幾何 gates 通過
- **THEN** SHALL 允許同區計算並沿用原相鄰及 Jack 間距規則，不以高程重組

### Requirement: 高程修改須依有效相依影響確認及提交

高程修改 SHALL 在隔離副本重驗關係與衍生限制，比較舊／新有效工程輸入，再沿 `scope-engineering-result-invalidation` 的計畫、確認及原子採用契約處理。連接 eligibility 失效即屬必要工程事實變化，不能因 ID／長度／端型文字未變而保留有效性宣稱；但僅數值改變且有效關係、限制與布局輸入均未變，MUST NOT 以「改了高程」全案清除。

受影響 Waler 的有效禁接點及關係資格、Strut 端型／stations／shared 必要條件 SHALL 依前後兩側追查。布局輸入變動清除對應方案，shared 依原新共同單位 closure；只影響整體判定時保留布局並撤銷判定。只在有 committed 成果清除／適用性失效時 SHALL 修改前確認，列人工／隱藏方案及保留範圍；接受後沿前置政策使全部 Solver snapshots stale、取消全部 running workers、清空兩類 runtime cache。沒有這些 effects SHALL 不新增成果清除確認或清 cache。

取消、無效、stale 或 no-op SHALL 保留資料、決策、成果、時間、dirty、cache 及 operation 資格。成功的純高程修改 MUST NOT 使 DXF source／XY binding stale。不能在詢問前先改值、清成果或取消 worker。

#### Scenario: 同 ID 失去同高程資格
- **WHEN** S1 的 IDs／幾何／端型未變，但與指定 W1 不再同高程
- **THEN** SHALL 把關係資格變更納入有效事實，列出實際受影響布局／狀態供修改前確認，不只檢查 scalar Solver input 是否相同

#### Scenario: 無關方案與取消
- **WHEN** 修改只影響 S1 與其有效 Waler 約束，另有無關 S9／W9 人工布局，使用者取消
- **THEN** SHALL 全部保留；接受時也 SHALL 保留無關布局，runtime 全清範圍不等於正式成果全清

### Requirement: 修改造成同高程重複時保留既有身分

已存在的不同 members 因高程編輯變成同高程、且符合原有同角色幾何重複條件時，系統 SHALL 保留全部既有 IDs、來源與使用者資料，回報可定位的 duplicate 問題並阻止驗證／計算；MUST NOT 自動選保留者、合併來源或刪除其中一支。成果影響仍 SHALL 按有效相依規則確認。此規則 MUST NOT 廢除新辨識中同一來源等價 evidence 的原有合法整合。

#### Scenario: 原上下兩支改成同平面
- **WHEN** W1、W2 原不同高程且 XY 重合，使用者將 W2 改為 W1 高程
- **THEN** SHALL 保留 W1、W2 及兩者資料並回報重複，不因重跑去重令 W2 消失

### Requirement: 歷史成果保留但不得冒充已依高程驗證

不含可靠高程規則驗證證據的既有成果 SHALL 保留原布局、verdict、score、來源、可見性與計算時間供查看／匯出，並在成果與輸出狀態呈現「尚未依高程規則驗證」。此狀態 SHALL 與逐支原合法性、部分成果及整體搜尋適用性分開，MUST NOT 把未驗證當成已判工程不合法。Open／Save／Save As／單純驗證資料成功 MUST NOT 重算或升級舊成果證據。

只有新規則下的正式計算／人工重算成功採用，SHALL 對實際採用範圍建立相應證據；其他保留成果仍為原狀態。新計算仍須全案 gate，人工重算後工程 invalid 布局的既有確認保存政策不變。歷史標示 MUST NOT 掩蓋後續實際工程編輯所需的成果清除／適用性撤銷。

#### Scenario: 舊檔有成果但高程缺值
- **WHEN** 舊檔開啟、顯示、保存或匯出
- **THEN** SHALL 保留原布局／分數／時間並顯示高程未驗證，不補零、不重算、不阻擋既有允許的輸出

#### Scenario: 填齊高程但未重新計算
- **WHEN** 使用者填齊高程並通過資料驗證，而某舊布局依有效相依政策仍被保留
- **THEN** 該布局 SHALL 仍標未依高程規則驗證，不因資料 gate 通過升級其成果證據
