# DXF Review 工程資料呈現增量規格

## 閱讀導航

| 優先級 | 要回答的問題 | 本文件段落 | 可先跳過 |
| --- | --- | --- | --- |
| P0 現在必讀 | 警告至少要說清楚哪些資訊？ | 「診斷說明必須保留判讀所需資訊」 | 先不讀單位與欄名細節 |
| P0 現在必讀 | 顯示補強可以改變來源、問題歸屬或工程結果嗎？ | 「顯示補強不得改變診斷 identity 與 ownership」、「顯示重算必須重用既有 helper 且只產生投影」 | 無 |
| P0 現在必讀 | 各畫面的嚴重度與中文用語是否一致？ | 「所有診斷入口必須使用一致的中文語意」 | 無 |
| P1 實作前閱讀 | 角撐原因與量測值如何呈現？ | 「角撐診斷必須區分可採取不同動作的原因」、「工程數值必須顯示單位」 | 雙路支撐另見其增量規格 |
| P2 需要時再讀 | 既有問題 identity 與 detail projection 規則 | 主規格 `openspec/specs/dxf-review-engineering-data-presentation/spec.md` | 本 change 不修改辨識與阻擋規則 |

本文件只補強使用者可見的診斷 contract。診斷 severity、blocking truth、正式工程 identity、問題 ownership、辨識結果與匯入條件仍以既有主規格為準；候選、競爭、暫採或忽略對象不得被加入診斷的 `source_handles` 或 `member_ids`。

## ADDED Requirements

### Requirement: 診斷說明必須保留判讀所需資訊

系統 SHALL 讓每一則 DXF Review 診斷說明清楚交代「發生什麼、影響哪個構件或端點、目前結果為何、使用者應檢查什麼」。當 canonical candidate outcome、terminal topology、association result、producer message 或既有 helper 的 structured display projection 包含正式構件 ID、來源定位、端別、候選或競爭構件及暫採結果時，顯示投影 MUST 保留這些可定位資訊，不得以通用文案取代。若 warning 已有暫採結果，說明 MUST 明示該結果仍需確認；若 blocking 診斷沒有建立正式結果，說明 MUST 明示尚未建立連接或關聯。顯示文案不得反向決定正式 identity、問題 ownership、候選 winner 或 blocking truth。

#### Scenario: 端點歧義 warning 顯示候選與暫採結果

- **GIVEN** 一個支撐或斜撐端點同時符合多支圍令，且 canonical 結果已暫採其中一支圍令
- **WHEN** 系統在全部問題清單或選取構件明細顯示該 warning
- **THEN** 說明 SHALL 顯示構件正式 ID、起點或終點、候選圍令的正式 ID 或來源 handle，以及目前暫採的圍令
- **AND** 說明 SHALL 提醒使用者確認候選與暫採結果
- **AND** 該訊息仍 SHALL 保持既有 warning severity 與非阻擋狀態

#### Scenario: 端點歧義 blocking 診斷不得暗示已有結果

- **GIVEN** 一個端點因歧義而未建立正式圍令連接
- **WHEN** 系統顯示該 blocking 診斷
- **THEN** 說明 SHALL 顯示端別與可取得的候選圍令定位資訊
- **AND** 說明 SHALL 明示尚未建立正式連接
- **AND** 說明 MUST NOT 使用「目前採用」或其他暗示已有正式結果的文字

#### Scenario: 中間柱多解顯示候選支撐與暫採關聯

- **GIVEN** 一支中間柱同時符合多支支撐，且 canonical 結果已暫採一支支撐
- **WHEN** 系統顯示該 warning
- **THEN** 說明 SHALL 列出可取得的候選支撐正式 ID 或來源 handle
- **AND** 說明 SHALL 以中文指出目前暫採的單支關聯及需要確認的事項
- **AND** 說明 MUST NOT 使用未定義的內部名稱代表暫採結果

#### Scenario: 競爭證據被忽略時仍可定位

- **GIVEN** 診斷表示系統採用一組證據而忽略另一組競爭證據
- **WHEN** 顯示資料已包含被採用與被忽略來源的正式 ID 或 handle
- **THEN** 說明 SHALL 分別標示被採用與被忽略的來源
- **AND** 說明 SHALL 指出使用者需要檢查的幾何或構件關係

