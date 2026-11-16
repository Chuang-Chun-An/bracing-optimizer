# 實作與驗證任務

## 實作前閱讀

- **P0 現在必讀（3 項）**：本文件 §8、[design.md](design.md)「z-order attribution and refinement」、[verification.md](verification.md) 同名章節。原 B2 階段與相鄰工具工程算法可先跳過。
- **P1 實作前閱讀**：[proposal.md](proposal.md)「In Scope／Out of Scope」、design D1／D3 的 B2 guard／資源契約，再依下表選讀；[member delta](specs/dxf-review-member-selection/spec.md) R1、[local delta](specs/dxf-review-preview-local-refresh/spec.md) R2～R6。原 planning-only 階段已於使用者「請 apply」後結束；§8 為其後獨立授權的 z-order 收尾。
- **P2 需要時再讀**：main specs 的 Column lifecycle／detail、最小聚焦及清單焦點；前一 change `fix-dxf-preview-interaction-refresh` 已封存，其歷史證據可先跳過，只有重現相應風險時讀工程 repair／recognition 細節。

| 任務組 | 開始前要讀的 proposal／design／spec |
| --- | --- |
| 1 Phase 1 白箱與契約 | proposal 現況／不變事項；design 白箱矩陣、D1／D6；R1～R6 的條件與 FULL 控制案例 |
| 2 Phase 2 安全骨架 | proposal 主要流程；design D1／D3／D4；R4／R5 |
| 3 Phase 2 member | proposal member scope；design D2／D3；R1／R4／R5 |
| 4 Phase 2 candidate | proposal candidate scope；design D1／D2；R2／R4／R5 |
| 5 Phase 2 最低風險工具 | proposal tool scope；design D2／D5；R3／R5 |
| 6 整合驗收 | proposal 不變事項／Out of Scope；design D3～D6；R4～R6 |
| 7 最終 review | proposal 全部 scope；design Architecture Alignment／風險；兩份 delta 與所有任務驗證結果 |

## 階段與停止條件

本輪不得執行下列任務、改 production／tests／main specs、apply 或勾選任務；這是未來收到獨立實作授權後的依賴順序。Phase 1 建立目前產品基線與可比對契約，Phase 2 才逐類放開。每組 focused tests 通過才進下一組；member 的基礎場景／focus 等價假設若被推翻，停止並回 review，不繼續 candidate／tool。既存失敗須與本 change regression 分開，不刪測試、不降低 correctness assertion。

## 1. Phase 1：白箱矩陣與 contract tests

- [x] 1.1 對照當時工作樹重新核對 design dirty matrix 與已知 callers（`dialog.py`／`preview.py`／`controllers.py`），保留 source focus、一般 list refit、pick mode 及候選 data 更新控制案例；驗證所有 11 個 flags、NONE／不存在 SOURCE_LAYER 與直接 overlay callers 均有歸屬，若新證據推翻 R1 則停止。（R1～R5、D1）
- [x] 1.2 在測試／量測 wrapper 建立 before baseline，量 member 固定視野、idle candidate、idle pending 及控制操作的 FULL／按層 native create-delete／各類 hits rebuild／UI total；沿現有 diagnostics、`tmp/preview_interaction_refresh/measure.py` 的 UI 條件參考，不建立通用 benchmark；驗證可證明哪些現有操作每次 FULL=1、哪些早已 local，保存 fixture hash／bounds／filters／版本與樣本。（R6、D6）
- [x] 1.3 在 focused preview 測試加入正常 renderer reference 契約，重用 `tools/dxf_preview_pan_prepared_probe.py::NormalReference` 或等價獨立參考，涵蓋 source／member／candidate 畫面、native state／stacking、三類持久 hits、pending endpoints 與 detail；先在現有產品的正常 full 上通過，不把尚未實作的零 FULL 期待算成 baseline 通過。（R1～R5、D2／D4）
- [x] 1.4 建立失效邊界／正式隔離基線：candidate store 原地 rebuild、focus 清除、mode 切換、hidden／not-created、active／final Pan、Column current choice／clear／replacement；以真實 Workflow serialization 及既有 tests 證明 contract；focused baseline 結果與 R1 安全結論供進 Phase 2 前核對。（R1～R5、D1／D5）

## 2. Phase 2：先建安全整合，暫不放開局部類別

