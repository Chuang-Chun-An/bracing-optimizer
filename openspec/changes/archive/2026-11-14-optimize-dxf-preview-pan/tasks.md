# DXF 預覽拖曳實作清單

## 實作前閱讀

| 優先級／工作組 | Proposal | Design | Spec Requirement |
| --- | --- | --- | --- |
| P0 現在必讀：恢復工作 | [proposal](proposal.md)「快速摘要」「範圍與重新評估條件」 | [design](design.md) 「本次產品收尾決策」、D1～D7；本文件「目前進度與恢復順序」與第 5／9 組 | [spec](specs/dxf-review-preview-pan/spec.md)「拖入新區域不得缺圖」「圖面與命中須使用相同位置及顯示資格」「平移只改變可丟棄的顯示狀態」 |
| P1 實作前閱讀：第 1 組 | 量測依據、範圍 | D1、D2、D6 | 持續拖動之效能及最新位置 scenarios |
| P1 實作前閱讀：第 2 組 | 現況與目標、重新評估條件 | D3 的 M1、Architecture Alignment | 新區域不缺圖、顯示狀態隔離 |
| P1 實作前閱讀：第 3 組 | 主要流程、不變事項 | D1、D2、D4 | 持續拖動、放開收尾、圖面與命中一致 |
| P1 實作前閱讀：第 4 組 | 不變事項、Impact | D5 | 中斷安全失效、工具 scenario、顯示狀態隔離 |
| P1 實作前閱讀：第 5 組 | 量測依據、重新評估條件 | D6、風險、相容性與導入 | 全部 Requirements 及 scenarios |
| P1 實作前閱讀：第 6 組 | 現況與目標、量測依據 | D7「量測入口與直接時間線」「Tk、首步與 ready 的隔離順序」、D6 | 持續拖動的效能 scenario、顯示狀態隔離 |
| P1 實作前閱讀：第 7 組 | 跨界現況、範圍與重新評估條件 | D7「M2 規劃的技術骨架」、D3／D4／D5 | 新區域不缺圖、命中一致、中斷安全失效 |
| P1 實作前閱讀：第 8 組 | 不變事項、首步現況 | D7「已選定的局部修法：專用父容器管理游標」、D5／D6 | 第一幀成本、正常游標、中斷安全失效、顯示狀態隔離 |
| P1 實作前閱讀：第 9 組 | 跨界現況、不變事項 | D7「M2 culling／群組 audit」「已選定的 M2 實作」、D1～D6 | 新區域不缺圖、命中一致、完整 lifecycle、顯示狀態隔離 |
| P1 實作前閱讀：第 10 組 | 不變事項、剩餘低倍率成本 | D2、D6、D7「M2 後選定的排程局部修法」 | 持續更新之 latest／效能、單次收尾、中斷安全失效及資料隔離 |
| P2 Rejected 歷史：第 11 組 | 範圍與重新評估條件之已同意隔離原型 | D8 全節、D6 的分組量測與等價 | 圖面／命中一致、中斷安全失效、顯示狀態隔離；不改產品行為 |
| P2 Rejected 歷史：第 12 組 | 範圍與重新評估條件之黑圖根因續查 | D9 全節、續查報告的固定對照與限制 | 完整內容、圖面／命中一致、無巢狀 update／顯示隔離 |
| P2 前輪研究：第 13 組 | 正常已顯示畫布快取的研究範圍 | D10、[研究報告](displayed-cache-report.md)；需要追溯截圖否決時再讀 | 完整內容、固定資訊、命中一致、顯示隔離 |
| P2 Deferred：第 14 組 | 工具內 Tk C 元件的有限原型與產品邊界 | D11 全節、D4／D5／D6；建置先於像素，正確性先於量測 | 完整內容、固定資訊、命中一致、中斷、顯示隔離及分組效能 |
| P2 需要時再讀 | [performance-report](performance-report.md)各組 raw 與負面結果 | D3 的 M3 條件 | 既有角色／高程、錯誤來源選取及清單定位 specs，依新 spec 導航選讀 |

可先跳過 D8～D11、M3、Solver、辨識、Main 及匯出實作。正式產品基線及硬 gate 見 proposal／design「本次產品收尾決策」。

## 目前進度與恢復順序

2026-11-13 依使用者明確收尾決策：原清單 42/54；11.2／11.3 為 Rejected（未通過），14.1～14.5 為 Deferred（未執行），改以非 checkbox 記錄原編號及完整工作，不冒充完成、不列產品 apply 待辦。其餘清單起始為 42/47，剩餘 3.5、6.2、9.4、5.4、5.5。

