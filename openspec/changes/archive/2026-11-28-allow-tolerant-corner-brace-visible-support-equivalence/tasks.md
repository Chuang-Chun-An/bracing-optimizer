# 極小誤差有限支持等價 Tasks

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要／In Scope／Out of Scope」、[design.md](design.md) D1／D2／D5 及 Stop Gate；本頁各 Stage 的出口條件。
- **P1 實作前閱讀**：依下表讀對應 Decisions／Requirements，再開始該組 tasks。Checkbox 記錄獲 Apply 授權後已完整完成的工作；未完成驗收不得勾選。
- **P2 需要時再讀**：[planning-evidence.md](planning-evidence.md) E1–E8；歷史 raw tables 與 archived Change 1～3 的完整報告可先跳過，不能改寫它們。

## Apply 狀態（2026-11-24）

**最終完成（2026-11-25）**：31／31，Stages A–F及最終review完成。24筆正常fresh-process樣本median由144.158833降至131.612109秒，改善12.546724秒（8.7034%），6／6組較快；344項最終回歸與strict通過。原82 fallback採用76個Block roots，實際143 canonical／6 legacy。已完成最小DOMAIN／ARCHITECTURE／WORKFLOW更新；delta僅更新完成閱讀導航、Requirements不變。詳見[Stage F report](stage-f-report.md)及[最終驗證](verification-report.md)。下列26／31等保留為各Gate歷史進度；未sync／archive、未建立seed reuse change。

Stage F續行：使用者最新「請繼續」授權效能驗收；6.1 runner完成，4項timer／ABBA／threshold檢查通過，獨立A／B實際回放完整輸出核對成功（67／82 → 143／6）。目前26／31；正式24筆樣本尚待完成，不預填性能通過。若Stage F達標，再進行7.1–7.3；未達則依R8停止review。未授權sync／archive。

Gate 2已完成4.3、5.1–5.4，累計25／31。使用者在Gate 1交付後回覆「好，請繼續」並再次要求「請繼續」，授權正式接合及Stage E完整驗證。Y05第三層實測143 canonical／6 legacy，原82 fallback採用76個Block roots；四檔controls、人工／來源／診斷及回歸已驗，詳見[gate2-report.md](gate2-report.md)。下列Gate 1限制保留作歷史；本次不包含Stage F效能、正式docs、sync或archive。

Gate 1已完成20／31：1.1–1.5、2.1–2.7、3.1–3.5、4.1／4.2／4.4。原16筆無一對一automatic counterpart已依新契約重驗；舊[implementation-status.md](implementation-status.md)及failure evidence保留歷史。建議1e-10mm；固定fresh Y05的76 Blocks為R1候選。正式67／82、tolerant正式calls=0保持。4.3 activation、Stage E／F及7.1正式docs未執行；詳見[gate1-report.md](gate1-report.md)，停止等待Gate 2 review。

## 實作前閱讀

| Task group | 必讀決策與行為契約 | 主要接點／最接近測試 |
| --- | --- | --- |
| 1 Stage A | proposal 範圍；design D1–D3；visible R2／R5、core R2／R5 | visible_support pure helper；visible_support_geometry／canonical_core |
| 2 Stage B | design D3–D5；visible R8／R9、core R9 | recognition/core 隔離 harness；canonical_terminal／ownership_comparison／physical_proof |
| 3 Stage C | design D3／D6；visible R9 及 main visible R6 | replay_trace／repair／elevation／Review consumers；review_compatibility／elevation／stage_E_state |
| 4 Stage D | design D5；scope R2／R5／R6、core R1／R9 | scope／activation／Importer；normalization_scope／route_activation／oracle_route_isolation |
| 5 Stage E | design D4／D7；visible R9、scope R5／R6、occluded 完整列舉 Requirement | 四檔完整 Workflow controls、diagnostic comparison、source/owner ledgers |
| 6 Stage F | design D8；visible R8 | 獨立 fresh-process full-recognition runner |
| 7 收尾驗證 | proposal Impact、全部 delta／design Stop Gate | focused regression／DXF boundary／OpenSpec verification |

