# Tasks

## 實作前閱讀

- **Task Group 1 前**：讀 [`proposal.md`](proposal.md) 的「不變事項／In Scope」、[`design.md`](design.md) Decision 1、2、5，以及 spec「各構件角色可獨立顯示或隱藏」「角色可見性只能作為既有顯示資格的額外篩選」「顯示偏好須向後相容」。
- **Task Group 2 前**：讀 `design.md` Decision 2、3、4，以及 spec「工程構件與來源外框使用一致的角色篩選」「選取與錯誤定位可保留最小聚焦提示」「Candidate／temporary overlay 只保留既有工具語意」。
- **Task Group 3 前**：讀 `design.md` Decision 3、`openspec/specs/dxf-review-preview-error-selection/spec.md` 的「圖面可選取未解析錯誤來源」，以及本 change spec「隱藏內容不得保留圖面命中」。
- **Task Group 4 前**：讀 `design.md` Decision 4、5，以及 spec 的 preference failure／Project persistence scenarios；保留 `tests/test_dxf_input.py` 目前與 Y29 第一層 sample mapping 相關的未提交修改。
- **Task Group 5 前**：回讀 proposal scope、全部 spec Requirements 與 tasks checkbox，確認沒有修改 Domain、Solver、recognition、Project schema 或 export behavior。

## 1. 建立角色可見性狀態與判斷 contract

- [x] 1.1 在 `dxf_import/dialog.py` 新增八種 canonical role 的固定順序、中文標籤、完整預設值與 `role_visibility` preference sanitizer；保存時輸出完整 map 並 mirror legacy `show_auxiliary`，以 preference 單元測試驗證缺值／無效值／未知 key／舊版設定均按 Decision 5 fallback。
- [x] 1.2 在 `dxf_import/dialog.py` 建立 UI-neutral 的 member-role mapping、role snapshot、source/member visibility predicates，明確實作「existing render eligibility → role／`show_source` filter → 合法 overlay exception」順序；以純函式測試驗證六種 engineering roles、`continuous_wall`、`auxiliary`、`ignore`／未知 role、`show_source` 與 `focus_handles` 的組合，並證明角色或 focus 不會復活既有流程判定為不可繪製的內容。

## 2. 重整 Preview 控制與繪製投影

- [x] 2.1 在 `dxf_import/dialog.py` 將顯示控制整理為三欄「顯示項目」區，加入八個獨立角色 checkbuttons 並將來源總開關標示為「疊加工程原始外框」；以 layout/widget 測試驗證九個 controls、順序、`ignore` 不出現、`640×480` 最小尺寸仍可操作，以及 `1100×800` 預設／已保存 geometry 仍依有效工作區還原。
- [x] 2.2 將 source geometry 與 source text 繪製／Canvas state 改為使用共用 visibility predicate；必要時在 `dxf_import/preview.py` 增加不改變 z-order 的穩定 role tag，並以測試驗證工程來源需同時滿足 role + `show_source`、連續壁／輔助線只受自身 role 控制、focus 只揭露指定 handles。
- [x] 2.3 將正式 engineering member 的繪製與 `canvas_member_hit_lines` 改為使用相同 role snapshot，並在 role toggle 後重套 selection overlay；以互動測試驗證隱藏角色的 base members 不顯示／不可命中、清單選取只保留單一 selection overlay、其他同角色構件不會重新出現。
- [x] 2.4 將 candidate／temporary overlay 限制於目前 active existing tool context：保留 candidate point 的既有合法性篩選、candidate hit collection 與點擊優先序，但不得加入 member／error-source hit index；以 candidate selection、起終點修改、CornerBrace repair 與 Waler adjustment 測試驗證 hidden role 只保留必要 overlay、其他 base content 不會復活，且取消、完成或切換工具後立即清除 overlay／暫時命中集合而不改 role checkbox 或正式資料。

## 3. 同步命中索引、viewport 與增量更新

