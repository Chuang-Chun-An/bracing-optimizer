# Planning evidence index

## 閱讀導航

- **P0 現在必讀**：E1「授權與基線」、E2「pair 統計口徑」、E3「14 筆研究對應」；這些是研究前提，沒有實作通過宣告。
- **P1 實作前閱讀**：E4–E7 的 consumer／scope 缺口及對應 tasks；[design.md](design.md) D1–D8、四份 delta specs。
- **P2 需要時再讀**：[evidence/source-index.json](evidence/source-index.json) 的完整路徑／SHA256、研究 raw artifacts；可先跳過大型 pickle／CSV 及歷史 timing。索引保留的 tmp 來源不成為產品依賴。

## E1：授權、固定基線與證據等級

2026-11-24 使用者明確授權建立本 planning change，交付 proposal／design／delta specs／tasks／evidence／consistency review／strict validation 後停止；不 Apply、不 archive、不改 production／tests／main specs／DXF／golden／saved corpus／已封存 Change 1～3。使用者已核准極小誤差內完整重合線可以只提供一份工程支持；`1e-10 mm` 仍是待實作全檔驗證的候選。

先前澄清原文：「容許候選誤差內的端部偏差；不同線段間的任何正 gap 仍禁止」。[原澄清記錄](../../../tmp/y05_tiny_overlap_20261123/00-policy-clarification.json) 已列 source-index。新附件的 gap／尾端文字依此解讀，詳 design D1；不能允許小於 ε 的 gap。

固定正式 Y05 第三層基線：149 roots、67 canonical／82 legacy（76 Blocks＋6 composites）、60 formal CornerBrace、60 relationships、442 raw body hypotheses、277 structured evidence、290 diagnostics、1,411 RailTracks；178D／18AF／19D4 的 raw competing bodies 31／15／25。這些不是 tolerant after expected。Change 3 的人工／高程／pending／excluded／confirmation／Resume／failure atomicity完成證據仍有效作舊行為 reference；本 change 須重驗新政策 consumers，不能承襲為已通過。

證據入口：[既有完整調查報告](../../../tmp/y05_tiny_overlap_20261123/report.md)、[封存整合 change proposal](../archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility/proposal.md)、[固定官方 inputs](../../../tmp/corner_brace_change3_restore_acceptance_20261121/official-inputs.json)。目前已有研究副本：[research-summary.json](evidence/research-summary.json)、[原82 roots完整表](evidence/30-all-82-fallback-roots.csv)。它們保留研究結論，不是本次 R1 分流核准。

| 證據等級 | 能說明什麼 | 不能據此宣稱 |
| --- | --- | --- |
| 既有正式 mixed route reference | 當前實際工程結果／route／原始來源 | 未啟用 tolerant 的 after 結果 |
| 原始隔離 exact／tolerant counterfactual | 幾何／consumer 差異與缺口 | 新 authority、正式 canonical 資格、人工安全 |
| 本輪 planning／索引衍生統計 | 已讀證據、計畫／驗收界線、一致性 | implementation tests／correctness／效能通過 |

## E2：pair／representative 統計與五值待驗證範圍

以下是既有 `1e-10／1e-9／1e-8` 研究資料，沒有本輪重跑 whole recognition。候選 `1e-11／5e-11／5e-10` 尚無本 change 五值完整 consumer 驗收，列入 Tasks 2.2–2.3，不補造數字。

| 統計口徑 | 1e-10 mm | 1e-9 mm | 1e-8 mm（舊研究參照） |
| --- | ---: | ---: | ---: |
| 符合幾何及必需 scope 的潛在 raw pairs | 21,767 | 22,735 | 22,735 |
| 上述 pairs 實際映射同一代表 | 21,755 | 22,735 | 22,735 |
| 潛在但未被所選直接代表分組採用 | 12 | 0 | 0 |
| 已知152近似虛實 pairs實際命中 | 152 | 152 | 152 |
| 除已知152外的潛在 pairs | 21,615 | 22,583 | 22,583 |
| 除已知152外、實際共用代表的直接合格 pairs | 21,603 | 22,583 | 22,583 |
| Direct exact-support→representative alias edges | 3,559 | 3,727 | 3,727 |
| 至少一 alias 的直接 representative groups | 1,302 | 1,348 | 1,348 |
| 全部新增 shared-representative raw pairs | 27,535 | 28,531 | 28,531 |
| Indirect-only raw pairs，經既有完整 carrier | 5,780 | 5,796 | 5,796 |
| Indirect pairs 中原有正投影 gap | 3,974 | 3,986 | 3,986 |
| 有 alias 的 roots | 143 | 143 | 143 |

