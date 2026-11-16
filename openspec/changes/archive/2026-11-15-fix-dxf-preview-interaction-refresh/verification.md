# 實作驗證與完成回報

## 閱讀導航

- P0 現在必讀：「完成回報」第 1、12～20 項；優先確認結果、數字與已知失敗。
- P1 實作前閱讀／review：「完成回報」第 2～9 項、下方「Scenario 對照」；設計詳見 design.md D1～D3。
- P2 需要時再讀：tmp/preview_interaction_refresh/ 下的原始 JSON、log、production.diff；其餘 Pan 效能研究及 Solver 規格可先跳過。

## 驗證狀態

實作與驗證已完成。Focused 17/17 通過；23 組較廣檢查共 532 tests，530 通過、1 failure、1 error、0 skipped。後兩項已確認在任務前狀態同樣發生，詳第 18 項；不可把此次較廣檢查描述為全綠。無本次需求的產品或實作 Blocking，不 archive。

## 完成回報

### 1. Change ID

`fix-dxf-preview-interaction-refresh`，spec-driven workflow。已建立 proposal、design、3 份 delta specs、tasks。依附件明確授權，planning strict validation 後接續 apply。不 archive。

### 2. 白箱確認

hover 的 _on_canvas_motion 是唯一直接覆寫 Preview Canvas cursor 的一般 production caller；pan 原本已經由 _set_preview_cursor 使用 parent Frame。明細共有 6 個 production callers，_select_member 同步刷新與 COMPONENT_SELECTION flush 構成確定重複。Column overlay 由 temporary_overlay 登記到 PreviewScene.temporary_line_items，原 clear 只刪 native IDs；FULL_SCENE 原本漏掉 column 的恢復。完整 caller／owner 證據見 design.md「白箱確認」。

### 3. Cursor ownership 最終設計

專用 _preview_canvas_frame 擁有 cursor；正常 Canvas cursor 維持空值繼承。hover 與 pan 共同使用 _set_preview_cursor，每次解析當前 owner 並以 cget 比較，相同要求 no-op。無 timer、使用者設定或 cursor cache framework；既有 injected view fallback 保留。

### 4. 明細各 caller 的最終責任

| Caller | 最終責任 |
| --- | --- |
| _refresh_result_views | 清除 selection 完成標記；保留正式 result／member／coordinate projection 的同步完整刷新 |
| _on_source_exclusion_action | 保留來源排除草稿改變後的工具／問題／明細更新 |
| _discard_pending_source_exclusions | 保留捨棄排除草稿後的完整明細更新 |
| _select_unresolved_review_item | 保留待修／排除來源的同步完整刷新，不擴大本次去重 |
| _select_member | 保留立即完整刷新，記錄此選取已完成；same-member no-op 沿舊規則 |
| _flush_render_updates | 僅略過與同步 selection 相同 member、review key、workflow revision 的完整刷新；無標記／mutation 仍刷新；candidate rows/detail 繼續更新 |

### 5. 被抑制的 duplicate

只抑制 _select_member 已同步更新後，同輪 COMPONENT_SELECTION flush 的第二次相同 _update_selected_member_panel(rebuild_candidates=False)。標記在下一輪 flush 消費，沒有 panel cache、另一份 selected-member state 或 transaction framework。工程 revision 改變及 _refresh_result_views 會使標記失效；合併 candidate／tool 仍更新候選內容。

### 6. Column draft 正式 owner

Presentation dialog.column_repair_plan 保存 Workflow 提供的固定 subject plan；dialog.column_repair_choice_var 保存使用者尚未採用的目前 radio 選項。radio／trace／apply／rebuild 使用同一 StringVar，沒有選項副本。正式人工決策與工程資料 owner 仍為 DXFReviewWorkflow。

### 7. Overlay clear／rebuild contract

clear 只刪本工具 native IDs，從 scene.temporary_line_items 移除、清掉對應 reverse indexes 及 runtime list，已刪／重複 clear 安全且不刪其他工具。replacement 切換前清舊 IDs；FULL_SCENE 在現有 transform 與圖層重建後、pan preparation 完成前，從目前 plan／choice 重畫。hidden／unmap／destroy 清圖；reopen Map 沿現有 full rebuild 恢復。工具 close／成功 apply／withdraw 清 plan 與 choice。重建不呼叫 replanning、commit 或 cancel，不改正式 geometry、dirty、selection 或 identity。

### 8. 修改 production files

只有 `dxf_import/dialog.py`；相對任務開始的工作樹快照新增 60 行、移除 16 行。未用 HEAD 覆蓋使用者既有修改。`preview.py`、`preview_pan.py`、controllers、recognition、Solver、schema／persistence 未修改；比對檔為 tmp/preview_interaction_refresh/production.diff。

### 9. 修改 tests

新增 `tests/test_dxf_preview_interaction_refresh.py`，17 個 focused tests；原有 tests 不刪除、不降低 assertion。測試使用 native Tk、真實小型 Review workflow／widget 內容及既有 native Pan fixture。

