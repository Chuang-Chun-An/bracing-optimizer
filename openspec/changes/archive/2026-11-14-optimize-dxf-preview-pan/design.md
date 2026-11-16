# DXF 預覽拖曳設計

## 閱讀導航

- **P0 現在必讀**：「本次產品收尾決策」「方案摘要」；D8～D11 歷史研究可先跳過。
- **P2 Deferred 研究，需要時再讀**：D11 全節與 [tasks](tasks.md) 第 14 組；D6 分組量測、D4／D5 命中與生命週期，以及 [spec](specs/dxf-review-preview-pan/spec.md) 的完整內容、命中一致、顯示隔離 Requirements。
- **P1 實作前閱讀**：D1～D5 的既有正確性與生命週期 contract、D6「分組效能及等價驗收」、Architecture Alignment；[規格](specs/dxf-review-preview-pan/spec.md)全部 Requirements 與 [tasks](tasks.md)「目前進度與恢復順序」、第 6～7 組。
- **P2 需要時再讀**：D3 的 M3 條件、相容性段落及 [performance-report.md](performance-report.md)原始證據。辨識、Solver 及 Main 渲染細節可先跳過。

## 本次產品收尾決策（2026-11-13）

正式交付基線為 M1 reusable scene、latest-position coalescing、guarded rebuild、release 合併一次 final FULL_SCENE、viewport／Canvas／hits 同步、lifecycle／generation 保護、專用父容器游標、M2 每側 10% prepared margin、原生圖元 budget／adoption guard／fallback，以及 PAN_INTERVAL_MS = 8。DesignZone preview annotations 保持停用。

本次完成的硬 gate 是顯示／命中／filters／工具／正式資料隔離正確性、生命週期、資源釋放、必要回歸與 boundary、目前 M2＋8ms 的人工拖曳驗收及 OpenSpec implementation verification。任何真實 correctness regression 都阻擋收尾。

33 ms median／50 ms p95／同輪原始 baseline median 改善至少 75% 保留為未達的 initial engineering target，不改寫既有數據，也不作為必須新增架構的產品 Blocking。首步／ready／跨界／release 的全部數據及歷史 ready +24% 無法回溯的原因保留為已知限制；不得隱藏新發現的 correctness 或不可接受 UX 問題。

D8／D9／D10 為 Rejected，不再執行；D11 為 Deferred research／non-blocking follow-up，technical feasibility 與 product adoption 均未成立，不建置 C extension、不改產品依賴或打包。M3 未觸發。下文研究規劃、當時缺口及否決記錄保留作歷史，不能解讀為本輪工作指令。收尾後才另開全面 DXF Preview review；本輪不擴張 wheel／resize／selection／hover 等優化，也不自動 sync／archive。

## 方案摘要

M1：正常重畫安裝 scene 與 coverage facts → motion 只留下最新位置 → guard／coverage 有效時 move 現有 items 並同步 hits；不足時受控完整重畫 → release 使舊工作失效並合併一次最終 FULL_SCENE → 量測是否需要 M2／M3。

M1、專用父容器游標、M2 每側 10% 有限預備及正數 8ms PAN timer 已接上。M2+16ms 的人工回饋為拖動改善、無漏圖或回跳；11 月 11 日 8ms 三對產品 sustained 約 65～67 ms，比當時同批 16ms 的約 75ms 再降 11～14%，仍未達目標，舊 ready 原因及部分首步／尾端未解。D8 隔離原型及使用者同意的 D9 黑圖續查已完成，目前離屏候選維持不採用，正式產品仍維持原 renderer 與 spec，未授權直接採用。

D10 的正常來源截圖方案亦已否決。D11 保留先前規劃、目前 deferred：工具內的 Tk C 擴充：正常 Tk 畫世界內容 → 在繪圖回呼保存完整世界像素 → Tk 繼續畫固定資訊 → 回呼返回後驗證版本與範圍，才準備影像；不合格沿 M2。這是待驗方案，不是已存在的完成通知或已證實的加速。

「Scene guard」確認資料／篩選／工具條件未變；「coverage facts」是判斷新視野所需圖形及 hits 是否已完整準備的可丟棄事實，不是完整 render commands 或空間索引。「Recenter」指 coverage 不足時按最新目標重畫並建立新的重用基準。「Overscan」是 M2 才考慮的有限畫面外預載；M3 的 subset rendering 指只建立／刪除指定 identities，均非 M1 前置工作。

11 月 13 日同版最新三程序 sustained median 305.515／256.816／231.900 ms，原因未知；不得把舊 65～67 ms 當最新成績。現行正常 renderer 等價已通過，2026-11-14 使用者已確認全部人工 UX 情境可接受；最新完整回歸通過 foreground 原 assertions，歷史失敗根因未知並保留 WARNING，47/47 active tasks 完成；詳見 performance／verification report 開頭。

## 決策對照

| Decision | 選擇與原因 | 拒絕的替代方案 | 對應行為及工作 |
| --- | --- | --- | --- |
| D1 | 保留世界圖層；release／coverage 不足／真實變更才 full | 每 motion full、放開前完全不更新 | spec「持續拖動須更新最新視野」「放開後完成單次收尾」；tasks 1、3 |
| D2 | 單一待執行工作，採最新已派送位置及 generation | 每事件排一份、巢狀 `update()` | spec「持續拖動須更新最新視野」「放開後完成單次收尾」；tasks 1、3 |
| D3 | M1 簡單 coverage 判定＋guarded rebuild，量測後才進階 | 猜 coverage、漏圖；第一版先建完整 spatial／subset renderer | spec「拖入新區域不得缺圖」；tasks 2、5.3 |
| D4 | 集合不變時位移更新 hits；固定小圖層獨立更新 | 只改 stamp、每步全來源掃描、generic overlay framework | spec「圖面與命中須使用相同位置及顯示資格」；tasks 3、4 |
| D5 | 真正場景變更終止舊手勢；隱藏時延後顯示 | 跨版本用快取、全域 grab、背景強制恢復視窗 | spec「場景變更及中斷須使舊拖曳安全失效」「平移只改變可丟棄的顯示狀態」；tasks 4 |
| D6 | 同 session 交替，首步／持續／recenter／密集跨界／大跳／release 分組 | 混合 p95 迫使增量 patch、把 Tk flush 當 FPS | spec 效能驗收 scenario；tasks 1.1、5 |
| D7 | 先拆清無 full 時的 Tk 成本，再選局部修法；跨界另規劃有限 prepared region | 只憑 M1 程式完成結案、直接採用 scrolling／disabled 探針、只做 M2 或 spatial 預期解決 sustained | spec「第一幀與跨界成本須納入驗收」「新區域不缺圖」「命中一致」「顯示狀態隔離」；tasks 6、7 及剩餘驗收 |
| D11（Deferred，非完成前置） | 工具 C 擴充研究 Tk 繪製中的世界像素；完整性／建置／品質先於效能 | 再試 PrintWindow 時序、擦除已烘入的固定框、直接替換 renderer、碰私有結構以求通過 | spec「拖入新區域不得缺圖」「圖面與命中須使用相同位置及顯示資格」「平移只改變可丟棄的顯示狀態」及 D6；tasks 14 |

## 現況與限制（Context）

