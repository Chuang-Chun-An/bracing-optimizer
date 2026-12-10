# Design

## 閱讀導航

- **P0／現在必讀**：D1「分離評估事實」、D2「pending 判定」、D3「待選資格」。
- **P1／實作前閱讀**：D4「顯示方式」、D5「生命週期」及兩個 Stop Gates。
- **P2／需要時再讀**：角色證據、風險與 rejected alternatives；Solver 與 persistence schema 可先跳過，因本次不修改。

## Context

現有 `design_zones.member_design_entries()` 會用 disposable `connect_components_to_walers()` 做幾何資格判斷，但 Brace 正式連接失敗後的 `selection_source="unresolved"` 會使 axis-extension authority 消失，形成「連接失敗 → 無法進待選清單 → 無法調高程」的循環。

既有 `resolve_brace_waler_connection()` 與 `connect_components_to_walers()` 可作 pure、non-mutating 幾何評估。正式重建仍由 `revalidate_elevation_relations()` 負責。CornerBrace 則包含 Body、Waler relationship、Strut relationship、Terminal 與 Ownership 等多階段證據，不能只憑一般端點距離安全推論 pending。

## Decisions

### D1：以最小 typed assessment 分離五種事實

新增或整理一個暫態 immutable assessment，至少能分開表達：

- `geometry_eligible`：來源與本體／軸線是否足以成為可靠 Review member。
- `current_relation_status`：目前高程的正式關係結果。
- `cross_elevation_probe_status`：`not_run`、`unique_complete`、`none`、`ambiguous`、`same_waler`、`over_distance` 或 `unsupported_role` 等結構化結果。
- `design_zone_eligible`：是否可進待選清單。
- `presentation_category`：normal、pending、warning、error 或 critical。

欄位名稱可依既有 model 命名調整，但不得以單一 `pending: bool` 同時決定待選資格、正式關係、blocking 與顏色。Assessment 不保存 probe 找到的 Waler／Strut identity。

### D2：Pending 是不提交的跨高程證明

只有同時符合下列條件才是 Elevation pending：

1. 目前高程正式連接失敗。
2. 失敗原因只有高程不符。
3. 另一個既有高程使用同一組既有 pure geometry helpers，可形成完整且唯一的合法關係。
4. 不存在零解、多解、同一 Waler、超過 `600 mm`、來源或本體／軸線錯誤。

Probe 只回傳結構化 outcome，不採用端點、不寫 From／To、不建立 attachment、Candidate Point、forbidden point、Project row 或 Solver input。

Brace 可直接使用既有 pure resolver。Strut 的中心軸與來源證據足夠，但第一版納入前必須以 focused tests 證明正向、零解、多解及不提交關係。CornerBrace 第一版回傳 `unsupported_role`，不得猜測 pending。

### D3：設計分區資格只看可靠 Review member

待選資格不要求正式連接完成，也不要求 pending。只要：

- 來源身分唯一且可追溯；
- 本體或軸線可靠；
- 沒有使 member 本身失效的來源／幾何 error；

就可進待選清單。`selection_source == "unresolved"` 不能單獨構成排除理由。Warning 不自動取消資格；真正的來源重複、member identity 衝突、軸線失敗或不可靠本體仍排除。

Y29 第一層 B12～B19 應全部保留於待選清單，但依目前證據全部顯示 error：B12、B18、B19 只有 W6 一端成立；B13～B17 只有 W2 一端成立；另一端在 `0 mm`、`100 mm` 或全部既有 Waler 中都沒有完整合法關係。

歷史 `Y29_test.dxf` B15 的 W18／W19 多解維持 error；若其來源及軸線仍可靠，仍可進待選清單。

### D4：Pending 由 Review projection 顯示

不擴充底層 `ValidationMessage.severity`。Canonical validation 仍保留 completion-blocking error；Review projection 根據 typed assessment 將「只有高程待調整」顯示為灰紫色 pending。

顯示優先序為 `critical > error > pending > warning > info > success`。任何其他 error／critical 都覆蓋 pending。不得解析中文訊息或顏色決定工程狀態。

既有問題計數、completion gate、confirmation、排序、`info` 藍色、warning 黃色、error 紅色、critical 顯示均不改變；`DOUBLE_WALER_RECOGNIZED` 仍為藍色 info。

### D5：完整重算，不保存跨高程 host

高程改派只作用於使用者選取的 member。提交後由既有 rebuild 流程從 active sources 完整重算正式關係及 assessment。Pause／Resume、exclude／restore、manual replay 與 changed-content recovery 都不得保存 probe 的 Waler／Strut identity。

Pending 仍阻止完成匯入，且不需要 schema migration。

## Stop Gates

### Stop Gate A：Pending 判定安全

進入顯示實作前必須證明：

- reliable geometry 不因 formal connection 失敗而消失；
- geometry-only probe 不提交跨高程 identity；
- 只有唯一其他高程完整成立時才 pending；
- 零解、多解、同一 Waler、超距離仍為 error；
- 缺 structured evidence 的角色不猜 pending；
- pending 仍阻止完成匯入；
- 不產生 Project 或 Solver 效果。

### Stop Gate B：設計分區與生命週期

完成前必須證明：

- 待選資格不再直接依 `selection_source == "unresolved"` 排除；
- 可靠 member 保留修正入口；
- B12～B19 逐支有明確的清單資格與顯示分類；
- 改派只作用於使用者選取構件，之後完整重建；
- Pause／Resume、exclude／restore 不保存 stale host identity；
- 不需要 schema migration。

## Rejected Alternatives

- **把 pending 加入底層 severity**：會擴大影響問題計數、completion、排序與既有顏色語意。
- **所有 unresolved member 都標 pending**：無法區分缺端、多解、同一 Waler、超距離與來源／幾何錯誤。
- **為 CornerBrace 複製簡化幾何算法**：會繞過既有 Body、Terminal 與 Ownership 證據鏈。
- **保存跨高程 host identity 等使用者改派**：會產生 stale relationship 並違反正式同高程連接規則。

## Risks

- Pure probe 若沒有重用既有 resolver，可能與正式重建漂移；實作不得複製第二套規則。
- 待選資格放寬後，必須確保來源／member identity 真正不可靠者仍被排除。
- Strut 正向 pending 尚無實際 Y29 案例，必須先用 focused tests 建立證據。
- CornerBrace 暫不納入 pending，可能仍顯示 error，但可避免錯誤降級。
