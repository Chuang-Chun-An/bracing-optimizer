# Implementation Verification：同圖塊角撐本體模板

## 閱讀導航

- **P0／現在必讀**：本頁「驗證結論」「正式結果與允許差異」「測試限制」；其他明細可先跳過。
- **P1／實作前閱讀**：[提案範圍](../proposal.md)、[模板契約 T1–T7](../specs/dxf-corner-brace-block-body-template/spec.md)、[設計 D1–D6](../design.md)、[任務](../tasks.md)。
- **P2／需要時再讀**：[Stage A](stage-a-report.md)、[B](stage-b-report.md)、[C](stage-c-report.md)、[D](stage-d-report.md)、[E](stage-e-report.md)、[F 效能](stage-f-performance.md)及下列原始證據索引。

## 驗證結論

本 change 的 A–F 實作及驗收已完成；核准 corpus 內沒有尚未封閉的本次產品 regression。
OpenSpec strict validation 通過。此結論保留完整 repository suite 的既存失敗與資料環境問題，
**不代表 repository 全綠**，也不把歷史 B1／B2 的 inconclusive 效能改寫成加速。

實作是「第一個合格實例完整求本體，後續合格實例重用局部本體幾何」，配合同 root 的
支持證據一次產生／一次獨立完整檢核；各實例仍重新檢查來源、權限、高程、實際有限覆蓋、
visible-length、Terminal、完整來源圖、Ownership 及目前 Waler／Strut 關係。
不共用第一支的 supports、owner、接點或 Ownership 結論。

第一版維持狹義資格：同 operation 的同一實際 document／LINE block definition，頂層、
單一已證明單位、標準 XY 平移／Z 旋轉、各軸正單位縮放；nested、陣列、clipping、
非 LINE、未知／受保護來源等沿原完整流程。模板失敗完整 fallback 一次，不輪試落選者。
晚期 prototype／generation 失效先撤銷未採用結果，在同 owner 內重試；非預期正確性錯誤 abort。

沒有新增使用者工程政策決策。未知圖塊仍不具有普遍的 0.5／12 mm 數學誤差保證；
新反例必須停止擴大採用並 review，不可自行放寬。

## 基線與實作界線

- 基線是 Stage A 實際 dirty workspace 的完整 source snapshot，不是 Git HEAD 的想像乾淨版。Git revision：`03df9a6bb3a0c48a5c7776c634d78e699e1acc91`。
- Python：專案 `.venv\Scripts\python.exe` 3.12.6；Windows 11；真實 Console／win32 desktop；Tcl／Tk 8.6.13。GUI 環境見 [formal-gui-environment.md](formal-gui-environment.md)。
- 同一份正式 Y05 第三層 DXF SHA256：`92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`。
- 新增私有 `corner_brace_support_audit.py`、`corner_brace_block_body_templates.py`；接線限既有 DXF recognition／Importer／Workflow。Concrete DXF 型別判斷留在 Importer boundary。
- 沒有修改 Solver、支持等價 `1e-10 mm`、25 mm 合法視窗演算法、100 mm seed、600 mm 外延、visible-length、Terminal／Ownership winner 或人工 target 規則。

## 正式結果與允許差異

| 項目 | Before 完整路徑 | 本次實作 |
|---|---:|---:|
| Y05 第三層 formal／relationships／contacts | 76／76／76 | 76／76／76 |
| Corner diagnostics | 0 | 0 |
| 實際 structured Bodies／admissions | 602／602 | 264／264 |
| 完整 core／分組／排名 roots | 76 | 9 |
| 模板建立／成功套用／完整 fallback | 0／0／0 | 8／67／1 |
| 完整支持 producer 次數（獨立觀測） | 456 | 76 |
| 新增獨立完整 structural audit 次數 | 0 | 76 |

成功模板者只有當次實際計算的一筆 Body／admission，沒有假造舊 RailTracks／pairs／
602-row ledger，也沒有把未計算候選記為落選。建立者與完整 fallback 保留原完整候選。

