# 角色／高程刷新實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal](proposal.md) 摘要／範圍、[design](design.md) D1～D3、下列「實作前閱讀」與 Phase 2。本輪只建立任務，**未授權執行或勾選**。
- **P1 實作前閱讀**：開始各組時依下表讀對應 design Decision 與 [delta spec](specs/dxf-review-layer-visibility/spec.md) Requirement；實作前需使用者 review 並另行授權 apply。
- **P2 需要時再讀**：[白箱證據](evidence/analysis.md) 原始量測／完整矩陣及既有 main spec 的具體 focus／tools scenarios；Solver／辨識／schema 可先跳過。

## 實作前閱讀

| Task group | Proposal | Design | Delta requirement／證據 |
| --- | --- | --- | --- |
| Phase 1 基線契約 | 現況與目標、不變事項 | D1、D4 | F1／F2／F5；兩份矩陣與 hit contracts |
| Phase 2 最小去重 | 主要流程、In Scope | D2、D3、D4 | F3／F4／F1／F2；pre-FULL counters |
| Phase 3 Role gate | 決策狀態 | D1 Role 表、D5 | F1／F5；Role V1～V3 |
| Phase 4 Elevation gate | 決策狀態 | D1 Elevation 表、D4、D5 | F2／F5；Elevation V1～V3 |
| Phase 5 Pan／生命週期 | 不變事項、Out of Scope | D3～D5 | F4／F6；既有 B2 R4／R5、Pan 中斷 |
| Phase 6 效能與驗證 | Impact、重新評估條件 | D6、架構對齊、風險 | F1～F7；既有基線與正常 FULL reference |

Phase 1 已有本輪白箱證據；任務要求把具體契約落成可重現的實作驗證，不是重新進行泛用 repository 探索。Phase 3／4 的 local gates **各自關閉**；完成 gate 任務表示證實保留 FULL／既有 partial，並非開發新 local path。若要改為 B／C，先停止，更新 planning 並取得新的 review 決策。

## 1. Phase 1：基線與 eligibility 契約

- [x] 1.1 在 `tests/test_dxf_preview_visibility.py`、`tests/test_dxf_preview_elevation_filter.py`／GUI fixture 建立 Role 與 Elevation 分開的正常 FULL reference 契約案例；驗證兩組 Waler、source geometry／text、reference roles、selected／focus、association／hover 的 F1／F2 結果，沿用 evidence 矩陣，不新推導工程規則。（D1／D4；F1／F2）
- [x] 1.2 在 prepared／interaction 測試建立 handler 返回但尚未 idle flush 的受控事件案例，以及 missing-native member／filter-hidden states 的具體反例；驗證舊 member／error／candidate／pending evidence 不可被當完成畫面，且 Class V3 仍 FULL。（D3／D5；F4／F5）
- [x] 1.3 保存在相同 Y1A source／recognized input hash、canvas、bounds、filter 與各 focus／tool 狀態的實作前基線；分開低干擾時間與 counters，記錄 source text／geometry create／delete、hits 及 Tk drain，fixture 缺少 unresolved 時沿用 synthetic 補驗。（D6；F7）

## 2. Phase 2：先做最小 duplicate-work elimination

- [x] 2.1 在 `dxf_import/dialog.py` 的 Role／Elevation handlers 與 render completion 協調最小 visibility-pending 狀態及受影響 hit 失效；驗證不複製 filter truth、不清 selection／pending／tool、不觸發清單／明細、no-op 不新增工作，失敗不認證完成。（D3／D4；F1／F2／F4）
- [x] 2.2 在 Canvas click／motion、error-hit lazy query 的命中入口接上 D3 同步邊界；以現有 scheduler flush 完成最新畫面再執行原優先序，drawing／hidden／destroy／failure 時安全不命中；新增對應 before-idle 點擊／hover／endpoint 測試，驗證不使用 stale hits、不建立巢狀事件迴圈。（D3；F4）
- [x] 2.3 調整 Role／Elevation 的排程與來源投影先後，以原 scheduler 有效 dirty 決定是否跳過舊 scene helper，保留正常 FULL 所有最終工作及 non-FULL 原路徑；用 counters 驗證 full-route 前段 1,115 類整批寫入消失，純切換正常只一次 FULL。（D2；F3／F5）
- [x] 2.4 加入角色批次／連續切換、高程 all／unset／exact、同輪真實 selection／formal-update dirty 合併測試；驗證只有最終 filter 被採用、其他真實工作不遺失或重複、無差異操作沿原 no-op。（D2／D3；F1～F4）
- [x] 2.5 對共用 `_update_source_layer_visibility` 執行 Outline 開關、eligible focus、excluded muted／pending source style 的近端回歸；驗證外框原更新未被延後且未擴張資格，不把它納入效能優化。（D2／D4；F3）

