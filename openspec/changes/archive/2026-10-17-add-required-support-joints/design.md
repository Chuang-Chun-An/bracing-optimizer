# 必要接點的資料與搜尋設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「逐支設定與方向」、D2「合格交界與完整驗證」、D3「有設定才啟用完整構件搜尋」。
- **P1 實作前閱讀**：shared／cache 工作讀 D4；人工工作讀 D5；persistence／ingress 工作讀 D6。開始各 task group 時選讀 `tasks.md` 對應表。
- **P2 需要時再讀**：「架構對齊」、「風險與取捨」、「交付與相容性」。共同區域公式、Waler、DXF recognition internals 可先跳過。

## 方案摘要

沿用既有分層，Project row 是設定的唯一正式來源；Domain 純規則從完整 pieces 計算合格交界，Algorithms 以相同判斷引導搜尋，Application 組裝條件並協調結果。空設定直接走前置完成後的原 Phase 1；非空設定使用位置感知的 bounded prefix DP 與 full-piece beam，不先取得無限制 Top N。

「prefix」是已排列的構件前綴；「witness」是一份符合接點及側別的完整排列。「槽位」是主畫面斷點1～3，不是 Jack 身份。「有效位置」是從槽位推導的排序位置或正式 shared 聯集；側別仍綁各 lane 的位置／region，不能僅用位置聯集取代。

```text
per-Strut RequiredJoints (3 position / side slots) --> Main / Application canonical row
  --> typed Strut --> SupportConfig + local cut regions / shared positions + lane side predicates
  --> empty: baseline Phase 1
  --> nonempty: position-aware bounded DP --> constrained full-piece beam
  --> shared evaluator / target filter / existing retention
  --> Phase 2 --> staged result --> existing atomic adoption

manual pieces --> same evaluator --> draft / confirm / schema 4
```

## 決策對照

| Decision | 對應 spec Requirement | Task group |
|---|---|---|
| D1 canonical row／local From | required-joints「主畫面每支支撐可設定三組斷點」；Project delta | 1、2 |
| D2 typed facts／issues／score | required-joints「精確內部交界」「共用驗證」；Shim delta | 3 |
| D3 prefix DP／full pieces／容量 | required-joints「必要位置必須參與候選生成」「空設定及既有搜尋政策維持」 | 4 |
| D4 shared 聯集／cache／failure | required-joints 的雙路、快取、失敗 Requirements | 5 |
| D5 draft／stale／no-op | editor delta；required-joints 共用驗證 | 6 |
| D6 schema 4／ingress／saved verdict | Project delta；required-joints 設定與保存行為 | 2、7 |

## 背景（Context）

動機及已確認規則見 `proposal.md`。本輪白箱確認日期為 2026-10-14；證據來自當前程式、相關測試內容及無檔案寫入的最小重現，不是 implementation verification。前置雙 Jack 已位於 `../archive/2026-10-14-add-independent-support-jacks/`，主規格已同步且程式 schema version 為 4；這不單獨證明產品已對外發布。

| 證據 | 對方案的影響 |
|---|---|
| `support.py:get_joint_positions` 使用累積位置 `positions[1:-1]`，含全部種類 | 不能只查 `plan.joints` membership，需兩側 kind；不能納入最後 piece 外端 |
| `generate_length_combinations_dp` 先以 unordered multiset 且每 sum 限量，`beam_search_steel_orders` 先截斷鋼材排列，再插 Jack／Shim | 在最後 filter 無法找回已截斷的材料／排列；須有受限制生成分支 |
| `beam_search_layout` 在完整 evaluator／target filter 後做 per-combo diversity，最終有另一輪 retention | 必要接點必須在兩輪 retention 前成立，沿用現有 selectors |
| `SupportLayoutValidation` 已有完整 issues／reason_issues；legacy scoring validity 與正式 verdict 分開 | 新 issue 不可直接重寫 legacy score gate；需保護已 invalid 的既有分數 |
| `SupportInputBuilder` 用 `int(round(axis.length))` 建立 L，Column／Beam 亦 round 為整數；shared 只保證正式方向／排列契約，不證明世界原點相同 | 先區分 raw axis length、Solver nominal length 與 piece-prefix station；聯集須有相同 boundary 函數的證據 |
| `SupportPlanEditBaseline` 是 target／shared scoped；目前包含 members 的 pieces | 加入各受影響成員設定，避免舊 draft 在必要位置變更後提交 |
| persistence 使用 `TABLE_COLUMNS` exact rows，現行 `PROJECT_SCHEMA_VERSION = 4` | 沿用使用者確認的 schema 4／不轉換決策；缺必要欄位拒絕，不能用舊的「仍為 schema 3」描述 |
| 相鄰、共享與人工測試已有 invariant／invalid 保存；boundary tests 可直接擴充 | 新測試以實際 Spec 行為及獨立小型 oracle 驗證，保留既有 regression |