2026-11-14 進度 **47/47 active checkboxes**：目前版本全部人工情境已接受，最新完整回歸通過 foreground 原 assertion，16 組前後觀測一致；舊失敗及未知原因保留 WARNING，不宣稱修復。3.5／9.4／5.5 完成，strict validation 與 implementation verification 見 verification-report 開頭。七項 Rejected／Deferred 研究仍未通過／未執行，不算完成產品，也不自動 archive。

**A 本次必要**：現行 correctness／三類非空 hits／filters／工具／release／lifecycle／Pause-Resume／destroy／session／正式資料／fallback／資源測試 → focused／boundary／final regression → 現行產品 benchmark 與 M2＋8ms 人工驗收 → 長期 docs／verification／strict validation。

**B Known limitations／Deferred**：33／50 ms／75% 未達、剩餘 Tk/native/event 成本、歷史 ready +24% 無法歸因、非 correctness 的首步／尾端波動；D11 technical feasibility 與 product adoption 未成立；M3 未觸發。都不要求本輪新增架構。

**C Rejected，不再執行**：D8 不可靠 image capture、D9 離屏 capture、D10 正常 Canvas capture，以及 performance-report 已否決候選。已完成的調查 checkbox 僅代表調查完成，不代表候選通過或產品採用。

不得降低任何 correctness assertion；若發現真正 correctness regression，停止收尾並報告。M2＋16ms 的既有人工回饋不可代替目前 8ms；9.4 負責本次完整人工 gate。未取得實際回覆時保持未完成。未達工程目標如實列限制，不自動 sync／archive。

## 1. M1 基準與最新位置排程

- [x] 1.1 依 D6 在產品修改前保存 dialog.py／preview.py／viewport helper hashes、Y1A hash、固定 bounds／filter／tool、環境與 baseline raw samples；於 tools/ 建立專用量測入口，分開首步、coverage 內持續段、recenter、密集跨界、大跳及 release。驗證可重現相同路徑、group 樣本數、full 次數及 native 呼叫，不拿原型值代替 production baseline。（spec：持續拖動之效能 scenario）
- [x] 1.2 在 preview.py／必要的 preview_pan.py 建 runtime-only gesture generation、最新待處理 screen position、已套用位置及唯一 pending 工作，沿用 CADViewInteractionController contract。新增 tests/test_dxf_preview_pan.py 的 fake-clock／scheduler 測試，驗證 burst latest wins、舊 generation no-op、沒有逐事件 callback 堆積或巢狀 update。（D1、D2；spec：持續拖動）
- [x] 1.3 與 RenderScheduler 協調 pan／guarded full／release／其他 dirty，full invalidation 優先於過期 pan，不吞 layer 或真實選取更新。測同輪合併、render 中再次 request、rebuild 前後新 motion／release、取消後晚到工作及無事件飢餓；不宣稱同步 full renderer 期間可處理 Tk motion。（D1、D2、D5；spec：最新位置、放開收尾、中斷安全失效）

## 2. M1 coverage 判定與 guarded rebuild

- [x] 2.1 在正常 redraw 與現有 culling 邊界建立最小 scene guard／coverage facts，涵蓋已準備內容及可能進出之來源、文字、member、必要 overlay；從已採用 result 線性處理，保留原 eligibility，不抽 prepared-render-input／subset API、不建 spatial index。測相同 scene 可重用、真正缺資料會拒絕、未知會 fallback，並確認 facts 準備不查深拷貝 snapshot／不改正式資料。（D3；spec：新區域不缺圖、顯示狀態隔離）
- [x] 2.2 在 pan 採用目標前實作保守 coverage 檢查，不將舊 view_bounds 當唯一安全範圍；測相交等號、原畫面外內容進入、舊內容退出的正常 culling、端點皆在外的長線、文字／線寬／箭頭可能伸入畫面、空場景與工具提示。每個 safe 判定須有同視野正常 redraw 比對，false positive／漏圖不可通過；記錄 fallback 原因供量測。（D3；spec：新區域不缺圖、命中一致）
- [x] 2.3 將 coverage 不足／未知導至同 scheduler 的 guarded FULL_SCENE：執行前讀最新已接收目標，在同一 Tk callback 完成重建才安裝新 coverage／hits，不先呈現缺圖畫面、不巢狀 update。測大跳不繪沿途、重建失敗不標 ready、不在每個 motion 無條件 fallback；同步重建返回後的新輸入繼續 coalesce。（D2、D3；spec：受控重畫、recenter 前後新輸入）
- [x] 2.4 Recenter 後只換重用 scene／上次套用 transform，不重設手勢 screen／bounds 起點；沿 full／invalidation／release／destroy 釋放舊 facts 與 mappings。測跨界後持續拖動不回跳、多次往返及連續手勢沒有 scene／native item 累積，不取消裁切畫全部來源。（D3；spec：大幅移動、資源及新 session 邊界）

