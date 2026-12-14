# Implementation Verification：stabilize-dxf-initialization-before-waler-validation

## 閱讀導航

- **現在必讀**：「結論」與「效能」兩節。
- **需要時再讀**：「需求對照」查每條 delta requirement 對應的程式與測試；「已知限制」列出移出本案與既存失敗。
- **可先跳過**：逐樣本秒數與完整差異路徑，請見 `tmp/y05_init_apply_20261214/report.md`。

## 結論（2026-12-14）

- 進度 21/21，Stop Gate A／B／C／D 都已通過。
- 正確性：Y05、Y1A、第二層圍令案例的完整比較中，只有本案定義的差異。
- 效能：正常 Y05 開啟由中位 258.6 s 降到 117.2 s（−54.7%），屬可重現的整體改善。
- 範圍調整：C3／C4（雙圍令準備內部的證據重用）及「缺高程時先判側」已依使用者決定移到後續 change。
- 尚未 sync／archive。

## 效能

| 項目 | 前（`1120b3c5`） | 後（`cd695ed2`） |
|---|---:|---:|
| 五次交錯 fresh-process wall 中位 | 258.6 s | 117.2 s |
| CPU 中位 | 247.7 s | 110.9 s |
| 完整雙圍令 prepare 次數 | 3 | 0 |

- 每一輪都是後版本較快。十個樣本都是 passed，manifest 沒有變動。
- 改善來源：
  - 普通設定在第一次 pair 投影前交接（B2），去掉補回 169 筆造成的一次 prepare。
  - 本體處置提前一次完成（C2），去掉撤權再恢復造成的 prepare。
  - 沒有縮減任何安全檢查。

## 需求對照

| Delta requirement | 實作 | 測試／證據 |
|---|---|---|
| 初始設定「初始分區與空材料型式必須成為一般設定」 | `initial_design_settings.initialize_design_settings`：依高程分桶；`initialization_plan`：同次重用 | `InitialTwoGroupPlanningTests`、`InitialTwoGroupWorkflowTests`、`test_late_*`、`test_names_and_form_ids_*` |
| support-adjacency「v2 DXF 新匯入支撐須共用零高程初始分區」（取代舊幾何分群） | 移除 `support_groups`，不再呼叫 `initial_support_groups` | 0°／4°／8°、兩組 pair、0.5 mm tie、未連接 Strut、重排／反向；Y1A 單一 0 mm 區 |
| 雙圍令「首次初始化須以齊備設定評估雙圍令權限」 | `_seed_initial_design_settings` 放在第一次 `project_waler_lifecycle` 之前 | `test_ordinary_settings_precede_first_pair_projection`、失敗注入、`test_waler_pair_current_y05` |
| 雙圍令「可靠判側不得與正式關係或零關係證明混用」 | 本體處置提前一次 finalization，並以 `_body_disposition_inputs` 守門 | `test_dxf_body_disposition_handover`、Y05 無撤權且雙圍令 child 正式；缺高程無 From／To |
| 雙圍令「證據重用須保留完整依賴及交易目前性」（已修訂為本案不減少檢查） | 未修改 pair transaction／projection／permission context | pair 系列測試在全套件通過 |
| 生命週期與還原（D5／D6.1） | 沿用既有流程 | `test_saved_split_zones_under_old_policy_*`、`test_dxf_waler_restore_current_relations`、`test_failure_at_each_private_stage_*` |

## 回歸

- **全套件**：C2 後 312 模組全部執行。相較前次最終執行，新增的失敗只有兩項：
  - module boundary：新測試的 import 寫法，已修正並重跑通過。
  - progress GUI：負載下計時不穩，單獨執行通過。
- **其後提交**：只改測試與文件，production 程式未再變動。
- **最終 focused**：94 tests OK。

## 已知限制

- **既存失敗，不屬本案**：
  - `test_support_design_entry_gui.test_main_creates_zone_and_moves_only_selected_member_without_losing_versions`：`1120b3c5` 上同樣失敗。
  - `test_dxf_input` 的 5 項與 `test_dxf_bim_block_recognition` 的 5 項：與前案最終執行相同，含使用者決定保留的 4 項。
- **刻意改變的行為**：Y05 W8／W9 的 contact review 不再保留暫時撤權的殘留值。
- **移出本案、另開後續 change**：
  - C3／C4 證據重用。
  - 缺高程時的判側政策。