### 白箱重現與四項 contract 的判讀

| 項目 | 可重現證據 | 結論 |
|---|---|---|
| 整數 mm 與 raw 幾何 | `solver_input_builder.py:518`、`plan_editing.py:325`、`support.py:1589`；raw L=10780.4 對應 nominal L=10780，manual 4499.5／4500.5 均依既有 Python round 正規化為 4500 | 「精確」必須指定在哪一個數值模型中比較；不能在必要位置 parser 另做 round |
| shared 不保證相同 Gap | 相同 pieces `5000, Jack600, 5000, Shim100`，兩個 config L=10780／10784，core verdict 都 valid，Gap=80／84，shared assembly 為一個 unit | 相同 layout signature 不包含 Gap，也不包含 lane 長度或世界原點 |
| 原點與辨識 tolerance | `support_pairing.py:299` 與 `test_double_support.py:test_all_numeric_equality_boundaries_are_inclusive`；兩支軸線原點相差 (1000,1000) 仍可產生 DXF candidate | 此證據只屬 recognition，不是 Solver qualification 證明；不得拿 recognition candidate 代替正式 group gate |
| Gap 的運算與繪圖 | core 內部 joints 為 `[5000,5600,10600]`，末端 S=10700、L=10780、Gap=80；`main.py:9796` 按 station/(S+Gap) 縮放至 raw axis，`dxf_result_export.py:581` 按實際單位向量量 station | Gap 不在 core prefix；To-terminal Shim 的最後序位與物理 To 接觸不能混稱。預覽／DXF 目前不是同一個投影公式 |
| prefix identity | `support.py:2277` 保留 ordered sequence；`[Steel5000,Jack600,Steel6000]` 與 `[Steel6000,Jack600,Steel5000]` 皆 sum=11600、last=Steel、資源數相同，但 Jack center=5300／6300，joints 不同 | 以 sum／資源／last-kind 壓縮 state 不安全；會丟掉合法性、位置多樣性及 global 協調所需事實 |

上述最小重現不執行 test suite、不保存 Project、不產生 DXF、不寫入 production／tests／assets。使用者已關閉 U1：必要位置以既有材料累積整數 station 驗收，精確命中；無法組成的 4780 mm 要在搜尋前警告並停止求解。實際 Gap allocation 與物理施工投影不在本 feature 的驗收模型內。

## 設計目標與非目標（Goals / Non-Goals）

目標是以一份逐支設定和一份純交界判斷支援生成、完整驗證、人工、shared 與 diagnostics，且讓空設定精確保持前置基線。新 helper 應小型、純資料，不建立通用約束框架或大型策略物件。

不切分 Strut entity／端部規則，不保存共同座標或第二份 verdict。每支固定三槽、啟用零至三組；shared 推導集合可超過三點。有限搜尋不保證所有設定可達；不增加容量、不強制交錯、不建立交通線 geometry 或施工階段模型。

## 決策（Decisions）

### D1：主畫面三組成對設定與方向

取代原先尚未實作的自由位置陣列。`TABLE_SPECS['struts']` 新欄為 `RequiredJoints`，row 恰三筆 `{"position": int | null, "jack_side": "any" | "inside" | "outside"}`。Domain／SupportConfig 使用 immutable 三筆 `RequiredJointSetting` tuple；空槽 canonical 為 `{"position": null, "jack_side": "any"}`。這是本提案 contract，不是現有 API。ProjectDataModel row 是唯一設定來源，不另存平行 positions／sides、region 或 world station。

保留 UI 槽位次序，空槽不壓縮，位置與側別不分開排序。位置可亂序輸入，但啟用位置重複時拒絕整份 draft、指出槽位，不靜默丟 side。另推導依位置排序的 Algorithm 投影，保留 slot_index／lane provenance，永不回寫 row。每 lane 最多三點，shared 位置聯集可達六點，不截回三點。

沿現有 `main.py` Strut detail，在主畫面選取支撐後直接顯示「斷點設定」：三欄斷點1／2／3，兩列「斷點位置 (mm)」與「該分區 Jack 在點以內／以外」。側別空白顯示「不限」並對應 any；位置留白該槽 side disabled。hint 為「From起算；以內＝From側、以外＝To側；未選側別仍須接點；只限該點所在柱間分區」。無選取時停用；切換支撐不把舊 draft 寫到新支撐。不要求在 Solver dialog 或成果 Editor 設定；既有 Jack 設定 dialog／Zoning 等欄位不重做。