## 3. M1 move、hits 與 release 正規化

- [x] 3.1 接入 dialog.py 的中鍵 press／motion／flush：guard 及 coverage 有效才 Canvas move 世界圖層，coordinate_axis 單獨小範圍重畫。測正常／反向／不同 scale／空畫面及固定資訊位置，確認本組 full 次數為零，不重建清單、面板或 workflow projection。（D1～D4；spec：持續拖動、命中一致）
- [x] 3.2 相同內容集合以同一 transform delta 更新 member／candidate／error-source hit geometry 及有效 stamp；coverage／資格有變才由 guarded full 重建，不僅改 stamp、不逐步掃完整來源。用三類非空 fixtures 測新位置可命中、舊位置不誤中、容差／歧義／候選與端點優先序及 hidden／focus；重用既有 viewport stale-hit 測試作回歸。（D4；spec：命中一致之全部 scenarios）
- [x] 3.3 Release position 成為最終 target，取消舊 pending，與已 pending guarded/full 真實更新合併一次 final FULL_SCENE，沿原 renderer 完成排序、visibility、hits、culling 及基準重設。測 release 早於 flush、重複 release、無位移、移動回原點、真實更新交錯及緊接新手勢，確保無回跳／丟失最後位置／多重收尾。（D1、D2；spec：放開後完成單次收尾）
- [x] 3.4 Pan 開始清除舊 hover tooltip、隔離 hover callbacks；尤其 selection_overlay 內固定 component_tooltip_bg／component_tooltip 不可跟世界內容 move。測候選／起終點編輯／waler adjustment／corner-brace repair 的 selection、草稿、提示及後續左鍵／Escape 不變，不建立 generic overlay framework 或一般 hover 優化。（D4；spec：工具 scenario、顯示狀態隔離）
- [x] 3.5 完成現行 M2＋8ms 首步／ready 證據驗收：保存直接時間線、press／cursor／hover／首次 motion／flush／Tk drain，確認 press 不建 scene/index；分列讀檔／辨識、cached Dialog 與各路徑 ready。原第三對 ready +24% 歷史原因未定位須明列 known limitation，不冒充已修復；現行數據與 9.4 人工接受結果共同判斷，不要求新架構。（D6、D7；spec：第一幀與跨界成本須納入驗收）

## 4. M1 場景變更與生命週期安全

- [x] 4.1 在 result／revision／來源 style／signature、座標系、filter、focus／selection、candidate／工具的現有更新入口使舊 coverage／工作失效；測每種真實更新與晚到 motion／full 交錯，採最新資料及原操作要求的 viewport，不做每 motion 全案 hash／序列化。（D5；spec：中斷安全失效）
- [x] 4.2 將滾輪、雙擊中鍵、Configure／Map、hide、canvas replacement 接入 cleanup；測新 scale／fit／尺寸不被舊 release 覆寫，不可顯示時不 restore／lift／focus，主動再開依最新 selection 重畫。（D2、D5；spec：縮放／resize／隱藏 scenarios、既有清單定位）
- [x] 4.3 處理畫布外 release、真正 Toplevel 失焦、Unmap／Destroy、Pause／Close；新增 fake-widget 安全測試及真實 Tk 整合測試。確認 Leave 不直接取消工具／有效手勢、沒有全域 binding／grab 副作用、不搶焦點，晚到 callback 不觸及已銷毀 widget。（D5；spec：全部 lifecycle scenarios）
- [x] 4.4 正常、跨界、中斷及新 session 測試比對正式 Review／Project 序列化、dirty、selection、草稿、清單及偏好不變；spy 確認無 recognition／Solver／額外面板刷新，Tk mutation 在主執行緒且無 root.update() 巢狀迴圈，停用 annotation 不建立圖元。（D4、D5；spec：平移只改變可丟棄的顯示狀態）

## 5. M1 回歸、量測與 evidence gate

