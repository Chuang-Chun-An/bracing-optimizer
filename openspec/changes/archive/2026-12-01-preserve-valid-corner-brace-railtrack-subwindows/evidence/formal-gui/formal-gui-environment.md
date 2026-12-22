# 正式 GUI 測試環境

## 閱讀導航

- **P0／現在必讀**：環境結論、Tcl/Tk 初始化結果。
- **P1／驗證時閱讀**：完整 suite 的執行方式與環境變數。
- **P2／需要時再讀**：原始日誌 `full-suite-formal-environment.txt`。

## 結論

正式測試程序可以初始化 Tcl/Tk，建立、更新並銷毀 `tkinter.Tk` root；Windows desktop session 與 `win32` windowing system 可用。先前的 `init.tcl` 錯誤已排除，未透過 skip、mock GUI initialization 或修改測試取得結果。

## 環境

| 項目 | 值 |
| --- | --- |
| Workspace | `C:\Users\ChunAn\support_distribution_uv` |
| Git revision | `03df9a6bb3a0c48a5c7776c634d78e699e1acc91` |
| Python | `C:\Users\ChunAn\support_distribution_uv\.venv\Scripts\python.exe` |
| Python version | 3.12.6 |
| OS | Windows 11 `10.0.26300` |
| Tcl patchlevel | 8.6.13 |
| Tk patchlevel | 8.6.13 |
| Windowing system | `win32` |
| Tk root | create／update／destroy 成功 |

## Tcl/Tk library 設定

專案本身沒有定義 `TCL_LIBRARY`／`TK_LIBRARY` 標準設定。未設定時，Python 3.12 可載入 `_tkinter`，但 Tcl 找不到可用的 `init.tcl`。本次只在測試程序內指定：

```text
TCL_LIBRARY=C:\Program Files\Git\mingw64\lib\tcl8.6
TK_LIBRARY=C:\Users\ChunAn\AppData\Local\Programs\Python\Python312\tcl\tk8.6
```

此設定沒有寫入系統、repository 或使用者環境。測試仍使用 implementation verification 相同的 workspace、Python virtual environment、Git revision 與 working tree。

## 正式命令

```text
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

完整輸出保存於 `full-suite-formal-environment.txt`。執行結果為 4,233 個 test methods、2,688.253 秒，且沒有 Tcl/Tk initialization error。
