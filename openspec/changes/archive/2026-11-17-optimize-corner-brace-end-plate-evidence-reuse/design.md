# Root-local finite-junction evidence reuse 設計

## 閱讀導航

| 優先 | 段落／文件 | 回答的問題 |
|---|---|---|
| P0 現在必讀（3 項） | D1「最小方案」、D3「Exact key」、D4「生命週期」 | 是否只做 A；相同輸入與 root 結束如何界定 |
| P1 實作前閱讀 | D2、D5、D6；[delta spec](specs/dxf-corner-brace-end-plate-ownership/spec.md) R1–R7；[tasks](tasks.md) Phase 1–3 | 所有 caller、return safety、介面與等價 reference |
| P2 需要時再讀 | D7、D8；[evidence](evidence/README.md) E1–E5 | 效能實驗、停止條件與政策風險 |
| 可先跳過 | Solver、UI、BIM、cycle/BCC 演算法細節 | 僅轉送 predicate 依賴，不改這些演算法 |

## 方案摘要

選 A。為每次 root ownership assessment 的實際求值建立一份私有、同步、不可外流的 `finite_junctions` memo。Graph、polygon validation、端板錨定與包含檢查沿既有 caller chain 傳遞同一查詢 callable；只少執行相同輸入的交點算式，不少做任何 contour、body 或 ownership 判斷。`point_in_polygon` 與 `polygon_line_parts` 本身每次仍照常執行，不保存它們的結果。

## 決策對照

| 決策 | 選擇與理由 | Requirement／Task |
|---|---|---|
| D1 | A root-local；B 無必要證據，C 超過最小 scope | R1、R2；Phase 1、3 |
| D2 | 四個直接 caller 都轉送同一 predicate 依賴 | R1、R3、R4；1.1、3.2 |
| D3 | Binary64 位元 key；不做數值正規化，無法證明即原路徑 | R1、R5；1.2、2.2、3.1 |
| D4 | Existing root assessment 的 cache-miss body 擁有 memo，finally clear | R2；2.3、3.3 |
| D5 | 僅分享深不可變成功回傳；空 tuple 可重用、例外不存 | R3、R5；1.3、2.2、3.1 |
| D6 | 沿用既存 reference，保留序列順序與完整證據 | R3、R4；2.1、4.1、5.1–5.2 |
| D7 | Focused → S-BEAM → workflow；同時量 executions 與 wall time | R6；Phase 4–6 |
| D8 | 正確性、生命週期或淨收益不能成立即停止，不擴 predicate | R7；各 phase gate |

## 背景與限制

動機與不變事項見 [proposal](proposal.md)。已讀 `docs/ARCHITECTURE.md` §3.6、`docs/DOMAIN.md` §4.9、`docs/WORKFLOW.md` §5.2，以及既有端板歸屬 spec 全部 scenarios。新增契約屬 Implementation Detail；既有 source precision `1e-6 mm` 及所有工程 gate 不變。

Read-only evidence 已追到四個直接呼叫位置。已知高重複數據 112,766／824 是 ownership 模組直接入口，不是假定所有 nested geometry 呼叫的總數。Planning probe 另收集完整四路徑；數量與輸入型別以 [exact-input-census.json](evidence/exact-input-census.json) 為準。未建立 memo、未實作效能優化。

## 目標與非目標

- 目標：同一 root、相同已證明完整輸入的 `finite_junctions` 交點證據只求值一次；key 與查詢成本計入實際收益。
- 非目標：跨 root 找等價圖形、重用整個 polygon／body／ownership 的新結果表、改任何列舉或工程邊界。不要因轉送參數而順便重構 call graph。

## D1：最小方案與替代方案

| 方案 | 判斷 | 原因 |
|---|---|---|
| A：root-local finite_junctions | **選用** | Root 內直接 ownership 路徑本身已有約 99.3% exact repeats；不必跨 root 才取得主要已知機會 |
| B：較大 corner-candidate／多 root operation 範圍 | 不採用 | 沒有 A 必須靠跨 root 命中才值得的證據；增加 lifecycle、政策與 provenance 風險 |
| C：同時重用多個 predicates | 不採用 | 原調查的多 predicate 重複工作不能成為本次自動擴張理由；finite-only 先驗證 |

