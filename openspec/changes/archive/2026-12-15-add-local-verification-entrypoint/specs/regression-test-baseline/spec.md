# Spec Delta：regression-test-baseline

## 閱讀導航

- **必讀**：「已知失敗清單必須能被程式讀取」。
- **可先跳過**：本 capability 既有的三條 Requirement 沒有修改。

## ADDED Requirements

### Requirement: 已知失敗清單必須能被程式讀取

已知失敗清單（`docs/KNOWN_FAILING_TESTS.md`）SHALL 維持人可閱讀的格式，同時 SHALL 讓驗證入口不靠猜測就能讀出以下內容：
- 每個仍失敗測試的完整名稱，以及判定（「失敗」或「偶發」）；
- 每個測試模組的已知跳過數量。

已解決的項目 MUST NOT 被讀成仍失敗。每列已知跳過 SHALL 對應一個實際的測試模組名稱。

調整清單格式 MUST NOT 增加或刪除任何項目。新增或移除項目仍依本 capability 的「仍失敗的測試必須有清單與負責的後續案」辦理。

#### Scenario: 格式調整不改內容

- **WHEN** 為了讓程式讀取而調整清單格式
- **THEN** 調整前後列出的失敗測試、偶發測試與各模組跳過數 SHALL 完全相同

#### Scenario: 已解決項目不算已知失敗

- **WHEN** 清單中某項目被標記為已解決
- **THEN** 驗證入口 SHALL 不把它當成已知失敗；該測試若失敗，SHALL 列為新失敗
