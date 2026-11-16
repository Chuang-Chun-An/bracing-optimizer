# DXF 預覽拖曳優化提案

## 閱讀導航

| 優先級 | 閱讀位置 | 用途 |
| --- | --- | --- |
| P0 現在必讀 | 本文「快速摘要」「範圍與重新評估條件」 | 確認正式產品 M2＋8ms、硬 gate 與 deferred／rejected 邊界 |
| P0 現在必讀 | 本文「主要流程」「不變事項」 | 確認收尾與既有操作邊界；歷史量測可先跳過 |
| P1 實作前閱讀 | [design.md](design.md) D1～D6 的既有 contract、D7 的局部修法與 M2；[拖曳規格](specs/dxf-review-preview-pan/spec.md)全部 Requirements；[tasks.md](tasks.md)「目前進度與恢復順序」及第 8～9 組 | 理解已採用方案、回退邊界與剩餘驗收 |
| P2 歷史研究，現在可跳過 | design D8「影像快取隔離原型」、tasks 第 11 組 | 先驗證取圖與等價，再量效能；僅工具原型，失敗可否決，不代表採用產品 |
| P2 Deferred，現在可跳過 | [design](design.md) D11、[tasks](tasks.md) 第 14 組；[拖曳規格](specs/dxf-review-preview-pan/spec.md)「拖入新區域不得缺圖」「圖面與命中須使用相同位置及顯示資格」「平移只改變可丟棄的顯示狀態」 | 理解完整畫面、M2 退回與工具隔離；D8～D10 詳細時序需要追溯時再讀 |
| P2 需要時再讀 | 本文「量測依據」；[實測報告](performance-report.md)各組 raw；design D3 的 M3；既有 [角色／高程顯示規格](../../../specs/dxf-review-layer-visibility/spec.md)「隱藏內容不得保留圖面命中」「Candidate／temporary overlay 只保留既有工具語意」「高程切換與更新須保持互動及生命週期一致」 | 追溯證據與核對相容性，M3 尚未觸發 |

目前可先跳過辨識、Solver、工程資料面板、Main 預覽及匯出 specs；本次不改其行為。

## 本次產品收尾決策（2026-11-13）

正式交付基線為 M1 reusable scene、latest-position coalescing、guarded rebuild、release 合併一次 final FULL_SCENE、viewport／Canvas／hits 同步、lifecycle／generation 保護、專用父容器游標、M2 每側 10% prepared margin、原生圖元 budget／adoption guard／fallback，以及 PAN_INTERVAL_MS = 8。DesignZone preview annotations 保持停用。

本次完成的硬 gate 是顯示／命中／filters／工具／正式資料隔離正確性、生命週期、資源釋放、必要回歸與 boundary、目前 M2＋8ms 的人工拖曳驗收及 OpenSpec implementation verification。任何真實 correctness regression 都阻擋收尾。

33 ms median／50 ms p95／同輪原始 baseline median 改善至少 75% 保留為未達的 initial engineering target，不改寫既有數據，也不作為必須新增架構的產品 Blocking。首步／ready／跨界／release 的全部數據及歷史 ready +24% 無法回溯的原因保留為已知限制；不得隱藏新發現的 correctness 或不可接受 UX 問題。

D8／D9／D10 為 Rejected，不再執行；D11 為 Deferred research／non-blocking follow-up，technical feasibility 與 product adoption 均未成立，不建置 C extension、不改產品依賴或打包。M3 未觸發。下文研究規劃、當時缺口及否決記錄保留作歷史，不能解讀為本輪工作指令。收尾後才另開全面 DXF Preview review；本輪不擴張 wheel／resize／selection／hover 等優化，也不自動 sync／archive。

## 快速摘要

- **目前產品收尾（2026-11-14）**：M1＋cursor parent＋M2 每側 10%＋8ms 正式保留；目前版本全部人工情境接受，47/47 active tasks 完成。最新回歸通過 pan／layout 原 assertions，既有清冊／BOM 與歷史 foreground 警告保留；33／50／75% 工程目標未達。詳見 verification-report 最終結論，不自動 archive。

- **歷史 D11 規劃入口（現已 deferred）**：當時把「保留 Tk 繪圖、直接保存繪製中的世界圖層」寫成有限原型計畫，見 [design](design.md) D11、[tasks](tasks.md) 第 14 組；尚未實作或證明收益。原生擴充指配合 Tk 版本編譯的小型 C 元件；繪圖緩衝區指 Tk 當次繪圖使用的暫存像素。原型只在工具載入，產品維持 M2＋8ms。
- 離屏及正常畫布的 PrintWindow 方案均不採用，既有失敗與 [正常來源研究](displayed-cache-report.md) 保留。新原型直接研究繪製中的像素，不重開這兩條截圖時序路線。

