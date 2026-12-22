# Design

## 閱讀導航

- **P0 現在必讀**：方案摘要、D1 證據與權限、D2.1 去重與整組辨識分離、D6／D6.1 退役 gates 與兩案交接。
- **P1 實作前閱讀**：辨識接線讀 D3；舊檔／確認讀 D4；模板與 freshness 讀 D5；每組 tasks 的閱讀清單指出對應 delta。
- **P2 需要時再讀／可先跳過**：既有 pure geometry 演算法與歷史性能；不在此重設 Solver、Ownership resolver 或全系統狀態。

## 方案摘要

沿用現有有限支持核心作唯一工程判定來源。來源轉接器先提供真實有限輸入及邊界；Workflow 的人工保護另行驗證；同一套 admission／Terminal／Ownership／formalization 消費同一份 evidence。現有舊 reader 可留作解碼與唯一對應，舊幾何 recognizer 不再是保護或救援措施。

可靠既有來源組的流程是「完整 raw → 逐組 exact／合格近似去重，其他支持原樣保留 → 同一核心分析完整候選集合」。已解析線型可以不同，不要求整 root style 差異全部被吸收；去重的局部證明不擴張為整組來源／權限授權。

先補齊既有來源與旁路的遷移，再完成生命周期、模板及人工相容性驗收，最後移除正式舊入口。沒有來源覆蓋就不能以「先修 Resume」完成本案。

## 決策對照

| Decision | 行為契約 | Tasks |
|---|---|---|
| D1 分開來源幾何與採用權限 | scope R1／R4–R6、core R1 | B |
| D2／D2.1 遷移來源，拆開整組輸入與去重 | scope R1–R3／R5、visible R1／R2、core R1／R2／R8／R9 | A、C 3.1–3.1.3 |
| D3 一套工程判定與端部語意 | core R2／R8／R10、visible R1／R7、G1／G4 | C |
| D4 舊檔／設定／確認 | visible R6／R9、core R10 | D、E 5.4 |
| D5 模板與 runtime identity／freshness | T1／T5／T7、G5、core R10 | E |
| D6 先驗收再退役、交還 Y05 | core R8–R10、scope R6 | F |

## 背景與已確認證據（Context）

動機與已接受的 B 範圍見 proposal；下列為規劃時的現版事實，不代表新方案已實作。

- `review_workflow._corner_brace_scope_context` 將 elevation records、confirmations、preserved subjects、bindings 及 saved references 全納入 protected；`source_protection.project_source_protection` 的 saved decoder 連 converted 自動構件也會列入。
- `_assess_corner_brace_scope`、`_make_support_bundle`、tolerant producer／audit、`_source_unit_scope_failure` 與模板資格均包含 auto-only 或相同 context 依賴。只改最上層旗標不能完成統一。
- `_CornerBraceRecognitionOperation.candidates` 有 protected deferred legacy 及一般 legacy fallback；`_activate_deferred_root` 又按 route 選不同 Body／Ownership／unit view。Importer 未提供 routes 時直接呼叫 `_corner_brace_candidates_from_group`。
- `recognition._refine_corner_brace_axis_intersections` 仍可呼叫 `_refine_corner_brace_axis_intersections_legacy`。這是必查的正式旁路，不只移除 candidates 分流。
- `_merge_related_line_groups` 的 composite 保留 constituents，會讀 elevation assembly owner 與 preserved subjects。需固定實際 source grouping，再分辨「真正輸入變更」與「保存衍生標籤」；不能藉改 grouping 修數量。
- Physical target 的 `scope_identity`、tolerant `scope_key`、provenance／unit guards 也帶入 authority／target／elevation context。共用核心後仍可能只因保存改 key，須與工程身分及採用驗證分開。
- 2026-12-09 唯讀最小例：fresh／initial 0 mm 可 proved；active 0 mm record、confirmation-only、saved-converted-only、material-only override 各自使 protected。真實 Y1A 無人工／無確認時 26 roots 由 canonical 變 legacy，仍各 52 formal／52 connections，證明不是支數遺失才能出問題。
- CD52C 代表本體的額外 transverse source：一 rail 有實際 junction，另一 rail 到端線有 40.45748920785263 mm gap；舊 `_terminal_plates` 的 50 mm 鄰近候選與 `_canonical_terminal_cuts` 的雙有限接觸不等價。這是代表反例，未證明解釋全部 52 筆確認失效。
- 最近 71 個 scope／route／restore tests 有 70 pass、1 failure：`test_staged_convert_forwards_context_and_helper_failure_preserves_payload` 的完整 payload 在 metadata 故障強制 legacy 時有 entity／critical／diagnostics 差異。本案不得把此失敗忽略或寫成全通過。
- Y05 案 A0／A0b 已在目前工作樹；一對一 owner producer 本來可成立，普通設定 consumer 已修復。此處沿用，不再發明 alias registry。原 Y1A 全測仍在 disk Resume 確認斷言失敗，見 `tmp/y05_init_apply_20261208/`。
- 同日 Apply checkpoint 的私有新入口使 Y05 第一層由 65 formal／65 connections 變成 0／0；原 65 支來源均被整 root style／吸收資格擋住。代表 CB1／`corner_brace:F9E` 的 24 條原線為 20 CONTINUOUS＋4 已解析 patterned；原 selected 6 條全為實線型，但不能因此刪其餘 18 條。原 DXF 展開已逐線核對，圖與證據在 `tmp/unify_corner_brace_review_lifecycle_20261209/cb1-visualization/`，失敗紀錄在同目錄上層 `gate-a-mixed-style.md`。純幾何控制不是正式關係或 Gate A 通過證明。