Groups 定義為 direct-edge CSV 中唯一 `(root, retained_base_index)`、且至少一個 member 的代表；不是所有單成員支持，也不是 raw pair 數。計算來源：[direct edges](../../../tmp/y05_tiny_overlap_20261123/17-direct-support-alias-edges.csv)、[原分組 counts](../../../tmp/y05_tiny_overlap_20261123/17-root-alias-counts.csv)、[shared representative summary](../../../tmp/y05_tiny_overlap_20261123/34-shared-representative-summary.json)。

**附件的「21,767 matching pairs 中額外21,755對」須更正口徑**：21,755 是實際映射同代表的合格 raw pairs，並非扣除152後的額外數。1e-10 比1e-9少968個**潛在合格 pairs**；實際同代表直接合格 pairs差980，全部新增shared-representative pairs差996。不能混算為同一集合。

143 受影響 roots 包括76原fallback Blocks與67原canonical，不代表新增143 canonical。152近線最大有限差異 `5.891391898586024e-11 mm`、最大端部偏差 `4.5017690975370815e-11 mm`；1e-10是三個已研究值中最小，尚未完成新五值驗收的最小性及全檔工程負例證明。

Indirect pairs中的正 gap 不是允許跨 gap 合併：A/B各自被原本完整C覆蓋，不表示A/B直接等價或連通；必須保留它們原coverage及gap。這是未來consumer特別要驗的部分，不能用shared representative ID取代finite junction／authority。沒有宣稱全檔零誤合併。

完整逐 pair／root／用途表：[33-full-pairs-with-engineering-use.csv](../../../tmp/y05_tiny_overlap_20261123/33-full-pairs-with-engineering-use.csv)；它含23,567個最大候選下幾何可能pairs及scope拒絕者，不等於21,767合格pairs。配合 [indirect pairs](../../../tmp/y05_tiny_overlap_20261123/34-indirect-shared-representative-pairs.csv) 使用。舊 certified scan涵蓋812,909個within-root pairs，39,790對exact rational重算；105個synthetic boundaries通過只證明舊研究helper，不是新production helper／scope／consumer已通過。

## E3：14筆既知候選差異與保留對應

[完整研究細節副本](evidence/fourteen-existing-research-details.json) 保存1e-10的14筆 old body、selected supports、direct aliases、retained body、width/midline、terminal cuts、ownership components及diagnostics；[三個舊候選值的42筆CSV](evidence/30-fourteen-correspondences.csv) 保存完整signatures及flags。原始trace、raw endpoint bits、handles／lineage可沿 [source-index](evidence/source-index.json) 追回。這是既有研究證據；Apply還須補完整relationship／target／raw authority及consumer對應。

下表signature省略`CORE-BODY:`並縮至12字；完整身份以CSV／JSON為準。**14筆全部尚未核准消失**。其中7筆在此新normalizer下signature已原樣保留、selected_alias_support_count=0，不能硬說這7筆仍須刪或它們本身有alias來源。原「14消失」來自更早style拆分試驗；必須用新流程逐筆重新驗證。

| # | root | old subject | retained subject | selected aliases | terminal exact | accepted |
| --- | --- | --- | --- | ---: | --- | --- |
| 1 | 18B0 | `1AC81C6F90CF` | `4295839F1263` | 2 | False | False |
| 2 | 18B0 | `AB05735D5E3E` | `AB05735D5E3E` | 0 | False | False |
| 3 | 18B0 | `C6DB75BB91D9` | `C6DB75BB91D9` | 0 | True | False |
| 4 | 18B0 | `C703340B0649` | `C703340B0649` | 0 | True | False |
| 5 | 18B0 | `D9DF8E1CACC0` | `66861107F846` | 2 | False | False |
| 6 | 18B0 | `F641E09A5FC4` | `F641E09A5FC4` | 0 | True | False |
| 7 | 1941 | `03941E062605` | `03941E062605` | 0 | True | False |
| 8 | 1941 | `1281DE0BAC91` | `206AA4F7288A` | 3 | False | False |
| 9 | 1941 | `6C3647D6F189` | `63DBF2D14C31` | 1 | True | False |
| 10 | 1941 | `71B542DA396F` | `71B542DA396F` | 0 | False | False |
| 11 | 1941 | `8863B0699803` | `8C8B00DB8DC0` | 3 | False | False |
| 12 | 1941 | `EDE7933BFDC3` | `ECDD68F2F6CB` | 1 | True | False |
| 13 | 19D3 | `5739714B33E1` | `805C78742789` | 3 | True | False |
| 14 | 19D3 | `C3971E0EC18E` | `C3971E0EC18E` | 0 | False | False |

