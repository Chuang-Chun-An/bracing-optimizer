# Gate 1：automatic 完整重算契約驗收

## 閱讀導航

- **P0 現在必讀**：本頁「結論」、「五個誤差值」及「Gate 2 建議與限制」。未做正式activation或性能驗收。
- **P1 實作前閱讀**：[design.md](design.md) D3–D6／Stop Gate、visible-support R9、scope R5／R6，以及[tasks.md](tasks.md)未勾選的4.3。
- **P2 需要時再讀**：各節完整ledgers；原[implementation-status.md](implementation-status.md)與16筆failure資料是舊契約下歷史，保持原樣，可先跳過其大型native snapshots。

## 結論

2026-11-24依使用者新契約完成Gate 1：Stage B／C及Stage D private proof producer／候選分類。共 **20／31 tasks** 完成；4.3正式activation、Stage E、Stage F、正式docs／sync／archive保持未執行。

建議候選誤差為 **`1e-10 mm`**，是五個值中涵蓋全部152對的最小值。在本次固定、fresh的Y05資料及真實Workflow contexts下，原76個Block fallback roots分類為 **R1=76、R2=0、R3=0、R4=0**。這是Gate 2候選資格，並未安裝production常數或root allowlist。

正式route仍是 **67 canonical／82 legacy**；實際觀察exact core calls=67、全部fallback core calls=0、**tolerant正式calls=0**。6個composites仍整組legacy。若Gate 2驗收通過且當次事實仍相同，資料集有143／6的候選分流；不是目前正式結果，也不保證saved／manual情境相同。

## 產品契約修訂

Proposal、design D4／D5／D6及Stop Gate、四份delta、tasks Stage B／C／D／E已一致更新：

- 舊automatic body及其衍生terminal／ownership／relationships／diagnostics可消失、合併、重組，不要求一對一counterpart。
- 原始fragments、bits、lineage／transform、direction、有限coverage、scope／authority，以及人工／持久資料完整保護。
- 新physical supports完整重跑既有seeds、25mm maximal windows、全部pairs／bodies、terminal、contours／outlines、ownership、relationships及diagnostics；不補舊較窄window、不改工程gates或winner。
- 人工引用只以當次完整raw／leaf／authority及明確relationship唯一續接；無唯一mapping保留record／reference／adopted geometry／value／status、requires-review，阻止automatic覆蓋及完成。

舊Stop Gate報告與failure evidence沒有改寫成當時已通過。OpenSpec strict validation通過、0 issues；最終原始輸出存於本輪evidence目錄。

## 五個誤差值

全檔812,909個同root pairs的完整幾何掃描，以及原始bits／lineage／scope／工程用途來源保留。另產生117,835筆五值決策rows，區分直接合格、不同代表、不合格scope、整root style未吸收；未依linetype或舊body參與度選winner。

| ε mm | scope合格新matching pairs | 實際直接同代表pairs | direct alias edges／groups | 影響roots | 152命中 | 76 Block roots的R1／R2／R3／R4 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1e-11 | 12,728 | 12,037 | 2,153／1,007 | 76 | 0 | 5／71／0／0 |
| 5e-11 | 18,503 | 18,406 | 3,278／1,337 | 143 | 133 | 65／11／0／0 |
| 1e-10 | 21,767 | 21,755 | 3,559／1,302 | 143 | 152 | 76／0／0／0 |
| 5e-10 | 22,695 | 22,695 | 3,721／1,346 | 143 | 152 | 76／0／0／0 |
| 1e-9 | 22,735 | 22,735 | 3,727／1,348 | 143 | 152 | 76／0／0／0 |

143包含原67 canonical controls。`1e-10`的21,767個合格pairs有12個分屬不同retained representatives，未以傳遞閉包強迫合併。另有5,780個indirect-only shared-representative pairs，其中3,974個原pair有正gap；它們只分別由原本已存在的完整carrier提供計算支持，原A/B gap與各自coverage／authority仍保留，不宣稱A/B直接等價或相接。

本資料集未發現不合契約的獨立原始supports被誤合併。178D的原support35／36仍是不同representatives；約25mm的支持沒有被當作1e-10mm同線。Synthetic tests另涵蓋五值上下／exact等號、reverse、ULP／subnormal正gap、near endpoint、獨立parallel offset、nested WCS、不同owners及non-transitive groups。

