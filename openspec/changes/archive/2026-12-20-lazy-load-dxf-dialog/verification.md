# Verification：lazy-load-dxf-dialog

## 閱讀導航

- **現在必讀**：「結論」「驗證結果」。
- **需要時再讀**：「跨模型審查」「限制」。

## 結論

`dxf_import` 套件入口改為延後載入。只匯入 DXF 資料結構、審查流程，或存檔程式用的 5 個 DXF 模組時，不再載入 Tkinter 與 DXF 視窗程式。公開名稱、取得的物件與 `__all__` 順序都不變。tasks 全部完成。

## 驗證結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 新測試在舊程式上失敗 | 4 個 subTest 失敗（3 組模組＋套件入口），符合預期 | 實作前執行 `-k defers -k non_presentation` |
| 只匯入 `dxf_import.models` 的時間 | 2.36 秒 → 0.17 秒，且不載入 Tkinter | 實作前後各量一次 |
| `tests.test_dxf_module_boundaries` | 16/16 通過 | — |
| 修正 import 寫法後的反向驗證 | 暫時把 `import importlib` 放回去時，新測試會失敗（`dir()` 多出 `importlib`），之後已還原 | — |
| focused（6 模組） | exit 0；passed 259、skipped 4 | `tmp/lazy-load-dxf-dialog/focused2.out` |
| boundary | exit 0；passed 30 | `tmp/lazy-load-dxf-dialog/boundary2.out` |
| full --clean（HEAD fdd44541） | exit 0；total 4795，passed 4735、skipped 54，新失敗 0，模組錯誤 0；6 個已知偶發測試第一次失敗、重跑通過；耗時 32 分鐘 | `tmp/lazy-load-dxf-dialog/full_1.out` |
| `openspec validate --strict` | 通過 | — |

## 跨模型審查

Codex 審查 1（Level 2：調整既有測試檢查）提出 4 點，各附證據，我逐條判定都成立並已修正：

1. 調整後的檢查會放過缺少或重複定義的函式。已改成恰好要有一個 `__getattr__` 和一個 `__dir__`。
2. `importlib` 成為套件屬性。已改用私有別名。
3. 缺少在新程序中執行 from-import 的測試。已新增，並保護 `__all__` 順序與 `dir()`。
4. 文件中的依賴用語不正確。已修正。

詳見 `tmp/lazy-load-dxf-dialog/review_1.md`。

## 限制

- 6 個偶發測試這輪第一次失敗。前一天沒有人使用電腦時，同樣的全套一個都沒失敗，這輪則在晚上執行。本案只改 DXF 套件入口的載入方式，不碰任何畫面或焦點邏輯，這 6 個都已在已知偶發清單中，重跑後也都通過。不能排除測試啟動變快，改變了 GUI 測試同時執行的時序，但沒有證據顯示兩者有關。
- 沒有實際執行打包。改為靠靜態檢查確認：`main.py` 直接匯入四個擁有模組之中的三個，第四個（`importer`）由 `dialog.py` 匯入。

## 暫存資料

`tmp/lazy-load-dxf-dialog/` 只保留 `review_1.md`、`review_1_raw.md`、`focused2.out`、`boundary2.out`、`full_1.out`、`verify_last.md`；其餘 658 個檔案（第一輪 focused／boundary、diff、logs、results）壓縮到 `C:\archive\2026-12-20-lazy-load-dxf-dialog_tmp.zip`，已驗證完整。
