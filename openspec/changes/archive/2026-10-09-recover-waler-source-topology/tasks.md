# Tasks

## 實作前閱讀

- **Task Group 1**：先讀 `proposal.md`「主要流程／不變事項」、`design.md` Decision 1、3、4、7，以及 `dxf-waler-source-topology-recovery` 的「來源範圍內的完整幾何」、「有限缺口」、「保守失敗」與「正式 fixtures 的既有 Waler source outcomes」Requirements。
- **Task Group 2**：先讀 `design.md` Decision 2、5，以及兩份 delta spec 的 authority order、provenance與modified contact-face Requirement。
- **Task Group 3**：先讀 `design.md` Decision 5、8，以及新 spec 的「既有 Review 與來源生命週期必須保持相容」與「Same-fingerprint Resume 必須保留有效人工正式化」。
- **Task Group 4**：先讀 `design.md` Decision 6，以及新 spec 的「Y29 第一層 W3、W4、W6 與 W7 必須以獨立圖面驗證」。
- **Task Group 5**：先回讀完整 proposal 的 In Scope／Out of Scope、兩份 specs 與 design Risks，確認驗證沒有把 `Y29_test.dxf` 與 `y29第一層.dxf` 混用，也沒有擴張到 Solver。

## 1. 建立純拓撲復原核心

- [x] 1.1 在 `dxf_import/models.py` 為 `GeometryTolerances` 新增尾端預設欄位 `waler_topology_recovery_gap_mm = 5.0`，並在新 package-internal `dxf_import/waler_topology_recovery.py` 定義 immutable recovery status、interpretation與 `WalerVirtualClosure`；以 import／construction unit test 驗證既有具名 tolerance 建構保持相容且新 module 未從 package root 公開。（對應 Decision 1、3；驗證具名 boundary與Architecture boundary）
- [x] 1.2 在 `dxf_import/waler_topology_recovery.py` 實作同一source scope內的rail-pair資格、兩端source-supported connector path及junction closure；只允許rail endpoint對terminal-boundary endpoint、同一open POLYLINE首尾且相鄰segment分別為rail／terminal，以及LINE-group等價corner junction；以focused tests驗證`1.5 mm`與`5.0 mm`合格、`5.000001 mm`拒絕，長邊中段投影、rail-to-rail、terminal-to-terminal、connector內部裂縫與缺少整條terminal boundary均不會被補造，且closure不修改輸入segments。（對應「有限缺口只能補足唯一外框拓撲」）
- [x] 1.3 實作boundary graph的branch／self-intersection、competing complete envelope、內部detail與canonical permutation處理；以focused tests驗證多解為`ambiguous`、branch為不合格、detail不改outer faces，以及entity order／segment direction／polyline traversal不改變幾何等價outcome。（對應 Decision 4與「多解、衝突或證據不足必須保守失敗」）
- [x] 1.4 **Production integration hard gate**：在pure recovery service尚未接入`extract_waler_envelope_facts()`前，對Y05、Y1A、`Y29_test.dxf`、`y29第一層.dxf`的所有Waler exact source identities產生before／after矩陣，逐一比較`recognized／ambiguous／unresolved`、envelope identity、outer faces與source grouping；另列出所有`unresolved → topology-recovered`來源的fixture、source handles及每個closure的WCS端點／距離。Characterization 找到W3 `19C7DB`、W4 `16A3E5／19C45E／19C493／19C619`、W6 `16A3E7／16AA74／19C33B／19C33C`與W7 `16AA71／16AA72／16AA73／19C33A`；使用者已明確接受W4、W6，因此此四來源集合為允許變更，且沒有集合外差異。若後續出現其他來源改變，立即停止、保存完整報告並交由使用者判斷，不得自行更新baseline。（對應Decision 7與全圖面outcome Requirement）

## 2. 整合 envelope authority 與下游契約

- [x] 2.0 確認Task 1.4已通過；接受集合為W3／W4／W6／W7，且沒有集合外來源變更。若後續gate結果改變，本Task Group必須重新blocked，不得接入production pipeline。
- [x] 2.1 在 `dxf_import/waler_contact_face.py` 將pure recovery接入 `extract_waler_envelope_facts()`，依qualified HATCH／MLINE、exact contour、topology recovery、既有component fallback的順序處理；以`tests/test_dxf_waler_contact_face_recognition.py`驗證較高層成功不被覆寫、recovery ambiguity不降級、not-applicable仍保留舊fallback。（對應 Decision 2與authority Requirement）
- [x] 2.2 為 `WalerEnvelopeFacts` 加入預設空tuple的typed closures，並確保recovered fact以原始rails計算axis、extent與正交`source_width`；測試virtual closure不進入`evidence_segments`、不成為outer/contact face且不改變寬度，既有fact builders、HATCH、MLINE及exact contour仍相容。（對應modified contact-face Requirement與Decision 5）
- [x] 2.3 在 `dxf_import/recognition.py` 由fact provenance投影 `recognition_method = "waler_source_topology_recovery"`、Waler dedup priority與non-blocking `WALER_TOPOLOGY_RECOVERED` detail；以pipeline tests驗證method位於`closed_outline_axis`之後、`parallel_edges_midline`之前，訊息直接使用typed closure資料，且不解除overlap、terminal identity或contact-side blockers。（對應Decision 2、5）
- [x] 2.4 驗證合法recovered envelope進入既有member-to-Waler relation、unique-first support-side與contact-face finalization，不建立recovery專用選側邏輯；測試有唯一side時選來源outer face、無side或兩側衝突時仍為既有unresolved／ambiguous。（對應`dxf-waler-contact-face-recognition` modified Requirement）