- [x] 5.1 執行新 pan tests，及既有 test_dxf_input、test_cad_view_interaction、test_dxf_preview_visibility、test_dxf_preview_elevation_filter、test_dxf_preview_elevation_gui、test_dxf_review_items、test_dxf_review_layout、test_dxf_source_exclusion、test_dxf_design_zone_annotations；再跑 test_dxf_module_boundaries／test_presentation_module_boundaries。記錄 commands／通過或失敗原因，不刪測試或放寬 assertion。（全部 spec；final regression）
- [x] 5.2 保留已完成的 M1 三對 raw，對最後選定產品方案依 D6／D7 重做同輪交替比較：每版至少三輪各二十次 coverage 內 motion，另列一般 recenter／密集跨界／大跳各至少三次 raw、完整路徑重建頻率、原生 burst／release、三輪直接首步、ready 及峰值資源。於 performance-report.md 記錄工具／產品 hashes、原始資料及方法差異；完成連續真實中鍵拖動觀察／錄影，不能以目前已確認的顯示／zoom／fit 取代。未達目標明列，含三類非空 hits 與 filters／tools 正確性。（D6、D7；spec：效能及等價驗收）
- [x] 5.3 保留 tasks 6／7 及後續各階段 disposition；歷史 M1 未達標不改寫。2026-11-13 正式採用 M1＋cursor＋M2 每側 10%＋8ms，逐項揭露 sustained、首步／ready、跨界頻率／最大停頓及資源；33／50／75% 未達列 known limitation，不自行擴張 spatial／subset／C extension。最終 correctness／目前版本人工 gate 仍由 9.4／5.5 驗收。（D3、D6、D7；proposal 本次產品收尾決策）
- [x] 5.4 僅在實作驗證後，按實際成立的 Presentation facts ownership／DXF pan lifecycle 最小更新 docs/ARCHITECTURE.md／docs/WORKFLOW.md 對應段落；沒有 long-term truth 改變就明記免改，不改 Domain／Solver。驗證沒有把未達效能目標或未做的後續里程碑寫成已成立。（Architecture Alignment；spec：顯示狀態隔離）
- [x] 5.5 對照收斂後 proposal、全部適用 spec scenarios、D1～D7 已採用決策、tasks、performance／verification 完成 OpenSpec implementation verification；執行 openspec validate optimize-dxf-preview-pan --type change --strict --no-interactive，核對本輪 scoped diff。真正產品 correctness／人工 gate 未過保持未完成；工程數值未達列 known limitation，D8～D10 rejected、D11 deferred、M3 未觸發不算未實作產品。已知無關回歸失敗如實報告，不刪 test／skip／降 assertion；不自動 sync／archive。

## 6. Tk、首步及 ready 成本調查

- [x] 6.1 在 tools/benchmark_dxf_preview_pan.py 建最少 instrumentation 的主量測，保留獨立 profile／逐圖元等價模式。保存工具／產品 hashes、baseline／M1 來源、環境、input cadence、視窗顯示狀態；同批比較 instrumentation 負擔及原生 Button-2／直接 handler 的 target、full／pan 次數與實際圖元移動，記錄三對交替 raw，確認無產品語意變更。驗證方法調整時兩版重跑，舊 raw 不覆蓋、不混算。（D7 量測入口；spec：效能 scenario、命中一致）
- [x] 6.2 核對並更新現行三輪直接 press-to-first／motion-to-applied／ready／release 與分段原始紀錄，保留 instrumentation／環境／source hashes；不相加 medians、不把 Tk drain 稱為 display FPS。既有 flush／scheduler 診斷與主量測分開；無法回溯的歷史 ready +24% 及 native 歸因明列限制，本輪不再做深度研究。（D6、D7；spec：第一幀與跨界成本須納入驗收）
- [x] 6.3 在同可見場景／樣式／三類 hits／工具資格下，於工具隔離 pan 的 cursor／hover、原生重繪／事件及等待；沿 Python→Tcl 呼叫者取得可用的 native stack／CPU 證據。保留 scrolling／move-all／picking 的既有負面結果；對照至少三輪、與主量測分檔，核對逐步 native 圖元及 hits 等價。工具受限或無法歸因時寫明未解，不能把 update aggregate 稱為純 paint、將 ablation 直接導入產品或調 GC 政策。（D7 隔離順序；spec：顯示狀態隔離、命中一致）
- [x] 6.4 在 performance-report.md 更新 Tk／首步／ready 的證據決策表：量得階段、可解釋成本、候選收益及限制。對有穩定收益的局部修法，先在 design D7 寫定受影響函式、原生呼叫差異、正常提示／工具相容性、測試與 rollback，再於本清單加入可直接執行的產品實作任務。若仍無足夠修法，明記缺口；需影像快取／backend 或 scope 變更時提出具體取捨再修訂 planning。驗證沒有降低原 spec／D6 目標或把調查完成當流暢達標。（D7 階段出口；spec：效能 scenario、顯示狀態隔離）

## 7. M2 有限預載規劃（尚非產品實作）

