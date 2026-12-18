# Design：前景專用道

## 閱讀導航

- **現在必須理解**：D1（標記怎麼寫、怎麼讀）、D2（排程方式）。
- **實作 `tools/verify.py` 前**：D2、D3。
- **收尾、改偶發清單前**：D4。
- **需要時再讀**：被拒絕的方案。

## 方案摘要

```text
列出模組 ─► 讀原始碼找 VERIFY_REQUIRES_FOREGROUND = True
            ├─ 一般模組 ──► 一般執行緒池（workers-1 條）平行
            └─ 前景模組 ──► 前景專用道（1 條）依序
全部完成 ─► 失敗重跑（原本就是依序）─► 分類 ─► 結束碼（不變）
```

「前景專用道」＝ proposal 的白話說法，在程式中是一條只處理前景模組、一次一個的執行路徑。

## 決策對照

| Decision | 對應 spec Scenario | 對應 task |
|---|---|---|
| D1 原始碼宣告＋文字讀取 | 漏標記 | 1.1、2.1、2.2 |
| D2 一條專用道佔一個 worker 名額 | 兩個前景模組不會同時執行；前景與一般可同時 | 1.2、1.3 |
| D3 分類與狀態檔不變 | 分類不受宣告影響 | 1.3 |
| D4 偶發清單移除條件 | （proposal 重新評估條件） | 3.x |

## D1：標記

- 模組頂層一行 `VERIFY_REQUIRES_FOREGROUND = True`（具名常數，不是魔術字）。
- `tools/verify.py` 以正規表示式 `^VERIFY_REQUIRES_FOREGROUND\s*=\s*True\b`（多行模式）讀原始碼。不匯入模組，因為匯入會載入 Tk，而且在主程序內做這件事會拖慢工具。
- focused 範圍指定的是 `模組.類別.方法` 時，用模組部分找檔案。
- **單一事實來源**：模組自己的宣告。為了避免「會查焦點但忘了標」，`tests/test_verify_tool.py` 新增一個測試，掃描 `tests/test_*.py`，找出直接呼叫 `focus_get(`／`focus_force(`／`focus_displayof(` 但沒有宣告的模組；`def focus_get(` 這類假物件方法定義不算呼叫。偵測規則只用來提醒漏標，不是排程依據，所以兩者不會形成兩個事實。
- 已知限制（寫入 verification）：經由共用 helper 間接查焦點的模組不會被自動偵測，只能靠作者自行標記；宣告文字若出現在三引號多行字串開頭會被誤認為宣告，後果只是多序列化一個模組。

## D2：排程

- `run_verification` 把排序後的模組分成 `foreground` 與 `regular`（各自保留原本的長→短排序）。
- `workers >= 2`：一般模組送進 `ThreadPoolExecutor(max_workers=workers-1)`；另開一個 `ThreadPoolExecutor(max_workers=1)` 依序跑前景模組。總同時數 = workers。
- 沒有前景模組時，一般池用滿 `workers` 條，行為與現在相同。
- 沒有一般模組時，前景模組依序跑。
- `workers == 1`：同一條執行緒依序跑全部（與現在相同）。
- 兩個池的 future 一起用 `as_completed` 收集，進度輸出格式不變。
- 重跑階段 `rerun_failed` 原本就逐一依序，不需改。

## D3：不變的部分

- `ModuleOutcome`、`classify`、狀態檔欄位、`verify_last.md` 格式、結束碼都不動。
- 狀態檔的 `running` 清單照常列出正在跑的模組（本來就允許多個）。

## D4：偶發清單

- 實作後跑 2 輪 `full --clean`。兩輪的平行階段中，10 個焦點類偶發項目都沒有失敗，才從 `docs/KNOWN_FAILING_TESTS.md` §1.3 移除這 10 項。
- 若仍有失敗：暫停回報（proposal 的重新評估條件），不自行擴大專用道。
- 5 個計時類項目保留。

## Architecture Alignment

- 只動開發工具 `tools/` 與 `tests/`，不涉及 presentation／application／domain／algorithms／infrastructure 的責任或相依方向。沿用既有架構。
- 不影響產品資料格式或相容性，沒有 persistence 影響。

## 被拒絕的方案

- **改寫測試、不依賴真實焦點**（例如 mock `focus_get`）：會改變測試驗證的對象（真的有沒有保住鍵盤焦點），屬 assertion 變更且有放寬檢查之虞。
- **所有開 Tk 視窗的模組都進專用道**：46 個模組合計約 53 分鐘，會讓全套驗證明顯變慢；在沒證據顯示必要前不做（保留為重新評估選項）。
- **跨程序檔案鎖（測試自己搶鎖）**：要改每個測試的 setUp，且鎖檔殘留會卡住後續驗證；排程放在驗證工具較單純。
- **自動偵測、不用標記**：helper 間接呼叫會漏掉，且偵測規則變成排程事實來源，比顯式宣告難理解。
