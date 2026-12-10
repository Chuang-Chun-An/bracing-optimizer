# Proposal

## 閱讀導航

- **P0 現在必讀 1**：「快速摘要」「現況與目標」，先看為什麼保存後不該換算法。
- **P0 現在必讀 2**：「主要流程」「不變事項」，確認辨識、人工決策及正式連接分開。
- **P0 現在必讀 3**：「範圍」「驗收與停止條件」，確認採用 B：正式舊辨識器也要退役。
- **P1 實作前閱讀**：[design D1–D6](design.md)、[tasks A–F](tasks.md)；scope delta R4–R6、core delta R8／R10、visible delta R6 為主要契約。
- **P2 需要時再讀／可先跳過**：模板 delta、分組 delta 及 design 的來源遷移表；未修改的 Solver、材料與歷史效能細節可先跳過。

## 快速摘要

- 同一圖面、相同有效設定與相同人工決策，不因首次辨識、保存恢復或來源還原而換角撐辨識規則。
- 本案包含使用者選定的 **B：退役正式角撐舊辨識器**，不只拿掉普通高程觸發的分流。直接 Importer、複合散線及其他原 fallback 來源都須有明確遷移結果。
- 用同一套有限支持核心辨識本體、Terminal／Ownership；人工選擇與排除由既有 Workflow 保護，幾何算得出來不代表可以覆蓋人工決策或形成正式連接。
- 不改工程數值、不猜配舊資料、不靠複製確認或改 golden 通過。先完成來源支援及相容性 gates，最後才拔除舊正式入口。
- 這是 Y05 效能案的正確性前置案；不合併雙圍令指紋優化、不承諾辨識降到幾秒。

## 現況與目標

「統一核心」指所有正式角撐入口共用本體、有限端部、歸屬及關係判定規則；不同 DXF 格式可有來源轉接器，但不能各自藏一套舊算法。「採用保護」指不得覆蓋既有人工本體／修補／排除及未解決決策，不是禁止讀取目前幾何。

| 面向 | 現況 | 目標 |
|---|---|---|
| 保存／恢復 | 普通高程、確認、保存的自動構件也會使 root protected → legacy | 保存事實不決定算法；人工保護另外驗證 |
| 實際 Y1A | 無人工修補、無確認時，首次 26 個來源 canonical，恢復 26 個來源 legacy；兩者各 52 支／52 連接 | 同樣輸入經同一核心，逐支工程證據及設定一致 |
| 端部證據 | 已追到同一來源代表本體：有限雙 rail 接觸與 50 mm 鄰近候選被放進同一欄位 | 全入口使用有限接觸的相同語意，鄰近候選不得冒充實際 cut |
| 舊路徑 | protected、直接 Importer、composite 或 metadata 不足均可能回舊算法 | 每類來源補齊轉接／證據；真正錯誤明確未解，不以舊算法救援 |
| 模板 | 資格含 auto-only；保存後可能換成完整計算 | 模板是統一核心的可驗證最佳化，不因保存狀態改幾何答案 |

## 主要流程

1. 從目前 DXF 建立可追溯有限來源；保留原 root、constituents、來源權限與真實缺項。
2. 同一核心建立本體及所需有限端部證據；來源格式轉接不另做本體選擇或近端板算法。
3. 使用目前高程及 Waler／Strut 計算關係；既有人工決策只能經唯一、當次有效的重播保留，不由 automatic 改選。
4. 檢查完整工程狀態與確認，成功後沿原交易發布。來源、幾何、權限不足分別保留證據並阻擋受影響採用；非預期錯誤丟棄 staged 結果。

## 不變事項

- 原始來源、binary64 bits、leaf／transform／coverage、各 root 與實際 authority 邊界保留；不創造共同高程或 joined owner、不跨無證明邊界合併。
- 保留目前所有數值與等號規則，包括 width `(250,600] mm`、方向／25 mm windows、正 gap 不填補、既有 visible-length、slenderness、600 mm extension 與同高程正式連接。
- 保留人工 record／reference／adopted geometry、分區、型式、高程值與 status；無唯一對應保留原資料、requires-review，不按 CB 編號或最近幾何猜配。
- 保留完整確認 gate。真實工程事實變動仍撤銷確認；不能刪掉 Terminal／Ownership 或 provenance 簽章欄位換取通過。
- 0／100 mm 初始政策、info 藍色、pending／warning／error／critical、雙圍令工程政策、Solver、材料與正式保存 schema 不改。

## Why

目前保存資料的保護判斷會改變辨識算法，同一圖面在生命週期中可能得到不同本體及端部證據，阻斷正確恢復。只補身分對應或端板欄位不能消除雙軌根因，因此以獨立前置案統一正式辨識並退役舊路徑。