### 10. Focused tests

17/17 通過，0 skipped。涵蓋 3 個 cursor tests、8 個 member detail tests、6 個 Column overlay tests。member 不僅驗 count，也將最終 label、engineering widgets、candidate detail 與候選列和強制完整 projection 比對；另驗真實高程 mutation。Column 驗繪圖屬性、native／scene IDs、目前 choice、plan／result／selection snapshot 及 apply／withdraw 實際按鈕。

執行：`.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_dxf_preview_interaction_refresh.py -v`。在 sandbox 內無法載入 Tcl init.tcl；在已允許的原生 Windows 環境測試，Python 3.12.6、Tk 8.6.13。

### 11. Regression tests

執行 tmp/preview_interaction_refresh/run_regression.py，涵蓋 23 個直接相關的 view／workflow／source exclusion／double support／GUI／boundary suites，共 532 tests（含 17 focused tests），530 通過、1 failure、1 error、0 skipped。21 組全綠；Review items 49/50 通過，DXF boundary 12/13 通過。Application/Domain boundary 11/11、Presentation boundary 3/3 通過。逐組及總數以 tmp/preview_interaction_refresh/regression.json 與 regression.log 為準；已知問題見第 18 項。沒有執行全 repository tests 或整套 Pan benchmark。

### 12. Hover 修正前後

相同 Y1A SHA-256 `c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`，Canvas 1000×600，所有角色可見、全部高程、source 開啟，137 members／982 geometry／68 texts。bounds 與 read-only audit 相同；前後 environment JSON 完全一致。每種 hover 各 18 個樣本，中位數如下（各欄分別取中位數，因此不要求相加精確相等）。

| Hover | Handler ms 前→後 | Tk drain ms 前→後 | Total ms 前→後 | 每次 Canvas cursor configure 前→後 |
| --- | --- | --- | --- | --- |
| blank | 1.415 → 1.397 | 84.133 → 0.899 | 85.490 → 2.515 | 1 → 0 |
| member | 0.601 → 0.553 | 82.087 → 0.711 | 82.852 → 1.278 | 1 → 0 |

after 所有穩定 hover 的 parent cursor configure 也為 0，Canvas cursor 為空、parent 為 crosshair。主要收益在消除 Tk drain 中的 Canvas 重新顯示；不把牆鐘時間當跨電腦保證。

### 13. Selection 修正前後

相同兩個 members 交替選取、各 6 個樣本的中位數：handler 239.241 → 295.559 ms；Tk drain 902.796 → 755.667 ms；total 1138.622 → 1043.822 ms。完整 member detail refresh 2 → 1 次。handler 沒有量到加速；本次確定收益是 duplicate 消失，牆鐘總時間只作本機量測。前後所有 selection 最終 member label 相同；focused tests 額外驗完整可見明細／候選內容。

### 14. FULL_SCENE count

沒有意外改變。前後各 6 次 selection，每次皆 1 次 FULL_SCENE，總計各 6 次；blank/member hover 皆 0。未取消 selection 或 release 的 FULL_SCENE。

### 15. Repair overlay correctness

6 個 native tests 通過：目前 choice 從 first 改為 second／both 後，FULL_SCENE 與 replacement／reopen 的線色、線寬、dash、座標一致；舊 native／scene IDs 清除，repeated clear 安全且其他 temporary items 保留。M2 prepared full scene 包含重建的 overlay IDs，未改 prepared 策略。requires_review 沿原 disabled 決策顯示。apply／withdraw 只在按原按鈕時呼叫一次 Workflow；cancel／重建不提交或撤銷。Preview destroy 清 runtime，Review destroy 關閉工具。此組使用既有 native fixture 加最小合成 column/plan，不宣稱是真實 Y29 overlay 量測。

### 16. Strict OpenSpec validation

planning 完成且尚未改 production 時已執行並通過 `openspec validate fix-dxf-preview-interaction-refresh --strict`；實作後再執行亦通過。

### 17. Implementation verification

按 openspec-verify-change 對照 completeness／correctness／coherence：3 requirements、15 scenarios 均有 production 路徑及 focused／regression evidence，詳下表。設計 D1～D3 與實作一致；沒有新增工程規則、依賴方向、正式 Workflow 或 schema truth，故未改長期文件。最終 task 與驗證數字見「最終驗證」。

### 18. Regression 與已知失敗

有兩項既有檢查問題，均已用任務前 dialog 內容代入檔案讀取，與 after 分別重跑確認同樣結果：

