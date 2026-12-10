# Verification Report：skip-corner-brace-template-outline-reanalysis

## 閱讀導航

- **P0 現在必讀**：本頁「結果」「限制與剩餘問題」「封存前效能調查補充」；正常量測明細可再讀。
- **P1 實作前／審查閱讀**：[proposal](proposal.md)、[design D1–D7](design.md)、[tasks](tasks.md)；[27項 Requirement對照](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/requirement-mapping.csv)。
- **P2 需要時再讀／可先跳過**：[169項 Scenario索引](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/scenario-mapping.csv)、原始全量log／完整scalar差異與歷史oracle。索引是規格、實作與回歸家族的追蹤表，不代表169個獨立測試全部通過。

## 結果

| 維度 | 實際結果 |
|---|---|
| Completeness | 27／27 tasks；27 Requirements及169 Scenarios均列入追蹤 |
| Correctness | 合格集合完整重綁、來源／cuts與當地gates保持；新增交易／安全相關68／68通過 |
| Coherence | 一般G1／G2、25mm、量測與Ownership resolver不改；新增資格不足保留既有本體模板與完整後段 |
| Strict | `openspec validate skip-corner-brace-template-outline-reanalysis --strict`通過 |
| 本次新增產品回歸 | 0；完整repository suite仍非全綠，逐筆分類如下 |

目前Y05第三層的76支formal、76組relationship／connection／contact、264筆Body／admission／disposition、81筆messages／problem records及247筆Review皆保留。完整formals、來源幾何／catalogue、診斷全文／owner／handles／ordering、高程與Review對A1逐欄相同；World只接受下列明列差異：58組模板專用unit／proof／principal-source摘要、58筆明示重型Ownership未執行的detail、1個依現行policy重算的私有guard。完整diff與[58 roots對帳](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/matched-performance/pair-01-after/compatibility-audit.json)保留，不宣稱World全部欄位exact。

完成狀態仍是A1的39 blocking／40 warnings／241 unconfirmed，`can_import=false`；本change完成不代表整份圖面已可匯入。

## 實際分流與安全範圍

| 路徑 | roots |
|---|---:|
| 新合格集合省略重型後段 | 58 |
| 首次完整建立者 | 8 |
| 既有body-only模板＋完整Ownership | 9 |
| 原有完整fallback | 1 |

58個後續實例分別來自1635／16C5兩個實際建立者各29個；產品沒有handle白名單。所有58roots的graph／contour、outline、anchoring、Ownership及simple-polygon呼叫均為0，且各自有實際cuts。[逐root kernel對帳](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/final-kernel-omission-audit.json)與[逐root／函式CSV](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/profile-live-after/root-phase-functions.csv)可追查。

18B0維持既有本體模板與完整Ownership後段；新證明不足不改原winner、不新增工程blocker。一般principal分組缺口，以及端板線拼出假設與真正第二支角撐的區分仍未修復，未建立其他change。

多本體控制涵蓋完整A／B清冊、所有當地active子集、cross-unit hypotheses、獨立端板／共享支持與未知依賴、未歸屬來源、旋轉／大平移／正gap、0.5／12mm及上下1ULP、foreign／失效proof與晚期連接失敗。新集合採用後的當地失敗保留Body及blocker，不重搜／改選；真正正確性錯誤abort staged。沒有偽造Ownership assessment。

補驗發現並修正了模板geometry被誤列為immutable root memo的問題：圖塊定義改動後，同一check owner必須再次驗來源。負例及其原始失敗探針保留於[安全證據](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/memo-freshness-probe.json)，修正後42／42控制及最後68／68安全／交易／boundary測試通過。

## 其他正式語料與人工保護

| 語料 | formal | Body | 新舊模式完整World／Review／debug／state |
|---|---:|---:|---|
| Y29第一層 | 74 | 227 | 四份hash全部相同 |
| Y1A | 52 | 156 | 四份hash全部相同 |
| Y05第一層 | 65 | 74 | 四份hash全部相同 |

[六次完整workflow紀錄](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/other-corpus-progress.json)保留；這三份資料未命中新省略，不外推其效能。多組的正面資格另有實際Y1A幾何重建為受支援頂層LINE圖塊的隔離控制。既有人工／高程／repair／Resume136項為135通過、1個原有route-label期待失敗；實作前相同失敗及protected／零corecall／完整人工資料對帳保留，沒有降級protected／pending／excluded或猜配target。

## Repository suite與測試遷移

真Tk建立／update／destroy通過，Tk 8.6.13，Windows-11-10.0.26300-SP0；Python `C:\Users\ChunAn\support_distribution_uv\.venv\Scripts\python.exe`。Git HEAD `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`，實際dirty source／assets均有逐檔hash；未執行Git狀態修改。

標準命令`.venv\Scripts\python.exe -B -m unittest discover -s tests -v`：**4438項，4351通過、23 failures、13 errors、51 skipped**。30個failure blocks與15個error blocks合為36個案例；原工具重複計1個subtest／parent，已以[精確case對帳](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/full-suite-accounting-audit.json)修正，原log／原summary保留。測試期間545個source paths未改。

[逐案分類](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/remaining-failures-triage.csv)：B32既存／獨立問題、C3資料／GUI時序問題、D1預期契約測試遷移。D1原探針等待第二次完整builder，而T2可靠模板已合法省略該呼叫；原完整路徑控制及全部斷言保持，另在真正模板adapter注入錯誤。最後[68／68通過](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/final-transaction-migration-verified/summary.json)，確認不部分提交且owner／registry釋放。

