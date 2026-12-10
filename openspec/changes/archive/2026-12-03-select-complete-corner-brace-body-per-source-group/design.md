# Design：保留完整證據，分組選本體，再共同檢查歸屬

## 閱讀導航

- **P0 現在必讀**：D1 原來源與單位、D2 完整度選擇、D3 完整來源的 active Ownership。
- **P1 實作前閱讀**：D4 診斷處置、D5 身分與相容性、各 Stage 的[任務](tasks.md)；首次接線前須讀「驗收基線」。
- **P2 需要時再讀**：效能量測、風險與替代方案；未修改的 Solver 與既有 25 mm 列舉演算法可先跳過。

## 方案摘要

沿用現有 canonical geometry 與 admission，增加小型 operation-local「哪一支角撐／為何選此本體」證據。完整 ledger 不變；供 Ownership 的 active Body 集合才減少。

原 root 與完整來源 → 全部原 geometry／前段 admission → 驗證單位 → 每單位完整度 proposed winner → 同 root 聯合 Ownership → 重驗原 finite relationship 及既有 guards → 正式發布／typed 調查紀錄。

「單位」是一支角撐的辨識範圍，不是新 root 或 persistent owner；「active」表示進入獨立工程競爭；「落選」保留原 geometry／admission，並不表示已證明為端板。「成功單位」必須完成所有後段檢查，不能只因排名第一就解除診斷。

## 決策對照

| 決策 | 對應規格 | 任務 |
|---|---|---|
| D1 保守分組與原 owner | [新規格 G1](specs/dxf-corner-brace-body-group-selection/spec.md) | Stage A／B |
| D2 完整度及同分 | 新規格 G2；occluded delta「完整候選」 | Stage C |
| D3 同 root 聯合 Ownership | 新規格 G3；ownership delta；core R7 | Stage D |
| D4 Typed disposition | 新規格 G4；visible R7；occluded「無唯一合法解」 | Stage E |
| D5 身分／證據／序列化 | 新規格 G5 | Stage F／G |

## 現況與設計邊界

動機見 [proposal](proposal.md)「Why」。目前 `corner_brace_activation.activate_deferred_roots` 已持有 frozen route、完整 deferred geometry、當次 scope／owner，並先產生全 Body admission，再將所有 admitted Bodies 送入 `_canonical_finite_ownership`。後者及候選 producer 使用原 Body-set 選擇；因此同一主體替代解釋仍會構成多 host、附屬反證或停止訊息。

`_stopped_evidence` 對每個未准入 Body 建立 evidence 與 error；`validation.py` 亦讀取 typed admission。因此只改一個最終 message list 不能關閉問題，也會形成兩份 truth。Importer 目前先收正式候選再收全 evidence，使新增正式結果能改變 admission 收集順序。

目標是沿用已成立幾何與生命週期，只改分組／active 身分／選擇／typed 診斷投影。不提前縮減 25 mm 完整列舉，不設計全域 SourceTable，不重做幾何後端，不推動 legacy promotion。

## 設計決策

### D1 原 root 保持容器，辨識單位使用保守的充分證據

入口仍是原 `corner_brace_scope` 與 deferred canonical route；unknown／legacy 不進新接線。候選分區可以提前提出，但必須以完整 whole-root 支持與 Body ledger 驗證後才具有選擇權。禁止以單一 leaf、單一 handle 或 raw contact components 直接決定最終單位。

實作以小型 pure helper（建議 package internal `corner_brace_body_selection.py`，不是新 framework）回傳當次 unit evidence、Body membership 與未歸屬來源索引。不得重新定義持久來源身分、公開 API 或建立 joined owner。原本的零候選來源仍保留原 unresolved producer。

前輪驗證使用兩種有界的充分證據，作為本次初始實作範圍：

