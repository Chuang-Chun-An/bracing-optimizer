# 黑圖根因續查：目前離屏取圖路徑仍不採用

## 閱讀導航

- **P0 現在必讀**：「結論與下一步」「已證實與尚未證實」。可先跳過詳細呼叫與原始資料。
- **P1 實作前閱讀**：「固定對照」「安裝前拒絕能力」；[design](design.md) D9、[tasks](tasks.md) 第 12 組。
- **P2 需要時再讀**：「原工具回歸」「來源與重現」及 [前次原型報告](image-cache-prototype-report.md)。工程規則、Solver、Main 與歷史效能數字可跳過。

## 結論與下一步

**後續更新**：本報告下述正常來源候選已依使用者同意實測，結論亦不採用；現在先讀 [正常畫布研究](displayed-cache-report.md)「結論與下一步」。本報告保留第 12 組當時的根因調查證據，不再將正常來源列為未驗解法。

**停止把目前的 PrintWindow 路徑當作可靠的離屏 renderer。** 已確認失效發生在來源視窗畫面到取圖的鏈路；不是一律多等一次 Tk idle、補一次 GdiFlush 就能解決。根因調查完成不代表已修好黑圖，產品繼續維持 M2＋8ms。

三個獨立程序共 1,440 次主要取圖對照：同一次 PrintWindow、同一塊 DIB，同步前後 bytes **零次改變**；移出畫面後再修改內容的 240 次，全部取得精確等於「修改前」的舊圖，四種同步控制都一樣。這比「畫面是否全黑」更關鍵：即使非黑圖、API 成功、尺寸正確、連續讀取相同，仍可能是過期畫面。

本輪**沒有**改產品或重新量效能，沒有恢復 11.2／11.3 的採用資格。若繼續影像方向，下一個候選應先研究「從正常已顯示的世界圖層建立有限快取」，避開額外離屏視窗；需另寫清固定資訊分離、邊緣 coverage 與安全拒絕的隔離驗證方案。它尚未證明可行或較快，本輪不實作；也不自動換 backend。

## 已證實與尚未證實

| 問題 | 證據／判定 |
| --- | --- |
| CPU 直接讀 DIB 是否缺同步 | 舊工具確實在 PrintWindow 後直接讀 bits，缺少文件要求的 GdiFlush；新診斷依 contract 同步。**但本輪 1,440 對讀取前後完全相同，不能把此缺陷說成已觀察黑圖的修法** |
| 是否在 PhotoImage upload 或銷毀 surface 才變黑 | 最小案例及原 role-hidden 同類回歸，都在 upload／銷毀前直接從 DIB 取得全黑；已排除它們作為這次重現的必要原因 |
| 是否角色篩選／工程幾何把畫面清掉 | 零圖元白底的最小 Canvas 也會全黑；實際 role-hidden 取圖 Canvas 白底、有 6 圖元，同步後仍全黑。篩選本身不能解釋背景消失 |
| Tk 已接受新內容是否表示取圖最新 | 不成立。移出後修改背景／圖元並排空 Tk 事件，取回內容仍精確等於舊 frame SHA；不是主觀上「看起來相似」 |
| GdiFlush／DwmFlush 是否可靠修好離屏 | 不成立。冷啟動離屏、離屏後更新、hidden 各 240 次都未取得預期當前內容；同步成功回傳也未改變結果 |
| DwmFlush 是否解釋所有偶發黑圖 | **未證實。** 一個已初始化空白畫布黑圖，在同 HWND、未改 Tk 內容下，經 DwmFlush 後重取變白；第二次取圖也增加了時間／呼叫，不能獨歸因 fence。其他源同步控制也有零失敗樣本 |
| Tk 繪圖與 Windows 合成內部哪個函式未完成 | **尚未精確分開。** trace 有 Map／Configure／Expose／Destroy 及尺寸、items、HWND，但不是 native paint 完成的 stack 證據。沒有宣稱某個 event 就能保證完整輸出 |
| 原 fixture 目前是否修好 | 沒有。正式 baseline（目的 DIB 同步後才 upload）在第 11 組 role-hidden／large-release 再次黑圖；暖機來源 GDI＋DWM 的當次 13 組通過，僅是受支持初始化條件下的證據，不覆蓋冷離屏／離屏更新失敗 |

