# Tasks

## 實作前閱讀與閱讀導航

P0 現在必讀：[proposal](proposal.md)「快速摘要／不變事項」、[design](design.md) D1／D3／D4、本檔各 phase gate。其他段落可依下表在開始該階段前閱讀；Planning／Apply／Phase 5 均已獲核准。最新完成狀態見本檔末節；本輪完成後停止等待 review，不自動 archive。

| Task group | P1 實作前閱讀 | P2 需要時再讀 |
|---|---|---|
| Phase 1 | proposal In/Out Scope；design D2–D5；delta R1、R2、R5 | evidence E1–E3 |
| Phase 2 | proposal 不變事項；design D5–D7；delta R3、R4、R6 | evidence E4 |
| Phase 3 | proposal Impact；design D2–D5；delta R1–R5 | evidence E1 |
| Phase 4 | proposal 目標；design D6–D8；delta R3、R6、R7 | evidence E3 |
| Phase 5 | proposal 不變事項；design D6–D8；delta R3、R4、R6 | 原主規格 engineering scenarios |
| Phase 6 | proposal 全 scope；design D8／Architecture Alignment；delta R7 | workflow §5.2、evidence E5 |

Delta：[spec](specs/dxf-corner-brace-end-plate-ownership/spec.md)。Evidence：[README](evidence/README.md)。Design 沒有待決產品選項；淨效能是後續實測 gate，不當成已證實。

## 1. Phase 1：凍結白箱 caller／key／return contract

- [x] 1.1 對照 planning caller-map 與當前 geometry／ownership 兩模組，確認四個直接 caller 和所有轉送鏈、原 provenance 附加位置；以 source hash 與逐 caller contract 表驗證沒有新增 hidden context，否則停止（R1、R4、R5；D2）。
- [x] 1.2 固定 72-byte ordered binary64 key、built-in finite float／tuple admission 與 precision／binding guard；交付完整輸入相依表，逐項證明 signed zero、argument order、orientation、ULP、precision 不合併，未知輸入走原 predicate（R1、R5；D3）。
- [x] 1.3 核對四 caller 不修改或依賴回傳 identity；以 immutable／empty／exception contract 清單及原 consumer source 驗證可直接分享成功 tuple、不得記憶例外。任一不成立停止，不擴其他 predicates（R3、R7；D5）。

## 2. Phase 2：建立等價測試與未修改 baseline

- [x] 2.1 在 focused test／benchmark helper 接入既存 canonical projector 與三 root inputs，不覆寫 golden；驗證 reference inventory hashes、全部 per-root candidates／ownership 與有序欄位相等，僅排除既定 timing/cache metadata（R3、R4；D6）。
- [x] 2.2 在對應 geometry／ownership 測試加入 key 與 return contract cases：四 caller、orientation／swap／signed zero／ULP／precision、unsupported types、空結果、原例外及當前 caller provenance；先用原 predicate 固定預期，再驗證新 provider 的每項行為（R1、R3–R5；D3、D5）。
- [x] 2.3 建立私有 focused benchmark seam 與生命周期測試框架；在 production 修改前保存三 roots 至少五次 balanced baseline、環境與 hash、原 LRU 狀態，驗證 success／exception 清空、root 隔離及 metrics 恆等式。原始 baseline 與未來 forwarding-only／reuse 模式須可分辨，不加入產品 global 開關（R2、R6；D4、D7）。

## 3. Phase 3：只實作 finite_junctions ephemeral reuse

- [x] 3.1 在 corner_brace_end_plate_geometry.py 新增私有 root-owned provider，原 predicate 本體不改；以 2.2 測試驗證完整 bytes key、guard／bypass、missing sentinel、深不可變成功值與非 memoized exceptions，未知相依即停止（R1、R3、R5；D3、D5）。
- [x] 3.2 在 geometry／ownership 的 D2 caller chain 增加可選 keyword-only callable forwarding；以四 caller 測試及無 provider regression 驗證原 API、迴圈、順序、contours 和 caller provenance 不變，不保存 polygon_line_parts／point_in_polygon 的結果（R1、R3、R4；D2）。
- [x] 3.3 在既有 _classify_cached miss body 建立 provider 並 finally clear，不改既有 LRU contract；執行隔離／例外／LRU-hit 測試，驗證 memo 不進入 model、key、回傳或 persistence，第二 root 沒有前次 hits（R2；D4）。

## 4. Phase 4：最慢 roots 等價與淨收益 gate

