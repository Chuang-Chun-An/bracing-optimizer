# SupportOptimizer Agent Instructions

本檔案定義 AI Agent 在本專案中的工作方式與開發規則。

詳細專案知識請依任務閱讀 `README.md` 與 `docs/` 中的相關文件。

---

## 1. General Rules

- 開發討論與說明優先使用繁體中文。
- 不要收到需求後立即修改程式。
- 除非是極小修改，否則先完成：
  1. Analyze
  2. Spec
  3. Plan
  4. Implement
  5. Verify
- 不修改與目前需求無關的程式。
- 不因為「順便整理」而進行大規模重構。
- 不把尚未驗證的假設描述成既定事實。
- 若需求與既有工程規則衝突，應先指出衝突，不可自行修改 Domain Rule。

---

## 2. Required Context

開始任務前，依工作範圍閱讀相關文件。

### 專案整體
- `README.md`

### 架構
- `docs/ARCHITECTURE.md`

### 工程領域知識
- `docs/DOMAIN.md`

### Solver / 最佳化
- `docs/SOLVER.md`

### 開發流程
- `docs/WORKFLOW.md`

### 已成立的功能規格
- `openspec/specs/<capability>/spec.md`

### 開發歷程（需要追溯時）
- `docs/DEVELOPMENT_HISTORY.md`

### OpenSpec change
- 先閱讀 `proposal.md`，確認問題、目標、現況與目標流程、In Scope、Out of Scope。
- 準備理解實作方案或流程可能改變時，再閱讀同一 change 的 `design.md`。
- 準備實作或修改測試時，閱讀與本次 scope 直接相關的 `spec.md`；不要求無差別閱讀所有 spec。
- 驗證完成度時，對照相關 `spec.md` 與 `tasks.md`，並回頭確認沒有超出 `proposal.md` 的 scope。
- `proposal.md` 應是白話的決策入口；`design.md` 說明技術方案與取捨；`spec.md` 定義精確行為與邊界；`tasks.md` 定義實作順序與驗證方式。
- 若文件使用必要的專有名詞，應在 proposal 開頭或閱讀指引中提供簡短定義，並指出需要閱讀的 spec 區段。
- OpenSpec 的閱讀架構必須寫入產出的 artifact 本身，不得只在對話回覆中口頭說明。
- 每個非空的 OpenSpec artifact 都應在開頭提供閱讀導航，區分「現在必讀」、「實作前閱讀」與「需要時再讀」，並指出對應文件與段落。
- 閱讀導航應限制 P0／現在必讀項目數量，優先告訴使用者哪些內容可以先跳過，以降低閱讀負擔。

不要無差別讀取整個 repository。

只讀取：
- 與需求直接相關的文件
- 受影響模組
- 對應測試

---

## 3. Architecture Rules

專案主要責任如下：

### domain
`bracing_optimizer/domain/`

負責：
- 工程 Entity
- Value Object
- 工程規則
- 材料規則

不得依賴：
- GUI
- Tkinter
- Infrastructure
- Application workflow

---

### algorithms
`bracing_optimizer/algorithms/`

負責：
- Solver
- 搜尋演算法
- 候選方案生成
- 評分與最佳化核心

不得處理：
- UI
- 檔案操作
- 使用者互動

---

### application
`bracing_optimizer/application/`

負責：
- Use Case
- 流程協調
- Solver input 建立
- 驗證
- 結果處理

Application 可以呼叫 Domain 與 Algorithms，
但不要包含 GUI 細節。

---

### infrastructure
`bracing_optimizer/infrastructure/`

負責：
- DXF
- Excel
- JSON
- 檔案
- Repository
- Persistence
- 外部系統

Infrastructure 不應定義核心工程規則。

---

### presentation
`bracing_optimizer/presentation/`
以及 `main.py`

負責：
- UI
- Dialog
- Widget
- 顯示
- 使用者操作

Presentation 不應實作 Solver 演算法或複製工程規則。

---

### DXF import

`dxf_import/`

為獨立 DXF 匯入子系統。

新增功能時，應維持：
- models
- geometry
- recognition
- validation
- controller
- dialog

等責任分離。

---

## 4. Dependency Direction

原則上：

```text
Presentation
     ↓
Application
     ↓
Domain

Application
     ↓
Algorithms

Infrastructure
     ↓
Application / Domain contract

不要形成：

Domain → UI
Algorithms → UI
Domain → Infrastructure
```