- [x] 7.1 依 dxf_import/dialog.py 的正常 culling／顯示更新與 preview.py 的 scene 索引，audit source／text／member／candidate／selection／temporary／固定層，寫入 design D7 的 predicate→native items／hit records 對照。涵蓋同 handle 多幾何、issue／closing lines、沒有 culling 的層、來源 style／layer 更新及三類非空 hits；每類指定實際 viewport 資格、buffer hidden 狀態與未知時 fallback，證明不需重寫工程 eligibility 或通用 subset renderer。（D3、D4、D7 M2 骨架；spec：新區域不缺圖、命中一致）
- [x] 7.2 在 tools 的獨立隔離對照比較 M1／無 buffer 與至少兩個有限 screen-relative margin；測試前記錄候選值、native items／memory 上限及 recenter 門檻。沿原 renderer 做有限預備、實際 viewport 可見／hit 同步，逐步與同目標正常 full 比較種類／座標／樣式／tags／可見順序及三類 hits。三輪比較固定 recenter／dense／large／反向與 burst 路徑的 full 次數、最大停頓、sustained、ready／首步／release、peak items／working set，不取消裁切畫全部。保留所有候選 raw；若無候選兼顧正確性／成本，記錄否決原因，不把實驗模式當產品。（D6、D7；spec：大幅移動與資源、命中一致）
- [x] 7.3 以 6.4 及 7.1／7.2 結果，在既有 design／tasks 寫定 M2 的 margin／上限／recenter 判定、超限 fallback、唯一 prepared 集合 owner、正常 full／release／invalidation 的安裝及釋放邊界，並拆出下一階段產品實作與緊接的等價／lifecycle／回歸任務。驗證實際 viewport／transform 不放大、來源 style 不會誤顯 buffer、buffer-only 項目無命中、未知／大跳按最新目標 guarded full；無法證明時保留 M1 並具體記錄待決範圍。完成規劃不勾產品驗收；M3 仍各自依證據決定。（D3～D7；spec：新區域不缺圖、命中一致、中斷安全失效、顯示狀態隔離）

## 8. 專用父容器管理游標

- [x] 8.1 在 dialog.py 的 _create_preview_canvas 建立僅包住 Canvas 的無邊框游標容器，Canvas 繼承 cursor；新增局部設定入口，press／release／interrupt／guard 失效皆設定目前容器，替換時釋放舊容器。保持尺寸、事件、normal renderer、toolbar 游標及正式資料不變，沿 D5 銷毀安全處理。以三類非空 fixtures 的 pure／native pan tests 驗證 full 次數、每步等價及所有 lifecycle，不能省略正常提示。（D7 已選局部修法；spec：第一幀成本、命中一致、中斷安全失效）
- [x] 8.2 新增原生 Tk 回歸，確認 Canvas 繼承的父游標在 press 是 fleur、release／真正失焦／無位移結束恢復 crosshair，其他 toolbar 不繼承該容器；pan 不再對 Canvas configure cursor。涵蓋 resize／替換後容器唯一、舊容器釋放、late callbacks／hide／destroy；比對相同 viewport 圖元及三類 hits，正常提示／工具契約不變。（D5、D7；spec：中斷安全失效、顯示狀態隔離）
- [x] 8.3 以保存的 M1 修法前副本與新流程三對交替跑相同量測工具，分列 press、直接首步、release、sustained／ready、full 次數及 raw／hashes；另做 focused regression。確認產品首步確有改善，不能把 Frame isolated probe 或不同時段數字當產品效益；仍未解的 sustained／ready 明列，不藉此勾選整體 3.5／5.2／5.3／5.5。（D6、D7；spec：效能及等價驗收）

## 9. M2 產品實作與驗證

- [x] 9.1 在 preview_pan.py 實作純 PreparedPanScene 的逐 culling 群組、required-fact coverage、normal state／applied state、member hits 基準與 budget；preview.py 以最小 prepared collector hook 在 native create 前檢查 5000 上限並記錄 group。測同 handle 不同群、必要／未準備內容、等號／長線／空場景、duplicate mapping 拒絕及 item／ratio budget；正常 renderer 無 collector 時契約不變。（D7 已選 M2；spec：新區域不缺圖、資源、命中一致）
- [x] 9.2 在 dialog.py 正常 full 準備每側 10%，完成 mask／hit／ratio 檢查才計完成及安裝；失敗／超限同 callback 回 M1，清除 partial scene，release 仍只有一次成功 final full。pan 只改變動群的 state，從 prepared 基準同步 member hits，非空 error 集合按原資格更新；直接 visibility 不誤顯 buffer，局部 source／member 重畫安全失效，lifecycle 釋放唯一 scene。以 focused fixtures 對照正常 renderer、queued dirty／burst／large jump／interruption 驗證，不改 selection／工具或正式資料。（D1～D7；spec：全部行為）
- [x] 9.3 新增 M2 pure／native 回歸：三類非空 hits、同 handle 幾何與文字獨立裁切、角色／高程／focus、candidate／pending／repair overlays、首步無準備、資源／錯誤 fallback、往返不累積、direct visibility／style 更新與 hidden／replacement／destroy。M1 測試明確使用 margin=0，保留原 assertion；M2 每步以未啟用 preparation 的正常 full body 為參考，不讓兩份 M2 相互驗證。執行 nearest tests 及 module boundaries。（D3～D7；spec：全部 scenarios）
- [x] 9.4 對目前正式 M2＋8ms 完成必要 focused／boundary／final regression、同版本 hashes／三輪五路徑 benchmark、正常 full 獨立等價與原生 burst。人工實際操作須涵蓋全圖持續、放大、prepared crossing、快速反向、大跳、release、立即第二次拖曳、角色／高程篩選、selection、至少一工具；記錄是否改善、持續／release 停頓是否可接受、無漏圖／回跳／hit 錯位／操作破壞。人工與合成事件分開，先前 16ms 回饋不充當 8ms。數值未達如實列限制。（D1～D7；全部 correctness 及人工收尾 scenario）