所有14筆width/midline研究差異為0，不代表terminal／ownership／catalogue等價。Task2.4須補齊11項要求；任何候選沒有唯一完整保留counterpart或遺失獨立反證，即停止該root，不改expected／golden。表中terminal exact相同也不能代替full carrier／outside continuation／source participation證明。

## E4：76 roots的既有T分類與新R分類

既有最終分類是 **T1/T2/T3/T4/T5 = 0/76/0/0/0**（三個舊候選 ε 均同）；安全採用0/82，正式67/82保持。證據為 [最終classification](../../../tmp/y05_tiny_overlap_20261123/18-final-root-classification.csv)、[reviewed分類](../../../tmp/y05_tiny_overlap_20261123/18-reviewed-root-classification.json)。舊`18-root-classification.csv`是較早暫定9/8/8可採用snapshot，已被full catalogue audit否決，不可拿來當最新結論。

主要缺口：terminal full carrier／cut投影、ownership及全部反證、source contribution、tracks/pairs、diagnostic ordering與工程線／點選項 roles／valid_for／source types未完整守恆。9/8/8較早候選也在語意catalogue查核失敗：[target catalogue audit](../../../tmp/y05_tiny_overlap_20261123/27-target-catalogue-correspondence.json)。[後續source proof](../../../tmp/y05_tiny_overlap_20261123/28-lost-finite-target-source-proof.json)尚未證明那些選項是獨立工程支持的實際T4遺失，因此不能把所有T2改稱真誤刪，也不能稱安全。

新產品政策允許經證明重畫造成的候選減少，故未來改按R1～R4重新驗收；目前R1數量**未定、沒有預核准**。原67canonical在這份資料全部formal/core body為0，也要驗unresolved／source consumers，不能因此跳過。最終原82可轉數及剩餘原因要由Stages B–E逐root產生，不能填143／6。

## E5：六composites逐組來源與共同owner缺口

完整aggregate root identity及全部constituents／constructor事實保存在 [six-composites-existing-evidence.json](evidence/six-composites-existing-evidence.json)；來源handle／leaf／Block path／scope詳細表見 [source ledger](../../../tmp/y05_tiny_overlap_20261123/06-composite-source-ledger.csv)，raw finite-junction／proximity／tracks／body／terminal／ownership experiments見 [composite review](../../../tmp/y05_tiny_overlap_20261123/06-composite-review.json)。本輪沒有修改grouping或建立owner。

| 組別（完整identity見JSON） | constituents | exact finite CC | legacy tracks／raw bodies | 研究分類／具體原因 | constructor事實 |
| --- | ---: | ---: | --- | --- | --- |
| 223C…F27，含CA6… | 65 | 4 | 10／1 | G4：原body跨constituents，leaf拆分會失body；較大body/ownership partitions同body數仍失contours，無授權共同owner | intrinsic parallel_edges_midline |
| 1068…FB7，含120D… | 59 | 2 | 10／2 | G4：原2個跨來源body依賴共同有限支持；leaf拆分會失body；較大分區仍缺完整terminal/source／owner proof | intrinsic parallel_edges_midline |
| 14CB…14D2 | 8 | 1 | 4／0 | G5：缺aggregate operation／authority，不得以零body略過unresolved/source | intrinsic parallel_edges_midline |
| 14DA… | 20 | 3 | 4／0 | G5：多exact CC及完整共同scope未證，不以數值閉合當owner | intrinsic parallel_edges_midline |
| FC2＋FC5 | 2 | 1 | 1／0 | G5：幾何連通不等於共同owner | 非intrinsic |
| FC3＋FC4 | 2 | 1 | 1／0 | G5：幾何連通不等於共同owner | 非intrinsic |

