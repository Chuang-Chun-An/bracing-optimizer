# 封存紀錄：skip-corner-brace-template-outline-reanalysis

## 閱讀導航

- **P0 現在必讀**：本頁「封存範圍與結果」「保留的限制」。
- **P1 審查／後續實作前閱讀**：[驗證報告](verification-report.md)、[proposal 的後續獨立工作](proposal.md#後續獨立工作)、[tasks](tasks.md)。
- **P2 需要時再讀／可先跳過**：[同步與封存核對紀錄](../../../../tmp/skip_corner_brace_template_outline_reanalysis/archive-20261207/)、[原始測試與量測](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/)、[效能回退調查](../../../../tmp/y05_slowdown_20261206/report.md)。

## 封存範圍與結果

使用者於2026-12-07確認先同步main specs再封存；本次僅封存已驗證的模板安全資格、完整可靠本體集合與合格後續實例省略重型端部／Ownership分析。27／27 tasks完成，六項能力同步新增T8一項、修改26項requirements；Purpose、未涉及requirements及所有原有scenario標題保留，重新合併具冪等性。主規格strict validation為82／82通過，change strict validation通過。同步前後檔案、差異與規則快照保存於上述封存核對目錄。

既有實測結果保持：Y05第三層76支formal與關係、264筆Body／admission；58個後續root實際省略重型graph／contour／outline／anchoring／Ownership，18個保留完整後段。各root仍保留自己的支持投影、獨立audit、cuts、來源重綁與當地工程／權限檢查。完整World允許差異依驗證報告明列，不宣稱所有World欄位完全相同。

本輪只同步規格、修正封存文件及搬移change，未修改production、tests、DXF、golden、saved corpus或核准reference；未新增工程容差、B2選擇規則或H350正式化工作。

## 保留的限制

- 正式GUI及既有測試證據保留。原repository suite為4438項：4351通過、23 failures、13 errors、51 skipped；不稱全綠。核准契約故障探針遷移後相關安全／交易／boundary測試68／68通過，剩餘35案例分類為32個既存／獨立問題、3個資料／GUI時序問題，逐案證據及原始log不改。
- 完整wall-time效能仍為**inconclusive**。同版本兩模式各暖機一次、正式五次，控制／新路徑中位200.749／173.227秒，波動及較慢樣本全保留，不承諾穩定加速。
- 後續調查已確認新版雙圍令完整證據簽章有新增整合成本，不能再用「歷史116秒只是計時端點不同」解釋。observed run的生命週期123.290秒包含簽章116.856秒，不能重加；歷史早退控制有contact-review／設計分區差異，不能作等價修正。此問題尚未修復，封存不代表效能回退已解決。
- 18B0無法證明新重用資格時保持既有本體模板與完整Ownership。一般分組缺口、端板線假設與真正第二支角撐的區分，以及雙圍令簽章效能，均留待獨立工作；本次未建立或Apply其他change。
- completion仍有39 blocking／40 warnings／241 unconfirmed、`can_import=false`。本change完成不代表整張圖已可匯入，也不保證未知圖面都可取得模板資格。

## 證據與狀態

原proposal／tasks中「未sync、未archive」及4／27等字樣記錄其原時點；本頁為後續封存狀態入口，原測試、量測與核准reference不覆寫。封存搬移保留`.openspec.yaml`，相對證據連結依新位置調整；實際搬移、檔案完整性與開發歷程結果記於封存核對目錄。
