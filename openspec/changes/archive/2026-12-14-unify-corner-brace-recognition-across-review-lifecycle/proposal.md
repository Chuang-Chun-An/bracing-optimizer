# Proposal

## 閱讀導航

- **P0 現在必讀 1**：「快速摘要」「現況與目標」，先看為什麼保存後不該換算法。
- **P0 現在必讀 2**：「現況與目標」「主要流程」「不變事項」，確認去重與整組辨識資格分開，人工採用與正式連接另驗。
- **P0 現在必讀 3**：「範圍」「驗收與停止條件」，確認採用 B：正式舊辨識器也要退役。
- **P1 實作前閱讀**：[design D1–D6，mixed-style 先讀 D2.1](design.md)、[tasks A–F，新增驗收為 C 3.1.1–3.1.3](tasks.md)；scope delta R2／R5、visible delta R1／R2、core delta R1／R2 定義去重邊界；人工／生命週期另讀 scope R4–R6、visible R6、core R8／R10。
- **P2 需要時再讀／可先跳過**：模板 delta、分組 delta 及 design 的來源遷移表；未修改的 Solver、材料與歷史效能細節可先跳過。

## 快速摘要

- 同一圖面、相同有效設定與相同人工決策，不因首次辨識、保存恢復或來源還原而換角撐辨識規則。
- 本案包含使用者選定的 **B：退役正式角撐舊辨識器**，不只拿掉普通高程觸發的分流。直接 Importer、複合散線及其他原 fallback 來源都須有明確遷移結果。
- 同一可靠來源組保留全部線段，重疊去重後一起分析候選；已解析實線／虛線混用或部分線不能去重，不再拒絕整組。用同一核心判斷本體及 Terminal／Ownership，人工採用與正式連接另驗。
- 不改工程數值、不猜配舊資料、不靠複製確認或改 golden 通過。先完成來源支援及相容性 gates，最後才拔除舊正式入口。
- 這是 Y05 效能案的正確性前置案；不合併雙圍令指紋優化、不承諾辨識降到幾秒。

## 現況與目標

「統一核心」指所有正式角撐入口共用本體、有限端部、歸屬及關係判定規則；不同 DXF 格式可有來源轉接器，但不能各自藏一套舊算法。「採用保護」指不得覆蓋既有人工本體／修補／排除及未解決決策，不是禁止讀取目前幾何。

「去重」只讓等價的有限幾何計算一次，原線段與來源對應仍完整保留；「一起分析候選」不代表所有線都會被選為本體，也不授權跨來源／人工權限分界合併。

| 面向 | 現況 | 目標 |
|---|---|---|
| 保存／恢復 | 普通高程、確認、保存的自動構件也會使 root protected → legacy | 保存事實不決定算法；人工保護另外驗證 |
| 實際 Y1A | 無人工修補、無確認時，首次 26 個來源 canonical，恢復 26 個來源 legacy；兩者各 52 支／52 連接 | 同樣輸入經同一核心，逐支工程證據及設定一致 |
| 端部證據 | 已追到同一來源代表本體：有限雙 rail 接觸與 50 mm 鄰近候選被放進同一欄位 | 全入口使用有限接觸的相同語意，鄰近候選不得冒充實際 cut |
| 舊路徑 | protected、直接 Importer、composite 或 metadata 不足均可能回舊算法 | 每類來源補齊轉接／證據；真正錯誤明確未解，不以舊算法救援 |
| 混合線型 | Y05 第一層私有新入口因整組 style／吸收資格，把原 65 支正式角撐擋成 0 支 | 同組來源完整參與候選；exact／已核准近似去重逐組驗證，不能去重的支持原樣保留，不要求全組成為同一線型 |
| 模板 | 資格含 auto-only；保存後可能換成完整計算 | 模板是統一核心的可驗證最佳化，不因保存狀態改幾何答案 |

## 主要流程