若現有程式存在歷史例外，
不要為了單一功能順手重構整個架構。

5. Coding Rules
Python 版本依 pyproject.toml。
新增或修改公開函式時優先使用 Type Hint。
優先使用小型、單一責任函式。
避免新增大型 God Object。
不在 UI 中複製 Solver 或 Domain 規則。
工程規則不得以無名稱 magic number 隱藏在程式內。
優先使用既有常數或具名設定。
不刪除測試來讓程式通過。
不任意修改資料格式或 contract。
6. Solver Safety

修改下列檔案前：

bracing_optimizer/algorithms/support.py
bracing_optimizer/algorithms/wales.py
bracing_optimizer/algorithms/solver_search.py
bracing_optimizer/application/optimize_support_zone.py
bracing_optimizer/application/optimize_waler.py

必須先閱讀：

docs/SOLVER.md

以及相關測試。

除非需求明確要求，禁止自行修改：

Solver scoring
評分權重
Candidate Count
Beam Width
Random Seed
搜尋階段
合法性判斷
Jack 約束
材料比例政策

Solver 的「比較快」不代表「比較正確」。

工程限制優先於運算速度。

## 7. 自主開發與授權

目標：AI 承擔執行、除錯與驗證；使用者保留需求、工程判斷與最終決策。

### 7.1 流程

非微小功能：需求 → Analyze → Spec → Plan → Implement → Verify → Review。

- OpenSpec artifact 的格式與 apply、archive 規則見 `openspec/config.yaml`。
- `docs/WORKFLOW.md` 描述軟體的 runtime 流程，不是開發流程。

使用者核准 proposal 等於授權該 change 的範圍。核准後依 tasks 連續推進，不逐項等待「請繼續」。

### 7.2 授權分級

**Level 1：AI 自行處理，不中斷使用者**
- 已核准 spec 範圍內的實作細節與技術選擇。
- 一般程式錯誤、除錯、補必要的測試。
- 修正不改變既有需求的測試失敗。
- 符合既有架構的局部調整。
- 在非 master 分支做本地 commit（見 7.5）。

**Level 2：先請另一個模型審查（見 7.4），再決定是否需要使用者**
- 同一問題超過修復上限（見 7.3）。
- 有多種解法，而且影響重大。
- 涉及多個模組或重要資料契約。
- 修改 §6 列出的 Solver 檔案、演算法或工程計算（只限需求明確要求的範圍）。
- 要修改既有測試的 assertion（仍受 regression-test-baseline 規範：放寬檢查一律禁止）。
- 對實作是否正確沒有把握，或懷疑 spec 與實作有重大落差。

**Level 3：必須由使用者決定，AI 不得自行核准**
- 需求或產品行為變更；Engineering Hard Constraint 變更。
- 未經需求明確要求，變更 §6 禁止自行修改的項目：scoring、權重、Candidate Count、Beam Width、Random Seed、搜尋階段、合法性判斷、Jack 約束、材料比例政策。
- 重大架構調整；超出已核准的範圍。
- 資料格式或相容性政策變更。
- 修改正式範例圖（golden）、範例 DXF 或圖層預設對照。
- 新增項目到 `docs/KNOWN_FAILING_TESTS.md`，包括標為偶發。
- 無法由既有 spec 解決的需求衝突。
- Git 的 push、merge、rebase、reset、刪除分支；正式發布；刪除使用者資料。

即使經過 Level 2 審查，也不得繞過 Level 3 或既有的工具權限與安全限制。

### 7.3 自主修復上限

依測試成本設定上限：
- 局部測試失敗：同一問題以不同假設修復 3 次仍失敗，就進入 Level 2。
- 只在全套測試出現的失敗：每輪約 40～60 分鐘，所以修復 2 次仍失敗就進入 Level 2。
- 修正需要動到 §6 的 Solver 項目：不自行嘗試，直接進入 Level 2。

Level 2 審查對同一問題最多 2 輪。仍無法解決時暫停，並以白話向使用者說明狀況與選項。

### 7.4 跨模型審查

