# 角色／高程刷新設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「分別選擇策略」、D2「以真正排程結果決定是否省略舊投影」、D3「等待期間的互動同步」。
- **P1 實作前閱讀**：D4「focus 與命中」、D5「prepared／Pan」、D6「驗收與回復」；先讀 [proposal](proposal.md) 的摘要與範圍、[delta spec](specs/dxf-review-layer-visibility/spec.md) F1～F7。
- **P2 需要時再讀**：[白箱分析](evidence/analysis.md) 的兩份 eligibility matrix、目前時序與量測；修改生命週期才補讀既有 member-selection／Pan 規格的 hidden／replacement scenarios。既有控制列布局、Solver、辨識與 schema 可先跳過。

## 方案摘要

沿用正常 renderer 作為顯示資格的唯一結果依據。Role／Elevation 更新既有控制 truth，先讓舊互動失效，再向現有 scheduler 提交原本的 dirty request；以實際合併後的更新範圍決定是否省略舊來源投影。已需 FULL 時直接等待正常重建；一般場景未需 FULL 則沿用既有來源與工程層更新。更新成功前圖面互動須同步完成最新畫面或安全停止。

這是 proposal「少做一次即將作廢的更新」的技術實現，不新增角色／高程版的 B2 local。

## 決策對照

| Decision | 選擇與原因 | 不採用的替代方案 | 規格／任務 |
| --- | --- | --- | --- |
| D1 | Role=A、Elevation=A；兩者各自證據均不足以開新 local | 因來源已建立就選 B／C | F1／F2／F5；Phase 1、3、4 |
| D2 | 先由原 scheduler 正規化，再依有效 dirty 分流 | 複製 M2 promotion predicate；一律 FULL；全域停用來源 helper | F3／F5；Phase 2 |
| D3 | 過渡中先同步最新 render 再命中，不能安全完成就忽略 | 假設 after_idle 必先執行；只清 error hits；巢狀 update | F4；Phase 2、5 |
| D4 | 保留原 focus／selected／tool 判斷，各集合只做必要失效 | 清 selection／全部候選／工具，或為 focus 開整個角色 | F1／F2／F4；Phase 1、2、5 |
| D5 | filter 不採用舊 base guard；正常 FULL 重建 M2 證據 | 只重算 flags、無條件更新 guard | F5／F6；Phase 3～5 |
| D6 | 同條件前後配對與正常 FULL reference，公布剩餘成本 | 只計 FULL 或只量 handler；為數字擴張 renderer | F7；Phase 6 |

## 背景（Context）

動機與範圍見 proposal。當前 M2 Y1A 上，Role 的 COMPONENT_LAYER 及 Elevation 的 COMPONENT_LAYER／TEMP_LINE 均由 `_before_preview_render_request` 升 FULL。handler 在 request 前已呼叫 `_update_source_layer_visibility`，FULL 內又呼叫一次。no-focus 診斷為前段 1,115 次、FULL 內 1,127 次 `itemconfigure`，合計 2,242；前段圖元隨後全被刪除。

本輪低干擾樣本約 Role 186.7～322.4 ms、Elevation 193.5～221.4 ms。前段 handler 約 11.5～18.1／12.6～18.9 ms；它不是全部延遲，更不能推論去重會達到零延遲。數字與歷史 audit 不同，見 evidence 的方法與限制。

目前 handler 返回後、idle flush 前，member hits 仍為舊集合；只失效 error index 不足以保證安全。完整新場景完成後，既有契約與 reference 比對成立；本輪沒有試作 A 或 B／C。

## 目標與非目標（Goals / Non-Goals）

目標是移除已決定 FULL 的舊場景無貢獻寫入，並讓可見結果與互動在切換邊界一致。允許等待期間保留上一個完整畫面，但它不能以 stale evidence 接受新操作；使用者輸入會先使最新必要更新完成。

不追求減少正常 FULL 的建圖、source 最終 visibility、prepared 遮罩或工具重建成本。不新增通用 render mode、scene graph、overlay inventory、正式高程快取或另一套 eligibility predicate。也不把 M1 原本的 partial-layer 刷新改成 FULL。

## 決策（Decisions）

### D1：分別選擇策略