`18AE` 的模板 selected window 不符合目前原有 25 mm validity，實際走完整 fallback；
沒有為追求理論 68 hits 放寬規則。Stage A 的 `178D -> 18AE` 隔離 probe 與舊約
12 mm／0.460 mm 差異仍保留供 T7 追溯，不能冒充正式模板命中；正式 fallback 全欄位相同。

全部 76 支按自己原來源及 Waler／Strut 工程身分配對，formal IDs 與關係 identities 保持。
9 個非模板 root 的正式資料逐欄相同。最大實測差異如下：

| T7 量測 | 最大差異 mm | 核准界限 mm |
|---|---:|---:|
| Width | 0.250682342419168 | 0.5 |
| 無限支持中心軸橫向偏移 | 0.12412081092476285 | 0.5 |
| 同角色 Waler／Strut 接點位移 | 0.17553333418618422 | 0.5 |
| 正式 Waler–Strut 長度 | 0.2482416218444996 | 0.5 |
| 本體有限 midline **長度** | 1.546140993013978e-11 | 12.0 |

0.5／12 mm 是開發前後驗收預算；等號接受、上方 1 ULP 拒絕。不是 runtime gate epsilon、
補 gap、跨來源合併或人工 mapping 容差。正式執行沒有 full shadow 雙算來量誤差。

全部原 raw binary64、方向、順序、lineage 保留。所有 76 root 的完整當地 Ownership
source graph、contour 數、coordinate ambiguity、component status／reasons 及
retained／suppressed 決定相同。73 支 Terminal cuts 相同；另三支選中短支持／cuts 改變：
`18AF` 13→4、`18B1` 8→3、`19D2` 10→5，沒有新增 cuts；完整原來源仍在。
它們仍是原 singleton unproved／ambiguous-terminal-contours 狀態，沒有新 proved 或 winner。

這三支 automatic Body elevation subject 的派生 Body identity 隨當次 physical Body 改變；
root owner、value、status、reason、group 及原高程綁定相同。另有 57 筆派生 source material
facts 隨 width／Body identity 改變，原材料資料不變。逐筆詳見
`runtime/stage-d-y05-01/derived-subject-differences.json`，不宣稱整份 elevation JSON 字串相同。

獨立 Waler／Strut／Brace／Column／Beam、原始 source geometry／fingerprint、messages、
exclusions、manual overrides 及高程綁定相同。Review 問題紀錄與完成狀態相同；顯示的
當次 Body geometry／evidence 隨核准模板政策改變，不能宣稱 Before／After World 或 Review byte-exact。

其他正式樣本 Y29 第一層／Y1A／Y05 第一層沒有模板命中，formal 仍為 74／52／65，
Bodies 227／156／74；World 只改私有 policy guard，其他欄位及 Review 完全相同。

## 測試限制與正式 GUI 結果

完整標準 discovery 使用真實 Tk root 建立／更新／銷毀後執行 assertions，無 mock initialization、
刪測試或新增 skip。結果：**4,355 tests，4,270 passed、23 failed cases、11 error cases、
51 skipped，3,041.135 秒**。Subtests 形成 30 failure blocks、11 error blocks；不重複算 parent cases。
原始 suite 非零 exit／完整 stderr 保留，未改寫為全綠，skipped 不算 passed。

34 個問題 cases 以 frozen Before source **及 tests**、同 Python／Tk／實際 assets 隔離重跑。
初次控制組缺自己的 `tmp`／`picture` 資源者，保存錯誤後補同資源重跑，沒有把不同錯誤當證明。
最終分類：