## 設計目標與非目標（Goals / Non-Goals）

目標是唯一的正式角撐核心、完整既有來源覆蓋、穩定工程身分與人工保護。可有必要的來源格式轉接、未解結果及模板最佳化；不能把它們變成按 caller／保存狀態選舊工程算法。

本案不擴修一般 principal 完整性缺口、不新增工程門檻／端板分類、不接管雙圍令指紋優化，不以全域 cache、persistent geometry 或完整歷史連接快照解決一致性。

## D1：保留事實，拆開可計算與可採用（Decisions）

保留 `_CornerBraceOperationScope` 所描述的真實 manual／pending／excluded／owner／status。調整當次 decision 的責任：**來源幾何 proof** 與 **採用保護 reasons** 分開，不把 protected 改成 auto-only，也不刪掉全部 authority 檢查。

最小資料是現有 root／operation 記錄中的三類事實：

- source geometry：actual raw／leaf／transform／有限 coverage、原 root／constituents、真實 owner／partition 邊界及具名缺項。
- adoption protection：既有人工 references／pending／excluded／authority 與能否唯一重播；不從顏色或中文訊息判斷。Authority 未證明的範圍依引用實際觸及的目前 root 決定（2026-12-11 使用者決策，scope R4）：引用來源都存在但全不在 CornerBrace layer 時不影響任何 root；部分觸及時只有被觸及 root 不完整；無法解碼、來源不存在或保存資料損壞仍使整份 Review 不完整。取捨：原全域規則在只修正一個 layer 分類時會讓無關角撐全部消失（Y29 第一層 75→0），收窄後被觸及 root 的保守程度不變。
- relation：目前高程與 finite Waler／Strut、0／1／many、admission／後段結果；沿現有 evidence，不另存一份工程幾何。

沿用現有 dataclasses／proof consumers 的小型擴充即可，不要求新公開型別、全系統 assessment 或通用 permission framework。具體私有欄位名稱是 implementation choice；每個結論仍需 actual producer evidence，不是一個 `safe=True`。

Source geometry 中須能區分「完整來源集合可由共同核心評估」與「其中哪些有限支持可去重」。Resolved style 的不同 partitions 繼續記錄原事實，但不等於 role／visibility／實際 owner／人工權限邊界衝突。某組支持未通過去重，只保留原獨立支持；不能把該結果當成可靠整 root 的幾何錯誤。真正 unknown／矛盾或無法追溯的輸入依原缺項／abort 契約，不藉此洗成安全。

無高程不等於無本體；已知不同 owner／高程或人工來源 partition 不能被合併。沒有同 scope proof 不能靠兩個 None、同 root 或幾何接近補齊。未知來源只能得到可證明的有限事實與具名未解；正式 adoption 仍 fail-closed。

