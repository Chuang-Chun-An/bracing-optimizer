## 閱讀導航

- **P0 現在必讀**：證據狀態、兩種reference、未接線邊界；不必閱讀全部歷史raw。
- **P1 實作前閱讀**：所選Stage的code／test對照、design D1–D7與tasks對應group。
- **P2 需要時再讀**：下列raw路徑與本輪AST／manifest輸出；人工B1 corpus、diagnostics全文與performance歷史可先跳過。

## 證據狀態

| 狀態 | 本次使用方式 |
|---|---|
| 已觀察（本輪只讀） | 現行source／tests／spec、Change 1 archive與其驗證報告、已保存JSON欄位與ledger形狀 |
| 已接受（沿用不重開） | 父change D1–D4/P5 B–D、selected-only D3、B1/B2 closure；三changes依賴順序 |
| 本輪規劃 | 新pure module／小型canonical接點、26項未來tasks、9 requirements的驗收矩陣 |
| 尚未驗證 | 新core與tests尚未建立，未執行產品測試、recognize、performance或implementation verification；strict只驗artifact結構 |

## 依賴與三階段定位

- 父change：`openspec/changes/normalize-corner-brace-visible-finite-support/proposal.md`「實作拆分」及`design.md` P5。Change 2精確名稱為`build-corner-brace-canonical-finite-support-core`，涵蓋B→C→D；E/F與正式接線屬`integrate-corner-brace-visible-support-review-compatibility`，本輪不建立。
- 已完成前置：`openspec/changes/archive/2026-11-19-prepare-corner-brace-normalization-scope-proof/`，21/21 tasks及implementation verification；主spec `openspec/specs/dxf-corner-brace-normalization-scope-proof/spec.md`已同步。其records實際在`corner_brace_scope.py`，不照父草案另建同名scope records。
- 現行正式occluded-rail主spec仍以fragment seed；本change新增的是未啟用core契約，不提前修改其5項正式requirements，也不把父change的production delta同步出去。
- Change 1已確立metadata不進result／debug／serializer。父舊草案的可加debug說法不作本change資料外洩授權。

## 實際code邊界（本輪AST與逐段閱讀）

行號是本輪快照索引，不是修改指示；完整symbol表見新tmp的`source-symbol-index.json`。

| 目前位置 | 觀察到的事實 | 規劃／不變事項 |
|---|---|---|
| `corner_brace_scope.py:76` assessor | 3 frozen records、完整proof與具名fallback | 直接消費、再核對來源，不改guard／producer |
| `recognition.py:100/116` carriers | optional scope_evidence不參與compare/repr | 不增serialized model；新bundle只由私有caller持有 |
| `recognition.py:923` candidate入口 | 先由primitive順序產生source IDs並ordered endpoints，再body→ownership→selection→messages/candidates | 最小共用raw抽取保留IDs與舊輸出；另存排序前方向；獨立core不接正式candidate/message producer |
| `corner_brace_recognition.py:95` rail builder | 單segment>=minimum_component_length，offset為原endpoint平均；representative tie含source.id | canonical限定接點用maximal support與geometry tie；legacy default不變 |
| 同檔`:269` body builder | 每pair以各track自身offset比較，取first frame建midline | selected-only共frame＋D3 finite積分；無selected seed新gate |
| 同檔`:355` selector | fragment-ID衝突，score為root track原投影actual union，獨立components完整搜尋 | finite atoms對齊真支持，root score不被body view回灌；不改selection目標／tie規則 |
| 同檔`:240` terminal extractor | 原source端點對rail同端endpoints匹配 | 私有canonical有限contacts adapter，carrier完整outside支持保留，legacy預設不變 |
| 同檔`:560` relationship assessor | 用body方向與track fragment intervals算station／coverage／gap；assessment與body分開 | measurement copy同frame但不回寫root／selector，不新增formal association |
| `corner_brace_end_plate_geometry.py:317` graph | exact duplicate normalization、原finite junction splitting、現有BCC與simple cycles | 餵一致finite sources，不能改graph/BCC/cycle政策或刪contours |
| `corner_brace_end_plate_ownership.py:128/291/497` | 錨定與body support依source ID查原finite支持，保留continuation及競爭component | source/selected/edge IDs必須可追；原resolver、LRU、finite_junctions memo不改 |
| `importer.py:331`／`review_workflow.py:1199` | 已有scope context接線，所有正式route仍legacy | 本change不改這兩模組、不加canonical開關／caller |

## 最相鄰tests（只盤點，未執行）

