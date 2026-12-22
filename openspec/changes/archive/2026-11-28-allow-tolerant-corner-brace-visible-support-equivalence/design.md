# CornerBrace tolerant finite-support Design

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」、本頁 D1／D2（誤差及直接代表）、D4／D5（差異及分流），以及「Stop Gate」。
- **P1 實作前閱讀**：Stage A 讀 D1–D3；B／C 讀 D3／D4／D6；D 讀 D5；E／F 讀 D7／D8。精確行為以 `specs/` 下四份 delta 的 Requirements 為準。
- **P2 需要時再讀**：[planning-evidence.md](planning-evidence.md) 的完整研究索引及 archived Change 1～3；可先跳過 unrelated Solver、UI 與歷史 benchmark 原始樣本。

## 方案摘要

**最終狀態（2026-11-25）**：本方案已完成Gate 1／Gate 2／Stage F及最終回歸，定稿精確`1e-10 mm`、正式143 canonical／6 legacy。D1–D8技術決策及Stop Gate未改；後文「本輪／候選／adoption 0／尚待授權」保留為當時規劃／研究狀態，現況以[verification-report.md](verification-report.md)與[stage-f-report.md](stage-f-report.md)為準。未sync／archive。

**Gate 2續行（2026-11-24）**：使用者已核准正式接合及Stage E驗證；保留Gate 1歷史敘述。由獨立typed tolerant bundle消費原candidate proof，不將其偽裝為exact ScopeDecision；同一operation重驗原raw／context及direct groups。當次runtime policy guard區分新派生結果，仍無持久欄位。既有端板cut的binary64算術以實際body→cut→carrier ID查有限coverage，不近似搜尋carrier、不改terminal predicate。Stage F與正式docs／sync／archive留待後續授權。

沿既有 Workflow operation owner，在不改原始幾何、來源清冊或持久結構的前提下，建立 private immutable 的「既有 physical representative → direct equivalence witnesses → raw fragments／各自 coverage」。先於隔離研究驗證 geometry 及全部 consumers，再讓整 root 完整 proof 消費此證明；不能只刪 style guard。本輪只完成Stages A–C、Stage D proof及R1候選分類；正式activation另待Gate 2。研究用幾何視圖不具 authority，不能偽造 proved bundle。

## 決策對照

| Decision | 選擇與原因 | 拒絕方案 | Spec／Stage |
| --- | --- | --- | --- |
| D1 | 獨立極小候選值、finite distance 與方向誤差有界 | SOURCE_PRECISION、50 mm seam、四捨五入 | visible R2；core R2；A |
| D2 | 既有完整支持作代表，每個 member 直接驗證，幾何排序 | union-find 近似鏈、平均線、handle／first-match winner | visible R2；core R2／R3；A |
| D3 | 計算支持去重、raw coverage／carrier／catalogue 全部保留 | 只留代表 handle、helper sidecar 當完整 consumer proof | visible R5／R9；core R5；A–C |
| D4 | 原始事實保全、新集合完整重算；16及14筆automatic案例審查 | 舊 raw 集合完全相同、只比較 body 總數、改 golden | visible R9；core R9；B／C |
| D5 | 只吸收有證明的 resolved style 差異，整 root R1 | 全域移除 style guard、局部啟用、預填 143／6 | scope R2／R5／R6；D |
| D6 | 當次 trace 的唯一 target mapping 與原 fingerprint gates | 幾何最近猜配、persistent aliases、降低 protected | visible R9 及主規格 R6；C |
| D7 | composites 只讀，四檔完整 controls | joined owner、leaf canonical、body=0 跳 evidence | scope R5；E |
| D8 | correctness 後獨立 paired benchmark | root 數推秒數、seed reuse 混測／cache 補 KPI | visible R8；F |

## Context

問題與產品範圍見 proposal。現行 main specs／DOMAIN §4.9 明文要求 exact-only；本 change 提議下列狹義例外，沒有回寫現行 truth。

已讀程式的具體限制：