## 10. M2 後正數 timer 局部修法

- [x] 10.1 以獨立 Canvas 三輪分類控制及兩批相反順序的 16／8／1 ms scheduler 對照定位剩餘成本；每組 21 步、含原生事件及 1 秒 continuous producer。保存 raw／工具 hashes、正式資料／source scene 不變與所有離群結果；將選定 8 ms、限制及 rollback 寫入 D7。分類省略／實線控制不能作為產品替代，合成事件時間戳工具錯誤修正後重跑，不採不完整資料。（D6、D7；spec：效能驗收及顯示狀態隔離）
- [x] 10.2 只將 RenderScheduler.PAN_INTERVAL_MS 改 8，更新原具體 timer assertion，不改 renderer、dirty priority 或取消／generation。跑現有 pan／native／prepared／正式副作用、scheduler consumers 及 boundary；保留全部 assertions，確認單一 pending、最新目標、release／lifecycle／非 PAN 工作不退步。（D2、D5、D7；spec：持續更新、單次收尾及中斷安全失效）
- [x] 10.3 保存 M2+16ms 副本後與產品 M2+8ms 三對交替量測五條路徑、直接首步／ready／release、full 次數及資源；產品正常 full 獨立比對與 positive-timer continuous idle 對照分檔。報告全部波動、人工回饋所對應的版本及未達目標；無穩定收益或安全失敗即回復 16，不用本任務替代 3.5／5.3～5.5／6.2／9.4 的完整結案 gate。（D6、D7；spec：效能、等價及資源）

## 11. 影像快取隔離可行性原型

- [x] 11.1 僅在 tools／tmp 建自有 Tk Canvas capture gate：已知圖案、中文／旋轉字、虛線與順序，測 PrintWindow／現有 Pillow window 路徑，正常、被自建視窗覆蓋、hidden／offscreen 的完整最新像素與 HWND 歸屬。保存失敗／空白／尺寸／資源證據，不使用桌面裁圖／其他應用；先判斷有無合格方法。（D8.1；spec：完整內容、顯示隔離）
- **11.2 — Rejected／未通過或未進入後續 gate**：僅在 11.1 有合格方法後建有限世界 image 原型：每側 10%、同可見 native 子序列及既有 culling flags，固定資訊分開；整數／分數位移、方向反轉、三類非空 hits／高程／角色／工具逐步對正常 full 像素及資格。不能證明、mask 改變／大跳／失效即回現有 M2，記錄 fallback 原因；不改產品 renderer／viewport／工程資格。（D8.2～3；spec：圖面與命中一致、完整內容）
- **11.3 — Rejected／未通過或未進入後續 gate**：僅在 capture／pixel／hits／fallback 過後做至少三輪固定路徑效能及資源：正常準備／capture／upload、直接首步／持續／跨區／release 分列，press 不建圖、最多兩張持有 surface／額外 32 MiB；連續手勢及 hide／destroy／新 session 後釋放，保留全部 raw／SHA／負面結果。不能以不等價圖面或隱藏 capture 成本宣稱流暢。（D8.4、D6；spec：效能及資源）
- [x] 11.4 記錄每個 gate 的通過／失敗／未測及具體可行性 disposition；失敗可否決原型，11.2／11.3 未進入時保持未勾選並註明 gate。規格目標與原剩餘缺口不降低；產品是否採用及具體實作任務另決，不自動合併原型、改 backend 或歸檔。（D8.5；spec：全部原 contract）

第 11 組出口：基礎已知圖案曾有條件通過，才進入原型；早期原型完成等價／三對效能／局部資源測試。後續修訂在完整工具矩陣仍出現黑圖，最後工具 SHA 與失敗 raw 一致，否決目前方案。11.2 不通過；11.3 的初版數字不能代替最後版本驗收，且全部 surface 計數尚未完整證明，最後版本未進入三對量測／完整資源 gate。詳見 [原型報告](image-cache-prototype-report.md)；速度入口會拒絕未通過同 SHA 品質 gate 的版本。後續若重開此方向，先提出可靠取圖及安裝前安全拒絕的具體方案，不重跑既有時序直到偶然通過。