1. 從目前 DXF 建立可追溯有限來源；保留原 root、constituents、來源權限與真實缺項。
2. 在已證明的既有來源組內，依 exact／原嚴格近似規則去重；逐段保留 coverage 與原 style，不能去重的線不丟棄、不補 gap。
3. 同一核心用整理後的完整支持集合分析候選本體及所需有限端部證據；不先只取舊 selected 線，也不另做格式專屬算法。
4. 使用目前高程及 Waler／Strut 計算關係；既有人工決策只能經唯一、當次有效的重播保留，不由 automatic 改選。
5. 檢查完整工程狀態與確認，成功後沿原交易發布。來源、幾何、權限不足分別保留證據並阻擋受影響採用；非預期錯誤丟棄 staged 結果。

## 不變事項

- 原始來源、binary64 bits、leaf／transform／coverage、各 root 與實際 authority 邊界保留；既有散線組合的計算範圍須完整對回原來源，不創造共同高程或 joined owner、不跨無證明邊界合併。
- 已解析線型屬性完整保留，不靠名稱指定本體／輔助角色。LINE 的顯示 pattern 不重新切出幾何 gap；真正由多條線形成的正 gap 不填補。未知／矛盾 style、visibility 或來源證據不洗成安全。
- 保留目前所有數值與等號規則，包括 width `(250,600] mm`、方向／25 mm windows、正 gap 不填補、既有 visible-length、slenderness、600 mm extension 與同高程正式連接。
- 來源合併與工程連接分開：不同分區／owner 的構件，只要各自有效高程完全相等且全部原幾何條件成立，仍可連接；不要求共用 owner。
- 保留人工 record／reference／adopted geometry、分區、型式、高程值與 status；無唯一對應保留原資料、requires-review，不按 CB 編號或最近幾何猜配。
- 保留完整確認 gate。真實工程事實變動仍撤銷確認；不能刪掉 Terminal／Ownership 或 provenance 簽章欄位換取通過。
- 0／100 mm 初始數值、info 藍色、pending／warning／error／critical、雙圍令工程政策、Solver、材料與正式保存 schema 不改；初次設定對象另依下列已確認 Waler 候選範圍擴充。

## Why

目前保存資料的保護判斷會改變辨識算法，同一圖面在生命週期中可能得到不同本體及端部證據，阻斷正確恢復。只補身分對應或端板欄位不能消除雙軌根因，因此以獨立前置案統一正式辨識並退役舊路徑。

## What Changes

### 範圍（In Scope）

- **行為變更**：全面移除正式 runtime 的 canonical／legacy 選擇及舊算法救援；遷移普通來源、人工保護、pending／excluded、直接 Importer、散線／composite、nested／style／transform 等已存在來源類別。
- 分開可計算的來源／幾何證據、人工採用權限與正式關係資格；共用既有 root／operation owner，不建立全系統狀態框架。
- 分開可靠整組輸入與逐組支持去重資格；取消「整組共同 style／全部差異吸收」作為辨識入場條件，同步調整 producer、audit／trace consumers 的對應契約，不只是清除 rejection reason。
- 消除 `protected`、confirmation、保存紀錄等易變狀態對幾何路徑及 physical identity 的影響；真實不同來源／權限對象仍須隔離。
- 接通既有 repair、elevation bindings、設定查詢、確認、候選點／catalogue 及 runtime cache guard，避免旁路復活舊判斷。
- 納入完整生命週期驗收發現的最小必要圍令散線保存／恢復來源續接：相同來源與有效設定不能只因保存而失去原待選來源或新增配對錯誤；只驗既有來源／owner 與保存資料，不重做圍令幾何辨識或解除來源權限檢查。
- 使用者另確認：初次辨識時，幾何可靠、來源唯一但尚未正式採用的 Waler catalogue 候選，也取得並保存一般 0／100 mm 初始分區。沿用普通 assignments／高程投影，不增加 schema，不授予正式採用；舊檔缺值不追補預設。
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

