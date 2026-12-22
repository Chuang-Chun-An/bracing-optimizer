# Stage F 完整辨識效能驗收（2026-11-25）

## 閱讀導航

- **P0 現在必讀**：「驗收結論」及「配對樣本」。本次通過；不需要再讀歷史效能模型才能判斷。
- **P1 實作前閱讀**：「計時邊界」、「分組階段成本」及「Seed reuse 比較」；產品規則仍以四份 delta specs 為準。
- **P2 需要時再讀**：[Gate 1](gate1-report.md)、[Gate 2](gate2-report.md)、[全部精度原始樣本](../../../tmp/corner_brace_tolerant_stage_f_20261124/results.json)、[來源與設定 manifest](../../../tmp/corner_brace_tolerant_stage_f_20261124/manifest.json)。可先跳過大型 World／Review／Debug references。

## 驗收結論

6組 ABBA／BAAB、24個 fresh processes 全部完成；每組 A／B 各兩次，沒有刪除、替換或重跑任何正式樣本。整體由全部12筆 Before及12筆 After各自取中位數：

| 項目 | 實測 |
| --- | ---: |
| Before完整 recognition median | 144.158833 s |
| After完整 recognition median | 131.612109 s |
| 改善 | 12.546724 s／8.7034% |
| After較快的配對組 | 6／6 |
| 實際分流 | 67 canonical／82 legacy → 143 canonical／6 legacy |
| 正式樣本 observer | 0 |
| Outlier刪除／正式樣本重跑 | 0／0 |

符合「改善至少10秒 **或** 10%，且至少4／6組較快」：本次通過的是秒數門檻，未達10%百分比門檻。Fallback比例下降，沒有以增加fallback換速度。完整正常新流程全檔約131.612秒；此為本機、固定Y05第三層輸入及fresh狀態的實測，不外推其他圖檔、含人工決策的replay或一般加速百分比。

