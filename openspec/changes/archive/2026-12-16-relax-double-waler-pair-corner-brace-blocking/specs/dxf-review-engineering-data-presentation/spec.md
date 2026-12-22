# dxf-review-engineering-data-presentation 差異規格

## 閱讀導航

- **P0 現在必讀（1 項）**：MODIFIED「雙圍令關聯錯誤須投影至兩支成員」的第一、二段，以及新增的 scenario「未解角撐只在自身顯示錯誤」。
- **P2 需要時再讀**：其餘文字與主規格相同。

## MODIFIED Requirements

### Requirement: 雙圍令關聯錯誤須投影至兩支成員

當已辨識雙圍令中一支具有直接支撐或斜撐 blocking error，且該 error 使整組目前不可完成或不可共同計算時，DXF Review SHALL 將直接受影響的 Waler 顯示為 error，並將其伙伴顯示為 partner-propagated error。兩支在清單、問題詳細資訊與工程預覽中均 SHALL 使用既有 error 紅色與優先序。

未解角撐關係不參與雙圍令配對評估，MUST NOT 讓兩支圍令顯示直接或伙伴連動 error；該角撐 SHALL 只在自身顯示錯誤。直接 blocking error MUST 可追溯至目前仍有效的構件及其正式或未解關係；成功單位的落選調查、舊快照錯誤或依當前政策未執行的端部分析，MUST NOT 單獨觸發紅字連動。若來源證據無法唯一歸屬 child subject，系統 SHALL 如實顯示範圍待釐清及既有阻擋，MUST NOT 猜成 W7-only direct error 或宣稱 W8 無連接。

直接 error SHALL 說明該 Waler 的哪一類關係尚未完成；伙伴連動 error SHALL 明示問題源自哪一支伙伴，並明示本支是否仍無直接連接。Presentation MUST NOT 解析中文訊息、共同 source handle、顏色或顯示 ID 自行猜測關係；兩種 error 必須來自同一份結構化、可追溯且以目前 pair／subjects 為範圍的影響投影。

紅色表示目前工程資料尚未完成，不等於雙圍令身分失敗。若 pair 身分與原組工程線 proof 仍成立，Review MUST 保留「已辨識為雙圍令」事實，且伙伴連動 error MUST NOT 被描述為伙伴自己的支撐、斜撐或工程線失效。

若目前沒有相關 blocker，兩支 SHALL 保留既有 info／success 與其他實際問題的正常優先序，不得因歷史 Y05 症狀、本體候選數或其他來源的全案錯誤而固定顯示紅字。正常 pair 的說明 SHALL 表達「已辨識為雙圍令」，不得把成功的辨識 info 格式化為檢核失敗。紅字 impacts 只呈現同一工程 blocker 的受影響構件；實際完成／計算 gate MUST 仍可證明被該 blocker 阻擋，不得用顏色取代 gate，亦不得將兩支的顯示影響重複計為兩個來源錯誤。

#### Scenario: 正常 Y05 保留正常狀態

- **WHEN** 正常 Y05 第三層角撐已完整正式化、沒有與 W7／W8 相關的 blocker，兩支工程線有效
- **THEN** W7／W8 SHALL 保留正常雙圍令 info／success 顯示及成功語意，不新增本 change 的直接或伙伴 error
- **AND** 系統 SHALL 保留其他構件原有問題，不把全案仍不可匯入當成 W7／W8 必須紅字的理由

#### Scenario: W7 直接錯誤與 W8 伙伴連動錯誤

- **WHEN** 受控錯誤案例有目前有效且可追溯至 W7 child subject 的支撐或斜撐 relationship error，目前完整證據排除 W8 的直接或 pending 關係，且兩支仍為已證明的原同源 pair
- **THEN** W7 SHALL 以直接原因顯示紅字，W8 SHALL 以「伙伴 W7 尚有支撐辨識問題」（斜撐時為「斜撐辨識問題」）顯示紅字
- **AND** W8 的詳細資訊 SHALL 明示本支未發現直接連接，不得顯示 W8 自己有支撐、斜撐問題或沒有合法工程線

#### Scenario: 未解角撐只在自身顯示錯誤

- **WHEN** 雙圍令 W7／W8 附近有未解角撐，不論目標未知、只有共同 root，或候選包含任一支
- **THEN** 該角撐 SHALL 顯示自身錯誤；W7／W8 MUST NOT 因該角撐顯示直接或伙伴連動紅字，雙圍令狀態 SHALL 維持原樣

#### Scenario: 錯誤修正後兩支一起恢復

- **WHEN** 直接關係 blocker 已由目前來源正式解決，且 pair 沒有其他 error／critical
- **THEN** Review SHALL 從目前事實重建兩支狀態，移除直接及伙伴連動 error，恢復既有雙圍令 info／success 顯示

#### Scenario: 真正影響兩支時不得只標伙伴連動

- **WHEN** 兩支各自都有正式或 subject-level pending 關係，或 pending 候選確實同時包含兩支
- **THEN** 系統 SHALL 依每支自己的直接證據顯示 error，不得把其中一支降成只有伙伴連動，也不得宣稱任一支為已證明的無連接側

#### Scenario: 非配對 Waler 不受傳播

- **WHEN** W7 的直接關係 error 存在，但 W9 不是 W7 目前完整綁定的雙圍令伙伴
- **THEN** W9 MUST NOT 因鄰近、同 handle 字串、舊伙伴或曾經配對而收到 W7 的 propagated error

#### Scenario: 落選調查不讓正常 pair 變紅

- **WHEN** 角撐單位已成功，只有其落選假設保留停止原因供調查，且目前沒有其他相關 blocker
- **THEN** Review MUST NOT 由該落選原因新增 W7 direct error 或 W8 partner error，SHALL 保留既有非阻擋調查紀錄

#### Scenario: 只有共同 root 的未解問題不得猜配

- **WHEN** 有效支撐或斜撐關係問題仍阻擋，但只能定位 W7／W8 共用 root，無法確認它只屬於 W7
- **THEN** Review SHALL 表達關係範圍待釐清並保留既有阻擋，MUST NOT 顯示「W8 未發現直接連接」作為零連接證明，也不得產生虛構的 W7-only 直接原因
