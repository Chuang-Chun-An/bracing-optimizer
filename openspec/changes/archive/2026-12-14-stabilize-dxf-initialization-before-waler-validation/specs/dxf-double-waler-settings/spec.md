# Spec Delta

## 閱讀導航

- **P0 現在必讀**：「首次初始化須以齊備設定評估雙圍令權限」「可靠判側不得與正式關係或零關係證明混用」「證據重用須保留完整依賴及交易目前性」。
- **P1 實作前閱讀**：正常 Y05、W7-only blocker 與過期證據情境；[design D2–D6](../../design.md)、[tasks B–E](../../tasks.md)。
- **P2 需要時再讀／可先跳過**：主規格人工新增 UI 與 wire 細節；既有完整原同源 proof、直接／伙伴阻擋與衍生權限規則不變。
- **分類**：初始化時序與證據適用性為流程／資料契約；判側與正式關係的工程邊界保持，不新增或放寬 Engineering Hard Constraint。

## ADDED Requirements

### Requirement: 首次初始化須以齊備設定評估雙圍令權限

全新 v2 Review 已具可靠構件及明確初始高程時，系統 SHALL 先完成本次普通分區與獨立高程設定，再以目前設定檢核雙圍令的關係與衍生工程線權限。MUST NOT 因初始化自身尚未完成普通設定而製造缺高程、撤回原組工程線，再以補回相同已知資料為由反覆完整檢核。

本條 MUST NOT 取消完整來源、兩 child subjects、原 own face／axis、同高程、configured pair、排除狀態、政策／容差、直接／伙伴 blocker、目前來源／設定／revision／operation 及 prepared-result freshness 的既有檢核。真正資料變更 SHALL 重新評估；沒有人工 settings MUST NOT 單獨成為省略 blocked auto pair 安全流程的理由，也不得只依舊 digest、顯示 ID 或空引用判定安全。

普通設定及該次權限投影 SHALL 在私有候選成功後一次發布。任何來源／設定過期、準備失敗或取消 SHALL 保留原 live settings、幾何、關係、權限、確認與 Current Project；不得留下半套 grant 或跨 operation proof。

#### Scenario: 正常 Y05 不經過人為撤權再恢復
- **WHEN** 新 Y05 的可靠初始資料及 0 mm 普通設定足以使 W7／W8 原組 proof 與當前關係成立
- **THEN** SHALL 從齊備設定評估並保留 W7 的自有工程線、W8 的原組衍生工程線，以及 76 支角撐與正式連接
- **AND** 不因尚未建立普通設定，或把成功本體尚待完成的處置誤作最終 blocker，而先撤權再補值／恢復；其他全案錯誤與確認 gate 保持

#### Scenario: W7 真實 blocker 不被初始值掩蓋
- **WHEN** 設定齊備，但 W7 有目前有效的直接角撐 blocker，W8 已由完整 subject-level proof 排除自身正式及 pending 關係
- **THEN** SHALL 保留原 pair 身分與 W8 原組工程線，W7 顯示直接問題、W8 顯示伙伴阻擋，整組不可完成／共同計算
- **AND** 候選包含 W8 或無法排除其關係時 SHALL 保留未解並依原規則失敗關閉，不因初始同區放行

#### Scenario: 設定或幾何真的改變必須重新檢核
- **WHEN** 首次準備後來源、幾何、完整證據的任一必要欄位、設定、高程、scope、authority、blocker 或 operation context 改變，包括可表示的 1 ULP 幾何變化
- **THEN** SHALL 撤銷過期 proof 並依目前資料重新檢核或拒絕發布，不能為減少次數沿用舊結果

#### Scenario: 取消與晚期失敗保持原狀
- **WHEN** 新設定已在候選中建立，但關係／權限準備或最後目前性檢核失敗、取消
- **THEN** SHALL 保留原 live Review 及 Project，不留下新分區或部分授權，重試不復用上次 operation token

### Requirement: 可靠判側不得與正式關係或零關係證明混用

系統 SHALL 允許目前可靠來源、原 assembly／兩 child 幾何及有限 Strut／Brace 本體提供接觸方向／child 側別，不要求使用者先完成分區調整或全部 CornerBrace 正式連接。本案 SHALL 沿用既有判側規則，不新增缺高程時的判側放寬；缺高程 MUST NOT 建立 From／To 或其他正式關係。新來源初始化的高程由普通設定在第一次 pair 評估前提供；缺高程判側政策另案檢討。尚未完成的候選處置 MUST NOT 單獨否定已可靠的側別事實；真正來源或幾何矛盾 SHALL 重新評估並保留診斷，不任選側別。

早期判側 MUST NOT 等同「另一支已證明無任何正式或 pending 關係」，亦不得授予正式衍生工程線權限。MUST NOT 僅憑側別建立 From／To、CornerBrace attachment、Candidate Point adoption、forbidden point、Project row 或 Solver input。正式連接及 grant SHALL 沿用主規格完整目前來源、原組、relationship scope、同高程及其他既有硬條件；跨來源／改配不得借用原組側別授權。

