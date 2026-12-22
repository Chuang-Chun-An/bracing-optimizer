# 本體模板與當次來源證據重用設計

## 閱讀導航

- **P0 現在必讀**：方案摘要、D1 模板發布與接線、D3 一次來源檢核、D5 fallback／權限；先讀[proposal](proposal.md)。
- **P1 實作前閱讀／條件式閱讀**：模板資料讀 D2／D4；相容性與量測讀 D6；精確規則見[模板 T1–T7](specs/dxf-corner-brace-block-body-template/spec.md)，模組對照見 Architecture Alignment。
- **P2 需要時再讀／可先跳過**：決策的歷史證據與 rejected alternatives；本案不改 Solver、25 mm 演算法或 Ownership winner，可先跳過其完整推導。

## 方案摘要

當次 operation 管理兩種不同的私有資料：同定義可共用的**局部本體幾何**，以及僅能供同一 root 使用的**已完整檢核來源事實**。每個 root 仍有自己的 raw、supports、coverage、scope、Body witness 及下游結果。

```text
Importer raw + current scope
          |
          v
root supports once --> independent structural audit once
          |                         |
          |                   same-root evidence reuse
          v
definition has qualified template?
      | no                         | yes
      v                            v
full hypotheses + selection     transform local body
      |                            |
      +--> current admission / full-source Ownership / relation gates
                     | success                 | expected template failure
                     v                         v
             staged candidate             full root path once
                     |
          live final revalidation --> existing atomic commit
```

## 決策對照

| 決策 | 精確契約 | 實作任務 |
|---|---|---|
| D1 延後本體搜尋，第一個合格者發布模板 | T1／T2／T5；body-selection G1–G3 delta | A.2、C.1–C.4、D.1–D.3 |
| D2 模板只保存局部幾何與定義內來源 | T1／T2／T4；scope R1 delta | C.1–C.3 |
| D3 每 root 一次 producer 與獨立完整檢核 | T3；core R1／R5、scope R1 delta | A.3、B.1–B.5 |
| D4 目前來源重綁與不同幾何真值分工 | T4／T5；core R4、visible R3 delta | A.2、C.3–C.5、D.1 |
| D5 staged fallback 與人工／生命週期保護 | T5／T6；scope R6、body G3–G5 delta | D.2–D.5、E.1–E.3 |
| D6 誤差 ledger、實測與相容性 | T6／T7；visible R7／R9、body G4／G5 delta | A.1–A.4、E.1–E.5、F.1–F.5 |

## 現有脈絡（Context）

動機見 proposal。以下是已讀實作中會影響接線的事實：

- `DXFImporter._geometry_groups/_extract_entity/_corner_brace_leaf_scope` 已有實際 leaf、instance path、resolved style／visibility、transform 與 WCS 值，不以 ordinal 猜來源。
- `_CornerBraceRecognitionOperation.candidates` 目前先建立支持及完整 core geometry，`activate_deferred_roots` 才在 Waler／Strut 可用後准入、分組、排名、Ownership。只在排名後加一個 cache 將省不到前面的列舉，因此必須延後後續同定義實例的 core 建立。
- `_tolerant_bundle_valid` 現行每次呼叫 `_project_tolerant_supports` 完整重建；root provenance consumer 又檢查 atoms、raw intervals、pieces、registered cuts 等。`_CornerBraceRootProvenanceChecks` 已有 call-local typed-reference memo，但不同 consumer 之間不共用。
- 完整有限來源圖在每個 root 的 Ownership 建立一次。模板 Body 不允許取消該圖或換成第一支 graph；本 change 不實作輪廓模板。
- 舊 scoped bundle／computation 假設 Body 必須在該次完整 core 集合中。新模板 Body 不能冒用舊 signature 或把舊 validation 改成永遠 true；需要明確的 template measurement view 與目前來源 witness 契約。

## 目標與非目標（Goals / Non-Goals）

目標是同定義第一次完整找本體、後續只建當地有限來源與重驗工程關係，並消除相同 root evidence 的 producer 重建。完整路徑與模板路徑共用同一套下游 gates、diagnostic producer 及正式化。

第一版採保守 eligibility：只重用已證明一個來源單位的頂層 LINE 圖塊，無 nested／clipping／array，正單位縮放及標準 XY 旋轉／平移。多單位與未支援來源交回完整路徑；不擴張一般相似圖形匹配，也不建立第三套 Terminal／Ownership 演算法。若實作發現此充分資格需要額外限制，必須記錄具體原因與實際命中數，不能為命中 68 支降低來源要求。

## 技術決策（Decisions）

### D1 讓第一個合格實例先完成必要 gates，後續才套模板