1. **多個可分離本體區**：有限接觸 component 只能提出分區；至少兩區各能用原 bundle physical supports 建成單一主體。原完整 Body 的單一 selected RailTrack 不得跨區，來源幾何包絡須不交疊，且不得有重疊的平行本體範圍。若兩條完整 selected Tracks 分別屬於兩個已證明獨立單位，這個組合不是任一單位內的 Body；記錄 cross-unit pair 及兩個單位 identities，不改原 Body／admission 真值，也不標為端板。這與未知來源 membership、單一 Track 跨區或未決連續支持依賴不同，後者仍否決新分區。未歸屬區不能另有 admitted Body 或未決跨區本體支持。局部幾何只作證明，最終仍引用 whole-root 原 Body／supports／signature，不用局部重算值覆寫量測。幾何包絡僅是保守否定相依性的輔證，不能代替端板 polygon containment。
2. **同一主體的替代解釋**：優先辨認兩側都有足夠實際連續支持的完整 witness；其 selected principal supports 在當次 span 內各自超過既有 visible 門檻，所有這種完整 witness 必須共享同一無向 principal support pair。其餘 admitted 解釋須至少使用其中一條 principal support，且全部 admitted 解釋具有同一組實際 finite Waler／Strut source identities。共同有限重疊區的中央截面，按既有方向／寬度 gate，必須只有這一組可成立的 principal pair；這項截面檢查只作單位充分證據，不是新的本體 hard gate。

第二種證明不宣稱世界上不會有平行角撐，也不要求所有合法遮擋角撐都有雙側完整 witness。不滿足上述充分條件者維持原路徑，不憑主觀形狀或樣本 handle 擴張。單一 admitted Body 仍須有來源／範圍完整證明；「只有一筆 admitted」不能遮住其他未歸屬獨立問題。

每份 unit evidence 至少引用原 root／operation／scope，有限來源與原 Body signatures、principal／分區證據、所有候選的唯一歸類、跨區檢查及未歸屬來源。對端部／剩餘支持，不以「進了同 INSERT」就自動宣告每一線屬於同一主體；整份來源證明必須足以否定遺漏的獨立單位。證明不足不進成功單位診斷豁免。

Y29 `16A269` 的 13＋13 本體線與中間 4 條雙路 Strut 來源是驗收案例。中間來源不屬於這兩支 CornerBrace body unit，但仍保留原 root、角色／用途與其他辨識用途，不新增垃圾線／輔助線產品角色。

**替代方案**：只按接觸拆組會切斷有 gap 的合法本體；一 INSERT 一支則無法保存 Y29／Y1A 雙本體。全域任意分區搜尋、按軸線 proximity 合併或 handle 名單都不採用。本設計接受證據不足的保守覆蓋範圍，避免為特例建立一般 CAD 分解器。

### D2 在原 admission 之後選最完整 Body

所有 legal geometry／admission 仍先列舉一次。重用 admission 的唯一關係及 D，重用 selected physical supports 的有限 unions：

- `score1 = length(left_union) + length(right_union)`；
- `score2 = length(intersection(left_union, right_union))`，位於同一 Body 共同縱向 frame；
- 都只計 Waler–Strut span 中實際覆蓋；overlap 一次、gap 零、端部實際線照計。

先以全單位 `max(score1)` 取差 `<=1e-6 mm` 的集合，再取其中 `max(score2)` 的同精度集合；只剩一個才 winner。禁止逐對近似比較／傳遞鏈造成 permutation 差異。這個精度不是 1e-10 mm 幾何等價誤差，也不是端板 1e-6 mm closure 權限。

18B0 的 N05／N20 第一分數均 2417，第二分數 1208.5／1196.5；N15 第一分數 2405，因此選 N05。N05 width 約 350.4916 mm、原選定中心線保持，不把它改成理想 350 mm 或把 12 mm 短線移除。這些是實測驗收值，不可寫成產品 handle／candidate 編號條件。

每個單位有至多一個 proposed active winner；兩層同分、分組缺證與零 admitted 不採用新選擇。多個獨立單位各自可有 winner，不比較它們誰更長。相同來源／幾何的等價歸併仍由既有 physical identity 負責，排序不新增 equality。