Application 專用 parser 接收三組完整 draft，每個位置只接受空白或十進位整數，trim 後排除 bool／小數／非有限／零／負數／逗號清單。不再接受任意長位置字串。側別未選正規化 any；清空位置時連該 side 一次回空槽，其他槽位不移位。Persisted 空位置搭非 any 是錯誤，load 不修復。主畫面套用鈕／Enter 提交整個三組、一次 validation／invalidation，Esc 還原；通用欄位入口須導向同一組 parser，不能接 raw list repr。canonical no-op 保留 dirty／時間／成果；僅 side 改變也是 input 變更。

Intrinsic 檢查三槽 schema／正整數／無重複；有效 `L_nom=int(round(axis.length))` 已知時驗證 r<L_nom。幾何不完整可保存 intrinsic 合法設定，下次求解／人工重算再驗範圍。幾何、Column、targets 更新保留位置與 side、從當前 context 重建 cut_region，不持久化過期 region，也不為改目標清掉側別。

方向固定由 row 的 From 起算；inside 是 From側、outside 是 To側，不另存「交通內側方向」。端點改變後依新方向重新解讀，不自動鏡射位置／side，沿既有方向 gate。每支自訂，沒有交錯 parity、起始側、相鄰同側警告或 global side objective。

#### D1.1：已確認的材料累積整數數值模型

現有正式 pipeline 有兩層：raw 幾何 `L_geom` 是有限 float，Solver 使用 `L_nom=int(round(L_geom))`；材料及人工 pieces 經既有入口正規化為整數 mm。`get_joint_positions` 本身只累加，不執行型別正規化，所以 type hint 不能證明任意 direct call 都有整數輸入。

使用者已確認沿用 **nominal 整數 station**：必要位置 r 為真整數，內部 boundary `b_k=sum(length_j for j<k)` 以整數加法計算，用 `b_k == r` 比較。新位置 parser 不 round；新 helper 只接收已 normalized 整數 pieces／context，不把非整數 direct input 截斷成合法接點。人工 raw 長度仍先走原 normalizer，不改前置 rounding 行為；驗收必須列出 normalized 布局，不能對 raw 輸入宣稱同樣精確。

`0<r<L_nom` 只驗證設定範圍；候選還必須有兩個相鄰 piece，不能以末端 S 或 Gap 區間滿足。`L_geom−L_nom` 保留作幾何／數值差異，不攤入 r、Gap 或 Jackcenter，不把 `1e-9`metadata 容差、Column 合併 1mm 容差、Jackbucket100mm 或 geometry5mm 門檻借來匹配 r。搜尋排序／cache 使用位置連同 side 的語意投影；UI 槽位保留原位，4500 與 4501 不近似去重。

本數值 contract 已由使用者確認，不加入容差、最近位置或自動修正。現有尺寸來源下 4780 mm 的警告／停止求解見 D2.2；這是可達性 gate，不改材料合法尺寸、Shim 上限或 placement。

### D2：合格交界與完整驗證

新增小型 Domain pure helper（建議 `domain/support_required_joints.py`），輸入 normalized 正長 pieces、三槽成對設定及現行有效 local piles，輸出 boundary／match／side facts 及 missing／wrong-kind／side issues。只累加完整構件，不依賴 SupportPlan、Tkinter、Infrastructure 或 Application；左右至少一個 kind 為 steel 即種類合格。Boundary record 保留 position、左右 piece_index／kind；起點、末端及 Gap 不建立 boundary。

Algorithms evaluator 將 pure outcome 映射成既有 `SupportValidationIssue` 的具名 `missing_required_joint`／`invalid_required_joint_kind`，帶 required_position 及存在時的 left_kind／right_kind／index。每位置最多一筆，按位置排序；前置 issues／reason gate 之後附加必要接點。另以 `invalid_required_joint_jack_side` 表示側別不符，facts 帶 slot_index、position、side、cut_region、actual region、piece_index、start／end；每槽／actual Jack 最多一筆 side issue。安全可算時不因 count 或缺接點 gate 略過。自動／人工／diagnostics 同源，不解析 reason。

`SupportLayoutValidation` 判 invalid 納入必要接點及適用 Jack 側別；`evaluate_single_support` 除既有 components 不增加任何 position component。**保留 legacy validity 與工程 verdict 分離**：先取得前置的 base validation／legacy score facts；只有 base 工程合法而新必要接點或適用側別不符時，讓原 generic invalid 公式生效一次。原已 engineering-invalid 者維持其舊 legacy scoring 結果，不能因本次 issue 使其先前未扣的 penalty 突然出現；原已 generic-penalized 者不再按位置加罰。空設定與已滿足位置的相同 layout 精確相等。這是明確的新合法性 gate，不改權重／公式。

