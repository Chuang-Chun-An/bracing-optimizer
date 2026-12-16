# paused-dxf-review-source-relink 差異規格

## 閱讀導航

- **P0 現在必讀（1 項）**：新增的 Requirement「相同來源重開必須保留暫存成果與人工工程線」。
- **P1 實作前閱讀**：主規格「CAD來源工程線decision必須保存為canonical intent」「Canonical row必須嚴格驗證並正規化legacy Waler」「Same-fingerprint與EXACT_MATCH依current exact source重建」。
- **P2 需要時再讀**：其他 Requirement 不受影響，可以跳過。

## ADDED Requirements

### Requirement: 相同來源重開必須保留暫存成果與人工工程線

暫停時保留在記憶體中的辨識成果，SHALL 帶有一個成果適用條件的摘要。摘要 SHALL 只由存檔後重開會讀回的內容計算，暫停端與重開端 SHALL 使用相同的正規化內容。成果適用條件包括：
- 高程；
- 人工修改；
- 排除來源；
- 設計設定；
- 確認紀錄；
- 不依賴高程的來源清單。

來源、用途分類與上述條件都沒有改變時，重開 SHALL 沿用暫存成果，不重新辨識。任何一項條件實際改變時，系統 SHALL 捨棄暫存成果並重新辨識。摘要 MUST NOT 寫入存檔。

人工工程線重播 SHALL 只在存檔來源的每一個圖元代碼都存在於目前圖面時建立或更新構件。存檔來源含目前圖面沒有的代碼時，該人工修改 SHALL 列為待確認，MUST NOT 建立構件，也 MUST NOT 把不存在的代碼寫入構件來源。

使用者套用 CAD 人工工程線後，保存的人工修改 SHALL 記錄使用者指定的兩個端點。斜撐因連接圍令而延伸的端點屬於重算結果，MUST NOT 取代使用者指定的端點被保存。

#### Scenario: 辨識後立即暫停再重開

- **WHEN** 含角撐的圖辨識完成後暫停，重開時來源、用途分類、高程與人工修改都沒有改變
- **THEN** 系統 SHALL 沿用暫存成果，畫面 SHALL 顯示與暫停前相同的構件

#### Scenario: 暫停後條件改變

- **WHEN** 暫停後存檔中的高程、人工修改、排除來源或設計設定與暫存成果計算時不同
- **THEN** 系統 SHALL 捨棄暫存成果並重新辨識

#### Scenario: 人工圍令工程線的來源含不存在的代碼

- **WHEN** 存檔的人工圍令工程線來源為一個存在的 LINE 加上一個目前圖面沒有的代碼
- **THEN** 重播 SHALL 不建立圍令，並將該人工修改列為待確認

#### Scenario: 舊存檔的人工圍令正式化

- **WHEN** 舊存檔的人工圍令只記錄舊欄位「已正式化」，且來源與兩個端點有效
- **THEN** 讀檔 SHALL 依「Canonical row必須嚴格驗證並正規化legacy Waler」轉為相同的採用決策，重播 SHALL 建立人工正式圍令

#### Scenario: CAD 人工工程線存檔後重開

- **WHEN** 使用者對支撐或圍令套用 CAD 人工工程線，存檔後重開或重新辨識
- **THEN** 構件 SHALL 位於使用者指定的端點，MUST NOT 退回原本自動辨識的線

#### Scenario: 斜撐延伸後存檔

- **WHEN** 使用者對斜撐套用 CAD 線，斜撐連接圍令後端點被延伸
- **THEN** 保存的人工修改 SHALL 是使用者指定的端點，而不是延伸後的端點