24筆的完整 World／Review／Debug 各自與相同版本reference逐欄相等；原始binary64數值以bits比較。Before正式60角撐／60relationships／277 structured／290 diagnostics；After為60／60／511／290。134則diagnostic文字依Gate 2契約改變，owner／handles／ordering保持；未刪unresolved。詳見[驗收稽核](../../../tmp/corner_brace_tolerant_stage_f_20261124/acceptance-audit.json)及[正式差異](gate2-report.md#正式差異與資料保全)。

## 配對樣本

表內秒數僅為顯示而四捨五入；判定使用JSON全部原精度。A＝Before，B＝After。每組的A1／A2、B1／B2按該組實際出現順序列示。

| 組 | 實際順序 | A1 | A2 | B1 | B2 | A median | B median | 改善秒數 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ABBA | 140.344 | 139.900 | 134.154 | 128.134 | 140.122 | 131.144 | 8.978 |
| 2 | BAAB | 144.074 | 144.244 | 129.600 | 133.168 | 144.159 | 131.384 | 12.775 |
| 3 | ABBA | 142.402 | 144.390 | 133.289 | 131.068 | 143.396 | 132.178 | 11.218 |
| 4 | BAAB | 142.607 | 144.243 | 132.157 | 130.415 | 143.425 | 131.286 | 12.139 |
| 5 | ABBA | 147.366 | 156.588 | 155.337 | 128.404 | 151.977 | 141.871 | 10.107 |
| 6 | BAAB | 144.565 | 141.637 | 147.005 | 128.815 | 143.101 | 137.910 | 5.191 |

較慢的155.337秒After、156.588秒Before等全部保留。組5、6亦按相同規則取中位數；沒有另選較快樣本。

## 計時邊界

Before直接從Gate 2前保存且逐檔校驗的完整`before/dxf_import/` package載入，實際執行原67／82分流；After載入目前完整package。沒有強迫legacy、偽造proof、關閉downstream或使用oracle替換正式候選。

DXF SHA-256為`4a0352691987370d8d7136f24c0abb4478cca776a8dca0cd145eb2ca842439d9`。Input、mapping、tolerances、design version 2及fresh initial Review state固定；每次核對程式及reference hashes。`PYTHONHASHSEED=0`、UTF8及OMP／MKL／OpenBLAS／NumExpr threads=1；Python、platform、PID、GC狀態、process CPU及實際module path逐筆保存。24個PID均不同。

Timer只有完整`workflow.recognize(mapping)`：包含scope／normalizer／proof／provenance、core、terminal／ownership、relationships、source catalogue及該操作所需Review／高程處理。DXF read、Workflow建立、GC預先collection、Tk／Canvas、observer、完整輸出核對、JSON／gzip與hashing均在timer外。正式樣本沒有patch／observer；實際route另以完整回放記錄，並由相同程式／設定及相同完整輸出綁定，不冒稱在每筆timer內觀察route。

[Runner與4項邊界檢查](../../../tmp/corner_brace_tolerant_stage_f_20261124/test_runner.py)涵蓋timer呼叫順序、失敗不成成功樣本、六組平衡排程，以及秒數／比例OR加4組門檻的邊界。初始manifest、正式seal及observer與normal samples全部保留；之後僅更新必要長期文件與change追蹤，不改被量測的production或tests。

## 分組階段成本

以下計數來自獨立實際回放；時間來自另外兩次關閉逐predicate計數hook的粗粒度觀察，**不屬24筆正常樣本**。同一階段跨互不重疊roots可加總；不同階段為巢狀inclusive，不能相加，也不能將觀察回放的差值宣稱正常淨收益。完整細表見[粗粒度成本](../../../tmp/corner_brace_tolerant_stage_f_20261124/coarse-stage-summary.json)；逐predicate呼叫次數另見[完整觀察帳本](../../../tmp/corner_brace_tolerant_stage_f_20261124/observations-summary.json)。

### 76個Block roots

| 數量／實測階段 | Before legacy | After canonical |
| --- | ---: | ---: |
| 原raw provenance records（保全） | 10,640 | 10,640 |
| Canonical physical supports | 不適用legacy | 2,203 |
| RailTracks | 1,247 | 1,241 |
| 完整列舉track pairs | 9,902 | 9,776 |
| raw bodies／body-support呼叫 | 439 | 509 |
| Graph V／E | 3,695／4,455 | 2,064／2,824 |
| Contours | 28,576 | 28,576 |
| Anchored outlines | 5,514 | 5,832 |
| ownership `_collinear_overlap`實際呼叫 | 165,385 | 97,136 |
| ownership `_same_finite_line`實際呼叫 | 71 | 64 |
| 完整root candidate calls，含當次core及其terminal／ownership | 120.539 s | 105.335 s |
| Geometry core（不含下列ownership） | 32.820 s | 2.918 s |
| RailTrack建立，已含於geometry | 32.504 s | 0.585 s |
| Graph／contours，已含於ownership | 36.761 s | 19.901 s |
| Plate assessment，已含於完整root call | 87.309 s | 59.759 s |
| Canonical完整finite ownership（包含adapter及assessment） | 不適用 | 68.885 s |
| Tolerant normalizer／proof producer | 不適用 | 17.198 s |
| Root內tolerant validity重驗，巢狀於上述流程 | 不適用 | 24.383 s／228 calls |
| Body provenance views，已含於完整root call | 不適用 | 15.579 s／509 calls |

Pair數由實際單次track-build結果及兩版本皆逐一走訪的全部unordered pairs計算，並與canonical materialized pair table逐root核對；不是時間模型。方向與width政策不改。Contours沒有下降，raw bodies及outlines反而增加，不能由segments或候選數推速度。

### 6個composite roots

全部保持實際legacy、canonical core calls=0。Tracks30、pairs102、raw bodies3、graph55／62、contours34、outlines0、body-support calls3、ownership collinear comparisons71均不變。只有兩個具body組建立該graph，四個零body組仍依既有完整證據驗收，沒有新增body=0捷徑。

粗粒度觀察的完整root candidate calls為0.885／0.332秒，legacy geometry為0.586／0.254秒，plate assessment為0.287／0.073秒。這是單次觀察波動，**不能宣稱本change讓composites加速**；其算法、來源及route沒有改變。仍為2組G4及4組G5，具體共同owner／跨來源body原因見[Gate 2 composites](gate2-report.md)。

### 共享downstream與正常時間的限制

完整relationship refinement是全檔共享操作，粗粒度觀察Before0.605秒、After0.430秒。另有root candidate call外的tolerant validation 76 calls／6.810秒，保留於global-unallocated帳本。其他角色、catalogue、Review／高程與必要流程亦全部包含於24筆正常timer；目前不將這些共享或未捕獲root identity的成本硬分給76／6。

因此105.335秒不是76 roots「完整正式route總時間」，也不能與共享或巢狀行加成131.612秒。正常完整route／全檔淨收益只採24筆實測的144.159→131.612秒；分組觀察用於解釋成本位置，沒有按root比例或候選減幅外推。

## Seed reuse 比較

| 面向 | 本次直接有限支持等價 | 暫停的RailTrack seed reuse |
| --- | --- | --- |
| Roots | 原82中76個Block正式採用；原67亦依同一通用政策處理；6 composites仍legacy | 舊研究模型針對76 legacy roots；新mixed route下可用範圍與6 composites收益未證明 |
| 秒數 | 正常配對實測全檔改善12.547秒 | 歷史模型12–17秒，未實作、沒有paired實測，不可與本次並列為已獲收益 |
| 正確性風險 | 誤合併、raw authority、完整新候選及人工target；已分階段驗證 | 重用錯seed／scope／order／raw provenance；仍需獨立oracle與正式route驗收 |
| 實作面積 | Pure direct matcher／projection、狹義scope proof、typed activation／consumer及Review安全驗收 | 預期限RailTrack單次call seed evidence與回歸；目前沒有已建change或實作，不能當成確定更小的完成方案 |
| 可否獨立 | 已完成本change既定範圍 | 可另立項，但需以本次正式143／6重新量測與證明 |
| 收益重疊 | 已改變原76 roots的計算支持與RailTrack工作量 | 原模型同樣涵蓋這76 roots的工作，收益會重疊；不能把12.547與12–17秒相加 |

本次沒有建立seed reuse change、persistent／cross-operation cache或其他優化。六個aggregate若未來改route，仍須取得具體operation-local共同owner及完整跨來源evidence；不能靠joined owner、拆leaf、body數相同或產品角色猜測解決。

## 後續與限制

Stage F通過，已完成最小DOMAIN／ARCHITECTURE／WORKFLOW更新及最終verification。幾何誤差定稿維持精確`1e-10 mm`，無新產品政策待決；已有人工資料仍需當次唯一證據，未解工程問題由Review處理。沒有sync main specs或archive；最終完成度以[tasks.md](tasks.md)及[verification-report.md](verification-report.md)為準。
