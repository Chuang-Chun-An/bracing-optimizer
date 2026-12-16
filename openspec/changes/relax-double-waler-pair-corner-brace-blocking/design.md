# 設計

## 閱讀導航

- **P0 現在必讀**：D1、D4。
- **P1 實作前閱讀**：D2、D3、風險。
- **P2 需要時再讀**：現況說明的程式位置。

## 現況

配對評估在 `dxf_import/waler_pair_relationships.py` 的 `assess_pair_relationships`，從下列來源收集「關係痕跡」（trace）：

1. 圍令的連接事實（`facts`）中 `role == 'corner_brace'` 的引用，含 pending。
2. 角撐本體 admission／disposition 的未解本體，原因如 `active_body_unresolved`。
3. 角撐正式連接失敗的迴圈，原因為 `corner_connection_unresolved`。
4. `pending_manual_overrides` 中 role 為 `corner_brace`，或帶 `corner_brace_repair` 的修補。
5. `ELEVATION_RELATION_REQUIRES_REVIEW` 訊息與 topology issue（role 由來源決定）。

pending 的 trace 會讓下列項目改變：

- `completion_blocked` 變成 true；
- `permission_effect` 變成 `revoke`（unresolved 不為空，或兩側都有直接引用時）；
- 產生 direct、partner、unresolved 三種紅字。

`dxf_import/double_waler_contact_refresh.py` 另外把角撐修補待確認（`repair_provenance` 未生效、`corner_brace_repair` override）的圍令加入 `pending_roots`。之後會產生 role 為 `waler` 的 `DOUBLE_WALER_CONTACT_REQUIRES_REVIEW` issue，讓該組不能得到零連接的成對軸線。

## D1 在 trace 收集入口略過 pending 角撐

在 `add()` 中，`role == 'corner_brace'` 且 `pending` 的 trace 直接不加入；非 pending 的角撐 trace 照常加入。

- 這樣不必逐一修改上面五個來源，任何新增的角撐 pending 來源也會一起被略過。
- 「topology 彙總 issue 是否略過」的判斷用 `any(t.pending for t in traces)`。改成在入口略過後，這個判斷只看非角撐的 pending。D2 同時移除彙總 issue 中的角撐來源，兩邊一致。
- 不採用「最後再過濾」的做法。那樣會讓 topology 彙總 issue 被只有角撐的 pending 壓掉後就消失，或反過來留下來；行為難以推論。

## D2 contact refresh 不再把角撐修補列為待確認連接

移除 `double_waler_contact_refresh.py` 中下列兩段 `pending_roots` 來源：

- 角撐 `repair_provenance` 未生效；
- `corner_brace_repair` override。

支撐、斜撐、待確認人工軸線與 `ELEVATION_RELATION_REQUIRES_REVIEW` 的來源不變。

`ELEVATION_RELATION_REQUIRES_REVIEW` 可能由角撐訊息產生。依新規則，只有 `message.role == 'corner_brace'` 的不列入；其他 role 維持不變。D1 的 trace 收集有相同條件，role 由 `add()` 判斷。

## D4 匯入阻擋只看角撐自身的錯誤

現況：`DXFImportResult.can_import` 有三個阻擋來源：error 訊息、待確認人工修改，以及配對的 `completion_blocked`。後者會依未解角撐的型別化證據擋住匯入，即使沒有對應的錯誤訊息。不過這只在附近有雙圍令時才成立。

實作時曾考慮另外保留一個「角撐保底阻擋」。結果發現它會讓目標測試 `test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` 出現矛盾：

- 同一張圖裡有一支沒連接的角撐；
- 沒有雙圍令時可以匯入，加了雙圍令就不能匯入。

角撐能不能匯入，不應該取決於附近有沒有雙圍令，所以不採用這個保底。決定：

- 角撐的匯入阻擋與其他位置的角撐相同，只看角撐自身的錯誤訊息（`can_import` 不變）。
- `assess_pair_relationships` 把略過的未解角撐 trace 收在 `unresolved_corner_relationships`，只供調查與測試確認，不作任何判斷或阻擋。
- 風險：若真實圖面有「本體未解卻沒有錯誤訊息」的角撐靠近雙圍令，以前會被配對擋住，現在可以匯入。以範例圖快照比較 `can_import` 確認；若有改變，列入驗證報告並向使用者說明。

## D3 測試改寫原則

`tests/test_waler_pair_relationship_errors.py` 的 11 個測試用 `relationship_failure(...)` 製造角撐失敗。改寫方式：

- 每個測試先判斷它在驗證「角撐對配對的影響」，還是「一般配對錯誤規則」（伙伴連動、共同 root 不猜配、去重、新鮮度）。
- 前者：assertion 改為新行為。配對不撤銷、圍令沒有紅字、角撐仍有自身錯誤、匯入仍被擋。
- 後者：保留原 assertion，把觸發來源改成未解支撐或斜撐。若現有 fixture 做不到，就新增最小 fixture；不得刪除該規則的覆蓋。
- 所有改動記錄在 `tmp/relax-double-waler-pair-corner-brace-blocking/test_changes.md`（逐測試列出原 assertion、新 assertion、理由），並交 Codex 審查。

## 風險

- **Y05 正常圖**：若 Y05 有未解角撐靠近雙圍令，配對與成對軸線可能改變。以改前改後的辨識快照比較；預期只有雙圍令紅字減少，其他構件不變。若成對軸線改變，列入驗證報告並向使用者說明。
- **角撐錯誤是否仍擋匯入**：以測試確認匯入完成資格（`models.py:1431` 一帶）在角撐未解時仍為 false。阻擋來源應改由角撐自身錯誤提供，不再透過配對。
