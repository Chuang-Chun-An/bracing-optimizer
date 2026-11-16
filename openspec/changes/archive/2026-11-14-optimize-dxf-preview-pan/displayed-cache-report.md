# 正常畫布快取研究：目前取圖方案不採用

## 閱讀導航

- **P0 現在必讀**：「結論與下一步」「三個獨立問題」。可先跳過取圖控制與原始資料。
- **P1 原型前閱讀**：「固定對照」「Y1A 與命中案例」「已驗與未驗」；[design](design.md) D10、[tasks](tasks.md) 第 13 組。
- **P2 需要時再讀**：「重現與證據」及 [前輪離屏調查](capture-diagnosis-report.md)。Solver、辨識、Main、歷史效能可跳過。

## 結論與下一步

**否決目前「從正常已顯示 Canvas 暫隱固定層後 PrintWindow 取圖」的方案。** 這不是否決所有影像 renderer，而是沒有找到符合目前邊界的可靠影像來源及完成判定。產品沒有修改，仍為 M2＋8ms；未安裝試驗影像、未量 pan 速度、未恢復 11.2／11.3，也不可結案／歸檔。

三個獨立程序、正常／反轉／正常順序、每條件 20 次：正常來源也可能取回「改變前」的完整舊影像。世界層在 Tk 事件排空後取圖，無額外來源同步的 120 次有 51 次錯誤；加來源 GDI＋DWM 同步仍有 35/120 錯誤。所有這 86 次錯誤都精確等於當次「尚含固定框」的完整預期 SHA。**來源在螢幕內、API 成功、目的 bits 已同步，依然不是世界影像已完成的證明。** 這是快速受控狀態切換的診斷結果，不是日常故障率或產品 FPS。

此研究把前輪建議的正常來源候選實際測完，不應再把它列成尚未驗的新解法。建議停止這兩種 PrintWindow 時序方案。若繼續影像方向，需要的是能直接產生世界層像素、並有明確完成契約的繪圖能力；需另評估架構與 scope，不能以多等一下、重取到成功、兩張相同 hash 或一般畫面標記替代。不自行換 backend 或新增產品任務。

## 三個獨立問題

1. **合成影像無法一般性地還原世界層。** 正常 `coordinate_axis` 同時含原點軸及固定資訊框；框的白底會遮住世界內容。已用兩張已知合成場景證明：紅／藍矩形藏在同一不透明框下，完整 composite 的正確像素完全相同，正確 world 像素卻不同。故不能只把截圖中的框塗白，再宣稱還原了世界；即使 capture 完美，也遺失了被遮住的內容。此反證的預期來自已知完整矩形像素，不靠待驗 capture 生成。
2. **暫隱後取圖缺少可靠完成判定。** 暫隱固定／hover 層後，必須讓正常 Canvas 顯示一次世界單獨畫面，再取圖、還原。測試已發生舊固定框及還原後取到世界單獨畫面；來源同步未消除。測試沒有像素完整性證書，也未證明這段額外 paint 不會被使用者看到；沒有宣稱必然閃爍或已完成視覺驗收。外部測試 `update()` 不得移入產品 handler。
3. **native coverage 不等於 raster coverage。** M2 可以保留畫布外圖元，但正常 client capture 只有目前畫布像素。已建立且跨過畫布邊緣的長線／文字，在 bitmap 中仍被截斷。沒有可靠補入像素的能力時，移動後可能缺圖；本研究用保守必要條件拒絕，不擴大資格、不取消裁切、不把 bbox 當完整性證明。

## 固定對照

使用同一正常 Canvas 的自有 HWND，840×600、位置 0,0；只建立一個自有洋紅色遮擋視窗作 exposed／covered 對照，不移到離屏、不截桌面、不讀其他程序。來源同步控制為 none／GdiFlush＋DwmFlush；目的 DIB 一律同步後才解讀，不建立 PhotoImage。

每程序 2 種遮擋 × 2 種同步 × 20 次 × 4 階段＝320 次，三程序共 **960 次比較**。其中 **720 次**屬 Tk 排空後的 composite／world／restored；另 **240 次**是「改 item state 但未排空 Tk」的負面控制，不能混入已完成畫面。各程序另有 4 次遮擋反例取圖，共 12 次，與主表分開。每五次含一次合法白底空世界，其正確答案是白色，不能因全白判錯。

| Tk 已排空的階段 | 無額外來源 fence，錯誤／120 | 來源 GDI＋DWM，錯誤／120 |
| --- | ---: | ---: |
| composite：世界＋固定白框 | 57 | 41 |
| world：暫隱固定白框後 | 51 | 35 |
| restored：恢復固定白框後 | 44 | 26 |

主表共 254/720 次不符完整預期；所有 86 次 world 失敗精確等於當次 composite 預期，所有 70 次 restored 失敗精確等於當次 world 預期。負面控制另為 192/240 次不符，不當成正常完成條件。來源 GDI／DWM 及目的 API／GdiFlush 均成功，仍不能宣告畫面正確；也不能由此精確歸因到某個 Tk／Windows 內部 native 函式。

