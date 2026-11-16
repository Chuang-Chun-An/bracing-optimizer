## 閱讀導航

| 優先度 | 現在要理解的內容 | 對應文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 中文名稱怎麼決定唯一用途 | D1；[新規格](specs/dxf-layer-name-preselection/spec.md)「中文名稱由左至右決定通用預選」 |
| P0 現在必讀 | 新舊設定如何接在一起 | D2；新規格「預選必須保留已保存設定與案例對照優先權」 |
| P0 現在必讀 | 誰擁有設定、在哪個邊界停止推測 | D3、D4；「Architecture Alignment」 |
| P1 實作前閱讀 | 測試及保存相容性 | 「驗證設計」、「相容性與部署」；[tasks.md](tasks.md) |
| P2 需要時再讀 | 個別功能的工程細節 | `docs/ARCHITECTURE.md` §4 DXF Import Subsystem、§6 state ownership；`docs/WORKFLOW.md` §5.2 |

可先跳過幾何辨識實作、Solver、高程及材料詳細規格。本設計只控制用途選單的初值。

## 方案摘要

在 `dxf_import/layer_roles.py` 提供無 UI／檔案依賴的中文名稱推測函式，由 `DXFImportDialog._initial_layer_use()` 在缺少保存設定及案例明確對照時呼叫。保留原 `default_layer_mapping_for_file()` 的選表 contract 與現有用途值，初始化後仍由當前 UI 選擇及 `DXFReviewWorkflow` 的正式分類控制辨識。

「推測」是從名稱取出一個既有 source usage token，例如 `waler`；「預選」是把 token 透過既有 `USAGE_LABELS` 顯示為用途初值。「最左側」是完整中文 literal 關鍵字在原始名稱中的最小起始索引；只有起點相同才比較長度，與詞表列次序無關。

## 決策對照

| Decision | 選擇與原因 | 被拒絕方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 | 原始名稱 literal 比對、最左起點優先，同起點才取長詞；同順位用途衝突明確拒絕 | 詞表順序、全域長詞優先、文字正規化或語意排名 | 新規格「中文名稱由左至右決定通用預選」；1.1、1.2 |
| D2 | 依 key 存在性串接優先序；維持案例選表及 layer identity contract | value truthiness、重寫案例 key 或把通用結果混入案例表 | 新規格「預選必須保留已保存設定與案例對照優先權」；2.1、2.2 |
| D3 | 只初始化，不另存推測狀態；沿用既有 source usage 值 | 每次辨識重新猜、保存第二份規則或推測分類 | 新規格「預選結果必須可手動修正並沿用既有保存流程」；2.3、3.1 |
| D4 | 圍令一律推測第一層，不加內容例外；銜接既有分組規格 | 背填自動排除、分析幾何、從 L2 推第二層 | 新規格「通用預選不得推測圖層內容或圍令層別」及分組差異規格；1.2、3.2 |

## 背景與現況

需求動機見 [proposal.md](proposal.md)「Why」。已檢視的相關實作與測試：

- `importer.py` 的案例表與 `default_layer_mapping_for_file(file_path)`：先精確檔名，再單一專案代碼；未知或代碼歧義回傳空 mapping。此函式不知道當前圖層清單，維持原用途。
- `dialog.py` 的 `_initial_layer_use()`：已保存分類優先，否則取案例用途，未列入即忽略。`_build_ui()` 先依 `restore_saved_layer_classification` 等既有條件準備分類，再逐層建立 `StringVar`。既有 `layer_assignments` 恢復相容路徑保留。
- `layer_roles.py` 已集中 `USAGE_LABELS`、`waler_secondary` 與用途投影，且不依賴 Tkinter；適合承接小型名稱規則，不需新建大型 service。
- `tests/test_dxf_input.py` 已驗證案例隔離、保存設定優先、未知名稱忽略及 Y05 第三層專屬對照；`tests/test_dxf_waler_level_groups.py` 涵蓋組別與保存生命週期。
- 既有分組規格要求未知檔案沿用原本安全預設，本 change 以完整 MODIFIED block 明確改成「通用預選，但不借用其他案例表」，不在實作時默默改義。

## 目標與非目標

設計目標是讓規則可脫離 GUI 驗證，重用單一用途字典，並讓預選在初始化邊界結束。非目標是擴張 importer 自動分類 API、建立跨案規則管理或更改 workflow 的正式分類驗證；產品 scope 見 proposal。

## 決策

### D1：使用純函式解析最左側中文關鍵字

在 `layer_roles.py` 新增具型別標註的名稱推測函式（建議名稱 `infer_layer_usage(layer_name: str) -> str | None`）及單一固定關鍵字表。結果只回傳既有用途 token，無匹配回傳 `None`，由上層轉為忽略。

