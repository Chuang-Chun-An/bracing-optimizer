# Diagnostic inventory 唯讀白箱審查（2026-11-16）

這是 tmp 分析紀錄，不是 OpenSpec planning artifact、正式測試或產品程式。

## 1. Baseline reproduction

從 repository root 執行：

```powershell
.\.venv\Scripts\python.exe -B -X utf8 tmp/diagnostic-inventory-review-20261116/run_probe.py baseline test_dxf_review_items.ReviewProjectionTests.test_diagnostic_code_inventory_has_one_explicit_description_source
```

`baseline.log`／`baseline.json` 保存實際 failure、命令及 returncode=1。Assertion 在 `tests/test_dxf_review_items.py:353` 的集合相等檢查失敗。

- scanner distinct tokens：107；catalogue：106。
- extra：只有 `WALER_CONTACT_GEOMETRY_POLICY`。
- catalogue 有而 scanner 缺少：0；三個 description-source 分類重疊：0。
- preserve／formatter／fallback 分別為 80／24／2。
- catalogue 自身 display-type／formatter／分類一致性 probe 通過；這不代表 producer inventory 測試通過。
- 對原掃描結果執行 catalogue validator，仍得到「未分類：WALER_CONTACT_GEOMETRY_POLICY；缺少中文類型：WALER_CONTACT_GEOMETRY_POLICY」。沒有抹除 failure。

| 相鄰測試 group | 命令：`run_probe.py <group> <names...>` 的 names | 結果 |
| --- | --- | --- |
| review-projection | `test_dxf_review_items` | 50 執行，49 passed、同一 inventory failure 1 |
| waler-contact | `test_dxf_waler_contact_face_recognition test_dxf_initial_design_settings` | 108 passed |
| recognition-diagnostics | `test_dxf_waler_loose_line_recognition test_dxf_hatch_waler_recognition.HatchWalerPureRecognitionTests test_dxf_bim_joist_recognition.BIMJoistRecognitionTests.test_terminal_recovery_ambiguity_routes_as_runtime_critical_diagnostic test_corner_brace_recognition_evidence` | 64 passed |
| boundaries | `test_dxf_module_boundaries test_presentation_module_boundaries test_application_domain_boundaries` | 27 passed |

以上四組共 249 executions：248 passed、1 failed、0 errors、0 skipped。單項 baseline 是同一 inventory case 的額外一次執行，不重複算覆蓋；若連同這次重現計算，為 250 executions、248 passed、2 次相同 failure。各 group 的 `.json` 保存完整命令，`.log` 保存 unittest 日誌。

`preview-independence-sha256.json` 核對 15 個 producer source 及該測試與 Preview Apply 前 manifest：全部 SHA-256 相同。`dialog.py` 不在掃描清單；failure 的 AST／catalogue 資料來源沒有依賴 Preview 執行。本輪沒有新增或回寫 archive 證據。

## 2. Constant ownership

| 項目 | 實際證據 |
| --- | --- |
| 定義／owner | `dxf_import/waler_contact_face.py:52`，純 DXF recognition/contact-face 模組 |
| 型別／值 | `tuple[str, int]` 的 runtime shape；實際 `('planar_side_formal_topology', 1)`；定義未加該精確 annotation |
| Export | 同檔 `:2015` 的 `__all__` 字串是 Python 匯出符號名稱，不是常數的值 |
| Production caller 1 | `models.py:1279` lazy default factory 回傳 tuple，`:1330` 放入 `DXFImportResult.waler_contact_geometry_policy`，`repr=False, compare=False` |
| Production caller 2 | `importer.py:1176,1208` 辨識完成後把目前 policy identity 寫入 result metadata |
| Production caller 3 | `review_workflow.py:535` 的 `_valid_initial_world_result`，`:543` 比較 cached marker；不符即拒用既有 world result |
| Test caller | 沒有直接 import 常數的 test；`test_dxf_initial_design_settings.py:348` 的 cache-hit/miss 測試在 `:353` 將 field 換成空 tuple，確認 cache 被拒用。其他建立 DXFImportResult 的測試可間接使用 default factory |
| 正式 serialization | `DXFImportResult.to_debug_dict()`（models.py:1702）、`summary()` 與 `serialize_review_state()`（review_workflow.py:2911）沒有輸出該 marker；Review／Project engineering rows 未發現該 field／名稱／值的輸出路徑 |
| 通用 serialization 的限制 | Probe 證實 `dataclasses.asdict(result)` 會包含該 field；`repr=False/compare=False` 不是 serialization 排除機制。repository 正式輸出採明確欄位，沒有找到將整個 DXFImportResult asdict 後輸出的路徑；不能宣稱它在任何外部程式都不可能被序列化 |
| Diagnostic／Issue／ReviewItem | 沒有把 symbol、tuple 或其第一元素放入 code、severity、message 或 problems 的 production 路徑 |
| Catalogue／UI／log | 無 catalogue lookup、canonical diagnostic、使用者訊息或 logging caller；repr 排除該 field，summary／debug projection 也未包含 |
| Alias／mapping／collection | 追到的間接路徑是 lazy import → default factory → result field → cache equality；未找到重新命名 alias、star import、診斷 mapping 或以 `__all__` 字串作 code 的讀取 |
| 真正責任 | 辨識結果的 policy／version 相容性簽章，不是依訊息選擇策略的開關；也不是每次運算改變工程規則的參數 |