Whole-group canonical保有前兩組原1／2 bodies，不能因single-leaf失敗就說whole失敗。前四組既有constructor實際用intrinsic `parallel_edges_midline`，並非六組都只靠50mm nearness；但generic method／連通性還不是完整CornerBrace pre-recognition authority。六組當次existing saved assembly owner皆無、saved records/source bindings為0；這是該次新鮮dataset，不能外推所有saved狀態皆無target。

Task5.1只讀核對constituent owners、finite CC、shared tracks、跨來源bodies、terminal／ownership、manual/elevation及是否已有共同owner。若查到既有Workflow共同owner，僅能建議未來producer補接；本change第一階段六組維持legacy，不造joined owner、不partial adoption。

## E6：效能證據與seed reuse比較

| 方案／量測 | 可處理roots／時間證據 | 風險與範圍 | 本change地位 |
| --- | --- | --- | --- |
| 現行正式route | 149 roots；歷史normal median約135.896s；後續不同機況normal samples 313.156–337.932s | 環境差異大，不能混當paired baseline | Stage F重新同條件量 |
| tolerant研究prototype | 76 Block core約163.668–166.634s；1e-10 core166.634s，downstream至materialization約3.090s，另含原67 core約1.953s | 尚無完整scope／consumer proof，後續association/elevation/review未完整計時；不能宣稱新正式route／全檔秒數 | 安全adoption0，核准收益0s；不保證加速 |
| RailTrack seed reuse研究 | 76 legacy Blocks，7296seeds／2780unique keys／4516repeat；歷史模型約12.025–17.178s | 較小實作面積、保留ordered emissions與tracks；仍非實作benchmark，保證收益0 | 已暫停、未建change；本changeout of scope |

Seed reuse可獨立針對現行76 legacy contexts，既有方案不含6composites；tolerant方案則涉及geometry／provenance／scope及所有consumers，正確性驗證面積較大。未來兩方案若改變相同root之seed建構，收益會重疊，須以實際per-root成本扣除，不按76數量比例或把模型直接相加。本輪不重新開啟seed reuse change、不混測。

來源：[performance summary](../../../tmp/y05_tiny_overlap_20261123/30-performance-summary.json)、[獨立core benchmark](../../../tmp/y05_tiny_overlap_20261123/23-core-benchmark-1e-10.json)、[downstream benchmark](../../../tmp/y05_tiny_overlap_20261123/29-downstream-benchmark-1e-10.json)、[seed estimates](../../../tmp/y05_l3_investigation_20261123/09-candidate-estimates.json)。舊memory-pressured／中斷attempts不得當新route性能模型。正式收益要依Task6.1–6.3至少6組paired full runs，correctness未過不能宣告效能成功。

## E7：已完成的planning discovery與未來明確工作

現行 exact-only條款與style guards已讀，受影響四個capabilities已明列delta，不新增重疊capability。具體code／tests接點見design「Context／Architecture Alignment」，不是把一般探索留到Apply。尚需的是五候選全檔新predicate／group consumer反事實、14筆完整counterparts、terminal raw carrier及catalogue conservation、真實operation-local scope與target／atomicity驗證，tasks已逐項界定。

本輪產品決策已足以規劃；沒有新增輔助虛線角色、Y05專用root／linetype規則或允許gap的待決選項。若後續證據要求跨owner、改winner、刪獨立target或schema，按Stop Gate回review，不能將未知寫成既定安全。

## E8：完整性與planning驗證輸出

[protected-before.json](evidence/protected-before.json) 固定本輪開始時1,672個production／tests／docs／main specs／archives／assets及input／root檔案hash；既有dirty changes見 [git-status-before.txt](evidence/git-status-before.txt)，不歸於本change。舊read-only調查1,616檔manifest是另一個保護範圍，不能與本輪1,672計數直接比較。

本輪只寫本change目錄。最終保護檢查、全部36個研究來源hash驗證、delta原scenarios保留／rename檢查、內部links、tasks未勾選、strict結果與scope狀態見 [consistency-review.md](consistency-review.md) 及其證據連結。Strict只驗planning結構，不代表implementation、R1或performance已通過。