使用原始 `layer_name.find(keyword)` 或功能等價的 literal lookup 求完整關鍵字的第一次出現位置，排除負值後依 `(起始 index 升冪, keyword 長度降冪)` 決定候選。同起點才比較長度，右側的長詞不得勝過左側短詞；同義字仍各自依位置參與，不依詞表順序捷徑處理。例如 `壓梁_托梁` 與 `托樑_壓樑` 都回傳托梁，但分別是最左側的壓梁、托樑命中。

若未來表中同時配置 `托梁` 與 `托梁支撐`，名稱 `托梁支撐` 的兩詞都在 index 0 時，選較長的完整詞；這只是測試用 future-proof fixture，不加入本版產品詞表。若最優候選起點及長度均相同卻映射不同 usages，視為 keyword policy conflict，於規則／測試層 fail fast 或以明確 configuration validation 拒絕。建議以私有 policy validation 加明確例外達成，不依 insertion order、dict order、usage priority、source role order 或 first match 任選，也不回退 ignore。

對 literal 比對，相同起點與相同長度指向相同字串，因此衝突 fixture 可用同一 literal 重複配置不同 usages 的最小紀錄序列；必須在折疊成 dict 前驗證，避免重複 key 被覆蓋。測試可注入最小 keyword table 至私有純 helper／validator，不新增 keyword registry、公開 package API 或 production 假詞。配置錯誤不新增使用者 Review blocker、persistence state 或產品 Open Question。

原始名稱不得先 strip、Unicode normalization、簡繁轉換、全半形轉換、移除空白／標點、英文字母正規化、拼字修正、fuzzy／semantic 或 regex approximate matching，也不改來源 layer identity。例如 `ES-圍令H350x350` 可直接命中，而 `圍 令` 不得透過刪空白命中圍令。這些規則只限制通用 inference，不改既有案例選表或保存流程的正規化政策。

用途 label 只從 `USAGE_LABELS` 取得，避免另一份中文字串造成 drift。拒絕以字典第一個匹配決策，因為 `支撐_斜撐` 與 `斜撐_支撐` 必須得到不同結果。

### D2：在現有初值入口串接逐圖層優先序

保留 `_initial_layer_use()` 的參數及回傳顯示 label 形式。順序如下：

1. 若準備好的 saved classification 含該圖層，沿原 saved-role 顯示轉換回傳；不改其合法性驗證責任。
2. 若適用 default mapping 明確含該圖層，回傳案例值，包含明確忽略。
3. 以純函式推測名稱並透過共同 label dictionary 顯示。
4. 無匹配時回傳忽略。

saved classification 與 case mapping 必須以圖層 key 是否存在明確設定來決定是否停止 lookup，不能依 value truthiness、是否非 ignore、label 是否非空或是否屬 engineering role。saved `ignore`／`waler_secondary` 及 case mapping 的明確 `ignore` 都停止向下查找，不呼叫名稱 inference。既有恢復條件仍在 caller 準備 saved classification 時執行，不在名稱函式重建來源判斷；非法值沿原驗證契約處理，不能因其 falsy 或不屬工程用途而交給推測函式修正。

Case mapping 是否明確含有該 layer key，完全沿用 `default_layer_mapping_for_file()` 及既有 layer mapping contract 的 layer-name identity semantics。本 change 不修改其 key normalization、whitespace policy、Unicode comparison、case folding、aliasing 或 layer-name canonicalization。只有確認適用 mapping 沒有該 layer key 後，才對原始名稱做 literal Chinese inference；新增規則不得反向改變 Y1A／Y29／Y05 等案例行為。

不更改 `default_layer_mapping_for_file()`、任何案例表或 `DEFAULT_LAYER_MAPPING` 相容 alias。未知檔案回傳空案例表仍是正確契約，其圖層預選則在下一層補足。因此「不支援通用英文規則」不會移除既有案例中的英文名稱對照。

### D3：只建立 UI 初值，避免第二份分類真相

名稱函式不讀寫 Dialog、Workflow、DXF 文件或磁碟。初始化後，使用者透過 `layer_use_vars` 修改當次 draft，再由既有 `_current_layer_roles()` 提供辨識輸入，正式狀態仍屬 `DXFReviewWorkflow.layer_roles`／其 snapshot。

不在 refresh、重新辨識、preview repaint、manual replay 或來源排除／復原時重新猜名稱。Pause／Resume／Save 僅沿用既有 `layer_classification`／`layer_assignments` 保存結果；不新增 inferred-classification cache、推測出處、詞表版本或專案欄位。保存來源不符時仍先走原恢復／重綁限制，不能因名稱相似繞過驗證。

