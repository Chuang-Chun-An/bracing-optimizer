# optimize-dxf-preview-pan：實作驗證（完成，保留警告）

## 閱讀導航

- **P0 現在必讀**：「最終驗證結論」「WARNING／已知限制」；後面的收尾中／D8～D11 歷史可先跳過。
- **P1 實作前閱讀**：「規格對照」「測試與 Scope」、[performance-report.md](performance-report.md)「M2 產品結果與剩餘缺口」、[tasks.md](tasks.md) 尚未勾選的項目。
- **P2 需要時再讀**：[design.md](design.md) D1～D7、[spec](specs/dxf-review-preview-pan/spec.md) 對應 scenarios、報告內連結的原始紀錄。Main／Solver／工程規則可跳過。

## 本次產品收尾決策（2026-11-13）

正式交付基線為 M1 reusable scene、latest-position coalescing、guarded rebuild、release 合併一次 final FULL_SCENE、viewport／Canvas／hits 同步、lifecycle／generation 保護、專用父容器游標、M2 每側 10% prepared margin、原生圖元 budget／adoption guard／fallback，以及 PAN_INTERVAL_MS = 8。DesignZone preview annotations 保持停用。

本次完成的硬 gate 是顯示／命中／filters／工具／正式資料隔離正確性、生命週期、資源釋放、必要回歸與 boundary、目前 M2＋8ms 的人工拖曳驗收及 OpenSpec implementation verification。任何真實 correctness regression 都阻擋收尾。

33 ms median／50 ms p95／同輪原始 baseline median 改善至少 75% 保留為未達的 initial engineering target，不改寫既有數據，也不作為必須新增架構的產品 Blocking。首步／ready／跨界／release 的全部數據及歷史 ready +24% 無法回溯的原因保留為已知限制；不得隱藏新發現的 correctness 或不可接受 UX 問題。

D8／D9／D10 為 Rejected，不再執行；D11 為 Deferred research／non-blocking follow-up，technical feasibility 與 product adoption 均未成立，不建置 C extension、不改產品依賴或打包。M3 未觸發。下文研究規劃、當時缺口及否決記錄保留作歷史，不能解讀為本輪工作指令。收尾後才另開全面 DXF Preview review；本輪不擴張 wheel／resize／selection／hover 等優化，也不自動 sync／archive。

## 最終驗證結論（2026-11-14）

| 面向 | 結果 |
| --- | --- |
| Completeness | **47/47 active checkboxes**；6 requirements／21 scenarios 有實作、測試／量測或目前版本人工證據。11.2／11.3 rejected、14.1～14.5 deferred，以原編號非 checkbox 保留，沒有勾成完成產品 |
| Correctness | 目前 M1／cursor／M2 10%／8ms 保留；58 focused native 通過、Y1A 5 路徑／72 motions 正常 renderer 獨立等價通過；目前版本人工完整情境接受 |
| Final regression | 最新原 14 模組 **429 run、428 pass、1 既有診斷清冊 failure、0 error／skip**；pan／layout／focus 原 assertions 通過，沒有降 assertion、刪 test 或跳過新失敗 |
| Boundary | 最新 **16 run、15 pass、1 既有 tmp BOM error、0 skip**；沒有排除工作目錄掃描或改讀碼方式 |
| Coherence | 正式基線與 proposal／spec／D1～D7／tasks／兩份報告一致；工程數值未達保留 known limitation，D8～D10 rejected、D11 deferred、M3 未觸發 |
| Strict validation | 2026-11-14 指定 strict／no-interactive 命令 exit 0；最終文件更新後再次核對，結果見 [strict 紀錄](../../../../tmp/dxf_preview_pan_closure_20261114/strict-validation-result.json) |

**本次 apply 產品工作已完成，可進入後續 archive 流程；本輪不執行 archive 或 sync。Implementation verification 無 CRITICAL，以下 WARNING 全部保留。**這不是全 repository 測試全綠，也不是 33／50 ms 效能達標。

### 目前版本人工接受

