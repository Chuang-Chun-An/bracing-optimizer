# 分區高程與跨區工程連接

## 閱讀導航

- **P0 現在必讀（2 項）**：「分區不新增同高程限制」與「設定歸屬不得成為跨區連接障礙」。
- **P1 實作前閱讀**：「來源整合須保留高程隔離並取消來源拆分入口」與 [高程操作](../member-center-elevations/spec.md) 交易條款。
- **P2 需要時再讀**：本檔 的同高程、全案 gate、人工指定及結果 pending requirements 繼續適用；可先跳過搜尋與評分細節。
- **分類**：同區高程來源為明確修改的 Product／工程資料契約；既有同高程完全相等、方向／幾何資格保持 Engineering Hard Constraint。

## Purpose

定義使用者設定的中心高程如何約束來源整合、工程連接、構件關聯與下游限制，並規範高程修改後的關係重驗、全案計算驗證及既有成果適用性，避免不同工程平面的構件因相同 XY 位置而誤合併、誤連接或沿用錯誤限制。

## Requirements

### Requirement: 同高程是必要條件而非連接保證

Waler、Strut、Brace、CornerBrace、Beam 之間的正式連接與工程關聯 SHALL 先要求參與構件有有效中心高程，且保存的整數 mm 完全相等，再依原有適用幾何規則成立。差 `1 mm` 即不同高程；MUST NOT 使用平面距離容差、浮點 epsilon、四捨五入或材料／來源組別代替相等判斷。缺值或 requires_review 值 MUST NOT 視為零或有效同高程，包括雙方皆空白。系統 MUST NOT 因同高程而繞過既有有限範圍、方向、唯一性、材料資料合法性或整支原子條件，也 MUST NOT 新增材料與構件種類的配對限制。

圍令接觸側的平面判讀 SHALL 依「正式候選與平面判側證據必須分開」使用有界跨高程 side-only evidence；它不是本條定義的正式連接或工程關聯。該例外 MUST NOT 改寫正式 identity、endpoint、From／To、CandidatePoint 採用、forbidden points、Beam／CornerBrace association 或 Solver 限制。

#### Scenario: 完全相等與一毫米差
- **WHEN** 兩支構件分別保存 `-3500/-3500 mm` 或 `-3500/-3501 mm`，且 XY 條件相同
- **THEN** 第一組 SHALL 可繼續幾何檢查，第二組 MUST NOT 建立正式連接或其效果

#### Scenario: 同高程但幾何不成立
- **WHEN** 高程相同，但只有無限延長線交點或存在原有多解
- **THEN** SHALL 維持該關係原有 unresolved／ambiguous 行為，不以高程相同補成連接

#### Scenario: 雙方缺值
- **WHEN** 舊資料兩構件均缺高程
- **THEN** SHALL 保留缺值並提示設定，不認定兩者已滿足工程同高程

#### Scenario: 判側成功仍不是跨高程連接
- **WHEN** 0 mm 支撐的合格平面證據協助 100 mm 圍令選出實體外緣
- **THEN** 該圍令 SHALL 可取得正式接觸面，但支撐 MUST NOT 因此連至該圍令或對其產生禁接點

### Requirement: 中間柱維持原關聯規則

Column SHALL 不設定高程，其原有幾何、斷面、最近合法對象、歧義修補及雙路關聯規則 SHALL 維持。系統 MUST NOT 對 Column 加高程 gate，也 MUST NOT 因此把它複製關聯至每個高程；原唯一性與競爭限制仍 SHALL 適用。托梁配對使用 Column station 時，Column 本身仍不受高程限制，但各 Beam／Strut 之間 SHALL 符合同高程。

#### Scenario: 不同高程支撐競爭同一柱
- **WHEN** 原有 Column 幾何規則對多支支撐無法唯一判斷
- **THEN** SHALL 依既有歧義規則處理，不依支撐高程分組建立多個新關聯

### Requirement: 來源整合須保留高程隔離並取消來源拆分入口

吸收／刪除／替代／合併來源的辨識步驟 SHALL 繼續在作用前以有效高程隔離，包括 LINE merge、HATCH suppression、outline／rail／centerline consolidation、候選去重及工程重複檢查。不同高程獨立來源保留各自 identity，即使 XY 完全重合；未知高程不得猜成相同後合併。Waler 跨第一／第二層不合併及既有 source／root／layer scope 保護維持；同高程不授權跨來源組合。合法同高程同來源的等價 evidence 仍依原規則整合，不製造額外構件。

SHALL 不提供整合前來源個別高程／來源拆分命令，不從 CAD 圖層名稱自動推定高程或增加 DXF 用途層別。v2 新增設計分區指派 SHALL 只作用於目前可安全識別的正式構件，並非新的辨識來源分組；不可只因不同設定分區就拆開尚未辨識的原始圖元，也不可為設定高程假造工程構件。既有獨立歷史構件及來源保護保持。