- `corner_brace_visible_support.py::_union_supports` 以原 binary64 的 Fraction 精確直線及有限閉區間建 supports；`_make_support_bundle` 目前先評估整 root scope，不能靠先造 fake bundle 解決 style eligibility。
- `corner_brace_scope.py::_assess_corner_brace_scope` 要求完整 style 欄位，且 pattern 必須為空；即使 dashed pattern 已可靠解析，也會得到 `style_unresolved`。Partition key 包含 effective layer／完整 style／visibility／Z 及 operation owners。故理由名稱不能直接當「原 style 真的未知」的證明。
- `corner_brace_activation.py::_CornerBraceRecognitionOperation` 消費當次 Workflow token／contexts，按整 root 分流，canonical 失敗停止 staged adoption，finally 清空私有資料。其現存 runtime policy guard 仍須區分新派生政策，不新增持久 marker 或 cache。
- `_canonical_finite_ownership` 保存 full terminal carrier 於 `_CanonicalTerminalCut.carrier`，但 body 的 `terminal_plate_evidence` 投影為 cut；`recognition.py` 由 rails／terminal／occluders 建 boundary，`_engineering_line_candidates` 再生工程選項，Importer `_make_source_catalogue` 形成 source alternatives。這些 consumer 不能只驗 body／terminal 數量。
- 既有研究 76 roots 全為 T2，沒有可直接採用的 roots。14 筆支持對應存在，但 terminal／ownership、catalogue roles／source participation 等未完整守恆；新產品方向接受「經證明的重複減少」，不自動將 T2 改成 R1。

## Goals / Non-Goals

Goals：以可測、嚴格有限幾何契約定義代表映射；使每筆計算及來源投影都可稽核；不變動現有 terminal／ownership winner，驗出實際 R1 集合。

Non-Goals：不是 approximate body／junction／ownership 演算法，不擴大 Workflow owner，不新增可編輯 identity framework、產品角色或持久 cache。6 composites 不在本 change 第一階段啟用範圍。

## Decisions

### D1：候選誤差及精確有限幾何判定

優先研究 `ε = 1 × 10⁻¹⁰ mm`；Stage A／B 另比較 `1e-11、5e-11、5e-10、1e-9 mm`。此值尚非 production 常數；不得自行調大或縮小配合結果。門檻屬 DXF recognition policy；數值演算法屬 Implementation Detail，均非 Solver preference 或新增材料 hard constraint。

原 WCS binary64 endpoints 視為其精確值，保留 signed zero bits；幾何位置可把 ±0 視同。設既有較長有限支持為 `r=[a,b]`、較短線為 `s=[p,q]`，非退化向量 `d=b−a`、`e=q−p`，`L²=d·d`。正反方向對稱處理。候選門檻以十進位精確有理值描述；若實作用 binary64 門檻，必須以 certified bounds 證明決策符合規範的 `<=ε`，不能無意放大邊界。

採研究已使用且可精確重算的有限量：每個短線端點到代表**有限線段**的最短距離均 `<=ε`；方向線性漂移 `cross(d,e)² / min(d·d,e·e) <= ε²`（單位 mm²），不引入一般角度／2° track tolerance 代替同線判斷。投影參數 `t=(x−a)·d/L²` 全部保存，端部超出長度可 `<=ε`，等號包含。兩個有限投影區間間 gap 必須 **exact 0**，任何正值拒絕；近似完整覆蓋不是相鄰短線補縫。只有端點接近、交叉或真正獨立平行 offset 不構成等價。

Exact collinear partial overlap／exact adjacent 保留原 exact union；只有近似但非完整覆蓋的 partial overlap 不獲新權限。非有限、退化、unsupported／無法認證輸入不可 canonical。粗篩 bbox 只能拒絕不可能命中者，不能授權合併；邊界需 exact／certified decision。

已知 152 pairs 最大 finite difference `5.891391898586024e-11 mm`，最大端部偏差 `4.5017690975370815e-11 mm`。使用者已明確容許 ε 內端部偏差；新附件條件 11／12 按此既有澄清解讀為「任何正 gap 禁止；未覆蓋尾端不得大於 ε」，不恢復較寬的 gap 容忍。端部偏差原值保留，不成為延長來源 authority 的理由。

