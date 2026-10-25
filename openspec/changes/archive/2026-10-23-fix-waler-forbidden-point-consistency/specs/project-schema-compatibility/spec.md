# 全域圍令來源數值往返 Delta

## 閱讀導航

- **P0 現在必讀（1 項）**：「全域來源禁接點有限數值須完整往返」。
- **P1 實作前閱讀**：[design D5](../../design.md)；主 spec「全域來源 version 1 須完整往返與驗證」。
- **P2 需要時再讀**：主 spec 的 schema-version、來源副本一致性與 Open 失敗保留條件；可先跳過 Support shared／高程來源的完整規格。

## ADDED Requirements

### Requirement: 全域來源禁接點有限數值須完整往返

schema 4 Project 的 version 1 `lifecycle.global_selection_provenance.input_signature.waler_facts` 中，`forbidden_points` SHALL 接受有限整數或浮點數，包含非整數值；Save／Open SHALL 保留原數值、順序與同 selection 副本一致性，不因數值型別表示拒絕，不截斷、round、clamp 或丟棄位置。此接受範圍 MUST NOT 放寬 total_length、purchasable_lengths、schema/version、高程或其他明確整數欄位。MUST NOT 新增 schema migration、來源升版、Solver 呼叫或歷史 verdict 重驗；缺省 provenance 仍缺省。

#### Scenario: 浮點禁接點來源可保存重開
- **WHEN** 現行結構合法的成果來源包含 `[3500.0, 4000, 4500.25]`，並經 Save／Open
- **THEN** 相同數值、順序、selection_id、來源副本、布局、保存 verdict 與 applicability SHALL 完整保留
- **AND** 系統 MUST NOT 呼叫 Solver／evaluator 或自行補造新 selection

#### Scenario: 舊整數來源與無來源成果
- **WHEN** 合法舊成果來源僅含整數，或根本沒有 provenance
- **THEN** 系統 SHALL 沿既有保存／載入政策處理，不為了本次修復補寫來源或重判合法性

#### Scenario: 非法禁接點或其他型別矛盾
- **WHEN** 待載入來源含 bool、字串、null、NaN、正負無限值，或把其他整數欄位改成不合契約的浮點數，或來源副本矛盾
- **THEN** 系統 SHALL 拒絕整筆 Open，保留目前 Project、成果、cache、path 與 dirty，不丟棄單筆後繼續載入
