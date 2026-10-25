# Tasks

## 實作前閱讀

| Task group | 開始前必讀 | 本組先不用讀 |
| --- | --- | --- |
| 1. Identity 與 90-code catalog 基線 | `proposal.md`「不變事項」、「Apply 前提」；`design.md` Decision 1、2、6、7 | UI 版面細節 |
| 2. 既有資料重用 | `design.md` Decision 3 的 Strut／Waler REUSE 列；工程資料 spec「診斷說明」 | Corner Brace |
| 3. 既有 helper 顯示重算 | `design.md` Decision 3、5；工程資料 spec「顯示重算」 | 中文 token catalog |
| 4. Corner Brace typed evaluation | `design.md` Decision 3、6；工程資料 spec「角撐診斷」 | 雙路支撐資格規則 |
| 5. Review UI 與雙路支撐 | `design.md` Decision 6、7；兩份 delta spec 的中文／單位 scenarios | recognition 幾何實作細節 |
| 6. 整合驗證 | `proposal.md` In Scope／Out of Scope；`design.md` Architecture Alignment、Persistence、Risks；兩份 delta spec 全文 | Solver 文件與測試（本案不改 Solver） |

本 change 已明確禁止通用 `DiagnosticDisplayContext`，也不實作 code-specific context。任何 task 都不得增刪、重排或正規化既有診斷的 `source_handles`／`member_ids`，不得解析任意 message 字串取得 identity，不得新增 durable diagnostic schema。若 legacy Strut exact terminal／historical distance ranking 或其他顯示事實無法安全重建，使用保守文案並回報，不得擴張 scope。

## 1. Identity、訊息序列與 90-code 基線

- [x] 1.1 在 `tests/test_dxf_review_items.py` 與覆蓋各診斷 producer 的 fixture tests 建立 change 前基線，逐筆保存完整訊息序列與 `(severity, code, role, source_handles, member_ids)`；先執行 `.venv\Scripts\python.exe -m unittest tests.test_dxf_review_items -v`，確認相同輸入可重現。
- [x] 1.2 在 `tests/test_dxf_waler_engineering_line_repair.py`、`tests/test_dxf_source_exclusion.py`、`tests/test_dxf_review_confirmation.py`、`tests/test_dxf_review_items.py` 增加 contract tests，鎖定 exact-identity allowlist、來源排除／shared-owner conflict、confirmation identity／signature、ProblemRecord／ReviewItem ownership；候選顯示不得改變 source identity 或 problem owner。
- [x] 1.3 鎖定 producer inventory 恰為 90、三分類互斥且聯集完整、所有 formatter／中文類型齊全；保存每個 code 的 change 前 description-source class，驗證只有 `CORNER_BRACE_CONNECTION_INVALID` 可依 Task 4 由 PRESERVE 移至 FORMATTER，其餘 89 codes 不得換類；`WALER_TOPOLOGY_RECOVERED` 與 `WALER_MANUAL_REPAIR_PRESERVED_AUTO_RECOGNIZABLE` 必須維持 PRESERVE。
- [x] 1.4 加入 architecture／contract assertion，確認本 change 沒有通用 `DiagnosticDisplayContext` 型別、跨 pipeline sidecar、serialization 欄位或把 display candidates 寫入 message identity 的路徑。

## 2. 重用既有 structured data 與 producer evidence

- [x] 2.1 以 `Strut.terminal_topology` 建立 authoritative Strut terminal／competing Waler 顯示資料；legacy Strut 只使用現有 candidate／adopted Waler facts。測試 warning 已暫採與 blocking 未連接語意，並確認缺少 exact terminal／historical ranking 時安全 fallback，不新增 context。
- [x] 2.2 更新 `AMBIGUOUS_WALER_CONNECTION` 與 `AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION` formatter，使其消費上述 structured projection；驗證候選、端別、暫採或未連接語意正確，且所有 message identity 與正式連接完全不變。
- [x] 2.3 對 `WALER_COMPETING_SIDE_EVIDENCE_IGNORED` 重用 producer 已保存的 adopted／ignored message，以及 current Waler contact face／engineering-line authority；若需改善 producer 用語，直接產生清楚中文而不解析 message 取 identity。測試人工 authority、winner／ignored outcome與訊息 identity 不變。

## 3. 使用既有 helper 的唯讀 display recomputation

- [x] 3.1 為 authoritative Strut 顯示距離／projection 建立 application／recognition 層 immutable projector，重用 `_direct_terminal_candidates()`、`build_member_terminal_evidence()`／`_resolve_waler_contact_geometry()` 的既有演算法與相同 effective tolerances；formatter 不做幾何。測試 deterministic、與原 producer 計算一致、無 winner commit與無 state mutation。
- [x] 3.2 對 `AMBIGUOUS_COMPONENT_ASSOCIATION` 重用 `column_association_options()`、`ambiguous_column_repair_options()`、`plan_column_association_repair()` 取得 candidate／selected Supports；測試顯示正式 ID與距離關係、人工選擇最高 authority、正式 association與 identity 不變。
- [x] 3.3 僅在需要 current active facts 時，重用 `extract_waler_envelope_facts()`、`build_member_terminal_evidence()`、`resolve_waler_contact_faces()`、`find_significant_waler_overlaps()`、`find_waler_overlap_competitions()` 建立 overlap projection；測試不得重播 producer-time history、重新選 winner或覆蓋人工正式化。
- [x] 3.4 為所有 recomputation 加入相同 geometry／immutable context／effective `GeometryTolerances` 的前置檢查；缺一時走安全 fallback。測試不得用 default／新 tolerance 近似原診斷，且所有 projector 呼叫前後 result、messages、formal／provisional state與人工決定 deep-equal。

