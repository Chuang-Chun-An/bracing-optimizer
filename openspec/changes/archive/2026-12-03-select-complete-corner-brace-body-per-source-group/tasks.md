# Tasks

## 實作前閱讀

- **P0 現在必讀**：[Proposal](proposal.md)「主要流程／不變事項」、[Design](design.md) D1–D3、[新規格](specs/dxf-corner-brace-body-group-selection/spec.md) G1–G3。
- **P1 實作前閱讀**：Stage A 看 Design「驗收基線」及 G5；B 看 D1／G1；C 看 D2／G2；D 看 D3／G3 及 ownership／core deltas；E 看 D4／G4 及 visible／occluded deltas；F 看 D5／G5；G 看 Design「效能量測／風險」與全部 requirement mapping。
- **P2 需要時再讀**：舊封存證據與未變更的幾何演算法；Solver、材料最佳化與其他角色的功能設計可先跳過。

本 change 已依使用者授權進行實作；完成度以各項 checkbox 與對應 evidence 為準。每 Stage focused tests 通過後才進下一階段；尚未勾選項目仍待驗證，不因規劃 artifact complete 而視為完成。所有 log、manifest、mapping、normal／instrumented timing 與 verification 放本 change 的 evidence／tmp，不改既有核准資料。若目前 source／assets 與規劃 ledger 不符，先記錄具體差異，不能默默重設預期數量。

## 1. Stage A：固定目前基線與契約索引

- [x] 1.1 對應 G5／D5，在 change evidence 保存 git revision、dirty workspace 相關 source／tests／assets／references SHA256、Python／OS／Tk 環境與執行命令；驗證可區分 HEAD 與實際 workspace，且受保護資料未變。
- [x] 1.2 對應 G5／Design「驗收基線」，以未接新流程的 current code 保存四份樣本完整 baseline、Y05 602 reference 對照及 18B0 ledger；驗證原 formal 60／74／52／65、Body 602／227／156／74，不使用 509 fixture 覆寫 B1。同 snapshot 隔離 counterfactual 須在 production 接線前保存預期新增 16 支的 Body／physical supports／有限區間／來源／分數／width／midline／finite identities／Ownership 逐筆 mapping、診斷處置與 ordered diff，並保存 602 evidence、原 60 formal、B1 H1 8／8 對照；只跑原 baseline 不算此項完成。
- [x] 1.3 對應 G1–G5 與四個 delta capabilities，建立 requirement／scenario → module／focused test／acceptance ledger mapping；明確限定 admission → G2 proposed winner → 全來源 active Ownership → 關係重驗／正式發布、未證明維持原路徑且不新增 blocker，以及歷史 tolerant 核准與本次已核准 B2 政策的適用範圍。production 接線前須完成 1.2 預期 physical mapping／diagnostic ordering 的技術核對，缺證不標完成、不猜配或默改預期；既有政策內核對不另增使用者核准步驟，政策外差異才回報。

## 2. Stage B：來源內單位證據與缺證保留

- [x] 2.1 對應 G1／D1，在 DXF pure helper 建立 operation-local unit／membership／未歸屬來源證據，引用原 root／bundle／Body identity；以單本體、跨 root／role／usage／elevation／authority／activity 測例驗證不跨界、不產生 persistent owner。
- [x] 2.2 對應 G1／D1，實作多可分離本體區的保守證明與 whole-root tracks／Bodies 跨區否決；驗證 Y29／Y1A 多本體 INSERT 分組、局部支持映射回原 geometry，以及 16A269 中間四來源仍保留且不被標成端板。
- [x] 2.3 對應 G1／D1，實作 principal-support 單主體 witness 與 admitted family 對應；驗證 16 個 Y05 H350 roots 依泛用有限支持事實取得單位、18B0 N05／N15／N20 同屬一主體，不使用 handle／linetype 名單。
- [x] 2.4 對應 G1／D1，加入 gap、未歸屬獨立 Body、局部零 Body 但 whole-root 有 Body、一側 visible 合格及未知 scope 對照；驗證 Y05 第一層 14 組、Y29 散線及 400 mm gap 不被錯拆，無證明維持原路徑。
- [x] 2.5 對應 G1／G5，在分組 focused tests 覆蓋 entity permutation、反向、nested transform、exact／covered duplicates 與多角度本體；驗證 unit membership 幾何等價、原 supports／tracks／pairs／Bodies 全 ledger 不變後才進 Stage C。

## 3. Stage C：完整度分數與唯一選擇

- [x] 3.1 對應 G2／D2，在 pure helper 重用唯一 finite relationship span 與 selected physical intervals 計算兩側 union 總長及共同覆蓋；驗證 overlap 只算一次、gap 不計、terminal 照計，Body geometry／admission 不回寫。
- [x] 3.2 對應 G2／D2，實作相對全體最大值的兩層 <=1e-6 mm 比較及 unique／tie／no-admitted 處置；以邊界上下值、等號、近似鏈與 candidate permutations 驗證無 ID／順序 tiebreak，無 relationship winner 排名。
- [x] 3.3 對應 G2／D2，加入 18B0 與一完整本體對多短組合測例；驗證 N05 分數 2417／1208.5 勝出、width／midline 使用原選定值，不移除 12 mm 支持或改為理想 350 mm。
- [x] 3.4 對應 G2／G5，在尚未正式接線前驗證每個已證明單位至多一 winner、不同單位各自可選、無證明／單側未知仍走原路徑；focused tests 須證明 B1 合法 windows／pairs／Body 與 admission ledger 完整。

## 4. Stage D：同 root 的 active Ownership 接線