- [x] 4.1 用 1941、178D、19D4 逐 root exact 比較完整 candidates／ownership reference；focused 任一欄位或 ordering 不等即停止，以 machine-readable diff 及零差異摘要驗證（R3、R4；D6）。
- [x] 4.2 三模式各至少五次 paired repeats，交付 calls／unique keys／hits／misses／bypasses／actual executions／失敗與空值、lookup 全成本、predicate time、root wall、memory 和 LRU 狀態；用無逐請求計時的 raw samples 判定淨收益超過觀察波動。無法證明即停止，不加其他 cache（R6、R7；D7–D8）。

## 5. Phase 5：完整 S-BEAM 與 workflow gate

- [x] 5.1 只在 Phase 4 通過後測完整 Y05 第三層 S-BEAM，至少三組 paired runs；比對149 roots 的完整 candidates／ownership、contours／hypotheses／來源及順序，交付 exact diff、raw wall samples 和統計，不以 roots 加總冒充 workflow（R3、R4、R6；D6–D7）。
- [x] 5.2 只在 5.1 通過後重跑完整 Y05 第三層辨識；依2026-11-17使用者覆核先兩組平衡配對，若方向不一致或波動足以影響判斷才補第三組。比對60 final braces、277 body evidence、60 relationships、454 diagnostics 及全部 canonical 內容／順序，驗證人工決策與 Workflow ownership 不變；完整 wall 無未解 regression 才通過（R3、R4、R6；D6–D7）。

## 6. Phase 6：Regression、報告與 implementation verification

- [x] 6.1 執行 tests/test_dxf_corner_brace_end_plate_ownership.py、tests/test_corner_brace_recognition_evidence.py、tests/test_dxf_corner_brace_occluded_recognition.py、tests/test_dxf_corner_brace_repair.py 及新增 focused 測試；用既存 Y05 第一層／Y29／Y1A reference 驗證跨案例不退步，依實際 helper 結構影響執行現有 architecture boundary checks，保存命令與結果（R3–R5、R7）。
- [x] 6.2 交付 performance report：全部樣本、observer 開銷、三個 benchmark 範圍、淨收益與風險／stop gate 結論；核對 source/reference hashes、未修改 golden、未新增其他 predicate reuse 或工程規則。若發現 long-term Architecture／Domain／Workflow truth 真的需要變更，停止回 review，不在本案順手改文件（R6、R7；D8）。
- [x] 6.3 對照 proposal、design、delta 和本 tasks 執行 OpenSpec implementation verification，交付 requirement-to-test 對照及 remaining gaps；執行 openspec validate optimize-corner-brace-end-plate-evidence-reuse --strict，嚴格通過且所有 safety／equivalence／performance gates 有證據才宣告完成，不自行 archive 或擴 scope（R1–R7）。


## 2026-11-17 Focused verification 狀態

前輪保守 range gate 的停止紀錄與9.760535 s原始樣本保留。本輪依使用者核准，補齊正式provider runtime metrics、每模式12次平衡配對及低干擾GC／CPU觀察，未修改production、tests或工程規則。

三 roots 各12/12 pairs較快、canonical serialization全等價；actual executions下降96.84%～97.12%，改善高於一般baseline波動。完成2.3及4.2，合計12/16 tasks；建議Continue進Phase 5，但**本輪停止等待使用者確認，沒有執行5.1／5.2、完整Y05或archive**。不使用disjoint min/max作唯一gate，不設百分比KPI。

證據：`tmp/corner_brace_contour_investigation/evidence_reuse/focused_reverification/report.md`、`decision.json`、`runtime-metrics.json`、`wall-samples.json`、`summary.json`、`lookup-cost.json`。舊outlier仍未歸因；192個既有regression不因量測重跑或修改assertions。

## 2026-11-17 Phase 5／6 完成狀態

使用者已核准進入Phase 5。S-BEAM三組全部改善；完整Y05依核准方式兩組皆改善，baseline波動未影響判斷，無需第三組。149 roots／28,610 contours／442 hypotheses／441 raw candidates、所有ownership／來源／ordering皆exact；完整payload hash與golden一致，60 braces／277 evidence／60 relationships／454 diagnostics不變。

Runtime：4,766,591 calls、4,283,157 hits、483,434 misses／executions、0 bypass／failure；149 root memos全部清空。192 tests既有pass紀錄以相同正式source hashes沿用，本輪另完成161 control roots exact regression，不改assertions。

證據：`tmp/corner_brace_contour_investigation/evidence_reuse/phase5/report.md`、各samples／summary／runtime metrics／scope audit與[implementation verification](evidence/implementation-verification.md)。建議Keep；完成strict與implementation verification後停止review，不archive。前述focused節保留為當時的歷史狀態。


最終驗證：16/16 tasks完成，strict validation與implementation verification通過，Critical／Warning／Blocking均0；具備archive條件，停止等待review，沒有自動archive。
