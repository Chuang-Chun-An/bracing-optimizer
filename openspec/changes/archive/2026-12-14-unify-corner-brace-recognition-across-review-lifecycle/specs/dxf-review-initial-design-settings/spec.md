# Spec Delta

## 閱讀導航

- **P0 現在必讀**：新增「可靠未採用的 Waler catalogue 候選須取得初次一般設定」。這是 tasks 4.4 後續確認、已實作的行為，補記於此。
- **P1 實作前閱讀**：[design D4 補充](../../design.md)、[tasks 4.4](../../tasks.md)；實作在 `dxf_import/initial_design_settings.py::initialize_design_settings`，測試在 `tests/test_waler_candidate_initial_design.py`。
- **P2 需要時再讀／可先跳過**：主規格其他條款不變。初始分區的分組方式由 `stabilize-dxf-initialization-before-waler-validation` 另行修改；本條只界定「誰是初次設定對象」，與該案的 MODIFIED 條款各自獨立。
- **分類**：初次設定對象範圍為 Product contract；來源競爭、正式採用與同高程連接仍依原 Engineering Hard Constraints。

## ADDED Requirements

### Requirement: 可靠未採用的 Waler catalogue 候選須取得初次一般設定

全新 v2 Review 初次辨識時，Importer 合格 `source_member_catalogue` 中尚未正式採用的自動 Waler 候選，若來源屬本次確定新來源、軸線有限且非退化、具辨識方法、身分在正式構件與 catalogue 合併後唯一，且未被排除，系統 SHALL 依既有新來源 eligibility 為其建立一般 0 mm（第一層）或 100 mm（第二層）分區指派及對應中心高程，沿用普通 assignments 與 `center_elevations` 保存。

此設定 MUST NOT 授予正式採用：不得因此新增正式 Waler、連接、forbidden point、Project row 或 Solver input，也不得解除原來源競爭、權限或 blocking 錯誤。正式構件與其 catalogue 副本 SHALL 只計一次。catalogue 本身多解、manual／非 auto 來源、excluded、requires_review、缺可靠軸線，或非本次新來源者 MUST NOT 藉初始化取得設定。高程投影 SHALL 只讀候選自身的普通設定，MUST NOT 從相交或重疊的正式構件借值，或覆寫另一既有 owner。其他角色的初次設定對象不擴大。

舊檔沒有候選 assignment 或高程值時 SHALL 依既有缺值處理，不補 0／100 mm、不自動建立分區。不新增 schema；runtime 初始設定 policy 版本 SHALL 更新，使舊衍生 cache 失效重建。

#### Scenario: 候選設定在 fresh、記憶體與磁碟 Resume 間一致
- **WHEN** 新 Review 有可靠、唯一、未採用的第一層 Waler catalogue 候選，完成初次辨識後進行記憶體 Resume 與磁碟 Resume
- **THEN** 該候選 SHALL 在三個階段都有相同的 0 mm 一般分區指派與高程
- **AND** 原來源錯誤與 blocking SHALL 保持，不因取得設定而變成正式構件

#### Scenario: 第二層候選使用 100 mm
- **WHEN** 可靠未採用候選屬第二層圍令來源
- **THEN** SHALL 取得 100 mm 一般分區設定，不使用第一層的 0 mm

#### Scenario: 不合格候選不取得預設
- **WHEN** 候選在 catalogue 中多解、為 manual 來源、已排除、requires_review、缺可靠軸線，或不是本次新來源
- **THEN** SHALL 不建立分區指派或高程

#### Scenario: 正式構件的 catalogue 副本只算一次
- **WHEN** 同一身分同時是正式 Waler 並出現在 catalogue
- **THEN** SHALL 只建立一筆指派，其他角色的 catalogue 項目不因本條取得設定

#### Scenario: 舊檔缺值不補
- **WHEN** 舊保存 Review 的未採用候選沒有 assignment 或高程，之後 Resume
- **THEN** SHALL 維持缺值，不補 0／100 mm、不自動建立分區

#### Scenario: 不覆寫其他 owner 且初始化失敗不發布
- **WHEN** 候選與另一既有 owner 的設定相關，或初始化中途失敗
- **THEN** SHALL 不覆寫該 owner；失敗時 SHALL 不發布任何候選設定，live Review 保持原狀