上述共同 scope 限制用於來源正規化／本體分組，不是正式關係的共同 owner 條件。角撐及宿主各自由既有 resolver 取得有效高程，再依 `same_member_elevation` 的整數 mm 完全相等及原 finite geometry 規則判斷連接；不同設計分區／owner 不單獨阻止連接，缺值／requires-review 也不因數值看似相同而通過。

## D2：來源及入口遷移，不保留格式專屬舊算法

來源轉接沿 Importer 既有展開 truth，從 `_corner_brace_source_rows`、leaf scope、constituents 與 `ElevationContext` 建立核心需要的真實輸入。不新增任意跨來源合併或 joined elevation owner。既有 composite 的 key／constituents 是來源清冊，不可當作新人工 owner；每個 atom 必須回到原 source boundary。

**Composite 的兩種身分**：原來源 root 是實際 leaf／handle／path 及 owner／authority 的容器；aggregate 計算身分只表示 Importer 已依既有來源組裝規則證明的那一組 constituents。Scope／core／visible／G1 所稱同 root 計算範圍可使用此已證明的既有 assembly，不表示原 leaf 的 root 被改寫，也不允許新增跨 INSERT／外部散線 grouping。

轉接必須保存完整的 `coverage atom → 全部 raw fragments → 原 leaf／constituent root → 實際 owner／authority` 對應；一個 atom 可有多份重畫證據，但每份 raw 的來源歸屬必須唯一且整份清冊無遺漏。共同組裝證據沿用實際 `assembly_owner`／`source_bindings`，或首次來源準備已成立的完整組裝證據；joined key、接觸、同高程或兩個未知 owner 本身都不是授權。只有已證明共同計算 scope、且其餘 role／usage、實際權限／高程／activity、visibility／lineage 等邊界合格的來源才可依既有 exact／visible R2 規則 union；resolved style 各自保留，不再要求整組相同或全部被吸收。同在 aggregate 清冊仍不授權跨真實來源／權限 partition union。不同實際 owner 或人工 target 邊界仍保留，不能直接刪除 bundle／trace 的 root guard 來放行。

例如，既有 assembly S 的左右 rail／端線分別來自 C1／C2／C3，完整來源集合及組裝證據唯一時，可在 S 的計算範圍辨識跨 constituent 本體與 cut；每個支持／cut 仍追回 C1／C2／C3 的原來源及權限。若其中一段實際屬另一獨立 owner／人工 target，則保存全部來源與反證，但不得借 S 合併或選共同 winner。這是待實作驗證的契約例，不是六組實際素材已通過的宣告；A 1.3 須提供至少一組當前素材的具體 prospective 對照。

### D2.1：整組可辨識，去重逐組證明

1. 沿用原分組及完整 raw table，先驗實際 membership／leaf／transform／finite coverage、role／usage、visibility 與來源／權限分界；不因不同已解析 color／linetype／pattern／lineweight 要求單一 style partition。
2. 重用 `_union_supports` 的 exact 閉區間規則及現有嚴格 direct-representative helpers；exact 共線重複、反向、覆蓋、部分重疊與 exact adjacency 計算一次。近似仍用已核准 `Fraction('1e-10') mm` 及全部距離／方向／尾端／零 gap 條件，不改數值、不新增第二套幾何算法。
3. 不能去重的有效支持保留自身有限幾何並一起分析；某個近似配對不合格不拒絕整組。這不容許 near-chain、補正 gap、合成代表或跨真實 owner／visibility／role 等邊界 union。
4. 每份原 style／raw bits／來源及 atom 映射繼續存在。DXF LINE 的顯示 pattern 不另轉成幾何 dash fragments；真正不同原線的 gap 保留，不按線型名稱賦本體／端板／輔助角色，不預取舊 selected 子集。
5. `_make_support_bundle`／tolerant producer、`corner_brace_support_audit`、replay trace 與 active consumers 同步消費「完整集合來源證據＋逐去重組證明」，移除 whole-root `common_styles`／全吸收作為入場或最終 audit 的條件，而不是刪 reason、偽造共同 style 或另外維護一份幾何 truth。沿現有小型私有資料擴充，audit 仍獨立驗完整輸入與所有未去重來源，live token／fingerprint／authority／freshness 不省略。