純幾何不能自行證明一條極近線在工程上不獨立。全檔 ledger 要列工程用途及 source／scope；若在 ε 內發現無法區分的真獨立工程線，觸發 Stop Gate，不能以距離合格硬判安全。

### D2：直接代表與非傳遞分組

1. 僅在已證明 root／role／usage／elevation owner/status／authority／activity／operation 相同且 visibility／lineage 完整的範圍中評估。先建既有 exact finite union，原 atoms 不變。
2. 候選代表必須是輸入既有 maximal exact continuous support，不能平均、snap、延長、合成新 carrier。採 exact squared-length 由長至短、再按無向 exact endpoint geometry key 的 total order 選擇；相同幾何不按來源分 winner，全部來源是該支持的同等 witnesses。
3. 每個 member 對最終代表重新直接驗證 D1，保存量測及原 finite coverage；不能只驗前一個 member，也不能重派代表後漏驗舊 member。方向反轉及 entity permutation 不改 computational grouping，原 source order 不改。
4. 一個 member 若對多個 retained representatives 合格，以相同 geometry total order 決定計算映射並完整記錄競合；若會抹除獨立工程支持／選項或不能唯一證明安全，整 root 不通過，不用順序消歧工程事實。
5. A、B 各自被**原本已存在**的完整 C 覆蓋，可各自映射 C；這不表示 A、B 直接等價／相接。A、B 的原 gap、offset、junction／coverage 查詢及原來源限制仍存在。不能用 C 的身份替 A 或 B 授權整段，也不能靠 tolerant A→B→C 創造原本不存在的 C。

必須分列 raw pair predicate、direct representative edges／groups、shared representative raw pairs 及 indirect-only pairs；用 epsilon-chain／全部排列及含缺口的 A／B／既有 C fixtures 驗此區別。不得以 connected component 或 union-find 的傳遞閉包實作等價。

### D3：一份計算支持與完整來源雙層契約

計算層每個 physical support 只提供一份 seed／track membership／pair／width-offset 長度權重／raw body／terminal-contour-ownership 支持／工程診斷，不依 linetype 名稱或重畫票數加權。既有各種獨立原始支持保持分開；合法hypotheses以新physical supports完整重新列舉，不維持舊automatic集合。

證據層為 private immutable operation-local witness：physical representative、每個直接 member、原 raw index／segment ID／source handle／entity type／root-leaf-instance path／transform、原 endpoints bits／方向／順序／layer／linetype、authority／activity／elevation references、原 finite interval、對代表投影、偏差與 coverage。真實原 geometry／catalogue 是 source truth；投影不是另一份可編輯 state。只可由同 operation token 使用，成功或失敗均清空。

不是保存 sidecar 就算完成。所有 selected support、graph branch、terminal **full carrier 與 cut**、outside continuation、contour／outline 的 source participation、ownership component／competitor、relationship、工程線／點選項及 diagnostics 都須能沿 witness 回查。兩個 source 共用代表不得使原 gap 消失，短來源不得取得整 carrier 的權限，hidden covered endpoints 仍只有 trace 意義。工程線／點選項以有限 geometry＋source＋roles／valid_for／entity types 比對，不能按 lineN／Pnn ordinal 判等；未被人工引用的automatic選項可隨新集合重算而重組；被引用者須依D6保留原資料或唯一續接，不能按ordinal或geometry猜配。

允許既有正式來源欄位反映核准派生結果，不縮減既有 serializer 來源資料，不加 schema／persistent alias。新 witness／bundle／context 不進 Project／Review／debug serializer；planning／驗收私有 reports 可以保存分析 ledger，不能變成 runtime registry。

### D4：原始事實保全與新automatic集合完整重算

Stage B保留legacy／exact canonical／tolerant canonical三路資料及原scope decisions，涵蓋76 Block roots及原67 canonical。舊automatic bodies及其terminal／contour／ownership／relationship／diagnostics不要求保留，也不要求一對一counterpart。不得為舊候選補window子集合、改25mm、width／midline、ε或golden。