## 4. Corner Brace initial failure typed evaluation 與 formatter

- [x] 4.1 在 `tests/test_dxf_waler_contact_adjustment.py` 與 `tests/test_dxf_corner_brace_repair.py` 建立五種 initial failure 案例：無合格配對、runner-up 在 ambiguity delta 內、選中 Strut／Waler 零長度、hole station 超界、fixed length 非有限或小於等於零；先鎖定既有 `build_corner_brace_connections(result, tolerances)` 的判定與 deterministic 順序。
- [x] 4.2 從既有 `build_corner_brace_connections()` 抽出或暴露共用 typed initial connection evaluation，由原流程與 display projector 共用；不得在 formatter 複製配對／距離／孔位規則。測試相同 tolerances、相同結果、無 state mutation。
- [x] 4.3 只對訊息序列中已存在且可對應 initial evaluation 的 `CORNER_BRACE_CONNECTION_INVALID` 建立五類說明；不得因 evaluation 產生、加入、刪除或重排 diagnostic。對 `plan_waler_contact_adjustment()` 等其他同 code producer 的 unbound nearby、missing relation、baseline drift、adjusted hole overflow 保留 producer message或安全 fallback，並加入誤分類測試。
- [x] 4.4 typed evaluation 與 fallback 完成後，將 `CORNER_BRACE_CONNECTION_INVALID` 由 `PRESERVE_MESSAGE_CODES` 移至 `FORMATTER_DESCRIPTION_CODES`；驗證 catalog 仍為 90 codes、只有此 code 換類、相關構件可定位且 message identity／序列完全不變。

## 5. 一般 Review UI、單位與雙路支撐中文提示

- [x] 5.1 修正 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER` producer 文字，使距離固定顯示 `mm`；測試數值精度與判定值不變、單位不重複，且該 code 維持 PRESERVE。
- [x] 5.2 在 `dxf_import/dialog.py` 的辨識 warning 顯示路徑加入受控中文 token catalog 與安全 fallback；驗證 `DUPLICATED_COMPONENT` 顯示中文、未知 token 不回顯原值、相關 warnings／diagnostics identity 不變。
- [x] 5.3 將選取問題明細的人類可讀分類欄名由「代碼」改為「類型」；在 `tests/test_dxf_review_layout.py` 驗證未新增 raw diagnostic code 欄位。
- [x] 5.4 移除驗證總覽對 `BEAM_NOT_ASSOCIATED` 的硬編碼 error 投影，改用 canonical warning severity；驗證清單與總覽皆為 warning，且 `can_import`、按鈕 gating與 message identity 不變。
- [x] 5.5 在 `tests/test_double_support.py` 加入待確認、不合格、非阻擋提醒及未知原因案例；最小調整雙路支撐狀態／摘要／詳細原因投影，只讀既有 candidate outcome／qualification issues，顯示「起點／終點」與定位資訊，不顯示 raw code／token。
- [x] 5.6 執行 `.venv\Scripts\python.exe -m unittest tests.test_double_support -v`，驗證 eligibility、candidate state、accepted outcome、使用者確認資料、issue source identities及相關診斷 identity 完全不變。

## 6. 整合與規格驗證

- [x] 6.1 比較 Task 1.1 基線與完成後所有 fixtures；完整訊息數量／順序及每筆 `(severity, code, role, source_handles, member_ids)` 必須完全相同，任何差異都失敗，不得更新 golden snapshot 規避。
- [x] 6.2 執行 focused regression：`.venv\Scripts\python.exe -m unittest tests.test_dxf_review_items tests.test_dxf_waler_engineering_line_repair tests.test_dxf_source_exclusion tests.test_dxf_review_confirmation tests.test_dxf_input tests.test_dxf_review_layout tests.test_double_support tests.test_dxf_waler_contact_adjustment tests.test_dxf_corner_brace_repair tests.test_dxf_waler_contact_face_recognition -v`。2026-10-10 驗證共 529 項，除既有 Y29 第一層 layer mapping expected dict 不一致外其餘 528 項通過；使用者明確指示該外部失敗不納入本 change。
- [x] 6.3 執行 `.venv\Scripts\python.exe -m unittest tests.test_dxf_module_boundaries -v` 與 `.venv\Scripts\python.exe -m unittest discover -s tests -v`；確認 architecture boundary、既有 DXF 流程及非 DXF 功能沒有 regression。Boundary 13/13 通過；完整 regression 共 1883 項，1881 通過、1 skipped，唯一失敗為 Task 6.2 已記錄且由使用者排除的既有 mapping expected dict 不一致。
- [x] 6.4 檢查最終 diff、serialization、Pause／Resume與 confirmation round-trip，確認沒有通用／code-specific context、durable schema、Project／Solver／export contract、source exclusion identity、ReviewItem ownership或人工 authority 的非預期變更。
- [x] 6.5 使用 `$openspec-verify-change` 對照 proposal、Design Decision 1～7、兩份 delta specs與本 checklist，並執行 `openspec validate enrich-dxf-review-diagnostic-details --strict`；兩項均通過後才可 archive。
