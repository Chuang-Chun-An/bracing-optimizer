# Proposal：刪除已退役的舊角撐辨識程式

## 閱讀導航

- **P0 現在必讀**：本文「快速摘要」「和既有規格的衝突」「測試怎麼處理」。
- **P1 實作前閱讀**：`design.md` D1～D5；附錄 A 的逐項測試對照。
- **P2 需要時再讀**：`specs/dxf-corner-brace-canonical-finite-support-core/spec.md`（R8、R9 的修改處）；`tests/test_corner_brace_legacy_retirement.py`。
- **可以先跳過**：角撐辨識的工程規則細節、Solver。

名詞：
- **舊辨識器**：11 月統一角撐核心上線前使用的角撐辨識程式。上線後正式流程已完全不呼叫它，現有測試也保證這一點。
- **新流程**：目前正式使用的統一有限支持核心（canonical core），以及接在它後面的本體選擇、端板歸屬等步驟。
- **測試資料產生器**：測試裡用來製造測試用角撐資料的輔助函式。

## 快速摘要

- **問題**：舊辨識器約 745 行（6 個函式，最大的一個 531 行），正式流程已不使用，只留著給測試用。這讓 `recognition.py` 多了大段沒人執行的程式，也讓測試仍綁著舊做法。
- **決定（使用者 2026-12-20）**：刪除舊辨識器；用到它的測試依情況刪除或改寫。
- **不變事項**：正式辨識結果、工程規則、Solver、存檔格式、DXF／golden 都不變。刪除的是正式流程本來就不會執行的程式。

## 和既有規格的衝突（需要你知道）

統一核心的規格 R9 寫著「歷史 legacy 對照 SHALL 保留作只讀對照」，R8 也要求用「讓舊程式一被呼叫就報錯」的方式驗證正式流程不碰舊程式。刪除舊程式後，這兩處不再成立，所以本案同時修改這兩處：

- R9：歷史 legacy 對照改為只保留在已封存的驗收證據中，不再以可執行程式保存。統一核心自己的歷史對照（canonical references）照舊保留。
- R8：驗證方式改為「舊程式的函式名稱已不存在於正式程式碼、也沒有被匯出」。

其他規格裡「不得改走舊辨識器」的條文，刪除後自然成立，不需要修改。

## 測試怎麼處理

用到舊程式的測試分成四類。逐項對照見 `design.md` 附錄 A：Codex 先獨立分析，我抽查後採用；實作時刪除每一項之前都會再驗證一次。

| 類別 | 數量（約） | 處理 |
|---|---|---|
| 只做「不得呼叫舊程式」防呆的測試 | 14 個檔案 | 只拿掉防呆那幾行，原本的測試內容保留 |
| 直接測舊辨識器本身，新流程已有等價測試 | 約 40 個測試方法 | 刪除。例如 250／600 mm 邊界已由 `test_corner_brace_canonical_core` 測試 |
| 直接測舊辨識器本身，但新流程**沒有**等價測試、規格仍要求 | 5 個測試方法 | 改寫成測新流程：斜接本體、任意閉合輪廓、不相交本體全部列舉、競爭本體、選定 rail 決定中心軸 |
| 只把舊程式當「測試資料產生器」，實際測的是新流程 | 約 15 個檔案、上百個測試 | 測試全部保留，只把資料產生器改成用新流程製造資料 |

另外改寫 `test_corner_brace_legacy_retirement.py`：從「舊程式存在但不得被呼叫」，改成「舊程式名稱必須不存在」。

## 現況與目標

| 項目 | 現況 | 目標 |
|---|---|---|
| 舊辨識器程式碼 | 約 745 行留在 `recognition.py` 與 `corner_brace_recognition.py` | 刪除 |
| 正式辨識結果 | 只走新流程 | 不變（範例圖快照前後相同） |
| 用舊程式的測試 | 約 28 個測試檔 | 依上表刪除或改寫；新流程沒測到的行為改寫後保留 |
| 舊程式不被使用的保證 | 呼叫即報錯的故障注入 | 名稱不存在的靜態檢查 |

## In Scope

- 刪除 `dxf_import/recognition.py` 的 `_corner_brace_candidates_from_group`、`_refine_corner_brace_axis_intersections_legacy`、`_corner_brace_center_axis`、`_rail_pair_midline`，以及 `dxf_import/corner_brace_recognition.py` 的 `build_corner_brace_body_hypotheses`、`_terminal_plates`，連同對應的 import 與 `__all__` 匯出。
- 依附錄 A 刪除、改寫測試與測試輔助模組。
- 修改統一核心規格 R8、R9（見 spec delta）。

## Out of Scope

- 新流程的任何程式與規則。
- 只有測試會用到的 `_raw_sources` 參數等其他已不使用的程式碼：結構檢查時另外找到約 28 個沒人用的函式，不在本案處理。
- 其他規格的「不得改走舊辨識器」條文（這些禁止仍然成立，不需改）。
- Solver、存檔格式、DXF、golden。

## 受影響的 capability

- `dxf-corner-brace-canonical-finite-support-core`（修改 R8、R9）。
- `dxf-corner-brace-normalization-scope-proof`（修改 R6 的 Scenario「Fallback沒有core呼叫」：原本要求把舊辨識器設為呼叫即失敗，舊程式刪除後無法執行，改為與 R8 相同的「名稱不存在」。實作期間由跨模型審查發現後補入）。
- 長期文件：`docs/ARCHITECTURE.md` 若有提到舊辨識器作為測試對照，同步改寫。