驗收分三層：一、全部原raw fragments／binary64／lineage／transform／direction／coverage及root／role／usage／elevation owner/status／authority／activity／operation事實完整，直接groups合格、獨立supports不誤合併、不橋接任何正gap、不擴張來源authority。二、從新physical supports完整重跑direction seeds、所有maximal RailTrack windows、全部track pairs／raw bodies、terminal full carriers／cuts、contours／outlines、ownership、relationships及diagnostics，不能只跑到formal結果或受舊集合限制。三、新結果自身正確，重排／反向／handle與entity order不影響工程結果，真正多解依新集合保持；unresolved只能由新完整證據解決，winner及工程gates不改。

16個歷史缺counterpart案例（178D×6、18AF×4、18B1×4、19D1×2）逐root驗原始保全、新25mm windows及body完整列舉、support35／36仍分開、完整terminal／ownership／formal／relationship／diagnostics和人工／高程引用安全。14個原案例（18B0×6、1941×6、19D3×2）同樣以新契約重驗；原selected-support及failure reports保留歷史，不改寫成當時通過，不再追尋一對一automatic counterpart。

差異ledger列出舊automatic消失／新增／重組及其支持正規化原因；這不單獨構成產品資料遺失。新diagnostics按新subjects／owner／handles／ordering完整產生，不在出口按code刪訊息。原sources、人工record及持久資料仍受完整保護；若舊候選被引用，依D6而非automatic豁免處理。

### D5：完整 scope proof 與 R1–R4

沿原 producer 先保留所有 style／layer／visibility 解析事實及拒絕理由，再以同 operation 的 direct-equivalence witness 檢查差異是否完全由重複 representation 吸收。已解析的 patterned linetype 可參與幾何一致規則；缺欄位、placeholder／未知／矛盾、invisible／clipping 不可因此變 resolved。不得以 `style_unresolved` 字串直接清 reason；需證明它只是現有空 pattern eligibility guard 而非解析缺口。其他不等價 style／layer partition 仍需完整共同 scope，不能把有一對近線推成整 root 一致。

Proof 必須列原 partitions、哪些差異被何 group 吸收、全部 raw→direct representative、各自 coverage、剩餘 sources 的一致 scope、elevation／authority／activity owners/status、valid operation token、lineage／transform 來源及 R1 驗收結果。除這個狹義例外外原 style／scope guards 保持；不能刪 problematic fragments 或把部分 proved 提升整 root。

| 類別 | 判定 | 正式處理 |
| --- | --- | --- |
| R1 | 所有 style 差異有等價證明；剩餘完整 scope 一致；原始sources／authority保全、新supports全部候選／terminal／ownership／relationship／diagnostics完整重算、人工高程／confirmation／Resume及operation proof通過；不要求舊automatic counterpart | Gate 1僅候選；Gate 2另獲授權才可整root canonical |
| R2 | 部分近似線成立，但仍有其他 scope／representation 差異 | 整 root legacy，列具體原因 |
| R3 | 真正獨立原始有限支持誤合併，或新流程未完整列舉合法候選 | 整 root legacy，列可重現反例 |
| R4 | 來源／authority／operation或人工資料不足 | 整 root legacy，不猜 safe |

R 類是未來政策下的新驗收；不能把舊 T2 自動換成 R1／R3。新增 canonical 數只計實際 R1；`143 canonical／6 fallback` 只是所有 76 都通過時理論上限。原 67 canonical 若受 helper 影響也須完整保全，不能預設 body=0 安全。protected／pending／excluded／unknown 及無 owner/context 的 root 原限制不變，fallback core calls 必須 0。已進 canonical 的 correctness failure 中止整次 staged adoption，不能捕捉後宣稱 legacy 成功。

### D6：人工／高程／Resume 消費

