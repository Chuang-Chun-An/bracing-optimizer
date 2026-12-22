# Proposal

## 閱讀導航

- **P0／現在必讀**：本文件的「問題」、「目標」與「範圍」。
- **P1／實作前閱讀**：[design.md](design.md) 的 D1～D5，以及 `dxf-elevation-pending-connections`、`support-design-zone-settings` delta。
- **P2／需要時再讀**：Brace 與 Presentation delta；既有 `0／100 mm` 初始政策、Solver 與 Project schema 不在本次變更範圍。

## 名詞

- **可靠 Review member**：來源身分唯一可追溯，且本體或軸線可靠，可進行設計分區調整。
- **Elevation pending**：正式連接在目前高程失敗，但結構化證據證明只有高程不符，且另一個既有高程可形成完整、唯一且合法的關係。
- **Formal connection**：同高程下通過完整兩端、唯一性、不同 Waler 與距離等全部硬條件。
- **Import-ready**：不存在 completion-blocking 問題。

## 問題

目前正式連接失敗會把 Brace 的 `selection_source` 改成 `unresolved`，設計分區投影又會把這類 member 排除。結果是來源與軸線仍可靠的構件失去調整高程的入口。

另一方面，可靠 Review member 不等於 Elevation pending。Y29 第一層 B12～B19 雖然都有可追溯來源與可靠 Brace 軸線，但現有 pure geometry resolver 只能找到一端 Waler，另一端沒有在既有高程形成完整合法關係。因此八支應保留在待選清單，但目前仍顯示 error，不能因想提供調整入口而降成 pending。

歷史 `Y29_test.dxf` 的 B15 是另一個案例；其 W18／W19 歧義仍須維持 error。兩份資料的 B15 不得混為同一案例。

## 目標

- 分離「設計分區待選資格」與「Elevation pending 顯示資格」。
- 讓可靠 Review member 即使正式連接未完成，仍可保留設計分區調整入口。
- 只有在結構化證據證明純粹差高程，且另一既有高程存在完整、唯一合法關係時，才顯示灰紫色 pending。
- Pending 保持 completion-blocking，且不建立或保存任何跨高程正式關係。
- 保留既有 `info` 藍色、warning 黃色、error 紅色與 critical 顯示及計數行為。

## 範圍

### In Scope

- 建立最小 typed assessment，分別表達 geometry eligibility、目前正式關係、跨高程 probe、設計分區資格及顯示分類。
- 修正設計分區資格，不再直接因 `selection_source == "unresolved"` 排除可靠 member。
- Brace pending 使用既有 pure geometry helpers，維持完整兩端、唯一性、不同 Waler及 `<= 600 mm` 規則。
- Strut 在 focused tests 證明安全後，才使用相同 pending 規則。
- CornerBrace 第一版不推論 pending；仍使用既有正式辨識與錯誤狀態。
- 加入 Y29 B12～B19 逐支待選資格及顯示分類的 regression coverage。
- 覆蓋重算、Pause／Resume、exclude／restore 與不保存 stale host identity 的生命週期。

### Out of Scope

- 不改 `0／100 mm` 初始政策，也不增加預設值確認。
- 不允許跨高程正式連接。
- 不修改 `600 mm`、完整兩端、唯一性、不同 Waler 等硬條件。
- 不修改 `info` producer 或雙圍令藍色。
- 不修改 Solver、材料政策、Project schema 或 persistence schema。
- 不為 CornerBrace 複製第二套 Body／Waler／Strut／Terminal／Ownership 幾何算法。

## Capabilities

### New Capabilities

- `dxf-elevation-pending-connections`：定義不提交關係的跨高程評估、pending 邊界及 blocking 行為。

### Modified Capabilities

- `support-design-zone-settings`：以可靠 Review member 判斷待選資格，不以 pending 或正式連接完成作為必要條件。
- `dxf-review-engineering-data-presentation`：由 Review projection 顯示 pending，並維持既有 severity 行為。
- `brace-axis-waler-extension`：可靠 Brace 軸線可供資格與 probe 使用，但歧義、同一 Waler、缺端及超距離仍為 error。

## 影響

- **DXF Review assessment**：新增只承載結構化事實的暫態評估，不提交 host identity。
- **設計分區投影**：可靠 member 可保留調整入口；待選資格與顯示分類分離。
- **Presentation**：新增灰紫色 pending projection category；底層 blocking error 與 completion gate 保持有效。
- **生命週期**：任何高程或來源變更後都從 active sources 完整重算，不保存跨高程 Waler／Strut identity。
- **架構**：不影響 Domain、Algorithms、Solver 或 Project schema。
