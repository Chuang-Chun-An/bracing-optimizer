## 實作前閱讀

| 分級／開始時機 | 必讀文件與段落 | 用途 |
| --- | --- | --- |
| P0 現在必讀／全部工作 | [proposal.md](proposal.md)「快速摘要」、「主要流程」、「In Scope／Out of Scope」 | 確認只實作用途預選 |
| P0 現在必讀／第 1 組 | [design.md](design.md) D1、D4；[新規格](specs/dxf-layer-name-preselection/spec.md)「中文名稱由左至右決定通用預選」、「通用預選不得推測圖層內容或圍令層別」 | 固定詞表與最左側規則 |
| P0 現在必讀／第 2 組 | design D2、D3；新規格「預選必須保留已保存設定與案例對照優先權」 | 初值入口及分類優先權 |
| P1 實作前閱讀／第 3 組 | design「驗證設計」、「相容性與部署」；新規格「預選結果必須可手動修正並沿用既有保存流程」；[分組差異規格](specs/dxf-waler-level-groups/spec.md) | 續作相容、文件與最終回歸 |
| P2 需要時再讀 | `docs/ARCHITECTURE.md` §4／§6；`docs/WORKFLOW.md` §5.2；現有分組主規格的來源生命週期條款 | 檢查模組責任與既有保存行為 |

可先跳過 Solver、材料、圍令拓撲與 Preview 專用規格。規劃文件已完成不代表下列實作完成；本清單初始全部未勾選。

規劃補強階段只調整 planning artifacts；下列 production tests、文件更新及 implementation verification 由 apply 階段逐項執行，勾選以實際完成與驗證結果為準。

## 1. 實作純中文名稱規則

- [x] 1.1 在 `dxf_import/layer_roles.py` 新增單一固定中文關鍵字表與具型別標註的純名稱推測函式，回傳既有用途 token 或無匹配；以原始名稱 literal lookup 實作最左起點優先、同起點才取較長完整詞、同起點同長度不同 usage 明確拒絕。於 `tests/test_dxf_layer_name_preselection.py` 加入 spec 全部關鍵字／同義字、前後中文字／數字／符號、`ES-圍令H350x350` 命中及 `圍 令`／`圍　令`／`围令`／`圍-令`／`圍伶` 不命中的表格案例；確認不做 strip identity 重定義、Unicode／空白／字母／拼字 normalization 或 fuzzy matching，執行 `python -m unittest tests.test_dxf_layer_name_preselection -v` 通過。（D1；中文名稱 Requirement）
- [x] 1.2 在同一測試模組保留 `支撐_大斜撐`／`大斜撐_支撐`、`軸線_圍令`／`圍令_軸線`、重複詞、`壓梁_托梁`／`托樑_壓樑`、`圍令背填`／`圍令標註`、`第二層圍令`／`圍令L2`、`WALER`／`S-BEAM` 及無匹配／空名稱；另以可注入私有 pure helper／validator 的最小 keyword fixture 驗證同 start 才選 longer exact keyword、左側短詞勝過右側長詞、same index + same length + different usage 明確 policy conflict，以及反轉 insertion order 結果／拒絕一致。衝突 fixture 在折疊成 dict 前驗證，不把假 keyword 加入 production 詞表、不新增 registry UI、Review blocker 或 persistence state；確認現有詞表結果不變，執行 focused tests 通過。（D1、D4；中文名稱及內容／層別 Requirements）

## 2. 接入既有圖層初值入口

