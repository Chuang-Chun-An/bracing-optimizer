# 同圖塊角撐本體模板重用提案

## 閱讀導航

- **P0 現在必讀**：本頁「快速摘要」「現況與目標」「不變事項」；精確接受邊界見[模板規格 T5／T7](specs/dxf-corner-brace-block-body-template/spec.md)。其他文件現在可先跳過。
- **P1 實作前閱讀**：[設計 D1–D6](design.md)與[任務 Stages A–F](tasks.md)；來源與驗證讀 scope／core delta，本體與候選差異讀 visible-support／body-group-selection delta。
- **P2 需要時再讀**：[端板歸屬既有規格](../../specs/dxf-corner-brace-end-plate-ownership/spec.md)與既有 B1／B2 封存紀錄；本案不改其 winner 或 25 mm 列舉演算法。

## 快速摘要

- 同一次辨識內，同一份圖塊內容的第一個合格 INSERT 完整辨識；後續合格 INSERT 直接使用其**本體模板**：以圖塊局部座標表示的選中本體幾何與來源線索引。
- **每個 INSERT 自己的有限支持與來源證據仍建立一次**，完整檢核後共用；不反覆重新建立全部投影來驗證相同 immutable 輸入。
- 每支重新檢查當次 scope、來源、權限、高程、可見長度、圍令／支撐接點、Terminal、Ownership 與正式化。模板或當地檢查不合格就沿完整流程處理。
- 同意以少量本體幾何差異換時間；開發驗收採工程幾何差異 `<=0.5 mm`、本體有限範圍長度差 `<=12.0 mm`。這是前後對照驗收界限，不是補 gap、幾何合併或人工 target 容差。
- 本案是 recognition policy 與私有 operation lifecycle 的變更；不是純等價 cache。47 秒是尚未實現的工作量上限，不承諾 116.9 秒降到 70 秒。

## 現況與目標

| 項目 | 現況 | 目標 |
|---|---|---|
| 同圖塊本體 | 各 INSERT 重新列舉、准入、分組、選擇 | 第一個合格實例建立模板；後續重用選中的本體 |
| 有限支持 | 當次 root 的投影被多個 consumer 完整重建 | 每個 INSERT 產生一次，完整結構檢核一次，再檢查 live context 後重用 |
| 原始來源 | 保留 raw／leaf／binary64／有限覆蓋 | 原樣保留；每支有自己的來源對應與完整來源圖 |
| 工程連接 | 每支判斷 | 每支重新求交、准入、歸屬與正式化 |
| 候選 ledger | 各 root 完整列舉 | 模板建立者與完整 fallback 保留完整 ledger；成功套用者記錄實際計算的模板 Body／准入／來源，不假造未列舉候選 |
| 不合格輸入 | 原完整辨識 | 原完整辨識，不因模板不適用新增工程 blocker |

## 主要流程

1. 讀取 INSERT 原始線與當次 Workflow scope，保留來源及原 WCS bits。
2. 每個 root 建立自己的 physical supports（有限原線整理出的實際支持）與可追溯證據；通過一次完整檢核。
3. 圖塊沒有合格模板時，以現有完整辨識建立第一個合格、單一來源單位的選中本體，保存局部幾何與定義內來源索引。
4. 圖塊已有合格模板時，核對內容、變換與來源綁定後，旋轉／平移本體至目前 INSERT，省略其本體候選搜尋與排名。
5. 用該支實際有限來源與當地圍令／支撐重新准入、求交、檢查 Terminal／Ownership、正式化；無法通過則清除暫存套用結果，完整辨識該 root 一次。

## 不變事項

- 不跨 root 合併支持、搬用 scope proof、elevation owner、authority 或人工 target。跨 INSERT 共用的只有當次純幾何模板與定義內來源索引。
- 不填任何正 gap，不改 `1e-10 mm` 支持等價政策、`25.0 mm`、width／slenderness／600 mm 外延／visible-length gates 或 Terminal／Ownership winner。
- Protected／pending／excluded／unknown、composite、散線及本案未支援的變換維持原流程。圖塊含多個來源單位時，這一版整 root 不使用模板，仍可由完整流程辨識多支。
- 原始 DXF、golden、saved corpus、核准 reference、manual／elevation／confirmation 資料及 serializer schema 不變；不建 persistent、cross-operation cache 或 alias registry，不改 Solver。