Operation 在此精確指「一個既有 exact-source group 的一次實際 ownership assessment」。不是整個 DXF 或整個 Review。所有權 root 可由多個原有限來源組成，採現有 `group_key`／handles，不重新分組。

## D2：完整 caller 與相依傳遞

| 直接呼叫點 | 原始輸入及使用方式 | root 內傳遞方式 |
|---|---|---|
| geometry `build_finite_source_graph` | `first`、`lines[j]`，交點供 `split_points.update` | 可選 junction callable；graph 建構與 BCC 不變 |
| geometry `_simple_polygon` | `first`、`edges[j]`，以 tuple truthiness 判自交 | graph 只轉送同一 callable，完整 validation 仍照跑 |
| geometry `polygon_line_parts` | `line`、polygon 的每個 `edge`，交點轉 station | 原函式仍求值；只有內部交點查詢重用 |
| ownership `_rail_terminal_evidence` | `source.line`、`edge.line`，caller 加上目前 `edge.segment_ids` | direct junction 及 `polygon_line_parts` 共用 root callable |

`polygon_contains_line → polygon_line_parts`、`anchor_end_plate_outlines → _rail_terminal_evidence`、`_subsidiary_relations → polygon_contains_line` 必須繼續轉送；`point_in_polygon` 沒有 `finite_junctions` 呼叫，不加入 memo。完整 AST caller map 見 evidence E1。

以 keyword-only 可選依賴串接，未提供時在呼叫當下使用原 `finite_junctions`；不以 import-time default 捕捉舊 binding。既有 positional API 不破壞。原 `finite_junctions(first, second)` 本體、參數與回傳不改。

這是 predicate forwarding，不是 cycle／BCC／polygon 演算法變更：迴圈、條件、生成與排序仍原樣，沒有其他 predicate 的結果 cache。原 caller 的 provenance、既有 `parts_cache`／`junction_cache`／containment cache 均不重新定義。

## D3：Exact key 與白箱證明

### 邏輯 key

`K = (root-operation namespace, stable predicate/dependency context, precision_bits, ordered_first_bits, ordered_second_bits)`。

Root namespace 與固定 binding context 由 provider 的私有生命週期隔離；表內的 physical key 為 **72 bytes**：以固定 byte order 連接 9 個 IEEE-754 binary64 原始值，順序為：

`SOURCE_PRECISION_MM, first.p0.x, first.p0.y, first.p1.x, first.p1.y, second.p0.x, second.p0.y, second.p1.x, second.p1.y`。

可用 `struct.pack('>9d', ...)` 表達，但僅對已確認 `type(value) is float` 的值使用；不是先將其他數值轉成 float。Dict hash collision 仍以完整 bytes equality 判定，不以 hash digest 單獨授權重用。

### 每項資訊如何處理

| 資訊 | 決策／理由 |
|---|---|
| 完整座標 | 8 個原 binary64 值全數保留；無 rounding、quantization、bbox 或 tolerance equality |
| Argument order | first／second 不交換；原算法使用 `interpolate(first, t)`，不假定浮點對稱性 |
| Line orientation | p0／p1 不排序；不能因 supporting line 幾何相同而合併 key |
| Signed zero | bytes 保留 `-0.0` 與 `+0.0` 差異；Python tuple 的 float equality 不足以代表 exact key |
| Precision | 原 predicate 經 `point_on_segment` 讀 **geometry 模組實際 `SOURCE_PRECISION_MM`**；不是 ownership 匯入的另一個 alias，也不是 `GeometryTolerances` |
| Policy／mode | 目前沒有其他 mode／config 參數。Code/dependency context 固定於 root provider；新增政策或 hidden context 需停止並重評，不猜 key |
| Provenance／segment identity | predicate 沒有這些參數，也不讀 body／root／source；結果只是座標。Caller 仍在每次請求後附加自己的 IDs，不能 cache caller evidence object |
| Numeric type | 只接納精確 tuple-of-tuples、每個座標為有限 built-in float；int、bool、subclass、Decimal、mutable sequence 及 nonfinite 一律執行原 predicate |

白箱依賴為 `point_on_segment → distance/math.hypot、station、interpolate`，以及原本 set／tuple／sorted／min／max 與浮點算式。沒有讀 Review、人工決策、工程高程、provenance 或可變 source model。固定 numerical precision 是已知政策相依，不是忽略的 global。