- apply 前中鍵移動會反覆完整重畫；第一階段（M1）已能在內容足夠時搬動現有圖元，但實測仍有明顯停頓。
- 第一階段採用已確認的體驗：**拖動中持續更新；放開後允許短暫停一下完成完整重畫**。
- M1 初批持續段改善約 52～57%，當時仍約 211～213 ms。後續游標修法縮短首步，M2 後再以六輪對照將 PAN 等待由 16 改 8 ms；11 月 11 日三對產品低倍率持續段約 65～67 ms，仍未達原定目標；11 月 13 日同版三程序為 231.900～305.515 ms，原因未知；2026-11-14 使用者已確認目前版本全部人工情境可接受，數值未達仍如實保留。不同批次不直接算加速比。
- 最後畫面、點選位置、角色／高程篩選、目前選取及工具狀態保持正確，不改正式工程資料。
- M2 已依候選對照採用每側 10% 有限預備，一般放大跨區每輪 full 從 3 次降至 0 次，42 步往返從 42 次降至 7 次。它減少跨區重建，仍不能代替持續段問題的解法；M3 保留條件式評估。
- 影像原型被否決後，已依使用者同意完成黑圖根因續查：取圖前就有黑／舊圖，來源／目的同步仍無法保證離屏內容最新；[續查結論](capture-diagnosis-report.md) 維持不採用，目前不再沿同一離屏取圖時序重試。

## 現況與目標

| 操作 | apply 前 | 目前產品狀態 | 本次目標及待解缺口 |
| --- | --- | --- | --- |
| 按住中鍵拖動 | 每次實際更新完整重畫 | coverage 足夠時搬動圖元；11 月 13 日同版持續段約 232～306 ms，舊 65～67 ms 配對保留於報告 | 持續跟隨最新位置；數值未達明列限制，本輪只做必要驗收 |
| 拖進原畫面外區域 | 每次完整重畫 | 每側 10% 有限預備，實際 viewport 同步顯示／命中；不足則正常 full | 一般跨區及往返中位耗時改善，但最大停頓仍須揭露與目視驗收 |
| 放開中鍵 | 結束平移，沒有獨立收尾重畫 | 採最後位置並合併一次 full；11 月 13 日全圖三程序約 178～650 ms | 保留最後視野，允許收尾短暫暫停；獨立揭露成本 |
| 在新位置點選 | 使用完整重畫後命中資料 | 三類 hits 同步，已有非空 fixtures 及原生 Tk 測試 | 持續維持新位置命中、舊位置無殘留及工具語意 |

「完整重畫」指重新準備目前顯示資料、刪除及建立整個 Canvas 場景與命中索引。「Coverage」指現有已準備內容足以正確顯示及命中新視野的證據，不只是舊畫面矩形。「受控重畫」指不足時由同一排程機制按最新目標完整重畫，並防止舊工作回寫。「緩衝區」是 M2 的有限畫面外預備；畫面外預備項目依實際視野隱藏且無命中，不改 DXF 或工程幾何。

## 主要流程

1. 預覽完成正常顯示，保存目前場景版本及最小必要 coverage 資料。
2. 按下中鍵，記住這次拖曳的起點與目前場景版本。
3. 拖動時只保留最新位置；coverage 仍成立則搬動世界圖形並同步固定資訊與命中，否則完成受控重畫後才採用完整的新畫面。
4. 放開時採用最後滑鼠位置，取消過期的待執行移動，排一次完整重畫，畫面保持最後視野。
5. 若期間有真正的場景變更或視窗生命週期事件，結束舊拖曳並沿既有更新流程處理，舊 callback 不得覆寫新狀態。

目前 M1、專用父容器游標、M2 及 8ms 局部排程修法已接上；證據見 design D7、performance report 及 tasks 第 6～10 組。人工改善回覆對應 M2+16ms；8ms 有獨立產品量測／回歸／正常 full 等價，仍追蹤低倍率成本及首步／ready 波動。使用者其後同意先做影像快取隔離原型，範圍與否決 gate 見 D8／tasks 11；[隔離原型報告](image-cache-prototype-report.md) 已記錄黑圖失敗與否決結論，目前不採用該候選，產品維持 M2+8ms。

## 不變事項

中鍵平移、滾輪縮放及雙擊中鍵顯示全部的操作契約不變。角色／高程／外框篩選、聚焦例外、候選點與修補工具、選取優先序、清單焦點及顯示資格不變。拖曳不提交草稿、不修改 Review／Project／dirty／Solver input，也不恢復目前已停用的設計分區標註。