此處的 G2 winner 是後段檢查的暫定輸入，不是正式發布結果。前段 admission（包括當次唯一 finite relationship）必須先完成，G2 排序之後才做完整原來源的 active Ownership；後者的附屬排除早於最終發布及關係重驗，不能倒置成先 Ownership 再 admission，也不能以排除失敗為理由改選次名。未取得 G1／G2 證明者維持原路徑及其原選擇順序；缺少新證明本身不使原可成立結果變 unresolved。

**替代方案**：保留最大相容 Body 數量、最長單一線、raw fragment 多數票、以端板面積挑 Body、先依 relationship 成功率排名，均不符合已決定的完整度政策。

### D3 只減 active competitors，完整來源與真實反證保留

在 `activate_deferred_roots` canonical 分支，把 ownership Body 視圖改為同原 root 所有已證明單位的 active winners；一次呼叫原 `_canonical_finite_ownership`，仍輸入完整原 bundle supports。未歸屬線與落選解釋的 raw lines 不從來源圖消失。原始支持、carrier continuation、graph、cuts 及 winner 的有效 outlines 應與相同 winner 的完整來源基準一致。

若根內某範圍未證明，不能把該範圍 admitted candidates 丟掉後只檢查成功部分；初始接線保守保留該 root 的原處理，除非可證明完整獨立且共同來源／ownership 無遺漏。不得用部分成功的其他單位掩蓋未知相依性。

`classify_corner_brace_end_plates` 的有限幾何／多宿主／循環／完整包含規則不重寫；改的是輸入 active membership。獨立 active Body 共用 plate 或支持依然會構成同一 component。選中本體被擋後不回頭選下一個；不以「想要更多 formal」反覆試 winner。

保留全 Body／admission ledger 及每個 Body 的處置，並保存實際 active Ownership assessment。對不再 active 的解釋，不捏造新的 terminal／ownership proved 值，也不要求正式生產重算所有落選者的昂貴 Ownership 才能保留其幾何與停止事實。前輪 probe 同時計算原／active 視圖只為比較證據，不是 production 雙算規格。

18B0：原 32 supports、376 contours 保留；N05 的 19 terminal cuts、26 outlines 不變。由原 11 admitted 的替代解釋造成的多 host／subsidiary counter-relations 退出 active 競爭。N05 仍是 `unproved/ambiguous_terminal_contours`，不強改為 proved；既有 singleton 狀態本來就不是獨立 Body 完成 blocker。

**替代方案**：每單位分別跑截斷來源的 Ownership 會漏共享端板；直接停用 Ownership 或清掉其 status 會解除真正阻擋，均不採用。假設兩支幾乎重合平行遮擋角撐的人工反例，不作阻擋 18B0 的依據；用兩個斜向本體共用有限端板的工程反例驗證即可。

### D4 一份 typed disposition，同時產生正式與調查投影

在 Body／admission 事實外增加 operation-local 處置：原 Body identity、unit membership、兩項分數、proposed winner、落選理由、最終 scope 成敗及阻擋原因。這是衍生處置，不回寫 `BodyGeometryEvidence` 或 `admission.admitted`。

`_stopped_evidence`、候選 producer、canonical diagnostics 與 `validation.py` 都必須讀這份同一處置；在訊息生成前決定「獨立工程錯誤」或「成功單位的非阻擋落選紀錄」。不能在最後刪某代碼，更不能用 root 成功旗標把所有同 root 錯誤隱藏。

只有唯一歸屬成功單位的解釋才可使用非阻擋投影。先暫存 winner／敗選處置，再在 full-root Ownership、finite relationship 重驗、authority／elevation／人工 guards 完成後產出最終診斷；如單位失敗，原 blocker 仍生成。未證明範圍／無 winner／同分／未知獨立來源保留原處理。

實作時 finite relationship 重驗成功仍只是 provisional：正式 `CornerBraceConnection` 及 Workflow 後段人工重播／高程重驗須完成，且目前正式 Body、Waler contributor 與 Strut identities 相符，才發布 successful disposition。停止訊息延到此時由同一 typed fact 決定是否生成；不是先生成再刪除。若後段 connection 失敗，保留原 true error 並生成原停止 payload，不重選次名。

