# OpenSpec implementation verification

## 閱讀導航

- **P0 現在必讀**：本檔「驗證狀態」與「既有失敗」。
- **P1 實作前閱讀**：[實圖報告](fixture-report.md)；下表的 requirement → implementation／test 對照。
- **P2 需要時再讀**：逐來源 JSON、命令紀錄及 baseline 測試輸出；不需要閱讀 Solver implementation。

## 驗證狀態

對照本 change 的 proposal、design、3 份 delta specs：共 16 requirements、83 scenarios、27／27 tasks。實作、文件、實圖比對及 regression 問題的對應重驗已完成；本案沒有未解的新增失敗。全套初輪不是綠燈，原始結果及後續修正重驗均保留，三個原有 Y05 斷言失敗另列如下。

| 面向 | 核對內容 |
| --- | --- |
| Completeness | 27／27 tasks；16 requirements 與 83 scenarios 的既有／新增行為對照；54 項新測試及相關既有測試已執行 |
| Correctness | 固定寬度及 5／1／1 gates、maximum matching／正規化、先競爭後細部、共同 envelope／contact face、來源錯誤與 replay／cache |
| Coherence | 專用 pure recognizer → 小型 Importer adapter → 原工程 finalization；Workflow 擁有狀態，GUI／Solver 規則未擴充 |

## Requirement 對照

| Delta／Requirement | Implementation | 行為證據 |
| --- | --- | --- |
| Loose：適用範圍與來源隔離 | `importer.py` HATCH／suppression 後分流；`waler_loose_line_adapter.py`；`sources_compatible` | usage／layer／不相容高程／完整來源 scope、其他角色隔離、同幾何獨立 subject、原 block suppression suite |
| Loose：固定合理寬度與材料分離 | immutable policy、`measure_loose_line_pair` | 250／467 等號、區間外、空／RC-only／新增刪除材料、370 mm；既有 material recognition suite |
| Loose：數值邊界 | 共用投影 frame、端點／全長 spacing／crossing gate | 5／5.001、1／1.001、錯位等長、完整區間張開、旋轉／反向 |
| Loose：支持主要線完整縱向資格 | `supporting_line_is_eligible` | 20 m 對中間 1 m、兩端各 5／5.001、軸上線與短細線不加票 |
| Loose：最大基數匹配 | `match_symmetry_support`／augmenting paths | K2,2 四邊、greedy 失去 cardinality 的反例、axis 一票、重複幾何不增票 |
| Loose：完整工程正規化 | supported-set uniqueness proof、`NormalizedMatchingOutcome` | 等價多解合併；不同 supported set 阻擋；六項 tuple 各自不同均不等價；反向不改 remaining principal lines |
| Loose：對稱優先／競爭 | `_select_component` | 六線加 450 旁線選 350、六票優先四票、不同軸最高支持數平手阻擋 |
| Loose：無對稱唯一最寬 | 同一 complete competition set 內的唯一實測寬度 | 雙線無端板 450、不對稱集合、等寬競爭、獨立候選各一支 |
| Loose：先競爭再細部 | 完整 pairs／hypotheses／competition graph 建立後才 `_assign_details` | corridor 中有效 pair、較短主要候選、來源直接連通端板、歧義元件的軸線不得被交叉圍令吸收 |
| Loose：單線及剩餘來源 | source-only `ValidationMessage`，不回舊 `_candidate_from_group` | 單線／共線鏈零 Waler、未配對旁線阻擋、端板歸屬、排除／還原不產生內線圍令 |
| Loose：共同 truth／生命週期 | common facts、既有 contact-face finalization；runtime cache metadata；exact saved manual replay | 缺支撐側 provisional、同 rail 正式面及 Strut endpoints、舊政策 cache 拒絕、Material Specs 不新增 geometry identity、同高程 integration facts 重驗、memory／disk Resume 等價、人工權限不擴大 |
| Contact：完整 envelope | 新成功 provenance 的窄接入，其他 extraction routes 照舊 | 無封口成功不再被舊 contour check 覆蓋、不產生虛擬端板；原 HATCH／MLINE／POLYLINE／topology tests |
| Contact：正交 source width | 原 supporting-line separation，材料仍 downstream ±1 mm 唯一匹配 | 370 mm 不猜型號；原 W18／W19 寬度／材料／overlap、B15 ambiguity assertions 保留 |
| Topology：來源完整性 | 既有完整來源／高程 authority 先保留 scope；新 LINE gate 仍必須通過 | LINE 40 mm 被拒，POLYLINE 40 mm 原 authority 保留，root 去重不合入新散線，無跨來源補線 |
| Topology：authority 順序 | 既有 recovery 不改；散線失敗沒有 legacy fallback | 高層 ambiguity 不降級；prepared root 不被散線取代；Y29 W4／W6 改新 provenance、W7 spacing 拒絕 |
| Topology：fixtures 不意外改變 | before／after exact-source capture 與 comparison assertions | 五份圖面、46 組非 LINE facts 相同、原 suppression 全相同；逐來源量測／ownership／下游差異見實圖報告 |

最大匹配採完整 augmenting-path maximum cardinality。對初始最大匹配中的每個已配對 vertex 逐一移除再重算：若另有等基數 matching，保存不同 supported-set witness 並阻擋；若均無，任何其他最大 matching 均不能遺漏初始 supported vertex，因此支持集合唯一。外緣、ownership、remaining 與 competition 都由完整集合及候選圖推導，不讀任意 pairing 的邊次序；這是 design 允許的等價性證明，不是只取第一個 matching。