- [x] 2.1 在 `dialog.py` 加最小已完成顯示條件記錄與分類 helper，正式 snapshot／candidate 採用主動 invalidation，request／flush 均檢查合併 FULL、view／focus／mode／data 改變；暫保留原 escalation。定義成功 local 後才採用允許 guard UI 差異的接點，測 unknown caller、相同 store ID 但 data 重建、partial local、晚到 FULL 不會誤認證；selection／mode guard 不刪、press 不無條件更新。（R1～R4、D1／D3.2）
- [x] 2.2 在 `dialog.py` 建立 B2 base reuse 接點，沿用 `preview_pan.py` 的現有 facts／groups／flags／member_hits／原 base／scale／error qualification，不因 overlay IDs／state 改變使整體失效，也不完整同步 inventory。focused contract tests 驗 local 前後 base facts 等價、base states／登記仍有效、直接來源 state 投影不露預載、tag move 涵蓋新 overlays；若 overlay 實際進 culled groups 必須停止／fallback，不新增語意 mapping／scene graph／renderer mode。（R4／R5、D3.1／D3.4）
- [x] 2.3 在 `_start_canvas_pan` 接既有 scheduler flush，成功 local 的 base／overlay／hits／guard／資源驗證完成後才 begin；不加入正常 next-press FULL。測 pending／已完成 local、其他 FULL 已接手、press 無位移與一般 hover；成功 B2 preparation FULL=0、不需重按、不重複準備，未知或失敗沿原 fallback，motion／timer／release 算法不改。（R4／R6、D3.2）
- [x] 2.4 在 `preview.py`／`dialog.py` 僅補必要的 overlay 清理／登記與既有層序恢復，保留 temporary pending line ownership；測候選／association 的刪建、reverse indexes、重複 clear 與其他工具／axis stacking。以上骨架接線通過 focused tests 後才放開 member。（R5、D4）
- [x] 2.5 在 `dialog.py` 以 live Canvas N／現有 base groups G／正常可見 V 建立最小 resource qualification（normal_count=N-G+V），不用舊 item_ids 作完整 inventory；測 5000 與 4x 等號允許、各自超界拒絕、候選較多、未知計數／stale registration 及不增 items 的有效資格沿用。驗證失敗不採用 B2、走原 FULL／一般場景 fallback，不改數值或新增完整 overlay 同步／每 motion ratio 政策；focused 通過後才進 §3。（R4／R6、D3.3）

## 3. Phase 2：先只放開 Member selection

- [x] 3.1 僅對 R1 的固定視野、idle、穩定 focus／正式場景 member 改選取消 M2 強制 FULL，在 `dialog.py` 重用候選／selection／temporary 局部函式及必要 UI 同步，沿同一正常內容範圍計算更新角落縮放資訊；驗證遠端候選點／最小選取提示影響範圍時讀值仍等價、source／engineering native IDs 保留，member／error hits 不 rebuild，候選只換新 component，正常 reference 等價且 FULL=0。（R1／R5、D1／D2）
- [x] 3.2 緊接新增 mouse／programmatic A→B、same no-op、rapid A→B→C 與 coalesced candidate／detail tests；保留一般 list refit、focus 清除、hidden／not-created 控制；驗證明細去重、候選內容、焦點及最新定位，不以移除既有 FULL 控制 assertion 讓測試通過。（R1、D2）
- [x] 3.3 測 member local 後未 flush／已 flush 立即 Pan：base facts 保留、candidate／association IDs 可變、以現有 tag move／hit delta 前進，coverage／資源成立時 preparation FULL=0、release FULL=1；另測 coverage／live resource／guard 失敗 fallback，local→zoom／formal mutation 不多 recovery FULL，保留 full／resize／replacement。跑 `test_dxf_preview_interaction_refresh`、`test_dxf_preview_pan`／`prepared` focused tests，驗 mask／hits／層序／正式隔離；來源／membership 等價不成立則停止，不能繼續 §4。（R1／R4～R6、D3／D6）

## 4. Phase 2：Member 通過後才放開 Candidate selection

- [x] 4.1 僅對 R2 的同構件 idle 既有點取消 M2 強制 FULL，保留候選 base items／hits，更新標記、列／detail／必要 temporary；測 canvas／candidate tree／programmatic 高亮切換與 same no-op，FULL=0、candidate-layer rebuild=0、正常 reference 等價。（R2／R5、D2）
- [x] 4.2 加 candidate data 重建／移除／座標與 valid_for 改變、pick begin／cancel／complete、recenter、同輪正式 mutation 的反例；驗證保留必要 FULL、hidden／removed／invalid_for 不可 hit，且相同 store identity 不能穿過 gate。（R2／R5、D1）
- [x] 4.3 測 candidate local 後立即 Pan 保留 base facts／candidate base items／hits，marker 改變不要求 prepared overlay 同步；正常 preparation FULL=0、release FULL=1，guard mismatch／coverage／resource 失敗仍 fallback，local→zoom／formal mutation 不加 recovery FULL。保留 full／replacement／hide-reopen，跑本類 focused tests 及 member 已完成 tests，通過才進 §5。（R2／R4～R6、D3）

## 5. Phase 2：最後只放開最低風險的 idle pending 工具更新