原始停止 verdict、原因、owner、handles、原錯誤 payload 與新處置的關聯可由既有 debug／investigation 出口呈現；不新增 persistent registry、不解析文字。在正式 diagnostic 移除處須有逐筆 typed 原因。其他角色、legacy、active 真實錯誤原文與相對順序維持。

### D5 工程 identity、順序與保存安全

幾何 SSoT 是原 whole-root `BodyGeometryEvidence`；准入 SSoT 是同 operation 的 admission；分組與排序 SSoT 是新處置證據；歸屬 SSoT 是完整來源 active assessment；正式結果仍由原 workflow staged result 擁有。所有投影以這些原始 identity 關聯，不複製另一份可變幾何或在 UI 重算。

保留現有 importer 的「正式先收、再全 evidence」順序，不另外引入與採用結果無關的新排序政策。新 formal 可改全新 import 的顯示 CB 編號及 admission array positions；驗收保存 ordered diff，另外以唯一 Body identity 比對事實，不能只忽略整份 array。原 Body evidence tuple 順序應保持。其他角色 diagnostic 相對順序不變。

`project_candidates` 的 physical target／來源 fingerprint／scope／authority 身分規則不改。顯示 CB ID、`candidate_points.component_id` 可在 fresh import 重排；saved/manual target 不按 ordinal 轉移。任何無唯一對應資料保留並 requires-review；保護人工 record、adopted geometry、template／selection、elevation／confirmation、pending／excluded，不能降權成 automatic。

operation token、scope、unit records 與 guards 不序列化，不建 schema／alias。當次私有 runtime policy/context guard 須反映選擇政策，拒絕舊 cache 後沿既有隔離 rebuild／replay；不改 DXF fingerprint 迎合新 physical key。cached／disk Resume、Recovery、排除還原、人工採用與失敗 rollback 需獨立驗證。前輪 fresh-import counterfactual 沒有涵蓋這些 stateful acceptance，不能宣稱已通過。

## Architecture Alignment

沿用 [ARCHITECTURE](../../../docs/ARCHITECTURE.md) 的 DXF 垂直子系統分工，不改主系統分層或交易 owner：

| 位置 | 責任與依賴 |
|---|---|
| DXF recognition pure helper | 分組證據、interval 分數及處置；僅依 models／geometry／既有 Body、admission 契約 |
| `corner_brace_activation.py` | 持有當次 token、proof、route 與 orchestration；整合完整來源 active Ownership |
| `corner_brace_recognition.py`／`corner_brace_end_plate_ownership.py` | 重用有限幾何／量測／歸屬，沒有 UI 或 persistence |
| `recognition.py`／`validation.py`／diagnostic projection | 同 typed disposition 生成正式與調查資訊 |
| Importer／Review Workflow | 投影、既有 staged 採用與人工 replay；不另算 winner |
| Presentation | 顯示既有結果；不推導 geometry／grouping |
| Domain／Algorithms／Solver | 不變，不依賴 DXF 或 GUI |

本 change 新增的是 DXF operation 內責任，沒有建立新的架構層。驗證後將真實成立的 owner／policy 更新到相關長期文件，現在不寫成已完成事實。

## 驗收基線

以下為前輪同一 current workspace 的隔離 counterfactual 摘要，作為實作待重現 ledger。當時 HEAD 為 `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`，workspace 有既有未提交修改；HEAD 單獨不代表完整 snapshot。曾核對 506 個受保護檔案未變。此規劃文件沒有把當時記憶中的 probe output 冒充已落盤的完整執行證據；Stage A 必須重新保存目前可重現的 source／asset manifest、baseline 與原始輸出，再開始實作。

### Stage A 的預期差異證據門檻

Stage A 的原路徑 baseline 完成後，須以同一 source／asset snapshot 的隔離 counterfactual 落盤預期新增 16 支的逐筆對照：原 root／Body identity、左右 selected physical supports 及有限區間、原始來源索引、兩項分數、width／midline、唯一 finite Waler／Strut identities、Ownership 結果、formal／diagnostic 的原值與預期處置，以及顯示 ID／admission ordering 的 ordered diff。預期保留的 602 Body 與 admission 事實、原 60 formal 及 B1 H1 8／8 也須對照；不得只記合計數。

