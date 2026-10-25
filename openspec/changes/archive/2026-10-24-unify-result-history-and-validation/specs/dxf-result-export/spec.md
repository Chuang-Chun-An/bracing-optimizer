# DXF 顯示目前驗證與不完整狀態

## 閱讀導航

- **P0 現在必讀**：「共同的結果範圍與失敗安全」「不合法配置在專用警告圖層標示」。
- **P1 實作前閱讀**：兩種模式同投影、design D6、tasks 第 9 組。
- **P2 需要時再讀**：來源座標、R2018、CJK 字型及碰撞避讓沿主規格；可先跳過背景辨識。

## MODIFIED Requirements

### Requirement: 共同的結果範圍與失敗安全

兩種 DXF 模式 SHALL 只輸出目前每構件唯一勾選方案，沿用 R2018、毫米、座標、暫存重讀、audit 及原子替換。可解析、可定位但工程條件不符、Gap／總長不符、待驗證或組合不完整者 SHALL 允許輸出原排列並附狀態，不因工程不合法本身拒絕；不得縮放、裁切或補料以迎合當前工程線。材料實際長度與目前線長不符時 SHALL 區分標註並附原因，不畫成符合。非有限值、不可定位、壞引用、重複選用及檔案結構／audit 錯誤仍拒絕；取消／失敗保留目的檔與 Project。

#### Scenario: 舊方案比新工程線長
- **WHEN** 修改輸入後勾選方案材料超出目前線長，但資料可解析且線可定位
- **THEN** SHALL 以實際材料長度輸出並附待驗證或已知長度違規狀態，不因原總長一致性 gate 拒絕、不縮放排列

#### Scenario: 無法定位
- **WHEN** 工程線退化成零長度，無法決定方向與標註
- **THEN** SHALL 明確失敗且不覆寫目的檔，不把允許 invalid 匯出當作猜測方向的授權

#### Scenario: 同一構件有多個可見方案
- **WHEN** 任一模式下同一構件同時有多個可見方案
- **THEN** SHALL 拒絕非唯一選用，列出構件與衝突，不取第一案或輸出雙份材料。

#### Scenario: Result-only 驗證失敗
- **WHEN** result-only 暫存檔未通過結構、座標、成果數量、圖層、block 或 audit 驗證
- **THEN** SHALL 暫存檔結構／座標／audit 失敗須保留原目的檔與 Project；不是工程不合法就拒絕。

#### Scenario: 使用者取消任一模式匯出
- **WHEN** 使用者在選擇目的檔時取消
- **THEN** SHALL 不寫入正式目的檔，不改 Project、選用、驗證或 dirty。

### Requirement: 不合法配置在專用警告圖層標示

DXF SHALL 附上本次勾選組合的目前狀態、原因及未完成構件清單；每個已輸出構件亦可辨識單支狀態與其適用組合問題。已知單支 invalid 的構件 SHALL 沿 `SD_WARNING_INVALID_RESULT` 建一筆合併全部單支原因的紅色 CJK warning；通過者不得誤標單支 invalid。待驗證／無法驗證／組合違規及缺失 SHALL 以可區分標籤的狀態註記表示，不用單支 invalid 冒充；相同構件的多個原因合併，不重複疊字。全部通過且無警告時不建立空 invalid layer；整體狀態仍可辨識。

#### Scenario: 待驗證不是 invalid
- **WHEN** 改勾選後尚未重驗
- **THEN** SHALL 標目前組合待驗證，不沿舊結果畫通過，也不僅因待驗證把每支標成工程不合法

#### Scenario: 未勾 B
- **WHEN** A／C 有可輸出材料而 B 無勾選
- **THEN** SHALL 在狀態摘要列 B 未完成、不畫 B 材料、不畫 A–C 間距通過

#### Scenario: 匯出一筆不合法 Support
- **WHEN** 匯出範圍含有不合法 Support 結果
- **THEN** SHALL 輸出實際勾選排列並在該 member 旁建立一筆紅色 CJK 單支 invalid warning，合併全部當前原因。

#### Scenario: 匯出一筆不合法 Waler
- **WHEN** 匯出範圍含有不合法 Waler 結果
- **THEN** SHALL 輸出實際勾選排列與一筆單支 invalid warning，不換尾塊、縮放或補料。

#### Scenario: 不合法配置缺少可顯示原因
- **WHEN** 一筆已 committed 的配置為不合法，但其結果 payload 沒有可顯示的工程違規原因
- **THEN** SHALL 明示不合法原因缺失並允許可解析成果匯出，不在 exporter 補算或阻擋。

#### Scenario: 匯出合法結果
- **WHEN** 匯出範圍內的構件全部合法
- **THEN** SHALL 若目前驗證已通過，不建立單支 invalid warning 或空 invalid layer；組合狀態仍另附。

### Requirement: 兩種 DXF 匯出模式使用相同警告契約

Source-backed 與 result-only SHALL 使用正式成果的相同目前驗證投影，不在 exporter 重跑工程檢核，也不 fallback 舊 valid bool 當目前通過。CJK style、穩定位置、有效顏色及警告檔案驗證沿既有契約擴充狀態註記，不改來源 DXF。缺少目前驗證標待驗證；已知 invalid 卻缺原因明示缺失；多個問題穩定完整顯示。Shared 仍按兩個實體分別輸出材料與自身警告，組合摘要不得省略一 lane 的問題。

#### Scenario: 兩模式輸出相同問題
- **WHEN** 同一勾選組合分別以兩種模式輸出
- **THEN** 狀態、原因、成員及 warning identity SHALL 等價，只沿各自座標與背景契約放置

#### Scenario: Support plan 缺少 valid
- **WHEN** 任一模式匯出一筆缺少 `valid` 欄位的可見 Support plan
- **THEN** SHALL 使用正式目前驗證投影；沒有可靠最新證明時標待驗證，不因舊 valid 缺失宣稱現在已判不合法。

#### Scenario: Support valid 與 reason 不一致
- **WHEN** 任一模式匯出一筆 `valid` 為 true 但 `reason` 非空的可見 Support plan
- **THEN** SHALL 以目前驗證為準；沒有可靠最新證明則待驗證，不任選矛盾舊 bool／reason、不重驗。

#### Scenario: Waler plan 缺少兩種 valid
- **WHEN** 任一模式匯出一筆同時缺少 `legality.valid` 與 `plan.valid` 的可見 Waler plan
- **THEN** SHALL 使用目前驗證或待驗證；可解析排列仍輸出，不因舊 bool 缺少阻擋或自動重驗。

#### Scenario: Waler legality 與 plan valid 矛盾
- **WHEN** 任一模式匯出一筆同時具有 `legality.valid` 與 `plan.valid` 且兩者值互相矛盾的 Waler plan
- **THEN** SHALL 只使用目前驗證投影；沒有可靠新證明則 pending，不按舊 legality／plan bool 任選一個。

#### Scenario: Source-backed 模式含不合法結果
- **WHEN** source-backed export 含有不合法結果
- **THEN** SHALL 只在輸出副本加入目前狀態與 warning，來源 DXF 不變。

#### Scenario: Result-only 模式含不合法結果
- **WHEN** result-only export 含有不合法結果
- **THEN** SHALL 建立結果幾何及與 source-backed 等價狀態／warning，不補背景或 Project geometry。

