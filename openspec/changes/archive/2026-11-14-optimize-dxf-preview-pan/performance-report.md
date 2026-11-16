# DXF pan：M1、游標與 M2 實測（產品收尾完成；工程目標未達）

## 閱讀導航

- **P0 現在必讀**：「本次產品收尾決策」「本輪證據狀態」；D8～D11 研究及下方歷史量測可先跳過。
- **P1 實作前閱讀**：「持續拖動」「跨區域」「瓶頸隔離」，以及 [design.md](design.md) D3／D6、[tasks.md](tasks.md) 第 3～5 組。
- **P2 需要時再讀**：資源、測試、重現與歷史證據。Main／Solver／工程規則可跳過。

## 本次產品收尾決策（2026-11-13）

正式交付基線為 M1 reusable scene、latest-position coalescing、guarded rebuild、release 合併一次 final FULL_SCENE、viewport／Canvas／hits 同步、lifecycle／generation 保護、專用父容器游標、M2 每側 10% prepared margin、原生圖元 budget／adoption guard／fallback，以及 PAN_INTERVAL_MS = 8。DesignZone preview annotations 保持停用。

本次完成的硬 gate 是顯示／命中／filters／工具／正式資料隔離正確性、生命週期、資源釋放、必要回歸與 boundary、目前 M2＋8ms 的人工拖曳驗收及 OpenSpec implementation verification。任何真實 correctness regression 都阻擋收尾。

33 ms median／50 ms p95／同輪原始 baseline median 改善至少 75% 保留為未達的 initial engineering target，不改寫既有數據，也不作為必須新增架構的產品 Blocking。首步／ready／跨界／release 的全部數據及歷史 ready +24% 無法回溯的原因保留為已知限制；不得隱藏新發現的 correctness 或不可接受 UX 問題。

D8／D9／D10 為 Rejected，不再執行；D11 為 Deferred research／non-blocking follow-up，technical feasibility 與 product adoption 均未成立，不建置 C extension、不改產品依賴或打包。M3 未觸發。下文研究規劃、當時缺口及否決記錄保留作歷史，不能解讀為本輪工作指令。收尾後才另開全面 DXF Preview review；本輪不擴張 wheel／resize／selection／hover 等優化，也不自動 sync／archive。

### 本輪證據狀態

2026-11-13 只驗證已採用 M1／cursor／M2 每側 10%／8ms，不執行任何新候選。三個獨立程序使用未改的 `--product-pan-probe --rounds 1`；每程序 sustained 首步外 20 次，另列一般跨界、dense、大跳各 3 次及 reverse 42 次（median/p95 去首步）。[執行入口](../../../../tmp/dxf_preview_pan_closure_20261113/run_product.py)、[summary](../../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json) 保存原始 command、raw SHA、source／工具 SHA；原始 [1](../../../../tmp/dxf_preview_pan_closure_20261113/product-1.json)、[2](../../../../tmp/dxf_preview_pan_closure_20261113/product-2.json)、[3](../../../../tmp/dxf_preview_pan_closure_20261113/product-3.json) 不覆寫既有配對。

四份產品 source、五份工具 SHA、Y1A hash、Python 3.12.6 x64／Tcl-Tk 8.6.13、Windows build、Tk scaling 1.334646962233169、Canvas 1000×600、bounds、roles／elevation／selection／mode 與 11 月 11 日最後產品 raw 相同。**本輪結果明顯較慢，不能繼續以舊 65～67 ms 作為最新成績，也不能在缺乏同時段舊版對照下歸因為程式 regression 或某種系統原因。**讀檔／辨識與 cached Dialog 也變慢；只記錄差異，不擴張效能研究或新增架構。

單位 ms，三個程序依序列出；這是工具 input-to-applied／Tk drain，不是螢幕 FPS：

| 指標 | 程序 1／2／3 |
| --- | --- |
| Sustained median | 305.515／256.816／231.900 |
| Sustained p95 | 365.984／300.499／369.544 |
| Sustained max | 403.390／311.964／402.808 |
| 全圖 press-to-first | 413.875／292.897／319.703 |
| 全圖 press drain | 0.382／0.297／0.243 |
| 全圖路徑 ready | 931.757／665.054／812.973 |
| 全圖 release | 578.215／649.797／178.495 |
| 一般 recenter median | 78.883／62.231／47.229 |
| Dense median | 51.783／63.706／31.524 |
| Large-jump median | 30.288／31.122／23.583 |
| Reverse median | 105.366／90.170／67.536 |
| Reverse p95 | 377.070／283.787／209.804 |

首步包含工具刻意的約 16.7 ms producer 間隔。所有路徑的 first-step／ready／press／release、逐步 CPU／wall、max、memory 與 full 次數保留於 summary/raw；跨區 3 次小樣本不報 p95。

| 路徑 | 每程序 motion FULL／輸入數 | 三程序 max ms | peak native items |
| --- | --- | --- | --- |
| sustained | 0/21 | 403.390 | 1449 |
| recenter | 0/3 | 85.502 | 485 |
| dense | 1/3 | 168.295 | 200 |
| large_jump | 1/3 | 347.796 | 485 |
| reverse | 7/42 | 420.093 | 485 |

15 個路徑正式 serialization 相等、callback errors=[]、每次 release FULL=1；sustained motion FULL=0。prepared 範圍／圖元峰值與舊版相同，未回退 M2 或 8ms。三程序累積 process peak working set MiB：219.234／219.258／220.164；這不是 prepared 私有配置量，不以跨日峰值相減證明 32 MiB guard。資源釋放與 budget／ratio／異常 fallback 由本輪 native fixtures 核對。

| 初始化 ms | 程序 1／2／3 |
| --- | --- |
| 初次讀檔＋辨識（分列） | 19834.379／27753.072／30768.560 |
| Cached Dialog 至 ready | 23019.377／30388.811／26879.197 |

各 raw 的 `setup_trace` 保存 Dialog／widget、snapshot、restore／座標投影、正常 full 與 Tk drain 的 nested inclusive／exclusive 時間。只比較同一時間線，不相加 medians；本輪 motion 主量測沒有內部 flush timestamps，不拿舊 8ms 診斷的約 7～8 ms flush／49～55 ms 後段冒充目前分解。歷史 ready +24% 根因仍未知，未假裝修復。

[現行產品獨立等價](../../../../tmp/dxf_preview_pan_closure_20261113/product-equality.json)：5 路徑／72 motions 逐步與停用 preparation 的正常 full renderer 比對 native 種類／座標／樣式／tags／順序及三類 hits，正式 serialization 相等、callback errors=[]。此診斷時間不列入 benchmark。

**11 月 13 日測試快照（保留失敗，不代表最新結果）**：[focused-native](../../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json) 58/58、無 skip；[boundary](../../../../tmp/dxf_preview_pan_closure_20261113/boundaries.json) 16 run、15 pass、1 既有 tmp UTF-8 BOM error；[final regression](../../../../tmp/dxf_preview_pan_closure_20261113/final.json) 429 run、427 pass、2 failure、無 skip。其一為既有診斷代碼清冊；其二是 `not-created/keyboard` 的 foreground HWND 由 66060 變 65926，該案例的 selection／focus assertions 已通過。相同案例在目前版及保存的 pre-pan 子系統各 3 個獨立程序均通過（[對照](../../../../tmp/dxf_preview_pan_closure_20261113/focus-comparison.json)）；原因未證實；11 月 14 日 disposition 見下方，這次失敗不改記 pass。

兩次啟用額外 60 秒定時 thread dump 的完整執行曾在不同既有案例異常終止，access violation 記錄保留於 [attempt1](../../../../tmp/dxf_preview_pan_closure_20261113/final-attempt1-native-crash.log)／[attempt2](../../../../tmp/dxf_preview_pan_closure_20261113/final-attempt2-native-crash.log)。第三次只移除診斷用定時 dump，fatal crash reporting、全部測試模組／順序／assertions 不變，429 cases 跑完；這不證明崩潰根因已解決。第一輪沙箱 Tcl 初始化失敗的 32 tests／3 類別 skipped 亦保留於 focused.log，不計為 GUI 通過。

**人工 UX 已接受**：2026-11-14 使用者針對目前 M2＋8ms 回覆：**「已檢查全部情境，體驗可接受，未發現上述問題」**。[原始回覆及版本證據](../../../../tmp/dxf_preview_pan_closure_20261113/manual-ux.json)。已檢查全圖持續、放大跨 prepared 區域、快速反向、大跳、release、立即第二次拖曳、角色／高程篩選、selection 與至少一種工具；回覆確認持續與 release 停頓可接受，沒有漏圖、回跳、hit／selection 錯位或操作破壞。這是使用者實際回報，非代理觀察或錄影；不代表數值達到 33／50 ms，也不抵銷 foreground 回歸失敗。