舊 visible R7「Y05 預期差異須先核准」指先前 tolerant-equivalence 差異的既有核准邊界，不重新開啟該核准，也不把本 B2 已核准的 G1–G5 政策再交回使用者決定。本 change 仍保留先有逐筆工程證據才接 production 的要求：Stage A 保存並技術核對本次預期 mapping／ordering，無法重現或出現政策外差異時保留待查，不能把規劃值視為實測值；完成後可依已授權 apply 繼續。Stage F／G 再用正式實作驗收對照，不能後補 Stage A 作為已先完成的證明。

Requirement／scenario 的執行責任與證據狀態見 [Stage A 契約及驗收索引](evidence/stage-a-contract-mapping.md)。Stage A 已落盤並核對的 prospective mapping 與後續待驗證項目分開列出；預期證據完成不代表 production 實作或 Stage F／G 已驗收。

| 目前樣本 | formal 前／隔離後 | Body evidence 前／後 | 須保存 |
|---|---:|---:|---|
| Y05 第三層 | 60／76 | 602／602 | 原 60 幾何、連接與 contact；新增 16 逐筆支持；B1 H1 8／8 |
| Y29 第一層 | 74／74 | 227／227 | 35 個雙本體 INSERT、70 單位與未歸屬線；原錯誤不變 |
| Y1A | 52／52 | 156／156 | 26 個雙本體 INSERT、52 單位；104 替代解釋不再 active |
| Y05 第一層 | 65／65 | 74／74 | legacy 不變；既有 gap 支持與診斷保留 |

Y05 第三層 76 canonical roots 中，16 個多解主體有 155 admitted hypotheses，選出 16，139 不再 active；另 60 roots 各有既有 admitted 本體。typed 投影驗證保留 387 筆停止事實與對應原 error payload；CornerBrace user-facing errors 為 0、76 個 recognized ReviewItems，並未把 singleton Ownership 強改 proved。原 602 admission 內容不變但有 590 個 array positions 改變；原 60 個顯示 CB ID 重排。這些數量不可作產品程式分支。

仍有其他角色錯誤，例如 Waler source／contact、AMBIGUOUS_CENTERLINE 與 DUPLICATE_ENGINEERING_COMPONENT；不得宣稱整份 DXF 無錯、可完成匯入或正式 suite 全綠。Y29 既有 Body unresolved 2、admission-stopped 152、relationship unresolved 1 等也未被此試驗解決。

### 正確的 602 reference

目前 B1 核准 reference 為 [y05-after-projection.json.gz](../archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/after/y05-after-projection.json.gz)，包含 602 Bodies／602 admissions／60 formal。測試 fixture `tests/fixtures/corner_brace_current_y05/third-floor-baseline.json.gz` 是舊 509 projection，不能以它要求本 change 回退 B1，也不得更新它迎合新結果。

新增 expected、mapping 與診斷差異放本 change evidence／新增針對性測例，不改 golden、saved corpus 或核准 reference。舊測例若把候選投影完全相同當 oracle，須逐項證明新選擇政策差異，不能降低 assertion 掩蓋真正回歸。

### 新增正式本體的規劃 ledger

| root（僅驗收索引） | width mm 約值 | Waler | Strut |
|---|---:|---|---|
| 15A5 | 350.2309468822 | DD3 | CDF |
| 178D | 350.4597798342 | DD3 | CDF |
| 181D | 350.2458009013 | DD3 | D05 |
| 18AD | 350.4940425231 | DD3 | D05 |
| 18AE | 350 | DF7 | CDF |
| 18AF | 350.4618937644 | DF7 | CDF |
| 18B0 | 350.4916018025 | DF7 | D05 |
| 18B1 | 350.4964832437 | DF7 | D05 |
| 1941 | 350.4699351896 | 10AF | FEB |
| 19D1 | 350.4699351896 | 10AF | FEB |
| 19D2 | 350.4940425231 | 10AF | 1011 |
| 19D3 | 350.4940425231 | 10AF | 1011 |
| 19D4 | 350.4721435316 | 10D3 | FEB |
| 19D5 | 350.4677268475 | 10D3 | FEB |
| 19D6 | 350.4940425231 | 10D3 | 1011 |
| 19D7 | 350.2458009013 | 10D3 | 1011 |

