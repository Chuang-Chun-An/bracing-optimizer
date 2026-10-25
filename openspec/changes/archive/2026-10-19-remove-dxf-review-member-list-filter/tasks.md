# 移除構件清單篩選任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「In Scope／Out of Scope」與下方「實作前閱讀」；先確認僅移除構件清單篩選。
- **P1 實作前閱讀**：依各 task group 閱讀表格中的 design Decision 與 spec scenarios，完成對應驗證後再往下一組。
- **P2 需要時再讀／可先跳過**：舊 change 只供追溯；Domain、Solver 與來源辨識不在本次修改範圍。

## 實作前閱讀

| Task group | Proposal | Design | Spec Requirement／Scenario |
| --- | --- | --- | --- |
| §1 移除控制與調整清單 | 「現況與目標」「不變事項」 | D1、D2 | [delta spec](specs/dxf-waler-level-groups/spec.md)「Review 清單必須提供組別檢視」的完整清單、待修來源、跨組診斷、已排除來源、選取 scenarios |
| §2 整合測試與版面 | 「主要流程」「Out of Scope」 | D3、「相容性與保存」 | 同 Requirement 的 Preview／問題等級獨立與續作 scenarios |
| §3 文件與完成驗證 | 「Impact」 | 「Architecture Alignment」「風險與取捨」 | 同 Requirement 全部 scenarios，逐項對照 |

## 1. 移除控制與調整清單

- [x] 1.1 依 D1 修改 `dxf_import/dialog.py`：移除篩選 Combobox、`WALER_FILTER_OPTIONS`、`waler_group_filter_var`、選單事件與 `_review_item_matches_group_filter()`；同步移除一般項目及 excluded 分類的 predicate，調整樹與捲軸的 grid row／weight。驗收：一般角色與已排除來源等同原全部檢視，無篩選控制或占位列；保留 D2 的組別 helper 與選取同步。
- [x] 1.2 緊接 1.1 更新 `tests/test_dxf_waler_level_groups.py`：把舊篩選斷言改為完整清單的行為測試，涵蓋兩組圍令、其他角色、source-only 待修、跨組診斷、已排除來源及刷新後的原選取。驗收：組別標示、canonical items／messages、blocking、原材料與編號 assertions 仍受保護；執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_level_groups tests.test_dxf_review_items -v` 並記錄結果。

## 2. 整合測試與版面

- [x] 2.1 依 D3 調整 `tests/test_dxf_preview_elevation_gui.py`：移除已取消清單篩選的測試前提，改以完整清單配合既有問題等級篩選驗證高程切換。驗收：保留全樹快照、捲動、選取、hover、viewport、workflow snapshot／revision、payload、idle flush 與不得提交工程修改的 assertions；執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_preview_elevation_gui -v`，含 cache／disk Resume 情境，通過或明確記錄環境限制。
- [x] 2.2 在 `tests/test_dxf_review_layout.py` 補上此控制移除的版面驗證，並以實際 Tk 視窗檢查構件樹緊接標題、無多餘控制列、捲軸及既有明細／確認操作可用。驗收：執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_review_layout -v` 並記錄實際視窗結果；確認問題等級、Preview 角色／原始外框／高程控制仍存在。

## 3. 文件與完成驗證

- [x] 3.1 在實作及 focused tests 完成後更新 `docs/WORKFLOW.md` §5 的 Review 圍令分組段落，改為完整清單與組別標示，保留 Preview 控制說明。驗收：不再描述可用的構件清單 filter，且不改寫已封存 change、Domain、Solver 或 Architecture 文件。
- [x] 3.2 執行 final regression：`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_level_groups tests.test_dxf_review_items tests.test_dxf_review_layout tests.test_dxf_review_workflow tests.test_dxf_source_exclusion tests.test_dxf_preview_visibility tests.test_dxf_preview_elevation_filter tests.test_dxf_preview_elevation_gui -v`。驗收：相關測試通過，未通過或 skip 須記錄原因；不得為過測試降低仍適用的 assertions。此變更不修改架構或 Solver，無須擴大為 Solver regression。
- [x] 3.3 執行 `openspec validate remove-dxf-review-member-list-filter --strict`，並依 OpenSpec implementation verification 逐項對照 proposal scope、design D1～D3 與 delta spec 全部 scenarios。驗收：提供完成度與測試證據，確認只改必要 UI、測試及流程文件，回報限制；確認未遺留篩選專用變數／方法的執行期引用。規格同步及 archive 於後續 workflow 處理。
