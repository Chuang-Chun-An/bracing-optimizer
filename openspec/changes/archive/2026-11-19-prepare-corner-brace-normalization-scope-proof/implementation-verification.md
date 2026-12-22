## 閱讀導航

- **P0 現在必讀**：驗證結論、scorecard與環境限制；辨識仍全走legacy。
- **P1 實作前閱讀**：本change的spec R1–R6、design D1–D5；修改摘要見implementation-report。
- **P2 需要時再讀**：下列scenario對照與`tmp/corner_brace_scope_proof_apply_20261119/` raw evidence；父canonical調查不屬本次驗收。

## 驗證結論

使用`openspec-verify-change`核對本change；Apply授權來自使用者明確指名的skill呼叫。實作只附加私有scope事實及proof/fallback，沒有canonical callable、開關或新辨識分支。Scope proved不是啟用normalization的授權。

| Dimension | 結果 |
|---|---|
| Completeness | 21/21 tasks；6/6 requirements有實作對照 |
| Correctness | 22/22 scenarios有code／focused／non-interference證據；五份正式範例完整欄位等價 |
| Coherence | 符合D1–D5；scope-only、全legacy、無schema／cache／UI或工程規則變更 |

CRITICAL：0。產品／scope WARNING：0。環境 WARNING：1（下述4項Tk tests未執行）。未以strict validation取代實作驗證，也沒有以父change的canonical expected替換legacy reference。

## 實作與Requirement對照

| Requirement | 實作位置 | 主要驗證 |
|---|---|---|
| R1 當次、可追溯metadata | `dxf_import/corner_brace_scope.py`三個frozen私有records；Importer／Workflow producer | ScopeRecordTests；ScopeCarrierTests；完整payload比對 |
| R2 layer/style/visibility | `DXFImporter._corner_brace_leaf_scope`，沿原展開旁附ezdxf property resolution | LeafProducerTests：nested inheritance、BYBLOCK/BYLAYER、顯式style、off/frozen/invisible、missing layer、dashed fallback |
| R3 instance/transform/Z | 同leaf helper的原copy lineage、parent owner查核、WCS transform/Z | nested/reflection/rotation、reused definition、MINSERT／clipping／nonplanar負例；既有OCS-WCS suite |
| R4 Workflow owner/authority | `DXFReviewWorkflow._corner_brace_scope_context`與`_recognize_staged`唯一convert接點 | WorkflowScopeTests；既有elevation／exclusion／manual／confirmation／Resume regression |
| R5 整root fallback與穩定reason | `_assess_corner_brace_scope`；`convert`只附group decision | ScopeEligibilityTests；unknown/protected/missing/conflicting/partition/order矩陣；149-root census |
| R6 legacy及持久輸出不變 | `convert`無條件原candidate呼叫；carrier compare/repr排除；result／serializer不加欄位 | forced-legacy focused、五檔exact graph、state regression、AST/diff／檔案guard |

## 22個Scenario對照

下列test簡名均位於`tests/test_corner_brace_normalization_scope.py`；既有suite只執行，不修改assertion或golden。

| Spec scenario | 覆蓋證據 |
|---|---|
| R1 每項proof都有來源 | `test_complete_proof_from_real_producers_is_positive`、nested producer／fresh snapshot |
| R1 缺少operation context | `test_missing_context_never_defaults_to_auto_only_or_proved`、`test_none_empty_and_duplicate_context_never_prove_scope` |
| R1 Operation結束 | `test_records_do_not_survive_operation_or_constructor_failure`、frozen／無live物件／兩operation不共用 |
| R2 多層Block與layer0 | `test_nested_layer_style_instance_lineage_and_transform` |
| R2 BYLAYER/BYBLOCK解析 | 同nested case；`test_explicit_and_bylayer_styles_are_not_placeholders` |
| R2 Visibility不同／未證 | `test_visibility_and_unresolved_layer_are_described_not_filtered`、clipping／dashed case |
| R3 Rotation/reflection/nested | nested producer及`tests.test_dxf_ocs_wcs` |
| R3 Block定義重用 | `test_reused_definition_has_distinct_instance_path` |
| R3 Leaf/Z遺失 | `test_missing_lineage_clipping_and_nonplanar_z_remain_unproved`、MINSERT負例 |
| R4 相同高程owner/status | fresh snapshot及complete positive；drawing Z不是owner |
| R4 相同值異owner／unknown | `test_conflicting_or_missing_initial_elevation_is_not_last_write_wins`、record原owner/status、distinct partition與缺context負例 |
| R4 Active/excluded | `test_manual_pending_excluded_and_confirmation_never_become_auto_only`；既有exclusion／restore regression |
| R4 Pending/protected | 同case、`test_saved_nested_repair_references_protect_referenced_root`、elevation records保護 |
| R4 無法唯一partition | `test_nonunique_manual_target_and_conflicting_binding_are_not_guessed`、malformed saved reference |
| R5 部分metadata完整 | `test_missing_copied_or_constituent_metadata_cannot_promote_root`、逐leaf proof缺失 |
| R5 矛盾證據 | `test_metadata_conflicts_are_not_last_write_wins`、duplicate context、initial values conflict |
| R5 Entity order | `test_entity_order_and_signed_zero_preserve_proof_projection`；只排序proof，不排序原geometry |
| R5 不同partition | `test_distinct_visibility_style_elevation_plane_and_usage_keep_partitions`、context authority負例 |
| R6 完整proof仍legacy | `test_proved_unknown_and_protected_all_enter_the_same_legacy_recognizer`；無canonical callable |
| R6 Fallback不新增工程問題 | staged helper fault/full payload相等、五檔world／problems／ReviewItems／completion等價 |
| R6 序列化不變 | 五檔完整Review/debug payload；既有Project persistence、manual/elevation、cached及disk Resume測試 |
| R6 政策/schema需求即停止 | code/diff及3357-file guard；無新增schema、政策、UI、persisted models；未觸發stop gate |

