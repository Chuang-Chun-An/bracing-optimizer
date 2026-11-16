# DXF Preview 互動刷新設計

## 閱讀導航

- P0 現在必讀：方案摘要、決策對照、D1～D3；先跳過量測細節。
- P1 實作前閱讀：白箱確認及 caller 表、Architecture Alignment、風險；對照三份 delta spec R1～R3。
- P2 需要時再讀：驗證策略與遷移；tmp/preview_readonly_audit_20261114/probe.py、supplement.py、overlay_contract.py 是舊證據，非正式規則。

## 方案摘要

沿 proposal 的三條流程，分別集中 cursor 到既有 owner、辨識同步完成的 selection 明細以省略同輪完整刷新，以及讓 overlay 直接讀取當前工具選項。所有新增 runtime state 均位於 dialog；正式 plan、工程與提交仍由原 Workflow 負責。

## 決策對照

| 決策 | 原因／選擇 | 拒絕方案 | Spec／task |
| --- | --- | --- | --- |
| D1 統一 cursor | hover 使用 _set_preview_cursor，owner cget 相同即 no-op | Canvas 反覆 configure、cursor timer／cache framework | R1；§2 |
| D2 只抑制已完成 selection | 單輪完成標記，保留 mutation 與 candidate 路徑 | 全刪 flush-time refresh、panel cache、第二份 selection | R2；§3 |
| D3 當前草稿重建 | dialog 保存原選項 StringVar，clear 同步索引，draw 重用原座標投影 | 以初始 plan 重設選項、呼叫 apply、重構 renderer | R3；§4 |

## 背景與白箱確認

本次檢視工作樹的 current code，不以 HEAD 覆蓋既有未提交修改。動機見 proposal「Why」。

### Cursor production callers

_create_preview_canvas 建立 Frame(cursor=crosshair) 與 Canvas(cursor="")；_on_canvas_motion 是唯一直接覆寫 Preview Canvas cursor 的一般 production caller，候選／端點／唯一 error source 為 hand2，其餘包含一般 member 為 crosshair。_set_preview_cursor 供 pan press、release、interrupt、pan fallback 使用，正常選擇專用 Frame，injected canvas 保留原 fallback。leave 只清 hover state；工具模式沿現有 hit 規則，不另指定 cursor。_convert_preview 的 watch 是主 Review window，不是 Preview Canvas，保持原狀。

### _update_selected_member_panel 全部 production callers

| Caller | 為何需要／state 變化 | 同輪重複與最終責任 | 可否 no-op |
| --- | --- | --- | --- |
| _refresh_result_views | result／engineering／coordinate 重算與 UI projection，可改正式 state | 保留同步完整更新及 candidate rebuild 選擇；清除 selection 完成標記，不假設 flush 重複安全 | 否 |
| _on_source_exclusion_action | 待排除標記變化，非 selection-only；更新來源工具／問題狀態 | 保留同步更新 rebuild_candidates=False | 否 |
| _discard_pending_source_exclusions | 排除草稿撤銷，非 selection-only | 保留同步更新 rebuild_candidates=False | 否 |
| _select_unresolved_review_item | 換來源、清 selection、來源 detail | 保留同步完整更新；本次不擴大其去重範圍 | 否 |
| _select_member | mouse、list、programmatic member selection；未改 engineering | 保留立即完整更新、候選與工具入口；記錄此輪已完成 | 未 changed 且未 review_changed 原本即不呼叫 |
| _flush_render_updates 的 COMPONENT_SELECTION | selection overlay 完成；也可能來自 result mutation／其他程式路徑 | 僅與上列 _select_member 相同且工程 revision 未變時跳過完整 panel；其他情況保留 | 只抑制已確認的 selection duplicate |

candidate／tool dirty 原本走 candidate rows／detail，visibility／rebuild 本身不代表正式 detail 改變。not-created／hidden 的同步 selection 仍更新 detail，不依賴畫布是否存在。programmatic/list 均經 _select_member。沒有其他 production caller。

### Column lifecycle 與 owner

column_repair_plan 是 Workflow 回傳、固定 subject 的 plan。使用者尚未採用的 radio 選項原本只存在 _open_column_association_repair 區域 choice StringVar；plan.selected_strut_ids 是已有決策，不能拿來重設使用者 draft。正式決策仍由 review_workflow 擁有。

_draw_column_repair_overlay 透過 renderer.create_line("temporary_overlay") 登記 PreviewScene.temporary_line_items，沒有 component／candidate registration。clear 原本只 canvas.delete，會留下 list。renderer.clear 在 FULL_SCENE 清全部 native／scene；目前會重畫 waler 與 corner brace 提示但漏掉 column。replacement 重設 scene，需先清舊 IDs，避免不同 Canvas ID 碰撞。取消／apply／withdraw 經 _close_column_association_repair；hide／unmap／destroy 要清 runtime overlay 而不取消 draft。