2026-11-14 使用者針對目前 M2＋8ms 回覆：**「已檢查全部情境，體驗可接受，未發現上述問題」**。涵蓋全圖持續、放大跨 prepared 區域、快速反向、大跳、release／立即第二次手勢、角色／高程篩選、selection 與至少一工具。確認持續與收尾停頓可接受，沒有漏圖／回跳／hit 錯位／操作破壞。[原始回覆與版本](../../../../tmp/dxf_preview_pan_closure_20261113/manual-ux.json)；使用者回報不冒充代理觀察、錄影或數值達標。

### Foreground disposition：保留歷史警告，非未實作產品

11 月 13 日 `not-created/keyboard` 的全域 foreground HWND assertion 曾失敗；原始 failure、兩次程序異常與所有重跑紀錄完整保留。相同案例在目前／pre-pan 各三次獨立程序通過後，本輪再以**原 429-case 完整順序及原 assertions**核對，該案例與所有 layout／pan focus cases 通過；只增加唯讀 HWND／PID 歸屬紀錄，沒有等待、重新聚焦、修正狀態或攔截 assertion。

32 次讀取／16 組前後 HWND 相同，包含原 `not-created/keyboard`；觀測顯示桌面前景可以屬於測試程序以外，Tk 內部焦點與桌面全域前景不能混為一談。**這不能反推前次失敗原因，也沒有宣稱修復。**依目前完整回歸、獨立對照、未改 source 與實際 UX 證據，沒有成立可重現的 pan correctness defect；前次失敗列為歷史 intermittent foreground WARNING，不改記 pass、不增加通用焦點 framework。若後續重現或使用者回報操作搶焦點，須重新當 correctness 問題處理。[disposition](../../../../tmp/dxf_preview_pan_closure_20261114/foreground-disposition.json)、[32 筆觀測](../../../../tmp/dxf_preview_pan_closure_20261114/foreground-observations.jsonl)、[16 組對照](../../../../tmp/dxf_preview_pan_closure_20261114/foreground-pairs.json)。

### WARNING／已知限制

- 診斷清冊仍多出 `WALER_CONTACT_GEOMETRY_POLICY`，與 apply 前既有失敗相同；未改 producer／清冊或工程規則。
- 全目錄 boundary 仍因既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 UTF-8 BOM/U+FEFF 失敗一例；沒有新架構違反的證據，未以排除／刪檔讓測試變綠。
- 33 ms median／50 ms p95／原始配對改善至少 75% **未達**。最新 benchmark 仍是 11 月 13 日三程序 sustained median **305.515／256.816／231.900 ms**，與舊同版 65～67 ms 不同；差異及歷史 ready +24% 原因未知。原始數字、首步／ready／release／資源全部保留，不用已接受 UX 改寫數據，也不把 Tk drain 稱為 FPS。
- 前兩次帶額外定時 thread dump 的程序曾 access violation；原 log 保留。取消診斷用定時 dump 後的原 suite 完成，不能因此宣稱根因已解決。舊 foreground failure 亦保留如上。

### 驗證證據與 scope

[最新完整回歸](../../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.json)、[原 log](../../../../tmp/dxf_preview_pan_closure_20261114/final-foreground.log)、[最新 boundary](../../../../tmp/dxf_preview_pan_closure_20261114/boundaries.json)、[58 focused](../../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json)、[Y1A 72-step 等價](../../../../tmp/dxf_preview_pan_closure_20261113/product-equality.json)、[三程序 benchmark](../../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json)。重複 tests 不加總為獨立通過數。

[Implementation verification](../../../../tmp/dxf_preview_pan_closure_20261114/implementation-verification.json) 逐條映射 6 requirements／21 scenarios，核對原 tests hashes、產品 hashes、manual reply、raw hashes、目前 checkboxes 及七個 research dispositions。Completeness／Correctness／Coherence 無新增產品 CRITICAL；WARNING 不抹除。正式資料測試採真實 Workflow／ProjectDataModel 與最小 Main owner，不冒充完整 Main 人工驗收。

本輪沒有 production／tests／build／package 變更；只記錄人工回覆、必要 foreground／boundary 回歸、disposition 與完成狀態。前輪 Architecture／Workflow 的已驗證 ownership／lifecycle 最小更新保留，Domain／Solver 未改。所有當前 product／test bytes 與前輪證據相同；沒有 C extension、依賴、backend、Git state mutation、sync 或 archive。