最小驗收包含 mixed-style exact 重複／反向／部分重疊／相接、合格近似與不合格近似仍可分析的來源、獨立 offset／短線／正 gap、unknown／矛盾 style／visibility、foreign root／token／owner 及反向重排。CB1／F9E 必須保留全部 24 條而非只取原 6 條 selected；Y05 第一層 65 支逐身分及完整 World／Review 對帳，所有未正式來源亦列入 ledger。以上是待實作的驗收，不宣稱目前新入口已通過。

| 現存來源／入口 | 遷移方式與驗收 |
|---|---|
| 普通 INSERT／LINE／polyline | 原 document 展開、raw bits／leaf／coverage → 同一支持核心；保存前後逐項核對 |
| protected／material-only／pending manual | 幾何使用同核心，原 inputs 仍由 manual replay 決定採用；不得單憑保護標籤禁用來源 |
| excluded／restore | 保留可查來源但不 active formal；明確還原後用新 operation／當前關係 |
| top-level 散線／composite | 以原 constituents 與實際 assembly／owner／權限邊界提供完整 aggregate input，保留跨來源 Body／端部／反證；歷史 65／59／8／20／2／2 僅是六組定位索引，須重新對當前輸入 |
| nested／rotation／reflection／scale／resolved style | 由現有展開的實際 WCS／path／style 證據送完整核心，不符合模板不表示格式不支援 |
| 同組 mixed-style／未去重支持 | 依 D2.1 保存完整集合；去重逐組證明，不要求全組 style 吸收；CB1 及 Y05 第一層逐筆核對而非白名單 |
| metadata 不足／clipping／nonfinite／退化 | 區分 producer 接線缺口與真正無效輸入；補可從當前來源證明的欄位，不偽造；真缺項保留來源及具名未解，程式錯誤 abort |
| direct Importer／CLI／既有 helper caller | Importer 自有 operation adapter 從實際 document 與 caller inputs 建立 standalone 證據，不能繞回舊 recognizer；有無上下文不推定可覆蓋不存在／未知的人工決策 |
| saved reader／repair replay | 只解碼及驗唯一來源／原決策；共同工程 predicates／evidence，不呼叫舊 body／near-terminal／axis 算法 |

Apply 的 A 組只補充**確切清單與逐來源 prospective evidence**，不是把本輪 discovery 留到未來重做。若既有 source class 尚不能安全轉接，C gate 不通過；不能留下 fallback 或把原可辨識者批次改 unsupported。

## D3：以現有有限支持路徑收斂工程判定

保留現有 `_build_canonical_geometry`、selected-only measurement、finite cuts、共同 Ownership、admission／G1–G4 與正式關係重驗的責任，移除按 legacy route 選另一組 Body／端部／refinement 的分支。共用 pure helpers 可保留；不能只改函式名，實際仍保留舊參數語意／近端板分支。

接線維持現有 operation 內的兩階段：來源與 provisional Body；目前 Waler／Strut 工程線後作 admission、所需單位選擇／Terminal／Ownership，再正式化。Body／admission／disposition 不混寫；前段停止 Body 的 raw lines 仍供其他 Body source graph 使用；finalizer 不重複執行。

D2.1 產生的去重支持與未去重支持共同進入同一完整列舉／graph；不能只以舊 selected 線、成功去重的子集或實線建立 Body，再把其餘來源留在無 consumer 使用的 sidecar。短支持只沿既有 seed／selected 規則處理，新增重畫不增加 width／排名／Terminal／Ownership 票數；G1–G4、模板完整性與真正歧義政策不變。

Terminal 一律沿 `_canonical_terminal_cuts`／`finite_junctions` 的實際有限接觸規則。50 mm 鄰近來源若仍有診斷用途只能保留為候選，不回填實際 cut，不另複製幾何算法。完整端板輪廓與 Ownership 仍是不同證明；零端板不新增淘汰 body 條件。

`_refine_corner_brace_axis_intersections_legacy`、原 raw Body 另一套 measurement／terminal adapter、generic dedup 的 engineering mutation及 source catalogue 旁路均列入退役檢查。支撐／圍令／斜撐的 recognizer 不在此重做。

## D4：穩定幾何身分、舊資料相容與確認