| 類別 | 原 suite cases／blocks | 最終處置 |
|---|---:|---|
| A：尚未封閉的本次產品 regression | 0／0 | 無 |
| B：既存非本 change | 31／38 | Before 相同 assertion／exception 或明確獨立 GUI 證據；保留失敗 |
| C：既存 sample 資源問題 | 2／2 | 缺舊 Y29_test.dxf／目前額外樣本清冊；不修改資料 |
| D：核准移除 producer 重建造成舊注入點失效 | 1／1 | test-only 改注入真正 producer，原 abort／owner expiry assertions 保留；15 focused 通過 |

Jack GUI layout 的完整 suite L154／509<=458 與已封存 B2 正式 GUI 紀錄一致；隔離可重現
L166 unmapped-widget 變體，亦可能偶發通過。Before／現在 UI 與 fixtures hashes 相同，
真實 GUI 量得 CornerBrace candidate calls=0。漏設 Tcl 的一次 skipped 調查試跑另存並明確排除；
有效證據有真實 preflight、0 skips 及既存 failure。

抽出 `_activate_deferred_root` 後，diagnostic test recorder 的 producer 白名單補其真實 `deferred`
引數；10 controls 通過。Y29 W3 的既存 semantic failure 仍失敗，完整 assertion payload
與 Before 在僅正規化此已知 private function rename 的**分類證據**中一致；沒有改測試斷言使它通過。

完整 suite 使用最終 production code；suite 啟動後只改上述 producer 注入與 diagnostic recorder
兩個 **test-only** 觀測介面並另跑。沒有宣稱更正後重新執行整份 suite。所有 production hashes
仍與 suite capture／正式效能量測一致。

新增 47 項 audit／metadata／source binding／activation／fallback／邊界／全檔 T7 測試於完整 suite
全部通過。原完整路徑 7 項 602-row／formal 逐欄 assertions 保留，與實際模板的 3 項 Y05
測試另跑共 10／10 通過。初次擴大 383 tests 的 8 failures（7 舊完整 oracle、1 DXF boundary）
均保留紀錄；前者改以隔離原完整路徑驗原 assertions，後者將 DXF 型別依賴移回 Importer，
並由後續正式 suite 確認，不稱這 8 項為既存非本案錯誤。

因此驗收結論是「本次功能與安全契約有正式測試證據，沒有尚未封閉的本次產品 regression」，
並保留 31 個既存功能／GUI cases 與 2 個資料環境 cases；這些不是新工程政策決策。

## 效能：完整正常 wall 與分段觀測分開

兩模式各一次 fresh-process warm-up，五組 fresh-process 串行平衡交錯正式量測；正常 wall
不安裝 observer，從 DXF read 到 Review 完成。Before 是 Stage A 真實程式 snapshot，
同 DXF／assets／Python／Tk／桌面。完整量測詳見 [Stage F](stage-f-performance.md)。

- Before 中位 **99.485826 秒**；After 中位 **74.884979 秒**。
- 中位數差 **24.600847 秒，約 24.7%**；五組全是 After 較快。
- 每個模式所有 warm-up／正式／observer 的完整 World／Review hashes 各自一致；全部 76 支逐筆 T7 及來源／關係 gates 通過。
- 15 個 workers 全部完成，實際 module origins 與前後 code hashes 核對通過。最初 powercfg 解碼錯誤發生於 0 workers，另存 bootstrap failure 後修正記錄方式，沒有修改 power plan。

另以 Before、Stage B root-reuse-only、After 真實 source 各觀測一次，wall 分別
98.798／79.201／75.455 秒。Root-reuse-only 仍完整 602 Bodies，World／Review 完全等於
Before；主要收益是支持 producer 456→76，新增 76 次獨立 audit 及 live guards 後仍有收益。
單次 observer 不能獨立宣稱模板穩定省 3.7 秒或 root reuse 穩定省 19.6 秒。

完整 contour 仍為 76 次，anchoring 仍 36,480 次。After Ownership adapter inclusive
25.363 秒內包含 classify 24.406 秒；後者包含 contour 16.440 與 outlines 7.835 秒，
outlines 內又包含 anchoring 6.292 秒，不可相加。最大 observed self 為 contour 16.440 秒，
其次 structural audit 8.344、root finite provenance 6.295、anchoring 6.292 秒。
本案沒有做輪廓模板或改 Ownership；少 338 Bodies 不等於下游同比例加速。