保留既有兩階段 operation boundary。在 `candidates` 保存每 root 的原 group、scope、已驗證來源與原遍歷序位；可用模板定義的 core 工作留到 Waler／Strut 有限工程線已準備完成的 activation 階段。Definition 內按原檔遍歷順序依次處理，整份輸出仍按原來源序位整理，不按完成速度、handle 排序或顯示 CB 編號決定第一支。

沒有模板時呼叫原完整 core／admission／unit proof／ranking。第一支必須為一個 proved unit 的唯一 active winner，通過完整來源 Ownership 與既有 pure finite relationship revalidation 後才發布局部模板；正式 entity／CB ID 仍留在原後段建立，不提前寫 World。發布前的純 gate 可重用既有 helper；最終正式化仍依目前 members 重驗，成本另列。

有模板時不建立完整 root tracks／pairs／Bodies 集合，只建立當地 template Body、來源 witness 及當地 gates 所需 view。預期失敗走一次完整 fallback。第一支不合格不發布，後續可成為第一個合格者。每個當次模板帶 generation 與實際 prototype／定義引用；prototype 的 source／definition／operation 失效，或其最終資格失效，尚未 commit 的依賴結果全部撤銷。預期工程失敗的依賴 root 完整 fallback 一次，該失效 generation 在本次不再發布，避免循環重試；correctness exception 則 abort staged operation。

**取捨**：不先為全部 76 支算完 core 再命中模板，因為那只省末端選擇。也不以第一個看到的 INSERT 無條件定稿，避免失敗原型污染後續。

### D2 Operation 只擁有小型、不可變的幾何模板

在既有 `_CornerBraceRecognitionOperation` 增加私有 registry，使用小型 frozen record／tuple，不建通用 cache framework。Registry scope 就是 operation owner；模板本身只有局部幾何、定義內 leaf／有限區間索引、政策依賴與可查回 prototype 的私有 audit reference。

Key 必須綁定實際 document／block record／定義引用與完整內容版本、leaf 幾何／型別／有效 style 與 visibility、受支援的變換種類及 policy revision。Hash 可作索引但不能取代 actual-reference／內容一致性檢查；圖塊可變時需內容 snapshot／明確失效，不能假設同物件永不變。Block base point、局部座標、entity properties 與有效繼承都須涵蓋。

只對模板的派生點做 prototype inverse 與目前 INSERT forward transform。Importer 的 actual raw WCS 點完全沿原 producer，絕不再 transform、snap 或覆寫。第一支的 scope proof、authority、elevation owner、Waler／Strut、formal IDs 不進幾何模板，也不作後續授權。

### D3 Root supports 一次建立，結構事實與 live 授權分離

在現行 producer 後增加一次獨立結構 audit；它驗證 producer 所產生的 raw membership、exact 支持／atomic coverage、零 gap、direct representative／deterministic rank、style absorption、全部原數值與來源。Audit 必須以獨立可驗證的有限條件覆核結果，不回呼整個 producer 重做，也不只信 producer 自報的 checksum／safe flag。Stage A 固定 tamper／negative controls，Stage B 新舊 validator 對照後才接 consumer。

成功事實放在 operation 下的 root-local frozen evidence holder，保留 actual typed bundle／raw／context／依賴 strong references。每個 consumer 都重新核對 owner active／token、fingerprint、當前 scope／authority／elevation／activity、實際引用、已註冊 cut 及政策依賴。變更引用或依賴就 miss／失效；foreign、unknown、mutable 或錯誤資料不能命中。關閉／abort 的 finally 清掉 holder 與 registry。

各 root 仍有自己的 supports，不能把第一支 exact groups／direct aliases／近似代表搬來。已觀察同一圖塊經 WCS 捨入可有不同支持：來源索引可重綁，不代表 exact union 可以共用。原 `1e-10 mm`／任何正 gap 的規則與 actual raw binary64 均保持。

`recognition.py` 的 root coverage audit 可利用同一 root 的已完整檢核事實；Body membership 對模板分支改為 T4 的明確 template measurement registration 與當地 witness 證明，不能再聲稱它存在於未執行的完整 core ledger。每 Body selected IDs、intervals、finite carrier／cuts 與 witness 仍檢查。這次不額外建立 cross-operation SourceTable、global LRU 或 persistent aliases。

### D4 分開「本體量測」與「實際有限來源」，不製造第二份 raw truth

來源索引採 prototype 所選 supports 的原 leaf／instance-relative 路徑與有限區間，不保存 `GEOMETRY:...` 字串為通用 identity。套用時依目前 Importer actual references 映射到該 root 的 raw／physical supports，必要時可成為多個 finite pieces；使用 actual coverage／trace 限制權限，不強求 supports 數量與原型相同。