本輪已獲Gate 1 Apply授權：A→B→C→D proof／候選分類依序通過；4.3正式activation、Stage E／F及正式docs須Gate 2及後續授權。Gate 1完成停止待review，不因tasks存在而越界。一般 fixture／helper／comparison／observer／report／benchmark 問題可在 scope 內最小修正；需改產品邊界則停止 review。

## 1. Stage A：誤差與等價群組契約（不接正式 route）

- [x] 1.1 在 `corner_brace_visible_support.py` 的 private pure 邊界實作直接有限幾何 predicate，保留 exact union，定義候選 ε／certified 比較；驗 finite distance、方向漂移、尾端 `<=ε`、任意正 gap 拒絕及不使用 SOURCE_PRECISION／50mm，對應 visible R2、core R2。
- [x] 1.2 建立既有完整支持的 deterministic representative／direct witnesses；按 exact squared length／無向 geometry total order，所有 member 直接對最終代表重驗；以 A-B-C 非傳遞、multi-representative、reverse／全部 permutations fixtures 驗 geometry 分組不受 handle／entity order／linetype 影響，對應 D2／visible R2。
- [x] 1.3 建 private immutable 原來源／coverage mapping，保存 handles／IDs／entity type／Block path／transform／bits／方向／順序／layer／linetype／scope references；驗原 raw bytes/fields 完整且短來源不取得代表全長權限，對應 visible R5、core R5。
- [x] 1.4 在相鄰 geometry tests 增加完整正負矩陣：小於／等於／大於五候選 ε，exact/reverse duplicate、partial overlap、exact adjacent、任意正 gap（含1 ULP／subnormal）、只近端點非共線、真平行 offset、超ε未覆蓋尾端、不同 root／role／usage／elevation／authority／activity／operation、signed zero／1 ULP、nested rotation/reflection/scale WCS；以精確判定 oracle 驗，不寫 DXF，對應 D1／visible R2。
- [x] 1.5 補 A、B 分離但各自被既有 C 覆蓋的 consumer-boundary fixture，驗 direct pair／shared representative／indirect-only 區別及原 gap／finite authority／junction 不失；pure helper focused tests 與 byte provenance 檢查全過才通過 Stage A，對應 D2／D3。

## 2. Stage B：76 roots 及全檔隔離反事實（scope decision 保持原狀）

- [x] 2.1 固定四檔 input hashes／roles／design settings 與現行正式 World／Review／debug references，保存 Y05 149 roots／67 canonical／82 legacy、60 formal／60 relationships／442 raw／277 structured／290 diagnostics／1411 tracks 及 178D／18AF／19D4 的31／15／25證據；核對 actual pre-refinement inputs，不能由 final World 猜 contact pool，對應 D4／D7。
- [x] 2.2 在隔離 harness 全檔比較 `1e-11、5e-11、1e-10、5e-10、1e-9 mm`，逐值輸出全部 matching pairs／raw coverage、direct representative edges/groups、indirect-only pairs、roots／roles／工程用途及每筆採用／拒絕原因；審查152已知與全部額外支持，不能只測76或只報152命中，對應 visible R8。
- [x] 2.3 對每候選 ε 執行76 Block roots及原67 canonical受影響roots的 legacy／exact canonical／tolerant canonical 三路完整 core＋downstream比較；保存 supports／tracks／pairs／raw及structured bodies／retained-suppressed／terminal-carrier-cut／contours-outlines／ownership／formal／relationships／unresolved／diagnostics全文-owner-handles-order／catalogue／provenance。驗正式scope decisions／route不變且沒有 fake proof，對應 core R9、D3／D4。
- [x] 2.4 逐root審查18B0×6、1941×6、19D3×2的14筆原automatic案例，列舊selected supports／aliases及消失或重組，驗原sources完整、新supports完整windows／pairs／bodies／terminal／ownership／relationships／diagnostics、自身正確及人工安全；不要求一對一counterpart，不補舊候選，對應D4及visible R9。
- [x] 2.5 逐root審查178D×6、18AF×4、18B1×4、19D1×2的16筆舊automatic消失案例，另涵蓋19D4及formal／unresolved-only／formal=0 roots；驗獨立supports分開、新25mm windows及全部body／terminal／ownership／反證完整重算、formal／relationship／diagnostics一致及人工高程引用安全，不把舊automatic消失列產品資料遺失，對應D4／visible R9。
- [x] 2.6 為原始supports及新terminal full carrier／cut／outside continuation、contour-source participation、ownership及新工程線點建立geometry＋source＋roles／valid_for／entity-type ledger；以private consumer projections及focused tests驗每個新subject可回查原finite coverage，不要求未引用舊automatic選項保留，不按ordinal／geometry猜人工target，對應D3／core R5／visible R9。
- [x] 2.7 按所有工程差異建立76 roots的R1～R4草案及各候選 ε 誤合併負例／缺項；此時R1仍待Stage C人工高程及Stage D當次proof確認，不啟用route；任何候選誤合併真工程線停止數值定稿，不自行調值，對應 D1／D5、visible R8／R9。