本次有同環境五組完整 wall 的穩定改善證據；不承諾固定 70 秒，不與歷史 116.9 秒直接作差，
不相加舊 47／30／15 秒工作量估算，也不改寫舊 B1／B2 的 inconclusive 結論。

## Requirement／Scenario／Task mapping

下表配合 `tmp/block_body_templates/requirement-scenario-mapping.json`，逐項索引
**23 Requirements／120 Scenarios** 的 spec 原名、測試模組及完整 outcomes。這是可追溯索引，
不是用程式生成一張全綠聲明；繼承的失敗與 skipped 仍以 Stage E 原始結果為準。
原 Requirement 的完整／fallback 規則與各自明列的 T1–T7 模板例外分開驗證。

| 契約 | 實作與直接驗證 | Tasks／Stage |
|---|---|---|
| T1 同內容／本操作資格 | actual document／definition／leaf／style／transform；`test_corner_brace_block_body_templates` 的內容、BYBLOCK、header、scale、nested、foreign scope 負例 | 1.1–1.4、3.1，A／C |
| T2 第一個完整合格 prototype | activation 與 block helper；第一支失敗、下一支合格、多單位／同分不發布、generation late withdrawal | 3.2、4.1–4.2，C／D |
| T3 每實例一次獨立完整檢核 | `test_corner_brace_support_audit` 14 項：raw bits／atoms／relations／rank／style／scope、1 ULP gap、signed zero、foreign owner、依賴漂移、close／abort、producer 不重建 | 1.3、2.1–2.5，A／B |
| T4 本體重用／自身有限 witness | strict selected windows、leaf／path／finite mapping；反向 frame、當地 piece 數不同、無 full builder／ranker、實際 own Body IDs | 3.1–3.5、4.1，C／D |
| T5 current gates／單次 fallback | current visible unions、0／1／many 關係、600 mm／visible 邊界、admission／Ownership／晚期 formal failure、真實 Workflow single adoption | 3.4、4.2–4.4，C／D |
| T6 真實 ledger／人工／序列化 | actual template geometry typed registration、完整 fallback ledger、review compatibility、舊 cache guard、實際 Workflow serializer 無 owner／registry、diagnostic producer | 4.5、5.1–5.5，D／E |
| T7 差異與完整效能 | `.5／12` 等號及 nextafter、官方 Y05 全部逐支 ledger、三個其他 corpus、完整正常五組／獨立 observer | 3.5、5.1–5.5、6.1–6.2，C／E／F |
| scope R1／R5／R6 | 來源權限不跨 root、supported eligibility、完整 fallback、異常 abort、policy guard／manual；normalization／operation-provenance／route-activation 及新 audit／activation tests | 2.1–2.5、3.1、4.1–4.5、5.2–5.5 |
| core R1／R3／R4／R5 | 完整 branch 的 seed／25 mm finite-window oracle 保持；模板不冒充完整 core，selected finite witness、actual refs／逐 Body cut 保持 | 2.2–2.5、3.3–3.5、4.4、5.5 |
| visible R1／R3／R7／R9 | 不改支持合併；模板 frame 與 raw authority 分離、current admission／真正 blockers／manual 保全；visible／tolerant／review／diagnostic tests | 2.3–2.5、3.3–3.5、4.4–4.5、5.1–5.5 |
| body G1–G5 | 第一支原分組排名，套用者只記實算；full graph／singleton unproved 原 winner、fallback 不輪試、原完整 602 oracle 與新 T7 分開 | 3.2、4.1–4.5、5.1–5.5 |
| 文件／完整性／strict／本報告 | Architecture／Domain／Workflow 更新、原始 hashes 核對、strict valid、實作範圍與證據限制 | 6.3–6.5，F |

