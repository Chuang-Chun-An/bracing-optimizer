# Spec Delta

## 閱讀導航

- **P0／現在必讀**：pending 的 projection category、優先序與 blocking 行為。
- **P1／實作前閱讀**：[design.md](../../design.md) D1、D4 與 pending capability delta。
- **P2／需要時再讀**：既有 info／warning／error producer；本 delta 不修改其底層 severity。

## ADDED Requirements

### Requirement: Pending 必須由 typed assessment 投影，不得擴充底層 severity

DXF Review SHALL 根據 typed assessment 在 Review projection 中顯示灰紫色 `elevation_connection_pending` category。系統 MUST NOT 以新增 `ValidationMessage.severity`、中文訊息比對或顏色反推工程狀態的方式實作 pending。

Canonical completion blocker SHALL 保持有效，因此 pending member 仍不得完成匯入。

#### Scenario: 只有高程待調整

- **WHEN** typed assessment 的 cross-elevation probe 為唯一完整合法關係
- **AND** member 沒有其他 error 或 critical
- **THEN** Review SHALL 顯示灰紫色 pending
- **AND** completion gate SHALL 維持 blocking

#### Scenario: Pending assessment 不改問題計數

- **WHEN** canonical validation 仍含目前正式連接的 blocking error
- **AND** Review projection 將其呈現為 pending
- **THEN** 既有問題計數、confirmation、排序與 completion contract SHALL 保持不變

### Requirement: Error 與 critical 必須優先於 pending

Review presentation 的顯示優先序 SHALL 為 `critical > error > pending > warning > info > success`。任何非高程原因的 error 或 critical MUST 覆蓋 pending。

#### Scenario: Member 同時具有高程候選與 Waler 歧義

- **WHEN** member 的 probe 看似有另一高程候選
- **AND** 同時存在 Waler ambiguity error
- **THEN** Review SHALL 顯示 error
- **AND** MUST NOT 顯示 pending

#### Scenario: Member 只有缺端 error

- **WHEN** member 在所有既有高程都沒有完整兩端關係
- **THEN** Review SHALL 顯示 error
- **AND** MUST NOT 顯示 pending

### Requirement: 既有 info、warning、error 與 critical 顯示不得改變

本變更 SHALL 保留既有 `info` 藍色、warning 黃色、error 紅色與 critical 顯示行為，並維持既有 focus overlay 與 disabled／excluded 樣式優先規則。

#### Scenario: 雙圍令 info

- **WHEN** Waler 具有 `DOUBLE_WALER_RECOGNIZED` info
- **AND** 沒有較高優先級的狀態
- **THEN** Review SHALL 繼續顯示既有藍色 info
- **AND** MUST NOT 改成 pending

#### Scenario: Brace axis extension info

- **WHEN** Brace 具有 `BRACE_AXIS_EXTENDED_TO_WALER` info 且正式連接成立
- **THEN** Review SHALL 維持既有 info 顯示
- **AND** MUST NOT 因本變更改變其 severity