禁區仍走現有 typed boundary validator。Column／Beam 對必要位置是無條件衝突，可在自動入口預檢；端部則需考慮 RC terminal Shim／Steel 例外，不能一律拒絕 r<=1600。From RC 例外位置可能等於某合法 Shim 長；To RC 例外位置還與整支 gap 有關，必須由完整 layout 證明。無法安全證明的前置判斷留給 evaluator，不猜豁免。種類合格與禁區合法是兩個 facts。

拒絕方案：僅用 `r in plan.joints`、以 Jack center 當接點、在 UI 或 persistence 複製工程公式、將新 validation.valid 直接取代 legacy score gate。

#### D2.1：Gap、內部接點與 terminal geometry 必須分開

白箱已成立的運算是 `S=sum(pieces.length)`、`g=L_nom−S`，合法 range 仍 0～150mm。內部接點只取 prefix 的 `positions[1:-1]`；Gap 不是 piece、不是 joint、不是 prefixaction。現有模型沒有 Gap-placement 欄位，也沒有依哪支 Jack 吸收餘長而重算其後接點的操作。

依已確認材料累積模型，From-terminal Shim／Steel 的 boundary 為 Shim 長 h；To-terminal Steel／Shim 的 boundary 為 `S−h=L_nom−g−h`，不是 `L_nom−h`。例如 L10780、S10700、h100、g80 時必要 boundary 為 10600；Shim 的 nominal 外端為 10700，Strut 的 nominal To 為 10780，不能將兩者混為同一位置。RC terminal exemption 仍依既有 piece 序位／種類判定且只豁免 matching end-zone，不新增「gap=0 才能用」限制，也不由這個例外證明實際 RC 接觸。

`[S,L_nom]` 可作 Solver 餘量的 nominal 區間描述，但不能把這個算式宣告成現場必須在 To 端留空。DXF 目前把 Gap 註記接在 pieces 後；Preview 把 station 按 `L_geom/(S+g)` 投影，兩者是現有呈現行為，不能互相充當必要接點的工程驗收 oracle。此 feature 的模型匹配不讀渲染座標，不統一繪圖、拉長 Jack、平移 pieces 或重新定義 Gap 的物理分配。

若未來另要求物理施工距離保證，必須另外定義 Gap allocation 與 station→geometry mapping，並重評 boundary、shared 與快取契約；本次已確認的材料累積模型不宣稱這項保證。

#### D2.1a：同區 Jack 全構件側別

每個啟用位置 r 用現行 `get_jack_region_id(r, effective_piles)` 推導 cut_region。ordinary 使用 own effective piles；shared 沿前置正式 local piles 來源（現行合併 piles），不是任選 raw row piles。若 common-regions change 先完成，仍用其單支 Phase 1 正式 local frame，不把對外共同 region／world station 搬入。Region 不持久化，柱 station 歸柱後的既有等號規則不變；必要接點落 Column 禁區依然 invalid。

從 pieces 推導每個實際 Jack 的端點 a、b、中心及 actual local region，不以 target ordinal 當永久身份。只對 actual region=cut_region 者套 side：inside 要 `b<=r`、outside 要 `a>=r`、any 不加 side gate。可貼齊 r、可隔鋼材、不加淨距；不以 center 單側或 metadata tolerance 代替完整端點。使用 actual piece 長度，尺寸 invalid 的其他 issues 仍保留。

其他區域或該區沒有實際 Jack 時側別為 not_applicable，接點仍必須存在。較早區域自然在點前，不能因本槽選 outside 被移到點後。人工依實際 region，離開 target 本身不 invalid；自動沿原 TargetJackRegions filter。兩個 Jack 同區全部檢查，不只第一支；無適用 Jack 不虛構 missing Jack。

多槽為 AND。同區 r5000 選 outside、r6600 選 inside 時，適用 Jack 要 a>=5000 且 b<=6600；不能任選一點滿足。若不可行，僅用已證明衝突或有限搜尋失敗回報，不自動換側、清設定或加 Shim。相鄰普通支撐同側沒有新 warning／issue，原同區 500 mm spacing 照常成立。

#### D2.2：自動搜尋前的必要算術可達性預檢

在輸入型別／範圍及材料來源有效後、Phase 1 cache lookup／候選生成及 Phase 2 前執行。計算由**有效可購買 Steel 整數料長**、0 至設定數量的 600 mm Jack、以及零或一塊合法 Shim（100／150／200／300 mm）組成的 prefix 長度可達集合。Steel 可重複，長度只展開至最大必要位置；不以候選的 Steel 件數／DP 60／beam 上限截斷此算術證明。這個集合刻意放寬順序、Shim placement、禁區、存量及右側構件，必須是所有合法 prefix 的超集合：不在其中才足以證明位置無法組成；在其中仍不能保證完整 layout 可行。