#### Scenario: legacy Strut 歷史細節不可重建時保守顯示

- **GIVEN** legacy Strut 診斷可取得候選或已採用圍令，但無法可靠取得 exact terminal 或 producer-time 歷史距離排序
- **WHEN** 系統建立使用者可見說明
- **THEN** 系統 SHALL 顯示可證實的候選或採用資訊與保守中文提示
- **AND** 系統 MUST NOT 以 current geometry 的近似結果冒充 producer-time 歷史排序
- **AND** 系統 MUST NOT 為此建立通用 `DiagnosticDisplayContext`

### Requirement: 顯示重算必須重用既有 helper 且只產生投影

當所需顯示資訊未直接保存在診斷中，但可由 authoritative geometry、既有 immutable context、相同 effective `GeometryTolerances` 及既有 recognition／application helper deterministic 重建時，系統 SHALL 透過該 helper 建立 immutable display projection。Formatter MUST 只格式化 structured result，不得自行複製幾何推導。重算 MUST NOT 重新選 winner、採用新正式結果、修改 formal／provisional state、改變或重新解釋人工決定，亦不得新增診斷。

#### Scenario: authoritative Strut 距離與投影由既有 helper 重算

- **GIVEN** authoritative Strut 已保留 terminal topology 與 competing Waler identities，且有效 geometry／tolerances 可取得
- **WHEN** 顯示需要候選距離或 projection
- **THEN** 系統 SHALL 使用原 recognition helper 與相同 tolerances 建立 display projection
- **AND** formatter MUST NOT 自行計算距離、projection、side 或 ambiguity
- **AND** 重算 MUST NOT 為 blocking ambiguity 選出或提交 winner

#### Scenario: 中間柱候選由既有 association helper 重建

- **GIVEN** 一支中間柱需要顯示多個 Support options
- **WHEN** 系統建立診斷 display projection
- **THEN** 系統 SHALL 重用 `column_association_options()`、`ambiguous_column_repair_options()` 或 `plan_column_association_repair()` 的既有計算
- **AND** projection SHALL 使用原流程相同的 geometry 與 tolerances
- **AND** projection MUST NOT 寫回正式 association 或改變人工選擇

#### Scenario: current overlap 重算不得重播歷史競爭

- **GIVEN** Waler 診斷需要顯示 current active overlap facts
- **WHEN** 系統使用既有 overlap／terminal evidence helper 建立 projection
- **THEN** projection SHALL 只描述目前 active geometry 與 authority
- **AND** 系統 MUST NOT 以重算結果覆蓋人工正式結果或重新宣稱歷史 winner／ignored evidence

#### Scenario: 相同有效 context 不可取得時不得近似重算

- **GIVEN** 系統無法取得原辨識相同的 authoritative geometry、immutable context 或 effective tolerances
- **WHEN** 建立診斷說明
- **THEN** 系統 SHALL 使用不虛構細節的保守中文說明
- **AND** 系統 MUST NOT 以新參數重算並呈現為原診斷事實

### Requirement: 顯示補強不得改變診斷 identity 與 ownership

系統 MUST 保持每一筆既有診斷的 `source_handles` 與 `member_ids` 完全不變。候選、競爭、暫採、被忽略或僅供說明的構件 MUST NOT 被新增至這兩個欄位；顯示層 MUST NOT 以這兩個欄位承載新的 display payload。若必要顯示資訊既不能直接取得、也不能依前述安全條件重算，系統 MUST 使用不虛構候選的保守說明。本 change MUST NOT 新增通用 display sidecar。

#### Scenario: 全部診斷在文案修改前後維持相同 identity

- **GIVEN** 同一組 DXF 輸入、設定與使用者決策在本 change 前後產生診斷
- **WHEN** 比較每一筆診斷的順序、severity、code、role、`source_handles` 與 `member_ids`
- **THEN** `source_handles` 與 `member_ids` SHALL 逐筆完全相同
- **AND** 文案補強 MUST NOT 新增、刪除、重排或正規化這兩個欄位中的值

#### Scenario: 候選資訊不改變問題歸屬