三個概念必須分開：LHS 是大寫 `ast.Name`；值是含小寫字串及整數的 tuple；唯一完全相同的大寫 `ast.Constant(str)` 是 `__all__` 內的匯出名稱。這個字串才造成 lexical scanner 命中。

刪除／改名會影響模組 imports／公開 symbol；改值會改變 memory cache 相容性；刪除 cache guard 可能採用不相容 geometry cache。把 scanner 中的 export-name occurrence 分類正確，則不改 imports、值、cache、recognition、工程規則或正式保存格式。

## 3. Diagnostic-code criteria

主要判準是值是否真的沿 diagnostic producer contract 被建立、回傳及消費；不能用「像大寫 code」或「已在 catalogue」取代這項判斷。未分類的真實新 diagnostic 依然是真 diagnostic，只是完整性檢查應失敗。

| 條件 | 真正 diagnostic code 通常如何 | WALER_CONTACT_GEOMETRY_POLICY |
| --- | --- | --- |
| Producer | 建立 `ValidationMessage`，或先建立 `WalerContactIssue`／`TerminalTopologyIssue`／recognition outcome，再轉訊息 | 無；只寫入 cache marker |
| Code 的值 | 字串，例如 `WALER_CONTACT_FACE_AMBIGUOUS` | tuple；大寫字串僅為 export name |
| Severity | canonical message／issue 有 info／warning／error／critical | 無 |
| Message | 有問題語意，定位來源／構件 | 無 |
| Review projection | `result.messages` → `ProblemRecord` → `ReviewItem.problems`；code／severity 身分保留 | 未進入這條路徑 |
| Description source | 已登錄 code 恰屬 preserve／formatter／fallback 一類；需要 formatter／中文類型者具備對應 | 未登錄；也無需虛構訊息 |
| UI | 顯示中文說明及處理建議；main spec 禁止直接顯示 raw code | 無使用者診斷顯示 |
| Report／serialization | `to_debug_dict().validation_messages` 保留 canonical code／severity；summary 統計 message | 正式輸出未包含 marker；通用 asdict 例外如上 |

實際對照鏈：`waler_contact_face.py:1756` 建立 `WalerContactIssue("WALER_CONTACT_FACE_AMBIGUOUS", message, ...)`；`recognition.py:2120` 使用 `item.severity/item.code/item.message` 建立 ValidationMessage；`validation.py:1099` 投影 ProblemRecord。Policy marker沒有這些使用。

不要求每個 diagnostic 每次都經過所有 UI／report 入口；這些是同一 canonical 訊息的下游，不是診斷是否存在的命名規則。

既有工程資料呈現 main spec `:591` 仍包含「既有 90-code」清晰化條款，本次 runtime catalogue／test 是 106。這個數字差異需要文件歷程追溯，不能據此新增 policy 診斷或將 106 當成 107；本輪未修改 spec，也不將此文件數字問題擴張成 production 修正。

## 4. Classification

**B. 非 diagnostic policy constant。** 更精確地說，是 contact geometry 辨識版本的 runtime cache-compatibility signature。沒有找到混用成 diagnostic 的 production 路徑，故不選 C；定義、全部直接引用及唯一大寫字串的 AST context 足以排除本次 token 為訊息 code。

