# Stage B：同 root 檢核事實重用

## 閱讀導航

- **P0 現在必讀**：驗證結果與限制。這一階段尚未開啟本體模板路由。
- **P1 實作前閱讀**：[檢核矩陣](stage-a-audit-matrix.md)、[D3](../design.md)、[T3](../specs/dxf-corner-brace-block-body-template/spec.md)。
- **P2 需要時再讀**：`tmp/block_body_templates/stage-b-*.json`、各測試 log、`stage-b-after/before/` 各樣本完整輸出與該次程式 snapshot。

## 實作

`corner_brace_support_audit.py` 獨立覆核原始 Importer rows／bits／leaf、exact maximal union、atoms／端點／relations、direct representatives 的完整排序及候選容器、每 raw projection、style 與 scope。它不回呼 projection／union producer。當次 operation 的 root-local holder 綁定實際 frozen bundle／context、目前 owner 與依賴；每次 consumer 仍重驗 live owner／fingerprint／scope，Body IDs、有限 pieces、registered cuts 及 witnesses 也繼續檢查。成功與 abort 均清空 holder 引用。

當 tolerant 投影沒有改變原 exact 支持時，原 `_SupportBundle` 與 namespace 保留；以同一 root、當次實際產生及完整審核的 tolerant certificate 證明兩份 raw／支持事實完全對應。Certificate 的 operation proof 仍屬目前 owner，不能把其他 root／operation 的證明搬來。這避免為了重用而改變 exact-only roots 的既有 identity。

## 驗證結果

- `stage-b-reuse-summary.json`：Y05 76 roots 各完整投影 producer **1 次**、獨立 structural audit **1 次**。總 producer 76 次，相較原 456 次；live consumption 仍各自執行，不能將其當成投影重建。
- 第一輪 observer 的 Y05 World、Review、projection 全欄相同。新增 exact-bundle 保全接線後，再以 `stage-b-after/before/` 的當次 source snapshot 跑四份樣本；`stage-b-four-sample-equivalence.json` 確認四份 World／Review 的 JSON bytes 完全相同，包括 private guard、浮點表示與 ordering。Projection 的產品證據欄位也相同；唯一差異是 Y29 的調查用 `roots` 清冊把 `group.handles` 這個 set 直接轉 tuple，fresh processes 的列舉順序不同，逐 root 的身分／handles 集合完全相同。這不是產品輸出排序，原始 capture 未改寫，完整差異另記錄，不宣稱這個調查欄位 byte-exact。
- Y05 仍為 76 formal／602 Bodies／602 admission／76 relationships／76 contact positions／0 corner diagnostics；Y29、Y1A、Y05 第一層的原正式結果與全部 evidence／診斷也相同。
- 較廣 focused suite 共 156 tests：151 passed、0 failures、0 errors、5 原有 historical-149-root oracle skips。Skipped 不算 passed，未新增 skip。原 skips 指向已核准新版 76-root 圖層基線；本輪另外實跑完整新版基線。
- 補測 operation abort／第二 operation／依賴漂移後，新增 exact certificate 接線的 61 tests 全過，涵蓋 support audit、Body selection activation、canonical core 與 visible support geometry。原始 test logs：`stage-b-focused.txt`、`stage-b-exact-and-tolerant.txt`。

錯誤 owner、相同 ID 但不同物件、未知／mutable 輸入、偽造 atom／alias／bits、變更 fingerprint／predicate、偽造 selected IDs／pieces／cuts、audit exception 及 close／abort 均有負例。真正 correctness failure 保持 staged abort，不成功回退 legacy；未支援的來源保留原 route。Stage A 已固定的舊 tolerant-activation 測試時點失敗仍未改寫或算通過，後續完整 suite 需重新分類。

## 限制

Observer 結果只供呼叫次數與輸出等價核對；執行時曾與 correctness tests 重疊，**不列入效能驗收**。四份樣本單次 capture 也不是五組交錯 Before／After。未宣稱正式加速或固定秒數，Stage F 仍須完整正式量測。

目前只完成來源證據重用，未啟用跨 INSERT 本體模板，未減少原完整候選列舉、修改 25 mm／admission／Body ranking／Terminal／Ownership／relationship 或 schema，未改 DXF／golden／saved corpus／reference，也未 sync／archive。
