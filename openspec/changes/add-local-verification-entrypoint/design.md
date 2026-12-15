# Design：新增本地驗證入口

## 閱讀導航

- **現在必須理解**：
  - D1：每個測試模組一個子程序，由 worker 回傳 JSON。
  - D3：已知失敗清單用「判定」欄讀取。
  - D5：重跑規則。
- **遇到時再讀**：
  - D2：寫平行排程時。
  - D4：寫分類邏輯時。
  - D6：寫狀態檔與 `--status` 時。
  - D7：寫 `--clean` 時。
  - D8：寫 CLI 時。
- **可先跳過**：「被拒絕的替代方案」，除非想改方案。

## 方案摘要

```text
tools/verify.py（主程序）
  ├─ 讀 docs/KNOWN_FAILING_TESTS.md → 已知失敗表、已知跳過表（D3）
  ├─ 依範圍列出模組 → 平行啟動子程序（D1、D2）
  │     python -m tools.verify_worker <module>  → 單一模組結果 JSON
  ├─ 每完成一個模組更新 tmp/<名稱>/verify_last.json（D6）
  ├─ 失敗測試單獨重跑（D5）
  └─ 分類、摘要、結束碼（D4、D8）
```

**名詞**：
- 「模組」是 `tests/` 底下的一個 `test_*.py` 檔。
- 「完整名稱」是 `模組.類別.方法`，與清單現有寫法相同，不帶 `tests.` 前綴。

## 決策對照

| Decision | 影響的 Requirement | 對應 task |
|---|---|---|
| D1 子程序加 JSON | 驗證範圍與負載（模組崩潰隔離） | 2.1 |
| D2 平行排程 | 驗證範圍與負載 | 2.3 |
| D3 清單「判定」欄 | 已知失敗清單必須能被程式讀取；結束碼 | 1.1、1.2、2.2 |
| D4 分類 | 判定是否有新失敗 | 2.4 |
| D5 重跑 | 偶發失敗單獨重跑 | 2.4 |
| D6 狀態檔 | 進度與中斷可由狀態檔得知 | 3.1、3.2 |
| D7 乾淨模式 | 乾淨取出目錄模式 | 3.3 |
| D8 CLI 與結束碼 | 結束碼；focused 未指定模組 | 2.5 |

## Context

- 測試框架是 `unittest`，沒有 `tests/__init__.py`。
- 現行全套執行方式是 `python -m unittest discover -s tests`，測試 ID 形如 `test_dxf_input.DXFInputRecognitionTests.test_x`。
- 測試內部用 `from tests.xxx import ...`，所以 repository 根目錄和 `tests/` 都必須在 `sys.path` 上。
- 規模：316 個測試模組、4618 個測試；8 核 CPU；7 個 worker 全套約 2316 秒。
- 部分 GUI 測試依賴視窗焦點與計時，平行執行時會偶發失敗。

## Goals / Non-Goals

**Goals**：
- 結果可由程式判定；
- 中斷可查；
- 不需要另外安裝套件。

**Non-Goals**：
- 不加速單一測試；
- 不改測試的平行安全性；
- 不依改動檔案推算 focused 範圍。

## Decisions

### D1：每個測試模組一個子程序，由 worker 回傳 JSON

`tools/verify_worker.py` 的流程：
1. 把根目錄與 `tests/` 放進 `sys.path`；
2. 以 `unittest` loader 載入單一模組（或單一測試，供重跑用）；
3. 用自訂的 `TestResult` 收集每個測試的結果（通過、失敗、錯誤、跳過、預期失敗、意外通過）與耗時；
4. 寫成 JSON 檔，路徑由參數指定。

主程序不解析 unittest 的文字輸出。

- **理由**：模組之間隔離（Tkinter 的 root、全域 logger 等 process-level state 不會互相汙染）；某個模組崩潰只影響它自己；JSON 比解析 `-v` 文字可靠。
- **崩潰判定**：子程序沒有產出 JSON，或結束碼不是 0／1，就記為模組錯誤，並保留 stderr 最後 50 行。