## 12. 黑圖根因調查（已同意，非產品採用）

- [x] 12.1 保存目前失敗工具／產品 SHA，建立自有 Canvas 的固定內容標記、生命週期與取圖追蹤；縮小已知黑圖的建立／重建／銷毀案例。包含合法空場景、fresh offscreen／hidden／自有遮擋對照，不抓桌面或其他應用；不改既有失敗 raw。（D9.1；spec：完整內容、顯示隔離）
- [x] 12.2 同一次 PrintWindow／同 DIB 對照讀取前後 GdiFlush，區分目的 bitmap 同步與來源未完成；必要時再獨立對照來源 GDI／有文件支持的完成機制。固定次數／交替順序／獨立程序，保留 bytes SHA、已知標記、API 結果、事件及失敗圖；不以任意 sleep 或只挑成功輪歸因。（D9.2～3；spec：完整內容、無巢狀 update）
- [x] 12.3 記錄可證實根因、反證、未知、空白／舊圖／部分圖的安裝前拒絕能力與無可見預備視窗的限制；用原失敗 fixture 的獨立正常 full 作回歸，核對產品未改。分開判定工具缺陷／來源完成／一般完整性／離屏能力；結論可為仍否決，不自動完成 11.2／11.3、不啟動效能比較／產品採用。（D9.4；spec：全部原 contract）

第 12 組出口：1,440 次主要對照的讀取同步前後均相同；離屏更新 240 次全部是舊 frame，冷離屏／hidden 同樣不可靠。正式 baseline 在 role-hidden／large-release 重現黑圖，直接在 upload／銷毀前取得全黑 DIB，排除僅是 PhotoImage 或目的讀取同步的解釋；暖機來源 fence 的當次矩陣通過不能恢復一般離屏資格。具體內部 native paint／compositor 時序尚未完全拆開，已明記未知。維持否決目前路徑，後續候選需先具體規劃，不以重跑時序或改 backend 自動接續。

## 13. 正常已顯示畫布快取研究（已同意，工具隔離）

- [x] 13.1 核對正常 Canvas 的世界／固定／hover 層、M2 culling 與 raster coverage 的差異；寫定不烘入固定資訊、整數位移／邊界／flags／guard／生命週期拒絕條件與否決出口。保留產品與原失敗工具 SHA，不建立離屏複製視窗、不改產品或工程資格。（D10.1～2；spec：固定資訊、完整內容、顯示隔離）
- [x] 13.2 建立正常已顯示自有 Canvas 的獨立已知像素對照：正常更新、自有遮擋、空場景、固定面板遮住世界內容、暫隱與 finally 還原；固定次數及交替獨立程序保存全部結果。只用同步後 DIB，不用標記／穩定 hash 宣稱一般完整性；保留 source 是否必須額外 paint 的證據。（D10.1、3；spec：完整內容、固定資訊、無巢狀 update）
- [x] 13.3 以 Y1A 全圖／放大與非空 member／candidate／error-source hits、角色／高程／工具案例，核對實際擷取邊界及拒絕原因；暫隱正常層及注入例外後，native state／順序／hits／正式資料還原。只作分層與 coverage 診斷，不安裝未證可靠影像或量 pan 效能。（D10.2、4；spec：命中一致、完整內容、顯示隔離）
- [x] 13.4 記錄正常來源可靠性、一般安裝前證明、無干擾分層、coverage 可用範圍的分別判定，核對產品未改；不足可否決，通過也僅允許另規劃後續原型。不得自動恢復 11.2／11.3、產品採用或歸檔。（D10.4；spec：全部原 contract）

第 13 組出口：正常來源三程序 960 次比較完成，720 次有 Tk 排空；來源 GDI＋DWM 後 world 仍有 35/120 舊固定框，不能建立一般可靠取圖資格。完整 composite 不足以還原被固定框遮住的世界；Y1A 放大 4／8 倍各有 53／26 個 world bbox 超出可擷取範圍。13 組 fixture 及 Y1A 的 native state／hits／例外還原、正式資料與產品 SHA 核對完成，這不是 image-pan 像素／效能／完整資源驗收。否決目前正常來源方案，不自動恢復 11.2／11.3；詳細 raw／限制見 [研究報告](displayed-cache-report.md)。

## 14. Deferred research：Tk C 原型（非本次 completion gate）