## 5. Scanner behavior

來源：`tests/test_dxf_review_items.py:48` 的 15 個固定檔案：

1. `bracing_optimizer/domain/auxiliary_constraints.py`
2. `dxf_import/candidate_points.py`
3. `dxf_import/importer.py`
4. `dxf_import/hatch_waler_recognition.py`
5. `dxf_import/block_member_recognition.py`
6. `dxf_import/joist_recognition.py`
7. `dxf_import/recognition.py`
8. `dxf_import/waler_loose_line_recognition.py`
9. `dxf_import/waler_loose_line_adapter.py`
10. `dxf_import/source_exclusion.py`
11. `dxf_import/support_pairing.py`
12. `dxf_import/elevation_relations.py`
13. `dxf_import/waler_contact_face.py`
14. `dxf_import/validation.py`
15. `dxf_import/waler_contact_adjustment.py`

一般分支 `:134–173` 使用 `ast.walk`，收集 `ast.Constant(str)`；`[A-Z][A-Z0-9_]+` 必須 fullmatch，含 `_` 且不以 `_` 結尾。不分 string 位於常數 RHS、dictionary key／value、set／tuple、`__all__`、參數、return literal、constructor 或其他 AST context。LHS identifier／import symbol 的 `ast.Name`／`ast.alias` 本身不被當字串收集。

兩項既有 producer-context 例外：`validation.py`／`support_pairing.py` 只收名稱為 ValidationMessage 呼叫的第二個 positional code argument 或 `code=` literal，避免 catalogue 自證。另解析 importer 的 engineering_roles，手動展開六個 `*_RECOGNITION_FAILED` 與五個 `*_CENTERLINE_FAILED`。

最後扣除 19 個 `_NON_MESSAGE_UPPERCASE_LITERALS`。例如數值常數 `NUMERICAL_GEOMETRY_PRECISION_MM`、`SIGNIFICANT_WALER_OVERLAP_RATIO`、JOIST 容差及 `HATCH_WALER_CONFIDENCE` 的 export names 已在該分類中，證明既有實作也需要排除非訊息。不能推論每個歷史 token 都曾造成一次已保存的 failure。

因此它是**固定 producer 檔案內的 lexical over-approximation，加少量 context 特例／生成規則／非訊息清單**，不是完整「實際發出診斷」追蹤。Policy 的 false positive 精確發生於 `__all__` 的 export-name literal。

也可能 false negative：新 producer 不在 15 個檔案、未知 f-string／組字／外部 mapping、特殊分支使用不同 constructor alias 等。不能宣稱 census 相等已證明所有可能 runtime 路徑都完整。

白箱統計：只看這 15 檔的 literal ValidationMessage code arguments 僅得到 **59/106**，會漏 **47** 個既有 catalogue codes；不是安全的單一步驟替代方案。若只將 export-name AST occurrences 分開計數、其餘沿原規則，得到 **106**，extra／missing 均為零；實際測試和正式 helper仍完全未改。

## 6. Option comparison

| 方案 | Correctness | Scope／risk | Maintenance／建議 |
| --- | --- | --- | --- |
| A 加入 catalogue | 缺少 producer／severity／message，會新增從未發出的假診斷，污染 catalogue | 觸碰正式訊息 contract，只遮掩測試誤收 | 拒絕 |
| B 全面 producer-context scanner | 概念合理，但不能只辨識一種 constructor；必須覆蓋 typed outcomes、轉接、mapping、動態生成等 | 直接 constructor-only 會漏 47 codes；完整方案需更多 helper fixtures 與行為驗證，不需重寫產品測試 | 本次非最小；若未來需要全面 inventory ownership 再獨立設計，避免大型 AST framework |
| C Enum／改名改值／結構調整 | 現有 tuple 已明確表示 policy identity；Enum 亦可能讓 __all__ 名稱被同一規則掃到 | imports／公開 API／cache signature 風險；正式格式目前不保存 marker，但不能對外部 caller 保證無影響 | 只為避開 regex 應拒絕；有真正產品/API目標時才考慮 |
| D 最小語意分類 | 區分 Python `__all__` 匯出符號命名空間與 diagnostic 值；同字串若在其他訊息路徑出現仍保留 | 只需 scanner helper 及針對性測試；不變 producer 路徑、catalogue、code 數字斷言或 cache | **首選**；可解釋且適用同類 export names，不增加特定 token／suffix ignore |