動機見 [proposal](proposal.md#why)。apply 前 `_drag_canvas_pan()` 每次要求 `RenderDirty.FULL_SCENE`，即使合併仍會重建全場景；release 僅結束 controller。M1 已改成單一 scheduler 的 PAN 工作，guard／coverage 成立時移動現有圖元，三類 hits 同步，coverage 不足及 release 才正常 full。`preview_pan.py` 保存 runtime gesture／culling facts，正常 full 成功後才安裝；coverage 依 aspect-fit 後實際 viewport 檢查。

`PreviewRenderer`／`PreviewScene` 已有 layer tags 與 source handle／component／candidate 索引，可重用。來源、文字與工程線存在 viewport culling；不能把目前 items 視為整份 DXF。`coordinate_axis` 混合世界原點軸與固定角落資訊，不能無差別 `move('all')`。member／candidate／error source 命中集合保存螢幕座標；error index stamp 同時含 transform 與 render generation。共用 `CADViewInteractionController` 也供 Main 使用，本次不改其按鍵及座標運算 contract。

已讀 `docs/ARCHITECTURE.md` 的 3.1、3.6，及 Workflow 的 state ownership／OpenSpec 規則。分區標註目前停用，本次保持 dormant renderer，不改其既有決定。

唯讀審查確認：現有 source／text helpers 可接子集合，且已有 source-handle style 局部重畫，但沒有跨 source、member、candidate、overlay 的通用 subset rendering。member 繪製會清空 hit lines，candidate 重建會刪整層；若實作完整的增量 add/remove，會引入第二種 renderer execution mode。Y1A 來源／文字 bbox 線性候選查詢約 0.17～0.18 ms，沒有第一版必須建 spatial index 的證據；細節及限制見 proposal「量測依據」。

歷史 M1 階段的完整性證據及缺口見 [performance-report](performance-report.md)、[verification-report](verification-report.md)。三輪 sustained median 約 211～213 ms，而 pan flush median 21.580 ms；不能用相減的 medians 作精確分解，但足以要求另查 Tk 剩餘工作。跨界 full=24/27，第三對 cached ready 約 +24%，皆尚待處理。早期原型 selector 沒有搬動圖元，11.5～14.4 ms 不再作為正式拖動證據；產品已使用原生測試驗證的 `!coordinate_axis`。

## 目標與技術邊界（Goals / Non-Goals）

M1 將 coverage 充足時的平移變成既有圖元及 hits 的位移，並完成 guarded rebuild、可重入收尾及生命週期安全。沿用現有顯示資格與正常重畫結果；只加必要的 Presentation facts／state。不預先抽 subset renderer、建立 grid、增量 add/remove，也不更換繪圖技術或引入背景 Tk／第三方索引依賴。

## 技術決策（Decisions）

### D1 把平移從完整重畫分開

在 DXF 預覽的排程邊界增加專用 pan 更新工作，保留既有 dirty flags 的語意。優先讓 `RenderScheduler` 協調 pan 與 full/layer updates，避免兩個獨立 callback 同時改同一 Canvas；若 pan 狀態 helper 自有 token，則僅作同一 scheduler 的喚醒入口，必須先由 full invalidation 取消，不能自行繪圖。

場景準備完成、尺寸有效、guard 相同且 coverage 充足時，pan flush 不跑 `_rebuild_preview_scene()`，不重讀 workflow snapshot、不做辨識／工程投影、不重建面板或候選清單。以 Canvas layer/tag expression 移動可平移圖層，固定資訊依 D4 更新。coverage 不足或未知時走 D3；按下本身不做完整 scene／index 準備。

有位移的有效手勢 release 後，透過原 scheduler 合併一次最終 `FULL_SCENE`；與 pending recenter／真實場景更新共用最新 target，不增加重複收尾。正常重畫負責最終 z-order、exact visibility、完整 hits、浮點基準、item identity cleanup 及 culling。fast path 仍須保持當下可見內容、順序及 hits 正確，不能延到 release 修復錯畫。無有效位移不額外 full；曾移動後回起點仍允許一次收尾。

不採用延遲全部更新直到放開的純 debounce，因為使用者需要看到連續移動；也不在本 change 優化完整重畫的一般來源可見性或面板工作。

### D2 只保留一份最新位置

手勢狀態含 generation、起始 screen／bounds、最後收到的位置、最後套用的位置、是否發生有效位移及唯一 pending 工作。`CADViewInteractionController` 仍從按下時的起點算目標 bounds，避免逐事件積分漂移；`CADViewport` 保留目前已套用 bounds。最新但尚未顯示的位置只是待處理輸入，不是另一份 viewport truth。

更新節奏以具名常數設定，初始為 16 ms，M2 後依 D7 六輪正數 timer 對照選 8 ms。不能靠 `after_idle` 在持續事件流下永遠飢餓。可以丟棄中間位置，不能丟最後位置或累積每事件一個 callback。callback 執行前核對 generation、scene guard 及 widget 存活；所有 Canvas mutation 在 Tk 主執行緒完成，不使用巢狀 `root.update()`。

Release handler 以 release screen position 計算唯一的最終 target，使舊 pan token 失效並排正常重畫；尚未完成的目標仍是待處理輸入，不先當成已顯示的 CADViewport。由有效 full callback 採用 target、完成畫面與 hits，再更新已套用基準。無有效座標的中斷採最後已知有效目標；重複結束 no-op。雙擊中鍵先中止舊工作，再沿原 `_zoom_extents()` 更新，舊 release bounds 不得覆寫 fit。

目前 full renderer 同步跑在 Tk 主執行緒，執行期間不能接收新的 Tk motion。最新位置指最新已派送輸入，不能宣稱重建期間仍在處理事件。callback 返回後由原事件迴圈接收新 motion／release，合併最新 target 再更新，不逐一重播舊位置；generation 與 release 狀態阻止晚到工作回寫。測試須包含 rebuild 前後的 burst 及 release，不以巢狀 update 假造同時處理。

### D3 M1 coverage 與受控重畫

#### M1：既有 scene 重用，不足時完整重畫

M1 先用線性檢查判斷是否能安全搬動現有 scene；不先做 spatial index、prepared render commands、subset rendering 或 native item 集合差 patch。既有 PreviewScene 沒有 coverage 證明，不能僅憑 items 存在或舊 view_bounds 就認為可移動。等尺寸 viewport 平移後會超出舊矩形；「新視野仍在舊矩形內」也不能成為唯一快速路徑判定，否則幾乎每步 fallback。

正常 full redraw 完成時，記錄最小 culling／coverage facts：目前 scene guard、已準備內容的對應，以及可能在目標視野進出之來源幾何、文字、構件與必要工具提示的範圍／正常 culling 結果。從現有 renderer 的 culling 邊界收集，或由已採用 result 線性建立簡單範圍；不重新查 workflow snapshot、不保存第二份 model、不建立另一套 eligibility。小型 view identity 只供比對已準備內容，不代表新增 selected-identity 繪製 API。

每次 pan flush 在改動可見畫面之前，檢查目標視野需顯示的內容、樣式及命中集合是否可由已準備 scene 正確產生。集合、資格與 scale 不變才走 move；新目標需要未建立內容、既有內容按正常裁切應退出而可能留下錯畫，或 facts 不能證明安全時，走 guarded full rebuild。保守查詢允許 false negative（多一次必要性尚待量測的重畫），不能 false positive（誤判充足而缺圖／錯畫）。要記錄 fallback 原因，不能把所有情況永久當成未知。

範圍檢查沿用正常 renderer 的語意，包含相交等號及端點都在外但穿越畫面的長線；文字 anchor 與實際伸入的 glyph、線寬、箭頭等，若影響安全判定需保守涵蓋，不足以判定則 rebuild。M1 不需要 grid 的 long-line global candidate，也不順便修正現有正常 culling。現有 filters、focus／candidate／tool eligibility 均不放寬。

Guarded rebuild 與 release/full 共用 scheduler。執行前讀最新已接收 target，核對 generation／guard／widget；以目標 bounds 在同一 Tk callback 完成正常 full renderer，成功後安裝新的 coverage／hits。不要先 move 出缺圖畫面、交還事件迴圈後才補圖；不呼叫巢狀 update，維持上一個完整已呈現畫面至新 scene 可採用。只有完整重建成功才標示 scene ready；失敗不得安裝有效 coverage／hit stamp 或將 incomplete scene 宣稱為完成，沿既有錯誤處理保護正式資料。此設計不加入雙 Canvas／背景 renderer。

Recenter 本身不結束中鍵手勢；controller 的原始 screen／bounds 仍是目標計算基準，只有「上次套用 transform／可重用 scene」換新，避免下一次 motion 回跳。真正場景變更則依 D5 結束舊手勢。單次大跳直接在最新目標重建，不依序建立沿途區域。

M1 的 scene／coverage 只保存當前版本，full rebuild 替換舊集合、release 正規化，invalidation／destroy 清空引用。常駐 native 集合不隨路徑及手勢次數累積；不能以取消所有裁切、建立任意大型 DXF 的全部 native items 換取重用。圖元數仍取決於實際資料密度，不保證固定 bytes 上限。

#### M2／M3 進階條件

| 里程碑 | 量測觸發條件 | 技術範圍及不提前做的工作 |
| --- | --- | --- |
| M1 | 現有主要成本是每次更新的 full rebuild | 完成 coverage guard、move／hits、final full、lifecycle 與 D6；可獨立實作及驗證 |
| M2 | 原有 24/27 跨界 full 支持規劃；現已完成有限候選比較、產品核心、副作用測試及人工拖動回饋，整體數值效能仍未達標 | 依 D7／tasks 7 比較參數成本後採每側 10%，具體實作見 tasks 9。保持線性 prepared facts，不做 identity add/remove、subset renderer 或 grid |
| M3 查詢 | M2 下候選查詢本身已成主要可量測成本，且線性掃描不足 | 才比較 bbox／grid index 的建立、更新、記憶體與查詢收益；不因啟用索引就連帶要求增量 renderer |
| M3 繪製 | M2 的 recenter native create/delete＋Tk 工作仍頻繁主導 UX，且限制 buffer 仍不足 | 才評估 subset rendering、identity diff、增量 add/remove、reverse-index cleanup 及穩定 z-order；它們屬實質 renderer execution mode，必須另具體化測試／tasks |

M2 的 prepared bounds 必須與 CADViewport 的實際 bounds／margin 分開，不可放大 viewport 來假造 overscan。已建立但按目前正常 viewport predicate 不該顯示／命中的項目，需以最小顯示／命中同步處理；這可以是線性狀態更新，不要求增量建立／刪除。預載大小及 recenter 門檻留待 M1 證據決定，不能現在固定九倍面積或任意距離。

M1 的目前 disposition 是「有改善，尚未通過流暢目標」，不得結案。下一階段的調查與 M2 規劃已具體化為 D7／tasks 6～7；它們不是已完成的產品修正。tasks 5.3 在新證據及選定方案回填後再審查；M3 尚未觸發，不能因規劃 M2 就自動加入 spatial／subset。全部行為與整段 UX 仍是結案 gate。

### D4 畫面與命中同時採用

`CADViewport` 是唯一已套用的 bounds／scale truth。`preview_transform`、圖元及命中皆為其派生資料。Canvas move 使用目標與上次已套用 transform 的差，標準化重畫後重設基準；用大量正反移動驗證沒有可見漂移。

平移開始清除舊 hover／tooltip，避免一般 `<Motion>` 及 hover dirty callbacks 把舊畫面狀態插進 pan flush；保留 selection 與工具草稿。平移時不執行逐步 hover／面板刷新；結束後若需恢復指標提示，依最新畫面重新判斷。這只處理 pan 事件衝突，不擴張成一般 hover 優化。

目前 member／error hits 是 (identity, start_screen, end_screen)，candidate 是 (identity, screen_point)。M1 在 guard／coverage 證明集合、資格及 scale 不變時，先使舊投影失效，再對三類 geometry 使用同一 dx／dy 產生新 records，安裝當前 transform／generation stamp。保留 ID、容差、歧義去重及優先序，不必每步跑 `_rebuild_error_source_hit_index()` 的完整來源掃描。不得只改 stamp 或未檢查新內容就搬舊 records；集合有變或 coverage 未證明，改由 guarded full renderer 重建。也可從當前 scene facts 重新投影，但不要求為此先抽完整 prepared-input boundary。

`_pending_endpoint_hits()` 已透過目前 viewport 投影端點，維持原流程。點擊／hover 若遇到尚未完成的 pan，先完成當前有效投影或暫不判斷，不能把新 viewport 與舊 screen records 混用。固定 scene 內的 z-order 由 move 自然保留，不新增排序 patch；recenter／release 沿正常 renderer 的排序及完整命中建立。

`coordinate_axis` 小圖層先沿用單獨刪除／重畫，其世界原點軸依目前視野，固定角落框維持 screen position；空畫面提示也固定。以有限次重畫此小圖層取代整場重建，不把它當世界圖形批次 move。若實測仍是瓶頸，才在同一 scope 分離 fixed/world tags，不改顯示內容。

`selection_overlay` 還混有固定右上角 `component_tooltip_bg`／`component_tooltip`，而 candidate tooltip 跟隨點位。M1 開始 pan 時移除既有 hover tooltip 並隔離 hover callbacks，再 move 世界 selection／candidate／temporary 圖形即可；保留目前 selection 與工具語意。不建立 generic overlay framework，也不把固定 tooltip 一起 move。

### D5 場景失效與生命週期

scene guard 至少含 live session identity、active result identity、workflow revision、來源 signature、座標系、scale、canvas dimensions／margin、角色／外框／高程值、focus／selection、candidate store／工具顯示 revision。沿用已採用 snapshot 的 signature／revision；不能每個 motion 重新序列化 result 或查詢深拷貝 snapshot。新增或局部渲染完成時更新 guard／使快取失效，不能只依 `_preview_scene_revision` 一個數字判斷有效。hover 本身不作正式 scene truth。

| 觸發 | 處理 |
| --- | --- |
| 只有 pan 位置變化 | guard／coverage 充足則 D2 快速更新；不足則 D3 guarded rebuild，保留 scale／手勢起點 |
| source style／member／candidate／selection／工具內容／filter／result 改變 | 先結束舊 pan、取消舊 pending、invalidate coverage／hits；同一 scheduler 按新狀態處理原 dirty，補足必要 full。既有操作若要求 fit，以該操作為準 |
| zoom、fit、resize | 先使舊手勢失效，再執行原 viewport 操作及正常重畫 |
| 中鍵移出 Canvas 仍按住 | 不以 `<Leave>` 直接結束工具；保持原生按鍵事件傳遞 |
| 在 Canvas 外放開／有效失焦 | 收到中鍵釋放或 Preview Toplevel 失去操作焦點時以最新有效位置結束；不使用 `focus_force` 搶回焦點 |
| iconify／withdraw／Unmap | 結束舊手勢並 invalidate；不在無效尺寸重建，不恢復視窗。Map 時沿既有 displayability／最新 selection 邏輯重畫 |
| Pause／Close／Destroy | 取消可取消的 timer、增加 generation、清空引用及索引；晚到 callback no-op，不呼叫已銷毀 widget |

中鍵按住時優先沿 Tk 原生 implicit pointer grab 接收 Canvas 外的 release；如現行平台需要補綁，限定目前 Preview Toplevel、保留舊 binding 並於結束解除，不能新增 `bind_all`、`grab_set_global` 或覆蓋既有 modal grab。失焦應以 Toplevel 是否仍為操作視窗判斷，不把內部 widget 的正常 focus 轉換當成關閉。Close／Escape 的原工程／工具效果仍由原流程處理，pan cleanup 不能重做該命令。

### D6 分組效能及等價驗收

同一機器、session、Tk scaling、資料、Canvas 尺寸、bounds、filters、selection／tool 狀態交替跑 baseline／新流程。baseline 是實作前目前工作樹，保存 hashes；不用第三版或停用標註前數字當這次基準。Y1A 原始 SHA-256 為 c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315，主場景 Canvas 1000×600；另涵蓋最小視窗、放大後裁切、高密度及反向長拖。

#### 指標分組及驗收級別

2026-11-13 收尾說明：下表初始數值目標保留且未達；它們不是本次交付 Blocking。不得漏圖／錯 hit、latest／單次收尾、生命週期與正式資料保護仍是硬 gate，並須取得目前 M2＋8ms 的人工接受結果。

| 分組 | 必報內容 | 驗收級別 |
| --- | --- | --- |
| Coverage 充足的 sustained motion | input-to-applied 延遲、handler／scheduler 等待／flush／Tk drain、median／p95／max、full 次數 | 硬邊界是本組不得 full；初始工程目標 median <= 33 ms、p95 <= 50 ms，同輪 baseline median 至少減少 75% |
| Edge recenter／一般跨界 | 各次耗時、原因、次數、每秒／每段固定拖曳路徑頻率、最大停頓與最新目標延遲 | 不漏圖／無 stale hits 是硬要求；停頓及頻率作 M2 gate，不硬套 sustained 33／50 ms |
| Dense crossing | 與一般跨界分開，記錄資料密度、native create/delete 數與最大延遲 | 正確性必過；判斷是否反覆打斷拖曳，不能被正常組 median 蓋掉 |
| Large jump | 從輸入至完整目標畫面、重建次數、是否建立沿途內容 | 最新目標、完整內容及不重播沿途是硬要求；耗時單獨報，不與 sustained p95 混算 |
| First-step | press 到第一個更新完成、press callback、第一個 motion handler／Tk drain、尚未完成的正常準備 | 獨立效能檢查；數百毫秒停頓必須定位，不能只以比原 baseline 改善就宣告首步已解決 |
| Release | release-to-final、final full 次數、最後 bounds／hits、late callbacks | 一次合併後最終 full、最後位置及無回跳是硬要求；允許暫停但沒有已核准固定秒數上限 |
| 初次 preview／資源 | ready 時間、facts 建立成本、peak native items／記憶體、往返及多手勢後集合大小 | 不得把持續段成本搬到首步／初次準備，不得累積歷史 scenes 或取消裁切畫全部 |

33／50 ms 與 75% 是指定基準的初始效能目標，不是所有 DXF／機器的 SLA，也不是工程規則。一次 80 ms recenter 而持續段約 15 ms，不因超過持續段目標就自動判產品失敗；若短距離內反覆發生則可能未達流暢目標。用頻率、最大停頓、input lag 及實際觀察作 gate，不以任意混合樣本比例操縱 p95。數值目標未達時必須明列，不標成已達；由瓶頸證據決定下一步，不能因此預設增量 renderer 必做。

每版至少三輪，每輪二十次 coverage 內持續移動；一般 recenter、密集 crossing 與 large jump 各至少三個可重現事件並列原始耗時／次數，小樣本不以 p95 掩飾。完整固定拖曳路徑另統計所有 recenter，避免只挑區域內片段。加入高頻 burst、release 早於 flush、rebuild 前後輸入、連續新手勢；列每組實際樣本數及 baseline 使用的相同路徑。區域內 microbenchmark 與整段拖曳 UX 必須都報，Tk drain 不稱為螢幕 FPS。

#### 首步成本的優先調查

歷史探針中，正常首步 handler 約 1.6～2.0 ms、drain 約 53～61 ms；略過 press cursor 設定時 drain 約 0.7～1.0 ms。這只支持隔離 cursor 相關工作，不能回推早期原型 353～534 ms 的全部來源；原型亦存在 selector 缺口。最終 M1 主三輪 press 後 drain 約 221～278 ms、首 motion＋drain 約 198～250 ms，尚缺三輪直接 press-to-first timestamp。額外單次直接量測 449.867 ms 不能代替三輪驗收。

M1 不在 press／首次 motion 建完整資料索引、枚舉所有 native coords 或做 lazy scene preparation。先量 cursor configure、guard／coverage、hit 位移、axis 更新與 Tk drain；必要的 facts 在正常 full redraw 建立並單獨量成本。游標預熱或減少重複設定是否有效須驗證，不能直接把探針略過 cursor 當修正，也不能以先做 root.update() 隱藏首步成本。初次準備或首步比同輪 baseline 退步超過 20% 時定位原因；低於此比例仍不能掩蓋數百毫秒卡頓。

#### 正確性與結案 gate

同一目標 viewport 的正常 full renderer 為參考；正規化比較種類、座標、文字／樣式、tags、可見性、z-order 及 member／candidate／error hits，不要求 native IDs 相同。每步、coverage 邊界、recenter 前後、release 均核對 viewport 內內容；float tolerance 初始 1e-6 px，不容許漏圖或選錯。candidate／error hits 非空、工具及各 filter 組合必須有 fixtures，本輪 Y1A 未選取場景的兩類零筆 hits 不算驗證它們。

比對正式 Review／Project 序列化、dirty、selection／draft／清單／偏好不變，spy 確認無 recognition／Solver。檢查世界內容、座標軸及固定 tooltip／資訊沒有錯位，正常重畫／工具不恢復 dormant annotation。以真實拖動觀察或錄影核對閃爍、回跳及停頓，數字與視覺觀察分開記錄。

tasks 5.3 必須在報告作出具體 disposition：全部行為與整段拖曳驗收通過，記錄足夠的實作階段及未觸發的後續工程；否則記錄未通過項目、各階段成本與下一里程碑理由。若只是 guarded rebuild 稀少且正確，不能以「任何 crossing 有成本」要求增量 renderer；若頻繁 rebuild 破壞持續更新，也不能用 M1 程式已完成就宣告 change 完成。

### D7 M1 實測後的調查與 M2 規劃（歷史決策及已採用產品）

以下調查順序保留為歷史，已採用的 cursor／M2／8ms 決策仍有效；本輪不重新執行候選研究。

#### 目前選擇、證據與未選用方案

歷史 D7 階段先做 tasks 6 成本調查，再做 tasks 7 的 M2 參數／contract 規劃；本輪不重開這些研究。尚未選定的原生修法不以「優化 Tk」籠統任務直接修改產品。調查結束須產出一項有證據的具體修法，或明確說明現行 renderer 邊界內仍無足夠解法；需改變技術邊界時先回到 planning。

| 已有證據 | 能支持的下一步 | 不支持的結論 |
| --- | --- | --- |
| coverage median 3.282 ms；pan flush 21.580 ms；整次約 212 ms | 拆 Tk 端及事件節奏；保留目前逐步等價驗證 | 先建 spatial 即可解決百毫秒延遲 |
| 額外十步 profile 的 `update` 呼叫者 C/Tcl self 約 1999 ms | 進一步區分原生 paint、事件／picking、widget 工作及等待 | 全部時間均是純 paint，或是純 Python 計算 |
| scrolling／move all 無明顯收益；disabled picking 三輪收益不穩定 | 保留負面結果，必要時僅作同批控制組 | 直接切換 Canvas scrolling 或 disabled 狀態 |
| 跨界 24/27 full，一般及密集跨界皆每步 full | 規劃 M2 降低沿固定路徑重建頻率 | M2 會同時解決 coverage 已足夠的 sustained |
| 首步直接時間只有 N=1；第三對 ready 約 +24% | 三輪直接量測及初始化分段 | 首步／初次 ready 已驗收，或退步必由 facts 造成 |

歷史階段曾以 33／50 ms、75% 驅動調查；2026-11-13 收尾決策將未達數值保留為已知限制。D6 的正確性、無 full fast path 與如實分組量測硬邊界繼續適用。新增調查只補足方法，不能藉更換計時方式把舊失敗改稱通過；若方法需修正，保存舊 raw，對 baseline／M1 重新成對執行並說明差異。

#### 量測入口與直接時間線

沿用 `tools/benchmark_dxf_preview_pan.py`，每個對照獨立命名輸出、保存產品及工具 hashes、環境、input cadence、視窗顯示／遮擋狀態、圖元數及各 full 次數。保留兩個對照：apply 前副本用於整體收益，M1 用於評估新局部變更；不得把 M1 當成第三版。

工具同時保留「最少 instrumentation 的主量測」與「額外 profile／逐圖元核對」模式。昂貴的 `find_all`／coords 查詢、hash、序列化及記錄輸出移至計時區間之外；若仍介於 press 與首步之間，直接時間須包含並標註，不能刪去後宣稱使用者無此延遲。原生 Button-2 事件與直接 handler 的對照先確認同樣 target／full／native 移動，避免只驗證 Python 排程。

每輪直接記錄同一單調時鐘的 press 進入、press 返回、首 motion 送達、scheduler flush 開始／結束、外部 Tk drain 返回及 release 完成。`press-to-first` 從 press 進入至首個完整更新處理完成，包含 cursor／hover、刻意的輸入間隔與 timer 等待；另報 motion-to-applied，不能以兩組 median 相加代替。Tk drain 返回只是工具的處理完成點，不宣稱顯示器已呈現該幀。

主流程至少三對交替，各二十步 sustained，加首步及分組跨界。input 送出頻率、coalescing、pending 及最新位置延遲須一併記錄；以真實原生事件 burst 驗證慢 frame 下不累積過期工作。profile 有額外成本，僅供歸因，不混入主分布。

#### Tk、首步與 ready 的隔離順序

M2 產品後低倍率 sustained 仍約 73～75 ms。下一個工具內控制組在獨立 Canvas 保留完整可見場景作 baseline，依序隔離無文字／僅文字、無旋轉文字／僅旋轉文字、實線對照及空 Canvas，三輪反向順序、每輪 21 步。分開原生 move、idle、其他事件與同樣場景的全 invalidation；計時外核對 clone 的預期內容及原 Dialog／hits 不變。省略內容或改 dash 的組別刻意不等價，只供歸因，不可當產品收益或流暢驗收。確認主要 native 成本後，才依既有 D7 第 4 步選修法；不直接移除文字、改樣式或啟動影像快取。

若分類控制仍顯示原生線圖為主要成本，另在工具以同個產品 scheduler 比較正數 timer 16／8／1 ms，三輪反向順序，每組各 21 步最少記錄及原生按鍵事件；再用 5 ms producer、1 秒固定路徑核對最新目標、單次 release 及輸入期間的 idle 機會。0 ms 因 timer 優先權與 idle 飢餓風險不列候選；不改 scheduler 演算法或事件排空方法。這只測剩餘排程延遲是否能降低，不推論可解決約 50 ms native 成本；有穩定收益且相容性證據充分，先寫定具體修法／任務才改產品。

1. **先確認可重現性與計時負擔。** 同批比較少量記錄與完整 diagnostics，確認 window displayability 及 Canvas 實際尺寸；差異若足以改變判讀，先修正工具並重跑 baseline／M1，保留原結果。
2. **首步／準備分段。** 分開 cursor 設定、hover／暫時提示清理、排程等待、pan flush 與 Tk drain；cached ready 分開 Dialog／widget 建立、既有 snapshot 採用、正常 full、facts 及事件排空。讀檔／辨識另列，不變成此 change 的辨識優化工作。對同對 >20% 退步定位到可量測階段，不能只看平均。
3. **原生工作歸因。** 先以 Python profile 對應 Tcl 呼叫者，再於可用環境採用能辨識 native stack／CPU 與等待的 profiler；若無法取得，明列工具限制，不能把 `update` aggregate 當純 paint。已測 tag expression、scrolling、picking 不重做為無理由的預設解法。cursor／hover 的 ablation 只用來識別因果，完成後還原同等提示；保持可見場景、三類 hits 及工具 contract 的對照才可評估產品採用。
4. **選修法及回歸入口。** 寫出具體受影響函式、原生呼叫差異、預期節省的已量得階段、相容性及驗證任務。沿現有 Tk／scheduler 的局部修法，先補入 D7／tasks 再實作；若需要影像快取、新 backend、減少顯示內容或其他 scope 改變，提出產品取捨後再修訂範圍。沒有足夠證據時保留未解，不能用通用 framework 或調整 GC 閾值代替歸因。

#### M2 後選定的排程局部修法

原生分類對照顯示 1230 line 的場景仍主導 idle；旋轉文字只有 6 筆、改實線亦無穩定改善，不修改內容或樣式。兩批相反順序的 16／8／1 ms 對照中，8 ms 六輪的最少記錄及原生事件 median 均低於同輪 16 ms；1 ms 雖有五輪較快，但一輪約 97／112 ms，保留未解尖峰，不以最佳五輪選值。8 ms 也有 first／tail 波動，並非零退步保證。

局部修法只將 `preview.py::RenderScheduler.PAN_INTERVAL_MS` 16 改 8；單一 token／generation、coalescing、非 PAN dirty、release 合併及 renderer 不變。更新既有 timer assertion 的具體預期為 8，保留 latest、取消／晚到 callbacks 及 lifecycle assertions。執行 pure／native／prepared／副作用及既有 scheduler consumers 回歸；以保存的 M2+16ms 與產品 M2+8ms 三對獨立 process、相同五條路徑比較，另驗證正常 full 等價與 continuous idle 機會。若持續段沒有可重現收益、正式／命中行為退步或輸入期間 idle 消失，回復 16 ms；不調成 0 或導入新的排程 framework。8 ms 只減少排程等待，不宣稱達到 33／50 ms／75% 或修好舊 ready。

具體實作與驗證見 tasks 10；其餘最終驗收仍適用。

#### M2 規劃的技術骨架（原始規劃階段）

M2 的目標只是在放大跨區移動時，減少重新建立 native 圖元的次數。沿正常 full renderer 一次建立有限 prepared region，區域內更新採線性 facts／狀態更新；不建立身份差異 add/remove 或 subset renderer。這是待規劃及驗證的設計骨架，尚不是已實作能力。

| 契約 | 規劃及必須驗證的內容 |
| --- | --- |
| 視野／準備範圍 | `CADViewport` 與 transform 僅反映實際可見視野。prepared bounds 為另一份可丟棄的 coverage 範圍，不能用放大 viewport 假造預載；先依 aspect-fit 後實際目標驗證可用性 |
| normal culling 與群組 | 沿既有 source／text／member／candidate／工具的 culling 邊界記錄 predicate 對應的 native items／hit records；同 source handle 可有多幾何及 issue／closing lines，不能只按 handle 將整組判成可見。audit 須涵蓋沒有 culling 或不適合預載的固定 overlays |
| 可見資格 | 每步以**原本正常 viewport culling＋既有角色／高程／focus／工具資格**決定實際顯示。prepared 區內但目前不該顯示的項目須隱藏；更新來源樣式／局部 layer 時不得把它誤設 normal。保留長線、文字、箭頭、空畫面及重疊順序，不重寫原 culling／工程資格 |
| 命中 | 三類 hits 以實際已顯示且合法的內容產生／篩選，與 transform 同一 flush 採用。只在 buffer 中的項目不得可點；未建立或未知的群組即 guarded full，不沿用舊 stamp |
| 位移／順序 | 預備但 hidden 的世界圖元也要維持正確座標；固定軸及資訊仍依 D4。區域內只更新位置／可見狀態／hits，不逐身份建立刪除；顯示後的正常 draw order 子序列必須等價 |
| 重建／釋放 | 超界、大跳、guard 改變沿單一 scheduler 在最新目標完成 guarded full，再替換唯一 prepared 集合。release 正規化、invalidation、Canvas 替換、session 結束均沿 D2／D5；不得沿路累積 scenes 或把預載延至 press |

先在 tools 的隔離對照比較「不加 buffer」及至少兩種有限 screen-relative margin，margin 以當前 scale 轉換 world bounds；候選值、item／memory 上限及 recenter 門檻在該次測試開始前記錄，不事後挑最快片段。由 recenter 次數／最大停頓、sustained、ready／press／release、native items 及 working set 的共同結果選值；不能只追求最低 full 次數或固定九倍面積。選中的參數與上限寫成具名 runtime 設定，不新增使用者偏好或 persistence。

候選不可突破明定資源上限，超限時退回已驗證的較小策略／M1 guarded full，不顯示 incomplete scene；具體上限及 fallback 順序須在 tasks 7.3 寫入後才可產品實作。若 buffer 使 sustained 或 ready 惡化，記錄並重新選策略；M2 的進展不能抵銷未通過的 sustained／首步。

#### M2 culling／群組 audit（7.1）

依目前 `dialog.py` 的實際呼叫邊界，最小可行方案是收集**每次正常 culling predicate 所產生的圖元群**，保留原 draw order。`source_handle` 是工程／來源索引，不是 culling 群組 identity；同 handle 的不同 geometry／文字可以分別進出視野。

| 內容／入口 | 正常 predicate 與 native 群組 | hits／M2 處理 |
| --- | --- | --- |
| `_draw_source_geometry_layer` | transformed geometry points 的一次 `_preview_intersects`；包含 base line、issue highlight、closed closing line，分布 source／auxiliary 層 | 群組全部同時依正常 predicate 顯示；保留 `_update_source_layer_visibility` 產生的角色／高程／focus state，再疊加 viewport mask |
| `_draw_source_text_layer` | transformed text anchor 的 point predicate；glyph 本身沒有額外 culling | 每筆文字獨立群組，不與同 handle 幾何綁在一起；保持目前 anchor culling，不順便改文字規則 |
| `_draw_engineering_members` 線構件 | member path／start-end 的一次 predicate；normal line、issue／focus line 及 label 同群 | 同群包含所有 segment hits；只保留目前實際 predicate 通過的 records，不能僅依 ID 擴張資格 |
| `_draw_engineering_members` Column | reference point 的 point predicate；兩條 marker line 與 label 同群 | marker 的 ±8 px hit 依相同群組資格；不是以 compatibility start/end 線段預載 |
| `_rebuild_candidate_overlay` | **沒有 viewport culling**；依 selected member 與 `_candidate_visible_in_preview` 決定候選 | 維持原本全部合法候選及 point hits，不因 buffer 新增 viewport 篩選；selection／mode 改變即 invalidate |
| selection／association／pending／temporary／repair | 大多沒有 viewport culling；由原 selection／草稿／高程／plan 決定可見及 world coords | 保留為既有 unculled overlay，保持 normal state 與 transform；pan hover 清理照 D4，不能歸到上一個 source predicate。未知新增 overlay 不認證重用 |
| coordinate_axis／空資訊／tooltip | 座標軸及固定資訊依 viewport／screen；tooltips 在 press 清理 | 不預載、不隨世界 move；沿 M1 小層更新，清理 tooltip 不動 selection／draft |
| `_rebuild_error_source_hit_index` | 由既有 visible source eligibility、unresolved error keys 及每個 geometry 的正常 predicate 產生 segment／closing hits | 不按「同 handle 有任一 item」自創 eligibility。初次 prepared full 後及可見集合改變時，先沿原 builder 在實際 viewport 建索引；集合未變才沿 M1 delta 更新。重建成本獨立量測，若成瓶頸再規劃 prepared hit records，不預建 spatial |
| `_update_source_layer_visibility`／source style／layer rebuild | 會覆寫 Canvas state，局部 source redraw 會替換 IDs；只保留 M1 guard 不足以保護 M2 mask | 對真實 source style／component／candidate／selection／tool 更新先保守升為正常 full，再依新 guard 準備及 mask；不能讓舊 mappings 繼續引用刪除 IDs 或誤顯 buffer。hover 等純 unculled 更新維持既有路徑 |
| dormant annotation | 正常 full 清除、不建立 | 不新增 coverage 群組或恢復圖元 |

prototype 可在正常 `_preview_intersects` 與 `PreviewRenderer._register` 間建立上述關聯；產品實作前再寫定最小資料 contract，不能以全域繪圖框架代替群組證明。未準備的 predicate 若在新 viewport 變為 required，即 guarded full；若線性 facts 已證明所有 required groups 都已建立，允許越過 nominal prepared 邊界仍重用，不因矩形門檻強制重建空白或已完整場景。mask、位移及三類 hits 在同一 flush 完成。

7.2 工具對照預先採用 margin=0（M1）、每側 10%、每側 25%；這是候選而非產品固定參數。各候選觀測上限為 5000 native items、同 viewport 正常 renderer 預估 native 數的 4 倍、比準備前 working set 增加 32 MiB；超限／無法證明的候選拒絕並回 M1，記錄實際 peak，不宣稱已具產品 preflight。固定 D6 路徑外增加往返長拖。正式上限、preflight／fallback 及參數仍須 7.3 根據全部原始結果寫定。

#### 已選定的局部修法：專用父容器管理游標

tasks 6 的新證據見 [performance-report](performance-report.md)「第 6 組調查」。原生相同圖元的獨立 Canvas 對照中，Canvas 設定游標後 idle median 為 50.697／57.357／51.129 ms；相同圖面由專用 Frame 設定游標時為 0.179／0.137／0.120 ms，native 圖元種類／座標／樣式／順序不變。這支持減少 press／release 的額外 Canvas 重畫，不表示 sustained 已解決。

採用 Tk 的游標繼承：新增僅包住 preview Canvas 的無邊框 `tk.Frame`，由它保存 `crosshair`／`fleur`；Canvas `cursor=''` 繼承，toolbar／其他 widgets 不受影響。[Tk 官方 cursor contract](https://www.tcl-lang.org/man/tcl8.6/TkCmd/options.htm)。這沿用 Tk renderer，不改圖元、命中、viewport 或工程狀態。

`_create_preview_canvas` 建立／替換這個容器，替換時釋放舊容器及 Canvas；`_set_preview_cursor` 成為局部設定入口。press、release、interruption 及 guard 失效皆轉用此入口，只有容器確為當前 Canvas 的 parent 才可採用，避免 Canvas 替換後設定過期 widget。沒有容器的測試／既有注入 Canvas 仍可用 Canvas fallback。D5 的隱藏、失焦及 destroy 不搶焦點、不變更工具或引入 timer／grab。

實作為 tasks 8，先做 focused tests，再用保存的 M1 修法前副本與新流程三對交替比較 press／first／release、sustained／ready 與 full 次數。若游標、幾何尺寸、生命週期或正常 renderer 等價不成立，退回原設定路徑；不能只以 isolated Frame probe 當產品效益。首步／ready 其他缺口及 sustained 未達標仍保留。

#### 已選定的 M2 實作（7.3）

工具 v2 的三輪結果與獨立正常 Canvas 逐步比對已完成：每側 10%／25% 的往返 42 步 full 分別為 7／4 次，M1 為 42 次；兩者 short recenter 都是 0/3。25% 需多至 862 個 native items（10% 為 485），有一次固定視野因 273/63 超出 4 倍 adoption guard 而退回 M1，且較大的準備成本沒有換來穩定的 median 收益。選擇**每側 10%**作初始產品參數；不導入 25% 或動態擴張。

| 設定／owner | 實作 contract |
| --- | --- |
| `PREVIEW_PAN_PREPARE_MARGIN = 0.10` | 正常 full 中從 aspect-fit 後實際 bounds 建 prepared bounds；沒有 press-time 準備、使用者開關或 persistence。單元測試可用 margin=0 明確驗證 M1 fallback contract |
| native budget 5000 | 只限 **prepared attempt**，Renderer 在建立下一個 native item 前檢查。超限中止此次準備，清除 partial scene，在同一 callback 以原 M1 normal full 完成；若正常可見密度本身超過 5000，仍完整顯示，不能限制 DXF 或隱藏內容 |
| adoption ratio 4 | 完整準備後，以同 actual viewport 的 normal culling 群組圖元數推算正常 native 數；prepared 超過四倍則在 complete marker 前拒絕，沿原 normal renderer 重畫。失敗 attempt 與額外成本另記，不冒充成功 full 或另排 release callback |
| working set +32 MiB | 是量測／採用的資源驗收門檻，不宣稱 Python／Tk 的 process working set 可精確逐 byte 限制。runtime 以 native preflight、唯一 scene 與線性 facts 限制增量，跨平台不加入 psapi 相依 |
| `PreparedPanScene` | 位於 preview_pan.py，純 Presentation facts；每個 culling 群保存 bounds、prepared 判定、native IDs、component 關聯。保存 normal state／已套用 state 及完整 prepared member hits；不保存第二份 model、Tk widget 或歷史 scenes |
| Renderer hooks | preview.py 僅在正常 prepared full 期間接此純 collector：create 前檢查 native budget、register 後歸入當前 culling 群。不是 subset drawing API；結束／失敗立即移除 collector，pan 不建立／刪除世界 identities |
| full 安裝／fallback | dialog.py 在來源資格、error hits 及 layer order 完成後，驗證 mappings／ratio、保存資格 state，套 actual viewport mask，必要時以原 error builder 重建當前索引，才計完成／安裝 ready。未知群組、重複 component mapping 或 budget 拒絕退 M1；其他繪製異常仍不得安裝有效 coverage |
| pan 採用 | guard／scale 一致且每個 required fact 都已準備才重用；只修改 predicate 有變的群組之 state，member hits 從 prepared 基準以相同 delta 產生，candidate 規則不變。所有世界 items（含 hidden）一起 move，軸／固定資訊獨立更新 |
| error hits | 完整 prepared 索引為空且 guard／coverage 成立時，可沿空集合證據維持空索引；否則可見 predicate 集合改變後在同一 flush 沿原 builder 更新實際索引。集合不變沿 M1 位移；不僅改 stamp，也不擅改來源資格 |
| style／直接 visibility 更新 | 真實 source/component/candidate/selection layer 更新有 prepared scene 時升為 full，保留原 dirty 及最新 target。直接 `_update_source_layer_visibility` 仍須立即壓回 viewport 外的 prepared 群，避免 queued full 前誤顯；source／member 私有局部重畫亦不能繼續使用舊群組 IDs |
| lifecycle／rollback | 仍由 D5 invalidate、destroy、Canvas 替換、release 的單一 scheduler 管理；每次成功 full 只安裝當前 scene，fallback 不重設手勢起點。停用此優化可回 margin=0 的既有 M1；不變更按鍵、草稿、正式資料或保存格式 |

產品實作為 tasks 9。原型三輪 timing 與逐步 proof 分檔，不能拿含 reference full 的診斷耗時作產品數字。產品後必須重跑前後對照、非空 error／candidate、同 handle 多幾何／文字、工具／filters、budget／失敗、lifecycle 與正式副作用矩陣。低倍率 sustained 約 75 ms 的原生顯示成本仍未解，M2 不能作為整個 change 達標的證明。

#### 階段出口與後續驗收

- tasks 6 完成的證據是可重現量測、首步／ready 歸因與明確修法決策；完成調查不代表效能達標。
- tasks 7 完成的證據是 culling／visibility／hits 群組 audit、有限候選對照、寫定參數／上限／fallback 及具體實作測試任務；完成規劃不代表 M2 已實作。
- 具體修法及 M2 進入產品後，須回到剩餘 3.5、4.4、5.1～5.5 的完整驗收。全目錄 boundary 已跑完並定位既有暫存腳本 BOM 錯誤；既有診斷清冊失敗及中鍵視覺驗收各自追蹤，不用 planning 取代。
- M3 查詢／增量繪製保持 D3 的獨立證據 gate；產品影像快取／更換 backend 仍在目前產品技術邊界之外，工具隔離原型另依 D8。

### D8 影像快取隔離原型（已同意，非產品採用）

使用者同意先修訂計畫並做隔離可行性原型。產品仍為 M2+8ms，原型只在 tools／tmp 使用自己建立的 Tk 視窗，不改 `dxf_import`／Main／正式偏好，不安裝套件或改 backend。沿現有 renderer 的 native 圖元與樣式建立測試 surface，不另用 Pillow／Matplotlib 重畫工程圖；Pillow 僅可搬移／比較原始像素。

1. **先過取圖 gate。** 在有已知顏色、虛線、文字、旋轉字、線寬及順序的自建 Canvas，測 Windows PrintWindow client／full-content 及已安裝 Pillow 的 window 取圖。只接受本 process 的已知 HWND；不得抓整個桌面再裁切、讀其他應用或依賴視窗在最上層。以自己建立的遮擋視窗、隱藏及畫面外 surface 核對是否完整、最新、無覆蓋者像素，保存空白／錯尺寸／失敗及資源釋放證據。PrintWindow 成功回傳不等於內容正確，失敗即否決該方法。
2. **同內容才比速度。** 取圖合格後，在 Y1A 與三類非空 hit fixtures，從相同可見 native 子序列建立每側 10% 的世界 surface，固定軸／固定提示分開。保持真實 viewport／scale；不得為取圖改 fit 或取消原 culling。只有正常 culling flags／guard 相同、整數 pixel 位移且 surface 覆蓋充足才能搬圖；mask 改變、分數位移無法證明像素等價、未知／大跳／zoom／resize／場景失效即退回現有 M2，不預設把所有 prepared 項目畫進影像。
3. **像素／命中／工具 gate。** 與相同目標正常 Tk full 的實際像素比較文字、色彩、虛線、箭頭、順序及邊緣；不得只比 release。整數與 0.5px／反向／高程／角色／候選與 repair／固定提示分開測，三類 hits 沿原 viewport／幾何資格，buffer-only 不得可點。若不能保留品質或資格，記錄否決；原型不要求勉強完成新 renderer。
4. **準備與資源 gate。** 不在 press 建 cache；量正常準備＋取圖＋photo upload、press-to-first、持續／跨區／release 及分段等待。每側 10%、單一準備集合、最多兩張持有 surface（像素及 native PhotoImage 副本須計數）、額外 working set 32 MiB；超限退現有 M2。測連續手勢、hide／destroy／新 session 釋放，不留歷史影像。
5. **分階段出口。** 只有 capture／pixel／hits／fallback 都過才進入至少三輪效能比較；否則後續 gate 明記未測，不把部分失敗當 pass。結果可為否決／有條件可行／具備下一步採用評估資格；均非產品採用或整個 change 結案，產品任務須依證據另行寫定。

對照 [spec](specs/dxf-review-preview-pan/spec.md)「圖面與命中一致」「中斷安全失效」「顯示狀態隔離」及 D6。原 spec 的行為不變；原型內影像表示的比對是像素等價，native 子序列仍作取圖輸入證據，不能讓兩個原型互相比較冒充正常 full。

**本次驗證出口：不採用目前候選。** 基礎圖案與早期原型曾通過，並完成初版三對量測；後續修訂在完整工具矩陣得到黑圖，尚無可靠安裝前拒絕機制。11.2／11.3 不以舊通過紀錄補認，最後失敗版本不進入效能量測／產品實作。具體版本、失敗像素、資源計數缺口與成本見 [隔離原型報告](image-cache-prototype-report.md)；若重開此方向，先重新證明可靠取圖與失敗安全，不能以任意等待或減少驗收案例越過 gate。

### D9 黑圖根因調查（已同意，工具隔離）

使用者同意先追查 D8 黑圖，不授權產品採用。保留既有失敗工具及 raw／SHA，新診斷只在 tools／tmp。先縮小 `role-hidden/fractional-ready`、新建／重建 Canvas 與釋放取圖 surface 的時序；只觀察自己程序的已知 HWND，記錄 Map／Configure／Expose、圖元數、尺寸、native handles、畫面標記及呼叫順序，不修改正式幾何／資格。

1. **分層且可反證。** 區分來源尚未繪完、擷取 API／視窗狀態、CPU 直接讀取 DIB 記憶體未同步、擷取後銷毀／upload。非空畫面使用不同已知內容標記，防止舊圖冒充成功；合法全白空場景另核對整張預期像素。參考來自正常 Tk full／已知合成圖案，不讓兩個待驗方法互相比較當 pass。
2. **先做同一次取圖對照。** 保留同一 HWND、同一次 PrintWindow、同一塊 DIB；在沒有再次畫圖／取圖下，對照 GdiFlush 前後的 bytes。CreateDIBSection 官方要求直接存取 bits 前與 GDI 同步，但不能由文件直接宣稱黑圖就是此原因。記錄 API／同步回傳、兩次 SHA、已知像素／frame marker；讀前快照只供缺陷歸因，絕不送產品／PhotoImage。
3. **來源完成另驗。** 若目的 bitmap 同步不足以解釋，對照 Tk 事件排空、來源 GDI 同步及有文件支持的 compositor／paint 完成機制；明列各機制保證的範圍。不增加無根據等待，不把 after_idle／Expose／API true 當整張圖完成證明。用固定次數、交替順序及獨立程序保存全部失敗。
4. **拒絕與出口。** 檢查能否在安裝前拒絕空白、舊圖、部分圖及錯尺寸，且合法空場景仍正確。已知標記只能作診斷，不得放進工程圖或冒充一般圖面完整性證明。分開判定「可解釋的工具缺陷」「來源取圖可靠性」「一般安裝前完整性」「無可見預備視窗的離屏能力」；未證實即保持未知／否決，不能恢復 D8／11.2／11.3 或啟動新效能比較。

依據：[CreateDIBSection](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-createdibsection)、[GdiFlush](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-gdiflush)。本輪是調查任務，結論允許仍不可用；若無可靠且不干擾使用者的取圖方式，停止目前取圖路徑並提出後續取捨，不自行改 backend。

**D9 已完成調查，仍否決目前離屏路徑。** 同一 DIB 同步前後未改變黑／舊圖；原工具在 role-hidden／large-release 重現取圖階段全黑，且離屏後更新的 240 次全部為舊 frame。暖機來源 fence 僅有受支持初始化條件的通過樣本，不能成為一般離屏完成保證。安裝前標記／穩定 hash 不足，完整內部時序未知與前次診斷入口修正均記錄於 [續查報告](capture-diagnosis-report.md)。不恢復 11.2／11.3，也不進入產品／效能階段。

### D10 正常已顯示畫布快取研究（已同意，非產品採用）

使用者同意接續 D9 報告建議。僅在 tools／tmp 研究當前正常畫布的世界影像，不再建立額外離屏世界視窗。產品仍維持 M2＋8ms；不新增 renderer／依賴、不改工程資格，不以本研究認列 11.2／11.3 或最終驗收。

1. **先審分層。** 現有 `coordinate_axis` 混合世界原點軸與固定角落資訊，完整 capture 不可直接移動；座標資訊白底也可能遮住世界內容。實測「複合影像能否還原世界內容」與「同一正常 Canvas 暫隱固定層再取圖」兩者。暫隱後排空 Tk 會產生額外世界單獨畫面，屬需驗證的可見干擾風險，不能稱為原子／無閃爍；測試外部 drain 不得移入產品 callback。原 state／順序／hits 必須 finally 還原，保留例外測試。
2. **像素範圍獨立。** 正常可見 capture 僅含當前 Canvas client pixels，M2 prepared facts 不代表畫布外的 raster 已存在。只對整數位移、guard／scale／尺寸／正常 culling flags 不變且能證明所有移入內容已完整擷取的情境考慮重用。以可見世界 native bbox 保守檢查實際擷取完整性，再對照正常 culling facts；其中任一不足／未知、分數位移、貼邊／大跳、hidden／destroy／變更皆拒絕。bbox 只是必要條件，不能當工程顯示資格或一般 pixels 正確性證明；不為了重用取消裁切。
3. **取圖與獨立答案。** 使用已同步目的 DIB 的自有 HWND PrintWindow，固定次數、正常／反轉順序與獨立程序；已知矩形的完整預期像素不經待驗 capture 產生，包含正常更新、自有遮擋、合法空場景、遮住世界內容的固定面板及其暫隱／還原。中文／旋轉字、虛線等正常 full 對照另記，不能以兩次同 API 比較代替獨立取圖可靠性。API true、連續相同 hash、抽樣標記及位於螢幕內都不足以證明一般畫面完整。
4. **實際資料與出口。** Y1A 的全圖／放大、三類非空 hits／角色／高程／工具依原規則量化可擷取範圍、固定層遮擋與候選拒絕原因。所有還原後 native state／順序／hits／正式資料須不變，人工中鍵改善回覆不挪用到本候選。若無一般安裝前可靠性或不干擾的分層方式，明確否決目前方案並列出尚缺能力；不實作不安全影像 pan、不進速度比較。只有以上條件成立才另寫具體 image pan／life-cycle／效能任務，不能在本研究自動擴大產品 scope。

**D10 研究完成，目前方案不採用。** 三程序 960 次比較中，720 次有 Tk 排空；來源同步後 world 仍 35/120 取得舊固定框，無額外來源同步為 51/120，失敗全部精確等於當次 composite 預期。固定框遮住世界內容的獨立反證、Y1A 放大後 bbox 超界及 13 組 state／hits／例外還原見 [研究報告](displayed-cache-report.md)。沒有一般完整性／無干擾分層證明，不安裝影像、不量 pan 效能、不恢復 11.2／11.3。後續需另評估能直接提供世界像素與完成契約的能力，不再把此正常來源方案列成未驗解法。

### D11 Tk 繪製中世界影像的有限原型計畫（Deferred／non-blocking）

2026-11-13：以下保留未執行研究計畫，不屬本次 apply；technical feasibility／product adoption 均未成立，14.1～14.5 不勾完成。

#### 範圍與流程

使用者同意將此候選寫入 proposal／design／tasks。本輪僅規劃；後續 apply 只在 tools／tmp 建立及載入小型 C 擴充、測試 harness 與輸出，不修改產品程式、既有 Tk DLL、產品依賴／打包、偏好或工程資料。這是對先前工具不新增元件範圍的明列擴充，不是產品架構採用。原型沒有自動進入 Agg／Pillow backend 的權限。

原生擴充是透過 Tk C 介面加入測試能力的元件；`Drawable` 是 Tk 當次繪製的目標，可能只是局部暫存畫面，不能一律視為完整世界影像。候選是在正常 Canvas 的世界內容與固定資訊之間放置不繪出像素的觀察圖元，由其 `displayProc` 取得當次目標，複製所需像素後立即歸還控制；Tk 繼續完成原畫面，避免暫隱固定框再顯示的流程。觀察圖元不得成為工程／candidate／error-source 命中目標、改變 fit、正常 culling 或既有可見內容順序；數量固定，重建／銷毀可釋放。

此方向依據 [Tk_CreateItemType 的 DISPLAYPROC](https://www.tcl-lang.org/man/tcl8.6/TkLib/CrtItemType.htm) 與 [Tk 8.6.13 DisplayCanvas](https://github.com/tcltk/tk/blob/core-8-6-13/generic/tkCanvas.c)：回呼可收到當次繪圖目標，Canvas 依序繪製後才送出畫面。但文件不保證每次都是完整畫面，也沒有替此候選保證 Windows 像素複製、固定層分離或收益；這些全是下列 gate 的待驗事項。

#### 介面與建置先檢查（14.1）

以目前 Python x64／Tk 8.6.13 為檢查起點，重新記錄實際 runtime、DLL／headers／SDK／compiler 版本與 SHA、建置命令及載入結果。列出註冊圖元、座標換算、要求重畫、像素複製、影像上傳各自的公開／stubs／平台模擬／私有介面邊界；DLL 匯出符號存在不代表穩定 API 或相容性通過。Windows 的像素讀取仍須單獨審查，不能只因 `displayProc` 公開就認定整條路徑公開且可靠。

優先使用有文件且可維護的介面，不讀寫 `TkCanvas`／`TkWinDrawable` 私有結構、不 patch／攔截 Tk DLL、不用 ctypes 拼裝私有記憶體回呼。若可用方案必須超出這些邊界，記錄具體缺口並否決候選，不擅自擴張。先查現有工具鏈，缺失須列明可重現建置所需的來源、位置與成本；本計畫不授權全機安裝、修改全域環境或替換 Python／Tk。

#### 完整畫面與所有權（14.2）

先在自建 Canvas 檢查來源確為當次受支持的繪圖 bitmap，而非 window／desktop；未知類型、無目標、局部 redraw 或缺少完整背景／世界子序列的證據，一律拒絕。以公開座標換算核對 Canvas 內緣、當次 redraw rectangle 及 drawable offset，不固定猜某個內部邊距；邊界等號及線寬／glyph 伸入皆須納入。只接受單次涵蓋目標完整世界範圍的繪製，不拼接歷史局部影像。

每個準備請求使用 session／Canvas identity、scene generation／guard、bounds、scale、尺寸及來源範圍作 metadata。觀察回呼到達只證明執行到某位置；必須同時證明既定世界子序列已畫完、固定資訊尚未畫入、區域完整、同步／複製成功，才能建立 ready 證據。已知矩形用獨立完整預期像素，另測中文／旋轉字／虛線／遮擋，包含合法空白、快速更新、自有遮擋、局部損傷、resize／destroy／失敗與過期 generation；不靠抽樣標記、兩張相同 hash、任意等待或重取到成功。

原 Tk drawable 僅在當次回呼有效，絕不保存其 pointer／handle 供稍後讀取。回呼只複製到本元件擁有且有明確尺寸／stride／色序／alpha 的資料，處理成功與錯誤清理；不得在繪製中修改 scene、安裝影像、進 Python 回呼或建立巢狀事件迴圈。回呼返回後才由 Tk 主執行緒檢查 metadata、上傳影像；被中斷／銷毀／覆蓋的新版本不得晚到安裝，舊 owned 資料亦須釋放。模組載入／配置／複製失敗沿正常 M2，不能攔掉原畫面的繪製。

#### 分層、影像 coverage 與等價（14.3）

觀察位置必須涵蓋應平移的來源、文字、構件、選取與必要世界工具提示，但不含 `coordinate_axis` 的原點軸／固定資訊及應清除的 hover／tooltip。`selection_overlay` 本身也混有固定提示，不能只按 layer 名稱認證整個世界子序列。先核對可見圖元順序及暫時提示，無法取得乾淨世界畫面就拒絕；不得先把固定資訊烘入再塗白，或改正常提示的遮擋語意。

此回呼仍只取得實際繪出的畫布像素，**不提供畫布外 10% raster**。D8 的每側 10% 複製 surface 是被否決候選的策略，不移植成此方法的保證。研究先涵蓋低倍率完整場景；僅當 world bbox／既有 coverage／culling flags／guard 等能證明所需內容完整擷取、scale／尺寸不變且是整數 pixel 位移時才允許 image path。bbox 僅為保守必要條件；局部缺像素、culling 改變、0.5px、未知或大跳等均先回現有 M2。不得為了取圖擴窗、取消裁切、補猜工程內容或建立無界 bitmap。

影像拒絕只使 image candidate 失效，不能無條件清除仍有效的 M2 coverage 或每 motion 強制 full。採用或退回都須在同一顯示 flush 保持 viewport、正常 native state／座標、固定層與三類 hits 同步，不先顯示缺圖；release／真實變更沿 D1～D5。測全圖、放大、往返、跨界、大跳、分數位移、三類非空 hits、角色／高程／聚焦／候選及兩種修補工具，逐步對相同目標的未改正常 Tk full；不能只測 release。像素參考本身須有經驗證的讀取與完成證據，不能用前輪不可靠 PrintWindow 或兩份候選互比宣告通過。另核對 native 子序列、hits、正式資料、selection／draft／dirty 不變，測中斷、新 session、載入失敗及例外還原。原型不以差異容差降低既有品質 gate。

#### 效能、資源與可交付成本（14.4）

14.1～14.3 完整通過後，才依 D6 至少三對同 session 交替比較工具原型與未改 M2＋8ms；固定 sustained／recenter／dense／large／reverse 全列，即使某段完全回 M2 也不能省略。分開量正常準備、完整重畫等待、像素複製、photo upload／安裝、press-to-first、持續、跨區頻率／最大停頓與 release；press 不建立影像，單一 pending／最新輸入／單次收尾不變。不得以事件回呼或合成複製頻率稱為實際 FPS，原效能目標不變。

只保留當前版本，最多兩張持有的 cache surface（CPU bytes 與 PhotoImage 均計），額外 working set 上限沿 32 MiB；超限回 M2。Tk 原本的暫存畫面、C 複製中間 bitmap、轉色與上傳暫存需另列同時峰值及 bytes／GDI／USER handles，不能以「不是 cache」省略實際成本。連續手勢、hide／replacement／destroy／新 session 與失敗後驗釋放；同時保存 DLL binary／source SHA、依賴及載入失敗退回證據。只在 tmp 做獨立最小打包／載入 smoke，不改 `SupportSolver.spec` 或正式成品；打包、版本維護與開發工具需求是採用成本，不能只報 motion 收益。

#### 階段出口（14.5）

結果分為建置／介面、來源完整性、分層、像素／hits／fallback／生命週期、效能／資源與打包，各自通過／失敗／未測。前置 gate 不過即停止相依原型／效能，保留原始失敗與全部版本；14.5 可完成負面調查報告，但未過的實作／量測任務維持未勾選。結果可為否決或具備下一步產品評估資格，均不自動恢復 11.2／11.3、修改原規格、宣告整個 change 完成、sync 或 archive。後續產品採用與其修改範圍仍需根據證據另行具體化。

## Architecture Alignment（既有產品）

沿用既有架構，沒有新架構例外。`dialog.py` 管理事件、已採用 snapshot 與更新協調；`preview.py` 管理 renderer／scene／scheduler；必要時 `dxf_import/preview_pan.py` 保存純 Presentation gesture／最小 coverage facts。M1 不以此建立通用空間查詢或 renderer framework。helper 不讀檔、不辨識、不呼叫 workflow mutation／Solver，不把 UI state 放進 `models.py`。依賴維持 DXF Presentation → 既有 workflow／models，Domain／Algorithms 不反向依賴 UI。

| 狀態 | Single source of truth | 派生資料／防止漂移 |
| --- | --- | --- |
| Review 工程及高程／來源資格 | 現有 workflow 及已採用 result／snapshot | coverage facts 只讀派生，revision 不符即丟棄；不自行補工程值 |
| 已顯示視野 | `CADViewport` | Canvas／legacy transform／screen hits 同一 flush 採用；full 重畫標準化 |
| 最新輸入 | 每個有效 generation 的最後 screen position | 只保留一份，不能持久化或覆寫後續新手勢 |
| Coverage／重用基準 | 最近成功安裝的正常 scene 及其 guard | 不是另一份 viewport；recenter 換基準不改 controller 的手勢起點，未知則 fallback |
| 圖元 identity 與 layer mapping | `PreviewScene`／renderer 註冊 | 釋放時同步清除正反索引；不建另一份可編輯 model |
| 選取、工具與草稿 | 既有 selection／interaction／draft owner | pan 只讀及移動提示，不提交／取消；invalidated 後從 owner 重建 |

manual editing、diagnostics、summary 不讀 pan cache 作工程判定，也不因畫面補圖新增規則。長期文件僅在實作驗證後更新 Presentation cache ownership／DXF pan lifecycle 對應小節；Domain／Solver truth 不變。

D11 不修改上述產品架構。工具 harness 單向使用既有 DXF Presentation／正常 renderer 與測試 C 元件；C 元件只擁有短生命週期的像素及準備 metadata，不取得工程 truth／Workflow command 權限，也不反向呼叫 Application／Domain／Algorithms。`CADViewport`、既有 scene／coverage 與 result 仍各為唯一 owner，影像只是可丟棄投影。原生元件的建置與分發屬待驗的新成本，尚非正式產品依賴或已接受的長期架構例外。

## 風險與取捨（Risks / Trade-offs）

- **A 在放大後頻繁 coverage 不足** → 記錄 recenter 原因／頻率及整段 UX，依 gate 進 M2；不能宣稱 M1 測到區域內很快就足夠，也不能跳過證據直接做 C。
- **跨界重建仍慢** → 獨立量 native create/delete＋Tk 及資料查詢成本，允許偶爾 guarded rebuild；不能把任何一次超過 50 ms 都當成增量 renderer 的理由。
- **首次準備或記憶體增加** → M1 只建最小 facts，按正常 full／invalidation 清理；量 ready／press-to-update 與峰值，不能畫全部來源或將成本藏到 press。
- **局部更新留下第二份舊 truth** → guard 覆蓋 layer dirty 路徑，full invalidation 優先於 pan；測 source style、filter、選取及工具更新交錯。
- **Canvas move 與命中／固定資訊不同步** → D4 同一 flush 採用，測每步、跨界、釋放前後及大量反向移動。
- **收尾仍有可感停頓** → 本階段接受，獨立量測並防重複 rebuild；後續如需縮短，另提來源可見性等優化，不擴張本 change。
- **原型環境波動** → 同輪交替、保存環境與 raw samples，禁止只引用歷史最快值或把可見畫面驗收替換成純 Python 計時。

## 相容性與導入（Migration Plan）

沒有 schema／保存格式、使用者設定或公開 model contract 變更。M1、游標修法與 M2 產品核心目前保留，剩餘工作以 tasks 未勾選項及 verification report 為入口。M2 prepared 超限或無法證明映射時同 callback 回 M1 正常 full，沒有新使用者模式／開關；baseline 僅供測試。只有全部行為與整段 UX 通過才結案；M3 未觸發，不用虛構已完成／skip checkbox，不以恢復標註、改 Main 或擴大其他優化掩蓋驗收失敗。

目前產品語意及 M2 有界參數已確定；剩餘 Tk 成本沒有已證明足以達標的修法。若後續需要改變 renderer／既有產品邊界，回報具體取捨並修訂 planning，不默默變更。
