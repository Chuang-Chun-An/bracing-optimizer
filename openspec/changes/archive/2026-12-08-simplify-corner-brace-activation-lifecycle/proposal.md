# 收斂角撐辨識的舊接線與狀態轉換

## 閱讀導航

- **P0 現在必讀 1**：本頁「快速摘要」「現況與目標」，先了解本次只整理哪一層。
- **P0 現在必讀 2**：本頁「不變事項」「In Scope／Out of Scope」，確認不改工程答案。
- **P0 現在必讀 3**：本頁「待確認事項與停止條件」，了解實作前的既存測試矛盾。
- **P1 實作前閱讀**：[design D1–D5](design.md)、[tasks Stages A–D](tasks.md)；對照[模板 T3–T6／T8](../../../specs/dxf-corner-brace-block-body-template/spec.md)及[scope R5／R6](../../../specs/dxf-corner-brace-normalization-scope-proof/spec.md)。
- **P2 需要時再讀／可先跳過**：未變更的[25 mm 與量測核心](../../../specs/dxf-corner-brace-canonical-finite-support-core/spec.md)、[分組 G1–G5](../../../specs/dxf-corner-brace-body-group-selection/spec.md)、端板 polygon 算法及 Solver；本案不重開其工程決策。

## 快速摘要

- 角撐控制層仍留有無呼叫者的提前計算入口；同一筆 root 狀態又由多處手工切換，增加維護負擔。
- 本次只退役舊入口、移除只寫不讀的欄位、集中既有狀態轉換，並修正過期的「尚未正式接線」註解。
- 不改任何辨識規則、數值、分流資格、計算順序或保存格式；整理前後完整輸出須一致。
- 本案是純重構，宣告 `skip_specs: true`，不新增或修改產品 Requirements；現行 main specs 直接作驗收依據。
- 不主張加速，不處理另一個對話中的雙圍令簽章成本，也不把其他審查發現全部包進本案。

## 現況與目標

「root」是原有的一組來源與權限範圍；「activation」是圍令／支撐就緒後，正式啟動角撐後段的控制流程。

| 項目 | 現況 | 目標 |
|---|---|---|
| 辨識入口 | 正式走延後 activation，仍保留無 caller 的即時 admission／Ownership 分支 | 保留現行正式入口，移除已失去用途的舊接線 |
| root 狀態 | pending、完整路徑、模板、fallback 等狀態在多處以 `replace()` 手工組合 | 少量具名轉換集中欄位更新，沿用原實際型別與狀態名稱 |
| 私有資料 | `legacy_bodies` 只寫不讀，來源已在 deferred bundle | 移除重複欄位，保留真正 consumer 所需證據 |
| 註解 | 部分仍描述早期未接線階段 | 清楚描述現在的正式分流、觀察與結果處理責任 |
| 使用者／工程結果 | 現行模板、完整路徑與人工保護並存 | 完全相同；不以模板歷史容差接受本次新差異 |

## 主要流程

1. Apply 前固定目前來源與輸出，核對舊入口確實無 consumer，記錄既存失敗。
2. 移除舊接線與死欄位，立即重跑最接近的 route／admission 回歸。
3. 集中既有狀態轉換，保留註冊次序、原子採用、fallback／abort 及 operation 清理。
4. 修正註解，核對正式語料的完整輸出、逐 root 路徑與呼叫次數，再完成驗證。

## 不變事項

- legacy／canonical、完整辨識／舊 body-only 模板／T8 完整集合仍各有原本資格。新集合 miss 不關閉既有模板；T8 適用後當地失敗不重找，舊 body-only 的單次回退政策保持。
- scope／authority／elevation／fingerprint、每 root 投影與獨立 audit、live freshness、逐 Body witness、人工／pending／excluded／Resume 與 abort 原子性全部保持。
- 25 mm windows、width／midline、visible-length、G2 排名、Terminal cuts、Ownership winner、relationships／contact 及全部原始 provenance 不改。
- 相對本次整理前，formal、Body／admission／disposition、diagnostics 全文／owner／handles／ordering、World／Review及保存結果須一致；既有 0.5／12 mm 模板預算不能容許本次偏移。
- 不改 DXF、golden、saved corpus、核准 reference、Solver、main specs 或其他 active change；不靠改 policy guard、輸出排序或刪私有欄位掩蓋差異。

## Why

近期 read-only 審查已找到無 caller 的舊接線及散落的狀態轉換，繼續新增功能會使控制層更難理解。先收斂這一小塊，可降低後續修改漏清狀態或誤走舊路的風險，同時保留既有工程安全契約。

## What Changes

- 退役 `_CornerBraceRecognitionOperation.candidates()` 的私有 `_roles` 提前計算分支及 `shadow_admissions()`；保留 protected legacy deferred 與晚期 activation。
- 移除無 reader 的 `_CornerBraceRootRoute.legacy_bodies`，不連帶清除其他仍用於診斷或測試觀測的欄位。
- 在現有 activation 模組內集中少量狀態轉換入口；不新增通用 state-machine 框架、不改 exact route type、不搬 registry 責任。
- 修正 activation、scope、diagnostics 及必要 recognition 接線附近的過期註解；不修改診斷文字或診斷 producer 行為。

### In Scope

限上述 activation 控制層整理、直接相關註解與必要回歸。實作細節見 design D1–D3；驗收以現行產品契約及本次固定基線為準。

### Out of Scope

registry／audit 責任搬移、模板對 Importer 的反向依賴、relationship 結果重用、政策數值推導集中、Body DTO／serializer 改造、一般分組缺口與18B0端板假設分類、擴大模板命中、雙圍令效能、其他構件或 GUI 重構。上述發現不自動成為本次待辦。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

無 spec-level behavior 變更。`dxf-corner-brace-block-body-template`、`dxf-corner-brace-normalization-scope-proof`、`dxf-corner-brace-body-group-selection` 等現行 Requirements 繼續適用；不建立 delta specs，不為純重構新增重複產品規則。

## Impact

主要影響 `dxf_import/corner_brace_activation.py`；註解可能涉及 `corner_brace_scope.py`、`corner_brace_diagnostics.py`、`recognition.py`。公開 Importer／Workflow API、模型與保存格式、既有依賴方向及 Domain／Solver／Workflow truth 不變。僅刪無 caller 的私有接線，不將相容轉接包裝成新功能。

提案時尚未實作或執行本案測試；Apply實際狀態與證據見[verification報告](verification-report.md)。Y05現行76支 formal、264筆 Body，以及58個省略重型後段／18個完整後段，是接線審查的既有基準，Apply時須重新核對，不能據此預填通過。67個 `template_mode=template` 含舊 body-only，不能誤當67個 T8。

## 待確認事項與停止條件

目前無待決工程政策。已確認的具體前置核對是 `tests/test_corner_brace_elevation_restore.py` 的 restoration 測試仍期待 `legacy-admission`，而該標籤的現存 producer 位於無 caller 的舊分支；Apply前先重現並分類，不能直接刪除／降低斷言或補造該標籤。僅在證明內部觀測已過期時，允許保留同等工程／權限與實際admission證據的最小測試遷移；此直接相關測試未解決前，不可宣告本案verification完成。

若發現現行 consumer 仍需舊入口、需改 route 實際型別／註冊次序、需改工程規則／基準才可通過，或整理使任何正式輸出、權限、fallback／abort 語意改變，停止受影響步驟並回報具體差異；不自行擴張本案。輔助函式名稱與數量是受上述邊界約束的實作選擇。
