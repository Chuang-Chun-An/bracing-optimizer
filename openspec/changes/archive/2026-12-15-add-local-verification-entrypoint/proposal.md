# Proposal：新增本地驗證入口

## 閱讀導航

- **P0 現在必讀**
  1. 本文件「快速摘要」與「現況與目標」。
  2. 本文件「In Scope／Out of Scope」。
  3. `specs/local-verification/spec.md` 的「判定是否有新失敗」Requirement。
- **P1 實作前閱讀**
  - `design.md` 的 D1（每個測試模組一個子程序）、D3（已知失敗清單的讀法）、D5（偶發失敗重跑）。
  - `specs/regression-test-baseline/spec.md`（本次新增的一條 Requirement）。
- **P2 需要時再讀**
  - `design.md` 的 D6（狀態檔）與 D7（乾淨取出目錄）：做到該 task 時再讀。
  - `docs/KNOWN_FAILING_TESTS.md`：只有在改清單格式時需要。
- **可以先跳過**：所有 DXF、Solver、Waler、角撐相關 spec；本次不碰任何產品行為。

## 快速摘要

- **問題**：「全套測試有沒有新的失敗」目前只能靠 AI 臨時組指令、跑約 40 分鐘後再口頭轉述；跑的途中使用者看不到進度，只能一直問「還在跑嗎」。
- **決定**：新增一個固定指令 `python -m tools.verify`，由程式自己判定結果：
  - 有沒有不在已知失敗清單上的失敗或跳過；
  - 已知的偶發 GUI 失敗是否單獨重跑後通過。
- **主要流程變化**：驗證過程會持續寫一個狀態檔，斷線或對話被壓縮後，看狀態檔就知道停在哪裡、結果是什麼。
- **不變事項**：產品程式、既有測試、Solver、已知失敗清單的項目都不改。清單只調整格式，讓程式讀得懂。

## 現況與目標

| | 現況 | 目標 |
|---|---|---|
| 跑全套 | 每次臨時寫平行指令（7 個 worker、約 2316 秒） | 一個固定指令，含低負載選項 |
| 判定有無退化 | AI 人工比對 `docs/KNOWN_FAILING_TESTS.md` | 程式比對，結束碼 0 代表通過，1 代表有新問題 |
| 偶發 GUI 失敗 | AI 記得要單獨重跑 | 清單上標示為偶發的自動單獨重跑 |
| 新加的 skip | 沒有人檢查 | 超出清單的跳過算新問題 |
| 進度與中斷 | 看不到，只能問 | `tmp/<名稱>/verify_last.json` 記錄心跳、進度、結果 |
| 乾淨取出目錄 | 手動建立 | 選項自動匯出目前提交（HEAD）來跑 |

## 主要流程

```text
python -m tools.verify --tier full --change <change 名稱> [--clean] [--low-load]
  1. 讀已知失敗清單（讀不懂就停止並報錯，不猜）
  2. 列出要跑的測試模組，平行執行，每完成一個就更新狀態檔
  3. 失敗的測試單獨重跑一次，分類為：已知失敗／偶發重跑通過／新失敗
  4. 比對跳過數量
  5. 輸出摘要與結束碼；狀態檔標記完成
```

## In Scope

- 新增 `tools/verify.py`（及必要的輔助模組）與它自己的測試。
- 三種範圍：
  - focused：指定模組；
  - boundary：架構邊界測試；
  - full：全套。
- 自動比對已知失敗與已知跳過；偶發失敗自動單獨重跑。
- 狀態檔、`--status` 查詢、低負載模式、乾淨取出目錄模式。
- `docs/KNOWN_FAILING_TESTS.md` 只改格式，不增減項目：
  - 表格加上「判定」欄；
  - 把「其他（多資產 fixture）」寫成實際模組名稱。
- README §11 補上指令說明。

## Out of Scope

- 不改產品程式、不改既有測試的內容或 assertion、不碰 Solver。
- 不修任何已知失敗，也不從清單增減項目。
- 不依改動檔案自動推算 focused 範圍（之後若需要另開案）。
- 不做 GitHub Actions CI。
- 不改 AGENTS.md 的授權分級與流程（屬於改善方案階段 2，另開案）。

## Capabilities

### New Capabilities

- `local-verification`：本地驗證入口的行為，包括範圍、判定規則、偶發重跑、狀態檔、結束碼與乾淨取出目錄模式。

### Modified Capabilities

- `regression-test-baseline`：新增一條 Requirement，規定已知失敗清單必須能被程式讀取，而且讀取失敗時不得當成「沒有已知失敗」。

## Impact

- 新增：`tools/verify.py`、相關的 worker 與解析模組、`tests/test_verify_tool.py`。
- 修改：`docs/KNOWN_FAILING_TESTS.md`（只改格式）、README §11。
- 長期文件：Architecture、Domain、Solver、Workflow 的 truth 都不變，`tools/` 屬於開發工具，不在產品分層內。
- 依賴：只用標準函式庫，不新增套件。

## 尚未決定的事項與重新評估條件

- 預設 worker 數暫定為「CPU 數減 1」，低負載為 2。若實測全套時間明顯比 2316 秒慢，再調整。
- 如果在乾淨取出目錄跑全套時出現清單外的失敗，那是真的退化：會回報使用者，不會修改清單或測試來掩蓋。