### D2：平行排程

- 用 `concurrent.futures.ThreadPoolExecutor` 管理多個 `subprocess`；每個 thread 只負責等待一個子程序。
- 預設 worker 數 = `max(1, os.cpu_count() - 1)`；`--low-load` 為 2；`--workers N` 可以覆蓋。
- 執行順序：優先讀上次狀態檔記錄的各模組耗時，最久的先跑；沒有紀錄時依檔案大小由大到小。這樣可以避免最後只剩一個長模組在跑。
- 單一模組逾時預設 1800 秒，可用 `--module-timeout` 覆蓋。逾時就終止整個子程序樹（Windows 用 `taskkill /T /F`），並記為模組錯誤。
- 上述數值都是具名常數，屬於 Implementation Detail。

### D3：已知失敗清單用「判定」欄讀取

`docs/KNOWN_FAILING_TESTS.md` 的格式調整（不增減項目）：
- §1.2、§1.3、§1.4 的表格加上第二欄「判定」，值為 `失敗` 或 `偶發`。§1.3 的項目全部是 `偶發`，其餘是 `失敗`。
- §1.1「已全部解決」維持條列，不是表格，所以不會被讀成已知失敗。
- §2、§3 的跳過表格維持「模組｜跳過數｜…」。「其他（多資產 fixture）」改寫成實際的模組名稱；實際名稱要在實作時以 `-v` 輸出確認。

解析規則：
- 在 `## 1.` 區段內，表頭含「測試」與「判定」欄的表格，每列第一格的 backtick 內容就是完整名稱。
- 在 `## 2.`、`## 3.` 區段內，表頭含「模組」與「跳過數」的表格，每列取模組名稱與整數；「模組」欄不是合法 Python 模組名稱的列就是格式錯誤。
- 任何一列無法解析、判定值不合法、或同一個測試重複出現，都視為工具錯誤（結束碼 2），不跳過。

- **單一真相**：清單只有這一份 Markdown，不另外建立 JSON 或 txt，避免兩份清單互相漂移。

### D4：分類

依 spec「判定是否有新失敗」實作。補充細節：
- `expectedFailure` 視為通過。
- 意外通過（unexpected success）列為新失敗，因為它代表測試的前提已經改變。
- 跳過比對以模組為單位：本次跳過數減清單數，大於 0 的部分就是新跳過。

### D5：重跑

平行階段結束後，以單一程序、依序（不並行）重跑每個失敗的測試，用 D1 的 worker 加上測試完整名稱。重跑時不再平行，以降低焦點與計時干擾。

重跑結果只影響「已知偶發」的分類；清單外的失敗只多一個標註（見 spec）。

### D6：狀態檔

- **路徑**：`tmp/<名稱>/verify_last.json`，`<名稱>` 來自 `--change`，預設 `adhoc`。
- **寫入方式**：先寫同目錄的暫存檔，再用 `os.replace` 取代，不會留下半寫檔案。
- **寫入時機**：每完成一個模組寫一次；另有心跳 thread 每 30 秒寫一次。
- **內容**：spec 列出的欄位，加上各模組耗時（供 D2 排序用）。
- **`--status`**：只讀不寫。判定「已中斷」的條件是：
  - 狀態為執行中，且程序已不存在（用 `os.kill(pid, 0)` 或 Windows 的 `OpenProcess`），或
  - 心跳超過 90 秒。
- **人看的摘要**：完成時另寫 `verify_last.md`，這是給人看的，不是判定依據。

### D7：乾淨取出目錄模式

`--clean` 的流程：
1. 用 `git clone --local --no-checkout` 把 repository clone 到 `tmp/<名稱>/clean_<短 SHA>/`，再以 detached 方式 checkout 目前的 HEAD。只在這兩個指令與 clone 自己的設定中開啟 `core.longpaths`，因為封存的 OpenSpec 證據路徑超過 Windows 260 字元限制；使用者的 git 設定不改；
2. 在該目錄執行測試，使用目前的 Python 直譯器；
3. 結束後刪除該目錄（git 物件檔在 Windows 是唯讀，刪除時會先解除唯讀）。