## 收尾中階段快照（最終驗證前，非目前判定）

## 歷史：最終驗證前的收尾快照（11 月 13 日測試、14 日人工接受）

| 面向 | 結果 |
| --- | --- |
| Completeness | 45/47 active checkboxes；3.5 已完成，9.4／5.5 保持未完成。原 11.2／11.3 為 rejected 未通過，14.1～14.5 deferred 未執行，以原編號非 checkbox 保留，沒有算成完成產品 |
| Correctness | 6 requirements 有產品實作；20 個原有 scenarios 有測試／量測映射，目前產品人工 scenario 於 2026-11-14 取得全部情境接受回覆。58 focused 全通過、無 skip；Y1A 最新獨立正常 renderer 等價見下方 |
| Coherence | 正式產品 M1／cursor／M2 每側 10%／8ms 未回退；D8～D10 rejected、D11 deferred、M3 未觸發。未達工程目標保留，未加入新架構 |
| Regression | 429 run、427 pass、2 failure；boundary 16 run、15 pass、1 既有 error。不是全綠；原 assertions、fixtures、掃描範圍與失敗紀錄保留 |
| OpenSpec strict validation | 2026-11-13 執行指定 strict／no-interactive 命令，exit 0、valid；格式合法不能取代人工／regression 驗收 |

**結論：目前尚不具備 apply 完成／archive 條件。**目前 M2＋8ms 人工 UX／首步收尾已接受；必要剩餘是 foreground 回歸的 disposition；5.5 保持開啟。數值目標未達、D11 未執行或 M3 未觸發不是這個結論的理由。

### 歷史 CRITICAL（現已依上方最終結果處置）

- **9.4、5.5**：完整回歸出現一次 `test_not_created_preview_matrix` foreground HWND assertion 失敗；目前版／pre-pan 各三輪獨立同案例通過，selection／focus 在原失敗中也通過，但仍不能由此證明原因或直接忽略新失敗。沒有確認 pan correctness regression，也尚未將此例標為已解決。
- **5.5**：需完成上述 foreground disposition 後再宣告 implementation verification 完成；不把 incomplete checkbox 勾成已完成。

### 已完成與證據

- **3.5／人工接受**：2026-11-14 使用者針對目前 M2＋8ms 回覆：**「已檢查全部情境，體驗可接受，未發現上述問題」**。[原始回覆及版本證據](../../../../tmp/dxf_preview_pan_closure_20261113/manual-ux.json)。已檢查全圖持續、放大跨 prepared 區域、快速反向、大跳、release、立即第二次拖曳、角色／高程篩選、selection 與至少一種工具；回覆確認持續與 release 停頓可接受，沒有漏圖、回跳、hit／selection 錯位或操作破壞。這是使用者實際回報，非代理觀察或錄影；不代表數值達到 33／50 ms，也不抵銷 foreground 回歸失敗。

- [Focused native](../../../../tmp/dxf_preview_pan_closure_20261113/focused-native.json)：58/58，無 skip；涵蓋三類非空 hits／新舊座標、filters／focus／工具、queued dirty／release／latest／no-extra-full、budget／mapping／ratio fallback、Pause-Resume／destroy／session、正式 serialization／dirty／草稿／清單／偏好、無 recognition／Solver、annotation dormant 與資源釋放。
- [全目錄 boundary](../../../../tmp/dxf_preview_pan_closure_20261113/boundaries.json)：16 run、15 pass；唯一 error 為既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 BOM/U+FEFF，與前輪相同。未改讀碼、刪檔、排除掃描或降低 assertion。
- [Final regression](../../../../tmp/dxf_preview_pan_closure_20261113/final.json)：完整原 14 模組／429 cases，無 skip。既有 `WALER_CONTACT_GEOMETRY_POLICY` 診斷清冊失敗保留；foreground 新失敗的完整 trace 與六次獨立比較保留，不能說 429 全過。原生 focused 與 final 重複 cases 不累加為獨立總數。
- [現行產品獨立等價](../../../../tmp/dxf_preview_pan_closure_20261113/product-equality.json)：5 路徑／72 motions 逐步與停用 preparation 的正常 full renderer 比對 native 種類／座標／樣式／tags／順序及三類 hits，正式 serialization 相等、callback errors=[]。此診斷時間不列入 benchmark。
- [Current benchmark](../../../../tmp/dxf_preview_pan_closure_20261113/product-summary.json)：三獨立程序／15 路徑，所有正式資料相等、無 callback errors；motion FULL 0／0／1／1／7，release 每路徑 1，peak native 1449／485／200／485／485。source／工具 SHA、環境／場景核對及全部負面數字見 performance-report。
- **6.2** 完成現行時間線／分段證據核對與限制記錄；未回溯的歷史 ready 原因不冒充修復。**5.4** 在實作與本輪測試後，最小更新 Architecture 的 owner／純 Presentation helper 及 Workflow 的現行 pan／prepared／fallback／release／lifecycle；Domain／Solver 未改。查看 [docs scoped diff](../../../../tmp/dxf_preview_pan_closure_20261113/docs-scoped.diff)。

