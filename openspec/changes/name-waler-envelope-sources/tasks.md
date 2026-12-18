# Tasks

## 實作前閱讀

- 群組 1：proposal「現況與目標」；design D1；spec 的四種原因表與 Scenario。

## 1. 實作與測試

- [ ] 1.1 改 `waler_contact_face.py` 4 處原因文字、`recognition.py` 前綴組法（design D1）。
- [ ] 1.2 測試：外框分析對重疊外框、組不出外框回傳新原因文字；辨識函式對 AMBIGUOUS／UNRESOLVED 輸出「圍令來源 <handles> <原因>」且 code、severity、handles 不變；既有 W15 測試仍通過。
- [ ] 1.3 範例圖快照：y29 等 4 張圖辨識結果與改前相同。

## 2. 驗證與收尾

- [ ] 2.1 focused：新測試模組、`test_dxf_waler_contact_face_recognition`、`test_dxf_waler_block_line_suppression`、`test_dxf_waler_topology_recovery`、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_input`、`test_dxf_waler_engineering_line_repair`、`test_dxf_source_exclusion`；boundary。
- [ ] 2.2 commit 後 `full --clean`。
- [ ] 2.3 `openspec validate name-waler-envelope-sources --strict`；寫 `verification.md`。
