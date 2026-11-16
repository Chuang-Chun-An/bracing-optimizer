# Inventory export occurrence 分類設計

## 閱讀導航

- **P0 現在必讀（3 項）**：方案摘要、D1「依 occurrence 分類」、D2「靜態 export 邊界」。
- **P1 實作前閱讀**：D3「保留既有 contract」、D4「驗收與 scope」及 [tasks.md](tasks.md)；沒有產品 delta，維護行為以本文 A1～A8 驗收。
- **P2 需要時再讀**：[proposal](proposal.md) 的 scope、evidence 中 export census／基線、實作後 verification。可先跳過工程演算法、Preview 及歷史 catalogue 數字追溯。

## 方案摘要

在現有測試內抽出 lexical collector → 找出單一 module-level `__all__` assignment 的純字串 list／tuple 元素節點 → lexical traversal 只跳過這些節點 → 其他收集、生成、分類及嚴格 catalogue 檢查照舊。

Occurrence 是 AST 中某一次字串出現的節點，不是文字值。Export-symbol namespace 指 Python 公開符號名稱清單；diagnostic value 指 producer 及既有 mapping／collection 路徑使用的 code 值。相同文字的不同節點不得一併排除。

## 決策對照

| Decision | 驗收 | Tasks |
| --- | --- | --- |
| D1 occurrence 分類 | A1～A3、A6 | 2、3 |
| D2 保守語法邊界 | A4 | 1～3 |
| D3 既有 code／catalogue contract | A5～A7 | 4～6 |
| D4 scope／產品不變 | A8 | 7、8 |

## 背景與目標

問題與範圍見 proposal。現有 scanner 是固定 15 個 producer 檔案的 lexical over-approximation，加兩個 special-file context 分支、動態 role 展開及 19 項既有非訊息分類。只收 literal ValidationMessage argument 的分析僅覆蓋 59/106，不能用它取代一般收集。

目標是修正 export-name 這一個語意邊界，不新增 production code namespace／registry，不變產品診斷或政策。`skip_specs: true` 是 CLI 允許的 pure testing/tooling 省略，不是漏寫產品 spec。

## 決策

### D1：依 occurrence 分類，不依名稱分類

在 scanner 所在測試檔加入小型、可直接傳入 `ast.Module` 的 lexical helper。以 AST node identity 記錄可排除的 export-name 元素；一般遍歷使用原有 regex／底線／prefix 規則，只跳過被證明的節點。不從最終集合減去任何名稱，也不依 `_POLICY` 或 policy／telemetry／rule／feature 字尾決定。

### D2：只支援可直接靜態證明的 export 宣告

白箱 census 涵蓋目前 `dxf_import`、`bracing_optimizer`、`tests`、`tools` 與 `main.py` 的 Python AST；51 處皆為 module body 的 `Assign/List`。本次支援：

- `ast.Module.body` 直接包含的 `ast.Assign`；恰好一個 target，且為 `Name('__all__')`。
- RHS 為 `ast.List` 或 `ast.Tuple`，每個 element 都是 `ast.Constant(str)`；空集合合法。

其餘形式不安全排除，沿原 lexical 掃描保留字串：annotated assignment、串接、`+=`、append／extend、呼叫／comprehension／starred／混合元素、name reference、chained assignment、條件區塊或 function／class 內同名變數。不執行 module，也不猜測 dynamic expression；future unknown literals 仍可能使 strict inventory 失敗，提醒維護者新增經驗證的邊界。這些非支援形式在目前 census 未出現，不需全面 AST evaluator。

### D3：保留既有 collector 與 catalogue ownership

`_producer_diagnostic_codes()` 的一般分支改用小型 helper。`validation.py`／`support_pairing.py` 仍只收 literal ValidationMessage positional／keyword code，避免 catalogue 自證；importer engineering-role 展開與既有非訊息分類完全保留，不做清冊清理。

Catalogue 的 single source of truth 仍是 production validation 模組。原 inventory test 的 scanner = catalogue、106 數量、三類互斥與聯集、formatter／display type assertions 不變。Unknown／missing／overlap 必須繼續被拒絕；真實 `_POLICY` code 不能被排除。

### D4：驗收矩陣與 scope 證據

| 編號 | 必須成立的維護行為 |
| --- | --- |
| A1 | Export-only policy／telemetry／rule／feature 名稱在靜態 list／tuple 不被收集 |
| A2 | 同文字同時出現在 export 與 producer／mapping／collection，真正 occurrence 仍收集 |
| A3 | 真正 `_POLICY` 結尾 code 仍收集，不使用 suffix ignore |
| A4 | 支援形式可排除；所有列明的 unsupported／dynamic contexts 保守收集、不隱藏未知值 |
| A5 | Literal／keyword、typed issue 轉訊息、mapping／set／tuple、動態 role、special-file 規則保留 |
| A6 | 新的未知真正 diagnostic occurrence 仍讓完整 catalogue 檢查失敗 |
| A7 | scanner = catalogue = 106；extra／missing／分類重疊為 0；缺碼、額外碼、重複分類及 description-source／中文 fallback contract 有測試 |
| A8 | Waler cache／contact、recognition、Review projection、catalogue／formatter、boundary 回歸通過；production／catalogue／main specs／archive 雜湊不變 |

以 fixture red→green、原失敗案例、完整 Review items 及前一輪 249 個相鄰案例建立有界驗證，不宣稱跑過整個 repository。Scope 使用本輪修改前 SHA-256，避免把使用者既有未提交變更當成本輪差異。

## Architecture Alignment

沿用既有架構；改動只在測試觀測層，沒有新增 layer、dependency 或旁路工程邏輯。Policy tuple 仍由 contact-face 模組擁有；cache 檢查仍由 Workflow 擁有；canonical diagnostics 與 description-source 仍由原 producer／validation 擁有。沒有新增 state、API、dependency 或 persistence migration，backward compatibility 不變。

## 風險與取捨

- 把整個字串值排除會漏掉同名真診斷 → 只排除 node occurrence，固定同文字多 context 測試。
- 擴張到 dynamic export evaluator 會複雜化且可能漏碼 → 不支援形式保守保留並以 fixture 固定。
- Narrow constructor scanner 會丟 typed／mapping／動態 code → 保留所有既有路徑及 106-code equality。
- 加 token ignore、catalogue 假碼或改常數只遮蔽問題 → 拒絕；19 項既有清冊也不順便清理。

## 實作與回復

完成 Planning strict validation 後，依使用者已給予的條件式授權實作測試。若發現需要 production／catalogue 變更或原分類有誤，停止回報。回復僅涉及本輪測試差異；不操作 Git、不改使用者其他未提交內容。本輪不 sync main specs、不 archive。