Root provider 必須持有 captured original callable／已檢查的 helper binding context，查詢前確認 binding／precision 仍符合已證明 context；至少涵蓋兩模組 predicate alias、`point_on_segment`、`distance`、`station`、`interpolate`、`math.hypot` 的變動。Precision 的 binary bits 本身也在 key。若 context 漂移、key 不可完整建構或出現未證明的實際型別，清空並停用本 root reuse，走當時原 caller 會使用的 predicate，不新增工程錯誤。Miss 後 context 不再相同時不得發布該結果到 memo。

此 guard 不是支援執行中任意改寫 Python globals 的新功能；目前沒有正式政策 setter 或這種 concurrency。若後續發現實際 hidden mutable dependency、無法可靠隔離的政策更新或不穩定原函式，須依 D8 停止，不新增全域攔截／lock framework。

## D4：Cache lifecycle 與既有 LRU

`_classify_cached` 的原有 cache-miss body 是最小 root-owned 邊界：在 graph／anchor／relations 之前建立 provider，正常返回與例外都在 `finally` 清空。不能把 provider 加入 `_classify_cached` 的參數、LRU key 或回傳 dataclass。

現有 `@lru_cache(maxsize=256)` 是既有 ownership 整體結果機制，**本案不新增、不擴充、不用它保存交點 memo，也不順手移除它**。原 LRU hit 不建立新 provider；新 memo 的 miss/hit 必須與既有 LRU hit 分開報告。

不使用 global dictionary、module persistent state、LRU、ContextVar、thread-local 或函式全域 monkeypatch 做 routing。Provider 只透過當前同步 call chain 傳遞；不可同時交給第二個 root。沒有 schema、Resume／Save／Open／DXF cache 或持久化欄位。Finally clear 也避免例外 traceback 持有非空 memo；回傳的不可變 tuple 不依賴表繼續存在。

## D5：Return、empty 與 exception safety

原回傳為 `tuple(sorted(found))`，其中 Point 來自輸入端點或新算交點。對合格 float tuple 輸入，深層也是 immutable tuple／float；可直接分享，不重排、不重建、不轉型或 deepcopy。對 int／mutable／自訂 numeric 的回傳不作分享，保留原路徑。沒有 consumer 以物件 identity 判工程語意或修改回傳；四 caller 分別迭代、update 另一個 set 或檢查 truthiness。

空 `()` 是成功結果，可存；必須用 missing sentinel／membership 區分空結果與未命中。原 predicate 拋出的例外不存、不轉成空 tuple、不改 type/message、不重試，後續同輸入仍執行原 predicate。Key 不可接納是旁路條件，不是新 validation error。

## D6：Correctness reference 與 ordering

直接使用 `tmp/corner_brace_contour_investigation/` 的 reference／root inputs。Y05 第三層 correctness payload SHA-256 為 `26c96640a5e2f4be54deb7c0ba332cf9a0c889f5a22eea7fccdebf41a110fa2e`；來源 DXF SHA-256 為 `4a0352691987370d8d7136f24c0abb4478cca776a8dca0cd145eb2ca842439d9`。完整 inventory 與校驗方式在 evidence E4。

驗收比較 final CornerBraces、candidate geometry、source handles、rail/body evidence／relationships、ownership 的所有成功與未證明狀態、ambiguity／unresolved、messages／diagnostics、provenance、deterministic ordering、每 root candidates／ownership。Reference 的 list／tuple 序列不可為比較方便排序；只沿既有 canonical projector 處理本來無序的集合／dict。排除既有 projector 已列出的 timing／cache 統計，不另排除診斷或難比較欄位。

不要覆寫 golden 以配合新結果。若 input/source/module hash 不一致，停止確認 reference 是否仍適用，不從當前新行為重錄一份使之通過。Focused 三 roots 等價之後才跑完整149 roots，最後重跑完整 workflow 的60支正式角撐、277 body evidence、60 relationship assessments、454診斷及原順序。其他三個現有對照案例沿用原 reference，確認不退步。

## D7：Benchmark 設計與驗收 gate