## 固定對照

每個程序 20 次 × 6 情境 × 4 控制＝480 次主要取圖，順序正常／反轉／正常；三個 PID 不同。非空內容以不同背景／色塊編碼 frame，整張預期像素由已知整數矩形推導，**不依賴另一個 PrintWindow 當正確答案**。合法空場景保持全白，不把空白當錯誤。所有操作只針對本程序建立的已知 Canvas／遮擋視窗，不抓桌面或其他應用。

控制依序為：無來源 fence、來源 GdiFlush、來源 GdiFlush＋DwmFlush、在初始化且仍位於螢幕內時做 GdiFlush＋DwmFlush。每次 PrintWindow 後另從同一 DIB 讀同步前／後 bytes；沒有第二次繪圖或取圖介於兩次主要讀取之間。失敗時按固定奇偶交替再做一次直接重取或 DwmFlush 後重取，共 721 次次要取圖，不作盲目重試直到通過。

| 情境 | 無來源 fence 錯誤／60 | 來源 GDI 錯誤／60 | 來源 GDI＋DWM 錯誤／60 | 暖機時 GDI＋DWM 錯誤／60 |
| --- | ---: | ---: | ---: | ---: |
| 首次建立於螢幕內，被自建視窗遮擋 | 0 | 0 | 0 | 0 |
| 先在螢幕內初始化，再移到畫面外 | 0 | 0 | 0 | 0 |
| 移到畫面外後重新修改內容 | 60 | 60 | 60 | 60 |
| 首次直接建立於畫面外 | 60 | 60 | 60 | 60 |
| 初始化後 hidden | 60 | 60 | 60 | 60 |
| 合法白底、零圖元空場景 | 1 | 0 | 0 | 0 |

移出後更新的 240 次失敗全部等於各自初始化時的整張 frame SHA，而不是目標 SHA。冷啟動／hidden 的失敗不允許進入快取；上述 raw 取圖是為了診斷邊界，不是允許隱藏視窗採用黑圖。

三個程序的 API 與 GdiFlush 回傳均成功，DwmFlush HRESULT 均為 0。這些值沒有保證當前像素正確。例：[空場景全黑](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/confirmed-1/empty-none-after.png)、[正確全白](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/confirmed-1/empty-none-expected.png)；該次 viewable=true、items=0、尺寸 840×600，GDI 同步前後仍全黑。

這批各程序 GDI handles 都是 25→25，USER handles 22～23→38～40，是診斷觀察；未精確區分暖機或累積原因，不宣稱完整資源驗收。本輪沒有調整 GC／GDI batch policy，也不把此批工具記憶體當產品上限證據。

## 安裝前拒絕能力

已知完整參考的合成試驗能拒絕黑圖、舊圖、部分圖及錯尺寸，合法空場景仍可通過。但是一般工程畫面沒有預先可信的正確 bitmap SHA，這種 oracle **不能直接變成產品判定**，也不能在工程圖加測試色塊冒充保證。

另外製作了保留兩個標記像素、只破壞其他區域的部分圖與舊圖：標記檢查通過、完整比較失敗。真實離屏案例也證明連續相同 SHA 可以是舊圖。因此：

- hidden、尺寸／generation／coverage 不符、API／同步明確失敗，可以在安裝前拒絕並回向量流程。
- 全黑等異常可作保守 fallback 線索；通過顏色檢查不代表完整。合法空白／單色不能一律視為壞圖。
- 小標記與連續兩次相同不能證明一般內容最新、完整；本輪沒有找到符合需求的通用安裝前證明。
- 對冷啟動離屏或離屏後內容更新，維持不採用；不能將 viewable／Expose／after_idle／API true 當繪製完成證書。

[拒絕能力試驗](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/rejection.json) 與 [工具](../../../../tools/check_dxf_capture_rejection.py) 只作診斷，不會改正式工程圖或建立資格／像素容差新政策。

## 原工具回歸

保留失敗原型檔 SHA，用 runtime 替代追蹤取圖，沒有修改原型／產品檔。正式兩組都只把 **GdiFlush 後**的像素送測試 PhotoImage；baseline 沒有額外來源 fence，另一組在暖機仍於螢幕範圍內時加入來源 GDI／DWM fence。