可先以全部有效尺寸的 gcd 做必要條件快篩，再用無 heuristic 截斷的純長度可達性計算處理其餘位置。現有 Steel 為 500 mm 級距、Jack600、Shim100／150／200／300，gcd=50，所以 4780 立即不通過；不能只判「不是 500 倍數」而誤拒絕可以用 Jack／Shim 組成的位置，也不能把「50 倍數」視為充分條件。來源若有其他合法料長，依該有效集合重新判斷，不新增全球 500 級距或固定 50 modulus 的材料規則。未完成、取消或有無效材料來源的預檢不能回報已證明算術不可達。

每個 own 必要位置均須預檢；formal shared group 對兩 lane 有效來源及聯集逐一檢查。自動 targets 在 cut_region 有 m 支時，可安全加 prefix Jack count 必要界：inside 至少 m，outside 至多 JackCount−m。m=0 不虛構限制；不依 ordinal 配對，不改人工 target preference。以這個界限強化算術超集合，未證明不可達不能拒絕。某一點不通過即跳警告，包含 Strut ID、指定 mm、適用尺寸及不可組成原因，停止整次自動求解、不執行後續搜尋／cache 採用，保留此次操作開始時 committed results／cache。不刪位置、不 round、不提供自動近鄰替換。多點分別通過只代表必要條件成立，完整搜尋仍須共用**同一塊** Shim 與全部其他資源，不能為每個 anchor 各配一塊。

單 Jack target 與 r4500 同區且選 inside 時，Steel500k＋Jack600＋h（0／100／150／200／300）無法等於4500，應在搜尋前指出 side／target／尺寸衝突，不能只用 side=any 的可達結果。其餘未證明組合仍交完整搜尋，不把 beam 截斷視為無解證明。

正整數 4780 的格式本身合法：可保存設定並於求解入口警告，不能把算術不可達冒充 schema 型別錯誤。人工既有可解析 engineering-invalid 布局仍走 evaluator／確認保存政策；自動求解的預檢失敗與人工排列 missing issue 分開。

### D3：有設定才啟用完整構件搜尋

普通 effective 位置非空，或 shared 聯集非空，才進入以下新受限制分支。空設定直接使用前置原生成路徑，避免擾動無限制 candidate order 及 scores。新分支不把原無限制 Top 100 當搜尋起點。

**位置感知 bounded prefix DP**：以完整 ordered pieces 的累積長度由小至大展開，positive actions 是允許 Steel 料長、尚未用完的 600 mm Jack 及唯一合法 Shim 配置。State 持有 prefix／Steel multiset、累積長、Steel count、已用 Jack count、Shim 使用／terminal 選擇、雙 Jack 分離所需狀態、target progress、下一個未滿足位置及目前 last_kind。Waler placement 可用合法 Jack／Shim assembly action，但必須展開並檢查每個內部 boundary；不能只用 assembly 總長。兩個 RC terminal alternatives 沿用基線。

每次 append Jack 或展開含 Jack 的 assembly，即按兩 lane 各自 cut_region 與 actual endpoints 檢查全部適用側別，違規即 correctness prune；不能延至最終 Top N 後 filter。未來 action 只能用保守 bounds 剪枝。

對每個 append piece，開始位置等於下一個必要位置時，只有已有左 piece 且左右含 Steel 才把該位置標已滿足；若 `start < r < end` 則該材料跨過 r、不可再形成接點，立即剪掉。恰好 `end == r` 只代表待確認 boundary，**不能先標滿足**；待下一個 piece 加入才判種類。到整支終止時尚待確認的位置不合格，末端／Gap 不補 boundary。允許額外非必要接點，它們也照常避讓。

#### D3.1：prefix identity、派生事實與容量分桶分開

採保守的完整路徑 identity，不在此 feature 引入未證明的 state dominance。Identity 為 `(search_context_key, ordered_prefix, continuation_mode)`：

- `search_context_key` 固定 position／side／cut_region、region source 與數值／Gap／側別語意版本、前置 search policy、材料集合、各 lane 的完整 Phase 1 validation context；固定 combo 的 beam 另含 combo signature。
- `ordered_prefix` 為每個 `(kind, canonical length)` 的完整有序 tuple；它保留 Steel order、Jack／Shim 序位、已形成的 boundaries／Jack centers／材料 pattern，不以 multiset 或 hash 摘要取代。
- `continuation_mode` 保留尚未物化的 Shim 長度／From 或 To terminal 選擇、assembly 的原子展開進度及必要時的 remaining multiset。即使 prefix 相同，預留的 terminal action 或剩餘資源不同也不能合併。