Physical target 保留真實 root／來源 owner／body role／實際 selected support boundary，但不把 auto-only／protected 標籤、saved-reference 集合、確認存在或 operation token 當幾何差異。**不能只刪 authority 欄位**：source／manual target 的真正隔離與當次 freshness 必須仍在 mapping／adoption proof 查核。

沿用 `corner_brace_replay_trace` 的當次 raw／leaf／atomic coverage、`corner_brace_elevation` 的一對一 producer、`source_elevation_bindings`、`review_design_key` 與原 `MemberElevations`／settings truth。對舊 `BODY-PHYSICAL-V1` 或 legacy body payload，reader 可驗原 inspectable payload 與當前來源的完整唯一對應，不因新 namespace 或雜湊相同直接繼承 authority，不增加 persistent alias／schema。

`reference_template` 保留原 subject／fingerprint、selected reference、明確 Waler／Strut、adopted line／offset／station 的專屬重播契約，不捏造不存在 saved Body。Body-selection 仍需其完整 physical Body mapping。無唯一 mapping 時原 record／數值／status／人工幾何／references 保留並 requires-review，不能改選 automatic。

確認不是 target mapping 的附贈結果。共同核心消除保存造成的工程內容差異後，同版本同 inputs 的完整簽章自然應相符；`review_confirmation` 不新增「Resume 一律確認」例外。舊資料若原完整工程內容真的不同，仍須重新確認；不刪端部／provenance 簽章欄位、不複製舊確認、不正規化掉 40.457 mm gap。

若實際 payload 不足而必須 schema migration，停止受影響步驟提出缺欄位證據；目前不預設要 migration，也不宣稱所有未知歷史檔已驗。Completed Project Open／Save 繼續不自動重辨識 rows。

Planning 檢查既有來源／payload 是否有可追溯的表達及相容路徑，不把尚未實作的完整驗收放在 Apply 前。Replay、清除／明確重新指定、排除／還原、targeting、高程、確認及兩類 Resume 的相容性由 D／E 建立證據，必須在正式切換／退役前通過 Stop Gate B；需要 schema 或新政策仍立即停止相應步驟回報。

本案受影響入口沿用既有 staged core，先證明目前來源／本體身分及可重播人工幾何意圖，依唯一身分解析普通設定，再以當前宿主與有效高程重驗正式關係及人工關係決策，最後建立診斷／Review／確認並原子採用。角撐本體所需的當前有限宿主幾何證據仍須完整，不將「先恢復意圖」誤作人工關係已通過，也不要求歷史 attachment 重現。這是既有責任的交接順序，不新增 restore engine、通用 owner 或全系統重算框架。

D 4.2／E 5.3／5.5 補驗提交後的一致性：同一權威 resolver 對 `member_elevations`、source bindings 與 `world_result.elevation_context` 的有效值及 active／requires-review／missing 結論須一致，正式關係、Review 與確認須來自該次最終 World。比較按唯一 subject 與有效解析語意，不要求 dormant／disabled／runtime records 字面完全相同。先以 focused tests 定位入口差異，有證據才局部收斂準備／派生／採用步驟；不預先指定抽出共同 finalizer 就能解決全部問題。

### D4 補充：必要圍令散線來源續接

2026-12-09 完整生命週期檢查發現：Y05 第一層恢復後，角撐逐欄相同，但兩組原合格散線 Waler 待選來源消失，新增十筆未配對及十筆辨識失敗；現有原產品分流也可重現，不能當成角撐切換的允許差異。使用者已同意在本案處理必要續接，不另立提案。

只修當前來源、既有保存資料與 source-owner／高程上下文的接線，重用現有辨識與驗證 helpers；不依 handle 白名單、幾何接近或缺值等於零猜配。原來未獲正式採用的候選仍未獲採用，原來源競爭／權限錯誤仍阻擋，不因可靠來源可重算就擴張 owner 或吞併其他完整來源。缺項、衝突、多 owner、移組、changed-content、排除及過期證據均須保持原安全界線；若現有 payload 不足以唯一續接而需要 schema，停止回報。

驗收包含最小 focused fixtures 與 Y05 全 World／Review／state／診斷／catalogue／completion 的保存恢復對帳。此接點不改圍令幾何、數值、雙圍令政策、初始化兩區或證據指紋成本；也不修改另一 active change。