- `ReviewProjectionTests.test_diagnostic_code_inventory_has_one_explicit_description_source`：producer inventory 多出 `WALER_CONTACT_GEOMETRY_POLICY`。其掃描 paths 不含 dialog.py，均未被本 change 修改；before/after 都是相同 extra code、1 failure、0 errors。證據：tmp/preview_interaction_refresh/catalog-baseline.json、catalog-before.log、catalog-after.log。
- `DXFModuleBoundaryTests.test_repository_uses_owner_modules_instead_of_package_root`：掃描全 repository 的 *.py 時，在既有 `tmp/y1a_waler_diagnosis/probe_review.py` 第一行遇到 UTF-8 BOM（U+FEFF），ast.parse 失敗。before/after 皆在相同檔案得到 1 error。證據：tmp/preview_interaction_refresh/boundary-baseline.json、boundary-before.log、boundary-after.log。此全 repository 檢查因既有檔案無法完成；不能宣稱全 repository imports 已驗證。

未觀察到本次新增 regression。沒有修改 catalog／recognition、清除無關 tmp scripts 或放寬 assertion；較廣 test run 仍非全綠。

### 19. Blocking

無本次需求的產品或實作 Blocking。既有 inventory failure 與 repository scan BOM error 需獨立 follow-up，不能宣稱 repository 完全通過或可無條件 archive。本次依要求不 archive。

### 20. 保留後續項目

保留 proposal「Out of Scope」全部項目：M1/M2 及各 Pan 常數／coverage／guarded rebuild／release／viewport-hit 政策、局部 selection/candidate renderer、visibility batching、local dirty optimization、zoom／resize、cached Resume、spatial index、image cache、D8～D11、C extension、annotation 狀態、renderer／dialog 大型重構、recognition、Solver、schema／persistence。兩項既有檢查問題獨立記錄，不在本 change 修正。

## Scenario 對照

測試名稱皆位於 tests/test_dxf_preview_interaction_refresh.py；既有 regression 補驗完整焦點及工程工作流。

| Requirement／scenario | 實作證據 | Focused test |
| --- | --- | --- |
| R1 空白／member hover | _on_canvas_motion → _set_preview_cursor | test_hover_semantics_and_unchanged_native_configure_counts |
| R1 candidate／endpoint／唯一 error | 原 hit 規則，改用同入口 | 同上，逐一 branch 驗 native owner |
| R1 pan | 原 pan press／release／interrupt | test_hover_pan_release_leave_and_tool_mode |
| R1 tool／leave | 原 mode／leave | 同上 |
| R1 replacement／reopen | _create_preview_canvas 與動態 owner | test_replacement_and_hide_reopen_use_current_owner |
| R2 mouse／list／programmatic | _select_member、完成標記、flush | test_mouse_list_programmatic_selection_once_with_final_content；test_canvas_click_and_list_event_keep_once_only_detail |
| R2 same／rapid | 原 select_component no-op、標記最新值 | test_same_member_noop_and_rapid_changes_keep_latest_detail |
| R2 hidden／not-created | 同步 detail 不依賴畫布 | test_not_created_and_hidden_selection_stays_synchronous |
| R2 mutation | _refresh_result_views invalidation／revision 比較 | test_real_member_mutation_invalidates_selection_suppression；test_revision_change_before_flush_keeps_full_detail_refresh；test_unsynchronized_component_dirty_retains_flush_refresh |
| R2 合併 candidate／tool | 保留 candidate rows／detail 分支 | test_coalesced_candidate_tool_and_hover_keep_candidate_rows_current |
| R3 current draft | _refresh_column_repair_overlay、FULL_SCENE | test_current_draft_survives_full_scene_with_formal_state_unchanged；test_requires_review_keeps_disabled_formal_choice_on_rebuild；test_prepared_full_scene_includes_rebuilt_overlay_ids |
| R3 clear／indexes | _clear_column_repair_overlay | test_clear_is_idempotent_and_preserves_other_temporary_items |
| R3 replacement | 切換 Canvas 前清舊，正常 rebuild | test_replacement_hide_reopen_and_destroy_keep_or_clear_current_draft |
| R3 hide／reopen／destroy | 原 unmap／Map／destroy 邊界加 cleanup | 同上 |
| R3 apply／cancel／withdraw | 原 Workflow callbacks 與 _close | test_cancel_apply_withdraw_and_review_destroy_do_not_revive_overlay |

## 最終驗證

| 面向 | 結果 |
| --- | --- |
| Completeness | 8/8 tasks 完成；3/3 requirements、15/15 scenarios 有對應證據 |
| Correctness | 17 focused tests 全數通過；較廣 532 tests 中 530 通過，兩項既有問題已重現 |
| Coherence | D1～D3 與實作一致；僅修改 dialog.py 的本次 60 added／16 removed lines，無 scope 擴張 |
| Strict validation | planning 前置及實作後皆通過 |
| CRITICAL | 0 個本次實作缺漏 |
| WARNING | 2 個既有檢查問題，詳第 18 項；全 repository imports scan 未完成 |

本次功能驗證完成，未觀察到新增 regression；較廣測試尚有兩項已確認既有問題，未宣稱全綠或無條件可 archive。沒有執行 archive、main spec sync 或 Git state-changing operation。