- [x] 3.1 擴充 error-source visibility signature／index invalidation，使 role、`show_source`、focus 或 render generation 改變後只以目前實際繪製來源重建；以 `tests/test_dxf_review_items.py` 與 `tests/test_dxf_source_exclusion.py` 驗證隱藏後舊座標不能命中、focused error source 仍可命中、解除 focus 後立即恢復隱藏。
- [x] 3.2 更新 render callback 與 zoom-extents bounds 投影：一般 toggle 保留目前 `preview_view_bounds`／zoom／pan，明確顯示全部時只使用可見 base content 與必要 focus content，全部角色關閉時安全保留可操作空畫面；以 viewport regression tests 驗證不會自動 fit、拋例外或清除 Review state。

## 4. 完成相容性與無副作用驗證

- [x] 4.1 補齊 Preview controls 的 UI smoke/layout 測試，驗證八角色預設全開、單一開關不改其他角色、連續壁與輔助線可獨立切換，且 Preview 子視窗隱藏／重開只沿用本次 runtime control state，不新增立即 preference 寫檔時機。
- [x] 4.2 補齊 persistence boundary 測試，驗證 `role_visibility` 只在既有完成、暫停或取消／關閉 Review lifecycle 寫入本機 `dxf_import_ui_state.json`，且不進入 `_build_review_state()`、Project payload 或 paused Review state；同時驗證讀寫失敗只 fallback／略過保存，不改變 Review result、blocking truth 或 dirty state。
- [x] 4.3 補齊 source exclusion、ignore、manual repair、formal／provisional Waler、confirmation 與 diagnostic drawing 的 render eligibility regression，確認 visibility helper 只追加 Presentation filter、不建立第二份分類／工程關聯／exclusion semantics，且 role／focus／overlay 均不能重新顯示既有流程判定為不可繪製的內容。

## 5. 最終驗證

- [x] 5.1 執行最接近修改的測試（至少 `tests.test_dxf_input`、`tests.test_dxf_review_items`、`tests.test_dxf_source_exclusion` 與新增的 Preview layout／visibility tests），確認全部通過並記錄任何既有失敗。
  - 驗證紀錄：上述四模組共 205 項，204 項通過；唯一失敗為既有未提交 Y29 第一層 mapping 測試期待值缺少 `ES-圍令RC`，與本 change 無關，未在此修正。
- [x] 5.2 執行完整 `python -m unittest discover -s tests -v` regression；確認無 Domain、Solver、DXF recognition、Project persistence 或 export regression，且不得以刪除測試或降低 assertion 通過。
  - 驗證紀錄：完整套件共 1,866 項、2 項 skipped；執行時發現一項本 change 的 zoom-extents 相容性回歸，修正後新舊兩個邊界測試均通過。實際 UI smoke 再修正來源總開關的 Canvas 投影後，重跑 270 項相關 regression，除 5.1 記錄的既有 Y29 第一層 mapping 差異外皆通過。
- [x] 5.3 依 spec scenarios 做一次實際 UI smoke check：逐一關閉八角色、切換工程原始外框、從清單定位 hidden role、操作並取消／完成／切換 candidate 或 repair 工具、縮放／平移後切換、全部關閉再恢復，確認 base content、overlay、命中、viewport、視窗尺寸與保存 lifecycle 一致。
  - 驗證紀錄：以 Y1A sample 在真實 Tcl/Tk 8.6.13、1536×864 工作區執行；Preview 以 `1100×800` 顯示，九個 controls、八角色逐一切換、原始外框、zoom／pan、hidden-role selection、candidate／temporary overlay、取消與 context 清除、全隱藏、Preview 隱藏／重開及隔離 preference 保存均通過。smoke 過程發現並修正原始外框總開關誤藏正式工程線的 role-tag 投影問題，並新增 regression test。
- [x] 5.4 執行 OpenSpec implementation verification 與 `openspec validate "unify-dxf-preview-visibility-controls" --strict`，逐項對照 proposal scope、design Decisions、spec Requirements 及本 tasks，確認所有 checkbox 與驗證證據完整後才可申請 archive。
  - 驗證紀錄：strict validation 通過；proposal、design、delta spec 與實作範圍已逐項對照，Task 5.3 後續已完成實際 UI smoke check，可於最終 regression 通過後申請 archive。