sum、used counts、next-required index、pending-boundary、Jack placements／actual regions 及剩餘資源都是可驗證的派生 facts；若 cache 它們，必須與 identity 對應的 prefix／context 一致。只去重 identity 完全相同、未來 action 集合也相同的重複探索。不同 prefix 即使 sum、last kind、資源、目標進度或 prescore 相同，仍保留為不同 states；目前不宣稱較低分 state 支配另一 state。相同 layout 在不同 lane context 的 verdict／score 也不是同一 state。

`sum` 僅作容量分桶，非等價鍵。每個探索 scope 的累積 sum 桶，**全部**資源／terminal／anchor states 合計最多既有 `SUPPORT_DP_MAX_STATES_PER_SUM` 個；不得每個 identity family 各給 60 個，不按必要接點個數重開預算。容量截斷是明確的 heuristic pruning，與 identity 去重、正確性剪枝使用不同 diagnostics。若需要更小的 state key，必須另提出未來合法性、完整 score、候選位置多樣性及 shared witness 可替換的證明，不能在 apply 時自行壓縮。

Scope 仍是原本每支 physical member 的 Phase1 生成，不為每個 anchor／terminalfamily 另開 scope。現行 DP 的桶是 Steel sum；新受限制分支的桶是完整 prefix sum（含 Jack／Shim），是明示的搜尋結構變更，**數值上仍 60 不代表剪枝覆蓋與舊 DP 等價**。空設定保持舊桶／舊路徑，新分支須記錄 bucket 語意及 pruning；不能以「未調數字」宣稱搜尋能力不變。shared 兩 lane 仍各自按原容量選 combo／layouts，再沿既有 signatureintersection 組裝。

Steel 總數仍最多既有 20；sum 上限沿正式 lane 長度及既有 Gap 範圍決定。完整候選須通過 count、Shim、全部必要位置及適用側別、Gap、禁區及自動 targets。`end == r` 的 pending-boundary 必須保存到下一個 piece 或失敗終止；macro action 須檢查內部每個 transition，不把 Gap 作 transition。

由 DP 完整可用路徑取得既有 combo signature（Steel multiset、Shim、Gap）與至少一個 witness；以沿用的 combo prescore／多樣性 selector 保留既有 max_length_combinations（預設 100）。**材料組合截斷發生在必要位置已參與生成之後。**不先保留 unconstrained 材料 multisets 再補 filter。

Shared 的完整布局 S 先經兩 lanecontext 檢查，但 combo signature／prescore 仍以**目前 member 自己的 g_i**建立；不得把代表 lane 的 Gap 塞進 partner signature，或新增未決的 group 評分取代原 selector。相同布局可對應兩 lane 不同的 combo signature，最終 shared identity 依完整 pieces 而非 Gap，這三種 identity 用途須分開。

**每 combo 的 full-piece beam**：給定該 combo 資源，聯合展開 Steel order 及完整 Jack／Shim 位置，使用相同 position／side transitions 及前置合法 construction；沿用 beam_width（預設 50）、complete-output 上限及 deterministic 原 heuristic／固定 tuple tie-break。DP witness 放進同一容量內作 seed，不能額外附加而超上限，也不能因再跑 unconstrained Steel beam 丟掉它。完整評估／target filter 後，沿用每 combo 最多 20 及 final 最多 100 的現有 retention／plural position diversity。所有 limits 讀既有 policy，不對每個必要區段複製一份容量或另增可調參數。

新增位置／側別 state 維度及正確性剪枝屬搜尋結構改變，不是正式 score 改變。各 position 不被當成子支撐，不各自配置 Jack／Gap。安全 checkpoints 按 DP 擴展、combo 及 beam 層保留 cancellation，沒有候選仍沿 failure 契約退出。

拒絕方案：最後 Top N filter；只改 Steel permutation 而忽略 600 mm 及 Shim 位移；把 4500 強制解讀成第一支料長；逐區段獨立 Solver；無上限暴力列舉；增加 60／50／100 來補覆蓋。

### D4：shared 有效條件、cache 與 failure

#### D4.1：聯集的依據是 boundary 函數，不是世界原點相同

對同一完整 layout P，第 k 個 nominal boundary 函數為 `B(P,k)=sum(P[:k].length)`。在每 lane 都從自己的 From 取零、相同單位且沒有 Gap／縮放／原點 offset 插入此函數時，相同 P 的數值 B 在兩 lane 完全相同。因此 own 必要位置 A、B 可用 `sorted(A union B)` 限制共同 layout。這只證明兩組**逐 lane local 要求**可同時滿足，不表示兩 lane 的世界 origin 相同、world points 共線或共同 station 相同；不套用 common-region 投影。

只有已通過正式 group membership、From→To 方向、材料／Jack 設定及其他既有 geometry gates 的兩 lane 才建立此有效 context；DXF candidate、same Waler type 或近似等長都不足以證明。若日後採用 lane-specific Gap offset／縮放的 boundary 模型，必須各自轉換或逐 lane 約束，禁止直接聯集 raw local positions。不能為了聯集新增「兩 lane 世界原點必須相同」或「Gap 必須相等」工程 gate。