## What Changes

### 範圍（In Scope）

- **行為變更**：全面移除正式 runtime 的 canonical／legacy 選擇及舊算法救援；遷移普通來源、人工保護、pending／excluded、直接 Importer、散線／composite、nested／style／transform 等已存在來源類別。
- 分開可計算的來源／幾何證據、人工採用權限與正式關係資格；共用既有 root／operation owner，不建立全系統狀態框架。
- 消除 `protected`、confirmation、保存紀錄等易變狀態對幾何路徑及 physical identity 的影響；真實不同來源／權限對象仍須隔離。
- 接通既有 repair、elevation bindings、設定查詢、確認、候選點／catalogue 及 runtime cache guard，避免旁路復活舊判斷。
- 對模板資格與輸出做生命週期一致性驗證，保留已核准的來源完整性／獨立性及省略保護；不得直接關閉模板掩蓋問題。
- 更新與舊 runtime 強制分流衝突的五份 capability delta；舊檔 reader 可保留，但不得再執行舊幾何辨識。

### 不在範圍（Out of Scope）

- 不另做雙圍令初始化兩區、side evidence 或 full-World 指紋減重；由 `stabilize-dxf-initialization-before-waler-validation` 接續。
- 不擴充既有 DXF 展開器從未支援的所有 CAD 格式；但**既有舊路徑正在支援的輸入不得漏掉**，不能用 unsupported 名義繞過遷移。
- 不改工程限制、一般分組完整性政策、Ownership resolver、Solver、材料、Project／Review schema；不做全系統增量重算或通用 cache。
- 不修改 DXF、golden、saved corpus、其他 active／已封存 change；不自動 sync／archive。

## Capabilities

### New Capabilities

無；沿用既有角撐能力，避免建立另一套平行規格。

### Modified Capabilities

- `dxf-corner-brace-normalization-scope-proof`：來源幾何證明與採用權限分開；以統一核心的具名結果取代整 root 舊算法 fallback。
- `dxf-corner-brace-canonical-finite-support-core`：全正式入口共用核心，補來源支援、退役、生命週期與工程投影驗收契約。
- `dxf-corner-brace-visible-finite-support`：穩定身分、唯一重播及診斷跨生命週期一致，不保留 legacy branch 特例。
- `dxf-corner-brace-body-group-selection`：可信單位證明不再以 auto-only／legacy route 為資格，原排名與真正歧義規則不變。
- `dxf-corner-brace-block-body-template`：幾何重用與採用保護分離，模板／完整核心不得因保存狀態造成輸出漂移。

## Impact

主要接點為 `importer.py`、`review_workflow.py`、`corner_brace_scope.py`、visible／tolerant support、`corner_brace_activation.py`、`recognition.py`、來源 audit／provenance、body selection／templates、repair／elevation／confirmation consumers 與最近測試。沿用 DXF 模組依賴方向；**明確修改目前 Architecture／Workflow 中 protected 必須 legacy 的局部政策**，不重設整體分層。實作通過後才更新 Architecture／Workflow／Domain 對應描述。

本案以現有 Y05 案 A0／A0b 實際工作樹為基線，不撤回或重做已完成的來源單位／設定 consumer 修復。兩案不重複實作；本案完成後 Y05 案重新核對前置阻擋並建立同版本效能基線，不能混用舊兩次前測。其他 active change 本輪不改。

## 驗收與停止條件

- 先固定現版全來源／入口清單及完整工程輸出；來源支援覆蓋、人工／設定保存、生命週期一致性全部通過後，才切換並移除舊正式入口。分階段實作不等於允許以 A 範圍結案。
- Y1A 52 支逐支核對，不只看數量；同輸入 cached／disk Resume 的設定、Terminal、Ownership、候選點、catalogue、確認與完成 gate 須一致。CD52C 40.457 mm gap 是必測反例；不預設它解釋所有確認失效。
- 現版 Y05 兩層、Y29 第一層、Y1A 及六組 composite 歷史索引均須回到當次來源驗證；歷史筆數不能當現況 proof。真正工程／來源錯誤不得被消除，也不能把原可合法辨識者全改 unsupported 當成功。
- 原 legacy 與統一規則的候選／端部差異須逐筆解釋；合法結果不可默默消失。需新增工程政策、改 schema 或既有資料不足時停止相應 gate，不能保留暗門、猜 proof 或降低測試。
- 本輪只建立待 review 的 Planning artifacts，所有 implementation tasks 未勾選。B 範圍已由使用者確認；其餘未證明項為具體技術 gates，不宣稱已安全 Apply、已完成退役或已改善 Y05 秒數。