- 預設 Claude Code 為主要開發者、Codex 為審查者；角色可以互換。
- 同一個工作範圍一次只有一個模型修改。審查者只讀，不修改同一份工作中的檔案。
- 審查需求必須寫得自足：change 名稱、要讀的 spec 與檔案、diff 範圍，並要求審查者先獨立判斷，再比較主要模型的結論。
- 審查結果的每個發現都必須附證據（檔案與行號，或指令原始輸出）。沒有證據的結論不採用。實測曾發生 Codex 不附證據就答錯。
- 主要模型逐條判定發現是否成立並寫下理由。兩個模型意見一致不代表正確，分歧以 spec、程式碼與測試結果裁決。
- 審查紀錄放在 `tmp/<change>/review_N.md`，最終報告只放摘要。
- 不得把帳號憑證、API key 或未授權的敏感資料交給其他模型。不新增付費 API 支出。
- Codex CLI 呼叫須知：
  - 用 `codex exec -s read-only`；
  - 以 `-m <目前帳號可用的模型>` 明確指定模型，因為設定檔的預設模型曾經失效；
  - 背景執行時加 `< /dev/null`，否則會卡在等待 stdin。

### 7.5 Git 與 commit

- 只在非 master 分支、已核准的 change 內 commit。
- 一個 change 驗證通過後 commit 一次；封存另外 commit 一次。
- 未完成或測試失敗的狀態不 commit。
- 只提交本 change 的路徑，因為同一分支可能有其他 session 的未提交修改。

### 7.6 回報與中斷

只在以下情況主動找使用者：
- 需要 Level 3 決策；
- 超出授權範圍；
- 卡住無法自行解決；
- 完成里程碑或整個 change。

一般進度、測試與除錯不逐項回報。

要接續工作時，以下列資料為準，不靠對話記憶：
- tasks.md 的勾選狀態；
- `tmp/<change>/verify_last.json`；
- 長時間驗證可用 `python -m tools.verify --status --change <change>` 查詢。

向使用者提問時用白話，先講影響，技術細節留在文件。

### 7.7 交付報告

完成一個 change 時，以精簡格式回報：
- 已完成的需求與主要修改；
- 實際執行的測試與結果，以及尚未執行的驗證；
- 跨模型審查結果（如有）；
- 已知風險與限制；
- 是否超出原始規格；
- 需要使用者確認的事項；
- 是否符合 Definition of Done（§9）。

詳細證據寫在該 change 的 `verification.md`。

8. Testing

修改程式後：

先執行最接近此次修改的測試。
再依影響範圍擴大測試。
新增行為應新增對應測試。
修改架構時需執行 boundary tests。
修改 Solver 時需執行 Solver regression tests。

不得以刪除測試、降低 assertion 或忽略錯誤的方式讓測試通過。

使用 `python -m tools.verify` 執行並判定：
- focused：指定模組；
- boundary：架構邊界測試；
- full：全套，加 `--clean` 時在 HEAD 乾淨目錄執行。

結果以結束碼為準，不以口頭轉述為準：
- 0：通過；
- 1：有新失敗、新跳過或模組錯誤；
- 2：工具錯誤。

用法見 README §11.1a。

9. Definition of Done

一項任務完成需至少符合：

功能符合 Spec。
工程規則未被破壞。
架構責任合理。
相關測試通過。
無不相關修改。
新增重要工程規則時更新 Domain 文件。
新增架構決策時更新 Architecture 文件。
修改 Solver 規則時更新 Solver 文件。
回報已知限制與尚未解決事項。

10. tmp/ 調查與證據資料

`tmp/` 是本機工作區，已列入 `.gitignore`，不得 commit。

產生資料時：
每個 change 的調查、基線、量測與 trace 放在 `tmp/<change-name>_<YYYYMMDD>/` 之類可辨識的資料夾。
結論與需要長期保留的證據寫入 `openspec/` 或 `docs/`，不得只存在 `tmp/`。
不要把打包產物（dist、build、runtime 副本）留在 `tmp/`。

封存 OpenSpec change 時：
找出 `tmp/` 中對應該 change 的資料夾。
只保留報告類檔案（如 `report.md`、`findings.md`、`REPRODUCE.md`，以及 `verification.md` 有引用的檔案）；其餘原始快照、trace、量測輸出，壓縮到 `C:\archive\<封存名稱>_tmp.zip`，驗證壓縮檔完整後刪除原檔。不需要逐次請使用者確認清單（使用者 2026-12-15 決定）。在 `verification.md` 註明壓縮檔位置。
仍被進行中 change 或 `docs/` 引用的路徑，不得刪除。
