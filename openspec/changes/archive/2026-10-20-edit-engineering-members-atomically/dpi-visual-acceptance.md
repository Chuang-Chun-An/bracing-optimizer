# Windows 實際顯示縮放驗收（2026-10-20）

## 閱讀導航

- **P0 現在必讀**：下方「實際驗收結果」與「版面修正」。本次補足 tasks 5.2 的實際 Windows DPI 視覺檢查。
- **P1 實作前閱讀**：[design.md](design.md) D4、[verification.md](verification.md) 實作／Scenario 對照。
- **P2 需要時再讀**：`tmp/edit_engineering_members_atomically/dpi-*.json` 的記憶體狀態證據與 `dpi-*-regression.log`／`dpi-gui-final.log` 測試紀錄。

## 環境與方法

- 更新環境並重設 Computer Use 工作階段後，`sky.list_apps`、指定視窗的畫面擷取與操作均恢復；先前 native pipe／os error 2 阻塞解除。
- 使用本次專用 `tmp/edit_engineering_members_atomically/dpi_visual_qa.py`，載入記憶體 Project fixture、空成果與長支撐編號。沒有載入或保存 Y05／Y29 原始專案。
- Windows 顯示解析度為 1920×1080。透過 Windows「系統 → 顯示器 → 比例」實際切換 100%／150%，每一檔重新啟動 Tk fixture；沒有以 `tk scaling` 模擬代替。
- Fixture 只用 `GetDpiForWindow` 唯讀記錄實際 DPI：100% = **96 DPI**，150% = **144 DPI**。字型縮放由 Tk 啟動讀取，分別約 1.3333／1.9980。
- 使用 Computer Use 的當次截圖與真實點擊／輸入／捲軸拖曳驗收；截圖證據在對話工具紀錄中，未重新解碼或另存截圖 payload。
- 驗收後已將 Windows 比例還原原值 **125%**，fixture 記錄恢復為 **120 DPI**；關閉本次開啟的設定及記憶體測試程式。

## 實際驗收結果

| 檢查 | Windows 100%／96 DPI | Windows 150%／144 DPI |
| --- | --- | --- |
| 長支撐編號 | 詳情標頭及 Jack 子表單可換行閱讀 | 詳情標頭及 Jack 子表單可換行閱讀 |
| Jack 單支／雙支 | 第二欄顯隱、欄寬對齊、取消／完成可操作 | 第二欄顯隱、欄寬對齊、取消／完成可操作 |
| Jack 錯誤訊息 | 第二目標留白時顯示原因，按鈕不被遮蔽 | 相同錯誤可閱讀，按鈕不被遮蔽 |
| Jack 母草稿 | 子設定完成不直接寫正式 row；列有未套用標記 | 摘要的「尚未套用」完整換行，正式表格仍保留舊值 |
| 三組斷點 | 三欄位置／側別可見；位置可取得焦點及編輯 | 三欄位置／側別可見；位置可取得焦點及編輯 |
| 整筆套用可達 | 捲到操作列後可點擊；第一槽由4500採用為4501，其餘兩槽保留 | 捲到操作列後可點擊；Jack由1/[2]採用為2/[2,4]，三槽保留 |
| 取消修改可達 | 較小1600×900視窗可捲至按鈕；非法草稿放棄並恢復正式4501 | 斷點附加非法字元後取消，恢復4500並清除列未套用標記 |

範圍包含1600×900測試視窗及最大化畫面。這是操作可讀性與可達性驗收，沒有將正式預覽縮放倍率當作 Windows 顯示比例，也不重新判定工程／Solver 合法性。

## 發現的版面問題與修正

1. Jack 摘要原先固定 `wraplength=210`，在較窄詳情區會截掉末尾「尚未套用」。改為依摘要容器實際寬度，扣除設定按鈕及間距後換行，使未套用狀態可見。
2. 詳情 canvas 原先先於捲軸 pack，窄欄位時 canvas 的預設需求寬度會吃掉捲軸。改為先替捲軸保留寬度，再讓 canvas 填滿剩餘空間，確保底部套用／取消可到達。

兩項都在既有 Main 詳情版面內修正，不新增編輯工具、工程規則、錯誤標色或自動修改資料。

新增真 Tk 回歸 `SupportJackSettingsGuiTests.test_narrow_detail_keeps_pending_summary_and_bottom_actions_reachable`，驗證摘要及設定按鈕不互相遮蔽、捲軸有可見寬度，並在捲到底後確認三槽與兩顆母層按鈕均在 viewport 內。

## 狀態證據

- `tmp/edit_engineering_members_atomically/dpi-100-applied.json`：96 DPI、正式第一槽4501、其餘槽6000／7000。
- `tmp/edit_engineering_members_atomically/dpi-100-cancelled.json`：取消後母草稿與正式槽位一致。
- `tmp/edit_engineering_members_atomically/dpi-150-applied.json`：144 DPI、正式 JackCount=2、TargetJackRegions=[2,4]。
- `tmp/edit_engineering_members_atomically/dpi-150-cancelled.json`：取消後三槽恢復4500／6000／7000。
- `tmp/edit_engineering_members_atomically/dpi-restored-runtime.json`：還原 Windows 125% 後的120 DPI；既有 Tk 字型比例不冒充新啟動比例。
- `dpi-layout-regression.log`：新增精準真 Tk 版面回歸 **1 passed**。
- `dpi-core-regression.log`：草稿、交易及 Application／Presentation 邊界 **32 passed**。
- `dpi-gui-final.log`：完整Jack、整筆草稿與主畫面版面真Tk回歸 **35 passed**，無skip。
- 本案 **20/20 tasks** 完成，OpenSpec嚴格驗證及最終狀態見 [verification.md](verification.md)。