- [x] 2.1 在 `DXFImportDialog._initial_layer_use()` 接上可合法恢復的 saved → 明確案例對照 → 名稱推測 → 忽略，依 key 存在性停止 lookup，不依 value truthiness、是否非 ignore、label 是否非空或是否為 engineering role，label 重用 `USAGE_LABELS`；在 `tests/test_dxf_input.py` 驗證 saved `ES-圍令背填 = ignore`／`waler_secondary`、Y29 同名 auxiliary 例外及測試用案例明確 ignore，並以 inference spy 或等價觀測確認這些明確設定不向下呼叫名稱推測，不僅檢查結果；非法值維持原驗證，執行新增 focused cases 與原案例預設測試通過。（D2；優先權 Requirement）
- [x] 2.2 在 `tests/test_dxf_input.py` 驗證 Y29 case mapping 未列 `新增-托樑` 時預選托梁、未知檔案 `ES-圍令背填` 為第一層而 `S-BEAM` 忽略且不借表，並保留部分 saved classification、既有 `layer_assignments` 相容恢復及禁止恢復舊來源時的初值；補 case layer-name identity 回歸條件，確認空白／Unicode／字母大小寫差異的 key 查找完全沿原 contract，不新增 key normalization、case folding、aliasing 或 canonicalization。保留既有檔名／專案代碼選表與 Y05 第三層測試，不修改 `default_layer_mapping_for_file()` 或 importer 案例表，執行該模組測試通過。（D2；優先權 Requirement 及分組 MODIFIED Requirement）
- [x] 2.3 驗證名稱預選只出現在初始化路徑，以臨時產生的新案 DXF 及既有 Dialog／Workflow 測試工具，涵蓋手動將 `圍令背填` 改成輔助線，以及改成忽略／第二層後刷新與重新辨識仍採用當前選擇；加入最少必要整合案例並執行通過，不新增重複推測的 refresh hook。（D3；手動修正與保存 Requirement）

## 3. 驗證保存相容、文件與完整交付