| 類型 | 現有檔與必要補驗 |
|---|---|
| Scope／資料隔離 | `test_corner_brace_normalization_scope.py`；34個既有tests保留，new geometry tests驗core入口對proof失配／protected等拒絕 |
| B exact與來源 | 擬新增`test_corner_brace_visible_support_geometry.py`；duplicate/reverse/covered/overlap/adjacent/正gap/near-collinear/branch／原bits／nested Block／lifetime |
| C rails/body | `test_corner_brace_recognition_evidence.py`：100mm、25mm spread、2°、50mm seam、(250,600]、coverage／extension／slenderness；增加canonical selected-only／290／15／75mm及不回灌負例 |
| D terminal/ownership | `test_dxf_corner_brace_end_plate_ownership.py`、`test_dxf_corner_brace_occluded_recognition.py`、`test_corner_brace_junction_reuse.py`；有限contacts／continuation／多host／真shared／假carrier衝突／untraceable ID |
| Legacy非干擾 | scope／OCS-WCS／repair／source exclusion／member elevations／confirmation／Review workflow／recovery／module boundaries；五檔latest完整reference |

不修改既有assertions、不刪test或更新golden；本輪不建立這些新tests。Apply需先相鄰focused再Stage review，最後regression，4項Tk環境skip要如實揭露，不借用上一輪結果宣稱新core已通過。

## 兩種reference不可混用

### 正式legacy reference（必須exact不變）

`tmp/corner_brace_scope_proof_apply_20261119/`的五份`*.graph.before.json.gz`與`*.graph.final-tree-summary.json`已逐全欄位證明Apply前與Change 1後相同。`final-evidence-summary.json`及`verify_graph_samples.py`記錄typed binary64、每root candidates/messages、world/Review projection、ownership／source／serializer與deterministic ordering；不是只有counts。

Y05第三層latest legacy為149 roots／60 CornerBrace／277 body evidence／60 relationship assessments／454 diagnostics；canonical hash為`5ae3346cb35392cb7389f54b977490ed8c4eadd0f2cfd8c44a6be5c1e9d1951c`。實際scope census67 proved／82 fallback；全部149仍legacy。這是Change 2未啟用驗收的reference，不是514或513/290。

### 已核准geometry／ownership oracle（只驗core）

唯一索引目錄：`tmp/corner_brace_visible_support_d3_selected_frame_20261119/`。不重跑泛用調查、不覆寫其檔案：

| 既有raw evidence | B–D用途 |
|---|---|
| `Y05_3.D3.all-track-pair-ledger.json.gz` | 10,071 rows；已讀JSON shape為root／physical_support／physical_support_hash／root_track_directions／reason；逐pair對照，不只count |
| `B2-all-raw-body-delta.json.gz`／`B2-new-72-width-gate-reasons.exact.json` | 442舊raw保留＋72新增＝514，逐selected geometry／D3 gate理由 |
| `Y05_3.D3.provenance.json.gz`／`B2-all-root-input-order-provenance-proof.json` | raw fragment／canonical mapping、各root表示變形／方向／order證據 |
| `B2-all-149-root-expected.json.gz`／`B2-complete-149-ownership-proofs.pkl.gz` | 完整body/terminal/ownership／retained/suppressed／component證明索引；本輪只引用，未unpickle或執行 |
| `selection-projection-scope-check.corrected.json`／`initial_projection_scope_attempt/` | root/body投影隔離與錯誤67-brace反例，不能採初版錯誤expected |
| `B2-final-summary.json`／`canonical-reference-index.json` | 已接受B2最終分層結果及typed reference hashes |

`Y05_3.D3.geometry-summary.json`中的441/73是較早selected索引，不優先於完整`B2-final-summary`的442/72 raw physical delta。513是完整流程selected structured evidence、60/60/290是父change後續整合預期；都不能替換正式legacy golden。

178D／18AF／19D4各31／15／25 competing bodies、ownership unproved、0 formal brace/relationship；可驗低階resolution，不在Change 2生成／重排正式BODY_UNRESOLVED或DUPLICATED_COMPONENT messages。

歷史geometry-summary本身明記root/scope counterfactual前提。故149索引不證明149個live same-scope roots。低階canonical幾何／measurement測例與實際bundle入口proof tests分開：前者使用已明示前提／已保存計算輸入，後者必須真實proof；兩者均不回寫產品權限。不為重現oracle自行補style、elevation或authority。

## 本輪重現方法與raw輸出

新目錄：`tmp/corner_brace_canonical_core_planning_20261119/`。

1. `audit.py before source_map`：已建立原檔案hash manifest、AST symbol索引與既有ledger JSON shape；不import產品或執行recognition。
2. `audit.py consistency`：讀新artifacts，核對導航、task IDs／未勾選／每task位置驗證stop rollback、requirement/scenario數、沒有新production/tests或Change 3。
3. `audit.py strict`：只執行`openspec validate build-corner-brace-canonical-finite-support-core --strict`，保存CLI原輸出。
4. `audit.py verify`：與before逐hash比較，僅允許這份新change及新tmp輸出；核對production/tests/main specs、父change、Change 1 archive、正式docs、DXF、真實Projects與舊evidence不變。

`before`不可覆寫；後續checks可重新執行。沒有本輪performance數字、產品test結果或implementation readiness宣告；完成Planning後等待review。