1. Phase 2 在任何 production 修改前固定 source/code/ref hashes、Python／OS、輸入參數、既有 ownership LRU 冷／暖狀態及原始 baseline。Raw key census 不是加速實驗。
2. 先 `1941`、`178D`、`19D4`：每種模式至少5次 paired repeats，平衡先後順序；原始 baseline、參數轉送但無 reuse、啟用 reuse 的成本可區分。Private benchmark seam／局部 test patch 不成為產品 global 開關。
3. 至少記錄 total calls、eligible unique keys、hits、misses、bypasses、actual predicate executions（包含失敗）、failed executions、empty returns、key construction／guard／lookup／insert overhead、predicate execution time、root total wall time、entries／peak memory、完整回傳比較。Timing observer 的成本另揭露；**未加逐請求計時的 wall-time run** 用來判淨收益。
4. 一般成功合格輸入應滿足 `calls = hits + misses + bypasses`、`actual executions = misses + bypasses`。有例外時同一 key 可重複 miss，不能硬宣稱 misses 等於 unique keys。No-reuse 不得產生虛構 hit。
5. 三 roots 等價且淨 wall-time 改善可重現後，才跑整個 S-BEAM；S-BEAM 通過後才跑整份 Y05 第三層辨識。依2026-11-17使用者Phase 5覆核：S-BEAM至少3組；完整workflow先2組平衡paired repeats，方向不一致或波動足以影響判斷才補第3組。這取代原先workflow一律至少3組的量測安排，不改任何正確性gate。Root/layer 與完整 workflow 範圍分開，不含 GUI 繪圖；不以149 root replay總和冒充完整 workflow。
6. 報告所有樣本、median、range／離散程度、run order、cache 狀態。只有正向差異大於可觀察重複波動，且沒有未解 focused／full-workflow regression，才宣告性能驗收通過；否則增加有理由的重測或報告未證實，不挑選有利樣本。

先前 ownership 直接入口 finite_junctions 的重複原函式工作約1.22～1.42 s／慢 root，約占各 census root 18.5～18.8%；這只是該直接入口的可重用工作，不是新 key 的淨收益，也不是所有四路徑的完整上界。十秒量級、約 S-BEAM 5～15% 的縮減僅作初始驗證假設；實測若較小仍須看可重現淨收益，不能為補 KPI 擴成 C。此前20～35%多 predicate估計不當成本次承諾。

## D8：停止條件與主要風險

- Hidden mutable/context dependency、key 不完整、return 不可安全分享，或 orientation／provenance／ordering／reference 任一不等價：停止，保留原 predicate，回報證據，不放寬 assertion。
- Lookup／guard／memory 成本抵銷收益，或 focused／完整案例反覆不能證明淨改善：停止此方案，不自動加入其他 predicates、cross-root 或 native extension。
- 其他 predicates 的任何擴張都需第一階段實測與新的明確 review；本 change 不含自動後續 phase。
- Scope 風險：可選 callable forwarding 涉及原 graph／validation helper。緩解：只改參數傳遞與唯一 predicate 執行次數，所有原迴圈／輸出順序／工程條件逐項比較。
- Reference 位於 tmp，可能被外部清理。緩解：planning evidence 已固定 index／hash；若遺失即 Blocking，先恢復原reference，不改 golden或以幾個幾何數字取代完整reference。

## Architecture Alignment

沿用既有 DXF subsystem：`recognition → ownership → geometry`，不改 dependency direction。Memo 是純幾何計算的臨時衍生 evidence，不是第二份工程 truth；原 predicate 與原來源仍是 single source of truth。Review workflow 保有人工決策、revision、confirmation、transaction ownership，無新 state；旁路獨立呼叫未提供 provider 時維持原行為。

## 相容性、遷移與回退

不新增外部依賴（僅 Python standard library）、檔案格式或 schema，無資料遷移。未來回退只撤除 private memo／forwarding；原 predicate 及 golden 始終保留。重要工程／架構 truth 不變，不預先修改長期文件；若實作意外需要改這些 truth，即依 D8 停止，不能順手擴 scope。

## Planning 狀態

產品選項 A／單一 predicate／root 範圍已決定，沒有待使用者補足的 Blocking。淨效能收益與未來 tests 屬實作驗收，不是假裝已完成。所有 implementation tasks 留待 review 後另行授權；本輪到 strict validation 即停止。