補充 scope 核對：對保存的 pre-pan DXF 子系統，_on_member_selected、_request_preview_render、_draw_preview AST 相同；新增的 pan before-request 邊界不同。這只是影響範圍證據，不能由此推斷全域 foreground HWND 改變原因或把該失敗改記為 pass。見 [scope-check](../../../../tmp/dxf_preview_pan_closure_20261113/scope-check.json)。

### WARNING：限制與診斷執行紀錄

33／50／75% 未達及剩餘 native/event、歷史 ready +24%、首步／尾端波動維持 known limitation，不要求新架構。這輪明顯較慢的原因未知；不能只依四份 source SHA 相同就認定系統原因；UX 接受另以 2026-11-14 的實際使用者回覆為據。Tk drain 不是實際 FPS。

兩次帶額外定時 thread dump 的完整程序曾 access violation；保留全部原 log。相同 suite／順序／assertions 取消定時 dump後跑完，不以此證明根因。首次受沙箱 Tcl 初始化影響而 skipped 的 native classes 不計驗收通過。未改 production／tests 來讓執行成功。

### Implementation verification 方法與 scope

依 `openspec-verify-change` 的 Completeness／Correctness／Coherence 逐條核對 proposal、6 requirements／21 scenarios、D1～D7 已採用方案、tasks 及兩份報告；[scenario 到 test／raw 的映射](../../../../tmp/dxf_preview_pan_closure_20261113/implementation-verification.json) 另外列明 incomplete gate。Source mapping 不能代替執行或人工接受。主要產品路徑：`preview.py::RenderScheduler`、`preview_pan.py::PanGesture/PanCoverage/PreparedPanScene`、`dialog.py::_start_canvas_pan/_apply_preview_pan/_end_canvas_pan/_interrupt_preview_pan/_before_preview_render_request/_rebuild_preview_scene`。

本輪 production files／tests／既有 tools／build/package 設定均未改；本輪只調整六份 change 文件、兩份長期 docs，以及 tmp 的必要 runner／raw／log／驗證輸出。初始雜湊核對見 before.json／implementation-verification.json；工作樹原有其他大量差異不算本輪修改。D8～D11 歷史與負面 raw 均保留，沒有 C extension、產品新依賴、Git state mutation、sync 或 archive。

## 2026-11-11 歷史階段快照（以下非目前完成判定）

## 歷史：驗證結論

| 面向 | 階段結果 |
| --- | --- |
| Completeness | 42/49 tasks；第 13 組正常來源研究完成，原 5 項缺口及原型 11.2／11.3 仍共 7 項未勾選 |
| Correctness | 6 個 requirements 都有實作路徑，M1／M2 原生等價、正式副作用與生命週期測試通過；使用者回覆拖動改善、無漏圖或回跳，數值效能仍有缺口 |
| Coherence | 產品仍為 D7 的游標、每側 10% M2 與正數 8ms timer；D8 僅在工具做隔離原型，因黑圖失敗否決，不導入產品；原始流暢目標未通過，沒有新 backend 或 M3 |
| OpenSpec validation | `openspec validate optimize-dxf-preview-pan --type change --strict --no-interactive` 已通過；僅表示 artifacts 合法，不表示功能或 UX 已驗收 |