| 指標 | Role A | Role B（只 V1 local） | Role C（V1＋可證 V2 local） |
| --- | --- | --- | --- |
| correctness | 正常 FULL 最終決定，需補互動邊界 | 關閉可為 subset；重新開啟 member／標籤通常缺 native，並非普遍 V1 | source 有部分預載，但 member 與 hit evidence 不完整 |
| user-visible latency | 可省前段整批寫入；FULL／Tk 成本仍在 | 部分縮小集合可能更快；需雙向及 fallback 數字 | 潛在收益較大，當前未證明 |
| complexity／maintenance | 小型 dialog 協調與命中 gate | 需 state、member hits 與 filter-aware base bookkeeping | 需補充 membership／base state／hit mapping，超出最小改動 |
| Pan compatibility | 沿既有中斷／重建，B2 不變 | 同 viewport state 改後仍得重認證 Pan 基礎 | 現有 flags 不含 Role，不能只改 guard |
| stale-hit／focus risk | 明確 pending 邊界，最小例外由原 renderer 保留 | source/error/member 要分集合恢復；focus 不只是 state | prepared 不等於完整；focus-only 不可當 base |
| 結論 | **採用**，限原本已需 FULL 的路徑 | 本次不採用 | 本次不採用 |

| 指標 | Elevation A | Elevation B（只 V1 local） | Elevation C（V1＋可證 V2 local） |
| --- | --- | --- | --- |
| correctness | 原投影及正常 FULL 保留 owner／source union | all→數值可能縮小集合，數值→all 缺 member native；關聯提示集合也變 | source 候選優先、共用來源、reference 例外需完整獨立證明 |
| user-visible latency | 可省同型舊寫入；仍有 FULL／Tk | 可能省部分建圖，但本輪無 local 實測 | 潛力未知，不以 Role 推論 |
| complexity／maintenance | 重用同一協調骨架，仍保留不同 intent／TEMP_LINE | 要區分 all／unset／exact、focus／association 與 hover | 舊 groups 不提供高程 ownership，補足證據成本最高 |
| Pan compatibility | filter guard 變更照舊失效，重建後恢復 | prepared states 仍是舊高程，不能直接復用 | flags 只看 viewport，不認證新 projection |
| stale-hit／focus risk | 用最新投影建圖／索引，保留例外 | shared source 可見不代表兩個 member 都合法 | unresolved 無高程來源與 selected 跨高程必須分開 |
| 結論 | **採用**，限原本已需 FULL 的路徑 | 本次不採用 | 本次不採用 |

兩者結論相同，理由不同：Role 的 membership 依 display key 篩除；Elevation 還牽涉有效讀值、source ownership、unset／零值及關聯提示。共用的是「已需 FULL 就不先改舊圖」的協調，沒有共用局部 eligibility 證明。Phase 3／4 是各自關閉 gate 的驗證，不是未授權 local 開發。

### D2：以真正排程結果決定是否省略舊投影

保留既有 Role dirty=COMPONENT_LAYER、Elevation dirty=COMPONENT_LAYER|TEMP_LINE；不複製 `_before_preview_render_request` 的判斷。規劃順序如下：

1. 寫入 canonical UI truth；Role 更新摘要，Elevation 更新目前選值／可用選項。
2. 設置只屬 Presentation 的「本輪 visibility 尚未採用」標記，使受影響 member／error 投影不可使用；不儲存第二份 filter 或正式資料。
3. 呼叫原 scheduler.request **一次**。既有 before-request 同步完成 M2 升級、Pan 中斷、最新 target 保存；這步只排程，不進行巢狀繪製。
4. 讀取 scheduler 實際累積的 dirty：若已含 FULL，省略舊 scene 的來源投影／工程層重建；若不含 FULL，沿用目前 `_update_source_layer_visibility`＋已排程工程層／temporary 工作。沒有 scheduler 的尚未建立／測試替身情境沿原安全直接投影，不宣稱有待執行 FULL。
5. flush 使用當下最新 canonical truth。正常 FULL 中 `_update_source_layer_visibility`、error hits、工具 overlay、layer order、prepared finish 全保留。一般場景 partial 分支也只在必要圖層成功完成後解除過渡標記。

先 request 能看見真正合併後的 FULL（包括先前已排入的其他更新），避免自己另建一套 eligibility／promotion truth。共用外框入口仍直接呼叫原 helper；不能把 helper 全域改成延後或 no-op。O(1) index 失效可能合併，但不為省幾次清空去重構整個來源 helper。

若實作中發現原 scheduler 不能以這個順序可靠觀察有效 dirty，應停止並提出明確差異；不能讓 helper 名稱或測試替身行為反過來決定需求。

### D3：等待期間的互動同步

`after_idle` 合併更新，沒有「下一次 pointer event 前必執行」或時間上界保證。原 `_on_canvas_click` 只在有 Pan target 時先 flush，Role／Elevation pending 不一定有 target。只清 `canvas_error_source_hit_lines` 也會被 lazy error rebuild 重新填入，且 member／candidate／endpoint 入口仍可讀舊畫面。

因此採最小 visibility pending gate：