- [x] 5.1 在 `dialog.py` 僅讓前後均 idle 的 pending swap／restore／cancel 及對應 temporary／selection 提示走 local；測每個操作必要提示／detail／endpoint hits 正確、FULL=0、正式端點／資料不變，從 pick 退出與 apply 控制仍 FULL。（R3／R5、D2／D5）
- [x] 5.2 測 member 關聯提示 A→B replacement、temporary line 與其他工具同時存在、idle pending 後 immediate Pan／cancel 後 full；驗證 B2 base／guard／資源成立時 press 不額外 FULL、release 仍一次，無 stale ID／hit、層序與 normal full 等價，不誤刪 Column／Waler／CornerBrace overlays。（R3～R5、D3／D4）
- [x] 5.3 對 Column 原 lifecycle 做完整相容性回歸：current choice second／both／requires_review、重複 clear、hide／reopen、replacement、apply／withdraw／cancel／destroy；Waler／CornerBrace 跑既有 preview／clear／apply 與 Pan 相容 tests；不新增其局部政策或工程算法。驗證正式 mutation 只從原 Workflow 入口發生。（R5、D5）

## 6. 整合、失敗注入與效能驗收

- [x] 6.1 在 preview／prepared focused tests 覆蓋 local 前後 base facts 等價、overlay inventory 可不同、既有 tag move 不讀準備清冊、正常 immediate Pan 無額外 FULL 與 release 一次；另驗 ready／unavailable／coverage 不足、live budget／ratio 等號與超界、unknown resource／registration、active／final 合併、真正 guard mismatch／late callback。保留 full／zoom／formal mutation／resize／replacement／hide／reopen／destroy，正常 FULL reference 畫面／hits／detail 等價、zoom／formal 更新無 recovery FULL、普通 hover 無新成本。（R4／R5、D3）
- [x] 6.2 注入 local overlay／hits／登記／resource 檢查及必要 FULL 準備失敗，驗證不採用新 guard／partial stamp／coverage，不讓 mode／focus／visibility／candidate data／formal mutation 被 guard refresh 掩蓋；正常 full 可恢復時只作必要重建，hidden 延後、destroy 無 widget 呼叫，持續失敗不無限重試且不使用部分 hits；以真實正式序列化核對無工程副作用。（R4／R5、D3／D6）
- [x] 6.3 以 §1 相同 Y1A 條件及實際 UI 重測 member／candidate／idle pending，同時列 local-only A→B→C（selection FULL=0）及 immediate Pan→release（coverage／resource 成立時 press preparation FULL=0、持續段原 M2、release FULL=1、整段 FULL=1）。保留 refit／pick 控制及全部 coverage／resource／guard fallback 樣本、頻率／原因／時間，不排除失敗案例；保存 total、live N／normal_count、native create-delete、overlay／各類 hit rebuild，核對選取 1→0、base create-delete=0 與 zoom／formal 更新無 recovery FULL。未量測或未達目標如實記限制。（R6、D3.3／D6）
- [x] 6.4 執行 final regression：design「測試與驗收」列出的 preview／interaction／visibility／elevation／layout／Workflow／repair suites 及 `tests/test_dxf_module_boundaries.py`；記錄完整命令、passed／failed／skipped 與 Tk 可用性。只有新變更／新失敗才擴大，不刪測試或降低 assertion。（R1～R6、D6）

## 7. 文件與最終 OpenSpec implementation verification

- [x] 7.1 對照實作確認是否需在 `docs/ARCHITECTURE.md`／`docs/WORKFLOW.md` 補 base coverage／overlay 權限與 guard 採用說明；若正式 owner／工程 truth 未變，記錄無須更新 Domain／Solver 的理由。本項僅為未來獨立實作階段的文件評估，本輪禁止改 docs。核對 member delta 僅將 FULL 條款條件化，保留全部 detail／Column 契約；不修改其他 active／archive changes。（R1／R4／R5、Architecture Alignment）
- [x] 7.2 逐 requirement／scenario 做 OpenSpec implementation verification，對照 proposal scope、design D1～D6、tasks 測試證據與 R1～R6；執行 `openspec validate reduce-dxf-preview-selection-full-redraws --strict`，回報限制、未完成／Blocking 及無關修改檢查。只有實際驗證完成的任務才勾選，不自動同步 main specs 或 archive。（R1～R6）

## 8. z-order attribution and refinement（2026-11-16 授權收尾）

原 24 項 B2 任務保持完成；本組沿 design 的同名 implementation note 及 R2～R6，不另開 change。

- [x] 8.1 僅在有效 R2／R3 local 且 helper 證明只修改既有圖元屬性時略過全層 restore；結構變動／未知結果及其他路徑保留安全排序，不改任一 B2 safety contract。
- [x] 8.2 補 native stacking focused tests：candidate、swap／restore／changed cancel 的零 restore、hits／coverage／immediate Pan／release；association／temporary 增刪、candidate replacement、Canvas replacement、fallback FULL 與重疊／工具共存控制。
- [x] 8.3 同條件 Y1A before／after 至少三輪、每類每輪十次有效變更，保存全部 total／flush／residual、restore／raise／FULL、native 建刪、hit rebuild 與 correctness reference。
- [x] 8.4 執行指定 regression、strict validation 與 implementation verification；分開保存原 B2、唯讀歸因與最終 refinement 證據。確認無 Blocking，回報 archive 建議但不自動 archive，不再優化其他 Preview 路徑。