正式關係評估 SHALL 使用目前有效的本體處置及完整關係證據；成功 winner 對應的非阻擋 loser 保留為調查紀錄，不復活為 blocker。真正未解 Body、unknown target、root-only 或候選可能涉入伙伴時 SHALL 保留原阻擋及 fail-closed 語意，不得因正式引用尚空或早期側別指向另一支就排除。

#### Scenario: 先有接觸側而角撐尚未完成
- **WHEN** 原雙圍令來源及兩 child 幾何可靠，有限 Strut／Brace 證據唯一指向 W7，而角撐正式關係尚未完成
- **THEN** SHALL 保留已證明的 W7 側別，不必等分區或全部角撐定案才辨認
- **AND** MUST NOT 因此宣稱 W8 零關係、建立正式連接或 grant，尚未成立的完成／共同計算資格不得放行

#### Scenario: 伙伴可能涉入仍保留問題
- **WHEN** 角撐的有效未解候選包含 W8，或只有共同 root／未知 target 而無法排除 W8
- **THEN** SHALL 保留真正關係阻擋，不以 Strut／Brace 指向 W7 為由移除 W8 的必要檢核或授權

#### Scenario: 成功本體的處置不製造撤權往返
- **WHEN** 正常 Y05 的可靠本體已成立，其候選依現行政策最終為成功 winner／非阻擋 loser，且無真正相關 blocker
- **THEN** SHALL 使用該有效處置完成正式關係評估，不把處置尚未完成誤當成最終錯誤，先撤回 W8／W9 原組線再以相同事實恢復
- **AND** SHALL 保留原本體、調查紀錄與正式關係，不以預設成功或略過未解證據達成

#### Scenario: 真正側別矛盾不能沿用
- **WHEN** 當前來源、有限幾何或適用證據改變，使原側別不再可靠或出現矛盾
- **THEN** SHALL 重新判定／報錯，不保存舊側別當 authority；正式關係仍完整重驗

### Requirement: 證據重用須保留完整依賴及交易目前性

本案 MUST NOT 減少或替換既有內部 signature／require_current 檢查；同一私有 operation 內的證據重用移至後續 change。後續若實作重用，系統 SHALL 僅對已證明隔離、固定且完整涵蓋實際依賴的證據重用檢查結果。完整 live baseline 與 prepared-result integrity／freshness SHALL 保持；重用 MUST NOT 降低對目前來源、設定、高程、scope、authority、blocker、政策／容差及待採用結果變更的偵測能力。

原組證據 SHALL 完整綁定真實 assembly、parent／usage、兩 child subjects、原 own axes／faces 及目前相關 terminal／side／relationship 證據。正式關係 scope SHALL 包含全部必要有效候選及未知／root-only／可能伙伴證據，不得只以既有引用、顯示 ID 或距離縮小。來源、本體、provenance 等資料是否必要 SHALL 依實際工程依賴判定，不因體積大而刪除。

必要輸入變動或不能證明固定時 SHALL 重新驗證／重建證據或拒絕採用。MUST NOT 以 top-level frozen、shallow copy、相同 token／ID／revision／物件 identity 或舊 digest 代替內容目前性；MUST NOT 跨 operation、Pause／Resume、abort／retry 或保存檔重用 proof。來源過期、取消或任何晚期失敗 SHALL 保持完整 live 狀態與 Current Project 不變。

#### Scenario: 本案保留既有完整檢查
- **WHEN** 同一 private operation 內多個內部步驟需要相同證據
- **THEN** 本案 SHALL 保留既有各步驟的完整檢查，不以共用內容、token、ID 或舊 digest 取代
- **AND** SHALL 仍驗證所屬 operation、適用依賴及發布前完整目前性，不建立可保存的 grant cache

#### Scenario: 無 revision 變動的內容修改仍被攔截
- **WHEN** 來源或 nested mutable evidence／settings 在準備後改變，即使 revision／token／ID 相同，或幾何僅改變可表示的 1 ULP
- **THEN** SHALL 使相關證據失效並重新檢核或拒絕發布，不得採用過期線、連接或權限

#### Scenario: 設定及範圍改變不能命中舊證據
- **WHEN** configured pair、排除意圖、人工修補、高程、政策／容差、authority、直接／伙伴 blocker 或 unknown-target scope 改變
- **THEN** SHALL 依目前完整依賴重新評估，不能只因兩個 Waler ID 未變沿用舊結果

#### Scenario: prepared result 與晚期失敗仍受保護
- **WHEN** prepared result 任一必要內容在檢核後改變，或提交前 live baseline 過期、取消或發生錯誤
- **THEN** SHALL 拒絕過期採用並保持 live 幾何、設定、關係、權限、確認、revision、owner/cache 及 Current Project，不留下半套結果
- **AND** 重試 SHALL 使用新 operation，不能復用舊 proof
