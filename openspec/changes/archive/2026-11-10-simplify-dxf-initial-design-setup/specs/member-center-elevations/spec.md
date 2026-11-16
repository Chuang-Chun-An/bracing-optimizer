# member-center-elevations 行為變更

## 閱讀導航

- **P0 現在必讀**：初次 0／100 的適用範圍、有效值與刻意缺值的區別。
- **P1 實作前閱讀**：本檔全部修改條款及 scenarios；初始化總則見 [初始設定規格](../dxf-review-initial-design-settings/spec.md)，技術方案見 [design.md](../../design.md)。
- **P2 需要時再讀**：main spec 的其他既有 Requirements；本次不涉及的 Solver 評分、搜尋與輸出可先跳過。

## MODIFIED Requirements

### Requirement: 中心高程數值必須有明確單位與未設定語意

高程 SHALL 是相對共同基準的構件中心高程，m 輸入、三位小數顯示、0.001 m 解析度，保存整數 mm。正值、零、負值皆合法；未設定 MUST 與真實 0.000 m 區分。超出精度的非零尾數、非有限值、布林及非數字 SHALL 拒絕，不靜默取整；-3.5000 與 -3.500 等價。Column 不設定高程；不得從 DXF Z、材料、XY、檔名或鄰區猜測真實高程；全新 v2 DXF 來源只按本 change 明定的使用者用途分類初始化 0／100 mm，這不是樓層推測。XY 投影不改高程。

v2 一般構件 SHALL 從唯一分區取得高程，托梁從獨立設定取得；全新 v2 DXF 來源 SHALL 依初始設定規格，在辨識前取得第二層圍令 100 mm、其餘適用來源 0 mm，並於發布時建立正常分區／托梁設定。保留有效初始值 SHALL 視為已設定高程，不須另行確認。非本次 DXF 初始化的 Main／CAD 新建未分區者及已有缺值 SHALL 維持未設定，不以通用 reading fallback 補零。分區／托梁高程欄留白 SHALL 明確表示未設定，確定後解除其有效高程並標待設定，可隨不完整草稿保存；不是舊個別欄位空白 no-op。所有 v2 來源必須顯示以便辨識。舊模式尚未轉換的既有個別欄位空白 SHALL 保持原 no-op、不清舊值及 dirty，不拿來覆寫 v2。

#### Scenario: 正負零與精度
- **WHEN** 分區分別輸入 3.5、0、-3.5、-3.5001 或 -3.5000
- **THEN** SHALL 正確接受前三者及最後者、拒絕超精度者；未設定不顯示零，失敗不改正式狀態

#### Scenario: 清空分區高程與新建
- **WHEN** 在草稿清空 A 區高程後確定，或透過非 DXF 初始化入口新增未分區 S1
- **THEN** A 區成員及 S1 SHALL 高程待設定，不從舊個別值／預設零補回；計算依 gate 停止

#### Scenario: 個別欄位空白提交不變更
- **WHEN** 尚未轉換的舊模式使用者在 Review 或 Main 個別高程欄留白後提交
- **THEN** SHALL 保留原值、dirty、確認與 results，回報無變更；v2 分區／托梁欄留白依新未設定語意，不套個別空白 no-op

#### Scenario: 正負與零都可設定
- **WHEN** 使用者分別輸入 `3.5`、`0`、`-3.5`
- **THEN** 系統 SHALL 分別保存並顯示 `3.500`、`0.000`、`-3.500 m`，零不得顯示為未設定

#### Scenario: 精度不可被靜默捨入
- **WHEN** 使用者輸入 `-3.5001`、NaN、Infinity 或非法字串
- **THEN** 系統 SHALL 拒絕輸入並保留原值
- **AND** `-3.5000` SHALL 可作為與 `-3.500` 等價的精確值接受

#### Scenario: 局部座標與中間柱
- **WHEN** 使用者切換 XY 座標系或選取中間柱
- **THEN** 既有中心高程 SHALL 不因 XY 轉換改變，中間柱 SHALL 不顯示可編輯高程

#### Scenario: 初次 0 與第二層 100 是有效資料
- **WHEN** 全新 v2 DXF Review 依使用者用途分類辨識第一層與第二層圍令及支撐
- **THEN** SHALL 建立正常設定，第一層／支撐為 0.000 m、第二層為 0.100 m，保留預設不產生高程缺值或預設值提醒

#### Scenario: 已有缺值不初始化
- **WHEN** 既有 Project／paused Review 缺值、來源 requires_review，或使用者明確清空後重辨識
- **THEN** SHALL 保留原狀，不以全新 DXF 的初始政策補零或補 100