目前**不可宣告 change 完成或可歸檔**。M2+16ms 階段已將 42 步往返 full 42→7；最新 M2+8ms 與同批 16ms 三對比較，低倍率 sustained 約 75→65～67ms，往返約 37～38→29～30ms，full 次數及峰值 items 不變。33／50ms 與 75% 初始目標仍未通過，部分首步／ready／尾端仍可能較慢；各批不與最早 211ms、原型最快值或第三版混算收益。正式資料隔離、回歸及獨立正常 full 等價已補，人工改善回覆對應 M2+16ms；舊 ready +24% 歷史原因仍未定位。沒有 sync、archive、Git state mutation、Domain／Solver 修改。

最新 D9／tasks 12 已完成黑圖根因續查：1,440 次同 DIB 同步前後無差異、240 次離屏更新精確回傳舊 frame；原工具正式 baseline 在 role-hidden／large-release 再次失敗（329,950 像素不同，upload／銷毀前 bitmap 已全黑）。來源暖機 fence 的當次完整矩陣通過，只支持受限初始化條件；冷離屏／離屏更新仍不可用，內部 native paint／compositor 時序尚未完全拆開。維持不採用，沒有恢復 11.2／11.3、沒有新產品效能或完整資源驗收；原失敗、探索診斷入口的修正、全部正式 raw／SHA 見 [續查報告](capture-diagnosis-report.md)。

## 歷史：規格對照

最新 D10／tasks 13 已完成正常來源研究：三獨立程序 960 次比較；有 Tk 排空且來源 GDI＋DWM 後 world 仍 35/120 取得舊固定框。完整 composite 無法還原被不透明框遮住的世界；Y1A 放大視野存在未擷取圖元片段。13 組非空命中／角色／高程／工具與 Y1A 的 native／hits／正常及例外還原、正式資料隔離核對通過；這不代表取圖品質或 image pan 通過。一般完整性與無干擾分層未成立，維持不採用；未安裝影像、未量 pan 速度、未跑本輪產品 regression，產品 SHA 與前輪相同。詳見 [最新研究](displayed-cache-report.md)。

| Requirement | 實作證據 | 驗證及限制 |
| --- | --- | --- |
| 持續拖動須更新最新視野 | `preview.py::RenderScheduler` 的具名 16 ms timer／單一 token／generation；`preview_pan.py::PanGesture`；`dialog.py::_apply_preview_pan` | M1／M2 原生 burst、反向、多手勢、零 full fast path、逐步正常 renderer 等價通過；三對產品量測已完成，效能目標未通過；使用者人工回饋拖動改善且無漏圖／回跳 |
| 放開後完成單次收尾 | `_end_canvas_pan`、scheduler `discard`、FULL_SCENE／PAN 合併 | release 早於 flush、release 新位置、重複 release、無位移、回原點及新手勢插入均有測試 |
| 拖入新區域不得缺圖 | `PreparedPanScene` 收集逐 culling 群組與 required facts；`PreviewRenderer` preflight／register；`_rebuild_preview_scene` 完成 mask／hits／budget 後才安裝 | 每側 10%／5000 圖元／4 倍上限；同 handle 多幾何與文字獨立裁切，等號／長線／空場景／進出／大跳正常 full 等價；超限同 callback 回 M1、失敗不 ready，release 仍一次成功 full；10 手勢集合不累積 |
| 圖面與命中須使用相同位置及顯示資格 | `_apply_preview_pan` 同步 mask／member 基準／candidate delta／原 error eligibility 與 stamp；座標軸獨立重畫；pan hover 清理 | 三類非空 hits、buffer-only 無命中、hidden／focus／角色／高程、候選草稿、兩種修補 overlays／替換正常 full 一致；原生 Tk selector 與實際 move 集合核對通過 |
| 場景變更及中斷須使舊拖曳安全失效 | `_before_preview_render_request`、scene guard／interrupt、Unmap／Destroy／FocusOut；source／member direct redraw 保守 full，direct visibility 重新 mask | revision／identity／dirty 交錯、外部 viewport 優先、內外焦點、畫布外 release、resize、wheel／fit、替換、最小化、銷毀及晚到 callbacks 已測；游標繼承與恢復正確 |
| 平移只改變可丟棄的顯示狀態 | live Dialog 的 gesture／coverage、既有 CADViewport；不寫 model／保存格式 | 真實 Review／ProjectDataModel serialization、revision、dirty false／true、selection／pending／修補草稿、native 清單及實際偏好檔不變；無 recognition／Solver／額外面板刷新、無 snapshot 讀取、主執行緒 mutation／無巢狀 update；新 live session 不共用 cache、annotation 為空 |