完整[pair決策](../../../tmp/corner_brace_tolerant_gate1_20261124/05-complete-pair-decisions.csv)、[pair review](../../../tmp/corner_brace_tolerant_gate1_20261124/05-complete-pair-review.json)、[逐root五值R分類](../../../tmp/corner_brace_tolerant_gate1_20261124/09-76-root-classification.csv)、[35／36證據](../../../tmp/corner_brace_tolerant_gate1_20261124/09-independent-35-36.json)。

## 新流程完整證據

共715個root-valuecases：76 Blocks及原67 canonical，各5個ε。三路native資料保留legacy、exact canonical、tolerant canonical。重用的舊native計算先與本輪實際producer的raw／supports逐項相等；數值core／terminal／ownership程式未改，再重驗完整tracks／pairs、每body terminal cuts、新graph／ownership source participation及order／reverse／ID改寫不變性。沒有把舊T2結論當作通過。

| 76 Blocks的tolerant結果 | 1e-11 | 5e-11 | 1e-10 | 5e-10 | 1e-9 |
| --- | ---: | ---: | ---: | ---: | ---: |
| physical supports | 3,475 | 2,484 | 2,203 | 2,041 | 2,035 |
| RailTracks | 1,245 | 1,245 | 1,241 | 1,218 | 1,218 |
| pairs | 9,866 | 9,866 | 9,776 | 9,313 | 9,313 |
| raw／structured bodies | 518 | 518 | 509 | 494 | 494 |
| terminal cuts | 6,485 | 4,763 | 3,631 | 3,539 | 3,539 |
| contours | 28,576 | 28,576 | 28,576 | 28,576 | 28,576 |
| outlines | 6,240 | 6,240 | 5,832 | 5,718 | 5,718 |
| ownership components | 76 | 76 | 76 | 76 | 76 |

715cases全部驗新完整列舉與consumer source trace。各既有pair acceptance／rejection reason、retained／suppressed／unproved component、terminal full carrier及cut、outside continuation、contour／outline及body-support／competitor來源可查同一private witness。Witness保留原方向的parameters與各自有限query overlap，不把短來源擴張為整carrier authority。

原67 canonical的335個zero-body cases另獨立建立source graphs與檢查unresolved輸出；沒有以formal=0跳過sources。既有ownership規則在沒有raw body時沒有可錨定host，未為此修改winner或發明端板。

[715-case ledger](../../../tmp/corner_brace_tolerant_gate1_20261124/04-audit-ledger.json)、[zero-body source graphs](../../../tmp/corner_brace_tolerant_gate1_20261124/07-zero-body-source-graphs.json)、[六種完整downstream summary](../../../tmp/corner_brace_tolerant_gate1_20261124/06-downstream-summary.json)。逐root資料含完整新diagnostics、候選resolution、relationships及actual external occluders。

## 16個與14個舊automatic案例

下表是`1e-10`的新完整結果，不為原消失subject找一對一counterpart。

| root／案例 | legacy／exact／tolerant raw bodies | 新supports | tracks／pairs | terminal cuts／contours／outlines | ownership components |
| --- | --- | ---: | --- | --- | ---: |
| 178D：原消失6 | 31／31／25 | 29 | 23／253 | 79／376／158 | 1 |
| 18AF：原消失4 | 15／15／11 | 29 | 20／190 | 38／376／58 | 1 |
| 18B1：原消失4 | 9／13／11 | 29 | 20／190 | 39／376／58 | 1 |
| 19D1：原消失2 | 9／13／11 | 30 | 20／190 | 49／376／58 | 1 |
| 18B0：原規劃6 | 21／31／31 | 32 | 22／231 | 132／376／320 | 1 |
| 1941：原規劃6 | 25／25／25 | 30 | 21／210 | 108／376／222 | 1 |
| 19D3：原規劃2 | 9／13／25 | 29 | 23／253 | 78／376／205 | 1 |
| 19D4：競爭證據control | 25／25／25 | 28 | 21／210 | 68／376／222 | 1 |

這些components均依現有規則為unproved，沒有靠刪舊候選強行消歧。原始fragments全部保持；16及14筆簽名清單、對應root新完整body／terminal／ownership／relationship／diagnostics、人工引用檢查及原failure出處見[完整案例review](../../../tmp/corner_brace_tolerant_gate1_20261124/09-16-and-14-case-review.json.gz)。

這份fresh control沒有manual overrides、confirmations或持久高程records引用這30筆subjects；有derived source-elevation bindings提及部分舊automatic subjects（例如178D17筆、18AF5筆），已明列於ledger，沒有將它們宣稱為「完全無引用」。這些是本次fresh辨識自動產生的bindings，不能套用為saved人工record續接授權。Saved／manual／elevation情境另驗保留／review路徑。