## Why

Y1A 初批 M1 量測證明移除重複建圖有收益，但不是完整解法；後續同批原生顯示／游標對照支持局部首步修法，跨區頻繁 full 支持 M2。最新產品對照仍留下低倍率持續工作及部分尾端停頓，ready 亦有波動。使用者已接受放開後短暫重畫，目標仍是拖動中持續更新；應分開驗收這些成本，而非僅縮短 coverage 掃描或增加預載。

## What Changes

- 新增 DXF Review Preview 的拖曳場景重用、最新事件合併及單次收尾機制。
- 補齊 coverage 不足時的受控重畫、命中同步、場景失效與視窗中斷處理。
- 保留 M1，依調查採用專用父容器游標及 M2 有限預備；每個完整場景限制 prepared attempt 的圖元數與相對放大量，超限同次回正常 full，不建立 subset renderer 或 spatial index。
- 新增等價性、生命週期及分組效能驗收，分開呈現首步、區域內持續更新、recenter、密集跨界、大跳及放開後耗時。

### 範圍與重新評估條件

**In Scope**：目前正式 M1／M2＋8ms 的必要 correctness 修正、對應測試、現行產品量測、人工 UX、文件與最終驗證。`dxf_import/dialog.py`、`preview.py` 及 `preview_pan.py` 為既有產品範圍。

### 歷史研究範圍（已結束或 deferred，非本次 apply）

先前授權的 tools／tmp 影像研究保留如下；D8～D10 已否決，D11 不執行。

歷史 D11／tasks 14 的有限原型計畫（現已 deferred）：在 tools／tmp 研究小型 Tk C 擴充，於世界圖形畫完、固定資訊畫上去之前保存完整影像。先檢查可維護的介面與可重現建置，再驗畫質、命中、失效退回，最後才量效能與資源。這是對先前工具「不新增元件」範圍的明列擴充，不授權更換產品 renderer／Tk DLL、修改產品依賴或安裝全機開發環境。此為當時規劃；目前 deferred，不待本 change 的後續 apply。

**Out of Scope**：Hover 效能專案、選取資訊面板／widget 重用、高程資料讀取優化、一般來源可見性批次化、Main／Matplotlib 預覽、PNG／JPEG、辨識、Solver、工程規則、持久化格式、分區標註恢復及不相關重構。

目前沒有待確認的產品語意。不得漏圖、coverage 充足時不得 full 是硬邊界；「跨界完全無感」不是固定數值保證。M2 已經過候選比較及產品實作，剩餘未達標成本不自動觸發新策略。M3 仍需各自的查詢／繪製瓶頸證據。排程間隔、預載大小等屬 Implementation Detail。

原量測涵蓋 pan 的 Tk 更新、cursor／hover 清理、scheduler 及 cached preview 初始化的退步定位，不延伸成一般 hover、辨識或面板優化專案。使用者其後同意影像快取的隔離原型：驗證可靠取圖、文字清晰度、像素與命中、跨區 fallback、首步／準備與記憶體；取得完整證據才另作產品採用決策。未授權修改正式 renderer、加入新 backend／依賴、改變畫質／工程資格或降低驗收目標。原型取圖失敗可直接否決，不以桌面裁圖或放寬等價掩蓋。

D11 僅為工具內 C 元件及其建置可行性的例外；既有產品邊界、像素等價與三類命中規則不變。正常畫布外尚無影像的區域不能冒充 M2 預備像素；不能證明影像完整時沿用既有 M2 流程，不因影像拒絕而每步強制完整重畫。沒有可維護的介面、無法可靠判定完整繪製，或成本不合理，都允許否決新原型；不自動改走 Agg／Pillow 或降低畫質。

當時候選被否決後，使用者同意繼續「黑圖根因調查」。僅在 tools／tmp 縮小固定案例、追蹤 Tk／HWND 生命週期，對照有文件依據的完成／同步機制與安裝前拒絕方式；不以任意 sleep 或重跑到偶然通過替代證明。不修改產品、不重啟效能競賽，也不直接實作只在低倍率啟用的產品策略；可靠性結論先依 D9／tasks 12 記錄。

歷史 D10 接續 D9 的研究出口，曾另驗「正常已顯示畫布」是否能提供可靠且不干擾使用者的世界影像來源。固定資訊不得烘進移動影像；不得把畫布外未擷取像素誤當 M2 預備內容。先在已知合成圖案、Y1A 及非空命中案例查明分層、邊界、還原與安裝前拒絕條件；沒有可靠方案可直接否決，不能因為來源在螢幕內就恢復 11.2／11.3。範圍仍限 tools／tmp，不改產品、不抓桌面／其他程序、不加依賴或 backend；詳見 D10／tasks 13。