測試來源：[M1／scheduler](../../../../tests/test_dxf_preview_pan.py)、[native lifecycle／cursor](../../../../tests/test_dxf_preview_pan_gui.py)、[M2 prepared](../../../../tests/test_dxf_preview_pan_prepared.py)、[正式資料隔離](../../../../tests/test_dxf_preview_pan_invariants.py)。完整 Main owner 為最小實例與真實 ProjectDataModel，並非人工操作完整 Main 視窗；不誇大測試範圍。Y1A 非空 member、但 candidate／error 為空，後兩者以非空合成 fixture 驗證，兩者不可互相替代。

## 歷史：未完成項目（CRITICAL：結案前必要）

| Task | 必要後續工作 |
| --- | --- |
| 3.5、6.2 | 三對直接時間線、首步局部修法及分段 ready 已補；新資料未重現舊 +24% 差距，舊 raw 缺分段，歷史原因仍無法回溯；不自行當成修好 |
| 9.4 | 三對 M2 產品量測、等價、burst 與使用者拖動回饋已取得；仍依 5.3～5.5 等待整體效能／最終驗收，不因人工回饋改善就結案 |
| 5.4 | 在實作及必要驗收完成後，才按成立的 truth 最小更新 Architecture／Workflow；本階段未改長期文件 |
| 5.5 | 上述缺口完成後重做此驗證、strict validate 與 scoped diff，再判定能否結案；本次保留未勾選 |
| 11.2、11.3 | 隔離原型已取得否決結論；最後版本工具矩陣有黑圖，不能以早期品質／三對速度／局部資源通過補認。不是等待使用者目視驗收；重開需先證明可靠取圖與安全拒絕，未做產品採用 |

目前 M2 產品已經 CUA 確認可見 Y1A 全圖、滾輪 1.25× 及雙擊中鍵回 1.00×；drag API 不能指定中鍵。使用者對「全圖連續中鍵拖動、放大後往返跨區」的人工觀察問題回覆：**「拖動改善，沒有漏圖或回跳」**。此為使用者回報，非代理觀察或錄影；未單獨明述閃爍、觀察時長或各倍率尾端，不擴大解讀為所有 UX／數值目標通過。5.2 的量測及人工觀察紀錄已完成；9.4 的整體最終驗收仍未完成。`@oai/sky` 的另一個 Node 介面仍回報 os error 3。

### 歷史：8ms 局部修法的最後驗證

上述 M2 人工回饋針對 16ms 版本。最新產品只改 PAN timer 16→8，不改 renderer／dirty priority／取消／generation；具體 timer test 預期同步改為 8，其他 assertions 保留。三對獨立產品比較 sustained median 75.358／75.558／75.546→66.696／66.324／64.801 ms，改善 11.49～14.22%；p95 仍 67.610～74.001 ms，未達原目標。每輪 sustained full=0，固定往返 full=7/42，五組峰值 items 不變；首步／ready／large／reverse max 仍有波動，沒有宣稱全面改善。

[124 focused tests](../../../../tmp/dxf_preview_pan_investigation/timer8-focused.log) 通過；[其他回歸與 boundary 102 tests](../../../../tmp/dxf_preview_pan_investigation/timer8-regression-boundaries.log) 101 通過、1 同既有 BOM error。未將前次 429 tests 宣稱全部重跑。[8ms 產品正常 full 等價](../../../../tmp/dxf_preview_pan_investigation/timer8-product-equality.json) 5 路徑／72 motions 通過；三對 raw／source／工具 SHA 核對、直接首步／ready／release／資源與負面結果見 [performance report](performance-report.md)「8 ms 產品驗收與下一階段」。

