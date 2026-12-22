# Tasks

## 實作前閱讀

- 第 1 組：design 的「現況追查」、D1、D2；spec delta 新增的 Requirement。
- 第 2 組：design D3、D4；`dxf-source-exclusion-workflow`「排除後畫面必須反映同一份目前結果」。
- 第 3 組：proposal「重新評估的條件」。
- 測試使用 `--low-load`，把電腦資源留給使用者。

## 1. 判斷規則

- [x] 1.1 修改前保存四張範例圖第一次辨識的快照，以及 Y29 排除 10 個來源的分區結果與秒數。驗證：快照與基準存在 `tmp/join-late-recognized-members-to-design-zone/`。
- [x] 1.2 在 `initial_design_settings.py` 新增 `late_member_assignments`（D2）。驗證：合成資料測試涵蓋唯一分區、多分區、沒有參考、第一層與第二層圍令、已出現過的構件、還原來源、人工構件、分區沒有為該角色指定型式。
- [x] 1.3 在 workflow 新增 `_formal_subjects_seen`，在每個提交點更新，失敗時回復，不寫入存檔（D1）。驗證：測試第一次辨識、排除、修補後都包含當下正式構件；存檔內容不含這份記憶。

## 2. 接到提交點

- [x] 2.1 實作「有新指派就換算高程並再辨識，直到沒有新指派」，並設收斂上限（D3）。驗證：超過上限時拋出錯誤且不發布任何結果。
- [x] 2.2 接到來源排除與還原；`SourceExclusionPlan` 帶分區設定，採用時一併套用並可回復（D4-1）。驗證：Y29 排除後 30 支角撐加入 DZ1；預覽與套用的設定相同；結果等於用新設定重新辨識；暫停重開沿用暫存成果。
- [x] 2.3 接到高程重建與已有結果時的重新辨識（D4-2、D4-3）。驗證：手動修改分區後新出現的構件會加入；第一次辨識與暫停重開的結果和修改前相同。
- [x] 2.4 例外情況的測試。驗證：先移出分區的角撐在排除其他來源後仍未分區；還原來源保留原分區；同類分屬兩個分區時不加入；人工構件不受影響。

## 3. 收尾

- [x] 3.1 比對四張範例圖快照，量測 Y29 排除的秒數。驗證：快照逐位元相同；記錄秒數變化。
- [x] 3.2 Codex 只讀審查程式與測試。驗證：逐條判定，記錄於 `tmp/join-late-recognized-members-to-design-zone/review_1.md`。
- [x] 3.3 執行受影響模組的 focused 測試與 boundary 測試。驗證：結束碼皆為 0。
- [ ] 3.4 提交後執行全套 `--clean` 驗證。驗證：結束碼為 0，沒有新失敗。
- [ ] 3.5 對照 proposal、design、spec、tasks 完成 OpenSpec 驗證，寫入 `verification.md`。驗證：`openspec validate --strict` 通過，沒有超出範圍的修改。
