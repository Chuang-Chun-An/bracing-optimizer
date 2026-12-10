# Stage F：完整 read-to-Review 效能與歸因

## 閱讀導航

- **P0／現在必讀**：正式 wall 結果、控制組及限制；分段 inclusive 不可相加。
- **P1／實作前閱讀**：[T7](../specs/dxf-corner-brace-block-body-template/spec.md)、[Stage E 正確性／GUI](stage-e-report.md)。
- **P2／需要時再讀**：`tmp/block_body_templates/performance/` 全部 summaries、code manifests／module origins、World／Review、各 root events／phase rows 與 `analysis.json`。

## 同環境正式對照

使用 Stage A 真實未修改 source snapshot 為 Before，現行實作為 After；同一個已核准
Y05 第三層 DXF（SHA256 `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`）、
assets、`.venv` Python 3.12.6、Windows／Console、Tcl／Tk 8.6.13。兩個模式各一個 fresh-process
warm-up，另五組 Before／After fresh-process、串行平衡交錯；沒有同時執行重型測試。
正常 wall 不安裝 observer／recognition patch；計時從 DXF read 到 Review completion，匯出、
序列化與 hashes 在計時後。每個 package 的實際 module origin 與 source hashes 均驗證，
沒有混用現行程式當舊控制組，也不添加廢計算或免費 oracle。

| Pair | Before 秒 | After 秒 | 減少秒 |
|---|---:|---:|---:|
| 1 | 98.956 | 74.885 | 24.071 |
| 2 | 101.885 | 73.939 | 27.946 |
| 3 | 99.486 | 78.311 | 21.175 |
| 4 | 101.153 | 75.630 | 25.523 |
| 5 | 99.018 | 74.103 | 24.915 |

Before 中位 **99.485826 秒**，After 中位 **74.884979 秒**，中位數差 **24.600847 秒，約 24.7%**。
五組差均為正，兩邊範圍分別 98.956–101.885／73.939–78.311 秒。
Before／After CPU 中位分別 99.140625／74.703125 秒。這支持本次完整 change 在此 corpus 的穩定改善。
不使用歷史 116.9 秒、Stage A 單次 134 秒或單次 observer 88.56 秒作差分，亦不保證固定 70 秒。
本次 Before 完整 World 與 Stage A 原輸出逐欄完全相同，差異不是少算資料。

## 完整輸出與工程驗收

每個正常 run 都保持 76 formal／relationships／contacts。Before 602 Bodies／admissions，
After 264、67 template roots；各模式所有 warm-up／正常／observer 的完整 World／Review
uncompressed JSON hashes 一致。每支依自己的來源、Waler／Strut 與角色接點逐筆驗 T7，
包括正式 connection 的端點、實長及 IDs，不只比較 Body 數。
全部 raw bits／ordering／lineage、當地 Ownership sources／contours／component outcomes 保持。
`t7-all-run-ledger.json.gz` 保存所有 After 執行的逐支誤差；不是 runtime shadow 雙算。

## 三個獨立分段觀測

另外各做一次 Before、Stage B root-evidence-reuse-only 真實 source snapshot、After observer。
觀測 wall 分別 98.798／79.201／75.455 秒。Root-reuse-only 仍有完整 602-row ledger，且
World／Review 與 Before 完全相同；因此可區分省掉 producer 重建與跳過本體搜尋的工作。
它只做一次分段觀測，**不能獨立宣稱穩定 normal-wall 加速 19.6 或 3.7 秒**；正式穩定
wall 結論只適用上表 combined change，不把歷史 47／30／15 秒相加。

下表為 observed **inclusive 秒**／calls；self、平均／中位／最大單次及每 root 分布在原始 phase rows。

| 工作 | Before 秒／calls | Root reuse 秒／calls | After 秒／calls |
|---|---:|---:|---:|
| 完整 tolerant 支持投影 producer | 39.191／456 | 6.710／76 | 6.384／76 |
| 新增獨立 structural audit | 0／0 | 9.713／76 | 8.783／76 |
| 完整 core 列舉 | 2.276／76 | 2.985／76 | 0.912／9 |
| 來源單位證明 | 8.985／76 | 2.489／76 | 0.370／9 |
| 完整度排名 | 0.013／76 | 0.013／76 | 0.003／9 |
| admission coordinator | 0.476／76 | 0.467／76 | 0.240／76 |
| terminal cuts | 0.381／215 | 0.368／215 | 0.312／149 |
| Ownership adapter | 31.472／76 | 25.721／76 | 25.363／76 |
| Ownership classify | 24.262／76 | 24.671／76 | 24.406／76 |
| 完整 source contour graph | 16.367／76 | 16.624／76 | 16.440／76 |
| outlines | 7.766／76 | 7.918／76 | 7.835／76 |
| anchoring | 6.241／36480 | 6.392／36480 | 6.292／36480 |
| 當地 block source qualification | — | — | 0.750／76 |
| 模板來源重綁 | — | — | 1.264／68 |
| prototype publication | — | — | 0.076／8 |
| live support authorization | — | 2.207／671 | 3.013／900 |
| scope reassessment | 2.707／836 | 3.938／1203 | 4.683／1432 |

包含關係例子：After adapter 25.363 包含 classify 24.406；classify 包含 contour 16.440
與 outlines 7.835；outlines 內又有 anchoring 6.292。不能把這四個 inclusive 當獨立工作相加。
同理 Before 的 root-provenance 21.132 秒包含重建支持的子工作，與 39.191 秒不獨立。
Self 定義是 inclusive 扣除直接 observed children；未觀測 helper 留在 self，不能冒充
完整 Python function self profiler。

## 實際省下什麼、還剩什麼

主要改善是完整支持投影 **456→76**：移除 380 次同 root 重建，但新增 76 次獨立 audit，
仍有 live scope／權限／高程／owner／依賴與逐 Body finite checks，不能宣稱把 39.191 秒全省掉。
After audit self 8.344 秒、scope reassessment 4.683 秒均是實際計入的安全成本。

模板將完整搜尋／排名 roots 76→9、實際 Bodies 602→264，並省部分 admission／terminal 工作；
額外付出 metadata、來源重綁與 live checks。原 B2 已令每 root 的唯一 active winner 接受
Ownership，因此新模板沒有令 graph 或 anchoring 次數下降：**contour 仍 76 次、anchoring 仍 36,480 次**。
所以不能把少掉 338 Bodies 換成相同比例的下游加速，也不能把它宣稱為輪廓模板。

After 最大 observed self 是 contour **16.440 秒**，其次 audit **8.344 秒**，root finite
provenance **6.295 秒**與 anchoring **6.292 秒**。本 change 沒有改寫這些判斷或再做其他
效能政策；未來若處理仍須保留完整當地圖、source authority、terminal／ownership winner。

## 方法與失敗紀錄

最初環境記錄在任何 worker 前遇到 `powercfg` UTF-8／cp950 解碼錯誤，已保留 bootstrap failure；
改讀 bytes 並保存 raw hex 後再解碼，未修改 Windows power plan。失敗時 0 measured workers，
原 code manifest 保留並重新核對。正式 15 個 workers 全部成功；沒有覆蓋失敗量測、skip
或拿估算當正常 wall。完整 suite／Before controls 均在正式量測前完成，後段只有報告整理。