## 3. Stage C：人工、來源與交易安全

- [x] 3.1 在既有physical target／replay consumers驗同operation direct witnesses：人工引用僅以完整raw／leaf／authority、body角色及明確relationship唯一續接；無mapping保留原record／reference／adopted geometry／value／status並requires-review、阻止automatic覆蓋及完成，不用nearest／ordinal／first-match／geometry猜配，對應D6及visible R9。
- [x] 3.2 以相鄰review fixtures驗 repair／body selection／reference-template、明確relationship targeting、清除／重新指定、pending／excluded／restore及同label不同subject；驗原payload／數值／owner/status保留、不發明saved body或withdraw，不把trace-only protected變canonical，對應 D6。
- [x] 3.3 以elevation transition/restore tests驗原人工高程、owner/status／value、confirmation及無當次trace的歷史record；mapping缺失／多解保持原資料及requires-review，不以相同數值／None代替owner，對應 D6、visible R9。
- [x] 3.4 驗 cached及disk Resume、runtime policy/context guards、DXF fingerprint／changed-content recovery，stale cache隔離rebuild/replay；保留原人工及高程、不建persistent alias/cache，對應 D6、scope R6。
- [x] 3.5 在normalizer／core／terminal／ownership／consumer／staged rebuild注入失敗，驗原live Review／Project atomicity、operation token失效與finally清空，canonical correctness failure不能轉成功fallback；驗Project／Review／debug serializer欄位版本及原正式來源資料不縮減、無private witness外流，對應 D3／D6、scope R6。

## 4. Stage D：Gate 1完整proof與候選分類；activation另待Gate 2

- [x] 4.1 在 `corner_brace_scope.py`／Importer既有producer補狹義style吸收proof：列原partitions、已吸收差異、每raw direct代表／coverage、剩餘scope一致性及完整owner/context；區分可靠非空pattern與真正style未知，不全域清guard、不按名稱特判，以normalization_scope tests驗，對應 D5、scope R2／R5。
- [x] 4.2 完成76 roots的Gate 1 R1～R4候選分類，R1須scope／原始sources／authority／新完整重算／人工高程confirmationResume／operation全部通過；R2其他scope差異、R3獨立原始support誤合併或新合法候選漏列、R4來源authorityoperation人工不足。R1不要求舊automatic counterpart且不授權activation；無root allowlist／partial route，六composites仍legacy。
- [x] 4.3 【Gate 2已獲續行授權】將tolerant bundle／consumer witnesses接既有activation operation，驗整root proved active auto-only、fallback core calls=0、token／source不符拒絕、correctness failure停止，不持久化guard；完整驗證後才勾選。
- [x] 4.4 【Gate 1】跑private proof／operation provenance、route activation及oracle isolation focused tests，保存原67 canonical回歸及正式67／82不變、tolerant正式calls=0 ledger；驗R1只是候選proof，未知／protected／pending／excluded拒絕、fallback不受影響，不以body=0跳過新證據。