T7 已知 `178D -> 18AE` scenario 以 Stage A 隔離差異 ledger 保留；正式實作採 T4 的原
25 mm gate／T5 fallback，不以規劃預估覆蓋目前合法性。Partial／unsupported／缺 context
等繼承 scenarios 不因模板新增而轉為 auto-only，原 legacy 與 full 路徑仍驗原契約。

## 調查完整性與檔案保全

`tmp/block_body_templates/final-integrity.json` 實際重算通過：

- Stage A 原有 **692** 檔均存在；**273** 個受保護原檔（assets、fixtures、main specs、bracing_optimizer）hashes 相同。
- 既存修改精確為 9 個本案 DXF production、4 個測試／helper、3 個長期文件；另新增 2 個私有 production helper、5 個 test modules、1 個 acceptance test utility。完整檔名及 hashes 落盤。
- 實際 suite capture 後只有已記錄的兩個 test-only 觀測介面差異；production 與正式效能時一致。
- 未變更 serializer 檔案／schema、DXF、golden、saved corpus、核准 reference、Solver 或 main specs。新內容限本 change evidence、調查 tmp、指定 production／tests 與文件。
- Stage A manifest 未保存整個 archive 目錄基線，不誇稱已作其完整事前 hash 對照。本次沒有執行 sync／archive，也沒有修改 Git index／revision。

沒有以免費 oracle、runtime 雙算、跳過 GUI、降低 assertions、改資料或假造候選取得驗收。
首次失敗 focused、控制組 setup 缺資源、powercfg bootstrap、skipped Jack 調查等記錄均保留，
其後有效重跑的適用範圍明確區分。

## 原始證據索引

大型檔均在專案 `tmp/block_body_templates/`，沒有放入 production：

| 證據 | 路徑（相對該 tmp） |
|---|---|
| 開始前實際 source／環境／原始結果 | `before/source-snapshot.zip`、`before/manifest.json`、`before/environment.json`、各樣本 `world/review/projection.json.gz` |
| 前置隔離 mapping／負例 | `counterfactual/`、`audit-probe.json`、`live-negative-controls.json`、Stage A–C summaries |
| 正式實作逐支 T7／raw／Terminal／Ownership | `runtime/stage-d-y05-01/t7-ledger.json.gz`、`t7-summary.json`、`derived-subject-differences.json` |
| 其他樣本逐欄結果 | `stage-d-other-samples-equivalence.json`、`runtime/stage-d-y29-01/`、`stage-d-y1a-01/`、`stage-d-y05-first-01/` |
| 原完整 602 oracle 與新實作 T7 | `stage-e-y05-oracles.txt/json` |
| 正式完整 suite | `stage-e-full-suite-01/full-suite.txt`、`native-console.txt`、`summary.json`、`outcomes.json`、`environment.json`、`source-manifest.json` |
| 可重現失敗分類 | `remaining-failures-triage.csv`、`remaining-failures-summary.json`、`stage-e-before-*-controls/`、`stage-e-w3-remaining-comparison.json`、`stage-e-jack-independent-evidence.json` |
| 兩個 test-only 更正後重跑 | `stage-e-actual-producer-fault.txt/json`、`stage-e-diagnostic-producer-rerun.txt/json` |
| 正式效能／控制與完整輸出 | `performance/*/summary.json`、各次 `world/review.json.gz`、`analysis.json`、`t7-all-run-ledger.json.gz`、`code-manifests.json`、`code-integrity.json` |
| 完整性／spec mapping／strict | `final-integrity.json`、`requirement-scenario-mapping.json`、`openspec-strict-validation.txt` |

完成後停在本 change 實作已驗證狀態；不自動 sync、archive 或修改 main specs。後續可由使用者
另行要求封存審查，並須一併保留既存 GUI／repository failures、模板幾何差異與本報告的效能適用範圍。
