## 閱讀導航

- **P0 現在必讀**：本輪邊界、來源盤點與限制；完整方案只讀design D1–D5。
- **P1 實作前閱讀**：spec R1–R6、tasks對應group與下表實際caller；不再調查B1/B2。
- **P2 需要時再讀**：tmp raw manifest／CLI／AST index、父change Phase 5 plan；歷史geometry與performance證據可先跳過。

## 本輪邊界

只建立`prepare-corner-brace-normalization-scope-proof`的proposal／design／delta／tasks、planning consistency及本索引。未改父change、production、tests、golden、main specs或正式docs；沒有recognize、tests、performance、apply／adopt／commit、archive或真實Project／Review交易。

使用`openspec-propose`、本repo的spec-driven schema；CLI context root為`C:/Users/ChunAn/support_distribution_uv`。四artifacts按proposal→spec/design→tasks依賴建立；CLI file-existence complete只代表planning檔案齊全。

## 已核准上游

父change為[`normalize-corner-brace-visible-finite-support`](../normalize-corner-brace-visible-finite-support/proposal.md)，Phase 5的3-change切分與Stage A已接受。D1/D2/D3及B1/B2不重開，後續兩個change不建立。Parent只作policy／dependency參照，本change不實作其canonical或B1 mapping／B2 diagnostic expected。

目前0safe／149fallback來自既有B3入口盤點，表示metadata producer尚缺，**不是本輪新量測**，也不是未來safe數KPI。即使未來proof全完整，本change的全部149 roots仍legacy。父canonical的513 evidence／290 diagnostics不能當本change新golden；本change應與實作前legacy output全相等。

## Read-only code盤點

| 事實 | 現有位置 | Planning影響 |
|---|---|---|
| Primitive／group目前只有有限來源／root等欄位 | recognition.py `_Primitive`約99、`_GeometryGroup`約114 | 只增optional private metadata，保持原constructor／compare/repr／geometry |
| 原INSERT展開只有root handle／block name傳遞 | importer.py `_geometry_groups`約1565、`_extract_entity`約1627；virtual_entities loop約1674 | 必須旁附leaf lineage／resolved inheritance／transform/Z，不改WCS主路徑 |
| Convert已有elevation/exclusion/source_protection inputs | importer.py `convert`約327 | 新context keyword可選、default unknown；SourceProtection不是完整CornerBrace proof |
| Workflow唯一直接convert呼叫 | review_workflow.py `_recognize_staged`約1043，實際convert call約1082 | 單一現有接點傳snapshot；`_recognize_current`／public staged/exclusion間接到此 |
| `_new_source_values`沒有直接convert | review_workflow.py約1212 | 讀其已產出的v2初始值，不為本change改該producer或初始設定政策 |
| 人工與高程fact在原Workflow可取得 | stage的state／ElevationContext、manual_overrides、world pending、excluded payload、matching saved/cached context及confirmations | snapshot讀原facts；無法歸屬record是unknown／保護，不需新UI/schema |
| Serializer從result既有欄位輸出 | review_workflow.py `serialize_review_state`約2911；models.py `DXFImportResult.to_debug_dict`約1702 | Scope records/reasons不能放result或新增EntityDebugInfo，否則payload會改 |

行號只供定位，具體AST index在新tmp；未import／執行任何product code。已讀README、相關ARCHITECTURE DXF責任／state owner、DOMAIN CornerBrace邊界、WORKFLOW人工／exclusion／Resume段及相關main spec；不讀無關Solver。新capability只補scope proof與legacy non-interference，不修改現有corner／source exclusion／elevation capabilities。

已安裝ezdxf提供原INSERT matrix／copy lineage與property resolution，可規劃薄唯讀adapter；unsupported lineage／visibility／Z是正常fallback，不藉此擴充DXF展開能力。未宣稱所有實際samples的metadata都已成功解析；真正producer與safe census驗收屬未來Apply tasks。

## 新raw與重現

所有本輪輔助證據在[`tmp/corner_brace_scope_proof_planning_20261119/`](../../../tmp/corner_brace_scope_proof_planning_20261119/)：

- `before.json`／`repository-before.json`：建立change前bytes及既存git dirty情況，不假設工作區clean。
- `source-contract-map.json`：AST-only實際scope修改落點、唯一convert caller及相鄰tests；不import product、不跑tests。
- `scope-verification.json`：只允許本新change新增檔案；父change、正式檔及既有evidence bytes不變。
- `planning-consistency-check.json`：artifact navigation、task逐項S/R、spec／design／task trace、未勾選及無canonical／後續changes檢查。
- `strict-validation.json`：`openspec validate prepare-corner-brace-normalization-scope-proof --strict`原始結果。
- `audit.py`：從repo root用`.venv/Scripts/python.exe -B tmp/corner_brace_scope_proof_planning_20261119/audit.py source_map consistency verify strict`重驗；`before`只供初次baseline，不可覆寫。這些是planning結構／file guard，不是production focused tests。

## 限制與review

無schema／framework／authority取得上的新產品Blocking；已定fallback處理未知metadata，並不把它標safe。Runtime helper exception隔離、field命名及record落點是局部實作細節，禁止藉此改來源／Workflow語意。全部focused／legacy output／serializer測試只規劃、未執行，因此不宣稱implementation complete。Planning review接受並有明確Apply授權後才可進Change 1實作；本輪停止。