此表的十進位約值只供人核對；實作驗收比較原 binary64 geometry／完整 finite supports，不以表格小數截斷容差授權。

### 必須保留的負例

- Y05 第一層 14 個 raw-disconnected、但整組可成 Body 的來源不能按接觸切開：F9E、FD3、104C、106D、1081、108F、10FB、110D、1125、1126、113E、113F、11D0、1205。14 是來源數，不是宣稱新增 14 支 formal；原正式 65 支保持。
- Y29 兩個散線來源的 4＋1 components 單獨無 Body，整組有 Body，維持原組／legacy；包括原討論的一支正式案例。
- 400 mm 真 gap 不填、不計長度，但不能單憑 gap 拆解同一本體。
- 兩斜向角撐各有自己的 finite Waler、共用 Strut，均通過 admission，卻共用有限端板：完整原來源須仍回報 `same_plate_multiple_hosts`。低階 synthetic 測例不取得 live canonical authority。
- 方向反轉、permutation、nested transform、exact／covered duplicates 不改 unit／winner 工程語意；新增 raw 票數不打破同分。
- 一側合格、兩側同分、零／多關係、protected／pending／excluded／manual target、跨高程與不同 authority 均有對照。

## 效能量測與限制

不外推 root 數或 retired 候選數。保存同 interpreter／Tk／OS／assets／source snapshot 的正常 baseline 與新流程完整 wall time，另量 grouping、score、geometry／admission、Terminal／contour／anchoring、Ownership、formal／diagnostics、provenance。debug／雙路比對 instrumentation 與一般執行分開。

本輪不減 B1 geometry 列舉；潛在收益來自 139／104 等落選解釋不再進 active Ownership／下游，以及統一 typed projection。排序重用已算 intervals，不重新展開 raw。實作須記錄實際 body／contour／ownership comparisons 及新分組成本，不能把重疊成本相加或宣稱一定加速。B1 原有完整 wall-time 結論仍 inconclusive；這個 change 的 counterfactual 同樣沒有正式效能結論。

## 相容、部署與回復

沒有 persistence migration，也無 public feature flag。依 stages 先完成 pure evidence／tests，再在既有 canonical operation 接線；所有 blockers 與人工 state 在 staged 採用前確認。核心 invariant／provenance 失敗保留錯誤並停止 staged 採用，不 broad-exception fallback。可證明不足的輸入使用明確原路徑，不冒充實作例外恢復。

若實作回歸，停用該未核准接線／回復該 change 的程式修改並沿原 route 重算，保持保存人工資料；不得透過改 reference、DXF 或使用者資料達成回復。封存與同步須另行指示。

## 風險與取捨

- **充分證明覆蓋不全** → 初始採用保守 witness；未知維持原路徑，不新增猜測或更嚴的單側 gate。
- **來源分區看似獨立卻共用端部** → 完整來源、全部 active winners 一起做 Ownership。
- **落選診斷豁免過廣** → 逐 Body／單位 typed 最終處置；真正 blocker 與其他角色不動。
- **顯示 ID 重排導致人工誤配** → 身分／raw／authority 唯一對應；無法證明則 requires-review。
- **有更多 formal 但吞掉證據** → ordered Body ledger、全部 admission 事實及 debug 停止紀錄逐筆驗收。
- **效能變慢** → 避免 production 雙算全 losers；正常 wall time 與階段量測分開，未明即 inconclusive。
- **正式環境既存 suite 失敗** → 正常 Tcl/Tk 初始化後執行；以可重現控制組區分新增回歸、已存問題、環境及核准契約差異，不靠 skip／mock GUI 取得全綠。

## 待決事項

沒有待使用者決定的產品政策。局部 helper 的內部型別／檔名可依現有邊界微調，不得改分組充分證據、排序、scope、來源保留或驗收。若需超出這些條件，停止並提出具體工程案例重新討論。