- [x] 4.1 對應 G3／D3、ownership「既有端板與工程資格保持相容」及 core R7，於 canonical activation 接入同 root 全部 active winners 與完整原 bundle supports；驗證 sources／continuations／contours 不截斷、不 production 雙算全落選 Ownership。
- [x] 4.2 對應 G3／D3，保留原 geometry／admission 全 ledger 與新處置，分開記錄 active assessment；以 18B0 核對 32 supports、376 contours、N05 19 cuts／26 outlines、原 width／midline 不變，狀態仍 unproved／ambiguous_terminal_contours 而非偽造 proved。
- [x] 4.3 對應 G3／D3，以兩斜向本體共用 finite plate／Strut、真共享支持、循環及不完整包含測例驗證原 Ownership blockers；選中 Body 失敗不得改選下一名，未證明 root 不得丟掉未知範圍只發布成功部分。
- [x] 4.4 對應 G2／G3 與 occluded「無唯一合法解」，重用選中 Body 同一份 admission 關係重驗並建立 formal；驗證零／多關係、超限 extension、高程／authority 仍擋，既有 end-plate／visible-admission focused tests 與新接線 tests 通過。

## 5. Stage E：正式診斷與落選調查紀錄共用 typed 處置

- [x] 5.1 對應 G4／D4，在 activation 的 stopped evidence／候選 producer 建立 proposed 與 final disposition；驗證只有唯一歸屬且最終成功單位的解釋可為非阻擋，admission false／stop reasons／raw provenance 原值保存。
- [x] 5.2 對應 G4／D4、visible R7 與 occluded 阻擋規則，讓 recognition／validation／canonical diagnostics 使用同一處置；測試同代碼的成功落選與真未解並存，驗證不解析文字、不事後 code／root／handle 清單刪訊息。
- [x] 5.3 對應 G4／D4，透過既有調查／debug 出口保留原停止事實、owner／handles、原 error payload 與 winner 對應；驗證 387 筆 Y05 停止紀錄可查、76 recognized 與 CornerBrace 正式錯誤 0 的規劃預期，其他角色錯誤與未證明／legacy blockers 保持。
- [x] 5.4 對應 G4／G5，驗證零 winner、同分、未歸屬獨立候選、active Ownership／relationship 失敗、人工／高程 blocker 全保留；確認 Preview／Review completion 不另算 winner，diagnostics focused tests 通過。

## 6. Stage F：身分、順序、人工與生命週期相容

- [x] 6.1 對應 G5／D5，接好 importer 全 Body／admission／正式投影並保存 ordered diff；驗證 602 Body tuple 與全部 admission 事實原值保留，formal-first 收集順序 deterministic，顯示 CB ID／590 positions 的規劃差異逐筆可解釋。
- [x] 6.2 對應 G5／D5，驗證原 60 formal 的全部工程欄位、connections、Waler contact positions 不變，將實際新增 16 逐筆映射至支持／width／midline／finite identities，並與 Stage A 已落盤的預期 mapping／ordering 比較；只在 fresh-import 工程比對中分開顯示 ID，不用 ordinal mapping 人工 target，不以本階段事後證據冒充 Stage A 前置核對。
- [x] 6.3 對應 G5／D5，補 manual／template／selection／protected／pending／excluded／confirmation／高程與無唯一 target mapping 測例；驗證保存原值／authority、requires-review 阻擋、不降權自動採用。
- [x] 6.4 對應 G5／D5，在既有 runtime policy/context guard 與 Resume／Recovery 接點驗證 cached／disk Resume、同 fingerprint stale policy、排除還原及失敗 rollback；確保原交易原子性，無新 schema／persistent unit／alias／跨 operation cache。

## 7. Stage G：整合驗收、正式環境與規格驗證

- [x] 7.1 對應 G1–G5／Design「驗收基線」，對四份 current DXF 保存完整 before／after ledger；驗證 Y05 formal 76 且原 60／H1 8／8 不變、Y29 74、Y1A 52、Y05 第一層 65，Body 602／227／156／74 保留，legacy 未 promotion，所有新增差異具逐筆原因。
- [x] 7.2 對應 G2／G3／G5，執行 corner-brace recognition-evidence、canonical-core、visible-support-geometry、visible-body-admission、tolerant-support、review-compatibility、occluded-recognition、end-plate-ownership、canonical-diagnostics、module-boundaries 與本 change focused tests；驗證 finite-window exhaustive oracle、25 mm exact／上下 1 ULP、permutation／nested transform、原 hard gates 全部保持。
- [x] 7.3 對應 G5／Design「效能量測」，同環境重跑正常完整 wall time 與另列的階段 instrumentation；交付實際 grouping／score／Terminal／contour／anchoring／Ownership／diagnostics／provenance 成本與執行量，不能把重疊收益相加或外推候選數；證據不足保持 inconclusive，B1 舊限制不改。
- [x] 7.4 對應 G5／Design「風險」，先以標準 interpreter 驗證 Tcl/Tk 能建立並銷毀 root，再執行正式完整 repository suite；保存完整 output／總數／passed／failed／errors／skipped／時間與環境，逐失敗用原路徑隔離控制區分新回歸、既存非本 change、環境或核准 delta；不得 skip／mock GUI／降低 assertion 取綠。
- [x] 7.5 對應 G1–G5 與 Architecture Alignment，於實作證據成立後更新 DOMAIN／WORKFLOW／ARCHITECTURE 的選擇、active ownership、診斷及 operation owner 說明；驗證沒有改 Solver truth，DXF／golden／saved corpus／核准 reference 與無關檔案 hash 未變。
- [x] 7.6 對應全部 delta，完成 OpenSpec implementation verification、requirement／scenario mapping 與 `openspec validate select-complete-corner-brace-body-per-source-group --strict`；核對全部 tasks 與實際 log、未解問題／效能限制一致，交付 Verification Report 後停止，不自動 sync／archive。