- request 前立即使舊 member 與 error hit evidence 不可用；error stamp 失效／clear，member 容器可 clear 或以 gate 拒用。候選／pending 座標與資格在純 filter 改變時沒有改，不做一律清空或全場重算。
- Canvas click／motion 與 error-hit lazy query 進入命中前共同確認：有 visibility 更新待採用時，可顯示、非 drawing、Canvas／session 仍相符，則用既有 `render_scheduler.flush()` 完成必要更新一次，再走原候選／端點／正式 member／error-source 優先序。
- 若 drawing 正在執行、不可顯示、Canvas 已失效或 rebuild 失敗，當次命中不執行；不清使用者 selection／pending／工具。lazy error rebuild 不得跳過這個 gate。
- 只在最新可用畫面與合法 hit collections 都完成後解除 pending；新 request 或 failure 不能清掉更新的 pending。使用現有 scheduler generation 與 Canvas／session identity，標記只追蹤是否已採用，不另建結果佇列。
- 不使用 `root.update()`、`update_idletasks()`、強制開窗、focus 操作或 worker Tk mutation。閒置時仍由原排程完成；點擊同步 flush 不是新的事件迴圈。

必要 hover 隱藏是小範圍安全工作，可在原 overlay 更新中處理；不得把它變回來源全場 visibility scan。其他真實 selection／panel／tree dirty bits 完整保留，純 filter 不觸發清單或明細刷新。

### D4：focus 與命中分集合保留

完整矩陣見 evidence。這裡只列會影響方案的契約：

- **focused member**：`focus_member_ids` 影響繪製樣式及定位範圍，不一般性繞過 base Role／Elevation；被篩掉的非選定 member 不因此加入 base hits。
- **selected member**：selection overlay 可跨 filter，沒有新增 base member／error hit 身分；其來源不自動全部 focus。selected CandidatePoint、候選與 pending 依既有 store／mode 合法性保留。
- **focused source**：只有既有 eligible `focus_handles` 的來源／文字可繞過 filter；不能開整個角色或同高程全部來源。解除後回原條件。
- **unresolved error source**：unresolved＋error／critical 本身不是 focus exception；實際可繪製或合法 focused 才有 error hits。excluded 已有 muted／focused 顯示政策，不因樣式或 handle 存在就可 error-hit。
- **member hits**：FULL 由新 member render 建立；一般 partial 由工程層重建。舊 prepared member_hits 缺 filter-hidden member geometry，不能當完整 canonical hit source。
- **error hits**：stamp 含 viewport transform、render generation、show_source、完整 role snapshot、focus_handles、ElevationFilter／projection signature、ReviewItems 及 result identity／fingerprint。Role 或 Elevation 都改 stamp。A 的最終 FULL 沿原完整重建；M2 finish 因非空 error hits 可再更新一次，此既有新場景工作不在本次去重範圍。
- **candidate hits**：目前選定 member 的 store points，僅受 pick_start／pick_end 的 valid_for 篩選；與 base filter 不同。最終 FULL 本來重建一次；不得為 pending 安全先額外重建一遍。
- **pending hits**：每次以最新 selection pending IDs、store 與 transform 即時計算，不是可清空重建的獨立 index。gate 之前不能用它來修改草稿；完成後保留既有端點行為。
- **association／tools**：關聯提示使用原工具資格，另外按各自高程，不能繼承 selected 跨高程例外；Waler／Column／CornerBrace 的 current plan／choice 由原 renderer 投影，不重新 planning 或 commit。

### D5：prepared facts、Pan 與生命週期

PreparedPanScene 的幾何 facts 在正式資料／座標／scale 不變時仍描述原幾何，但沒有對 filter-hidden members 的觀察。groups 有來源及當時通過 filter 的 member；`states` 是當次 renderer／filter 投影後、視域 mask 前的 state，`applied_states` 是 mask 寫入後的 bookkeeping；`flags` 只代表 group 與 viewport 相交。沒有 filter eligibility flags 或全部來源 error-hit geometry。

因此不能只重算 flags 或把 states 全設 normal。直接來源投影還可能不更新 `applied_states`；既有 `_pan_mask_coverage` 保留舊 adopted mask，避免 helper 暫時露出預載圖元。A 在 full-route 不碰舊圖，仍不得清掉保護 mask 到新 native replacement 前。`outside_items()` 只列視域外 group IDs，不驗證 role／elevation，不提供 local 授權。

visibility request 照原 before-request 中斷 active／final Pan 並取消舊 PAN 工作，必要時以保存的最新合法 target 合併 FULL|PAN。不能為 A 改 8 ms、10%／5000／4x、release policy、guard tuple 或 B2 selection guard adoption。filter FULL 後會建立新的 coverage，下一次 press 先排空 pending；coverage 充分時不另加準備 FULL。有位移 release 維持一次 final FULL。