#### Scenario: 分區不是來源拆分工具
- **WHEN** 同一來源的外框與中心線已合法整合成一支 Waler，使用者建立兩區
- **THEN** SHALL 不將原圖元拆成兩支或接受原始來源 ID 作為兩個構件；需先有合法獨立正式身分才能分別設定

#### Scenario: 不同高程來源與同高程跨組
- **WHEN** 已有可證明的不同高程獨立來源，或第一／第二層圍令同高程
- **THEN** SHALL 分別維持高程隔離及跨組保護，不因設定清冊重建就合併

#### Scenario: 同組來源在不同高程完全重疊
- **WHEN** 同一角色／組別的兩個獨立可辨識來源已有可恢復的不同有效高程，重跑辨識
- **THEN** SHALL 保留兩支來源及各自高程，不因最後去重、早期 LINE 合併或 HATCH suppression 遺失其一

#### Scenario: 初次整合只對整合後構件設定高程
- **WHEN** 新辨識同一斜撐外框與中心線具相同可靠有效高程且原等價整合合法
- **THEN** SHALL 保留單一構件及兩者來源追溯；v2 只指派此構件分區，舊模式只對整合後構件個別設定，均不提供來源拆分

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

### Requirement: 正式候選與平面判側證據必須分開

正式連接候選、terminal competition 與候選點來源 SHALL 在最近、unique／competing、多解及 XY 合併前篩除不同高程對象。Waler 接觸面另以通過原平面 terminal 幾何資格的 member 建立判側證據；此查詢 SHALL 不分高程，只授權選出該 Waler 來源 envelope 的實體外緣。不同高程的平面 overlap MUST NOT 單獨造成工程 duplicate／significant-overlap／terminal-competition blocker。相同高程的原有 blockers、severity 與幾何條件 SHALL 維持。

BIM Strut contextual finite span（圖塊支撐由兩側圍令決定的範圍）SHALL 先只用與該 Strut 高程相容的 Waler 決定。只有同時符合下列條件時，系統 SHALL 改用全部 Waler 再以原規則決定一次：
- 同高程範圍為 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；
- 高程篩選確實移除了至少一支 Waler。

改用全部 Waler 能唯一決定範圍時，SHALL 以此範圍建立正式 Strut；仍無法決定或多解時，SHALL 保留同高程範圍原本的結果與訊息。範圍只決定 Strut 的幾何與顯示，MUST NOT 授權連接：正式 From／To 仍只接同高程 Waler。範圍所選的 Waler 若只因高程而不能相接，SHALL 視為未連接（連接類問題），MUST NOT 另報「無法建立交點」之類的幾何錯誤。高程完整且同高程範圍可決定時，結果 SHALL 與本規則前完全相同。

unique evidence 優先、competing evidence 的有限判側權限及 member verdict 不反向撤銷已消費方向證據的單向流程 SHALL 維持。不同高程的 side-only evidence SHALL 只供接觸面選側，MUST NOT 流入正式 terminal competition 或任何關聯／限制；不同 members 中同 XY 的候選點 SHALL 可各自存在。

#### Scenario: 排除其他平面後唯一
- **WHEN** terminal 平面上有兩個合格 Waler，但只有一個與 host 同高程
- **THEN** SHALL 只在同高程集合依原有規則判斷唯一性，不保留另一高程造成的正式連接競爭；另一高程只有通過獨立平面幾何資格才可提供 side-only 判側證據

#### Scenario: 同平面仍兩解
- **WHEN** terminal 有兩個同高程且同樣合格的 Waler
- **THEN** SHALL 維持原 ambiguity，不以組別、材料、ID 或列表順序選一個

#### Scenario: 側向幾何相同但高程不同
- **WHEN** 只有不同高程 member 通過目標圍令的平面 terminal 資格，且依原 unique-first 政策有唯一可靠側向
- **THEN** SHALL 以該證據選接觸側；其高程、用途及來源仍可追溯，正式關係維持未連接

#### Scenario: 其他高程不能搶走既有正式身分
- **WHEN** terminal 已正式指向同高程 W1，另有不同高程 W2 與其平面重疊
- **THEN** W2 SHALL 可依平面資格獨立取得判側證據，但 MUST NOT 改派 W1 的 terminal、延長／移動該 member 或製造 W2 的連接競爭

#### Scenario: 圖塊支撐缺高程仍顯示

- **WHEN** 圖塊支撐 S 缺有效中心高程，兩側圍令有高程，用全部圍令可唯一決定 S 的範圍
- **THEN** S SHALL 成為正式 Strut 並顯示該範圍，兩端未連接；S 的問題 SHALL 只屬連接類，S 可加入設計分區；兩側圍令 SHALL 可用 S 判側

#### Scenario: 圖塊支撐補對高程後相接

