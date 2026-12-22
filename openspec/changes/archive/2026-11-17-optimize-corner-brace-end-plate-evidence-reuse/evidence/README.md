# Read-only planning evidence

## 閱讀導航

- P0 現在必讀（3 項）：E1 白箱契約、E2 方案決定、E3 完整 caller census。
- P1 實作前閱讀：E4 reference inventory；[design](../design.md) D3–D7、[tasks](../tasks.md) Phase 1–3。
- P2 需要時再讀：E5 唯讀與 strict validation；原調查的其他 predicates／cycle 細節可先跳過。

本目錄只有 planning observer、原函式實際執行的輸入 census 與文件。沒有 memo 實作，沒有 production／tests 變更，沒有 apply。觀察器以暫時替換子程序內的兩個函式 binding 收集資料，每次仍呼叫原 predicate，finally 還原；不是部署或產品 cache。Replay 使用既有自製 root-input pickle，不接受外部不可信 pickle。

## E1：Caller／key／return 白箱契約

[caller-map.json](caller-map.json) 保存原 predicate／helper source、precision 與 AST 呼叫表。四個直接 caller 是 graph construction、simple-polygon validation、polygon-line parts、rail-terminal evidence。表中的 `scope: unchanged` 是 discovery 初版的來源分類，**不是排除 geometry caller**；最後方案將四路徑全部轉送同一 root provider，算法不改。

完整依賴與逐項證明見 design D2–D5：輸入沒有 provenance／segment identity 或 mode；實際 precision 從 geometry module 經 point_on_segment 讀取。所有 coordinate、argument order、line orientation 和 precision 都保留 binary64 bits，root 與已檢查 helper binding context 隔離。只接納 immutable tuple-of-tuples、有限 built-in float；其他型別與不穩定 context 執行原路徑。不能以一般 Python float tuple equality 代替 signed-zero-safe key。

[key-return-observations.json](key-return-observations.json) 實際驗證 swapped arguments、反向、signed zero、一 ULP 及 precision change 的 proposed key 均不同；原函式對 int 端點可能保留 int，mutable 輸入可能有原例外，因此不先轉型或擴大 admission。成功 tuple 深不可變，caller 不修改或用 identity 判工程語意；空 tuple 可存，例外不存。原 helper code／context guard 的成本與安全性仍須 implementation tests 驗收。

## E2：最小方案決定

選 **A：root-local finite_junctions reuse**。B 沒有跨 root 才能取得收益的必要證據；C 不納入。Root miss body 開始建立，success／exception finally clear，不改既有 ownership LRU、不把 memo 存入 LRU。Polygon_line_parts 只轉送內部交點查詢，自己的結果仍每次求值；point_in_polygon 不加入結果 cache。

## E3：完整四路徑 census，不是速度驗收

| Root | 原 predicate calls | 完整 binary64 unique keys | Exact repeats | 候選／ownership reference |
|---|---:|---:|---:|---|
| 1941 | 234,398 | 6,762 | 227,636 | 兩者 exact 相等 |
| 178D | 243,838 | 7,025 | 236,813 | 兩者 exact 相等 |
| 19D4 | 225,759 | 7,128 | 218,631 | 兩者 exact 相等 |

來源：[exact-input-census.json](exact-input-census.json)。三 roots 的每次實際輸入均符合 finite float tuple，成功回傳均深不可變；未觀察到 signed zero，但 key 的 signed zero case 另有明確測試。每次原 predicate 都執行，因此這些是 potential repeats，**不是已實作的 hits 或減少的 executions**。

1941 的 ownership 直接 caller 仍是112,766 calls／824 keys；另外 graph 2,556 calls／2,556 keys、simple-polygon 39,358／2,465、polygon-line-parts 79,718／1,665。原824組說法只涵蓋直接 ownership 呼叫；不能冒充全部 caller 的 unique count。[ownership-direct-input-census.json](ownership-direct-input-census.json) 保存該較窄入口第一輪觀測。

Observer 包含逐呼叫 frame／key／set／type 檢查；JSON 的 wall_with_observer_seconds 不能當原生 root baseline 或優化淨收益。只據此決定 A 有充分重複工作值得測試；初步 S-BEAM 5–15%／十秒量級只是待驗假設，不以97%左右 repeats 推論加速。後續依 design D7 分離 raw wall 與 metrics runs，focused 至少五組、完整 layer／workflow 各至少三組 paired runs；收益抵銷即停，不轉向其他 predicate 補 KPI。

## E4：沿用原 canonical reference

Reference 原位置：`tmp/corner_brace_contour_investigation/`；[reference-inventory.json](reference-inventory.json) 固定各 reference／root inputs 的檔案 SHA-256、大小與原 index。沒有重錄或覆寫 golden。

Y05 第三層 correctness-only payload SHA-256：`26c96640a5e2f4be54deb7c0ba332cf9a0c889f5a22eea7fccdebf41a110fa2e`。它與壓縮檔 bytes hash／decoded 全 payload hash 是不同校驗範圍。原 DXF hash：`4a0352691987370d8d7136f24c0abb4478cca776a8dca0cd145eb2ca842439d9`。

驗收涵蓋149 roots、60 final braces、277 body evidence、60 relationships、454 diagnostics 及所有完整欄位／序列。沿用原 projector；只有 index 明列 timing／cache metadata 不比對，不排序本來有序的 lists，不忽略來源／ambiguity／unresolved／messages。Y05 第一層、Y29、Y1A reference 同樣沿用。Reference 遺失／hash 漂移即 Blocking，不能另錄新行為取代。

## E5：唯讀確認與 validation

[planning-readonly-verification.json](planning-readonly-verification.json) 與 [formal-before.json](formal-before.json) 證明原1542 tracked 正式檔案內容未變；新檔僅本 change 的 planning artifacts／evidence。這不宣稱工作區原本乾淨，也不覆蓋使用者既有修改。

最後執行 `openspec validate optimize-corner-brace-end-plate-evidence-reuse --strict`，原始輸出保存於 `strict-validation.log`。CLI 的 planning complete 不表示 implementation complete；tasks 全部未勾選，未執行 apply 或 production tests。Planning 沒有 Blocking；實作淨收益與 guard overhead 是後續 gate。