- **GIVEN** 一筆診斷需要顯示候選、競爭、暫採或被忽略構件
- **WHEN** 系統建立全部問題清單與構件問題明細
- **THEN** 顯示資訊 SHALL 從 identity／ownership 欄位以外的既有結構化事實取得
- **AND** 候選構件 MUST NOT 因被顯示而新增為該問題的 owner 或來源排除對象

#### Scenario: 結構化顯示事實不足時安全降級

- **GIVEN** 完成後的診斷資料無法可靠取得端別、完整候選集合、暫採結果或原因 variant
- **WHEN** 系統建立使用者可見說明
- **THEN** 系統 SHALL 顯示不虛構細節的保守中文說明
- **AND** 系統 MUST NOT 解析任意 message 字串重建 identity
- **AND** 系統 MUST NOT 把候選加入 `source_handles` 或 `member_ids` 以補足資料

### Requirement: 角撐診斷必須區分可採取不同動作的原因

系統 SHALL 依 canonical 診斷事實，分別呈現角撐「找不到合格配對」、「存在多組合格配對」、「相關構件為零長度」、「支撐孔位超出可用範圍」及「實測長度無效」等不同原因。當相關構件可被定位時，說明 MUST 顯示其正式 ID 或來源 handle。不同原因不得被壓縮成同一句無法判斷下一步的通用訊息。

角撐初始連接原因 SHALL 由既有 `build_corner_brace_connections(result, tolerances)` evaluation 抽出的 typed structured result 提供，並與原流程共用相同演算法與 tolerances。只有現行流程已存在的 `CORNER_BRACE_CONNECTION_INVALID` 診斷可套用此顯示補強；display evaluation MUST NOT 產生、加入、刪除或重排任何診斷。同 code 的其他 producer 情境若不符合 initial evaluation，MUST 保留可證實的 producer 內容或使用安全 fallback。

#### Scenario: 沒有合格角撐配對

- **GIVEN** 角撐沒有任何符合既有工程條件的支撐與圍令配對
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示「找不到合格配對」
- **AND** 說明 MUST NOT 描述為「有多組候選」或僅寫「無法唯一確認」

#### Scenario: 存在多組合格角撐配對

- **GIVEN** 角撐存在兩組以上符合既有工程條件的支撐與圍令配對
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示「存在多組合格配對」
- **AND** 說明 SHALL 在資料可取得時列出候選支撐與圍令的定位資訊

#### Scenario: 零長度相關構件可被定位

- **GIVEN** 角撐計算因某支相關構件為零長度而無法完成
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 指出零長度構件的類型及正式 ID 或來源 handle
- **AND** 說明 MUST NOT 只顯示「幾何無效」

#### Scenario: 孔位超界與實測長度無效分開呈現

- **GIVEN** 一筆角撐診斷的 canonical 原因為支撐孔位超出可用範圍
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示孔位超出範圍
- **AND** 說明 MUST NOT 同時把原因寫成「孔位或實測長度無效」

- **GIVEN** 另一筆角撐診斷的 canonical 原因為實測長度無效
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示實測長度無效
- **AND** 說明 MUST NOT 暗示孔位一定超出範圍

#### Scenario: 角撐顯示重算不新增診斷

- **GIVEN** Corner Brace initial evaluation 可重建五種 failure reason，但現行訊息序列只包含既有 producer 已建立的診斷
- **WHEN** 系統建立角撐 display projection
- **THEN** 系統 SHALL 只補強既有 `CORNER_BRACE_CONNECTION_INVALID` 的說明
- **AND** 訊息數量、順序、severity、code、role、`source_handles` 與 `member_ids` SHALL 完全不變
- **AND** 同 code 的非 initial-connection producer 診斷 MUST NOT 被誤分類為五種原因

### Requirement: 診斷中的工程數值必須顯示單位

系統 SHALL 為 DXF Review 診斷中呈現的工程量測值顯示明確單位；同一訊息中的數值精度 SHALL 維持既有顯示精度，不得因補上單位而改變判定值。

#### Scenario: 候選端點距離顯示毫米

- **GIVEN** 候選端點診斷包含端點至圍令的距離
- **WHEN** 系統顯示該距離
- **THEN** 數值後 SHALL 顯示 `mm`
- **AND** 顯示值 SHALL 與 canonical 診斷使用的距離值一致

