# Spec Delta

## 閱讀導航

- **P0 現在必讀**：R7 的 active 集合與完整來源規則；搭配[新分組規格](../dxf-corner-brace-body-group-selection/spec.md) G1–G4。
- **P1 實作前閱讀**：[設計](../../design.md) D1–D4；以下各 Requirement 為包含原有 scenarios 的完整修訂。
- **P2 需要時再讀**：主規格未修改的幾何／效能條文可先跳過；legacy 的原資格與阻擋不變。

## MODIFIED Requirements

### Requirement: R7 Ownership與body衝突須使用一致有限支持而不改政策

核心 SHALL向既有完整來源圖、anchoring、全部body支持、競爭反證及component分解提供一致的有限sources、selected IDs與trace mapping。相同carrier上兩個不相交有限區間 MUST NOT僅因carrier ID相同而互斥；真正共用非零有限支持／角色 SHALL仍保留原反證，不因計算切段而消失。

核心 MUST保留全部原visible supports、可形成的合法contours、真正板外continuation、完整polygon包含、兩rail同端錨定、多host競爭與唯一無循環分解政策。不得補邊、裁carrier捏造plate、以端板評分先選宿主、刪cycle／polygon／原候選ledger、改memo／LRU或將relationship成功當ownership依據。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 範圍，系統 SHALL 在前段 admission 後採每單位完整度唯一 proposed winner，取代原 body-set 數量目標；同原 root 全部 active winners SHALL 在完整來源上共同接受 Ownership，再重驗關係並決定正式發布。落選解釋不再獨立競爭，但原有限支持、geometry、admission 與處置證據 MUST 完整保留。跨單位真 shared-support／terminal／ownership 及 G2 同分 MUST 維持未解；不得把落選稱作已證明端板。缺少 G1／G2 證明的範圍 SHALL 保持原路徑、既有 body-set 目標及原結果：原流程已未解者維持未解，原可成立者 MUST NOT 僅因缺少新證明而新增 blocker。

#### Scenario: 同carrier的分離選段
- **WHEN** 兩bodies使用同一carrier上互不相交的有限區間
- **THEN** MUST NOT只因carrier或support ID相同建立假衝突，原有限／角色規則仍須完整評估

#### Scenario: 不同computed edges仍共用有限支持
- **WHEN** 兩bodies用不同computed IDs解釋同一非零finite interval
- **THEN** SHALL仍保留真shared-support衝突及競爭反證，不因ID不同而宣稱獨立

#### Scenario: 全部支持與continuation查核
- **WHEN** selected pair在plate內，但同rail continuation或相關獨立body支持在plate外
- **THEN** SHALL保留該body及反證；若來源ID無法追回實際finite support，核心 MUST回報不完整證明，不能當作零支持或ownership成功

#### Scenario: 多host或無唯一分解
- **WHEN** 一個component有非等價端板／host、循環或無唯一完整分解
- **THEN** SHALL保留全部相關 active 競爭body、原候選 evidence 與unresolved，不使用票數、順序、最小polygon或關聯分數挑winner