- **WHEN** 使用者把 S 指派到與兩側圍令同高程的分區並重新驗證
- **THEN** S SHALL 依同高程範圍正式連接兩側圍令；指派到不同高程時 S SHALL 仍顯示、仍未連接、仍可改指派

#### Scenario: 清除分區高程不使支撐與角撐消失

- **WHEN** Y1A 已辨識的圖塊支撐與角撐，其中一個分區的高程被清除
- **THEN** 支撐與角撐本體 SHALL 仍存在並顯示；所有正式連接（含角撐連接）SHALL 只存在於同高程且有效的構件之間，缺高程者未連接

#### Scenario: 用全部圍令仍決定不了

- **WHEN** 上下層圍令在平面重疊又缺高程，用全部圍令決定 S 的範圍為多解或不完整
- **THEN** SHALL 保留同高程範圍原本的 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`，不建立 S，不以順序或 ID 選一個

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

Beam–Strut crossing、Beam–Brace contact、CornerBrace–Strut–Waler attachment 及雙路 Strut 正式關係 SHALL 對適用參與 members 要求有效且相同的整數 mm 高程；原有有限接觸、寬度、pair spacing／midpoint、exact Waler identity 與各自工程限制 SHALL 維持。Beam–Brace contact MUST NOT 因此新增 Strut station 或 Solver constraint。

唯一新增權限為明確人工雙路設定：可略過自動找尋的間距、自動角度、overlap 與 automatic 長差門檻，亦可在未正式自動 edges 間裁決 partner 選誰；MUST NOT 解除高程不符／缺值、來源不唯一、Waler identity 未唯一、exact canonical Waler pair 不同、正式無向角差 > 5°、長差 > 5 mm、既有設定占用或其他正式工程 blocker。數值界限沿用既有比較政策，不能把所有自動 graph ambiguity 當成正式 occupation，也不能以人工來源覆蓋已有正式 pair。

Canonical Waler 比較 SHALL 使用既有方向正規化；相反 axis 表示同一 exact pair 不視為不同連接，其他正式條件仍獨立。自動與人工有效設定使用同一正式效果 contract；保存人工定義日後失效 SHALL 保留設定／原因、暫停 shared effects、依既有 blocker 阻止完成且不自動換 partner，同來源恢復合法後重驗恢復。

角撐修補 SHALL 允許其他高程的合格模板與缺 rail 遮蔽來源；這些屬圖面證據，MUST NOT 授權跨高程連接、放寬該修補辨識門檻或改寫目標高程。paired Beam 兩 slot SHALL 保留各自設定，不為滿足配對強制同值。上述人工雙路例外不得延伸到 Beam／CornerBrace 等其他關係。

#### Scenario: 跨高程模板修補

- **WHEN** 參考角撐不同高程但符合原模板資格
- **THEN** SHALL 可作模板；目標最終連接仍須符合其適用 members 同高程

#### Scenario: 雙路接受後一支改高程

- **WHEN** 已保存人工 pair 中一支改到不同高程
- **THEN** SHALL 保留失效設定、撤回正式 shared effects 並要求修正，不自動改 partner；同來源合法後重驗恢復

#### Scenario: 人工可解 partner 歧義但不能解高程不符

- **WHEN** S1 在自動圖有 S1/S2 與 S1/S3 未正式 partner ambiguity，使用者人工指定 S1/S2
- **THEN** 若全部正式條件通過 SHALL 可建立設定，不被未正式 S1/S3 edge 阻擋
- **AND** 若 S1/S2 高程差 1 mm、缺值或待確認，MUST NOT 因指定 partner 建立正式效果

#### Scenario: 相反方向同一 exact Waler pair

- **WHEN** S1 W10→W20、S2 W20→W10，僅 axis direction 相反且既有 canonical normalization 等價
- **THEN** SHALL 視為同一 exact pair，不以 from/to order 相反拒絕人工配對
- **AND** W10/W20 與 W10/W21 不能因同 chain、鄰近或 type 視為相同

#### Scenario: 自動間距超限但其他正式條件通過

- **WHEN** 人工選兩支間距 1,280 mm，來源、高程、精確圍令、5°／5 mm 及 occupation 等正式條件皆合法
- **THEN** SHALL 允許人工設定並只提醒超出自動搜尋範圍，不改自動門檻

#### Scenario: 既有托梁及角撐不取得人工雙路例外

- **WHEN** 人工雙路設定後重建 Beam crossing、Joist pair 或 CornerBrace attachment
- **THEN** SHALL 仍遵守各自原有高程、有限幾何、spacing／midpoint 及多解規則，不因人工雙路取得額外工程權限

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

「驗證資料」、所有自動／cache 求解採用與人工配置重算，SHALL 保持既有全案工程 gate：正式 Waler／Strut／Brace 須有有效整數 mm 高程，必要關係與可追溯衍生限制符合規則；Column 豁免、無來源舊 scalar 沿原值，不猜來源或補零。失敗不啟動搜尋／使用 cache 生成新案、不改 verdict／score／求解時間。Open／Save 結構與工程 gate 分離。

獨立「結果驗證」不是生成配置的計算入口，SHALL 收集相同工程問題並按受影響範圍標無法驗證，對其他前提完整的範圍繼續檢查，不因無關缺值讓所有構件都無法取得目前狀態；不得對必要關係缺值／異高程範圍發布通過。此例外不放寬新搜尋、候選採用或人工編輯原有 gate，不修改相同高程的整數完全相等規則。

#### Scenario: 無關 Brace 缺值
- **WHEN** W1 前提完整，而全案無關 Brace 缺高程
- **THEN** 新搜尋／人工重算仍 SHALL 阻擋；明確結果驗證則回報 Brace 問題，對可確定不相依的 W1 完成檢查，不以未知關係補出禁接點

#### Scenario: 只算 W1 但另一支缺值
- **WHEN** W1 合格，但全案另一支 Brace 缺高程，使用者驗證、單根求解或人工結果重算
- **THEN** SHALL 自動求解／人工重算仍回報缺值並停止；專用結果驗證回報缺值並可完成不相依且必要前提完整的範圍。

#### Scenario: cache 不是豁免
- **WHEN** 有可命中的候選 cache，但目前全案高程／關係驗證失敗
- **THEN** SHALL 全案 gate 失敗時不可用 cache 新建方案／改時間；舊排列可保留等待明確結果驗證。

### Requirement: 分區不新增同高程限制

此舊條款 SHALL 僅適用尚未明確轉換的 legacy／設定 v1：原 Zoning 可含不同高程 Strut，只要各自連接與分區幾何 gate 通過，不自動拆區／改名或跳過 Jack 協調。新設定 v2 SHALL 明確取代其混高程操作語意：同區四類一般構件高程必須從同一分區值解析，不接受逐支例外。不同方向支撐仍分區；同區 physical Struts 的原 `<= 5°`、From→To 同向、排序投影及全部 Jack 規則維持，不藉同高程放寬。

SharedLayoutGroup 兩支正式 Strut SHALL 屬於同一有效設計分區，才可繼續驗證既有雙路高程、pair membership、canonical orientation／axis、Support Zoning 方向、排列、Jack／Shim／必要接點及兩 lane 等資格；任一未分區或分屬不同區 SHALL 無正式雙路計算資格，即使型式及高程完全相同也不例外，不合併分區或跨區協調 Jack。同區只是計算資格的必要條件，不代表其他工程資格自動成立。

單支明確改派造成的暫時跨區 SHALL 可提交／保存，保留 SharedLayoutGroup、partner、pair origin 與歷史成果／選用，沿原 pending 政策，不自動搬 partner、解散配對或改成普通支撐。同區檢查 SHALL 由現有共同驗證依 Strut assignment、DesignZone 與 SharedLayoutGroup 推導，MUST NOT 新增 group 分區／材料／高程 authority 或持久 cross-zone invalid 旗標。改回同區 SHALL 按目前正式資料重驗，其他條件均成立即恢復資格，不要求重新配對、建立 group、匯入或 restore command。舊模式轉換遇到原同區混高程 SHALL 顯示衝突，使用者明確拆區或統一，不選第一支高程、不自動丟值。

#### Scenario: v2 區內無個別高程
- **WHEN** A 區支撐與圍令分別有已保存的舊個別值，而 v2 區高程 -3.500
- **THEN** v2 SHALL 全部以區值解析；不採彼此衝突的舊個別投影，保存時依結構驗證拒絕漂移

#### Scenario: 舊案混高程仍可開啟
- **WHEN** 有效設定 v1 的 A 區含不同高程，尚未啟用 v2
- **THEN** SHALL 原樣可讀並保留原模式；轉換草稿列出衝突，由使用者處理，不自動重分區

#### Scenario: 兩個平面同區
- **WHEN** 尚未轉換的 legacy／v1 S1、S2 高程不同，各自必要連接及原分區幾何 gates 合法
- **THEN** SHALL 保留原同區計算能力，不自動重組；v2 不接受此逐支異高程表達，轉換須明確拆區或統一

#### Scenario: 雙路兩支同區
- **WHEN** G1 由正式 S1、S2 組成，兩支都歸屬有效 A 區，且其他既有雙路資格全部成立
- **THEN** 同區條件 SHALL 通過，G1 繼續按既有雙路規則取得計算資格；同區本身不豁免其他資格

#### Scenario: 只搬一支造成跨區
- **WHEN** G1 原 S1、S2 均在 A 區，使用者只明確將 S1 改派 B 區
- **THEN** SHALL 保留可提交／保存的 S1→B、S2→A 與 G1／partner／pair origin，不自動搬 S2、不解除配對；共同驗證回報可定位的跨區 error，G1 無雙路計算資格，歷史成果／選用依既有 pending 政策保留

#### Scenario: 同高程不同區仍不合格
- **WHEN** G1 的 S1 屬 A 區、S2 屬 B 區，A、B 中心高程恰好都為 -3500 mm
- **THEN** G1 SHALL 仍因不同設計分區無雙路計算資格，不因同高程合併分區、跨區協調 Jack、自動搬 partner 或新增 group 高程同步

#### Scenario: 修正成同區恢復資格
- **WHEN** 跨區 G1 的 S2 後續也由使用者明確改派至 S1 所在的 B 區
- **THEN** SHALL 依目前正式資料重新驗證，其他既有雙路條件均成立即恢復計算資格，不要求重新配對／建立 SharedLayoutGroup／匯入或 restore command，不另保存恢復狀態或自動將歷史 pending 判定改為通過

### Requirement: 高程修改須依有效相依影響確認及提交

高程完整草稿 SHALL 在隔離 state 重建必要來源限制與關係，再原子提交。成功實質高程修改 SHALL 保留所有方案與勾選，把當前驗證標待更新並提示，不再推導相依清除清單或在修改前彈成果清除確認。必要關係不成立不能沿用舊有效判定，留給結果驗證回報未通過／無法驗證。保存驗證過時的 effects 仍觸發原保守 Solver 全取消與兩類 cache 清空，晚到 worker 不得提交。取消、無效、stale 或 no-op 全不變；純高程修改不使 XY／DXF source binding stale。

#### Scenario: 改高程失去連接資格
- **WHEN** S1 與指定 W1 不再同高程
- **THEN** SHALL 保留 S1／W1 歷史及勾選、標待驗證；下次驗證明列資格問題，不清布局或改指定 Waler

#### Scenario: 同 ID 失去同高程資格
- **WHEN** S1 的 IDs／幾何／端型未變，但與指定 W1 不再同高程
- **THEN** SHALL 高程修改提交後保留全部方案／選用並標待驗證，下一次回報連接資格問題，不改指定 ID。

#### Scenario: 無關方案與取消
- **WHEN** 修改只影響 S1 與其有效 Waler 約束，另有無關 S9／W9 人工布局，使用者取消
- **THEN** SHALL 取消全部 state 不變；接受修改後無關與相關歷史都保留、驗證待更新，runtime 清空不等同刪布局。

### Requirement: 修改造成同高程重複時保留既有身分

已存在的不同 members 因高程編輯變成同高程、且符合原有同角色幾何重複條件時，系統 SHALL 保留全部既有 IDs、來源與使用者資料，回報可定位的 duplicate 問題並阻止驗證／計算；MUST NOT 自動選保留者、合併來源或刪除其中一支。成果影響仍 SHALL 按有效相依規則確認。此規則 MUST NOT 廢除新辨識中同一來源等價 evidence 的原有合法整合。

#### Scenario: 原上下兩支改成同平面
- **WHEN** W1、W2 原不同高程且 XY 重合，使用者將 W2 改為 W1 高程
- **THEN** SHALL 保留 W1、W2 及兩者資料並回報重複，不因重跑去重令 W2 消失

### Requirement: 歷史成果保留但不得冒充已依高程驗證

沒有可靠目前高程驗證證明的方案 SHALL 保留排列、來源、可解析選用及原計算時間，顯示待驗證，不能以 saved verdict 宣稱通過。Open／Save／匯出及「驗證資料」成功不得自動升級成果。只有新結果加入後的統一驗證、使用者明確按結果驗證，或 Editor 自身範圍內既有評估，才更新對應最新單支證明；Editor 不自動更新完整組合。只顯示最新狀態與原因，不保存舊 verdict 展示歷程。輸出可解析的未驗證成果仍附狀態，不新增工程 gate。

#### Scenario: 填齊高程但未驗證結果
- **WHEN** 使用者補齊高程並通過驗證資料
- **THEN** 方案 SHALL 仍為待驗證，直到明確結果驗證完成；資料 gate 通過不等於材料排列通過

#### Scenario: 舊檔有成果但高程缺值
- **WHEN** 舊檔開啟、顯示、保存或匯出
- **THEN** SHALL 保留可解析排列／來源／時間，最新狀態待驗證，允許附狀態輸出、不補零或自動搜尋。

#### Scenario: 填齊高程但未重新計算
- **WHEN** 使用者填齊高程並通過資料驗證，而某舊布局依有效相依政策仍被保留
- **THEN** SHALL 資料驗證通過後仍待驗證；明確結果驗證可更新目前判定，不必重跑搜尋。

### Requirement: 設定歸屬不得成為跨區連接障礙

Waler／Strut／Brace／CornerBrace／Beam 的工程連接 SHALL 使用當前有效高程及既有幾何／明確引用規則，不要求設定歸屬相同。一般構件仍只有一個分區決定材料／高程；被其他區支撐服務或連接不增加第二個設定歸屬。托梁獨立設定不從任一關聯區自動取值。相同高程只是必要條件，不自動建立關係，不跨區新增 Jack 比較。

前述一般 connection 的跨區允許 MUST NOT 解讀為允許 SharedLayoutGroup partner 跨區取得共同計算資格；只有同一 Support Zoning 計算單元的兩支 Strut 套前述同區檢查，generic connection 不增加 zone 相等條件。Beam 跨區服務及共用 Waler 由唯一 owner 區設定的行為 SHALL 保持。

跨區其中一側高程變更 SHALL 重建相依關係／來源限制與確認。Main 明確連接 IDs 保留並回報失配，不換最近對象；Review 自動關係沿原資格可重配，人工關係保留但失效待確認。成果仍保留＋pending，原全案新計算 gate 及範圍式結果驗證政策不變。不得為消除失配而同步改其他區、複製共用圍令／托梁或鬆綁原同高程相等規則。

#### Scenario: 共用圍令服務另一區
- **WHEN** A 區 W1 與 B 區 S1 同高程且原有限幾何／指定關係合法
- **THEN** SHALL 接受工程連接，W1 材料只由 A 區取得，B 區圍令型式不得覆寫 W1

#### Scenario: 只改 A 區
- **WHEN** A 區改高程使 W1 與 B 區 S1 失配
- **THEN** SHALL 保留 W1／S1 IDs 與 B 區值，定位兩區及高程，保留歷史待驗證；新計算沿既有全案 gate 停止

### Requirement: 重新驗證必須保留具體的未連接原因

辨識完成後的關係重新驗證，以已定案連接重算訊息時，若 Strut／Brace 的已定案連接在重新驗證中沒有改變、且仍未完整連接，系統 SHALL 保留辨識當下針對該構件的具體連接原因，並 SHALL NOT 以只描述結果的籠統訊息取代或重複表達同一原因。

具體連接原因包括 `AMBIGUOUS_WALER_CONNECTION`、`AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION`、`BRACE_ONE_END_NOT_CONNECTED`、`BRACE_SAME_WALER_CONNECTION`。籠統訊息指 `STRUT_NOT_CONNECTED`、`STRUT_ONE_END_NOT_CONNECTED`、`BRACE_NOT_CONNECTED`、`BRACE_ONE_END_NOT_CONNECTED`。訊息嚴重度與阻擋條件 MUST 與辨識當下相同，不得降低。

若連接因人工修改、來源撤回或重新連接而改變，或辨識當下沒有針對該構件的具體原因，系統 SHALL 依目前結果重新產生訊息，MUST NOT 沿用過期原因。本規則屬訊息呈現，不改變任何連接結果。

#### Scenario: 支撐端點離兩支圍令一樣近
- **WHEN** 辨識時 Strut 起點對兩支圍令形成數值上等價的關係而未連接，終點唯一連接，重新驗證沒有改變其連接
- **THEN** 結果 SHALL 含該 Strut 的 error `AMBIGUOUS_WALER_CONNECTION`，指出兩支競爭圍令
- **AND** SHALL NOT 另以 `STRUT_ONE_END_NOT_CONNECTED` 表達同一原因

#### Scenario: 斜撐只有一端唯一連接
- **WHEN** 辨識時 Brace 只有一端唯一連接圍令，依既有規則整支維持未連接
- **THEN** 重新驗證後結果 SHALL 含 `BRACE_ONE_END_NOT_CONNECTED`，且 SHALL NOT 改報 `BRACE_NOT_CONNECTED`

#### Scenario: 連接結果已改變時不沿用舊原因
- **WHEN** 重新驗證因人工修改或來源撤回而改變某構件的連接
- **THEN** 系統 SHALL 依目前連接重新產生該構件的訊息，MUST NOT 保留辨識當下的具體原因

### Requirement: 重新連接遇到無法唯一區分的圍令必須與初次辨識一致

改高程後的重新連接，以及手動選取候選點後的重新連接，屬正式重新連接。正式重新連接 Strut 端點時，若在連接容差內有兩支以上相容圍令，且最近兩者距離差小於或等於 `ambiguous_connection_delta_mm`（預設 25 mm，等號屬之），系統 MUST NOT 選擇任何一支。該端點 SHALL 維持未連接，並 SHALL 產生指出競爭圍令的 error `AMBIGUOUS_WALER_CONNECTION`，與初次辨識的結果一致。系統 MUST NOT 以距離較近、編號或列順序決定 winner。

初次辨識在同一情況下的訊息 SHALL 描述為無法唯一決定連接，MUST NOT 宣稱已採用較近者。

只用於試算、不發布正式連接的檢查不屬本規則。容差與 25 mm 判定值本身不變。本規則屬 DXF Recognition Engineering Policy，不是 Solver Preference。

#### Scenario: 改高程後距離完全相同
- **WHEN** 改高程後重新連接，Strut 起點離兩支相容圍令的距離相同
- **THEN** 起點 SHALL 維持未連接，並產生 error `AMBIGUOUS_WALER_CONNECTION`，與初次辨識相同

#### Scenario: 改高程後距離差在判定值內
- **WHEN** 改高程後重新連接，Strut 起點離兩支相容圍令分別為 5 mm 與 30 mm（差 25 mm）
- **THEN** 起點 SHALL 維持未連接，並產生 error `AMBIGUOUS_WALER_CONNECTION`

#### Scenario: 距離差超過判定值仍接較近者
- **WHEN** 正式重新連接時，Strut 起點離兩支相容圍令的距離差大於 25 mm
- **THEN** 系統 SHALL 連接較近者，不產生 `AMBIGUOUS_WALER_CONNECTION`

#### Scenario: 手動選取候選點後重新連接
- **WHEN** 使用者選取候選點後系統重新連接全部構件，其中有 Strut 端點符合上述無法唯一區分條件
- **THEN** 該端點 SHALL 維持未連接並產生 error `AMBIGUOUS_WALER_CONNECTION`

### Requirement: 缺高程必須在問題清單以根因提示說明

只要目前辨識結果中有 Waler、Strut、Brace、CornerBrace 或 Beam 缺少有效中心高程，結果訊息 SHALL 包含恰好一則代碼為 `ELEVATION_MISSING_ROOT_CAUSE` 的訊息，並排在所有既有訊息之前。其 severity SHALL 依「不計此根因提示時」結果能否匯入決定：原本已不能匯入（含錯誤訊息、待處理人工修改、雙圍令關係等阻擋）時為 `critical`，否則為 `warning`；根因提示 MUST NOT 改變結果能否匯入。缺少有效中心高程包含：
- 未設定；
- requires_review；
- 來源無法唯一對應。

該訊息 SHALL 列出缺高程構件的數量、構件代號與原因。缺高程的範圍為目前辨識結果中的正式構件。訊息 SHALL 說明可能連帶影響連接與角撐辨識，並指出設定方式。

所有缺值都補齊後，該訊息 SHALL 消失。直接匯入、審查辨識，以及修改高程後的重新驗證，對相同輸入 SHALL 產生相同的訊息。

此提示 MUST NOT 改變任何辨識、連接、判側或高程規則，也 MUST NOT 新增保存欄位。根因提示 MUST NOT 帶構件的來源 handles 或 member_ids，以免成為個別構件的審查問題，改變設計分區的可指派性。

#### Scenario: 只缺支撐高程

- **WHEN** Y05 第三層的圍令有高程，圖塊支撐的來源沒有高程
- **THEN** 問題清單第一則 SHALL 為 `ELEVATION_MISSING_ROOT_CAUSE`，並列出這 21 支支撐（現在是正式 Strut）
- **AND** 缺高程清單 SHALL 包含這 21 支支撐

#### Scenario: 只缺高程時不改變能否匯入

- **WHEN** 結果除了缺高程之外沒有任何 `error` 或 `critical` 訊息
- **THEN** 根因提示的 severity SHALL 為 `warning`，結果仍可匯入，匯入時沿用原有的缺高程提醒

#### Scenario: 高程齊全

- **WHEN** 所有構件都有有效中心高程
- **THEN** 結果 MUST NOT 包含 `ELEVATION_MISSING_ROOT_CAUSE`，其餘訊息與本案前完全相同

#### Scenario: 補齊後消失

- **WHEN** 使用者為缺高程構件設定高程並重新驗證
- **THEN** 根因提示與所有加註 SHALL 消失，不殘留在保存狀態

### Requirement: 與缺高程有關的連帶錯誤必須加註且不得隱藏

系統 SHALL 只在能由目前事實確定與缺高程有關時，於既有錯誤的文字後附加固定說明。可加註的情況限於構件自身缺有效中心高程而造成的該構件錯誤（`design.md` 前案 A3）。

加註 MUST NOT 改變訊息的代碼、嚴重度、role、來源 handles、member_ids 或數量。系統 MUST NOT 隱藏、合併或降級任何既有錯誤。無法確定的錯誤 SHALL 維持原文。加註 MUST NOT 改變正式判側、接觸面、From／To 或任何辨識結果。

#### Scenario: 圖塊支撐因缺高程無法決定範圍

- **WHEN** 圖塊支撐 S 缺有效中心高程，只因同高程篩選而找不到圍令範圍，不篩高程時可以決定範圍
- **THEN** S SHALL 依「正式候選與平面判側證據必須分開」的範圍備援成為正式 Strut，不再產生 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；S 因缺高程而產生的 `STRUT_NOT_CONNECTED` SHALL 加註，代碼與嚴重度不變

#### Scenario: 圍令判側失敗與缺高程有關

- **WHEN** 圍令自身缺有效中心高程，且出現 `WALER_CONTACT_FACE_UNRESOLVED`
- **THEN** 該錯誤 SHALL 加註，圍令的接觸面狀態不因加註改變

#### Scenario: 無法確定的錯誤不加註

- **WHEN** 中間柱未關聯，或角撐自身有高程但辨識失敗
- **THEN** 該錯誤 SHALL 維持原文，不加註

### Requirement: 斜撐端點因高程或接觸面未確定不能相接時必須說明原因

Brace 正式連接 SHALL 照舊先篩除不同高程或缺高程的 Waler，再依原規則判斷唯一性、競爭與整支原子連接；本條 MUST NOT 改變任何連接結果、訊息代碼、嚴重度或阻擋條件。

對每個未相接的 Brace 端點，系統 SHALL 另以全部 Waler、相同幾何規則與容差判斷該端點；若此時該端點會**唯一**接到某支 Waler，且該 Waler 是因高程（不同或任一方缺有效高程）被篩除，系統 SHALL 在該 Brace 的連接訊息中加註：端點名稱、該 Waler 顯示 ID，以及雙方高程（缺值顯示「未設定」）。不分高程時仍無圍令、仍有多支競爭，或該 Waler 與 Brace 同高程時，MUST NOT 加註高程原因。該 Waler 的接觸面未正式確定（`contact_face_state` 不是 `formal`，任何高程都不能作為端點）時，高程不是唯一原因：加註 SHALL 同時寫出高程不同與接觸面未確定，格式「（{端點}碰到 {Waler}，但高程不同：斜撐 {高程}、圍令 {高程}，且 {Waler} 接觸面未確定）」。同高程而只因接觸面未確定接不上的端點，依 `brace-axis-waler-extension`「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」加註「（{端點}碰到 {Waler}，但 {Waler} 接觸面未確定）」。此處「相同幾何規則」指所有 Brace（含人工端點 Brace）使用與初次辨識相同的圍令外框端點規則（見 `brace-axis-waler-extension`「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」）。

初次辨識與正式重新連接在相同高程狀態下，對同一 Brace SHALL 得到相同的連接結果、相同的訊息代碼與相同的高程加註。

#### Scenario: 兩端只因高程不能相接
- **WHEN** 0 mm 的 Brace 兩端在不分高程時各唯一接到 100 mm 的 W3、W5
- **THEN** Brace SHALL 維持兩端未連接，訊息代碼與嚴重度不變
- **AND** 訊息 SHALL 說明起點碰到 W3、終點碰到 W5，但高程不同（斜撐 0.000 m、圍令 0.100 m）

#### Scenario: 一端同高程相接，另一端高程不同
- **WHEN** Brace 起點唯一接到同高程 W1，終點只在不分高程時唯一接到不同高程 W5
- **THEN** 依原子規則整支未連接，代碼仍為 `BRACE_ONE_END_NOT_CONNECTED`
- **AND** 訊息 SHALL 加註終點碰到 W5 但高程不同

#### Scenario: 不分高程仍無法唯一
- **WHEN** 某端點不分高程時沒有 Waler，或有兩支以上競爭
- **THEN** 系統 MUST NOT 加註高程原因，訊息與現行相同

#### Scenario: 改到正確高程後相接
- **WHEN** 使用者把上述 Brace 改到 100 mm 分區並重新連接
- **THEN** Brace SHALL 依原規則相接 W3、W5，不再有高程加註

#### Scenario: 辨識與重新連接一致
- **WHEN** y29第一層辨識完成後，在高程未改變的情況下執行正式重新連接
- **THEN** 每支 Brace 的連接結果、訊息代碼與高程加註 SHALL 與辨識當下相同，包含 B21（兩者皆為終點接 W6、起點因高程未接，代碼 `BRACE_ONE_END_NOT_CONNECTED`）

#### Scenario: 人工端點斜撐的高程加註
- **WHEN** 使用者人工選取的 Brace 終點只在不分高程時、依辨識規則（含外框量測或 <= 600 mm 軸向延伸）唯一接到不同高程的 Waler
- **THEN** Brace 的未連接訊息 SHALL 加註終點碰到該 Waler 但高程不同
- **AND** 該 Brace 的高程待補試算 SHALL 以同一規則判斷

#### Scenario: 高程不同且接觸面未確定時兩個原因都寫
- **WHEN** Brace 起點只在不分高程時唯一碰到不同高程的 Waler，且該 Waler 的接觸面未正式確定（如 y29第一層 B28、B29 起點碰到 W15：斜撐 0.000 m、W15 0.100 m）
- **THEN** 訊息代碼與嚴重度不變
- **AND** 加註 SHALL 為「（起點碰到 W15，但高程不同：斜撐 0.000 m、圍令 0.100 m，且 W15 接觸面未確定）」
- **AND** 辨識與正式重新連接 SHALL 產生相同加註