當地 Body 有兩類資料：

| 資料 | 唯一決策來源 | 使用者 |
|---|---|---|
| frame／midline／width／本體有限範圍 | 已選模板的局部幾何經目前變換 | 本體量測與當地 axis 求交 |
| raw／physical supports／finite pieces／coverage／selected source witnesses | 目前 root 原始線與一次完整檢核 | visible union、junction／terminal、完整來源 Ownership、診斷及人工安全 |
| Waler／Strut、接點、D、extension、admission | 當前 active members 與上述本體／有限來源 | 當次工程決策與 formalization |

Body measurement 與 raw 支持本來就有不同責任；此案明訂模板可以改變量測值，但不能創造 covered source 或 graph edge。側別、canonical direction 反向及 interval station 必須轉成一致 frame；visible lengths 以目前 selected finite pieces clip 到目前 span 重算，不複製 prototype admission。

若來源映射不唯一、必要有限支持不存在、需跨 gap 合併才能成立、來源單位不完整或需 nearest matching，完整 fallback。不能拿 0.5／12 mm 當來源搜尋半徑。全 root 未選與未歸屬來源仍供 Ownership，不只保留本體兩側。

### D5 根據失敗種類決定 fallback／abort，後段不另立 winner

模板資格不足、型別／變換未支援、當地 template admission／Ownership／formal gate 失敗，屬預期 template miss：在 root 暫存緩衝清掉 template candidates／diagnostics，再以原完整流程處理一次；仍失敗就保存原 unresolved。完整 fallback 重新依原排序選 winner，不建立「禁止原 winner、改試下一名」的搜尋。Template miss 是私有路由理由，不直接新增使用者 blocker。

原始資料 corrupt、coverage／proof 偽造、producer／audit 矛盾與非預期 exception 仍拋 `_CornerBraceCanonicalFailure` 並保留 live Review／Project。不能因模板路徑難接就把 correctness failure 偽裝成可採用的 legacy success。

Protected／pending／excluded／unknown 或舊人工 target 先於 template eligibility 判斷，沿原 scope route；same block 不解除權限。各 Body／source IDs 為當前 root 派生，沿既有 serializer；私有模板與 audit 不序列化。更新現行 runtime policy guard 使舊 derived cached result 重新辨識，保留人工／elevation／confirmation；無唯一 mapping 沿 requires-review，不做 schema migration。

### D6 前置保存可重現 ledger，幾何驗收與加速分開

本次討論的幾何／metadata probes 多為 console 隔離試驗，不能冒充本 change 已落盤驗收。Stage A 在接線前以目前 source／assets hash 保存完整 reference 與可重跑 harness，不能事後把新結果寫成舊 reference。已有永久量測見 `tmp/corner_brace_e2e_20261204/report.html`、`summary.json`、各次 attribution／World／Review capture。

| 已有觀察 | 定位 |
|---|---|
| 正常完整 wall median 116.8898 秒；support projection inclusive mean 約48.12秒；456 producer/reconstruction calls | 現況量測，不是新流程時間 |
| 同 root 304 次相同完整輸入重建，保留 scope 後約30.34秒工作量 | 可重用工作模型，不是已實現加速 |
| 後續68支投影階段42.56秒，搜尋／排名4.56秒，合約47.12秒 | 可能替換階段；本案仍保留各 root supports，不能宣稱全省或再加30秒 |
| 第一支本體套用68支，width 最大差約0.460、axis橫移0.230、formal contact0.325、formal D0.460 mm；一例本體範圍差12mm | 舊計算對照觀察；Ownership／人工接線與完整 formal 仍未驗新流程 |
| 輪廓理想試算約省15秒，後續68份正確 graph 免費供應 | 與本案不同且不實作，不可加成正式收益 |
| metadata前置檢查76支平均約0.31秒、18負例拒絕 | 不含 metadata建立，也不能替代有限來源檢核 |

T7 的 `<=0.5`／`<=12.0` 只用於開發對照，正式熱路徑不再完整重算對照。由 root／source／Waler／Strut 配對，axis lateral 與 body longitudinal extent 分列；formal contacts 按角色配對，不交換端點取最小值。保存所有 68 個 targets 與 8 個 prototypes、可見區間、角度、Terminal／Ownership／diagnostics／manual／高程差異，不只報最大值或 formal 數。若 actual source binding 導致部分 fallback，報真實原因及數量，不預填8／68命中。