後續最小案例證明，原保存資料根本沒有未採用候選的高程／分區，不是單一 owner 欄位漏傳。使用者已確認擴充初次設定的對象：目前 Importer 合格 catalogue 中、來源／軸線可靠且身分唯一的自動 Waler 候選，也沿既有新來源 eligibility 取得普通 0／100 mm 分區；保留真實來源競爭與 blocking，不寫入正式 Waler、連接或 Solver。其他角色的初次對象不擴大。正式與 catalogue 同身分只算一次，catalogue 本身多解、manual／excluded／requires-review、缺高程或非本次新來源不得藉初始化取值。

高程投影只讀該候選自身的普通設定，不從相交／重疊正式構件借值、不覆寫另一既有 owner；沿原 serializer 保存 assignments 與 center_elevations。新版本 fresh→cached／disk 必須逐項對帳。舊檔無候選 assignment／value 時仍依既有缺值處理，不補 0／100、不自動建立分區。此為使用者確認的新來源初次設定範圍修訂，不是移除安全檢查；runtime 初始設定 policy 應失效舊 derived cache，但不增加持久欄位。

## D5：模板是最佳化，不能成為生命週期的另一個算法

保留 T1–T8 的內容／變換、完整清冊、來源唯一重綁、獨立性、誤差及實例 audit。把單純 auto-only 資格與 actual manual adoption 保護分開，來源幾何相同時不能只因存檔變 protected 就換模板／完整計算答案。實際 manual body choice 不同仍屬有效輸入不同，必須由原 replay 保留。

同 operation 的建立者／局部幾何及每 root 的 raw／coverage／owner 各自存在，不跨 operation 保存模板或成功關係。正常資格 miss 沿同一完整核心；已適用組當地失敗不重找／試次名；corrupt／foreign evidence abort。未執行 graph／Ownership 如實記錄，不假造 proved 或零關係。

0.5／12 mm 保留為模板對完整 oracle 的既有**總**驗收界限，不放寬 hard gates，也不是相同有效輸入跨生命週期可漂移的預算。不能全關模板取得一致；需同時證明目前合格重用仍有效、kernel 省略是真實的，且 cached／disk Resume／排除還原的工程答案一致。

既有 runtime policy／tolerances／context guard 更新以拒絕舊 derived cache，仍每 operation 驗 fingerprint、來源／actual references、設定／高程／authority／activity、prepared integrity 及發布前 freshness。這不是雙圍令指紋減重，不增加 cache layer 或無條件信任前次 digest。

## D6：分段遷移、退役與交還效能案（Migration Plan）

1. A 固定目前 dirty snapshot、舊入口清單、所有來源類別與完整 before。歷史資料僅只讀索引；不以舊被排除 Y29_test DXF 替代當前素材。
2. B 拆 source proof／adoption／relation 接點與 consumers，逐項負例，保留真實權限不偽造 safe。C 完成全來源與直接 caller 的統一核心轉接及有限端部／旁路；生產切換前提供 prospective physical 對照。
3. D 4.1–4.3 完成人工／設定／確認接線與 focused tests；再做 E 5.1–5.3 模板／freshness，之後依序做 E 5.4 的 Y1A 完整保存恢復與 E 5.5 的全素材生命週期矩陣。原 D 4.4 移至 E 5.4，不在模板與 cache 尚未收斂時要求完整相容驗收。
4. **Stop Gate A：來源覆蓋與工程正確性**——所有原合法類別可處理，D2.1 的 mixed-style／不能去重正例與真缺項負例通過，producer→audit／trace→Body／端部／catalogue 完整回查全部 raw；CB1 全 24 條及 Y05 第一層 65 支逐筆工程對帳。raw／反證完整、數值不變、無 joined owner、無合法 formal 無理由遺失；未通過不切正式或刪舊入口。
5. **Stop Gate B：保護與生命週期**——Y1A 52 支逐筆、兩類 Resume、manual／pending／excluded、分區／型式／高程、確認、模板／catalogue／candidate points、stale／1 ULP／abort 均通過；不能只驗數量。
6. F 統一正式接線並刪除舊正式 recognizer／rescue／refinement。**Stop Gate C：退役完成**——AST／call graph 與故障注入證明所有正式入口不可達舊算法，舊 reader 不偷偷生成舊幾何，完整 GUI／workflow／boundary／回歸及 implementation verification 通過，才稱 B 完成。