Apply 回歸期間，既有 same-fingerprint cache 測試因 derived-state 重建無條件配置新物件而失敗，使用者已核准最小修正。`_rebuild_derived_state()` 只有在 manual double-support fields 確實改變時才 replace；關聯重建仍照常執行，但所有 dataclass fields 內容相等時保留原 world result，任一欄位不同時採用新結果。比較包含 `compare=False` 的 elevation／loose-line cache metadata，避免只用預設 dataclass equality 而丟掉實際更新。不改關聯服務或雙路支撐規則，既有 identity assertion 原樣保留。另以測試逐欄驗證 pairs、errors、auto decisions 及不參與預設相等比較的 cache metadata 的實際變更仍採用，無變更及相等關聯重建則保留 identity；驗證對應 Tasks 3.3、3.4。

### D4：用途初值與工程內容分開

完整中文詞表及範例以新 spec 為行為真相；程式只維護一份對應表。不加背填／標註黑名單；通用 `ES-圍令背填` 為第一層，而適用 Y29 第一層案例對照仍為輔助線。即使名稱為 `第二層圍令` 或 `圍令L2` 也只給第一層初值，使用者明確指定第二層才改組。

這是 Implementation Detail 類別的用途初始化政策，非工程限制、Solver Preference 或 Temporary Solver Heuristic。幾何辨識與完成條件使用當前正式用途及原有規則，不能以名稱預選作為構件成立證據。

## Architecture Alignment

沿用既有 Architecture，不修改 layer responsibility 或 dependency direction：

- DXF Presentation `dialog.py` 負責初始化選單與操作，呼叫 DXF 純用途函式。
- DXF `layer_roles.py` 負責名稱到既有用途的純映射，不依賴 UI、Importer mutable state、檔案或 workflow。
- `importer.py` 保持案例選表與既有 recognition pipeline，不需修改；`review_workflow.py` 保持正式分類與 Review lifecycle 的唯一 owner，僅納入 D3 所述已核准的快取 identity 回歸補修。
- Domain、Algorithms、Project Application contract 與 Infrastructure persistence 不受影響。不新增從核心到 UI 的依賴，也不改 package root export。

## 驗證設計

- 純名稱測試：完整詞表、中文同義字及同名中的多個同義詞、前後綴、左右反轉、重複詞、輔助線與圍令競爭、無匹配及純英文、背填／標註、第二層字樣仍第一層；加入 `圍 令` 不命中及不做 Unicode／空白／拼字 normalization 的反例。以規格表格與具體反例作驗收，不複製實作迴圈為測試 oracle。
- 規則配置測試：僅用可注入私有 helper／validator 的最小 fixture，驗證同起點才選長詞、左側短詞勝過右側長詞、同起點同長度不同 usage 明確拒絕；反轉 fixture insertion order 後結果／錯誤一致。不在 production keyword table 加假產品詞，亦不建立額外 Review blocker。
- 初值整合：在既有 `test_dxf_input.py` 補上 saved `ES-圍令背填 = ignore`／`waler_secondary`、Y29 案例 auxiliary 例外、案例明確 ignore；可用 inference spy 驗證明確 key 存在時不向下呼叫，不能只驗證結果字串。另保留已知案例缺少 `新增-托樑` 時預選托梁、未知檔案中文命中／`S-BEAM` 不借表、部分保存設定及不可恢復舊設定，並檢查 case layer identity／選表 contract 完全沿用。
- 最小生命週期案例：以臨時產生的新案 DXF，驗證預選後人工改成輔助線／忽略／第二層，經既有辨識、刷新及序列化續作路徑仍保留，不需改實際使用者圖面。對不具完整工程條件的測試來源，不以成功完成匯入作為預選測試先決條件。
- 最終執行相關 input、level-groups、review-workflow、review-settings、source-recovery 及 DXF boundary tests。僅使用既有測試覆蓋分類改動，不擴大成無關 Solver 回歸工作。

## 風險與取捨

- 名稱可能誤導，例如背填或標註被選成圍令 → 這是已確認的取捨，保留原選單修正及工程驗證，不自動分析內容。
- 同名圖層在案例與通用案得到不同初值 → 確實保留既有專案知識，於 proposal 範例、規格及測試明確列出。
- 後續詞表變更可能影響尚未設定的圖層 → 既有已保存及本次手動設定優先；擴充規則另行評估，不加本次 scope 外的版本管理。
- 工作區已有其他需求的變更 → 實作只修改上述用途入口及直接測試，不重寫其他變更或擴大辨識流程。

## 相容性與部署

不新增 dependency 或 persistence schema migration。新程式首次開啟未有分類的中文圖層時套用新初值，合法舊保存值維持。既有案例表與來源恢復規則原樣沿用；若需回退本功能，只回退名稱預選入口，已保存的合法用途仍可由原分類 contract 讀取，無需資料轉換。

實作通過驗證後才更新 `docs/WORKFLOW.md` §5.2 的預選優先序，並將 Y05 第三層「其餘圖層忽略」敘述調整為適用通用規則、未命中才忽略；`0`、`I-WALL` 仍忽略。不需更改 Architecture、Domain 或 Solver 長期規則。
