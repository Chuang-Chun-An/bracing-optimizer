# Design：後來才辨識出的構件自動加入同類的分區

## 閱讀導航

- **P0 現在必讀**：「決策摘要」與 D3。
- **P1 實作前閱讀**：D1、D2、D4；「風險與取捨」。
- **P2 需要時再讀**：「現況追查」，說明第一次辨識為什麼會分區、後來的為什麼不會。
- **可以先跳過**：第一次辨識的初始化細節，本案不改。

## 現況追查

- 第一次辨識時，`recognize()` 用 `_new_source_values()` 算出圖面上所有新來源的初始值（第一層 0 mm、第二層圍令 100 mm），交給 `_initial_design_values`。`initialize_design_settings()` 依這份清單建立「一般構件分區」與空材料型式，並把可靠構件放進去（`dxf_import/initial_design_settings.py`）。
- 辨識完成後，這份清單併入 `_initial_design_seen_sources`，然後刪除（`review_workflow.py` 的 `recognize()`）。之後的排除來源、高程重建都沒有這份清單，因此不會分區。
- Y29 實測（`tmp/y29_operation_test_20261221/zone_probe.py`）：第一次辨識後 144 個構件全部在 DZ1，包括 52 支角撐。排除 10 個來源後，新出現的 30 支角撐都沒有分區，但 `support_design_entries()` 判定它們都可以分區。被排除構件的分區指派仍然保留。
- 使用者手動加入分區時，走的是 `_set_member_design_settings()`：用 `review_design_elevations()` 把設定換算成高程狀態，再由 `_commit_elevations()` 整張重新辨識。

## 決策摘要

| 編號 | 決策 |
|---|---|
| D1 | 「從未成為正式構件」用 live Review 中的一份記憶判斷，不寫入存檔 |
| D2 | 新增純函式，依同類唯一分區算出要加入的指派 |
| D3 | 有新指派時，照使用者手動加入分區的流程再辨識一次，直到沒有新指派 |
| D4 | 掛在三個整張重新辨識的提交點，預覽與套用共用同一段 |

## D1：live Review 記住出現過的正式構件

- 在 workflow 新增 `_formal_subjects_seen: frozenset[tuple[str, str]]`，內容是 `(role, elevation_identity)`。
- 每次重建衍生狀態時（第一次辨識、暫停重開、排除、高程重建）把當下所有正式構件併入。判斷時再一律併入「目前的正式結果」（`_seen_formal_subjects()`），所以不經過重建的修補提交，其構件也算出現過，不會被當成後來才辨識出的構件。
- prepared copy 會一起複製；提交失敗時，和其他欄位一樣回到舊值。
- 這份記憶不寫入存檔。暫停後重開時，從重開後的正式結果重新建立。所以「重開」本身不會觸發自動分區，重開之後的排除等操作仍然適用。
- 被使用者移出分區的構件早就在這份記憶中，所以不會被加回分區。這一點不需要額外記錄「誰被移出過」。

**不採用**：比對「操作前一刻」的正式構件。一支構件可能因為某次排除而消失，之後又重新出現；如果它在中間被移出分區，只比對前一刻會誤把它加回。

## D2：純函式 `late_member_assignments`

放在 `initial_design_settings.py`，不依賴 workflow：

```text
late_member_assignments(result, settings, seen, restored_sources) -> MemberDesignSettings
```

- 候選：`result` 中角色為 waler／strut／brace／corner_brace 的正式構件。身分不在 `seen`、沒有分區指派、來源不在 `restored_sources`。可靠性過濾沿用 `initialize_design_settings()` 的條件：身分唯一、選取來源為 auto（斜撐另含 unresolved）、未被排除、可以歸組。不要求已有高程讀數，因為它們正是因為沒有分區才沒有高程。
- 同類鍵：`(role, group)`。圍令的 group 用 `member_group()`（primary_support 或 secondary_waler），其他角色只看 role。
- 參考：同類鍵相同、身分已在 `seen` 中、目前有分區指派的正式構件。參考的分區集合恰好一個，而且這個分區已為該角色指定型式時才加入。型式欄位空白時不加入，也不自動補型式，因為同角色可能有多個型式，系統不猜。
- 只新增指派，不修改既有的指派、分區、型式。沒有新指派時，回傳原本的 settings 物件。

## D3：有新指派就照手動流程再辨識

- 分區決定高程，高程又影響連接，所以只改設定是不夠的。有新指派時，照 `_set_member_design_settings()` 的做法：用 `review_design_elevations()` 換算高程狀態，然後用 `_recognize_staged(..., elevation_state=...)` 再辨識一次。
- 再辨識後可能又出現新的構件（例如角撐接上之後），所以重複執行，直到沒有新指派為止。每一輪都會新增指派；輪數超過目前結果的構件數加 1 時拋出 `DXFImportError`，不發布任何結果。上限每輪依目前結果重算，避免多輪揭露時提早拋錯。
- 這樣提交的結果，等於「用提交後的設定重新辨識」，符合 `dxf-source-exclusion-workflow`「排除後結果等於重新辨識」的要求。
- 代價：有後來才辨識出的構件時，多辨識一次。Y29 的排除預覽約 14 秒，預計增加 10～15 秒。這仍比使用者手動加入分區（約 30 秒）快，而且沒有這種構件時不增加時間。

## D4：三個提交點

1. **來源排除與還原**：`plan_source_exclusion_change()` 在 `_prepared_exclusion_derived_state()` 之前執行 D3。`SourceExclusionPlan` 新增 `support_design_settings`，`_adopt_source_exclusion_plan()` 一併採用，並放進回復用的資料。`restored_sources` 是「排除清單中被移除的來源」。
2. **高程重建**：在 `_commit_elevations()` 的整張重新辨識分支中，辨識後執行 D3。手動修改分區時也會經過這裡，所以使用者改了設定後新出現的構件也適用。
3. **已有結果時重新辨識**：在 `_recognize_current()` 中，只有在 `world_result` 不是 None 時才執行（例如變更圖層用途）。第一次辨識和暫停重開不執行。

預覽和套用都經過同一段程式，所以結果相同。暫停重開沿用暫存成果的判斷（`_valid_initial_world_result`）不變。

## 風險與取捨

- **規則衝突**：既有 Requirement「初始化不得覆蓋已接受來源與人工設定」寫著「不依同高程或區名合併既有使用者區」。本案以 MODIFIED 寫入明確例外。依據是同類構件目前所在的分區，不是高程或名稱。
- **兩組參考衝突**：角撐若分在兩個分區就不加入，可能讓使用者以為功能失效。說明維持「尚未指定設計分區」，與現行相同，不新增訊息。
- **速度**：D3 在有新構件時多辨識一次，時間會在驗證時量測並記錄。
- **暫停重開**：重開時沒有可比對的記憶，所以不套用。這是刻意的保守選擇；若要改，需要修改存檔格式（Level 3）。

## 測試策略

- 純函式測試（合成資料）：唯一分區、多分區、沒有參考、第一層與第二層圍令、已在記憶中的構件、還原來源、人工構件、型式欄位空白。
- Y29 測試：第一次辨識後排除 10 個來源，30 支角撐加入 DZ1；預覽與套用的設定相同；結果等於用新設定重新辨識；暫停重開會沿用暫存成果。
- 移出分區測試：先移出一支角撐，再排除其他來源，它仍然沒有分區。
- 回歸：四張範例圖第一次辨識的快照不變；執行既有 initial design、source exclusion、paused relink 相關測試。