可重用的是現有 AST helper 與已有的 context 分支思路；repository 的 module boundary tests 也明確將 `__all__` 作公開 symbol 清單。沒有必要新增 production identifier registry 或讓 catalogue 指導 scanner 排除未知值。

## 7. Smallest correct fix

只推薦 **D：在測試 scanner 中將 `__all__` 的 export-name literal occurrences 分類為 Python 符號引用，不視為發出的 diagnostic 值**。

這是 occurrence/context 分類，不是從最終集合直接減掉某個 token。其他位置同名的真實 diagnostic literal、字典／集合 code 值、typed issue、ValidationMessage、現有動態 role 生成及 special-file 防自證規則照舊。保留 inventory 與完整 106-code catalogue 的嚴格相等、三類互斥及 formatter／display-type assertions。

實作前應列清支持的 export 形式（目前是 module-level `__all__ = [...]`；若宣稱支援 annotated／增量形式，也要測它們），不要默默略過任意無法判定的 dynamic expression。這不宣稱清除其他所有 lexical false positive，更不加入 `*_POLICY` 全域規則。

**尚未實作**。Probe 只做既有 occurrence 的統計，未替換 helper、未 monkeypatch 或將失敗測試重跑為通過。

## 8. Required tests

後續 maintenance 至少需要：

- 原 inventory test 原 assertions 全保留，完整 catalogue 集合相等；目前仍應記錄失敗。
- description-source 三類互斥、未知真正 code 拒絕、display type／formatter 完整、中文安全 fallback。
- export policy／telemetry／rule／feature identifiers 同類 AST fixtures；不靠名稱或 `_POLICY` suffix 排除。
- 同字串同時出現在 export 與真的 code 參數／mapping 時，真實 occurrence 仍被收集。
- 真正 code 即使以 `_POLICY` 結尾也不得被忽略；新未知 code 仍使 inventory failure。
- 各現有 code 形式：literal／keyword／typed issue → message／mapping／集合／動態 role 生成；尤其不能丟失 direct-constructor-only 漏掉的 47 codes。
- Waler contact face 與 policy cache hit／miss、initial-design lifecycle、recognition diagnostics、Review projection、三組 boundary tests。
- 如果支援不同 export 語法，分別驗證；不支援的動態語法須明確暴露為待處理，不可當作驗證通過。

這些是建議的後續測試，沒有在本輪新增正式測試。

## 9. OpenSpec recommendation

選 **Case 1：純測試白箱修正**；建議 **需小型 maintenance change**。

建議 ID：`fix-diagnostic-inventory-export-classification`。

範圍：inventory scanner 的 export-name context 與 regression fixtures；production、catalogue、recognition、Waler policy、UI、serialization、Preview／archive 全不變。不需新增產品行為 spec delta；可在後續 Planning 確認使用 `skip_specs: true`，不以此順便整理歷史 catalogue 數字條款。本輪未建立、未 apply，等使用者 review。

## 10. Blocking

- 未觀察到此誤收影響產品幾何、診斷、cache 或 UI 正確性；相鄰產品測試通過。這是有界證據，不是全 repository runtime 正確性證明。
- 目前確實阻擋該 repository inventory regression 全綠，不能改稱已修正。
- 不回頭阻擋已明確核准並封存的 Preview change；其他 change 依各自驗證政策保留這項已證實 baseline failure，不自動當作其引入 regression，也不保證其 CI gate 會放行。
- 建議在下一次需要 regression 全綠前優先做這個小型 maintenance；沒有要求立即更動工程規則的證據。

本輪沒有修改 production、tests、catalogue、recognition、Waler 工程規則、planning、main specs 或 archive；沒有建立正式 change、apply、ignore、skip／xfail 或 Git 狀態變更。`scope-before.json`／`scope-after.json`／`scope-check.json` 證明 1,440 個受保護檔案相同，無新增／修改／遺失。

Tmp probes：`run_probe.py` 是測試執行及雜湊 runner；`analyze_inventory.py` 是 AST／catalogue／runtime metadata 觀測。結果為各 group `.log/.json`、`inventory-analysis.json`、`constant-ownership.json`、`preview-independence-sha256.json`、`review-summary.json` 及 scope manifests。它們皆非正式交付程式。