**Disposition**：33／50／75% 初始目標仍未達；已採用產品保留，D8／D9／D10 rejected、D11 deferred 且 technical feasibility／adoption 未成立、M3 未觸發。沒有新增 C extension、依賴、backend 或打包變更。現行 benchmark／分段證據與目前版本人工 UX 已完成。2026-11-14 最新完整回歸 429 run、428 pass、1 既有清冊 failure，foreground 原 assertions 通過；16 組唯讀前後觀測一致。前次 foreground 失敗根因仍未知、保留 WARNING，不宣稱修復；[最新結果](../../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.json) 與 [disposition](../../../../tmp/dxf_preview_pan_closure_20261114/foreground-disposition.json) 完整保留。本次 apply 已完成、工程數值未達、沒有全綠宣稱，未自動 archive。

## 歷史：M1 階段結論

M1 已實作 coverage guard、圖元與三類命中位置同步移動、最新目標完整重畫、單次 release 收尾及 lifecycle 清理。其後已落實專用父容器游標及 M2 每側 10% 有限預備，保持正常 renderer 的資格、實際 viewport 與命中；沒有空間索引或 subset renderer。

最新局部修法為 PAN timer 16→8 ms。三對產品 sustained median 75.358／75.558／75.546→66.696／66.324／64.801 ms，再降 11.49～14.22%；往返 median 約 37～38→29～30 ms。完整重畫次數、峰值 items 及顯示／命中 contract 不變。首步／ready／部分跨區 max 仍有未解波動；原始 33／50 ms 與 75% 目標仍未通過。以下 M1、游標及 M2+16ms 各批保留歷史基準，不與最新數字混算收益。

使用者其後同意影像快取隔離可行性原型，已依 D8 實測並作出**不採用目前候選**的結論。初版同批持續段約 66→21～22ms，代價為跨區／尾端及全圖 release 約 139～165→590～606ms；後續修訂品質 gate 出現黑圖，最後版本未進入效能比較。詳見 [隔離原型報告](image-cache-prototype-report.md)，包含完整各階段、raw／SHA、通過／失敗／未測。產品未接入原型，以下「尚未獲准」文字保留其當時階段背景，不代表現在仍等待原型授權。

第 12 組 [黑圖續查](capture-diagnosis-report.md) 亦已完成，維持否決目前離屏取圖路徑。同步對照／來源 fence 是可靠性診斷，**不是新的速度比較**；未重新產生產品改善數字，也不拿一輪矩陣通過恢復影像採用。

第 13 組 [正常來源研究](displayed-cache-report.md) 完成，來源同步後仍取得舊固定框，亦無無干擾分層／一般完整性證明；此候選同樣不採用。Y1A 僅診斷全圖／放大後 bbox、state／hits／正式資料還原，沒有新增 pan 效能數字；不能拿 setup 時間、合成取圖頻率或 bbox 數量當產品改善。

2026-11-11 調查已補上三對最少記錄／完整記錄／原生事件對照，游標修法的產品直接首步由約 139～164 ms 降至 91～96 ms。M2 三對產品固定路徑的一般跨區 median 約 65～85→36～39 ms，42 步往返約 67→38 ms、full 42→7 次；低倍率持續段仍約 73～75 ms，**未達 median ≤33 ms、p95 ≤50 ms 與至少 75% 降幅的初始目標，不能結案**。各批保留各自基準，不互換最快值或將新舊時段差距當產品效益。

以下「基準與方法」至早期缺口保留第一批 M1 履歷：當批持續段改善 **51.62%～57.49%**，仍約 **211～213 ms**，motion full 已降為零。後續同批對照另列第 6 組及 M2 章節；**免除完整重畫仍不足以證明拖動流暢**。

原 M1 放大跨區域 27 次 motion 有 24 次 guarded full，因而進入有限候選比較後實作 M2。M2 降低重建頻率，不能直接解決 coverage 已充足時的剩餘成本；M3 未選用，整段 UX 仍未通過。

電腦操作介面重設後已恢復，已觀察目前 M2 的 Y1A 顯示、滾輪放大至 1.25×、雙擊中鍵回全圖至 1.00×。介面的 drag API 無法指定中鍵；使用者其後已回覆**「拖動改善，沒有漏圖或回跳」**，補上人工拖動觀察。此回覆不等於全部數值效能達標，也不以原生 Tk 合成事件冒充人工觀察。

## 基準與方法

基準是 apply 前工作樹的 DXF 子系統副本，**不是 Git HEAD，也不是第三版**：[hash manifest](../../../../tmp/dxf_preview_pan_baseline_20261110/manifest.json)。本輪不能回答第三版的精確速度差。