## 正式範例與精確比較方式

`verify_graph_samples.py before`載入本change Apply前保存的三個原模組（`source-before/dxf_import/`）；其他模組由檔案guard證明未變。不是自行重寫的legacy演算法。`final-tree`以最終production版本比較。

保存每root完整candidate/messages及Workflow world、Review projection、問題、elevation records/bindings、v2 design、confirmations、completion、`serialize_review_state()`、`to_debug_dict()`。所有dataclass欄位、ordered mapping/list/tuple及binary64原bits（含signed zero）均比較；無忽略欄位或放寬golden。

重複引用的完整值節點採content-addressed encoding，raw節點仍全部保存，不把重複ownership證據展開成大量拷貝；不以object address當產品identity。最初記憶體過大的expanded probe與已完成四檔reference保留，停止原因記於`expanded-probe-stopped.json`，不將observer問題當產品結果。

| 範例 | Roots | CornerBrace | Body evidence | Relationships | Diagnostics | Exact |
|---|---:|---:|---:|---:|---:|---|
| Y29_test | 82 | 52 | 80 | 108 | 187 | 相同 |
| Y29 第一層 | 42 | 2 | 130 | 2 | 227 | 相同 |
| Y1A簡化 | 26 | 52 | 52 | 52 | 19 | 相同 |
| Y05 第一層 | 97 | 65 | 74 | 74 | 119 | 相同 |
| Y05 第三層 | 149 | 60 | 277 | 60 | 454 | 相同 |

完整hash、逐root payload及最終檔案hash見`final-evidence-summary.json`、`*.graph.before.json.gz`、`*.graph.final-tree-summary.json`。Typed source geometry、ownership、provenance、messages全文與ordering包含在上述exact比對；不只是count相同。

## Scope／設計一致性

- D1：3個私有frozen records，拒絕mutable巢狀內容及live entities／Workflow，無global或operation cache；carrier欄位最後新增且不參與compare/repr。
- D2：沿原virtual_entities／WCS旁附metadata，不改幾何展開、root/usage分組或debug/source列表；lineage、style、clipping／MINSERT不足即fallback。
- D3：只從既有Workflow facts凍結context；保留typed、pending、excluded、saved repair references、confirmation及elevation權限。Malformed/unattributable facts不能成auto-only；不修改state或owner解析器。
- D4：所有缺失／矛盾／protected／nonunique整root fallback，reasons穩定；decision只在private group，不作route selector。
- D5：recognition所有methods的AST不變；Importer只改convert／extract／groups及一個私有leaf helper，Workflow只改stage接點及snapshot builder。無geometry／RailTrack／body／terminal／ownership／identity／diagnostic規則變更。

Y05第三層metadata census：67 proved、82 fallback。82由76個mixed/unsupported style partitions，加6個legacy組裝loose-source groups缺唯一operation/root proof組成；reason允許多個，不將reason次數相加當root數。**全部149仍使用legacy，正式角撐仍60；67不是角撐數，也不是canonical啟用數。**

`scope-verification.json`核對3357個原檔案；只允許本change的4個production檔、新test、tasks與2份實作報告。原有dirty檔、DXF、golden、真實Project/Review、正式docs、父change及舊investigation evidence未改。無Change 2／3、adopt、commit或archive。

## Regression與環境限制

- Broad regression：15個相關modules，469 tests，0 failures／errors，4 skipped。保存`regression.log`／`regression-summary.json`。
- 最後小型guard補強後的final-tree focused：4個modules，104 tests，0 failures／errors，4 skipped；含全部34個新scope tests。保存`final-focused.log`／`final-focused-summary.json`。兩組重疊，不相加成獨立test總數。
- 既有module boundaries、corner recognition、occlusion、ownership、finite-junction reuse、repair、exclusion/restore、member elevations、confirmation、Project/Review、recovery／Resume均有執行；未更改舊測試。
- **環境WARNING：** `DxfLayerPreselectionWorkflowTests`的4項真Tk初始化／layer-selection／pause-resume tests因目前Python Tcl初始化找不到usable `init.tcl`而skip。明確設定現存TCL_LIBRARY／TK_LIBRARY後亦同；未修改環境安裝、tests或斷言來繞過。Headless state／Project serializer／cached及disk Resume已測，但不能據此宣稱這4項GUI tests已驗證。
- 建議在可用Tk環境補跑上述class；本change沒有presentation改動，此環境限制不構成產品stop gate。沒有其他未完成實作項。

## 驗收與停止位置

Strict命令：`openspec validate prepare-corner-brace-normalization-scope-proof --strict`；raw結果保存於本次evidence目錄。CLI pass只代表artifact合法，實作結論以以上exact／regression／scope證據為準。

本change實作已完成，可交使用者review；無產品Blocking，保留一項GUI環境驗證限制。不自動archive，不啟用canonical流程，不建立後續changes。