量測採固定同一 revision/workspace 與 DXF／Python／OS／Tk／assets，兩模式各 warm-up、至少五組 fresh-process 交錯完整 read-to-Review；原模式使用本變更前 snapshot 或隔離實際舊路徑，不能只手動多加一段廢計算當 Before。分別量 baseline、root evidence reuse、加 template 的增量，必要時 staged controls，避免重複歸因。正式 wall 不裝每 predicate observer；分段與 per-root observer 另跑，標明父子包含關係。範圍、baseline semantics 變更逐筆揭露。

真正效能 gate 是完整正常 wall 的可比較、穩定改善與完整正確性同時成立；若 noise／fallback／新 guard 成本使結果 inconclusive，不宣稱加速或已完成效能驗收。沒有固定70秒或固定百分比門檻，也不藉少列候選／跳過 GUI 來通過。

## 架構對齊（Architecture Alignment）

沿用 DXF importer／recognition／Workflow／Review 的既有責任與 transaction boundary；修改的是私有資料生命週期，以及合格模板 branch 的量測與候選契約。這是對 `docs/ARCHITECTURE.md`「無 cross-root state」的**純幾何、單 operation 狹義例外**，scope／raw／coverage／authority 仍 root-local。Domain 的 selected-only 量測與完整候選要求由本案 delta 明列例外，Solver engineering hard constraints 不變。

| 模組 | 責任 |
|---|---|
| `importer.py`／`corner_brace_scope.py` | 真實定義／leaf／transform／style metadata 與每 root 原來源；不決定 cache 權限 |
| `corner_brace_activation.py` | owner／registry／deferred 順序／single fallback／staged outputs；不複製幾何政策 |
| DXF 私有小型幾何 helper（可新增單一專用模組） | 局部本體與當地來源綁定／變換；無 UI、I/O、persistent state |
| `corner_brace_visible_support.py`／`corner_brace_tolerant_support.py`／`recognition.py` | root producer、獨立 structural audit、實際引用重用及逐 Body witness |
| 既有 admission／Terminal／Ownership／relationship helpers | 當地工程判斷，保持 winner 與容差 |
| `review_workflow.py` | 當次權限、late revalidation、atomicity、policy guard；不另選本體 |

Review／repair／manual／diagnostics 讀同一份 actual Body＋current source evidence，不能為顯示重跑或重建另一套模板答案。當次 audit 格式可供獨立 evidence exporter，不進產品 schema。實作驗收後才更新 Architecture／Domain／Workflow 真相；本輪只寫 change artifacts。

## 風險與取捨（Risks / Trade-offs）

- **模板建立者／順序改變會改本體量測** → 保存來源與固定原遍歷，新增 prototype-order 對照；不以 handle 打破幾何規則，超 T7 停止採用範圍並 review。
- **舊 Body provenance 預設完整 core membership** → 專用 template registration 與 actual finite witnesses；禁止偽裝舊 core Body 或放寬所有 caller。
- **一次 audit 等同只信 producer** → 獨立 predicate／atoms／membership／direct representative 負例與對照；計數區分 producer、audit、consumer，不改原錯誤處理。
- **模板端部約12mm差異影響 visible／terminal** → 使用當地真有限區間重算，完整來源 Ownership；任何真正 gate 失敗 full fallback，不把12mm作gap或gate容差。
- **template failed diagnostics 與 fallback 重複或舊候選被假稱落選** → per-root 暫存、一次發布、T6實際計算範圍 ledger；fallback 才發表原完整結果。
- **節省的搜尋很小而來源仍昂貴** → root evidence reuse 可獨立驗收成本；兩種收益分列，完整 wall 無改善不聲稱性能完成。

### 未採用方案

不以圖塊名稱命中、不搬第一支 supports／scope／ownership／接點、不每支 full shadow 再驗誤差、不用新的0.5mm合併工程線、不保留偽造602筆候選、不建立 generic SourceTable／跨 operation cache，也不以反例為由自行放寬正 gap 規則。單純只套本體但保持全部456次重建，不能解決主要熱點；完全跳掉各 INSERT 投影則會失去實際有限來源與人工證據。

## 相容性與導入（Migration Plan）

依 tasks 的 A 基線／counterfactual、B root evidence、C template geometry、D staged 接線、E correctness／GUI／saved compatibility、F完整效能與verification依序進行。正式接線前 A/B/C 各自測試 gate 通過；D 才啟用，失敗使用原 staged abort，不新增 UI 開關。回退採停止使用新模板路徑／恢復原內部 policy 並重新辨識，保留原 saved manual state；不更動 DXF／golden／references，不自動 sync 或 archive。

沒有尚待決定的工程政策。Deferred record 的具體欄位與 audit helper 的私有名稱可依既有模組小幅調整；來源映射或一次檢核無法滿足 T3/T4、需新 schema、需修改 winner／gap／hard gates 時必須停止並指出契約矛盾，不能自行擴 scope。