- `dxf-corner-brace-normalization-scope-proof`：來源幾何證明、逐組去重與採用權限分開；可靠 mixed-style 不因整組吸收不足被拒絕。
- `dxf-corner-brace-canonical-finite-support-core`：完整 mixed-style 支持共用核心，補來源支援、退役、生命週期與工程投影驗收契約。
- `dxf-corner-brace-visible-finite-support`：去重與未去重支持完整共同分析，原幾何界限不變；穩定身分、唯一重播與診斷不留 legacy branch 特例。
- `dxf-corner-brace-body-group-selection`：可信單位證明不再以 auto-only／legacy route 為資格，原排名與真正歧義規則不變。
- `dxf-corner-brace-block-body-template`：幾何重用與採用保護分離，模板／完整核心不得因保存狀態造成輸出漂移。
- `dxf-review-initial-design-settings`：新增 Requirement，讓可靠、唯一、未採用的 Waler catalogue 候選也取得初次 0／100 mm 一般設定（tasks 4.4 後續確認，已實作）。只新增條款，不修改 `stabilize-dxf-initialization-before-waler-validation` 正在 MODIFIED 的初始分區條款。

## Impact

主要接點為 `importer.py`、`review_workflow.py`、`corner_brace_scope.py`、visible／tolerant support、`corner_brace_activation.py`、`recognition.py`、來源 audit／provenance、body selection／templates、repair／elevation／confirmation consumers 與最近測試。沿用 DXF 模組依賴方向；**明確修改 protected 必須 legacy 及整 root style 吸收才可辨識的局部政策**，不重設整體分層。實作通過後才更新 Architecture／Workflow／Domain 對應描述，現在不把新契約寫成長期已成立事實。

本案以現有 Y05 案 A0／A0b 實際工作樹為基線，不撤回或重做已完成的來源單位／設定 consumer 修復。兩案不重複實作；本案完成後 Y05 案重新核對前置阻擋並建立同版本效能基線，不能混用舊兩次前測。其他 active change 本輪不改。

## 驗收與停止條件

- 先固定現版全來源／入口清單及完整工程輸出；來源支援覆蓋、人工／設定保存、生命週期一致性全部通過後，才切換並移除舊正式入口。分階段實作不等於允許以 A 範圍結案。
- Y1A 52 支逐支核對，不只看數量；同輸入 cached／disk Resume 的設定、Terminal、Ownership、候選點、catalogue、確認與完成 gate 須一致。CD52C 40.457 mm gap 是必測反例；不預設它解釋所有確認失效。
- 現版 Y05 兩層、Y29 第一層、Y1A 及六組 composite 歷史索引均須回到當次來源驗證；歷史筆數不能當現況 proof。真正工程／來源錯誤不得被消除，也不能把原可合法辨識者全改 unsupported 當成功。
- Mixed-style 必須驗 exact 重複／反向／部分重疊／相接、原嚴格近似與其拒絕反例、獨立支持及真正正 gap；不能去重只保留獨立支持，不拒絕可靠整組。以當前 Y05 第一層逐支對帳 65 支及完整 World／Review；CB1／F9E 的 20 實線型＋4 patterned 全保留，不按 handle／線型白名單或只取原 6 條 selected 線過關。未解工程差異仍停止 Gate A。
- 原 legacy 與統一規則的候選／端部差異須逐筆解釋；合法結果不可默默消失。需新增工程政策、改 schema 或既有資料不足時停止相應 gate，不能保留暗門、猜 proof 或降低測試。
- 本案已獲授權進行 Apply；2026-12-09 另確認納入上述必要圍令來源續接，不另立重複提案。現有已完成紀錄保留；新增及尚未完成 tasks 維持未勾選。Gate A／B／C 尚未全部通過，不宣稱已完成退役或已改善 Y05 秒數。