原suite後只改兩個交易測試檔，production完全相同；沒有為這個故障探針重跑未受影響的整個suite，也不將原suite改稱全綠。[source delta與遷移證據](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/transaction-probe-migration/verification.json)保留。剩餘35案例仍列B32／C3；31個已具封存前版失敗及本次停用新省略重現，其餘有明確獨立功能／舊namespace控制。GUI進度案例在原recognition尚未釋放前等`00:02`逾時，兩次隔離均通過；環境原因未完全確定，不冒稱原case通過。

## 正常完整流程效能

兩模式各1次warm-up（不計入）、5次正式交錯fresh-process；同DXF／assets／程式／Python／OS／真Tk。控制組只拒絕新增集合資格，保留既有body-only模板與完整後段；不是禁用既有模板的602-Body oracle。每次從DXF read至完整World／Review與completion完成，序列化在計時之外。10次正式輸出每模式全hash一致，模式間完整逐欄差異只在核准白名單內。

| 配對 | 控制組秒 | 新路徑秒 | 差值秒 |
|---|---:|---:|---:|
| 1 | 211.089 | 170.680 | 40.409 |
| 2 | 210.921 | 173.227 | 37.694 |
| 3 | 185.663 | 185.212 | 0.451 |
| 4 | 200.749 | 165.024 | 35.725 |
| 5 | 190.148 | 203.836 | -13.688 |

控制組中位數 **200.749s**，新路徑 **173.227s**，差 **27.522s（13.71%）**。inconclusive：保留全部數字，但不足以宣稱穩定端到端加速。各次完整紀錄與暖機均保留於[matched performance](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/matched-performance/summary.json)及[量測／完整輸出對帳](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/final-measurement-audit.json)。

兩個profiling另外執行，不能用其291.089／241.628秒比較加速。[phase CSV](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/observed-phase-comparison.csv)記inclusive／self／calls；self為扣除其他已觀察子呼叫，不是排除所有Python子函式。Ownership含contour／outline／anchoring，不能重加。正常粗分段以[每次read＋其餘完整workflow](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/normal-coarse-stages.csv)對帳wall，共享成本不任意分攤。

本次Body仍264筆；真正消除的是後段重型工作76→18roots，不是再次宣稱候選縮減。每root自己的producer／完整audit、live scope／authority／elevation、完整來源重綁、cuts及逐Body當地關係仍保留。不得把局部26秒、歷史B1／B2收益、root比例或免費oracle相加。原先以不同計時端點解釋歷史116秒與本次結果的說法已由後續調查撤回，修正依下節。

## 封存前效能調查補充

2026-12-07封存審查納入[效能回退根因調查](../../../../tmp/y05_slowdown_20261206/report.md)。歷史約116秒為602 Bodies版本，其後本體模板版本為264 Bodies、正常完整流程中位82.407秒；其計時均涵蓋DXF讀取至World／Review與completion，不能以端點不同解釋最新173.227秒。實際dirty source不同，歷史source snapshot與DXF／環境對帳均保留於調查證據。

獨立observed run的204.331秒中，雙圍令`project_waler_lifecycle`三次inclusive為123.290秒，內含70次`evidence_signature`共116.856秒；不可相加。這是新版雙圍令權限準備路徑反覆展開整份World／證據的新增整合成本，不是58個合格角撐重型後段未被省略。另兩次正常run為183.868／179.887秒，完整輸出符合本change核准結果；這些是根因重現，未替代上列各5次正式樣本。

換入歷史空settings早退路徑的隔離控制雖較快，但W8／W9 contact review及初始設計分區有具體差異，**不具正確性等價，不能作修正方案**。單次簽章內DAG memo實驗也未證明穩定的大幅收益。後續應另評估簽章重算與生命週期呼叫時點，保留來源、權限、scope、高程、blocker及freshness重驗；本次不實作、不建立該效能change。

本change功能／安全驗收及58個root實際省略重型計算的證據保持；**整體效能仍為inconclusive，且整合版本有已確認的新增效能問題尚未修復**。封存不代表整體效能回退已解決，也不將其納入角撐分組／18B0的修復範圍。

## 限制與剩餘問題

- **CRITICAL：0**，本次scope沒有未封閉的新產品回歸或政策外差異；已完成證據不代表未知圖面皆可取得重用資格。
- **WARNING**：repository仍有上述35個既存／資料／GUI問題，raw suite未全綠；沒有修改GUI、降低assertions、刪測試或改資料繞過。
- **WARNING**：一般分組缺口與18B0端板假設辨別留後續獨立工作；新加速缺少證明時保持目前辨識。
- **WARNING**：正式suite曾有大時鐘間隔而CPU增量有限，原因未定；該wall不作效能證據。效能只採上述固定版本、正常配對樣本。
- **WARNING**：後續調查確認雙圍令完整證據簽章的新增整合效能成本；本次保留具體反例與時間，不以功能完成宣稱效能回退已解決。

不需要新增使用者工程政策決策。Apply驗證期間DXF／golden／saved corpus／核准reference／main specs均未修改；[完整性紀錄](../../../../tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/final-integrity-audit.json)核對A1的2206個路徑及明列的授權改動。ARCHITECTURE／DOMAIN／WORKFLOW只更新已驗證的模板集合、cuts、當地失敗與生命週期。後續封存的main specs同步結果另以封存紀錄為準。

上述為Apply與verification完成時的結果；規格同步與封存狀態以後續封存紀錄為準，原始測試／量測證據不覆寫。