## Why

目前 Y05 第三層正常完整辨識 median 約 116.9 秒。76 個角撐 INSERT 共用 8 個圖塊定義，但各支仍重找本體，同一 root 的支持投影也重複重建；模板可省略本體搜尋，當次來源證據共用可處理更大的重複成本。

## What Changes

- 新增狹義、operation-local 的 Block 本體模板路徑，第一版僅支援完整可證來源的頂層、單一已證明單位、無 clipping／nested INSERT、單位正縮放與標準 XY 平面的平移／旋轉。
- 新增同 root 的不可變支持證據檢核結果重用；保留 consumer 當下的 authority／context 及逐 Body 有限來源檢查。
- **行為變更**：合格模板實例使用第一支的本體幾何，不要求與其自行重選完全相同，也不再產生每個舊候選。Formal 結果數、工程關係與真正阻擋仍須逐筆驗收。
- 以 per-instance audit、模板／fallback 原因、幾何誤差 ledger、完整端到端量測驗收，並更新私有 cached-result policy guard 讓舊派生結果重建。

## Capabilities

### New Capabilities

- `dxf-corner-brace-block-body-template`：模板資格、第一次建立、逐實例套用、來源重綁、fallback、誤差與效能驗收。

### Modified Capabilities

- `dxf-corner-brace-normalization-scope-proof`：明分跨實例純幾何模板與禁止跨 root 的 proof／權限，允許同 root 檢核事實在當次重用。
- `dxf-corner-brace-canonical-finite-support-core`：完整辨識維持完整列舉；模板實例使用局部本體變換及當地有限來源，不重算選擇幾何；root evidence 一次建立檢核。
- `dxf-corner-brace-visible-finite-support`：新增模板 branch 的幾何與候選重算例外，保留原始覆蓋、人工安全與當地 visible-length 判斷。
- `dxf-corner-brace-body-group-selection`：第一支仍依既有分組排名；合格套用者使用模板本體，真實記錄其計算範圍及前後差異。

## Impact

- 主要接線：`corner_brace_activation.py` 的候選建立／deferred activation、`corner_brace_tolerant_support.py`、`recognition.py` 的 root／Body provenance、Importer／Workflow metadata 與 runtime policy guard；幾何與映射留在 DXF 私有模組，不進 GUI／Solver。
- Architecture 增加當次純幾何跨實例共享的狹義例外；Domain 增加模板本體量測政策；Workflow 增加當次模板與檢核證據生命週期。實作驗證完成後才更新長期文件。
- 現有 G2／G5「所有 root 都完整列舉、602 筆保留、formal 幾何完全相同」及 core selected-only 逐 root 重量測條款需要本案 delta 的明確例外，不能靠 implementation 默默繞過。

## 範圍與驗收限制

**In Scope**：上述模板路徑、同 root evidence 重用、root-local fallback、來源／人工保全、完整量測與回歸。

**Out of Scope**：輪廓只算一次、跨 root 支持投影共用、模板化 Ownership 結論、一般幾何相似圖塊搜尋、nested／reflection／scale 擴充、B1/B2 非模板路徑選擇政策修改、資料／schema／Solver 改動。

Y05 目標仍為 76 支 formal、同一組 Waler／Strut，人工／高程原值不變；數量不代替逐筆驗收。其他樣本與 fallback 路徑保持原契約。0.5／12 mm 只是本案核准 corpus 與新增測例的差異驗收界限，不宣稱所有未知圖塊皆有此數學上限。超界、來源／ownership 未證或正式結果差異超出契約時停止採用並 review，不自行放寬數值。

需具體證明的技術點已列入 Stage A：模板來源線到各 root 實際有限支持的唯一映射、一次結構檢核如何取代多次 producer 重建，以及 deferred 階段的模板發布／撤銷順序。它們不授權取消當地來源證據或放寬工程規則。