固定 Y1A SHA-256：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`；Canvas 1000×600、Tk 8.6.13、scaling 1.334646962233169。角色與來源全部可見、高程 all、未選取構件、idle；source geometry 982、text 68。bounds：`(311265.31840565265, 454552.80769001367, -750259.3858663574, -670373.4405131295)`。

執行順序 B1、M1-1、M1-2、B2、B3、M1-3，形成 AB／BA／AB 三對。各版本的產品 hashes、資料及顯示狀態相同，分別使用獨立 process。延遲為 handler＋scheduler 等待＋Tk drain；**不是螢幕 FPS**。不同時段探針不能直接混算加速比。

原始檔：[B1](../../../../tmp/dxf_preview_pan_paired/baseline-1.json)、[M1-1](../../../../tmp/dxf_preview_pan_paired/m1-1.json)、[B2](../../../../tmp/dxf_preview_pan_paired/baseline-2.json)、[M1-2](../../../../tmp/dxf_preview_pan_paired/m1-2.json)、[B3](../../../../tmp/dxf_preview_pan_paired/baseline-3.json)、[M1-3](../../../../tmp/dxf_preview_pan_paired/m1-3.json)；[彙整 JSON](../../../../tmp/dxf_preview_pan_paired/summary.json)。`tmp/` raw 是本輪證據，應保留。

## 持續拖動

每輪 21 步，首步另列，後 20 步統計；zoom 1×、每步 screen delta (2,1)。每對各 N=20，pooled 各 N=60。單位 ms。

| 配對 | baseline median／p95／max | M1 median／p95／max | median 降幅 |
| --- | --- | --- | --- |
| 1 | 436.626／471.605／473.901 | 211.239／284.168／307.335 | 51.62% |
| 2 | 496.756／546.398／585.431 | 211.154／300.660／320.164 | 57.49% |
| 3 | 478.530／536.345／556.415 | 212.527／314.438／321.701 | 55.59% |
| pooled | 472.753／545.526／585.431 | 211.897／307.335／321.701 | 不替代各對結果 |

含首步共 63 次 motion，baseline full=63，M1 full=0、pan updates=63；M1 每輪 release full=1。後 60 步 CPU median：baseline 437.5 ms、M1 187.5 ms。

| M1 分段（N=60） | median | p95 | max |
| --- | ---: | ---: | ---: |
| guard／coverage | 3.282 | 4.426 | 6.299 |
| Canvas move | 14.773 | 21.975 | 30.987 |
| hits 位移與 stamp | 1.869 | 2.953 | 13.621 |
| 座標軸 | 1.214 | 2.255 | 5.715 |
| pan flush 整體 | 21.580 | 30.562 | 42.911 |

各列 median 不能相加視為同一樣本。主要剩餘時間不在這些 Python 更新工作內，還須隔離 Tk 原生處理。

## 首步、收尾與準備

各列依第 1／2／3 輪列出，單位 ms；不混入持續段 p95。

| 階段 | baseline | M1 |
| --- | --- | --- |
| press callback | 0.148／0.364／0.119 | 0.904／0.588／0.470 |
| press 後 Tk drain | 148.128／237.287／168.700 | 251.640／221.352／277.874 |
| 第一個 motion＋drain | 434.966／464.558／437.350 | 213.459／249.667／198.052 |
| release 至完成 | 171.810／161.490／169.934 | 489.144／441.331／455.178 |
| cached Dialog 至 ready | 19842.459／18675.654／18350.787 | 19516.438／19375.065／22784.482 |
| 讀檔＋辨識（ready 前獨立階段） | 10857.192／20274.301／19765.908 | 18865.715／19226.983／19520.721 |

基準 release 不額外 full 且忽略 release 新位置；M1 採最後 release 位置並 full 一次。因此 release 不是同工作量的加速比較；M1 收尾約 0.44～0.49 秒仍獨立揭露。

主六檔尚無直接 press-to-first timestamp，press 與第一個 motion 間含 instrumentation，**不能把分段相加當精確端到端首步**。後續加上直接 timestamp 的單次額外 probe 是 449.867 ms（N=1，[raw](../../../../tmp/dxf_preview_pan_paired/residual-profile.json)），不替代三輪首步驗收。

M1 press 沒有建立完整索引、枚舉全部 native coords 或準備場景；cursor／hover 清理的後續 Tk 成本未完全拆開。第 3 輪 cached ready 比同對 baseline 增加約 24%，原因未定位；前兩輪約 -1.6%／+3.7%。不能以平均掩蓋第三輪或判為通過。

額外 facts 探測各 1187 筆，原 culling＋fact capture 合計 13.582／10.244／13.240 ms；對應 full 為 75.325／83.702／87.840 ms。此為 large-jump 結束後視野，**不是初始密集場景，也不是 fact 的純增量成本**；wrapper 有量測成本。

## 跨區域

每組各 N=9（每輪 3 步）。小樣本列 raw／median／max，不報 p95；單位 ms。

| 組別／路徑 | baseline median／max | M1 median／max | M1 motion full |
| --- | --- | --- | --- |
| recenter：4×，(24,8)×3 | 151.702／223.146 | 227.869／551.382 | 9/9 |
| dense：8×，(80,24)×3 | 95.028／127.701 | 132.229／147.784 | 9/9 |
| large：4×，(1200,300)×3 | 141.011／494.136 | 79.094／521.262 | 6/9 |

- recenter baseline：(144.058,156.449,168.429)；(132.240,223.146,168.764)；(151.702,129.952,137.817)。M1：(205.195,208.054,551.382)；(165.757,227.869,497.074)；(178.998,264.692,507.320)。
- dense baseline：(79.522,77.356,98.325)；(95.028,125.680,98.685)；(65.200,86.463,127.701)。M1：(147.784,128.236,118.124)；(122.279,136.595,142.590)；(132.229,121.998,132.961)。
- large baseline：(169.661,43.634,47.453)；(207.407,61.261,47.705)；(494.136,152.066,141.011)。M1：(496.452,79.094,26.009)；(262.589,81.365,49.873)；(521.262,64.837,26.494)。

全部固定組合路徑 90 次 motion，M1 guarded full=24/90（26.7%）；只看跨界是 24/27（88.9%）。三輪共 12 次 release full；各組開始的 reset full 不算 motion。這是固定路徑頻率，非真實每秒頻率。量測逐次核對目標 bounds，不重播 large jump 沿途位置。

recenter 第三步尖峰尚未完全解釋。額外 cProfile／GC probe 有額外成本，不混入主數字；所觀測 GC 最大約 baseline 1.27 ms、M1 3.25 ms，該次沒有足以解釋百毫秒尖峰的 GC，**不等於排除所有情境的 GC**，也未修改 GC 政策。[baseline raw](../../../../tmp/dxf_preview_pan_paired/recenter-profile-baseline.json)、[M1 raw](../../../../tmp/dxf_preview_pan_paired/recenter-profile-m1.json)。

## 瓶頸隔離

[profile](../../../../tmp/dxf_preview_pan_paired/residual-profile.json) 的十次 coverage-safe motion full=0；Tk `update` 呼叫者 C/Tcl self time 約 1999 ms／10 步，pan cumulative 約 317 ms／10 步（含 profiler 成本）。`update` 包含事件派送、Canvas 原生處理及顯示等，**不能全部稱為純繪圖**。

另在同一 process 三輪交替比較原生方法；每方法每輪取後 20 步。每步 world 圖元 screen 座標、最終可見種類／樣式／tags／順序均與正常 renderer 比對。以下皆是工具內唯讀探針，沒有導入產品。

| 同批隔離 | 三輪 median ms | 結果 |
| --- | --- | --- |
| move 非座標軸 | 85.226／84.642／86.240 | 方法 probe 對照 |
| move all，同 flush 重畫軸 | 87.148／91.552／87.867 | 無明顯收益 |
| 原生 scrolling，同步固定軸 | 87.326／86.919／83.529 | 無明顯收益；未驗全部工具／lifecycle |
| 直接呼叫 handler | 187.708／163.994／175.562 | input probe 對照 |
| Tk Button-2／B2-Motion 事件 | 186.096／168.660／176.568 | 相近；不支持僅因缺少按鍵狀態而慢 |
| 正常 native picking | 207.197／154.919／166.043 | picking probe 對照 |
| 停用 picking，明確保留 disabled 顯示樣式 | 154.374／185.829／174.238 | 收益不穩定，仍遠超 33 ms；不支持直接當修正 |

[方法 raw](../../../../tmp/dxf_preview_pan_paired/native-method-probe.json)、[input raw](../../../../tmp/dxf_preview_pan_paired/native-input-probe.json)、[picking raw](../../../../tmp/dxf_preview_pan_paired/native-pick-probe.json)。停用 picking 是實驗變數，核對其有效顯示樣式相同；**未宣稱 native disabled 狀態已通過完整選取／工具 contract**。

不同 probe 的執行時段、native-call wrapper 及計時區間外逐圖元核對改變節奏，不能彼此直接比較，也不能用 85 ms 替換主三對的 212 ms。三種隔離未找到穩定足夠的解法；沒有證據把全部殘餘歸因於 tag selector、native picking 或 Python coverage 掃描。

## 資源與正確性

| 指標（第 1／2／3 輪） | baseline | M1 |
| --- | --- | --- |
| ready working set MiB | 206.80／204.17／203.73 | 203.82／203.88／203.92 |
| peak working set MiB | 221.72／220.61／218.51 | 219.20／221.30／221.32 |
| peak native items | 1449／1449／1449 | 1449／1449／1449 |

第 1 輪 sustained（含 release）：baseline create_line=25893、create_text=4368、itemconfigure=23667、move=0；M1 分別為 1233、229、1132、21。各組峰值 items 一致：1449／388／145／365。少建圖元已成立，仍不等同 UX 達標。

- 新增 28 個純邏輯／fake Canvas 與 6 個原生 Tk 測試通過；最新連同 visibility／filter 共 88 例通過：[紀錄](../../../../tmp/dxf-preview-pan-focused-final.log)。涵蓋最新輸入、release、coverage 邊界、反向、三類非空 hits、工具／filters、逐步原生圖元等價及 lifecycle。
- 原生測試揭露 `all && !coordinate_axis` 沒有搬動世界圖元，已改為 `!coordinate_axis` 並核對 selector 實際集合。coverage 使用 viewport aspect-fit 後實際 bounds，避免邊界不一致。
- 六個主檔 Review serialization 均不變、callback errors 空；真實 workflow revision、recognize spy、selection／草稿／修補方案另有測試。**正式 Project／dirty／清單／偏好與完整 spy matrix 尚未齊全。**
- 既有 input 77 例通過：[紀錄](../../../../tmp/dxf-preview-pan-input-final.log)。第一組 regression 87 例中 86 通過：[紀錄](../../../../tmp/dxf-preview-pan-regression-failfast.log)；剩餘 review／layout／source exclusion／dormant annotation 192 例通過：[紀錄](../../../../tmp/dxf-preview-pan-regression-remaining.log)。CAD 互動與有界架構檢查 27 例通過：[紀錄](../../../../tmp/dxf-preview-pan-bounded-checks.log)。重複執行的 case 不重複累計。
- 唯一已定位失敗是診斷清冊測試 `ReviewProjectionTests.test_diagnostic_code_inventory_has_one_explicit_description_source`，額外 literal 為 `WALER_CONTACT_GEOMETRY_POLICY`；[apply 前副本也失敗](../../../../tmp/dxf-preview-pan-baseline-inventory.log)。本次未改 producer／清冊，不降低 assertion。
- 全工作目錄 boundary case `test_repository_uses_owner_modules_instead_of_package_root` 未完成，不能用有界檢查冒充通過，task 5.1 保留未勾選。

## 重現及歷史證據

入口：[benchmark_dxf_preview_pan.py](../../../../tools/benchmark_dxf_preview_pan.py)。Tk 需要原生桌面；每版至少三輪交替，不同時開多個 probe。工具的 `root.update()` 只用於外部量測，不加入產品 handler。

```powershell
$panSource = (Get-ChildItem assets/sample_dxf -Filter 'Y1A*.dxf' -File | Select-Object -First 1).FullName
.\.venv\Scripts\python.exe -B -X utf8 tools/benchmark_dxf_preview_pan.py --module-root tmp/dxf_preview_pan_baseline_20261110 --source $panSource --output tmp/dxf_preview_pan_paired/baseline-1.json --rounds 1
.\.venv\Scripts\python.exe -B -X utf8 tools/benchmark_dxf_preview_pan.py --module-root . --source $panSource --output tmp/dxf_preview_pan_paired/m1-1.json --rounds 1
```

額外選項 `--profile`、`--native-probe`、`--native-input-probe`、`--native-pick-probe` 應另命名輸出，不覆蓋主檔。

[早期 baseline](../../../../tmp/dxf_preview_pan_baseline_20261110/baseline.json) median 為 128.609／148.503／4749.423 ms，波動很大，不與另一時段 M1 最佳值比較。[M1 smoke](../../../../tmp/dxf_preview_pan_m1/smoke.json) 在 selector 修正前，排除於效能判定。proposal retained prototype 的 11.5～14.4 ms 也使用同類 selector，主要比對 release 後結果，**不能作為已驗證的實際拖動速度**。本次原生逐步比對補上缺口，歷史檔保留追溯。

## 歷史：當時後續建議與驗收缺口

**Disposition：M1 改善成立，流暢目標未通過，change 不結案。** 不直接投入 spatial：coverage 約 3.3 ms，不能解釋剩餘百毫秒成本；也不預期只做 M2 就能使全圖持續段達標。

建議先具體化下一階段 planning，再修改實作：

1. **隔離 Tk 原生顯示成本。** 同場景、同可見樣式／命中資格，以更低層 profiler 分離重繪、事件及 cursor／hover 清理；三輪直接 press-to-first，並拆 cached ready 初始化，定位第三輪 >20% 退步。已測 move selector、scrolling、native picking，沒有穩定足夠收益，避免直接採用這些探針作修正。
2. **建立跨界 M2 的具體計畫。** 有限 prepared region 與實際 viewport 分離，先線性 facts；完整保留顯示／命中資格，量 full 頻率、最大停頓、ready、memory 及逐步等價。不得犧牲 sustained，也不預建 spatial／subset。

若需影像快取或更換繪製方式，涉及現有方案外的 renderer 決策；應先修訂 proposal／design／tasks，討論畫質、縮放、命中、記憶體與失效邊界，不能在 apply 默默導入。

仍需補齊直接首步三輪、ready 退步原因、正式副作用矩陣、未完成 boundary case、連續真實中鍵拖動／閃爍觀察、後續 planning／實作及最終全部規格驗證。長期 Architecture／Workflow、sync／archive 均未進行；未完成 tasks 不勾選。

## 第 6 組調查與游標修法

### 量測可靠性：已完成三對

入口新增 `--measurement-probe`；[量測 helper](../../../../tools/dxf_preview_pan_measurements.py) 的最少記錄模式不在每步查 native items／coords，也不包裝 Canvas 方法計數。完整記錄模式加入舊計數及步間 `find_all`；原生事件模式實際派送 Button-2。所有模式保留相同 scheduler，直接記錄單調時鐘的 press、首 motion、flush、drain 與 release。昂貴圖元證明在 press 前／最後 motion 後，後者耗時另列，不隱藏至 release 數字。

三對順序 B1、M1-1、M1-2、B2、B3、M1-3；第二對反轉模式順序。每版每模式每對 21 步，首步另列、後 20 步統計。六檔工具 hashes 完全相同，產品 hashes 各版本內相同；Review serialization 不變、callback errors 空、每步 bounds 正確。M1 最後 motion 後、release 前逐圖元證明有實際移動，最終 normal renderer 的可見種類／座標／樣式／tags／順序及 hits 相同。candidate／error 非空仍由 fixture 測試提供，不把 Y1A 零筆當驗證。

| 版本／模式 median ms | 第 1 對 | 第 2 對 | 第 3 對 |
| --- | ---: | ---: | ---: |
| baseline 最少記錄 | 129.742 | 127.894 | 128.081 |
| baseline 完整記錄 | 131.990 | 137.304 | 132.865 |
| baseline 原生事件 | 128.198 | 127.417 | 133.761 |
| M1 最少記錄 | 73.391 | 74.517 | 72.732 |
| M1 完整記錄 | 74.347 | 75.724 | 74.631 |
| M1 原生事件 | 73.853 | 74.016 | 74.287 |

最少記錄的成對 median 降幅為 43.43%／41.74%／43.21%；M1 p95 為 79.014／79.677／79.007 ms、max 為 80.741／86.763／79.885 ms，仍未達初始目標。含首步，每模式 baseline full=21、M1 full=0／pan=21；baseline release full=0、M1=1。計數負擔有小幅差異，但不足以解釋主要延遲；原生按鍵事件亦未產生足夠改善。

原始檔：[B1](../../../../tmp/dxf_preview_pan_investigation/reliability-final/baseline-1.json)、[M1-1](../../../../tmp/dxf_preview_pan_investigation/reliability-final/m1-1.json)、[B2](../../../../tmp/dxf_preview_pan_investigation/reliability-final/baseline-2.json)、[M1-2](../../../../tmp/dxf_preview_pan_investigation/reliability-final/m1-2.json)、[B3](../../../../tmp/dxf_preview_pan_investigation/reliability-final/baseline-3.json)、[M1-3](../../../../tmp/dxf_preview_pan_investigation/reliability-final/m1-3.json)、[完整彙整](../../../../tmp/dxf_preview_pan_investigation/reliability-final/summary.json)。視窗 mapped／viewable 已記錄；是否被其他視窗遮擋未量得，不宣稱可見性以外的桌面條件完全受控。

### 直接首步與 ready 分段

最少記錄的直接 press-to-first：baseline 201.618／206.661／189.335 ms，M1 135.683／139.067／136.962 ms。包括 press 工作、press 後 drain、刻意 1/60 秒輸入間隔與首次 motion／timer／drain，非加總各階段 medians。M1 press callback 約 0.15～0.20 ms，但 press drain 約 46～48 ms。原生事件直接首步另列於 raw。

cached Dialog-to-ready（ms）：

| 版本 | 第 1 對 | 第 2 對 | 第 3 對 |
| --- | ---: | ---: | ---: |
| baseline | 7915.263 | 8599.800 | 7461.201 |
| M1 | 7761.885 | 7575.406 | 7498.753 |

Setup trace 保留巢狀 inclusive／exclusive wall time、CPU time 及呼叫深度；不可將 inclusive 相加。M1 的 exclusive 主要段為 constructor 內再次 DXF read 約 2298～2398 ms、座標重新套用約 1553～1652 ms、result views 約 821～872 ms、workflow init 約 723～818 ms、Tk drain 約 652～852 ms、serialize 約 578～590 ms、所有 normal full 約 245～325 ms。facts 包含在正常 full，未單獨當作純增量成本。這只定位目前 ready 的成本，不把辨識或面板優化加入本 change。

本批 ready 未重現舊第三對約 +24% 的差距；舊 raw 缺少上述分段，**無法回溯確定當時是哪個階段造成退步**，也不能據此宣告已修好或將原因歸給 facts。task 6.2 的歷史退步定位仍保留未完成；後續以相同分段持續檢查。

### Tk idle 與相同圖面的隔離

[三輪事件分段](../../../../tmp/dxf_preview_pan_investigation/event-work.json) 中，正常全部事件處理 median 約 76～77 ms；只先處理 timer 再處理 idle 時，timer（含等待及 pan）約 23.7～24.6 ms、idle 約 51.3～54.2 ms、其餘事件約 0.22～0.27 ms。不同事件排空順序僅為歸因探針，未導入產品。

[獨立 Canvas 對照](../../../../tmp/dxf_preview_pan_investigation/native-display.json) 移除 Review callbacks／widgets，複製同一個可見場景的 1437 個 native items，逐項確認可見種類／座標／樣式／tags／順序完全相同。只設定相同游標、不移動圖元後，idle median 48.542／48.478／50.000 ms；空白 Canvas 控制為 1.884／1.515／1.636 ms。這支持主要 idle 成本與 native Canvas 的圖面顯示有關，並非全在 Review Python callbacks。空白控制不保持內容，僅用於隔離，不能作產品修法。

已記錄 process CPU，尚無 native symbol stack；idle 仍含原生管理工作，不能宣稱逐函式純 paint 歸因完成。保持原有 scrolling／move-all／picking 負面結果，不推論移除樣式、隱藏內容或改 GC 可以通過驗收。

### 已選局部修法及驗證入口

[同圖面游標 owner 對照](../../../../tmp/dxf_preview_pan_investigation/cursor-owner.json)：Canvas 設定游標後 idle median 50.697／57.357／51.129 ms；改由只包住 Canvas 的 Frame 設定游標為 0.179／0.137／0.120 ms。全部 visible items 在各 probe 前後完全相同。Tk 的空游標設定會繼承父容器：[官方 contract](https://www.tcl-lang.org/man/tcl8.6/TkCmd/options.htm)。

依此選定 dialog.py 的局部修法：Canvas 使用空 cursor，由專用無邊框 Frame 管理 crosshair／fleur；press／release／interrupt／guard 失效皆走 `_set_preview_cursor`，替換時釋放舊 Frame，不影響 toolbar 或 viewport。已先寫入 design D7／tasks 8，再實作。修法前完整 M1 副本：[hash manifest](../../../../tmp/dxf_preview_pan_investigation/m1-before-cursor/manifest.json)。

99 個 focused tests 已通過：[紀錄](../../../../tmp/dxf_preview_pan_investigation/focused-cursor.log)。新增原生測試核對 inherited cursor、實際 Button-2 操作不再 configure Canvas cursor、三類非空 hits、normal renderer 等價、重複 Canvas／Frame 替換及無位移收尾，既有 GUI regression 核對失焦、hide／reopen、尺寸及高程操作。

另在三類非空 native fixture 上連續三輪共 63 步，每步與同 viewport 的正常 full 比對圖元與 hits，全數一致、motion 本身 full=0：[紀錄](../../../../tmp/dxf_preview_pan_investigation/native-fixture-proof.json)。171 個 input／CAD 互動／Review layout／Presentation boundary tests 通過：[紀錄](../../../../tmp/dxf_preview_pan_investigation/regression-cursor.log)。

### 游標修法：產品三對結果

以保存的 M1 修正前副本對照游標修正後，順序 before1、after1、after2、before2、before3、after3。工具 hashes 六檔相同，各版本產品 hashes 一致；每模式 N=21，後 20 步統計，以下為最少記錄模式（ms）。

| 指標 before→after | 第 1 對 | 第 2 對 | 第 3 對 |
| --- | --- | --- | --- |
| 直接 press-to-first | 164.352→90.501 | 138.630→93.571 | 147.364→95.694 |
| press 後 drain | 62.660→0.387 | 47.506→0.388 | 51.869→0.757 |
| sustained median | 83.009→75.715 | 75.387→74.583 | 74.881→93.386 |
| sustained p95 | 90.890→82.085 | 91.819→78.626 | 77.996→126.884 |
| sustained max | 92.587→82.548 | 121.724→84.037 | 84.915→131.188 |
| release | 164.640→126.448 | 133.661→140.479 | 136.688→158.953 |
| cached ready | 11884.474→8009.728 | 8249.329→7667.111 | 8012.296→7630.977 |

所有模式兩版 motion full=0、release full=1、最後位置／native 移動／最終 scene 及 hits 等價，Review serialization 不變、callback errors 空。native events 的直接首步 before 約 138～164 ms、after 約 90～98 ms，亦有改善。完整各模式與時間線：[before1](../../../../tmp/dxf_preview_pan_investigation/cursor-final/before-1.json)、[after1](../../../../tmp/dxf_preview_pan_investigation/cursor-final/after-1.json)、[before2](../../../../tmp/dxf_preview_pan_investigation/cursor-final/before-2.json)、[after2](../../../../tmp/dxf_preview_pan_investigation/cursor-final/after-2.json)、[before3](../../../../tmp/dxf_preview_pan_investigation/cursor-final/before-3.json)、[after3](../../../../tmp/dxf_preview_pan_investigation/cursor-final/after-3.json)、[彙整](../../../../tmp/dxf_preview_pan_investigation/cursor-final/summary.json)。

第 3 對 sustained median 退步約 24.7%，保留該原始結果，不以其他模式取代。為查核是否為固定退步，增加同一個修正後 Dialog process，交替使用 Canvas 游標控制組與 Frame 游標三輪：[raw](../../../../tmp/dxf_preview_pan_investigation/cursor-control.json)。

| 同 process 三輪 | Canvas 游標 | Frame 游標 |
| --- | --- | --- |
| press drain ms | 50.934／48.519／46.570 | 0.334／0.467／0.296 |
| 直接首步 ms | 151.847／139.634／135.934 | 91.491／89.933／95.759 |
| sustained median ms | 77.606／74.554／75.094 | 75.403／74.840／74.726 |

同 process 對照未重現固定 sustained 退步，首步改善持續成立；**仍不能回溯斷言第三對波動原因或宣告所有階段無回歸**。release 有改善也有變慢，未宣稱固定加速；ready 明列整體波動，不歸功於游標修法。isolated Frame 數字不是產品首步數字。

### 本階段決策與未解項目（游標修法完成當時）

| 問題 | 目前證據／決策 | 後續 |
| --- | --- | --- |
| 記錄負擔或缺少原生按鍵狀態 | 三對同批差異不足以解釋主要延遲 | 保留最少記錄、原生事件及獨立等價模式 |
| press 的游標引發額外顯示工作 | 同場景 owner 對照及產品三對首步皆有改善 | 已採局部 Frame 修法，正常提示／lifecycle 回歸通過 |
| sustained native 顯示 | 獨立相同圖面仍約 49 ms；產品仍約 75 ms，另有波動 | 未解，不以本次首步改善當流暢達標，不預選新 backend |
| ready 的舊 +24% 差距 | 新分段未重現，舊 raw 無法追溯原因 | 6.2 保持未勾選，後續以直接分段檢查；不自行推定 facts 是原因 |
| 跨界頻繁 full | 原三輪 24/27，M2 調查與規劃仍適用 | 進入第 7 組群組 audit／有界候選對照；不能抵銷 sustained 缺口 |

本階段完成 6.1 的量測可靠性、6.3 的隔離／等價與限制記錄、6.4 的局部修法決策及第 8 組。6.2 的未解部分與全部最終驗收繼續追蹤；不自動 sync／archive 或更新尚未驗收的長期效能 truth。

## M2 產品結果與剩餘缺口

### 有限候選的選擇

第 7 組先在工具內比較 margin 0／每側 10%／每側 25%，三輪固定 sustained、recenter、dense、large、reverse 路徑。候選規則先定為最多 5000 prepared native items、最多正常可見圖元 4 倍、額外 working set 32 MiB 的採用量測上限。32 MiB 是驗證門檻，產品不宣稱可精確限制 OS allocator。25% 在 dense 初次準備每輪均有 273/63 >4 倍而退回正常重畫；10% 未拒絕。兩者典型延遲相近，25% 一般跨區峰值 862 items，10% 485，M1 388；25% 往返另有一次 308.397 ms 尾端停頓。因此採 10%，保留所有負面結果，不僅依 full 次數選擇較大 buffer。

10% 原型三輪一般跨區 full=0，往返 full=7/42；25% 往返雖降至 4/42，沒有足夠中位／尾端／準備成本收益抵銷較大集合。原型 working-set 差額常為零是 allocator 重用，不能推論沒有記憶體成本；同 process peak 約 224.72 MiB 是累積峰值，不能分配給單一候選。

原型 [v1 timing](../../../../tmp/dxf_preview_pan_investigation/m2-timing.json) 保留較慢的逐項 mask／空 error 重掃；改用只更新變動群及有 coverage 保證的空 error certificate 後，另存 [v2 timing](../../../../tmp/dxf_preview_pan_investigation/m2-timing-v2.json)。[v2 等價](../../../../tmp/dxf_preview_pan_investigation/m2-equality-v2.json) 的 216 次 motion 與正常 full 一致；[36 組工具／高程／重複 handle 矩陣](../../../../tmp/dxf_preview_pan_investigation/m2-tools-v2/fixture-matrix.json) 亦一致，每組原生 burst 收尾一次。這些是工具實驗，與下列產品結果分列。v1／v2 工具原碼已依 raw SHA 保存於 investigation，v2 在 `m2-tools-v2/`。

### 產品比較方法與可追溯性

Before 為 [含游標修法的 M1 副本](../../../../tmp/dxf_preview_pan_investigation/m1-before-m2/manifest.json)，After 為目前 M2 產品，沒有 PreparedExperiment monkey patch。順序 B1、A1、A2、B2、B3、A3，各獨立 process、相同資料／bounds／1000×600／filter／tool／Tk 與量測工具 hashes。此組只比較 M2 增量，不能與最早 211 ms 或第三版混算。

每步輸入前 sleep 1/60 秒，wall clock 從 handler 到 scheduler settle／Tk drain；第一步的 `since_press_ms` 從 press 前直接量至處理完成，包含此輸入間隔、press 清理與第一步，不以 medians 相加。這是輸入至套用時間，**不是螢幕 FPS 或 OS compositor 呈現時間**。資源與逐步正常 renderer 比對在計時區間之外；等價模式另跑，不能把 reference full 的成本納入產品速度。

Raw：[B1](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/before-1.json)、[A1](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/after-1.json)、[B2](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/before-2.json)、[A2](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/after-2.json)、[B3](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/before-3.json)、[A3](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/after-3.json)；[彙整](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/summary.json)、[runtime manifest](../../../../tmp/dxf_preview_pan_investigation/m2-product-final/runtime-manifest.json) 及 [彙整程式](../../../../tmp/dxf_preview_pan_investigation/summarize-m2-product.py)。六檔 source hashes 皆與現存各版原碼相符，tool hashes 相同；精確量測工具原碼另依 hash 驗證存於 `m2-product-final/tool-source/`。

六份 raw 的 `prepared_limits` 誤沿用工具候選的通用 metadata；實際每列 `margin=null` 代表 product-only、不執行候選覆寫。sidecar 以原碼 AST／SHA 驗證 before 無 preparation 常數、after .10／5000／4。raw 未改寫；工具之後已修正為 `product_preparation`，產品等價檔使用新欄位。

### 持續段與跨區路徑

單位 ms；sustained 每輪後 20 步，p95 用 nearest rank；首步另列。下表不隱藏 B2 的波動，也不能將其 24.94% 差距當成 M2 穩定 sustained 收益。

| 配對 | M1 median／p95／max | M2 median／p95／max | median 降幅 |
| --- | --- | --- | --- |
| 1 | 74.550／77.681／81.509 | 74.159／79.912／80.985 | 0.52% |
| 2 | 100.033／147.178／147.478 | 75.085／81.303／82.150 | 24.94%（B2 波動） |
| 3 | 72.527／76.927／80.564 | 73.259／77.405／77.931 | -1.01% |

所有三輪 sustained motion full=0，release full=1。**低倍率持續段沒有已證明的穩定改善，目標仍未通過。**

| 路徑／每輪樣本 | M1 median（1／2／3） | M2 median（1／2／3） | 每輪 motion full，M1→M2 | 全三輪 max，M1→M2 |
| --- | --- | --- | --- | --- |
| recenter，4×，3 步 | 69.204／85.424／65.229 | 38.657／36.334／39.319 | 3/3→0/3 | 87.414→43.680 |
| dense，8×，3 步 | 47.790／47.671／53.706 | 34.497／27.216／26.012 | 3/3→1/3 | 54.609→60.804 |
| large，4×，3 步 | 37.530／38.782／37.560 | 22.838／22.657／22.820 | 2/3→1/3 | 109.129→106.652 |
| reverse，4×，42 步（median 去首步） | 66.556／67.143／66.585 | 37.613／38.144／38.020 | 42/42→7/42（100%→16.67%） | 86.665→92.352 |

一般跨區 median 改善 39.72～57.47%；reverse 42.90～43.49%。dense 及 reverse 的最大停頓沒有跟著下降，不能用 median 掩蓋。小樣本跨區不報 p95；reverse 後 41 步 p95 依輪 M1 74.326／78.469／70.226，M2 78.997／78.921／80.027。M2 降低 full 頻率，但 occasional recenter 仍可能更貴。

跨區全部 raw（依輪、逐步 ms；完整 reverse 42 步見 raw／summary）：

| 路徑 | M1 第 1；2；3 輪 | M2 第 1；2；3 輪 |
| --- | --- | --- |
| recenter | (66.321,69.623,69.204)；(87.414,85.424,77.896)；(64.454,65.229,68.306) | (35.518,38.657,40.318)；(35.043,43.680,36.334)；(34.666,40.536,39.319) |
| dense | (47.790,47.503,52.932)；(46.015,47.671,50.114)；(53.706,46.308,54.609) | (34.497,58.074,28.887)；(25.321,60.804,27.216)；(25.798,55.998,26.012) |
| large | (109.129,37.530,20.332)；(102.068,38.782,20.708)；(101.986,37.560,20.415) | (99.111,22.339,22.838)；(95.566,22.657,20.724)；(106.652,22.820,22.445) |

### 首步、準備、放開與資源

各值依第 1／2／3 輪列出。ready／release 不混入 motion 分布；所有 30 個產品路徑 release full=1、正式 serialization 相等、callback errors=[]。

| 階段 | M1 | M2 |
| --- | --- | --- |
| 全圖 press 後 drain | 0.494／0.715／0.378 | 0.914／0.296／0.478 |
| 全圖直接 press-to-first | 91.189／91.158／95.364 | 93.820／90.982／91.838 |
| 全圖路徑準備 | 127.090／131.192／128.478 | 135.870／141.611／137.119 |
| 全圖 release | 127.796／223.502／125.478 | 147.435／137.701／141.986 |
| recenter 路徑準備 | 47.259／74.143／46.113 | 55.472／56.797／56.109 |
| recenter 直接 press-to-first | 84.553／104.959／83.218 | 53.518／52.860／52.568 |
| recenter release | 49.220／57.812／54.176 | 56.753／55.703／60.405 |
| dense 路徑準備 | 24.878／27.942／23.801 | 31.819／31.580／29.948 |
| dense 直接 press-to-first | 65.421／63.648／71.103 | 51.943／43.351／43.942 |
| dense release | 31.137／35.872／33.920 | 39.047／41.602／41.392 |
| large 路徑準備 | 45.414／52.021／49.726 | 56.396／58.884／59.773 |
| large 直接 press-to-first | 126.712／119.508／119.417 | 116.392／114.588／124.526 |
| large release | 22.332／22.489／21.071 | 27.580／24.011／22.603 |
| reverse 路徑準備 | 51.185／53.893／48.611 | 59.542／60.184／60.270 |
| reverse 直接 press-to-first | 87.197／86.356／86.282 | 54.918／57.017／53.259 |
| reverse release | 46.101／47.848／49.650 | 63.493／63.745／61.401 |
| cached Dialog 至初次 ready | 7192.143／7588.809／7756.262 | 7797.280／7299.371／8433.837 |
| 初次讀檔＋辨識（獨立階段） | 7089.408／8628.318／8622.584 | 7195.576／7934.180／8095.547 |

M2 準備及 release 通常稍貴，沒有將它藏到 press；press 沒有準備場景／索引。cached ready 的配對變化約 +8.41%／-3.81%／+8.74%，仍有環境波動，不能宣稱無退步；第一批第三對 +24% 原因因缺少當時分段仍無法回溯，tasks 3.5／6.2 保持未完成。完整 setup trace 隨 raw 保存。

峰值圖元 sustained 1449→1449、recenter 388→485、dense 145→200、large 365→485、reverse 398→485，三輪一致。process peak working set（MiB）M1 223.844／224.480／224.832，M2 224.965／225.047／225.438；差距小於 32 MiB 採用門檻。此為 process 累積峰值及獨立 process 對照，無法等同 prepared 私有配置量。10 次往返／release 的 fixture 驗證舊 scene 弱引用釋放且 native items 不成長。

另跑 [M1 native calls](../../../../tmp/dxf_preview_pan_investigation/m2-native-calls-before.json)／[M2 native calls](../../../../tmp/dxf_preview_pan_investigation/m2-native-calls-after.json)，**僅採呼叫次數，不混入主 timing**；各路徑計數排除 reset、包含 release。create 為 line＋text＋oval＋rectangle 總和，delete 是 native 呼叫次數而非刪除圖元數：

| 路徑 | create M1→M2 | delete M1→M2 | itemconfigure M1→M2 | move M1→M2 |
| --- | --- | --- | --- | --- |
| sustained | 1491→1491 | 24→24 | 1132→1132 | 21→21 |
| recenter | 1526→432 | 12→6 | 1131→429 | 0→3 |
| dense | 490→417 | 12→8 | 341→583 | 0→2 |
| large | 134→141 | 10→8 | 107→221 | 1→2 |

較少 full 不一定減少所有 native 工作：buffer state 更新增加 itemconfigure，large 的 create 亦略增。這支持保留較小準備範圍，而非持續放大 buffer。

### 產品正確性與目前 disposition

[產品獨立等價檔](../../../../tmp/dxf_preview_pan_investigation/m2-product-equality.json) 覆蓋 5 路徑、72 次 motion，每步以停用 preparation 的正常 full 比對可見圖元種類／座標／樣式／tags／順序及三類 hits；正式資料相等、無 callback error。Y1A 的 candidate／error hits 本來為空，所以另以三類非空 fixture、同 handle 不同幾何／文字、進出裁切、角色／高程／focus、候選草稿及兩種 repair overlays 核對。正常 full 是獨立參考，不讓兩份 M2 互相比較。

新增 `test_dxf_preview_pan_prepared.py` 20 tests 及 `test_dxf_preview_pan_invariants.py` 2 tests。前者含原生 burst／release、budget preflight、ratio／映射／繪製失敗 fallback、direct visibility／style、hidden／replacement／destroy 及集合釋放；後者以真實 Review workflow／ProjectDataModel、native Treeviews、兩種 dirty 初值及實際偏好檔，確認正常／跨界／hide／新 session 不變，無 recognition／Solver／額外面板刷新、主執行緒 Tk mutation、無 production 巢狀 `update()`、無 annotation。Main owner 是最小實例，並非完整 Main 視窗的人工驗收。[focused 119 tests](../../../../tmp/dxf_preview_pan_investigation/m2-focused-final.log)、[隔離 2 tests](../../../../tmp/dxf_preview_pan_investigation/m2-invariants-final.log) 均通過。

全目錄 boundary 已完成 16 tests：15 通過，1 error 為既有 `tmp/y1a_waler_diagnosis/probe_review.py` UTF-8 BOM（檔案日期 11 月 7 日），並非 pan 模組依賴錯誤。[原始 log](../../../../tmp/dxf_preview_pan_investigation/m2-boundaries.log)。未修改該暫存檔或放寬 AST assertion。既有診斷清冊 `WALER_CONTACT_GEOMETRY_POLICY` 失敗亦保留。

2026-11-11 再試 computer-use skill 的 `@oai/sky` 初始化，仍於 Node runtime 啟動失敗：`系統找不到指定的路徑。 (os error 3)`。改用 CUA 已觀察**目前 M2 產品**的 Y1A 完整圖面、滾輪放大 1.25×、雙擊中鍵回全圖 1.00×；其 drag API 仍不能指定中鍵。連續真實中鍵拖動不能由顯示／zoom／fit 或原生合成事件取代，因此開啟預覽並請使用者提供人工觀察，後續結果見下段。依專案規則，Architecture／Workflow 更新仍待整個 change 完成並驗證；沒有寫入效能達標、改 Domain／Solver 或宣告結案。

最後指定回歸 [m2-regression-recheck.log](../../../../tmp/dxf_preview_pan_investigation/m2-regression-recheck.log) 完成 429 tests／428 pass／1 上述既有診斷清冊 failure，290.699 s。原模組與順序未改、未弱化 assertion；首次整合執行曾在 GUI 焦點案例停止進展而中止，該案例隔離及同順序重跑均通過，首次原因未證實。完整 commands、重複 case 計數及原 log 見 [verification report](verification-report.md)「測試與 Scope」。task 5.1 按要求執行／分類完成，不表示整套 regression 全綠。

使用者其後對目前 M2 產品的「全圖連續中鍵拖動、放大後往返跨區」人工觀察問題回覆：**「拖動改善，沒有漏圖或回跳」**。此為使用者回報，非代理直接觀察或錄影；未單獨明述閃爍、觀察時長及每條路徑尾端，不擴大解讀成全部 UX／數值達標。task 5.2 的量測與人工觀察紀錄已完成；9.4 仍依最終驗收 gate 保留未完成。

M2 產品核心可保留：減少一般跨區及往返重建，圖面／命中等價與資源有界，人工回饋亦確認改善且無漏圖／回跳。整個 change 仍未達標：低倍率原生工作、部分 recenter 尾端、初次 ready 波動與歷史歸因仍未解。下一步依固定 1449-item 場景的 timer／idle 分段確認剩餘原生顯示工作；沒有足以直接採用的 backend／影像快取／spatial 方案，若需改範圍應先提出具體取捨，不自動實作。

## M2 後原生分類與排程等待

### 原生內容分類（診斷，不是產品候選）

[三輪 raw](../../../../tmp/dxf_preview_pan_investigation/m2-native-content.json) 與 [hash 驗證的工具原碼](../../../../tmp/dxf_preview_pan_investigation/native-content-tool-source)：獨立 Canvas 複製目前可見 1437 items，其中 line 1230、text 206、rectangle 1，旋轉文字 6、虛線 1133。各輪順序反轉；每組 21 次 (2,1)／(-2,-1) 往返，首步外後 20 步統計，另各 21 次同 Canvas cursor configure 的完整 invalidation。計時外核對 clone 預期種類／座標／樣式／tags／順序，原 Dialog 場景、三類 hits 及正式 serialization 不變，callback errors=[]。所有 ablation 刻意改變可見內容或 dash，不得拿其速度當產品效益。

| 工具控制 | move 後 idle median，三輪 ms | invalidation idle median，三輪 ms |
| --- | --- | --- |
| 完整可見圖面 | 51.403／51.087／49.540 | 58.745／51.512／50.959 |
| 移除文字，保留 1231 items | 60.397／49.002／41.413 | 42.507／47.858／43.076 |
| 僅 206 個文字 | 9.591／10.673／9.311 | 12.414／12.600／13.015 |
| 移除 6 個旋轉文字 | 50.375／51.515／49.068 | 51.542／54.204／51.438 |
| 僅 6 個旋轉文字 | 0.824／0.855／0.766 | 1.977／4.725／1.768 |
| 所有 line 改實線，仍 1437 items | 50.398／50.196／52.043 | 53.974／53.217／52.070 |
| 空 Canvas | 0.011／0.018／0.012 | 3.861／2.582／2.122 |

完整場景 move-idle CPU median 三輪皆 46.875 ms；Windows process CPU 的 15.625 ms 解析度不適合解讀小控制組的逐步 CPU。無文字組第一輪 60.397 ms 亦保留，不能把各控制組 median 相減當精確加成模型。證據支持原生線圖是主要剩餘成本，沒有支持刪文字、停用旋轉或取消虛線；不把 idle 全部稱為純 paint。

核對 Tk 8.6.13 原碼可見，Windows `XDrawLines` 每次取得 drawable DC、設定 pen、呼叫 RenderObject 再釋放；一般 RenderObject 亦建立 brush 並呼叫原生 path。這是程式碼路徑證據，**不是本機 native symbol profiler 的逐函式耗時歸因**，不足以斷言某個 GDI 呼叫占滿 50 ms。[Tk 官方 8.6.13 Windows draw source](https://github.com/tcltk/tk/blob/core-8-6-13/win/tkWinDraw.c#L885)

### 正數 timer 候選

沿相同 M2 產品、內容與 scheduler 演算法，只在工具暫設 16／8／1 ms；每輪每候選各 21 次最少記錄與原生 Button-2 事件，後 20 次計 median。兩個 process 採相反初始順序，各三輪；另以 5 ms producer 在 1 秒固定路徑產生輸入，記錄 apply 及 idle 機會、最後 bounds／正常 full 等價、motion full=0／release full=1。這是合成連續輸入與事件處理機會，非實體中鍵錄影或螢幕 FPS。

最早試跑因多次呼叫 reliability probe 重用合成 event timestamp，造成跨組 Button-2 被當成 double-middle fit，expected target 為 None 而中止。工具已加入跨組遞增的 timestamp base 後完整重跑；不採未完成試跑數字，不改產品的雙擊行為。完成的 [第一批 raw](../../../../tmp/dxf_preview_pan_investigation/m2-scheduler-candidates-final.json)、[相反順序 raw](../../../../tmp/dxf_preview_pan_investigation/m2-scheduler-candidates-reverse.json) 與 [第一批精確工具原碼](../../../../tmp/dxf_preview_pan_investigation/scheduler-candidate-tools-v1) 分別保留。

| 批次／輪 | 16 ms：最少記錄／原生事件 | 8 ms：最少記錄／原生事件 | 1 ms：最少記錄／原生事件 |
| --- | --- | --- | --- |
| 1／1 | 74.389／76.763 | 66.910／66.920 | 60.843／59.332 |
| 1／2 | 74.293／76.947 | 66.096／66.168 | 58.134／57.534 |
| 1／3 | 78.065／78.354 | 68.342／66.848 | 97.296／111.857 |
| 2／1 | 73.676／75.215 | 65.722／66.612 | 58.973／58.572 |
| 2／2 | 75.617／78.931 | 74.113／68.198 | 59.152／58.208 |
| 2／3 | 78.395／78.496 | 68.045／67.230 | 58.338／61.582 |

每個控制組皆有輸入期間 idle 機會：第一批 16ms 為 16／17／15 次、8ms 17／17／9 次、1ms 17／18／9 次；第二批相應為 17／16／16、18／17／17、17／18／17。idle callback 存在不等於每個 apply 都已被 compositor 呈現。所有組最後位置及圖面／hits 等價通過、正式 serialization 相等、callback errors=[]。

1 ms 第一批第三輪的第二個 motion，等待至 flush 約 2～4 ms、flush 約 13～14 ms、整體約 105～112 ms，process CPU 109.375 ms；額外成本並不全在 timer 等待。當時前一個 8ms continuous 組 idle 也降為 9 次，原因未證實，不推定系統頻率／負載是原因，也不抹除該負面結果。8ms 在第二批第二輪亦有最少記錄 median 74.113 ms 及原生首步約 129 ms 波動；只說六輪 median 低於同輪 16，不能宣稱所有步驟／首步／tail 均改善。

選 8 ms 作局部產品修法，再以獨立產品三對驗證；不採 1ms 的最佳五輪作預設，不用 0ms 的 timer 優先權增加 idle 飢餓風險。Tcl 的 timer／idle 語意見 [官方 after 文件](https://www.tcl-lang.org/man/tcl8.6/TclCmd/after.htm)。修法只減少等待，不改圖面／命中／資料，不可能僅憑此解決約 50 ms native 成本。回復條件及具體任務見 design D7、tasks 10。

### 8 ms 產品驗收與下一階段

產品只改 `RenderScheduler.PAN_INTERVAL_MS` 16→8，既有具體 timer assertion 改為 8；沒有移除斷言或修改 render／命中／dirty priority／generation／取消邏輯。Before 是 [M2+16ms 副本與完整 SHA](../../../../tmp/dxf_preview_pan_investigation/m2-before-timer/manifest.json)，After 是 M2+8ms。三對獨立 process 同輪順序 B1、A1、A2、B2、B3、A3，固定五條路徑及同一工具／環境／source SHA；不是將工具暫設 timer 的數字當產品結果，也不和較早批次混算收益。

Raw：[B1](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/before-1.json)、[A1](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/after-1.json)、[B2](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/before-2.json)、[A2](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/after-2.json)、[B3](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/before-3.json)、[A3](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/after-3.json)；[summary](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/summary.json)、[runtime manifest](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/runtime-manifest.json)、[彙整程式](../../../../tmp/dxf_preview_pan_investigation/summarize-timer8.py) 與 [精確工具原碼](../../../../tmp/dxf_preview_pan_investigation/timer8-product-final/tool-source)。六檔產品／工具 hashes 已逐一核對，AST 核對 before=16、after=8。時間定義及採樣與前一產品組相同，不是螢幕 FPS。

Sustained 每輪首步外後 20 步，單位 ms：

| 配對 | M2+16 median／p95／max | M2+8 median／p95／max | median 降幅 |
| --- | --- | --- | --- |
| 1 | 75.358／80.672／81.059 | 66.696／69.671／70.941 | 11.49% |
| 2 | 75.558／77.607／77.860 | 66.324／74.001／79.184 | 12.22% |
| 3 | 75.546／85.037／86.645 | 64.801／67.610／73.907 | 14.22% |

每輪 motion full=0、release full=1。持續段有一致中位改善，但 A2 max 略高於 B2；**median 仍約 65～67 ms、p95 約 68～74 ms，33／50 ms 與原始至少 75% 目標仍未通過。**

| 路徑／每輪樣本 | M2+16 median（1／2／3） | M2+8 median（1／2／3） | 每輪 full（兩版相同） | 全三輪 max，16→8 |
| --- | --- | --- | --- | --- |
| recenter，3 | 36.515／37.996／38.563 | 30.242／29.838／28.866 | 0/3 | 45.127→34.498 |
| dense，3 | 28.584／37.758／30.190 | 19.664／20.935／21.273 | 1/3 | 63.289→57.191 |
| large，3 | 22.808／22.720／30.025 | 15.131／14.765／19.155 | 1/3 | 108.705→115.551 |
| reverse，42（median 去首步） | 37.513／37.494／37.094 | 30.125／29.294／29.836 | 7/42 | 94.266→103.171 |

小樣本跨區不報 p95；reverse 後 41 步 p95 每輪由 79.166／81.177／79.376 降至 70.183／73.506／72.056。large／reverse 的最大停頓仍可能較高，不能以中位改善抵銷；所有逐步 raw 與小樣本完整數列在 summary 保存。

各階段依第 1／2／3 輪列 ms；首步為直接 press-to-first、含刻意輸入間隔，不相加 medians：

| 階段 | M2+16 | M2+8 |
| --- | --- | --- |
| 全圖直接首步 | 96.821／93.193／98.045 | 87.153／101.800／82.717 |
| 全圖 press drain | 0.390／1.560／0.291 | 0.944／0.569／0.139 |
| 全圖路徑 ready | 147.043／154.876／155.353 | 142.225／153.512／142.808 |
| 全圖 release | 142.169／150.228／154.688 | 145.589／150.424／140.104 |
| recenter 首步 | 53.680／56.285／56.011 | 47.196／46.872／46.167 |
| recenter ready | 60.382／60.601／65.352 | 58.759／60.296／54.273 |
| recenter release | 56.927／60.347／63.115 | 65.005／55.603／58.423 |
| dense 首步 | 43.909／44.397／43.664 | 35.220／35.415／36.978 |
| dense ready | 34.145／29.860／35.560 | 31.855／33.138／34.387 |
| dense release | 40.643／41.250／52.194 | 57.333／42.221／52.111 |
| large 首步 | 126.337／125.699／116.339 | 132.752／115.856／123.139 |
| large ready | 56.617／60.673／73.470 | 86.660／58.263／63.559 |
| large release | 25.545／25.171／26.881 | 27.199／24.115／23.247 |
| reverse 首步 | 56.773／52.527／54.491 | 102.634／49.333／45.026 |
| reverse ready | 63.216／62.761／65.750 | 68.311／65.256／63.343 |
| reverse release | 58.569／62.806／61.737 | 62.835／62.452／61.788 |
| cached Dialog ready | 9128.398／7346.580／8269.731 | 7611.650／7958.502／7303.037 |
| 初次讀檔＋辨識（分列） | 8832.449／7231.295／7208.471 | 7745.089／7495.725／8672.708 |

首步、ready 與 release 沒有全部改善：A1 reverse 首步約 +81%、large 路徑 ready 約 +53%；前者 103 ms、後者 87 ms，保留為波動／未解成本，不能宣稱 8ms 修好全部首步。正常 FULL 的排程不使用 PAN timer，仍不足以從這批 aggregate 回溯特定原生函式的原因。原始第三對 ready +24% 的歷史根因亦無法由新數字補造，3.5／6.2 不勾選。

兩版五條路徑峰值 items 完全相同：1449／485／200／485／485。process peak working set MiB，16ms 為 225.238／225.129／224.793，8ms 為 225.031／224.594／224.645；是累積 process peak，不代表 prepared 私有配置量。30 個路徑皆正式 serialization 相等、callback errors=[]、release full=1；沒有增加 prepared 範圍或圖元集合。

[timer8-focused](../../../../tmp/dxf_preview_pan_investigation/timer8-focused.log) 124 tests 全通過，涵蓋既有 pure／native／M2／正式隔離／visibility／elevation filter／CAD 互動；[timer8-regression-boundaries](../../../../tmp/dxf_preview_pan_investigation/timer8-regression-boundaries.log) 102 tests 中 101 通過，唯一 error 為前述既有暫存腳本 BOM。前一階段 429 tests 的完整回歸保留，不宣稱此次重跑所有 429，也不將重複 cases 累加。

[最後產品獨立等價](../../../../tmp/dxf_preview_pan_investigation/timer8-product-equality.json) 5 條路徑、72 次 motion 逐步對照停用 preparation 的正常 full，所有可見 native 種類／座標／樣式／tags／順序及三類 hits 一致，正式 serialization 相等、無 callback error；診斷時間不採為產品 timing。兩批 scheduler 對照的精確工具原碼另保存在 `scheduler-candidate-tools-v1/` 與 [v2](../../../../tmp/dxf_preview_pan_investigation/scheduler-candidate-tools-v2)，均核對 raw SHA。

使用者「拖動改善，沒有漏圖或回跳」回饋對應 M2+16ms；8ms 的 renderer／內容不變，但不能把先前回覆改寫成已人工操作 8ms。新的數值／事件與正常 full 等價證據分開記錄，整體 UX／結案 gate 仍保留。

### 歷史：8ms 階段的 disposition 與研究建議

本階段保留 M1＋父容器游標＋M2＋8ms：有分開的同批產品收益、latest／release／命中／lifecycle／正式資料保護及資源證據。整體仍不達原始流暢數值目標；持續段 full 已為零、線性 facts 約毫秒級，而完整 native 線圖 idle 約 50 ms，是下一階段最直接的瓶頸證據。spatial 或減少 recenter 的 subset 不能消除 coverage 內每步的原生顯示，故目前不啟動它們。1ms 只可能再省有限等待，且有未解負面結果，不作達標捷徑。

下一個建議是**先做「拖動時影像快取」的隔離可行性原型**，尚未獲准、未納入目前 scope、未實作：驗證能否從相同 Tk renderer 可靠取得完整且未被其他視窗遮擋的有限世界圖面，固定資訊／工具層分離；在相同 scale 只搬動畫面快取，三類 hits 仍由目前 viewport／既有模型幾何同步。預備不足、大跳、失效、zoom／resize 或無法可靠取圖立即回現有正常 renderer，release 正規化；不得延至 press 建圖。先以每側 10%／單一準備集合／最多兩張 surface／額外 32 MiB 為原型上限，量 cache 建立、第一步、持續／recenter／release 與資源釋放。原型必須比較像素／樣式／z-order、文字清晰度、分數位移及三類非空 hits／工具資格；若可靠取圖、畫質、準備或資源有一項不成立就否決，不直接換 backend 或導入產品。

這是針對約 50 ms native 成本的可檢驗假設，尚無收益保證。需先由使用者決定是否擴大技術範圍，再修訂 proposal／design／tasks；另一個選項是保留目前產品改善，將未達數值與無法回溯的歷史 ready 明列為階段限制，另行決定結案條件，不能自行降低目標或歸檔。Architecture／Workflow、sync／archive 仍未進行。