若首步增加數百毫秒準備、初次預覽明顯退步、記憶體失控，或必須犧牲可見內容／命中才能改善，先定位並修正策略；不得以缺圖、無界 native 圖元或降低既有資格換取數字。後續里程碑未被量測觸發時不實作，也不作為完成 M1 的依賴。

## Capabilities

### New Capabilities

- `dxf-review-preview-pan`：定義流暢平移、放開收尾、畫面與命中一致、中斷及資料隔離行為。

### Modified Capabilities

無。既有角色／高程可見性、錯誤來源選取及清單定位規格維持；新 capability 補上拖曳的更新契約，不複製或放寬其規則。

## Impact

沿用現有 Presentation → Review workflow／models 方向；viewport 仍是視野唯一真相。新增資料皆為可丟棄的顯示快取，不新增 Application／Domain／Algorithms 依賴、套件或 persistence migration。預期只改變 DXF 預覽的顯示更新生命週期；實作驗證後才按實際改變更新 Architecture／Workflow 對應段落。

D11 的新增建置元件僅屬隔離工具，SDK／編譯器需求、版本相容與獨立打包成本須先列明並驗證；正式產品套件與打包流程維持。此計畫不代表新的長期架構已成立，也不恢復 11.2／11.3 或完成整個 change。

### 歷史量測依據（最新收尾見 performance-report 開頭）

目前結果以 [實測報告](performance-report.md)「M2 產品結果與剩餘缺口」為入口，另有「第 6 組調查與游標修法」的三對可靠性／首步證據。以下保留初批 M1 與審查探針的歷史依據，不代表所有當時缺口仍未補測；人工拖動回饋已補，舊 ready 原因仍未定位。

以 [M1 實測報告](performance-report.md) 為目前決策依據。相同環境三對交替 baseline／M1（每對後 20 步）median 分別為 436.626→211.239、496.756→211.154、478.530→212.527 ms；M1 pooled p95 307.335 ms。baseline 是 apply 前工作樹副本，不是第三版；不能據此回答第三版的精確速度差。詳細 hashes、路徑、raw 及各組限制留在報告。

coverage 充足的 63 次 motion 無 full；M1 pan flush median 21.580 ms，其中 coverage 約 3.282 ms。跨界 24/27 次 full；press 後 Tk drain 約 221～278 ms，主測尚缺三輪直接 press-to-first timestamp；第 3 對 cached ready 約 +24% 退步未定位。數字是工具量測的輸入至套用耗時，不是螢幕 FPS，也不能把 Tk `update` 的 C/Tcl 時間全稱為純 paint。不同 probe 數值不混算。

既有 [分段報告](../../../../tmp/y1a_preview_versions/phase-report.md) 的 retained prototype 曾報 11.5～14.4 ms，但原生 Tk 測試發現其同類 `all && !coordinate_axis` selector 沒有搬動世界圖元；主要只比對 release 後結果，因此該值不能作為實際拖動速度證據。M1 已改用 `!coordinate_axis`，並逐步核對原生圖元與正常 renderer 等價。保留歷史紀錄追溯，不用其最快值判定正式實作流暢。

原生 scrolling、move all 與停用 native picking 的三輪隔離均未顯示穩定足夠的收益；它們只是工具內對照，沒有導入產品。電腦操作介面已恢復並觀察目前 M2 產品的顯示／zoom／fit；連續中鍵拖動則由使用者回覆改善、沒有漏圖或回跳。correctness／副作用與回歸已補測，剩餘效能及最終驗收缺口見 [階段驗證](verification-report.md)。

唯讀審查的隔離補測確認：Y1A 有 982 筆來源幾何、68 筆文字、137 個工程構件；固定場景有 1449 個 native items、169 筆 member hits，candidate／error-source hits 為零。1050 筆來源／文字 bbox 的線性候選查詢約 0.17～0.18 ms，尚不包含完整資格或繪圖，沒有證據要求第一版建立 spatial index。[補測資料](../../../../tmp/y1a_preview_versions/pan-review.experiments.json)

首步補測中，正常 cursor 切換後的 handler 約 1.6～2.0 ms、Tk drain 約 53～61 ms；隔離略過按下時 cursor 設定後，drain 約 0.7～1.0 ms。這支持先調查游標相關 Tk 工作，不能回推歷史 353～534 ms 全部來自游標，也不能把略過 cursor 的探針視為正式修正。[首步對照資料](../../../../tmp/y1a_preview_versions/pan-review-first.experiments.json)