沿主規格 visible R6 的獨立 raw validity／physical target responsibility，驗 legacy→tolerant target 唯一 mapping。近似群組只提供被核實的重畫支持證據，不能單憑 ε 內 geometry 綁人工 target。既有 raw／leaf／authority trace、明確 Waler/Strut relationship、原 payload／數值及 fingerprint 均須驗。

覆蓋 repair／body selection／reference-template 各自路徑、pending/excluded/restore、elevation owner/status/value、confirmation、cached/disk Resume、changed-content recovery 及 failure atomicity。無唯一mapping保留原record、reference、adopted geometry、value、status、owner，標示requires-review並阻止automatic覆蓋及完成；不把protected變auto-only。舊automatic可消失的豁免不適用人工record。不創造 saved body signature 或不存在的 withdraw。新 runtime policy/context 不能採用舊 derived cache；沿既有 guard 隔離 rebuild/replay，不加 persistent marker、不改 source fingerprint。

### D7：composite 邊界與四檔 controls

只讀盤點 65／59／8／20／2／2 constituents 六組的 owners、exact finite-junction CC、proximity links、shared RailTracks、跨來源 body、terminal／ownership、manual／elevation targets。現存研究 G4×2／G5×4：前兩組 whole canonical 保有原 1／2 跨來源 bodies，leaf 拆分會遺失；較大子分區相同 body 數也可能失 contours／source evidence。前四組 constructor 實際使用 intrinsic `parallel_edges_midline`，不能誤稱全部只是 50 mm nearness；該 method 仍不是 CornerBrace 共同 owner proof。六組無既有 saved assembly owner 的當次證據見 E5。

只有發現既有 Workflow 可直接重用的共同 aggregate owner 事實，才能提出**未來** producer 補接建議；本 change 不造 joined owner，不改 grouping，不 leaf canonical、不 partial canonical/legacy。六組保持 legacy，另一次 planning review 未核准前不屬 Apply 啟用範圍。

Controls 為新版 Y29 第一層、Y1A、Y05 第一層、Y05 第三層，Y29_test 正式排除。用固定 hashes／roles／design settings 的完整 World／Review／debug，比較實際 route/core calls、tracks/pairs/bodies、terminal/ownership、formal/relationships、diagnostics、manual/elevation/confirmation、全部 source binary64/provenance。保存原 references，不改 golden／saved corpus，也不以最終 World 反推 pre-refinement contact pool。Core oracle、反事實與正式 route 必須分開標示。

### D8：效能與 seed reuse 分開歸因

Correctness／scope／人工 gates 全過後才做 Stage F。Y05 第三層至少 6 組獨立 paired full-recognition runs，每組使用 fresh processes，以 ABBA／BAAB 交替排程；一組內 A／B 各兩次，組內各自兩次 median 作 before／after，至少 24 個完整 recognition raw samples。保留全部原值、順序、process／environment、設定與 hashes，不刪 outlier。整體 before／after medians 由全部各 12 筆以上 raw samples 計算；至少 4／6 組 after 小於 before，且 median 改善 `>=10 s OR >=10%` 才達門檻。不得將「6 組」壓成不平衡的 6 單筆 runs。

Timer 包含 normalizer／proof/provenance、完整 core 及 downstream／source catalogue／必要人工及高程處理；排除 DXF read、Tk/Canvas、heavy observer、JSON/gzip。觀察 ledger 另跑，不拿 cProfile cumulative 相加當正常 wall time。分 76 Blocks／6 composites 記錄實際 route 與階段成本、tracks/pairs/bodies/contours/ownership comparisons；不能按 root 數或候選減幅推算全檔秒數。

過往 prototype core 約 164–167 秒與歷史約 136 秒／較慢機況 313–338 秒不可直接比；目前安全 adoption 0，核准速度收益仍 0。Seed reuse 暫停且未建立；其 76 legacy roots 模型約 12–17 秒是研究估計，不是實作 benchmark。本 change 不混入該優化。未來若另建獨立 change，比較可處理 roots、實測時間、correctness 風險、面積及 per-root 收益重疊，不能把兩模型相加。Correctness 過而性能門檻未達，停止 review，不加其他 cache／seed reuse 補 KPI。

