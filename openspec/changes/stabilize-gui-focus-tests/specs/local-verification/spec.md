## 閱讀導航

- **必讀**：ADDED「需要前景視窗的測試模組必須一次只跑一個」。
- **條件式閱讀**：實作標記檢查時，讀同一 Requirement 的「漏標記」Scenario。
- **可先跳過**：`local-verification` 其餘 Requirement（判定分類、偶發重跑、狀態檔、結束碼、乾淨取出目錄）不變。

## ADDED Requirements

### Requirement: 需要前景視窗的測試模組必須一次只跑一個

測試模組可在原始碼頂層宣告 `VERIFY_REQUIRES_FOREGROUND = True`，表示它的測試依賴 Windows 前景視窗（鍵盤焦點）。驗證入口 SHALL 以讀取原始碼文字的方式辨識此宣告，MUST NOT 為此匯入測試模組。

平行階段中，有此宣告的模組 SHALL 在任何時刻至多只有一個在執行；它們與沒有宣告的模組 SHALL 可以同時執行。同時執行的模組總數 MUST NOT 超過指定的 worker 數。worker 數為 1 時，所有模組依序執行。

此宣告 MUST NOT 改變失敗與跳過的分類、偶發重跑方式、狀態檔內容格式或結束碼規則。

測試原始碼中直接呼叫 `focus_get(`、`focus_force(` 或 `focus_displayof(` 的 `tests/test_*.py` 模組 SHALL 帶有此宣告（假物件的方法定義，例如 `def focus_get(`，不算呼叫）；驗證工具自身的測試 SHALL 檢查這件事，漏標時該測試失敗並列出模組名稱。

以下屬於 Implementation Detail：前景模組彼此的執行順序、它們佔用哪一個 worker 名額、宣告的文字比對方式。

#### Scenario: 兩個前景模組不會同時執行

- **WHEN** 以 2 個以上 worker 執行，且有兩個模組都宣告需要前景
- **THEN** 這兩個模組的執行時段 SHALL 不重疊

#### Scenario: 前景模組與一般模組可同時執行

- **WHEN** 以 2 個以上 worker 執行，有一個宣告需要前景的模組與一個一般模組
- **THEN** 兩者 SHALL 可以同時執行，總同時數不超過 worker 數

#### Scenario: 分類不受宣告影響

- **WHEN** 同一組模組分別在有、無前景宣告的情況下執行，測試結果相同
- **THEN** 新失敗、新跳過、已知失敗、偶發重跑通過的分類 SHALL 相同

#### Scenario: 漏標記

- **WHEN** `tests/` 中某個 `test_*.py` 模組直接呼叫 `focus_get(`，但沒有宣告 `VERIFY_REQUIRES_FOREGROUND = True`
- **THEN** 驗證工具自身的標記檢查測試 SHALL 失敗並列出該模組