- [x] 3.1 在現有 `tests/test_dxf_waler_level_groups.py`／`tests/test_dxf_review_workflow.py` 測試工具上補充最小通用預選後人工覆寫的序列化及 Resume 案例，涵蓋輔助線、忽略及第二層；驗證 source classification 原值保留、版本／欄位未新增，並維持既有來源不符與非法分類驗證，執行相關 focused tests 通過。（D3；手動修正與保存 Requirement）
- [x] 3.2 實作測試通過後更新 `docs/WORKFLOW.md` §5.2：補上逐圖層優先序、通用背填例子與最左側中文預選，調整 Y05 第三層「其餘圖層忽略」為通用未命中才忽略，確認 `0`／`I-WALL` 仍忽略；逐項對照 proposal、D4 及兩份 spec，確保未宣稱幾何或 Solver 規則改變。（D4；流程文件交付）
- [x] 3.3 完成使用者核准的 `review_workflow.py` 快取 identity 最小補修：欄位確實變更才 replace，相等的關聯重建保留原結果，並在 `tests/test_dxf_waler_level_groups.py` 驗證各欄實際變更仍採用、無變更則保留 identity，不更動原 assertion。使用 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_layer_name_preselection tests.test_dxf_input tests.test_dxf_waler_level_groups tests.test_dxf_review_workflow tests.test_dxf_review_settings tests.test_dxf_review_recovery tests.test_dxf_module_boundaries -v` 執行最終相關回歸，確認通用規則、案例對照、保存續作及架構邊界通過；記錄執行結果與任何既有失敗，不能刪測試或降低 assertion。（D1～D4，D3 核准補修；整體驗收）
- [x] 3.4 執行 `openspec validate add-dxf-chinese-layer-preselection --strict`，再依 `openspec-verify-change` 對照兩份 spec、design 及每項 task 檢查實作完整度，確認修改限於用途預選、使用者核准的快取 identity 補修、直接測試與上述流程文件，回報驗證與已知限制；此 task 不自動 archive 或同步 main specs。（OpenSpec implementation verification）

## Apply 驗證紀錄（2026-11-05）

- 進度 7/9；Tasks 1.1～3.2 已完成，3.3 最終回歸及 3.4 整體驗收仍未通過，不將既有失敗當成成功或核准例外。
- 純名稱測試 7 個通過；圖層初值與案例 focused tests 7 個通過；`tests.test_dxf_input` 全模組 75 個通過。
- 新增的實際 Tk Dialog 初始化／refresh／re-recognition／Pause／JSON round-trip／磁碟及快取 Resume 整合測試 3 個實際執行通過。沙箱內 Tcl 初始化受限而會 skip，因此已在沙箱外完成這些整合測試及最終回歸，沒有把 skip 當成通過。
- 指定 7 個模組的最終回歸共 223 個測試，222 個通過、1 個失敗，無 skipped；紀錄位於 `tmp/preselection-final-regression.log`。
- 唯一失敗：`tests.test_dxf_waler_level_groups.WalerLevelGroupTests.test_state_roundtrip_disk_cache_and_reject_wrong_usage_cache` 第 201 行的 `assertIs(cached.world_result, workflow.world_result)`。以記憶體 patch 還原舊預選入口後，單獨執行仍有同一個失敗，且新名稱 inference 呼叫數為 0；診斷不修改任何來源檔。
- 目前 `DXFReviewWorkflow._rebuild_derived_state()` 對 manual double-support fields 無條件呼叫 `replace()`，會更換 result identity。此為本次未修改的既有流程，不能為使回歸變綠而刪除或降低 assertion，亦不在未確認 scope 前順便修正。
- `openspec validate add-dxf-chinese-layer-preselection --strict` 通過；本次修改檔的 `git diff --check` 無 whitespace error。
- 已核對 5 項 Requirements、29 個 Scenarios 與 D1～D4：中文 literal／最左側及同起點長詞、policy conflict、保存與案例明確設定優先權、原 layer identity、僅初始化、手動覆寫及分類 round-trip 均有實作／測試依據。整體 verification 仍受上述既有回歸失敗阻擋，尚未完成。
- 本次 production 修改只有 `layer_roles.py` 與 Dialog 初值入口；直接測試及 `docs/WORKFLOW.md` 同步更新，未修改 importer 案例表、Review workflow、主規格、其他 change、schema、Domain、Solver 或 DXF assets，未 sync 或 archive。
- 上述暫停後，使用者以「請修正」核准快取 identity 最小補修。修正限制於 `review_workflow.py` 的重建結果採用條件，原快取 assertion 保留；圍令分組 focused tests 21 個已通過，包含逐欄變更／無變更及相等關聯重建的新增驗證。最終回歸與驗收結果續記於下方。

### 補修後最終驗收

- 最終進度 9/9，無 Blocking 或待決事項；未 sync 或 archive。
- `review_workflow.py`：只有 manual double-support 欄位確實變更時 replace；關聯重建後逐一比較所有 dataclass fields（含 `compare=False` metadata），只有實際資料變更才採用新結果，否則保留原快取物件。未更動關聯服務、辨識／雙路工程規則或保存格式。
- 原 `assertIs(cached.world_result, workflow.world_result)` 原樣保留並通過；新增逐欄更新／不更新與 metadata 保留測試，圍令分組 focused tests 最終 22 個全部通過。
- 指定 7 個 DXF 模組的最終回歸：225 個全部通過，0 failures／errors／skipped，225.318 秒；包含實際 Tk 整合與 DXF boundary tests。紀錄：`tmp/preselection-verified-regression.log`。
- 另針對此次快取補修執行 `tests.test_dxf_manual_double_support` 及 `tests.test_double_support`：87 個全部通過，0 failures／errors／skipped，165.329 秒；只驗證其他模組，未修改其工程政策。紀錄：`tmp/preselection-verified-pair-regression.log`。
- `openspec validate add-dxf-chinese-layer-preselection --strict` 通過，修改檔 whitespace 檢查通過。

| 實作核對面向 | 結論與證據 |
| --- | --- |
| Completeness | 9/9 tasks 完成；5 項 Requirements、29 個 Scenarios 已逐項核對。 |
| Correctness | `layer_roles.py` 的 literal／排序／policy validation、Dialog 的逐 key 優先序、純名稱與初值測試、實際 Dialog 的人工修改及 Pause／Resume 測試，涵蓋四項新規格；既有案例／分組回歸涵蓋 MODIFIED Requirement。工程辨識仍沿原流程。 |
| Coherence | D1～D4 與核准的 D3 快取補修均有實作依據；inference 只有 Dialog 初始化一個 production 呼叫入口，沒有刷新重套、第二份分類狀態或 schema 變更。 |

Critical／Warning／Suggestion：均無未解項目。Proposal／Design 已同步使用者核准的快取補修範圍；其餘變更限於原用途預選、直接測試及流程文件，主規格與其他 changes 均未修改。
