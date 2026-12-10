# Stage A 基線保存完成

## 閱讀導航

- **P0 現在必讀**：下表與 `baseline-integrity-summary.json`。
- **P1 實作前閱讀**：`formal-gui-environment.md`、`source-asset-reference-manifest.json`、`y05-third-b1-reference-comparison.json`。
- **P2 需要時再讀**：四份 World／Review／root ledger 與 `18B0-ledger.json.gz`；原始 capture log 可先跳過。

本輪只使用現有產品流程保存未修改基線；尚未採用新分組或完整度選擇。

| 樣本 | Formal | Structured Body | Admission evidence | 路徑 |
|---|---:|---:|---:|---|
| Y05 第三層 | 60 | 602 | 602 | canonical 76 |
| Y29 第一層 | 74 | 227 | 225 | canonical 40、legacy 2 |
| Y1A | 52 | 156 | 156 | canonical 26 |
| Y05 第一層 | 65 | 74 | 0 | canonical 4、legacy 93 |

四份正式與 Body 數量均符合規劃基線；不同樣本的 admission 筆數反映現有 route，沒有補造 legacy admission。

Y05 第三層與已封存 B1 的 `y05-after-projection.json.gz` **全部欄位逐值及順序相同**，包括全部 602 Bodies／602 admissions、60 formal、60 relationships／contact positions、136 CornerBrace diagnostics、76 ownership debug rows、原始來源 SHA256 及 root 順序。沒有用舊 509 fixture 取代目前基線。

18B0 完整 ledger：140 raw fragments → 32 physical supports → 31 Bodies；11 admitted、20 stopped（13 `zero_finite_relationships`、7 `visible_length_below_minimum`），目前沒有 formal。原 tracks／pairs／Body、全部 raw provenance、terminal／Ownership assessment 及診斷保存在壓縮 ledger。

capture 前後核對 **1,830 個受保護檔案**，新增／缺失／內容變更均為 0。包含實際 source／tests／fixtures／assets／docs／main specs／封存 reference；3 個既存 archived bytecode cache 明確列於排除紀錄，不將 runtime cache 當作工程來源。dirty working tree 清單與每個原檔案內容雜湊均已保存，不能只以 Git HEAD 當作 source snapshot。

Tcl/Tk 正式程序環境能建立、更新並銷毀 root。這不代表已跑完完整 GUI tests 或 repository suite，後者仍為 Stage G 任務。

四份 capture 並行、含 route observer 與完整證據 materialization；其中 Y05 第三層 recognition 觀測時間約 322.73 秒。此值不是一般執行效能 benchmark，不能直接與其他 instrumentation／孤立試跑相減或推論加速、退化；效能結論保持 `inconclusive`。

交付 runner 與 evidence 外，未修改 production、tests、specs、docs、DXF、golden、saved corpus、核准 reference 或 tasks 勾選狀態。