## Formal、catalogue及diagnostics

完整隔離downstream的六種版本（exact及5ε）均為60個formal CornerBrace、60 relationships、290 diagnostics；在`1e-10`的全檔structured body evidence為511（76 Blocks509，加composites既有2）。Formal identities及Waler／Strut關係、classification與hard-valid保持；最大formal endpoint差約`2.91038e-11mm`，width差約`1.45519e-11mm`。不以此小差異放寬任何hard gate。

`1e-10`有134則diagnostic文字變化：14則BODY_UNRESOLVED的subject/count重算及120則RELATIONSHIP_UNRESOLVED的physical subject投影。Severity、code、role、handles、member IDs及ordering在此資料集均保持；完整全文before/after已保存。87則BODY及122則RELATIONSHIP unresolved數量仍在，R1不代表工程問題已全部解決。

Source catalogue的511個automatic alternatives有21,803個工程線選項；points依既有流程在formal member具體產生，60個formal合計2,220個lines／1,920個points，逐項驗finite geometry、source handles、entity types、roles／valid_for與body來源。Catalogue使用pre-namespace core signature，formal輸出用physical namespace；以確切producer body bridge核對，沒有把不同label誤作資料遺失或人工alias。

[formal完整差異](../../../tmp/corner_brace_tolerant_gate1_20261124/09-formal-deltas.json.gz)、[diagnostic全文差異](../../../tmp/corner_brace_tolerant_gate1_20261124/09-diagnostic-deltas.json)、[catalogue檢查](../../../tmp/corner_brace_tolerant_gate1_20261124/09-catalogue-diagnostic-summary.json)、[formal point檢查](../../../tmp/corner_brace_tolerant_gate1_20261124/09-formal-point-summary.json)。

## 人工、高程、confirmation、Resume及交易

236個相關regression tests通過、0failures／errors／skips，最後34個focused tests亦通過（其中與前者有重疊）。涵蓋實際saved templates、reference／body selection、explicit relationships、pending／excluded／restore、高程value／status／owner、confirmation、cached／disk Resume、fingerprint及changed-content recovery、原payload與serializer，以及protected trace不得授權canonical。

新增案例直接驗：automatic target消失時保留原manual reference／adopted geometry及高程1375mm原record，requires-review／missing阻止完成；不得automatic套用。另在實際Workflow staged操作內對normalizer、core、terminal、ownership及consumer各注入失敗，原live state不變，owner失效且views清空。沒有加入persistent alias／cache，也未修改人工winner或資料schema。

[regression命令與結果](../../../tmp/corner_brace_tolerant_gate1_20261124/02-regression.json)、[最後focused結果](../../../tmp/corner_brace_tolerant_gate1_20261124/08-final-focused-tests.json)。

## Proof與正式route隔離

新增scope private producer以實際Importer group／raw rows及現有Workflow ReplayOperation owner生候選proof，列原partitions、common resolved styles、每代表的原raw witnesses及完整owners/context。原ScopeDecision、正式bundle與caller不改。745個actual Workflow root-value observations均保持原route；owner結束後proof不能再用。

再用fail-if-called probes驗真正正式呼叫：67個exact core／ownership calls、82個fallback core calls為0，tolerant producer／projection正式calls均為0。Formal World／Review／Debug與固定control完整相等，原67canonical回歸通過。

[actual operation proof](../../../tmp/corner_brace_tolerant_gate1_20261124/03-live-proof-summary.json)、[逐root正式calls](../../../tmp/corner_brace_tolerant_gate1_20261124/07-formal-call-ledger.json)。所有分析timer均含observer／I/O，明確不作性能結果。

## Gate 2 建議與限制

**建議進Gate 2 review。** 本輪沒有新增需使用者決定的核心產品政策問題。下一階段需另獲授權接入typed witnesses／bundle與runtime policy/context guard，驗當次R1整root路由、protected／pending／excluded／unknown整root fallback、所有人工與serializer邊界及實際mixed-routecontrols；不能直接重用報告中已失效的operation proof。

本輪未activation、未改67／82、未跑Stage F performance、未更新正式docs／sync main specs／archive。沒有速度收益結論；seed reuse維持暫停。完成Gate 1後在此停止等待Gate 2 review。

最終[Gate 1 summary](../../../tmp/corner_brace_tolerant_gate1_20261124/09-gate1-summary.json)、完整性與strict原始結果見本輪evidence目錄的`10-final-integrity.json`及`10-strict-validation.json`。
