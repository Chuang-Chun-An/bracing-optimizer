# 驗證紀錄：bind-design-zones-through-corner-brace-repair

## 閱讀導航

- **現在必讀**：「結果摘要」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「測試指令」。

## 結果摘要

- 實作 commit：1873862f（主體）、bd3a27c3（review_1 修正）、05702354（文件）。
- 修好的已辨識角撐經「原身分 → 修補後身分」對應，留在原分區；同一支角撐再次修補也不會形成鏈結。修好的角撐可以改指派到其他分區。存檔重開後結果不變（Y05 第一層真實圖驗證）。
- 程式與測試範圍限 `dxf_import/corner_brace_repair.py`、`dxf_import/design_zones.py` 與兩個新測試檔；沒有改 Solver、DXF 或 golden。

## Scenario 對應測試

| Scenario | 測試 |
|---|---|
| 修補已辨識角撐後留在原分區 | `tests/test_corner_brace_repair_design_zones.py::test_repair_keeps_existing_zone_through_identity_binding`；Y05 測試的第一段 |
| 存檔重開後結果不變 | `tests/test_corner_brace_repair_design_zones_y05.py`（修補 → 存檔 → 重開：高程、分區、型式、連接、訊息相同，無待處理修改）；`test_saved_state_keeps_binding_and_validates_projection` |
| 修補後改指派到其他分區 | `test_reassigning_repaired_member_uses_new_zone`（新高程 -4200）；Y05 測試：重開後改指派到同高程新分區 → 存檔 → 再重開，仍屬新分區 |
| 同一支角撐再次修補 | `test_repairing_again_moves_aliases_instead_of_chaining`；Y05 測試在重開後的審查上再修補一次 |
| 由辨識失敗來源建立的新角撐 | `test_unresolved_source_creates_member_without_binding_and_can_join_zone` |
| 對應衝突時不猜 | `test_conflicting_binding_is_not_created_or_rewritten`；`test_importer_alias_of_the_repaired_owner_follows_it`（別名指向被修補者時，屬於搬移，不是衝突） |
| 其他角色不接受修補身分格式 | `RepairKeyValidationTests` |
| 舊高程模式結果不變 | `tests/test_dxf_member_elevations.py`、`tests/test_dxf_corner_brace_repair.py` 全數通過；存檔中會多一筆別名，見「已知限制」 |

## 審查

- 跨模型審查 1 輪（Codex gpt-5.6-sol），紀錄在 `tmp/bind-design-zones-through-corner-brace-repair/review_1.md`。
  - 發現 1（再次修補形成鏈結）：成立，已修正。修正方式是把別名搬到新身分，而不是 Codex 建議的 fail-closed，理由見 review_1。
  - 發現 2（對應被寫入存檔）：事實成立。但第二版載入驗證本來就需要這筆對應，所以改正的是 spec 文字，程式不改。
  - 發現 3（測試覆蓋）：部分成立，已補 Y05 重開後的再修補與改指派。

## 測試指令與結果

- focused（review 修正後）：`python -m tools.verify --tier focused --change bind-design-zones-through-corner-brace-repair --workers 3 <10 個相關模組>`，181/181 通過（`tmp/bind-design-zones-through-corner-brace-repair/focused_review1.txt`）。
- Y05 端到端：`python -m unittest tests.test_corner_brace_repair_design_zones_y05`，1/1 通過（228 秒）。
- boundary：27/27 通過（實作時）。
- full --clean：與 `skip-connector-lines-in-corner-brace-blocks` 合併執行（HEAD 05702354、410cf22b）。兩次都沒有本案相關的失敗，本案的 focused 與 Y05 測試都在其中通過；失敗項目與處理見該 change 的 verification.md「Full 結果」。

## 已知限制

- 修好的角撐若改指派到**不同高程**的分區，它與原圍令／支撐的高程不同，連接會失效，修補變成待處理。這是既有的「同高程才能連接」規則，不是本案造成的（`tmp/bind-design-zones-through-corner-brace-repair/probe/probe_rerepair.py` 情形 A）。
- 存檔中的高程來源綁定，對修補過的角撐會多一筆「原身分 → 修補後身分」別名。這是既有欄位與格式，舊程式可以讀。
- 「由辨識失敗來源建立的新角撐」的存檔重開，只在設定 round-trip 層驗證（小型 fixture 沒有真實 DXF 可以重開）。修補身分 key 經真實重開載入的部分，由 Y05 測試覆蓋。
- 相容性：本案之前的程式重開含修補身分 key 的審查會被拒絕（proposal「相容性」；使用者 2026-12-17 已同意）。

## 文件

- `docs/WORKFLOW.md`：在 CornerBrace repair 段落補上設計分區沿用與別名保存的說明。

## 暫存資料封存

- 封存日 2026-12-17：`tmp/` 中未被本文件或規劃文件引用的原始輸出（審查原始輸出與提示、verify logs／results、探針、測試原檔備份等）已壓縮到 `C:\archive\2026-12-17-corner-brace-repair-and-connector-lines_tmp.zip`（800 個檔案，已驗證完整）。本文件引用的報告與快照仍保留在 `tmp/`。