尚未建 Preview、不可顯示或尺寸無效時，不認證完成且不使用 stale hits；沿既有 Map／Configure／open 取得最新真相再畫。hide／unmap／replacement／destroy 撤銷舊 pending 的可用性與 Canvas identity；原工具生命週期及 selection intent 保留。失敗可由正常 renderer 恢復，否則安全停止／依原生命週期延後，不安排無限 recovery。這不是修改 Resume 或 resize 功能。

### D6：驗收與回復

before／after 固定目前產品版本、同一 recognized input、Y1A source hash、canvas 1000×600、bounds／scale、filters、focus／selection／tool。低干擾 total 與診斷 counters 分開；source geometry／text 建立刪除分列，member／error／candidate hits 分集合，安全 invalidation 另列。補充 fixture 提供多高程、非空 unresolved、視野外 geometry／text、focus 與工具。一次樣本不能估 p95。

成功條件是 full-route 前段整批 source visibility 寫入消失、最小安全失效仍在、必要 FULL 及新場景所有資格正確。對一般非 prepared partial 路徑檢查未增加 FULL。對 filter→immediate Pan 分列 filter、press／first、sustained、release；對既有 B2 R1～R3 檢查零 preparation FULL 未回退。

正常 FULL reference 比較 visible native type／coords／style／layer order、member／error／candidate hit identities／geometry、selected／pending／focus／tool、viewport、清單與序列化／revision。合法 focus-only overlay 不可被當 base hit。測試 failure／hidden／destroy 時不把 partial scene 認證完成。

## 架構對齊（Architecture Alignment）

沿用 `docs/ARCHITECTURE.md` §3.6 的 DXF Presentation → Workflow → models／geometry；沒有架構改動。`dialog.py` 擁有 UI intent、互動 gate 與排程協調；`preview.py` 的 scheduler／scene／renderer 保持原責任；`preview_pan.py` 仍只保存可丟棄的平移證據；`preview_visibility.py` 消費 Workflow snapshot，不新增工程判斷。不存在 Domain→UI 或 Algorithms→UI 依賴。

Single source of truth：角色為現有 BooleanVars，Elevation 為現有 ElevationFilter，讀值來自既有 snapshot projection，選取與 pending 為 SelectionState／CandidatePointStore，工具為各自 plan／current choice。新 pending 標記只回答「目前圖面是否已採用」，不複製任何正式資料或 eligibility。摘要、Canvas state、hits、coverage 都是衍生投影。

不改 API／schema／persistence。本機 Role／Outline 偏好及 Elevation session-only 邊界不變；不增加 dependencies、migration 或 feature flag。主要預期 production 檔案僅 `dialog.py`；其他模組只作閱讀與回歸基線。

## 風險與取捨（Risks / Trade-offs）

- [等待期間畫面仍舊] 透過 gate 先同步最新畫面才操作；不可假設 idle 即時，亦不以全部 itemconfigure 補救。
- [同步點擊需等 FULL] 此成本已屬必要更新，不能為較小 handler 數字讀 stale hits；分別報告 total／Tk drain。
- [A 收益有限] 現在前段 handler 僅約十多 ms、FULL 仍主導；先消除確定浪費，不宣稱取得大部分延遲改善。
- [M1 退化或外框 helper 被延後] 按真正 dirty 分流並保留 non-FULL／Outline 回歸，不一律 FULL。
- [快速事件使 pending 被過早清除] 以現有 generation／Canvas identity 和成功採用邊界核對；合併時保留其他 dirty。
- [source style／focus drift] 保留原 renderer 與 source-exclusion 測試，不把 excluded 都當不可繪製，也不擴張 hit eligibility。
- [probe 可重現限制] Y1A seed 位於既有 tmp，原始 hash 已保存；synthetic 檢查補上缺少的 unresolved 與高程分布。證據不代表方案已實作或人工產品驗收。

## 導入與回復（Migration Plan）

本輪完成 Planning 後停止。使用者 review 並另行授權 apply 後，依 Phase 1～6 實作與測試，先完成安全 gate 與去重，再核對兩個 local gate 維持關閉；更新必要 Workflow 時序文件，最後驗證／review。無資料遷移；若失敗，回復此次 Presentation 改動至原來源投影順序與既有排程，正式資料不受影響，不調整其他已封存功能。

## 尚待確認事項

無產品 Blocking 或待決工程規則。pending 標記具體名稱、以 clear 還是 gate 拒用 member 容器屬 Implementation Choice，必須符合 D3 與 F4；實際節省延遲由實作後配對驗收回答。任何 B／C 路徑、第二套 truth 或範圍擴張都需先更新 planning 並再 review，不能藏在這些實作選擇中。