## 測試紀錄

| 命令／範圍 | 結果 |
| --- | --- |
| `python -m unittest tests.test_dxf_waler_loose_line_recognition tests.test_dxf_waler_loose_line_integration` | 54 tests passed |
| 上述兩個模組加 `test_dxf_review_items`／`test_dxf_review_application`／`test_dxf_review_settings` | [129 tests passed](focused-new-tests.txt) |
| `test_dxf_input`／`test_dxf_waler_contact_face_recognition`／`test_dxf_waler_topology_recovery`／`test_dxf_material_recognition`／`test_dxf_review_workflow`／`test_dxf_source_exclusion`／`test_dxf_waler_engineering_line_repair`／`test_dxf_waler_block_line_suppression` 加 boundary | 365 tests：364 passed；唯一 boundary error 是新測試檔 UTF-8 BOM，已修正並獨立重跑 boundary |
| `python -m unittest tests.test_dxf_module_boundaries` | 13 tests passed，包含 repository import inventory |
| elevation／CornerBrace repair／constraint sources／HATCH／Joist／OCS／recovery 相關九模組 | 253 tests passed |
| `python -m unittest tests.test_dxf_elevation_sources` | 11 tests passed |
| Y05 S14 source exclusion exact-target replay | [1 test passed](s14-replay-test.txt)；保留全部 exact-source、template、manual replay、projection equality assertions |
| `python -m unittest discover -s tests -v` | [初輪原始結果](full-regression.txt)：2967 tests，10 failures、6 errors、166 個原先宣告的 skips；耗時 1751.776 s |
| 全套失敗後的 affected modules 重驗：BIM block、Review application／settings／items、boundary、新散線兩模組、Support Design roundtrip | [317 tests](post-regression-tests.txt)：314 passed，僅下列 3 個原有 Y05 failures，沒有 errors |
| 最新 HATCH／Waler level groups／新散線兩模組 | 98 tests passed；保留原同組跨 layer HATCH evidence dedup contract，prepared root／POLYLINE 的保護不擴及此既有 HATCH 契約 |
| 最新新散線兩模組／Review application／settings／Support Design roundtrip | 86 tests passed；涵蓋 INSERT children cache 不誤判及舊 layer reference 不造成新例外 |
| `openspec validate revise-waler-loose-line-recognition --strict` | passed |

上述 Python 命令均使用 repo 的 `.venv/Scripts/python.exe`；完整 focused 命令順序依 tasks 先近後廣。過程失敗均定位修正後重跑對應測試，沒有刪除、略過測試或降低 assertions。

全套初輪的 16 個問題中，3 個是下面有原流程 baseline 的既有失敗，其餘 13 個已修正並重驗：測試檔 BOM 的 boundary parse、舊 cache 前置資料缺新政策 metadata、diagnostic inventory／中文類型、舊單線取消造成的 S14 顯示 ID 順移，以及既有 HATCH 跨 layer evidence dedup 保護。重驗採 affected modules 與原 exact-source assertions；保留初輪 log，不把它重錄為全套通過。166 個 skips 來自既有測試條件，沒有由本案新增 skip 來消除失敗。

## 既有失敗

三個 Y05 實圖測試原本就以過時 W* 名稱斷言：

1. `Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope`
2. `Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes`
3. `Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section`

Baseline 方法是在獨立測試程序僅 patch `dxf_import.importer.is_top_level_waler_line` 為 False，讓本次專用路由沒有輸入，其餘使用工作樹原先的一般 LINE grouping／fallback、原資料與原 assertions；沒有改寫 DXF、Project 或測試預期。前兩項原結果為 W13／W12，卻期待 W14／W13；第三項原結果有 W14，卻期待 W15。[六項 baseline 實圖測試](baseline-y05-tests.txt)及[額外兩項 baseline](baseline-existing-tests.txt)保留完整原始輸出；後者也證明 S14 原流程會通過。

本案不修正這三個已存在的舊 fixture 編號斷言，也不藉修改正式來源或工程幾何讓它們通過。C72 等舊自動單線取消後，當次 W* 會再順移；對應 exact-source 事實與工程端點已另行逐來源比對。這些是 regression 報告中的既有限制，不當作全套綠燈。

## Scope 與設計一致性

- production 變更限 `dxf_import` 的來源分流、pure recognition、adapter、既有 validation／saved replay 與 cache 接點；文件更新 ARCHITECTURE／DOMAIN／WORKFLOW。
- 原 50 mm 共用 endpoint tolerance、材料 ±1 mm 匹配、root／POLYLINE closure policy、其他角色及 Solver rules 不變。
- runtime cache metadata 不寫 Project／Review schema，版本仍依既有格式；完成 Project 的一般 Open／Save 不觸發新辨識。
- 未自動 sync 主規格或 archive；既有 dirty worktree 與其他 change 保留。

最終 assessment：本 change 沒有 CRITICAL／未解 implementation issue；三個既有 Y05 regression assertion failures 為已提供 baseline 的 WARNING。OpenSpec strict validation 通過。後續是否 archive 由使用者另行決定，本次沒有執行歸檔。