- **14.1 — Deferred／未執行；非本次 completion gate**：僅在 tools／tmp 盤點並記錄實際 Python／Tk DLL／headers／SDK／compiler 版本與 SHA，審查註冊圖元、繪圖目標辨識、座標換算、像素複製與 photo 上傳的公開／stubs／平台／私有介面及所有權；保存可重現建置／載入命令與缺失。匯出符號不當相容性證書；不得讀寫 Tk 私有結構、patch DLL 或用 ctypes 拼裝私有回呼，不修改全機環境、產品依賴與打包。無可維護路徑即記錄否決，不開始相依原型。（D11 介面與建置；spec：顯示隔離、中斷安全）
- **14.2 — Deferred／未執行；非本次 completion gate**：僅在 14.1 可用後，以自有 Canvas 與小型 C 觀察圖元驗證當次 bitmap：獨立已知完整像素、固定層遮擋、空白、中文／旋轉字／虛線、快速更新與自有遮擋；固定至少三個獨立程序、各條件 20 次並交替順序保留全部結果。拒絕 window／未知目標、局部 redraw、不完整背景／子序列、壞尺寸／stride／色序／alpha、過期 generation 與注入複製失敗；回呼只複製 owned 資料，返回後才驗證與上傳，不保存 borrowed drawable、不在繪製中改 scene／巢狀 update。驗證非命中／不改 fit／順序、destroy／失敗釋放及無可見中間畫面；此 gate 不過不做 image pan。（D11 完整畫面與所有權；spec：固定資訊、完整內容、中斷、顯示隔離）
- **14.3 — Deferred／未執行；非本次 completion gate**：僅在 14.2 通過後，在 tools harness 接同版本 C 元件與既有正常 renderer，對 Y1A 全圖／放大及三類非空 hits、角色／高程／focus、candidate／pending／waler／corner 工具做逐步正常 full 像素與資格對照；參考讀取需可信，不沿用不可靠 PrintWindow 或兩份候選互比。只在完整 raster、guard／scale／尺寸／culling 不變且整數位移時搬圖；0.5px、缺畫布外像素、跨界／大跳／失效退原 M2，M2 coverage 仍有效時不得因 image 拒絕而強制 full。測反向／burst／release、中斷／替換／新 session、載入／配置失敗、正式資料與 draft／dirty、正常及例外還原；執行最近 pan／prepared／invariants／visibility 與相關 boundary 回歸，記錄既有失敗，不改產品程式或降低 assertions。（D11 分層、影像 coverage 與等價，D1～D5；spec：全部正確性 scenarios）
- **14.4 — Deferred／未執行；非本次 completion gate**：僅在 14.1～14.3 完整通過後，與未改 M2＋8ms 至少三對交替測五條固定路徑，分列正常準備、重畫等待、copy／photo upload／安裝、press-to-first／持續／跨區頻率與最大停頓／release；全部退 M2 的路徑仍保留，不在 press 準備。驗最多兩張持有 cache surface、額外 working set 32 MiB，另列 Tk drawable／C 中間 bitmap／轉色與上傳暫存的同時峰值、bytes／GDI／USER；超限退 M2，連續手勢／hide／destroy／新 session／失敗後驗釋放。tmp 獨立最小打包／載入 smoke，保存 source／DLL SHA、依賴、載入失敗回退與版本維護成本；不改 SupportSolver.spec／正式成品，不把 callback 頻率當 FPS。（D11 效能、資源與可交付成本，D6；spec：第一幀與跨界成本、資源及顯示隔離）
- **14.5 — Deferred／未執行；非本次 completion gate**：分別記錄建置／介面、完整來源、分層、像素／hits／fallback／生命週期、效能／資源／打包的通過／失敗／未測及否決或下一步評估資格；核對產品／spec／原失敗工具 SHA、原始資料與版本連結，不覆寫既有失敗。前置失敗可完成本結論，但未通過的 14.1～14.4 保持未勾選；不自動完成 11.2／11.3、產品採用、長期架構更新或歸檔。完成後回報原效能目標及原剩餘缺口，依證據另定後續範圍。（D11 階段出口；spec：全部原 contract）

## 尚未觸發的 M3（既有 gate）

| 里程碑 | 進入證據 | 具體化時應包含的工作及驗證 |
| --- | --- | --- |
| M3：spatial query | M2 中線性候選查詢已是主要可量測成本 | 才評估 index 結構、建立／更新／失效、長線與記憶體，與線性 baseline 比較；不連帶啟動增量繪製 |
| M3：incremental rendering | M2 的 native create/delete＋Tk recenter 仍頻繁主導 UX，bounded region 策略已不足 | 才規劃 source／text／member／candidate／overlay subset execution、identity add/remove、reverse-index cleanup、長線／文字／箭頭範圍及 z-order；逐步等價／資源／效能測試，不重寫工程 eligibility |

M3 未觸發、非本次 completion gate；不得因數值未達自動啟動。本次只完成 3.5／6.2／9.4／5.4／5.5 的正式產品收尾，不新增研究任務。