### Requirement: 所有診斷入口必須使用一致的中文語意

系統 SHALL 在全部問題清單、選取構件問題明細、右側辨識警告、驗證總覽及處理建議中使用一致的繁體中文使用者語意。使用者入口 MUST NOT 直接顯示 diagnostic code、大寫底線 token 或其他內部識別字；已知 token SHALL 映射為明確中文，未知 token SHALL 使用不洩漏原值的安全中文 fallback。問題明細中代表人類可讀分類的欄位 SHALL 標示為「類型」。驗證總覽的嚴重度呈現 SHALL 取自同一筆 canonical 診斷，不得自行升降級。

#### Scenario: 重複構件辨識警告不顯示內部 token

- **GIVEN** 選取構件的辨識警告包含已知內部 token `DUPLICATED_COMPONENT`
- **WHEN** 系統顯示右側辨識資料
- **THEN** 畫面 SHALL 顯示可理解的繁體中文重複構件說明
- **AND** 畫面 MUST NOT 顯示 `DUPLICATED_COMPONENT`

#### Scenario: 未知辨識 token 使用安全 fallback

- **GIVEN** 選取構件包含目前顯示 catalog 未知的內部辨識 token
- **WHEN** 系統顯示右側辨識資料
- **THEN** 畫面 SHALL 顯示一般性的中文辨識註記
- **AND** 畫面 MUST NOT 顯示原始 token 值

#### Scenario: 問題明細欄位表示中文類型

- **GIVEN** 選取問題的顯示分類為人類可讀中文文字
- **WHEN** 系統顯示問題明細
- **THEN** 該欄位標籤 SHALL 為「類型」
- **AND** 畫面 MUST NOT 以「代碼」暗示內容是 diagnostic code

#### Scenario: 托梁未關聯在清單與總覽皆為 warning

- **GIVEN** canonical 診斷將托梁未關聯分類為 warning
- **WHEN** 使用者同時查看全部問題清單與驗證總覽
- **THEN** 兩處 SHALL 都以 warning 語意呈現
- **AND** 驗證總覽 MUST NOT 將同一診斷顯示為 error
- **AND** 匯入可否繼續 SHALL 維持 canonical blocking truth

#### Scenario: 同一診斷在全域與明細保持相同核心說明

- **GIVEN** 同一筆診斷同時出現在全部問題清單與選取構件明細
- **WHEN** 兩個入口建立顯示投影
- **THEN** 兩處 SHALL 顯示相同的類型、severity 及核心說明
- **AND** 任何為版面縮短的顯示 MUST NOT 移除候選、暫採結果或定位資訊

### Requirement: 診斷 catalog 必須維持既有 90-code 完整性

系統 SHALL 維持既有 90 個 DXF Review diagnostic codes 的完整且互斥分類。清晰化 change MUST NOT 新增或刪除 code；每個 producer code MUST 恰好屬於 preserve、formatter 或 fallback 其中一類，且需要 formatter 的 code MUST 有對應 formatter 與中文顯示類型。

#### Scenario: 清晰化後仍完整覆蓋 90 個 codes

- **GIVEN** 本 change 完成所有允許的文案與 formatter 調整
- **WHEN** 系統比較 producer inventory 與診斷 catalog
- **THEN** 兩者 SHALL 包含完全相同的 90 個 diagnostic codes
- **AND** 三個 description-source 分類 SHALL 互斥且聯集等於完整 inventory
- **AND** 只有 `CORNER_BRACE_CONNECTION_INVALID` 可在共用既有 helper 的 typed initial evaluation 完成後由 preserve 移至 formatter，其餘 89 個 code 的 description-source 分類 MUST 保持不變

#### Scenario: 角撐 typed evaluation 尚未可用時不得假裝完成分類移動

- **GIVEN** 系統尚未從既有 initial connection helper 提供 deterministic 且不影響 identity 的 typed reason evaluation
- **WHEN** 執行 diagnostic catalog completeness 檢查
- **THEN** `CORNER_BRACE_CONNECTION_INVALID` SHALL 維持既有 preserve 分類
- **AND** 系統 MUST NOT 只靠解析 message 來建立五類 formatter