原 lifecycle tests 中只驗「protected → legacy、core calls=0」的內部斷言需隨 B–E 各對應接線同步遷移，F 6.2 最終清查成果；保留或加強原人工／finite geometry／token／atomicity 斷言，不能刪測試、降低工程 assertion。既有 metadata-fault 測試需驗具名缺項或 staged abort 與 live state 保護，不再要求用舊算法「成功」複製原 payload。

Rollback 僅撤本案未發布的變更／丟棄 staged；不 reset dirty worktree、清 saved intent／確認或回寫 DXF／corpus。若需保存格式或新工程政策，停止 review，不能在 Apply 臨時擴張。

**F 6.1 切換決策（2026-12-13）。** 正式 `candidates()` 一律經統一核心，route 只剩 canonical 或具名 unresolved；未知 authority 補 `CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED`，不退回舊算法。direct `convert()` 無 routes 時改由 Importer-owned standalone operation 處理，與 Workflow 同走 `revalidate_elevation_relations`，因此少數 direct 診斷改為統一核心的訊息（逐項列於 apply-log）；late `DXFImportError` 保留原型別。舊 recognizer／legacy refinement／`build_corner_brace_body_hypotheses` 只留作測試 oracle，正式路徑遇無 Body evidence 候選即 `AssertionError`，不再靜默接受。切換後原由舊算法失敗而人工修補的 Y05 來源多數改為自動辨識且編號位移，使用者決定人工優先、以新 ID 套用並提示 `preferred_display_id_changed`（delta spec `dxf-corner-brace-repair-tool`）。取捨：保留 preferred ID 不被占用的安全 guard，代價是 Resume 後需使用者重新確認編號變動的修補。切換暴露兩個既有核心議題另開 change：成對 INSERT 以原軸線構件交點定位，以及 Waler／BIM 歧義時保留具體訊息。

本案通過後只將逐項證據交給現有 Y05 change；本輪不改該案 tasks／狀態。Y05 案必須重跑 A0 原完整測試、核對 A0b、建立同版本新基線，再做其 B–E。過去兩次 255／209 秒或歷史 82／173 秒不能混成新的五次基線。本案另記完整正常成本以揭露 regression，不宣稱指紋加速已完成。

### D6.1：兩案分工與共用還原驗收（2026-12-10 規劃對齊）

本次使用者只核准兩案的 design／tasks 對齊，不改 Proposal／delta specs、工程政策或既有勾選。上段及歷史 checkpoint 的「不修改另一案」是各自 Apply 的範圍限制；不妨礙本次明確核准的四文件規劃對齊，也不授權兩案之後互改程式或進度。

| 責任 | 單一追蹤位置 |
|---|---|
| 角撐共同核心、穩定身分、人工意圖續接及受影響入口的工程／診斷一致性 | 本案 D／E；E 5.5 彙整生命週期差異 |
| 初始兩組、普通設定連續交接、判側／正式權限時序及指紋減重 | `stabilize-dxf-initialization-before-waler-validation` B–E；已完成 A0b／A0c 保留，不重做 |

最新 Beam A0d 三相證據見 [既有報告](../../../tmp/beam_elevation_reassembly_20261209/report.md)：正式構件、設定及關係相同，但 `D8E／DA9`、`106A／1085` 六筆錯誤及兩列 Review 仍有差異。這四條失敗 LINE 不是 D 4.4 的可靠未採用候選；E 5.5 只接手差異追蹤與證據，不將此處當成改診斷粒度或來源排除契約的授權。彙整診斷是否形成另一個可操作來源仍待確認；不得先刪／補六筆訊息、保存失敗分組、補零或豁免 Gate。若需改外部行為，先確認並同步必要 Proposal／Specs，再實作。

**2026-12-10 決定**：使用者確認此差異屬恢復一致性 bug，不是新的診斷粒度或來源排除政策。依本案「相同有效輸入不因生命週期改變結果」的既有契約，cached／disk Resume 須重現 fresh 的六筆 Waler error、兩列來源 Review 及 blocking；由 E 5.5 修正，不需修改 Proposal／Specs。仍不得刪／補訊息、保存失敗分組或補零。

