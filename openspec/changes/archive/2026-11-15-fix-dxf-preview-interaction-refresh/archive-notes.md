# Archive 收尾紀錄（2026-11-15）

## 閱讀導航

- P0 現在必讀：「封存結論」「已知回歸狀態」；先確認功能完成與 repository 全綠是不同結論。
- P1 實作前閱讀／review：「封存前核對」「正式規格同步」「封存後確認」及 verification.md「Scenario 對照」。
- P2 需要時再讀：tmp/preview_interaction_refresh/archive-20261115/ 下的驗證與檔案雜湊快照；本次不涉及下一個 change。

## 封存結論

本 change 實作與驗證完成，未觀察到新增 regression；較廣回歸仍有兩項已確認的既有檢查問題，因此不宣稱 repository 全綠。

使用者於本輪明確授權：在 completeness、strict validation 與本 change 無自身 Blocking 的條件下同步正式規格並 archive，且不修改 production、tests 或兩項既有問題。這是先前 artifacts 中「不自動 archive」之後的新授權；原 implementation verification 作為歷史紀錄保留，不覆寫其當時結論。

## 封存前核對

- 重新閱讀 proposal、design、3 份 delta specs、tasks、implementation verification／完成回報。
- 3 個 requirements 已實作，15 個 scenarios 均有 production 路徑與 test evidence，對照 verification.md 的完整表格與目前 source／tests。
- 8/8 tasks 完成，無本 change 自身 Blocking。
- 既有 focused 結果為 17/17 通過、0 skipped。封存前核對原 JSON 與經測試的 production／test SHA-256，內容一致；本輪未重跑 runtime tests。
- change strict validation 再次通過；3 份同步後 main specs 內容與 delta 一致，既有 requirements／scenarios 全部保留；main specs strict validation 為 73/73 通過。
- Cursor ownership 已集中於既有 parent Frame／_set_preview_cursor，正常 Canvas 維持繼承；selection 明細完整刷新由典型 2 次降至 1 次，FULL_SCENE 未改變；Column overlay 依目前草稿重建，clear 同步移除 native items、PreviewScene IDs 與 runtime references。
- Implementation verification 的 completeness／correctness／coherence 成立，沒有本 change 新增 regression 的證據。

## 已知回歸狀態

保留原測試結果：23 組較廣檢查、532 tests、530 passed、1 failure、1 error、0 skipped。以下兩項已由 before／after 重現，確認不是本 change 引入：

1. diagnostic inventory：`WALER_CONTACT_GEOMETRY_POLICY`。
2. repository-wide boundary scan：`tmp/y1a_waler_diagnosis/probe_review.py` 含 UTF-8 BOM，造成 AST parse error。

本輪不修正這兩項、不刪 tmp、不改 assertion、不 skip test、不排除掃描，也不修改 recognition／catalog。原始證據維持於 tmp/preview_interaction_refresh/regression.json、catalog-baseline.json、boundary-baseline.json。

## 正式規格同步

只新增以下 3 個 requirements 與各自 5 個 scenarios，不修改其他 capability：

| Main spec | 同步 requirement | 操作 |
| --- | --- | --- |
| dxf-review-preview-cursor | Preview cursor 使用單一 ownership | 建立新 capability，Purpose 沿用 delta |
| dxf-review-member-selection | Member selection 不重複刷新相同 detail | 新增 requirement，保留原 3 個 requirements |
| dxf-column-association-repair | Repair overlay 必須與目前工具狀態一致 | 新增 requirement，保留原 6 個 requirements |

## 封存後確認

| 項目 | 實際結果 |
| --- | --- |
| 1. Archive | 成功；active change 已移除，未建立或 apply 下一個 change |
| 2. Archive path | openspec/changes/archive/2026-11-15-fix-dxf-preview-interaction-refresh/ |
| 3. Main specs | 上述 3 個 requirements／15 個 scenarios 已同步；其他原有 requirements／scenarios 逐段核對，完整保留 |
| 4. Strict validation | 封存前 change 通過、全部 main specs 73/73 通過；封存後適用的 openspec validate --archived --strict 檢查通過，本 archive valid=true（整批 119/119） |
| 5. Tasks | 8/8 完成，原 tasks.md 雜湊維持不變 |
| 6. Focused | 原 17/17 通過結果已核對，受測檔案雜湊一致；本輪未重跑 runtime tests |
| 7. Broader regression | 23 組、532 tests、530 passed、1 failure、1 error、0 skipped；不宣稱 repository 全綠 |
| 8. 既有問題 | diagnostic／catalog 相關檔與 BOM script 的前後 SHA-256 相同；未修改、刪除、skip 或排除任何問題 |
| 9. Production | 未再變更；雜湊比對所有非 tmp Python 檔（含 production 與 tests），474 個均未變 |
| 10. Tests | 未再變更，包含本 change 的 17 個 focused tests 與原 assertions |
| 11. 非預期 diff | 另外觀察到另一 active change 的 proposal.md 出現，詳下段；本輪操作本身僅有 spec 同步、archive 移動／本紀錄、開發歷程與驗證證據 |
| 12. 下一個 change 基線 | 本 change 的功能／spec／archive 基線已明確；repository 並非 Git 乾淨工作樹，也非全綠基線，因此不宣稱具備乾淨基線；不擅自清理、commit 或處理下一個 change |

原始 8 份 change artifacts（含 .openspec.yaml）移動後的 SHA-256 逐一相同；implementation verification 原文保留。開發歷程更新器回傳 `updated`，已在 docs/DEVELOPMENT_HISTORY.md 寫入本次封存、規格同步及真實回歸結果。

### 其他工作樹差異與核對限制

封存前已有大量未提交／未追蹤內容，未替使用者整理或 commit。前後快照另觀察到：

- `openspec/changes/reduce-dxf-preview-selection-full-redraws/.openspec.yaml`：在檔案雜湊名單建立後出現，但已列於封存前 Git status 快照。
- `openspec/changes/reduce-dxf-preview-selection-full-redraws/proposal.md`：未列於封存前 status，封存後 status 中出現。

兩個檔案都不在本輪寫入清單；本輪未建立、開啟內容、修改、apply 或 archive 該 change。保留現況並回報，不能把這些觀察說成「整個 repository 沒有任何非預期差異」。

比對證據：tmp/preview_interaction_refresh/archive-20261115/diff-verification.json、before-status.txt、after-status.txt。雜湊快照涵蓋 10,176 個可讀取的 Git 列管／未忽略檔案；既有 `.pytest_cache/`、`tmp/tmpejvmfhej/` 的存取限制保留，`tmp/tmpejvmfhej/review.dxf` 無法讀取，未修改權限或清理該目錄。因此不對不可讀檔案的內容作保證；本 change、production、tests 與指定兩項問題的檔案比對均完整。
