## 閱讀導航

- **P0 現在必讀**：結論、五檔結果及環境限制；本change未啟用正式canonical recognition。
- **P1 Review前閱讀**：implementation-verification、spec R8/R9與tasks 6–7；核心細節按B/C/D讀design。
- **P2 需要時再讀**：新boundary acceptance evidence及先前逐pair／149-root proof／原失敗logs。

## Implementation verification

| Dimension | 結果 |
|---|---|
| Completeness | 26／26 tasks完成；9 requirements／31 scenarios逐項核對 |
| Correctness | B/C/D既有證據hash不變；22 boundary pass；474 remaining regression無failure/error；五檔full payload exact；runtime core calls0 |
| Coherence | 原scope／D2／D3／terminal／ownership政策不改；正式legacy未接線；boundary只修source classification |

**PASS，含明列的Tk環境限制；停止等待review，不自動archive。**

## CRITICAL／WARNING

- CRITICAL：無新的產品correctness／scope／manual authority／schema blocking。舊15A5 namespace及repository boundary stop均已按各自授權解除，原logs不改。
- WARNING：6筆Tk skip records（含一個class setup）因init.tcl缺失；GUI實機行為未在此環境重驗。詳細method/class與reason見implementation-report及本輪remaining-regression.json；headless Workflow／Resume／persistence以及全部五檔已通過。

## 9 requirements／31 scenarios

| Requirement／scenario數 | Implementation／核對位置 | 驗證證據 |
|---|---|---|
| R1（3）：完整proof、失配／保護、lifetime | support `_make_support_bundle`、recognition私有group入口；CoreScopeAndLegacy／ExactSupport tests | 完整proof及protected/pending/excluded/unknown拒絕、不作partial bundle、immutable／釋放；先前focused與本輪prod hash不變 |
| R2（4）：union、gap、near-collinear、order/zero | `_exact_interval/_union_supports` | Duplicate/reverse/covered/overlap/adjacent、任意正gap、exact line、signed-zero raw bits與metamorphic tests |
| R3（3）：8×75、100／graph split、windows | 私有exact ranking／continuous-seed builder | 10,071逐pair ledger、600對8×75、100包含等號／2°／25mm／0-20-40 windows；390 prior校正無擴張 |
| R4（5）：short selected、290、finite weights、frame隔離、工程邊界 | selected-only `_BodyMeasurement`與private view | 1,702 frames／442＋72逐筆；width/offset/midline與理由、initial projection回灌負例、250/600／50%／3／600 boundaries |
| R5（3）：interval authority、Block/方向、trace-only covered endpoints | RawFragment／CoverageAtom／bundle與finite pieces | 11,533原fragments完整可逆、短fragment不擴carrier authority、Nested Block／reflection／方向bits；raw atoms不升graph splits |
| R6（3）：T、long carrier、有限證明不足 | `_canonical_terminal_cuts`及既有finite graph | 8 finite-focused與149完整terminal/contacts/outline/outside-continuation proofs；零plate不新增body gate |
| R7（4）：disjoint、true shared、完整反證、multi-host | `_partition_selected_supports/_canonical_finite_ownership`呼叫原resolver | 真／假shared support tests、149 full proofs、966,635 references；178D/18AF/19D4保留31/15/25 unproved bodies、0 selected |
| R8（3）：legacy-only、state/Resume、core隔離 | 私有入口無正式caller；Importer/Workflow未改 | 五檔六spies全0且故障guard不觸發；full payload／Review/debug serializer exact；repair/exclusion/elevation/confirmation/Resume/Project persistence regression通過；GUI限制明列 |
| R9（3）：逐pair、oracle/scope分開、超界stop | B→C→D分段evidence；原failure保存 | 10,071 pairs及442＋72理由；actual67 proved/82 fallback；149 core oracle不升級權限；新traversal保留原probes並維持formal coverage |

未把31 scenarios描述為31個本輪新tests；矩陣對應完整既有核心evidence、本輪remaining suites與五檔實際驗收。Portable JSON／helper不依賴本機tmp/pickle；tmp裡一次性investigation工具不成產品source。

## Boundary／source coverage核對

目的仍是internal code只import owner modules。原assertion及API publisher例外不改；原test誤掃immutable evidence的角色衝突已由source entry traversal處理。沒有root/file/date/hash allowlist或忽略特定import；new/untracked正式source與managed alias仍被檢查。

474 formal Python全保留，其他118 non-artifact Python亦保留；同一tree原／新算法差集2,007只在repo頂層tmp。9個real-filesystem controls＋原13 boundary tests通過，包括managed→tmp/external symlink/junction、file alias、cycle及relative/nested/tmp-like paths。三份probe SHA與整個舊proof/census manifest不變。此為test traversal修正，非production architecture/import政策例外。

## 正式exact equivalence／scope／serialization

五檔complete typed payload相等，不只hash/count：所有幾何、source handles/catalogue、每root候選與ownership、relationships、ambiguity／unresolved、messages全文/owner/順序、elevation、confirmations、Review derived state及serializer/debug。Y05第三層149 roots／60 CornerBrace／277 body evidence／60 relationships／454 diagnostics，actual67 proved／82 fallback；正式canonical runtime calls=0。

Project/Review保存、Resume、manual/pending/excluded/restore與elevation由既有suites及full payload比對驗證。沒有新增persistent fields、cache、alias、policy marker、public API或feature flag，原models／serializers的source hash亦不變。

## 結果與交付

新strict-validation.json記錄指定strict command exit0；implementation-verification.json記錄此完整核對與6個環境warnings。final-scope-review.json列最終允許diff與全部受保護來源/evidence hash。前輪部分verification／停止log保留作歷史證據，由本報告取代目前狀態。

本change僅交付未接線B–D core；正式activation、人工identity整合、diagnostic producer與任何效能承諾仍不在本change。沒有archive或建立／Apply Change 3。
