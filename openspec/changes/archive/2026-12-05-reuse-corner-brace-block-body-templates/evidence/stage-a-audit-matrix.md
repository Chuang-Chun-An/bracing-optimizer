# Stage A：結構檢核與 live 授權分工

## 閱讀導航

- **P0 現在必讀**：下表「責任分界」與「接線前 gate」。目前是隔離驗證設計，不代表 production 已接線。
- **P1 實作前閱讀**：[T3/T4](../specs/dxf-corner-brace-block-body-template/spec.md)、[D3/D4](../design.md)及 `tmp/block_body_templates/audit_probe.py`。
- **P2 需要時再讀**：`tmp/block_body_templates/before/` 的完整 World、Review、原始 root ledger 與 replay inputs；大型紀錄不放 production。

## 責任分界

| 事實 | 第一次獨立 structural audit | 每次 live consumer | 每 Body／當次 computation |
|---|---|---|---|
| Actual Importer source rows、leaf/path、原 binary64、原序位與樣式 | 與原 group 逐項核對，不信 producer 摘要 | 相同實際 immutable 引用；原始依賴漂移則拒絕 | 使用當前 root 的索引 |
| Raw→exact support 完整 membership | 每 raw 恰一個 exact owner；不遺失、不跨 supporting line | 不再建立完整 projection | selected source IDs 仍查實際來源 |
| Exact finite union | atoms 覆蓋、全部原 endpoints、原 overlap／duplicate relations；同線相鄰區間不得非 maximal；任意正 gap 仍分開 | 只重用已檢核結構事實 | carrier／finite piece 邊界及 coverage 逐項檢查 |
| Direct tolerant aliases | 原 exact 長度／geometry rank、最早合格 retained representative、所有合格 alternatives 及原始測值；逐 member 直接對最終代表 | 相同政策與 predicate 依賴 | 每個 witness 仍局限原有限區間 |
| Style absorption | 所有 groups、common styles、每 raw projection 皆完整 | 當前 scope／authority／elevation／activity 不能省略 | 不按 linetype 放行 |
| Operation／fingerprint | 只綁定實際當次 owner 與來源 | 每次驗 active token、fingerprint、root、context、依賴；foreign／closed 不授權 | Body registration 必須屬目前 root |
| Body、cuts、Terminal | 不在 root support audit 中預先授權 | 不能用 audit 取代 Body 檢查 | selected IDs、actual carrier、registered cut、finite trace、目前 graph 必須驗 |
| Waler／Strut／Ownership | 不可跨實例共用結論 | 讀目前 active members 及 scope | admission、當地完整來源圖、Ownership 及最終關係照原規則 |

`audit_probe.py` 使用 supplied certificate 的有限條件逐項覆核，不呼叫 `_project_tolerant_supports` 或 `_union_supports`。隔離正例以將 producer patch 成拋錯的方式，證明 audit 沒有暗中重跑 producer；這不是產品中 mock GUI 或放寬權限。實際 owner grant 的生命週期仍由 Stage B 的 root-local holder 實作與測試。

## 必須保留的負例

- 原 raw 端點改 1 ULP、raw membership 遺失、atom 缺 contributor、endpoint coverage／relations 不完整。
- Representative ordering、direct alias alternatives 或 raw projection 被偽造。
- 未知 authority、不同 context／root、外來 operation、已關閉 owner、依賴被替換。
- 有效 root audit 加上錯誤 selected IDs、piece、carrier 或未註冊 cut，不能通過 Body 檢查。
- 同一定義局部端點 `50` 與 `nextafter(50,+inf)`：平移 `100000` 後第一支可恰接，零平移第二支仍有正 gap；第二支必須使用自己的兩段支持。

## 接線前 gate

Stage A 的 `audit-probe.json`、原 validator 負例紀錄與逐支模板來源／當地工程 ledger 均須落盤且核對。`audit_probe.py` 是供 Stage B 獨立檢核方案驗證的隔離原型；未知型別、mutable／foreign references、exceptions 與 close/abort 行為仍須在 Stage B 的正式 holder 測試，不能因這份矩陣完成便勾選 Stage B。

模板只省略完整本體搜尋。新 Body 不宣稱存在於尚未執行的舊完整 core ledger；需要獨立 template measurement registration。既有 B1/B2 完整路徑 oracle 繼續存在，不改 DXF、golden、saved corpus 或原核准 reference。