#### D4.2：聯集不合併 lane validation context

保留每 lane 的 own 三槽及 config，位置聯集不回寫 rows，最多六點不截成三點。Side predicates 保留 lane／cut_region／r，不扁平化 union；同 r 的不同 lane region／side 仍各自驗證。同排列若不可能滿足兩份設定，回報 shared 候選不足，不解除共用排列。共用候選／witness 的完整排列，必須分別以兩 lane 的 own side／有效 cut regions、nominal L、Gap、Column／Beam、Waler type、可購買材料、Jack 設定及自動目標評估；不能只跑代表 lane evaluator 後 clone valid／score。相同 S 的 `gap_i=L_i-S` 可不同，score／reason／issues 也是 member-specific。共同可用 S 的範圍是兩 lane `[L_i-MAX_GAP,L_i-MIN_GAP]` 的交集，但只是必要條件，不代替完整驗證。

受限制 prefix context 保留兩 lane fingerprints；完成布局先確認兩 lane 的 generation／target 條件，才建立各 member plan 及沿用既有 retention／signature intersection。保留前置容量及各 member 的評分，不新增 group objective。有效聯集可以改善生成方向，但有限 DP／beam 與逐 lane retention 仍可能沒有共同 retained signature；不承諾一定避免空交集或證明無解。人工則維持逐 member own 要求，缺任一要求使 group 不可作合法成果。

cache key 納入各 lane 成對設定的語意投影（position／side／cut_region／region source）、effective positions、數值／Gap／required-rule／side-rule／generator 版本，以及此 scope 中**兩 lane 完整 validation fingerprints**，不是只加 union 到代表 lane key。Partner 改 L／Beam／端部條件，即使 union 不變也不得沿用舊 common witness。若僅 UI 槽位次序改變而全部語意投影與 generation contexts 仍相同，可重用搜尋布局，但採用時需依當前 own 設定建立 member-specificfacts／issues／scores，不能 cloneowner verdict。Cache 不保存另一份可編輯位置來源；整次 updates 仍依 existingadoption 提交。

diagnostics 至少分開：input invalid、已證明算術／side count／禁區衝突、required crossing／kind／side prune、complete engineering invalid、target mismatch、DP／beam／retention truncation、shared intersection 及 Phase 2 failure；記錄 own 三槽／effective 位置、side facts／not_applicable、slot／lane identity 與 rule version，不用 formatter 重作判斷。搜不到只寫本輪未找到；只有確實無條件衝突才寫工程衝突，不引入未經證明的 material-unsatisfiable verdict。不得 fallback 無限制方案。

沿用前置及當時已成立的 adjacency／common-region contract，Phase 2 不重新推測必要接點；只消費符合 input 的合法候選。若 global 協調失敗，candidate cache／result 均不採用部分 state。設定變更使用既有 geometry-input invalidation 與 solver revision／operation gate，canonical no-op 不清結果／dirty。

拒絕方案：要求兩 lane 原清單相同、把 union 存回兩 rows、cache 只含 own 而忽略 partner、變更後偷沿用舊 candidate 或忽略失敗。

### D5：人工 draft 與 stale baseline

`SupportPlanEditing` 從正式 input 建立 own config，shared 編輯逐 member 相同 pieces 評估；一個 member 缺必要點使該 member 及 global invalid，不在 UI 加入第二套檢查。target 及會同步 members 的 canonical own 三槽位置／side（含槽位次序）加入 baseline／semantic identity；變更設定後舊 editor 確認即 stale。input invalidation 已清結果的情況照原 missing/stale 拒絕，不能為了套新設定保留舊草稿 fallback。

若無關 member 設定改變，仍須遵守目前正式 result 是否可重 staging 及 global validity，不放寬既有 transaction；不能新增「整排任一設定改變都 target stale」判定。確認時重新 stage 完整輸入，parseable 必要接點或適用側別違規可保存 invalid，setting structure invalid 則拒絕 stage。cancel／close／same-layout no-op 不改 saved verdict、時間、dirty 或正式 preview。詳細位置 facts 供 editor 顯示，正式 issue 仍由 core 產生。

拒絕方案：工程 invalid 改成禁止保存、Editor 自動修料或修改正式位置、開啟就改 saved verdict、全 Project hash 作 target stale。

### D6：schema 4、ingress 與保存資料