tasks 10 完成局部實作與證據；5.3 完成「仍未通過」disposition。使用者其後同意先做影像快取隔離原型，proposal／design／tasks 已修訂；11.1 調查及 11.4 否決 disposition 完成。初版量得持續段約 66→21～22ms，但全圖 release 約 590～606ms、跨區 p95 變差；最後提早釋放取圖 Canvas 的修訂，在 `role-hidden/fractional-ready` 有 329,482 像素差異，世界內容黑圖、命中仍存在。沒有可靠安裝前拒絕，11.2 不通過；最後版本不進入三對效能及完整資源 gate，11.3 保留未勾選。各版本 raw、SHA、資源計數限制及測試矩陣見 [原型報告](image-cache-prototype-report.md)。產品未修改，原始缺口不降低，沒有改 backend／sync／archive。

## 歷史：測試與 Scope

最後產品 regression：[m2-regression-recheck.log](../../../../tmp/dxf_preview_pan_investigation/m2-regression-recheck.log)，429 run、428 pass、1 既有 failure，耗時 290.699 s。執行原則為 `.venv/Scripts/python.exe -B -X utf8`、`sys.path.insert(0,'tests')`、`unittest.defaultTestLoader.loadTestsFromNames` 與 UTF-8 TextTestRunner，完整模組清單：

```text
test_dxf_preview_pan test_dxf_preview_pan_gui test_dxf_preview_pan_prepared
test_dxf_preview_pan_invariants test_dxf_input test_cad_view_interaction
test_dxf_preview_visibility test_dxf_preview_elevation_filter
test_dxf_preview_elevation_gui test_dxf_review_items test_dxf_review_layout
test_dxf_source_exclusion test_dxf_design_zone_annotations
test_presentation_module_boundaries
```

[全目錄 boundary](../../../../tmp/dxf_preview_pan_investigation/m2-boundaries.log) 是未縮減的 `test_dxf_module_boundaries`＋`test_presentation_module_boundaries`：16 run、15 pass、1 既有 error。沒有以有界替代、跳過掃描或刪 assertion。Presentation 3 cases 與上列重複，不累計為額外通過。

第一次整合 regression 曾在清單焦點 GUI 案例約四分鐘無進展而人工中止：[原 log](../../../../tmp/dxf_preview_pan_investigation/m2-regression-final.log)。同案例隔離 2.952 s 通過：[log](../../../../tmp/dxf_preview_pan_investigation/m2-focus-hang.log)；保留原模組與順序重跑亦通過並跑完全部 429 cases。重跑有每 60 秒 faulthandler dump（累積計時、不是單例逾時），顯示當時在原生 Tk update，之後繼續完成；沒有修改產品或 assertion 來消除停頓，首次原因未證實，不把中止紀錄算 pass。

429＋16 計數含重複 presentation cases，不能直接相加宣稱獨立通過。原先 M1 416 cases 的歷史證據保留於 performance report，亦不加到本輪數字。

### 歷史：已辨識的既有失敗（WARNING）

`test_dxf_review_items.ReviewProjectionTests.test_diagnostic_code_inventory_has_one_explicit_description_source` 在 apply 前 DXF 副本也失敗：producer 掃描額外得到 `WALER_CONTACT_GEOMETRY_POLICY`。本 change 未修改該診斷 producer／清冊，不以修改工程規則或降低 assertion 消除它。

邊界 error 定位為既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 UTF-8 BOM；全工作目錄測試用 UTF-8 讀取再 `ast.parse` 得到 U+FEFF。檔案日期為 2026-11-07，未由本 change 修改。未刪檔、改讀碼方式或排除路徑使測試變綠。

## 歷史：Scope 檢查

產品變更只在 `dxf_import/dialog.py`、`preview.py` 及新的純 Presentation helper `preview_pan.py`。其餘為本 change 的 tests、benchmark tools、tasks 與階段報告。與 apply 前 DXF 副本比較，`dialog.py` 為 371 additions／9 deletions，`preview.py` 為 70 additions／4 deletions；其他既有 DXF Python 檔案逐檔 bytes 相同。原 full body 保留，prepared collector 只擴充準備範圍後依真實 viewport mask；未知／budget／mapping 失敗同 callback 回 M1。

工作樹原有大量其他差異，不能把整份 `git diff` 視為本次變更。沒有為本次工作改寫其他既有差異，也沒有將效能目標、overscan 或後續里程碑寫成已成立的長期 truth。