## 3. Phase 3：Role local 的獨立 gate（維持關閉）

- [x] 3.1 以 prepared Role on→off→on 測試證明 filter-hidden engineering member／label 可缺 native／hit evidence，不能只憑 source native 開 local；驗證保留必要 FULL、focus-only 不變 base、Waler 分組獨立，且 non-prepared 原 partial 不被強制 FULL。（D1 Role／D5；F1／F5）
- [x] 3.2 在實作驗證記錄 Role gate=closed、Strategy A 的實際適用分流與 V1／V2 證據限制；驗證沒有 visibility guard adoption、新 role-aware prepared truth 或 selection B2 放寬；若發現需要 B／C，停止並先更新 planning，不在本 task 實作。（D1；F5）

## 4. Phase 4：Elevation local 的獨立 gate（維持關閉）

- [x] 4.1 以不同有效高程、unset／真實零、shared source／qualified candidate、跨高程 selected／focus／association 的 fixture，驗證新 filter 缺 native／states／hit evidence 時完整更新；原一般場景 partial 保持，不能因 Role gate 或 native 存在放行。（D1 Elevation／D4／D5；F2／F5）
- [x] 4.2 在實作驗證記錄 Elevation gate=closed 與 Strategy A 的獨立理由；驗證 Role／Outline／高程選項保存邊界不變，不新增 assignment／來源推斷或高程 guard adoption；要開 B／C 先停止並更新 planning。（D1；F2／F5）

## 5. Phase 5：Pan、生命週期與 fallback

- [x] 5.1 在既有 prepared／Pan interaction 測試涵蓋 active／final Pan 中 Role／Elevation request、待 motion 與 filter→immediate Pan；驗證保留最新 target、舊 timer／重複 release 失效，filter FULL 後沒有額外 preparation FULL，有位移 release final FULL 及所有參數不變。（D5；F6）
- [x] 5.2 執行既有 member／candidate／pending B2 local→Pan、R2／R3 z-order、cursor parent ownership 與 Column current choice 相關測試；驗證原 local guard／資源資格及無準備 FULL 未回退，Waler／CornerBrace 暫時提示不誤刪。（D4／D5；F1／F2／F6）
- [x] 5.3 在 GUI／layout 測試涵蓋 not-created、hidden／unmapped、無效尺寸、reopen、Canvas replacement／destroy 與 rendering failure；驗證無 stale hit、無自動恢復或搶焦點、合法工具草稿保留且不無限 retry。（D3／D5；F4／F6）
- [x] 5.4 在 prepared 測試確認直接 source 投影與等待 replacement 都不外露 outside items，filter FULL 重新建立 states／flags／member hits，清除 dormant DesignZone layer；驗證不放寬 10%／5000／4x，不增加全場 overlay inventory 或新 scene graph。（D5；F5／F6）

## 6. Phase 6：效能、回歸與實作驗證

- [x] 6.1 重跑與 1.3 配對的 Role／Elevation samples，分列 handler／FULL renderer／Tk drain／total、FULL／pre-FULL itemconfigure、source geometry／text／engineering create／delete、各 hit rebuild 及 invalidation，另列 filter→Pan 各階段；核對前段整批寫入消失、圖面／selection／focus／tool／formal equivalence，公布剩餘延遲，不承諾固定 <50 ms。（D6；F7）
- [x] 6.2 完成最接近的 visibility／elevation filter／elevation GUI、prepared／pan／interaction／local-refresh、source exclusion 顯示與 error-hit、Review layout／focus 回歸；依實際變更範圍執行必要 boundary checks，保留失敗／fallback 樣本並記錄 command、count、結果，不刪測試或降低 assertion。（D4～D6；F1～F7）
- [x] 6.3 實作驗證通過後只更新 `docs/WORKFLOW.md` 相關刷新時序及必要閱讀導航；檢查 Architecture／Domain／Solver truth 未變、不修改其文件，若出現真實新增決策先回報並更新 planning。（架構對齊；F1／F2／F6）
- [x] 6.4 執行 `openspec validate optimize-dxf-preview-visibility-refresh --strict`、OpenSpec implementation verification 與 scope／diff review，逐項對照 proposal、F1～F7／scenarios、D1～D6 及 tasks；記錄正常 reference、測試、效能限制及 gate 結論後交使用者 review，不自動 sync／archive。（D6；F1～F7）

## ??????

20?????????????? [verification.md](verification.md) ? [performance-report.md](performance-report.md)???????369???368???1???diagnostic inventory failure??2?????formal-update?????W1??????????????????????archive????sync main specs??archive?
