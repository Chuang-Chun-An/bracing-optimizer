# 驗收紀錄：高程只影響相接，不讓圖塊支撐因高程而消失

## 閱讀導航

- **P0 現在必讀**：「結論」。
- **P1 需要時再讀**：「規格對照」「範例圖快照」「跨模型審查」。
- **可先跳過**：「測試執行」的細節數字。

## 結論

- 符合 spec 與 tasks，全部任務完成。
- 圖塊支撐只因高程而無法以同高程圍令決定範圍時，改用全部圍令決定，照常成為正式、未連接的支撐，可在設計分區補高程；正式連接仍只接同高程。
- 高程完整的範例圖結果不變（y29 只差根因提示中刪去的半句）。
- 實作中發現的連帶效果：清除分區高程後，角撐本體也保留，只在同高程相接。已補 spec 情境與測試。
- 全套乾淨取出測試通過（HEAD `eb2bdebc`）。

## 規格對照

| Spec 情境 | 證據 |
|---|---|
| 圖塊支撐缺高程仍顯示 | `ElevationOnlyGatesConnectionTests`：`test_missing_elevation_keeps_a_formal_unconnected_strut`、`test_strut_problems_are_connection_only`、`test_strut_and_walers_are_assignable_and_walers_find_their_side` |
| 圖塊支撐補對高程後相接 | `test_assigning_the_right_elevation_connects_and_a_wrong_one_stays_repairable`；Y1A `test_legacy_source_pairs_survive_unset_pause_assignment_clear_and_resume`（15 支全部相接、缺高程清單為空） |
| 清除分區高程不使支撐與角撐消失 | `Y1AClearedZoneTests`（支撐 15、角撐 52 保留；所有連接與角撐連接皆同高程且有效） |
| 用全部圍令仍決定不了 | `FallbackRoutingTests`（5 項：只在同高程範圍不完整且有圍令被篩掉時重跑；重跑失敗或多解保留原結果） |
| 選定圍令只因高程不能相接不報幾何錯誤；真正交點失敗照舊 | `SelectedWalerTopologyTests`（3 項，含平行圍令在三種 eligible 設定下皆報錯） |
| 根因提示只列正式構件 | `test_missing_elevation_root_cause`：`test_root_cause_lists_only_members_whose_own_elevation_is_missing` 等 |
| 加註只限構件自身缺高程（A3） | `test_strut_connection_error_is_annotated_only_for_its_own_missing_value`、`MissingElevationFillTests` |
| 高程完整結果不變 | 範例圖快照（下表）；`test_complete_elevations_connect_as_before` |

## 範例圖快照

`tmp/recover-elevation-blocked-block-struts/snap_init.py`，以原始高程辨識，輸出完整 result repr 與保存狀態。改前在 HEAD `ab9cc5c7` 的乾淨匯出執行；改後為最終程式（含 review 1 修正）。

| 範例圖 | sha256 前 16 碼（改前 → 改後） | 結果 |
|---|---|---|
| Y05 第一層 | 12ba01ca4804cc81 → 同 | 相同 |
| Y05 第三層 | 1e154e93aefaf0e2 → 同 | 相同 |
| Y1A | 201a9983c80c2c7f → 同 | 相同 |
| y29 第一層 | 5983f258bd9f6c21 → 5b62fa1cc95e03ba | 只差根因提示句子 |
| 第四層 | b7b6eeb9ce21c3b9 → 同 | 相同 |

- y29 本來就有 32 支斜撐缺高程，所以有根因提示。把改前輸出中的「可能使圖塊支撐無法決定範圍、圍令無法判側、角撐無法辨識」換成「可能使角撐無法辨識」後，與改後逐位元相同。

## Y05 第三層缺高程情境（`probe_y05.py`）

| 情況 | 支撐 | 缺高程清單 | 範圍錯誤 |
|---|---|---|---|
| 只缺支撐 | 21 支正式、未連接、可指派 | 21（支撐） | 0（前案為 21） |
| 只缺圍令 | 21 支正式、未連接、可指派 | 10（圍令） | 0 |
| 全缺 | 21 支正式、未連接、可指派 | 164 | 0 |

## 跨模型審查

- Review 1（`tmp/recover-elevation-blocked-block-struts/review_1.md`）：3 項發現全部成立。
  - High：高程排除會掩蓋真正交點失敗 → 修正為確認交點成立才略過，補測試。
  - Medium：測試未覆蓋真正交點失敗 → 補測試；移除修正時測試會失敗。
  - Medium：Y1A 角撐測試新失敗 → 行為符合「高程只影響相接」；該測試改以舊路由重現「無目前角撐本體」情境，原斷言不變；新行為另立測試。
  - 7 項既有 assertion 修改判定全部正當、未放寬。
- Review 2（`review_2.md`）：無發現，核准。審查者以 mutation 確認新測試能在錯誤實作下失敗。

## 測試執行

| 範圍 | 結果 |
|---|---|
| focused（15 模組） | 通過：passed 453、已知失敗 2、新失敗 0 |
| boundary | 通過：27 passed |
| full `--clean`（HEAD `eb2bdebc`） | 通過：total 4702、passed 4637、skipped 54、已知失敗 8、新失敗 0、偶發重跑通過 3 |

偶發重跑通過的 3 項都已列在 `docs/KNOWN_FAILING_TESTS.md` §1.3。

## 已知限制

- 上下層圍令平面重疊又缺高程時，用全部圍令仍可能多解；維持原本的範圍無法決定，使用者補高程後即可依同高程決定。
- 前案（explain-missing-elevation-blocking）的 A1／A2 加註已移除；舊保存狀態中殘留的加註文字會在重算時清除。
- 主規格同步在封存時進行。

## 是否超出原始規格

- 角撐本體保留是規則修改的連帶效果，未改角撐核心；已補 spec 情境並經審查。

## 暫存檔

- `tmp/recover-elevation-blocked-block-struts/`：封存時（2026-12-16）依 AGENTS §10 整理，只保留 `review_1.md`、`review_2.md`、`snap_init.py`、`probe_fallback.py`、`verify_last.md`。其餘探針、快照（`baseline/`、`after/`、`after2/`）、`head_src/`、審查原文與驗證輸出共 1102 個檔案，壓縮於 `C:\archive\2026-12-16-recover-elevation-blocked-block-struts_tmp.zip`（已逐檔讀取驗證）。
- `tmp/elevation_recovery_20261215/`：proposal 引用的現況證據，完整保留。