使用者已確認承接尚未發布 schema 4、無舊檔轉換。新增必填 `RequiredJoints` 三筆成對記錄與 count／targets 同受 exact column contract 控制，版本數仍 4；沒有欄位的檔案即使標 4 仍拒絕。缺／舊 label 只在內容完整符合最終 contract 時依前置 version-label compatibility load；大於 4 拒絕；save 寫 4。不得在 loader 補三空槽、把舊位置清單加 side=any 或猜舊 format，不提供 upgrade 工具。

manual／DXF／CAD 新 row 在 ingress 建三個各自獨立的空槽物件；DXF 只調 Project projection，recognition 及 Review serialization version 不變。CAD add 可在 Application contract 建 default，不須 CAD 增加施工需求輸入；CAD geometry update 保留 existing 設定。其他 row copy 依既有 copy behavior deep-copy 三槽，不共享 list 或巢狀物件。正式 release `assets/project_cases/` 兩快照以新 canonical 格式整理並驗證；不修改 runtime cases 或原 DXF。

不新增第二份 persisted required positions 到 Support result；設定由 input StrutID 引用。前置 schema 4 的 complete validation issues allowlist 加入新 codes 及 facts 型別，需驗證正 station／slot index／piece index／kind／side／region／actual endpoints 等結構，但**不在 load 重新工程 evaluation、補 issues 或改 valid／reason／score**。已確認保存的必要接點 invalid 結果，在 input／plural placements／issues 結構一致時仍可重開；工程 invalid 不等於 schema 毀損。missing result 維持 no-result，仍沿整筆 Open atomic preservation。

拒絕方案：在仍支援 3 的 contract 直接宣稱新欄位兼容、persisted default patch、每 result 再存一份可漂移位置、批次改寫使用者 project。

## 架構對齊（Architecture Alignment）

此 change 沿用 `docs/ARCHITECTURE.md` 的 owner 及 dependency 方向，不修改 Architecture 本身。

| Layer | 本次責任 |
|---|---|
| Domain | Strut typed 設定與純 boundary／required match／region-scoped Jack side facts，不依 Algorithms 或 UI |
| Application | draft 解析／canonical rows、mapper、input、shared 有效條件、cache 操作／failure、人工／stale |
| Algorithms | constrained 生成、正式 validation／score projection、retention 與 diagnostics，依 Domain pure helper |
| Presentation | 設定及 facts 顯示、confirm／cancel，呼叫 Application，不直接 import Solver 或複製規則 |
| Infrastructure／DXF projection | schema／JSON／new row defaults 及 metadata 結構，工程 verdict 由 core 負責 |

Dependency 仍為 Presentation→Application→Domain 及 Application→Algorithms→Domain；Infrastructure 依 Application／Domain contract。必要 helper 應加入 existing boundary tests 的 coverage。

## 風險與取捨（Risks / Trade-offs）

- **有限 states 可能丟掉可行配置** → 不做無解保證；以小型獨立 exhaustive oracle 驗證代表性多點與 mixed piece cases，記錄 raw／pruned／retained 及耗時。這是 correctness coverage 與有限 capacity 的取捨，不承諾比原搜尋快。
- **新 state 可能增加 runtime／memory** → 嚴守 aggregate 每 sum 上限、每 combo beam 及 final 上限，不按 anchor 倍增容量；量測單／多點、單／雙 Jack、shared 代表案例，必要時回報具體瓶頸，不自行調參。
- **多份 active change 改相同 modules／requirements** → 核對已封存雙 Jack 基線，開始 apply 時核對當前正式 contract；本輪只寫自己的 change。若共同區域先完成，消費正式 contract 而不覆寫。
- **schema 4 若已發布，相容性假設不再成立** → 交付前重新檢查發布狀態；該情況須先修訂版本決策，不能偷偷拒絕已發布 schema 4files。
- **legacy score 與正式 invalid 不同步** → 用前置 characterizationcases 精確比較，required 新 gate 只影響 base 合法→requiredinvalid；所有 existinginvalid 分數保留。

## 交付與相容性（Migration Plan）

未來 apply 先核對已封存前置的既存記錄與已同步主規格、已確認材料累積決策及 schema 4 發布前提，再依 tasks 實作／測試。此輪不重新執行前置或本功能 implementation verification，不執行 sync／archive。之後實作及驗證成立才更新長期 docs；不提供 migration、不刪舊檔。回用舊版時使用自行保留的舊版 Project 或重新建案，不反向轉換新版格式。

**三組設定修訂狀態（2026-10-17）**：主畫面三組／方向／同區側別／不強制交錯已依使用者確認更新。數值／Gap、shared 條件及 prefix identity 已依白箱證據修正，U1 已確認材料累積整數 mm 精確命中，另明訂算術不可達預檢。現行 Shim 規則維持供使用者檢視；schema 4 發布前提仍沿既有 gate。CLI 4/4 僅代表文件存在，本輪只修 planning，不執行 apply／implementation verification／sync／archive。