## 5. Stage E：六composites只讀盤點與四檔正式驗收

- [x] 5.1 只讀盤點六組aggregate及constituent identities／owners、handles/leaf/Block paths、role/usage/layer/style、elevation/authority/activity、exact finite supports、proximity／finite-junction CC、shared tracks／跨來源bodies、terminal/ownership links、manual/elevation targets及共同owner事實；核對constructor intrinsic事實不只50mm nearness，保存完整表及缺項。只有現存Workflow共同owner可提未來補接建議；六組仍legacy，無joined owner／grouping／leaf／partial實作，對應 D7、scope R5。
- [x] 5.2 跑新版Y29第一層、Y1A、Y05第一層、Y05第三層完整同輸入controls，Y29_test正式排除；逐檔保存actual canonical/fallback、core calls、tracks/pairs/raw/structured bodies、terminal/ownership、formal/relationships、diagnostics、manual/elevation/confirmation、World/Review/debug與source binary64/provenance，對應 D7、visible R9。
- [x] 5.3 【Gate 2已獲續行授權】依新supports完整重算及原始／人工資料保全審核正式與diagnostic差異、owner／handles／ordering／target；不要求舊automatic counterpart，fallback與其他roles依原branch契約，原references／golden／saved corpus／DXF hashes不改。
- [x] 5.4 【Gate 2已獲續行授權】跑adoption後focused consumers／DXF boundary及regression，交付R分類／實際route與新subjects差異；Gate 1已驗proof不等於正式activation完成，performance仍須後續獨立授權。

## 6. Stage F：correctness後獨立效能驗收

- [x] 6.1 建最小fresh-process paired runner，固定input／roles／design settings、ABBA／BAAB順序及環境；timer含完整recognition／proof／provenance／downstream，排除DXF read、Tk/Canvas、observer、JSON/gzip，以小型計時邊界檢查驗runner本身，對應 D8、visible R8。
- [x] 6.2 跑Y05第三層至少6組ABBA／BAAB（每組A/B各兩次、至少24筆raw full-recognition），全保留不刪outlier；保存每組及總體before/after medians、delta秒數／比例及actual routes，按76 Blocks／6 composites揭露core/downstream、tracks/pairs/bodies/contours/ownership comparisons及全檔時間，不以root數推估，對應 D8。
- [x] 6.3 驗median改善>=10秒或>=10%且至少4/6組after較快、fallback比例未增加；與seed reuse分開列可處理roots／研究估計或實測／風險／面積／獨立性及per-root收益重疊，不混測或相加模型。未達門檻停止review，不加seed reuse／cache補KPI，對應 D8、visible R8。

## 7. 最終驗證與review交付

- [x] 7.1 在implementation及驗收確實改變long-term truth後，最小更新DOMAIN §4.9及必要ARCHITECTURE／WORKFLOW段落，描述已驗證誤差／proof／consumer邊界，不改Solver，不回寫已封存Change 1～3；以實際diff及spec一致性驗，對應proposal Impact。（本輪planning不執行。）
- [x] 7.2 完成相關最終regression與DXF boundaries，依全部delta逐Requirement／Scenario進行OpenSpec implementation verification及strict validation，保存完整命令／結果／skip限制；驗無未解correctness／人工／scope／performance gate，所有範圍外檔案及DXF/golden/saved corpus守恆。
- [x] 7.3 交付最終逐root／body／target／diagnostic對應、正式結果與效能raw samples、known limitations／Stop Gate review；只在工作實際完成才勾選，停止等待後續review，不自動sync main specs或archive，對應本change授權邊界。