| 正式診斷組 | 實際結果 |
| --- | --- |
| 無額外來源 fence、目的 DIB 已同步 | 第 11 組 role-hidden 的 large-release 失敗；176 次比較中有 1 次黑圖，329,950 像素不同、hits 仍為 (0,2,0)。396 對 bitmap 讀取同步前後相同；在 preparing-cache 的原始 bitmap 就已全黑（白底、6 items、API／GdiFlush 成功、位於 x/y=20000） |
| 暖機時來源 GDI＋DWM fence、目的 DIB 已同步 | 當次 13 組／208 次正常 full 像素與 hits 比較、5 個 lifecycle 案例通過；476 對 bitmap 讀取沒有同步前後差異 |

這將同類實際失敗定位到 upload／銷毀之前的來源取圖階段，並支持「先在螢幕內完成來源更新」是必要候選條件。但只有一對原工具診斷、加入 trace 會改變時序，且四種控制皆無法處理冷離屏／離屏更新；不能稱為一般離屏修復或恢復採用。正常 full 的像素比較仍經取圖 API，不能單靠兩次同 API 比較排除共同擷取缺陷；所以另有獨立已知像素的主要對照。

最初探索入口曾把同步前快照交給**測試** PhotoImage，不符合 D9 的隔離條件；已修正為同步前資料只寫 trace，再按固定兩組重跑。早期 fixture-none／fixture-warm-dwm 的資料保留為探索，不作正式回歸／採用證據；沒有修改產品。正式 baseline 的新失敗也完整保留，未重跑直到挑中成功結果。所有帶診斷報告頂層強制為 `diagnostic_only`，不能供效能入口的同 SHA 品質 gate 使用；沒有建立新效能數字。

## 來源與重現

- [三程序 summary／raw manifest](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/summary.json)、[固定 runner](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/run-confirmed.ps1)、[summarizer](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/summarize.py)。前面的 pilot／round-1 是探索，正式結論只採 confirmed-1～3；後者使用跨情境唯一 frame ID。
- [baseline fixture 診斷／新黑圖](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/fixture-postflush/fixture-diagnosis.json)、[暖機 fence 診斷](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/fixture-warm-postflush/fixture-diagnosis.json)、[主要對照工具副本](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/final-tool-source/investigate_dxf_preview_capture.py)、[正式 fixture 追蹤工具副本](../../../../tmp/dxf_preview_pan_investigation/black-frame-diagnosis/trace-final-tool-source/trace_dxf_preview_capture_fixture.py)。
- [CreateDIBSection](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-createdibsection) 要求直接存取 bits 前同步；[GdiFlush](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-gdiflush) 處理呼叫執行緒目前 batch，不能視為 Tk 完整場景繪製完成。
- [DwmFlush](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/nf-dwmapi-dwmflush) 的保證範圍是呼叫應用排入的 DirectX 更新，不是任意 Tk 離屏內容的完成證明。本輪的直接對照亦未修好離屏更新／冷啟動。
- [Tk 8.6.13 TkWinChildProc](https://github.com/tcltk/tk/blob/core-8-6-13/win/tkWinX.c) 處理 WM_PAINT，但該檔未處理 WM_PRINT／WM_PRINTCLIENT；Windows 的 [WM_PRINTCLIENT contract](https://learn.microsoft.com/en-us/windows/win32/gdi/wm-printclient) 要求應用自行實作。這與直接要求完整 client 離屏輸出的能力不足相符，**是原始碼支持的推論，不是已取得 Windows／Tk 內部 stack 的根因證明**；不由此宣稱 flags=3 的私有實作細節。

在專案根目錄可用現有 `.venv/Scripts/python.exe -B -X utf8` 執行：

```powershell
.venv/Scripts/python.exe -B -X utf8 tools/investigate_dxf_preview_capture.py --output tmp/capture-diagnosis-replay --count 20
.venv/Scripts/python.exe -B -X utf8 tools/trace_dxf_preview_capture_fixture.py --output tmp/capture-fixture-replay --barrier warm_dwm
```

重現的偶發黑圖可能落在不同次數／情境；冷離屏與離屏後修改的失敗則有上述固定資料。未改產品、依賴、backend、正式偏好／工程模型；本輪 12.1～12.3 調查完成，原 11.2／11.3 及整個 change 的未完成驗收仍保留。
