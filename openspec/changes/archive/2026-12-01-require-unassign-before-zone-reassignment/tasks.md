# Tasks

## 實作前閱讀

- **Task Group 1**：讀 [proposal.md](proposal.md)「現況與目標／不變事項」、[design.md](design.md) Decision 1～5，以及 delta spec「從其他分區批次移入」「過期或偽造選取不得直接覆寫」。
- **Task Group 2**：讀 delta spec「先退出再加入另一分區」及 design Decision 3／4／5；測試只覆蓋本次新增行為，不重建既有交易、成果或 persistence 測試。
- **Task Group 3**：讀 proposal「Out of Scope」與 delta spec 完整 Requirement，確認實作只修改兩個 Presentation dialog、對應 focused tests，並執行最接近的既有分區 regression。

## 1. 收斂兩個對話框的分區搬移

- [x] 1.1 修改 `bracing_optimizer/presentation/dialogs/member_design_settings_dialog.py`，將左側標示與投影改為只顯示同種類、eligible 且未分區構件；驗證其他分區的圍令、支撐、斜撐、角撐在切區、切種類與搜尋後都不會成為可加入候選。
- [x] 1.2 在多類構件向右搬移路徑加入依目前 `assignments` 草稿的未分區 guard；驗證過期／偽造的別區 key 保留原歸屬，同批有效未分區 key 仍可加入，且向左退出與焦點接續沿用既有行為。
- [x] 1.3 對 `bracing_optimizer/presentation/dialogs/support_design_settings_dialog.py` 套用相同的未分區候選與向右 guard；不得重構完整 dialog hierarchy，並以相容支撐 GUI 測試驗證行為一致。

## 2. 更新 focused GUI tests

- [x] 2.1 更新 `tests/test_member_design_settings_gui.py`，涵蓋斜撐及至少另一種一般構件的別區隱藏、未分區顯示、搜尋不繞過，以及 A→未分區→B 的同一草稿操作；同一案例確認未選 partner／其他構件不變。
- [x] 2.2 在 `tests/test_member_design_settings_gui.py` 模擬過期或偽造的向右選取，驗證別區 assignment 不被覆寫、同批未分區選取可加入，且沒有額外提交或自動搬移。
- [x] 2.3 更新 `tests/test_support_design_settings_gui.py` 的左側清單與跨區批次期望，改為先退出再加入；保留搜尋、多選、焦點接續、無選取及無 current zone 的既有回歸條件。

## 3. 驗證與 Review

- [x] 3.1 執行 `tests.test_member_design_settings_gui` 與 `tests.test_support_design_settings_gui`；確認 focused tests 全數通過，若 Tk 環境不可用，須在可用的原生 GUI 環境補跑並記錄結果。
- [x] 3.2 執行最接近的非 GUI regression：`tests.test_member_design_settings` 與 `tests.test_member_design_integration`；確認單一歸屬與既有設定整合未退化，不擴大到 Solver、persistence 或全專案 boundary suite。
- [x] 3.3 執行 `openspec validate require-unassign-before-zone-reassignment --strict`，並依 proposal、delta spec、design、tasks 完成 OpenSpec implementation verification；確認無超出 In Scope 的程式或文件修改。