## Architecture Alignment

沿既有 `dxf_import` pure geometry／recognition → Importer adapter → Workflow ownership；無依賴反轉或新公開介面。

| 單一 truth／責任 | Owner 與預期最小接點 | 對應現有測試 |
| --- | --- | --- |
| 原 raw／leaf／WCS／resolved style | Importer 原 primitives；`corner_brace_visible_support.py` private immutable witnesses，不改原 source table | `test_corner_brace_visible_support_geometry.py`、`test_corner_brace_operation_provenance.py` |
| 同 scope／owners／authority | Workflow contexts＋`corner_brace_scope.py`，不從 geometry 創 owner | `test_corner_brace_normalization_scope.py` |
| physical finite computation | visible support helper＋`corner_brace_recognition.py`，非 winner 政策改寫 | `test_corner_brace_canonical_core.py`、`test_corner_brace_canonical_terminal.py`、ownership comparison |
| 計算→source／catalogue／diagnostics | `recognition.py`、Importer catalogue、現存 diagnostic consumer，以同 witness 避免各自近似 | diagnostic／physical proof／review compatibility tests |
| route／operation lifetime | `corner_brace_activation.py` 沿現存 token/context/staged operation | `test_corner_brace_route_activation.py`、oracle route isolation |
| 人工／高程／交易及持久 boundary | 既有 replay/repair/elevation／Review consumers，必要最小接合，不造第二 truth | review compatibility／elevation transition/restore／stage E state／`test_dxf_module_boundaries.py` |

不預先授權通用大重構或新增 live state。資料只存 operation；source serializer 只使用既有正式欄位，runtime witnesses 不遞迴外流。若無 schema 不能安全完成則停止，不遷移。

## Risks / Trade-offs

- [極近但獨立工程線無法分辨] → 完整正負用途 ledger 與 Stop Gate；152 命中不是充分條件。
- [representative ID 造成假 junction／ownership／target] → 每個 consumer 查原 finite coverage；包括有正 gap 的 indirect pairs、full carrier continuation 及 catalogue roles。
- [只看formal而漏算新反證] → 驗新supports完整windows／pairs／body／terminal／ownership／diagnostics，不以舊集合或總數替代；人工引用另守D6。
- [normalization/provenance 成本吞掉收益] → 只在 correctness 後量 fresh full runs，門檻失敗停止，不承諾速度。
- [舊 spec／新政策矛盾] → delta 完整複製被改 Requirement 及原 scenarios，僅改明列例外；main specs／archives 本輪不改。

## Migration Plan

本輪Gate 1授權更新契約、strict後繼續B／C及D的private proof producer／候選分類。4.3正式activation、Stage E正式adoption controls、Stage F性能與7.1正式docs均未授權；67／82與tolerant正式calls=0必須保持。Gate 1完成後交付14項報告並停止待Gate 2 review，不sync main specs或archive。保留舊Stop Gate及16筆failure evidence原樣作歷史；不能用新契約回寫當時通過。一般helper／fixture／comparison／observer／report／test wiring可最小修正繼續。

## Stop Gate

立即停止並回review：真正獨立原始support被誤合併；任何正gap橋接；原fragment／coverage／authority遺失或擴張；跨root／role／usage／elevation／authority／activity／operation合併；新supports／tracks／pairs／bodies未完整列舉；terminal／ownership被跳過或winner改變；新結果依賴first-match／handle／entity／輸入順序；人工record／高程／confirmation／Resume被刪除、降權或錯接；需要schema／persistent alias／cache；只能改golden或放寬工程gate通過。需要改25mm、terminal、ownership、人工權限或schema政策時亦停止。

不單獨構成Stop Gate：舊automatic候選消失、缺一對一counterpart、width／midline改變、舊automatic terminal／ownership／diagnostics重組或數量改變，前提是原始及人工事實保全、新支持集合完整重算且自身正確。不得藉此補回舊較窄window或忽略新真正多解。Gate 2及後續性能授權仍另立；性能門檻不變，本輪不執行。