- 不使用 `git worktree`，因為它會改變 worktree 清單（git 狀態）。clone 只讀取原 repository，不改變其分支、index、worktree 清單或 stash。
- 最初實作用 `git archive` 匯出，匯出目錄沒有 `.git`。全套驗收（2026-12-15 第 1 次）發現 `test_dxf_assets.DXFAssetTests.test_runtime_project_directory_is_ignored_and_has_no_tracked_fixtures` 會呼叫 git，結果讀到外層 repository 的設定（匯出目錄位於已忽略的 `tmp/` 內），因而誤判為新失敗。所以改用 clone，讓測試看到真正的 git checkout。
- `.venv` 不在匯出內容裡，所以直接沿用目前直譯器。
- 狀態檔仍寫在原工作目錄的 `tmp/<名稱>/`。匯出期間就先寫入狀態（階段 `exporting`）並持續心跳，因為匯出完整的 HEAD 可能超過 1 分鐘。
- 比對用的已知失敗清單取自**目前工作目錄**，不取自匯出目錄。理由：清單是「預期結果」，在提交前就要能用新清單驗證已提交的程式。worker 以檔案路徑執行，所以匯出目錄裡不需要有 `tools/verify*`。

### D8：CLI 與結束碼

```text
python -m tools.verify --tier {focused,boundary,full} [模組 ...]
       [--change 名稱] [--clean] [--low-load | --workers N]
       [--module-timeout 秒] [--known-list 路徑] [--tests-dir 路徑]
python -m tools.verify --status [--change 名稱]
```

- `--tests-dir` 與 `--known-list` 主要給工具自己的測試用：可以拿臨時建立的假測試模組和假清單，驗證「注入失敗會被標為新失敗」。
- 結束碼依 spec：0 通過、1 有新問題、2 工具錯誤。

## Architecture Alignment

- 本次沿用既有 Architecture，不修改。
- `tools/` 是開發工具，不屬於 Presentation、Application、Domain、Algorithms、Infrastructure 任何一層，也不被產品程式 import。
- 工具不 import 產品模組，只在子程序中載入測試。
- 受影響的 layer：無。

## 相容性與持久化

- 沒有改 Project schema 或任何 persistence。
- 原有的 `python -m unittest discover -s tests` 仍然可用，行為不變。
- 狀態檔在 `tmp/`，不提交進 git。

## Risks / Trade-offs

- [某些測試在子程序或依模組隔離後行為不同，例如依賴同一程序先跑其他模組] → 全套驗收時與 `discover` 的已知結果比對；若有差異，回報為發現，不調整測試。
- [清單格式解析過於嚴格，人工編輯時容易弄壞] → 錯誤訊息指出行號和原因；工具測試覆蓋常見錯誤。
- [全套平行會占滿 CPU，影響使用者用電腦] → 提供 `--low-load`。
- [Windows 上終止子程序樹失敗，殘留 Tk 視窗] → 逾時時用 `taskkill /T /F`，並在模組錯誤中註明。
- [跳過數依環境不同，例如本機有 `project_cases/` 時，原本會跳過的測試會實際執行] → 只把「多於清單」的跳過當成問題，少於清單不算。

## 被拒絕的替代方案

- **另建 `known_failures.json`**：會變成兩份真相，被拒絕。
- **解析 `unittest -v` 文字輸出**：格式脆弱，GUI 測試的輸出也會混進來，被拒絕。
- **用 `pytest-xdist`**：要新增依賴；而且平行的單位是測試而不是模組，Tkinter 隔離較差，被拒絕。
- **用 `git worktree` 建立乾淨目錄**：會改變 git 狀態，被拒絕。
- **用 `git archive` 匯出**：沒有 `.git`，會讓呼叫 git 的測試讀到外層 repository，實測造成誤判，被拒絕（見 D7）。
- **清單外的失敗單獨重跑通過就放行**：會掩蓋新的偶發問題，違反 regression-test-baseline，被拒絕。