## 目標與非目標

只修 R1～R3；不更動 renderer 架構、Pan 準備／收尾算法、render dirty 分類或排程。共用 temporary_overlay 不能整層刪除，避免刪到其他工具。

## 決策

### D1：以目前 owner 的值判斷 cursor no-op

_on_canvas_motion 改用既有 _set_preview_cursor。入口每次解析目前 Canvas 的 owner；若 owner 支援 cget 且已是 requested cursor，即返回。保留無 cget 的 injected test canvas fallback，不新增 cursor 記憶副本。正常 Canvas 從建立起維持空 cursor，replacement 自動使用新 Frame。pan、leave、release 及工具的既有可見規則不變。

### D2：單輪同步刷新標記

_select_member 真正同步 panel 後，若 panel 存在，記錄目前 member ID、review key 與 workflow revision 的輕量完成標記；這是完成 provenance，不保存 detail 或另一份 selection。下一輪 flush 消費並清除標記，只有與當前三項相同才略過 COMPONENT_SELECTION 的完整 panel refresh。候選／detail dirty 仍走輕量 candidate rows／detail 更新，故合併 candidate／tool／hover 不會保留舊內容。

正式 result projection 的 _refresh_result_views 主動使標記失效；workflow revision 改變也失效。沒有標記的 flush 保留原完整刷新，包含直接 controller caller 與 mutation。rapid selection 立即刷新每個實際選取，最後標記對應最新者；same-member 原本 no-op 不新增刷新。拒絕永久 signature cache、移除所有 flush refresh、刪除 COMPONENT_SELECTION 或取消 FULL_SCENE。

### D3：clear／rebuild 僅處理顯示投影

將同一 choice StringVar 掛到 dialog.column_repair_choice_var；radio、apply 與 rebuild 讀相同變數，不再建立第二份草稿。新增小型 refresh helper：tool window／plan／choice 存在且畫布 displayable 時，讀 current plan 與 choice；requires_review 沿原 plan.selected_strut_ids 的 disabled 選項語意。否則只清圖，不提交或重規劃。

clear 刪除自身 native IDs、從 temporary_line_items 移除並防禦性 pop 對應 reverse indexes、清 references；不刪整個 temporary layer。replacement 在切換 canvas／scene 前清舊 references；FULL_SCENE 清空後重設自身 item list，在 transform／其他 overlays 準備後重畫 column、再完成既有 pan preparation（不改其策略）。hide／unmap／destroy 清圖；reopen Map 正常 full rebuild 時從同一 draft 恢復。工具 close 清 plan／choice，後續 render 不復活。

## Architecture Alignment

沿用 docs/ARCHITECTURE.md §3.1／3.6：dialog Presentation 擁有 interaction／temporary draft，PreviewScene 只存 view item indexes，Workflow 擁有正式 Review 與 commit／withdraw。依賴方向不變；不新增工程規則、Solver 政策、認知或持久化 owner。這是既有架構的修正，沒有新的長期架構決策，無須更新 Domain／Architecture／Solver／Workflow 文件。

## 風險與取捨

- coalesced mutation 被錯誤抑制 → revision 比較加 result refresh 主動 invalidation；測試 selection 後 mutation、candidate/tool 合併與無標記 flush。
- deleted IDs 留在 scene 或 replacement 指向新 Canvas ID → 切換前清除；測試所有對應索引、重複 clear 與其他工具項目保留。
- hidden canvas／destroy 的 TclError → 使用原 displayability／TclError guard，保留草稿而不在不可見畫布畫圖。
- native 時間受 desktop 排程影響 → 同一 Y1A fixture、hash、1000×600 canvas、bounds、filters 做前後量測，報中位數與 count；不把牆鐘數字作硬性測試。

## 驗證策略

先保留 before production 快照及 focused Y1A baseline，再逐組實作／測試。cursor 測 blank、member、candidate、endpoint、唯一 error、pan、leave、tool、replacement／reopen 與 native configure counts。detail 同時驗完整刷新 count 與最終內容、候選列；overlay 驗 current choice、native／scene 一致、clear 冪等、FULL_SCENE、replacement、hide/reopen、apply/cancel/destroy 及正式 state 不變。focused 通過後執行相鄰 DXF regression、boundary tests；不重跑整套 Pan benchmark，不開新效能研究。

## 遷移與回退

無依賴、API、schema 或 persistence migration。僅在目前工作樹最小修改 production file，保留任務開始前快照；回退時只撤本 change 差異，不覆蓋使用者既有變更。不自動 archive。
