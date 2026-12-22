# Tasks

## 閱讀導航

- **P0／現在必讀**：Group 1、Stop Gate A、Group 2、Stop Gate B。
- **P1／實作前閱讀**：[design.md](design.md) D1～D5 與對應 delta spec。
- **P2／需要時再讀**：Group 4 lifecycle 與 integration regression；本文件所有 implementation task 均維持未勾選。

## 1. Typed assessment 與 pure probe

- [x] 1.1 建立最小 immutable typed assessment，分開表達 geometry eligibility、current relation、cross-elevation probe、design-zone eligibility 與 presentation category；不得只用單一 pending boolean。
- [x] 1.2 讓 Brace probe 重用既有 pure resolver，覆蓋完整兩端、唯一性、不同 Waler、`<= 600 mm`、零解、多解及同一 Waler；不得提交 From／To、端點或 host identity。
- [x] 1.3 為 Strut 加入 focused tests，證明可靠中心軸／來源可獨立保存、唯一其他高程可 pending、零解／多解保持 error，且 probe 不提交正式關係；測試通過後才納入。
- [x] 1.4 CornerBrace 第一版標記為 structured evidence 不足／unsupported role，不推論 pending，保留既有正式辨識與 error。
- [x] 1.5 驗證 assessment 不建立 CornerBrace attachment、Candidate Point adoption、forbidden point、Project row 或 Solver input。

## Stop Gate A：Pending 判定安全

- [x] A.1 reliable geometry 不因 formal connection 失敗而消失，且 probe 不提交跨高程 Waler／Strut identity。
- [x] A.2 只有唯一其他高程形成完整合法關係才 pending；零解、多解、同一 Waler、超過 `600 mm` 保持 error。
- [x] A.3 缺 structured evidence 的角色不猜 pending；pending 仍阻止完成匯入且不產生 Project／Solver 效果。

## 2. 設計分區待選資格

- [x] 2.1 修正 `member_design_entries()` 或其 assessment provider，使待選資格不再直接依 `selection_source == "unresolved"` 排除，並保留真正來源／本體／軸線 blocker。
- [x] 2.2 新增 Y29 第一層 B12～B19 逐支 regression：八支皆為可靠待選 member；B12／B18／B19 僅 W6 一端成立，B13～B17 僅 W2 一端成立，全部顯示 error 而非 pending。
- [x] 2.3 分開覆蓋「可進待選且 pending」、「可進待選但 error」及「本體／來源不可靠而不可進待選」三種情況。
- [x] 2.4 覆蓋歷史 `Y29_test.dxf` B15 W18／W19 歧義：維持 error；來源與軸線可靠時仍保留待選資格。
- [x] 2.5 驗證 UI `_refresh_members()` 可顯示 eligible unresolved member，且不需移除既有 ineligible filter。

## Stop Gate B：設計分區與生命週期

- [x] B.1 待選資格與 pending 分離，可靠 member 保留修正入口，B12～B19 清單資格與顯示分類逐支固定。
- [x] B.2 高程改派只作用於使用者選取 member，提交後由既有流程完整重建。
- [x] B.3 Pause／Resume、exclude／restore、manual replay 與 changed-content recovery 不保存 stale host identity，且不需要 schema migration。

## 3. Review presentation

- [x] 3.1 由 typed assessment 在 Review projection 產生 pending category；不得擴充 `ValidationMessage.severity`。
- [x] 3.2 實作 `critical > error > pending > warning > info > success` 顯示優先序及灰紫色 pending；其他 error／critical 必須覆蓋 pending。
- [x] 3.3 驗證 pending 保持 blocking，但不改問題計數、completion gate、confirmation、排序及既有 severity contract。
- [x] 3.4 回歸 `DOUBLE_WALER_RECOGNIZED`、`BRACE_AXIS_EXTENDED_TO_WALER` 與其他 info 仍為藍色，warning 黃色、error 紅色、critical 顯示不變。

## 4. Lifecycle 與驗證

- [x] 4.1 覆蓋高程改派後 formal／pending／error 的完整重算，以及未選取 member 不受改派影響。
- [x] 4.2 覆蓋 pending 不建立正式關係、不產生 Project row 或 Solver input，並持續阻止完成匯入。
- [x] 4.3 先執行 focused unit tests，再執行 Y29、設計分區、elevation relations、Review presentation 與 lifecycle regression tests。
- [x] 4.4 確認沒有修改 `0／100 mm` 初始政策、`600 mm`、完整兩端、唯一性、info 藍色、Solver、材料政策或 Project schema。
- [x] 4.5 執行 `openspec validate classify-default-elevation-connections-as-pending --strict`，並對照 proposal、design、delta specs 與本 tasks，確認未超出 scope。