順序是：保留已完成 Beam A0c → 完成本案既有 D／E 與來源覆蓋、處理或明確停止於未決差異 → Gate A／B 通過後正式統一並完成 F → 將同版本證據交回 Y05 案核對 A0／A0b／A0d → 重建五次正常效能基線，再做其 B–E。本案不等待尚未開始的指紋優化；同一診斷阻擋由 E 5.5 追蹤，Y05 A0d 引用，不能兩邊各造還原特例。

E 5.5 與 Y05 A0d 可引用同一版本／素材 manifest 及 fresh／cached／disk 完整快照；F 正式接線後須有產品入口證據，私有 staged 通過不能代替。相同有效 inputs 才要求 parity；cache hit／miss 另核對有效輸入，stale cache 重建。changed-fingerprint recovery 保留原重新匹配／確認流程；Completed Open／Save 只驗不重辨識，不納入共用重辨識入口。兩案共用「排除 W3→修改角撐→還原」的 public fixture 證據，初始化／pair 後續實際變動後仍須重跑，不繼承變更前通過判定或共用完成度。

## 架構對齊（Architecture Alignment）

沿用 `DXFReviewWorkflow → Importer adapter → pure recognition／geometry／models` 方向，Presentation 只顯示 structured 結果，Domain／Algorithms／Solver 不依賴新模組。**局部架構政策有變**：原「protected／未知全部 legacy」改為來源幾何證據、人工採用保護與正式關係分開；原整 root style 吸收改為可靠整組輸入、逐支持組去重。未知仍不授權採用，數值與真正來源／權限邊界不改；不新增 layer、service 或大型 permission manager。

Single source of truth 仍是當前 DXF raw geometry／provenance、Workflow 人工 intents／settings、高程 resolver 及同一份當次工程 evidence。新 adapter 不存另一份可編輯幾何，readers 不重建平行工程 truth。成功發布沿現有 prepared／commit／rollback；失敗不改 live owners／Project／確認。

實作及 gates 通過後更新 Architecture 的 scope／activation／identity、Workflow 的重建／Resume／模板、Domain §4.9 中 canonical／legacy 的辨識政策描述；不得把未成立行為提前寫成長期真相，Solver 文件及數值不改。

## 風險與取捨（Risks / Trade-offs）

- **舊來源覆蓋比 Resume 大** → 對 direct caller、composite、nested／style 建立逐類 gate；保留 raw／owner 邊界，不用統一 unsupported 縮工作。
- **把去重資格當整組辨識資格** → 拒絕繼續要求全組共同 style、刪除 CB1 四條 patterned、只餵舊 selected 線、直接清 reasons 或複製舊算法；依 D2.1 完整來源與局部幾何證明分離，不以缺少全吸收新增 blocker。
- **只換路徑仍改 key／失去可信單位** → physical identity、source-unit proof、audit／tolerant guard、設定 consumers 一起驗，不能只改最上層 if。
- **模板／完整核心有歷史差異預算** → 分別驗模板 oracle 與同輸入生命周期；不關模板、不放寬預算。
- **舊解釋與 finite cut 不同** → prospective 差異逐項對帳；工程 hard rule 或人工安全有新政策才回使用者，普通接線修正不反覆要求產品決策。
- **擴成全系統重設計** → 只限角撐來源／辨識／保護接點與必要 consumers；雙圍令效能、一般分組缺口與全域增量計算留在原範圍外。

## 未決事項與討論入口

使用者已確認 A 與 B 均要，本案不把是否保留正式舊辨識器列為未決產品選項。預設優先沿用既有有限支持／人工重播／無唯一則 requires-review 規則，沒有要求使用者另定數值。

2026-12-09 討論已確認 D2.1：可靠既有來源組完整參與分析，去重逐組證明；已解析 mixed-style／不能去重本身不拒絕整組。這是本案既有來源遷移契約的修訂，不另立 change，也不表示缺口已修好。

尚需證明的是 D2／D2.1 mixed-style、composite／direct caller 的實際完整轉接、D4 歷史 payload 的唯一續接及 D5 模板生命周期一致性；均有明確 tasks／Stop Gates。若超出上述已確認來源政策而必須另改工程政策、保存 schema 或犧牲既有合法結果，停止並提供具體案例再討論，不能自行選擇退化。