## 3. 保持 Review 與來源生命週期

- [x] 3.1 讓Review／diagnostic projection顯示exact handles、closure count、WCS endpoints與distance，但不在Presentation重新量測；以model／Review item測試驗證原始DXF endpoint、source identity與正式geometry仍只有一份truth。（對應Decision 5與provenance Requirement）
- [x] 3.2 在 `tests/test_dxf_source_exclusion.py` 或最接近的workflow test加入recovered source排除／還原案例，驗證restore由active source重新辨識且不重用stale closure／contact face；同時驗證unrelated source diagnostics保持不變。（對應lifecycle Requirement）
- [x] 3.3 補上fingerprint／Pause Resume相容測試，驗證來源改變或gap變成`> 5.0 mm`時舊recovery projection不會自動重播，且不新增Project persistence schema或migration。（對應lifecycle Requirement與Backward Compatibility）
- [x] 3.4 先以characterization tests固定目前兩條Resume路徑：matching `initial_world_result`的warm Resume略過recognition／replay；cold same-fingerprint Resume先fresh recognition再replay saved manual overrides。接著依Decision 8實作：fresh result即使是`formal/automatic`，只要saved `manual_repair` exact-source-matched、未排除且重新驗證有效，就保留為最終`formal/manual_repair`；Review顯示「此圍令現已可自動辨識；目前仍保留先前人工正式化結果」的非阻擋提示。測試同時覆蓋invalid geometry→needs review、excluded→disabled、fingerprint mismatch拒絕Resume，以及warm Resume沒有fresh fact時不虛構提示。（對應manual repair Requirement）

## 4. 驗證 Y29 第一層 production fixture

- [x] 4.1 在最接近的DXF production regression test中使用 `tests/sample_dxf_assets.py::Y29_FIRST_FLOOR_DXF_PATH`及已成立的Y29第一層layer-role mapping，以exact source handles定位構件；先驗證測試確實載入`y29第一層.dxf`而非`Y29_test.dxf`。（對應Decision 6與fixture isolation Scenario）
- [x] 4.2 新增W3 source `19C7DB` regression，驗證首點`(1391891.246779215, 320129.980719513)`相鄰左側端板、尾點`(1391891.000000000, 320130.000000000)`相鄰上方長邊，`0.247531246839 mm`缺口位於左上corner junction而非長邊中段；再驗證其形成唯一recovered envelope、保留source identity，且不再只因該gap出現`WALER_ENVELOPE_UNRESOLVED`。（對應Y29 W3與open-polyline corner Scenarios）
- [x] 4.3 新增W4 sources `16A3E5`、`19C45E`、`19C493`、`19C619`、W6 sources `16A3E7`、`16AA74`、`19C33B`、`19C33C`與W7 sources `16AA71`、`16AA72`、`16AA73`、`19C33A` regression；驗證各自的junction gaps形成唯一recovered envelope、closure provenance正確，且不再只因這些gap出現`WALER_ENVELOPE_UNRESOLVED`。（對應Y29 W4／W6／W7 Scenarios）
- [x] 4.4 同時載入 `Y29_test.dxf` 與 `y29第一層.dxf`，以path／fingerprint／exact handles驗證兩份fixture與預期結果互不覆寫；不得只以W3／W4／W6／W7顯示編號比對。（對應「Y29 test fixture 不被替換」Scenario）

## 5. 文件與完整驗證

- [x] 5.1 實作驗證完成後，僅在long-term truth確實成立時更新 `docs/DOMAIN.md` 的DXF recognition boundary，記錄Waler topology recovery屬Engineering Policy／recognition tuning且不影響Solver；確認 `docs/ARCHITECTURE.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md`無行為變更則不修改。（對應proposal的Architecture／Domain／Workflow影響）
- [x] 5.2 執行focused tests：`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_topology_recovery tests.test_dxf_waler_contact_face_recognition -v`，確認boundary、authority、width與contact-face行為全部通過。
- [x] 5.3 執行相關DXF regression：`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_input tests.test_dxf_hatch_waler_recognition tests.test_dxf_bim_block_recognition tests.test_dxf_source_exclusion tests.test_dxf_source_exclusion_fixture_regression tests.test_dxf_waler_engineering_line_repair -v`，確認Y1A、Y05、`Y29_test.dxf`、HATCH、BIM、manual-repair replay precedence與Review提示沒有回歸；`ES-圍令RC → 圍令`的scope外mapping expectation mismatch依使用者決定先忽略。
- [x] 5.4 執行完整test suite：`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；完整suite已完成，change內失敗已修正，剩餘`ES-圍令RC → 圍令`的scope外既有失敗由使用者明確接受為暫不處理的known exception，不宣稱完整suite全綠。
- [x] 5.5 執行 `openspec validate recover-waler-source-topology --strict`，再依 `$openspec-verify-change` 對照proposal、兩份specs、design與tasks完成implementation verification；所有未完成task、spec mismatch或known failure必須先處理或回報，不得直接archive。

## Verification note

- Focused topology／contact-face tests通過。
- 相關DXF regression與完整suite均已執行；完整suite共`1835` tests，最初有2 failures，其中本change新增diagnostic catalog未登錄已修正並以targeted test驗證通過。
- 尚餘1個scope外既有失敗：`tests.test_dxf_input.DXFInputRecognitionTests.test_layer_defaults_are_scoped_by_project_code_and_saved_selection_wins`。目前working tree中Y29第一層mapping已含`ES-圍令RC: 圍令`，該測試的expected mapping尚未包含此使用者既有變更。使用者於2026-10-09明確指示先忽略；本change不修改該mapping或測試，並將此保留為已接受的known exception，不再視為本change完成阻礙。

