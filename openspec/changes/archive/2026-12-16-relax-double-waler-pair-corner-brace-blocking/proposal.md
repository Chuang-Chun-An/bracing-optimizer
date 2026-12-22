# 雙圍令配對不再被未解角撐撤銷

## 閱讀導航

- **P0 現在必讀（3 項）**：本檔「問題」「現況與目標」「In／Out Scope」。
- **P1 實作前閱讀**：`design.md` D1–D4；`specs/dxf-double-waler-settings/spec.md` 新增的 Requirement。
- **P2 需要時再讀**：兩份差異規格裡的 MODIFIED Requirement（只改提到角撐的句子與 scenario）；調查證據 `tmp/review-resume-preservation_20261216/findings.md` C 節。
- **可以先跳過**：支撐、斜撐的雙圍令規則沒有改；Solver、角撐本身的辨識規則都不受影響。

名詞：
- **雙圍令**：同一位置兩支並排的圍令，配成一組，一支接構件、一支不接。
- **未解角撐**：還沒正式接上圍令的角撐，例如不知道接哪支圍令、本體辨識不出來，或人工修補還沒確認。
- **撤銷配對**：雙圍令的組合被取消，兩支各自當成一般圍令，並顯示紅字。

## 問題

目前只要雙圍令附近有一支未解角撐，而且程式無法排除它可能接到「不接構件的那一支」，就會撤銷整組配對，兩支圍令都顯示紅字。

使用者 2026-12-16 判定這條規則太嚴：雙圍令配對最重要的是兩支條件一致、一支有構件相連、一支沒有；構件是否真的接到某一支，不是配對的判斷依據。而且未解角撐通常已經有自己的錯誤訊息，會擋住整個匯入，不需要再把圍令配對一起撤掉。角撐的匯入阻擋改為只看角撐自身的錯誤訊息與待確認修補；型別化的未解紀錄本身不再經由雙圍令配對提供額外的保底阻擋（design D4）。

KNOWN_FAILING_TESTS §1.2 剩下的 `test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` 就是這個情況：人工配對的兩支圍令，因為一支不知道接哪支的角撐而被撤銷。

## 現況與目標

| 情況 | 現況 | 目標 |
|---|---|---|
| 未解角撐，不知道接哪支圍令 | 撤銷配對，兩支圍令紅字 | 配對不變；只有角撐自己顯示錯誤 |
| 未解角撐，候選包含不接構件的那支 | 撤銷配對 | 配對不變；只有角撐自己顯示錯誤 |
| 未解角撐只接到有連接的那支 | 配對保留，兩支都有紅字（直接、伙伴連動） | 配對保留，圍令不顯示紅字；只有角撐自己顯示錯誤 |
| 角撐已正式接上圍令 | 算作該側有連接 | 不變 |
| 未解支撐或斜撐 | 依現行規則保留或撤銷 | 不變 |
| 未解角撐的錯誤訊息或待確認修補擋住整個匯入 | 擋 | 不變；角撐的匯入阻擋與附近有沒有雙圍令無關（design D4） |

## In Scope

- 雙圍令配對的身分、權限、原組工程線、完成與共同計算資格評估，不再計入未解角撐關係。
- 雙圍令接觸面與待確認連接的判斷，不再因為角撐修補待確認而把該組標為「待確認連接」。
- 兩支圍令不再因未解角撐顯示直接或伙伴連動紅字；角撐保留自身錯誤。
- 修改 `tests/test_waler_pair_relationship_errors.py`：這組測試原本用未解角撐製造配對錯誤。改寫為新行為，並把「伙伴連動紅字」等仍有效的規則，改用未解支撐或斜撐來驗證。需跨模型審查（AGENTS §7.2 Level 2）。
- 從 KNOWN_FAILING_TESTS §1.2 移除 `test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group`。

## Out of Scope

- 支撐、斜撐的雙圍令規則。
- 角撐本身的辨識、錯誤訊息與匯入阻擋（錯誤訊息、待確認修補）。原本只在附近有雙圍令時才額外存在的配對保底阻擋，隨本案一起移除（design D4）。
- Solver、DXF、範例圖、保存格式。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `dxf-double-waler-settings`：新增「未解角撐關係不參與雙圍令配對評估」。另外有三條 Requirement 原本把角撐列為配對阻擋來源，改為引用新規則。
- `dxf-review-engineering-data-presentation`：「雙圍令關聯錯誤須投影至兩支成員」只保留支撐、斜撐；未解角撐只在自身顯示錯誤。

## Impact

- `dxf_import/waler_pair_relationships.py`：配對評估略過未解角撐關係。
- `dxf_import/double_waler_contact_refresh.py`：「待確認連接」的來源不再包含角撐修補。
- 測試：`test_waler_pair_relationship_errors.py` 改寫；`test_waler_group_projection` 目標測試應轉為通過；其他雙圍令測試應維持通過。
- 長期文件：`docs/KNOWN_FAILING_TESTS.md` 移除已修項目。這次雙圍令規則有改，可能要更新 `docs/DOMAIN.md`；實作時檢查內容，有提到相關規則才改。