獨立 oracle 僅畫已知整數矩形／背景，Pillow 只建立合成預期、比較與保存，不繪製工程圖。所有失敗保留；沒有 sleep、重試直到通過、改容差或挑選成功輪。探索 pilot 與舊 fixture 另存，不列為正式矩陣。正式三輪及後續 fixture／Y1A 使用相同最終工具 SHA。

## Y1A 與命中案例

Y1A 沿現有 importer／workflow／正常 renderer 開啟，畫布 1000×600；以既有 baseline bounds 及中心放大 4／8 倍，只量化分層、bbox 與原 coverage 條件，不安裝影像、不執行 image pan。來源 DXF SHA 與舊基準相同。

| 視野 | 可見世界圖元 | bbox 超出 client 內緣的圖元 | member hits | 結論 |
| --- | ---: | ---: | ---: | --- |
| 基準全圖 | 1435 | 0 | 169 | 小整數位移通過結構必要條件，取圖完整性仍未證實，禁止安裝 |
| 中心放大 4 倍 | 351 | 53 | 55 | 拒絕一般整張 bitmap 移動；部分目標也會改變正常 culling |
| 中心放大 8 倍 | 49 | 26 | 9 | 同上，畫布外原生內容不在 capture 中 |

bbox 超界是保守拒絕條件，不代表這些圖元目前畫錯或每方向移一點必缺圖；本研究沒有精細方向性／區塊證明。全圖 0 超界亦不是一般安全證書。0.5px 拒絕、1200×300px 大跳依原 coverage／culling 拒絕；候選沒有通過取圖 gate，故沒有宣稱已實作 fallback／life-cycle 的 image pan。

另以 **13 組** idle／pick_start／pick_end × 全部／指定／未設定高程，加來源隱藏聚焦、角色隱藏、waler／corner 工具，包含同 handle 幾何＋文字及非空三類 hits（全部場景 2／2／1）。正常暫隱與注入例外兩條路徑都精確還原 native items 的 identity／順序／選項／state、hit records、bounds／coverage／guard；result 與 selection 不變。Y1A 正式 Review 序列化在各組前後不變，setup callback errors 為空。

這些是 state／命中還原通過，**不是逐步 image-pan 像素驗收**。13 組 fixture 的 composite 前後是否同 SHA 另如實保存在 raw；因取圖時序本身不可靠，不用同 API 的相同／不同證明螢幕已恢復或工程圖文字已完整。Y1A 的前後 capture 當次同 SHA，亦不補認取圖 gate。人工「拖動改善、無漏圖或回跳」仍只對應先前 M2＋16ms。

## 已驗與未驗

- 已完成：分層反證、已知像素固定對照、來源同步對照、Y1A／非空命中案例的結構檢查、正常／例外 state 還原、正式資料與產品 SHA 核對。
- 未通過：一般可靠最新世界影像、一般安裝前完整性、無可見干擾的分層取圖。故不進行 image 安裝／拖動／效能與完整資源 gate。
- 未證實：精確內部合成時序、任意工程畫面的取圖證明、長線各方向精細 raster coverage，以及任何新 renderer 的效益。
- 產品未改；本輪沒有重新跑產品 regression 或主張新增產品效能。未改 Domain／Solver／Main、偏好／保存格式、長期 Architecture／Workflow，沒有 Git mutation／sync／archive。

## 重現與證據

- [工具](../../../../tools/investigate_dxf_displayed_cache.py)、[最終工具副本](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/final-source/investigate_dxf_displayed_cache.py)、[summary／manifest](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/summary.json)、[summarizer](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/summarize.py)。三輪順序 normal／reverse／normal，PID 與全部 source SHA 存 raw。
- [第一輪](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-1/diagnosis.json)、[第二輪](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-2/diagnosis.json)、[第三輪](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-3/diagnosis.json)。例：[同步後仍有固定框](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-1/world_after_drain-gdi_dwm-actual.png)、[正確 world 預期](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-1/world_after_drain-gdi_dwm-expected.png)，該對差異 18,290 pixels，bbox 精確為固定框範圍。
- [13 組最終 fixture](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/fixtures-final/diagnosis.json)、[Y1A](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/y1a/diagnosis.json)、[Y1A setup 與正式序列化檢查](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/y1a/setup.json)。目錄內保留 composite／world-only／restored PNG；不得當任意 capture 都可靠的展示。
- [合成紅色世界預期](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-1/ff0000-world-expected.png)、[藍色世界預期](../../../../tmp/dxf_preview_pan_investigation/displayed-cache/confirmed-1/0000ff-world-expected.png)。兩者的 composite 預期均為整張白色；raw 同時保存實際 capture 是否符合，不用壞 capture 反向定義正確答案。

在 repository root 以既有 `.venv/Scripts/python.exe -B -X utf8` 執行工具的 `--mode synthetic --count 20 --output <新目錄>`；第二輪加 `--reverse`。`--mode fixtures` 另存；`--mode y1a --source <原 DXF>` 另存。工具不作連續圖面效能測量。三輪 GDI handles 的 before／after 與 USER 計數保存在 summary，沒有作完整 leak／32 MiB／surface 上限驗收，也不將程序暖機當成已證實的 USER 增量原因。
