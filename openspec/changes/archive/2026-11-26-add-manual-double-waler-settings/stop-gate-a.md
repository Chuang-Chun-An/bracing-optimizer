# Stop Gate A 實作與驗證紀錄

## 閱讀導航

- **P0 現在必讀**：「驗收結論」、「9～12 生命週期與隔離」；確認本輪停止點後，可先跳過命令與檔案清單。
- **P1 實作前閱讀**：進 Task 3 前讀「5 占用」、「6～8 資格與證據」、「18 Task 3 前提」，及 [design.md](design.md) D3／[tasks.md](tasks.md) 第 3 組。
- **P2 需要時再讀**：「13 測試」、「14 實際 diff」、「15 文件驗證」；Apply 前的分析保留在 [planning-review.md](planning-review.md)，不是本輪測試證據。

## 驗收結論

本文保留第 1、2 組完成時的 Gate A 紀錄。使用者後續要求繼續後，第 3 組 Workflow 交易的新增證據與目前進度見 [task-3-review.md](task-3-review.md)；下列「尚未開始 Task 3」描述當輪停止點。

日期：2026-11-25（Asia/Taipei）。**第 1、2 組共 7 項 tasks 完成，Stop Gate A 通過。依使用者授權範圍停止等待 review。** 新增 36 項 focused tests、147 項鄰近回歸均通過；strict validation 通過。這是 operation-local private prepare 的證明，沒有 Workflow 新提交 API、保存／Resume 接線、正式 G 轉換或 UI。

## 1 Tasks 與 checkbox

| 任務 | 完成內容 | 狀態 |
| --- | --- | --- |
| 1.1 | immutable source refs、unordered pairs、intentions／projection／occupancy／quarantine | 完成 |
| 1.2 | optional block 的純 parse／serialize、raw JSON 保留與鎖定 | 完成 |
| 2.1 | exact-source binding、完整集合占用、全部狀態與衝突鎖定 | 完成 |
| 2.2 | 既有 Application group／relationship contract 與 Review 設計投影 | 完成 |
| 2.3 | exact-child operation-local scope／proof、先撤權再重建 | 完成 |
| 2.4 | private prepare 完整原組／第三支／回原組序列 | 完成 |
| 2.5 | live owners 不變、private late failure／stale operation 隔離 | 完成 |
| 3～7 | Workflow 交易、群組轉換、保存、UI、整體驗收／長期文件 | 全部未開始、未勾選 |

## 2 Typed models

`waler_pair_models.py` 定義 frozen `WalerSourceReference`、`WalerPairDefinition`、`WalerPairSettings`、`WalerPairDraftChanges`、`WalerPairIssue`、`WalerPairResolution`、`WalerPairProjection`、`WalerPairOccupancy`、`WalerPairQuarantine` 及狀態 enum。`WalerPairDraftChanges` 僅做純意圖集合運算，沒有接既有雙頁 Workflow draft。

`waler_pair_permission_context.py` 定義 frozen `WalerPairReviewContext`、`WalerPairOperation`、`WalerPairPermissionScope`、`WalerPairPermissionProof`。`WalerPairPreparation` 持有可丟棄 private result，結果內容仍可含 mutable mapping；`require_current()` 會檢查 prepared payload 簽章，不把 frozen 外殼當深層不可變保證。

## 3 穩定 source identity

reference 是 normalized complete handles＋原 usage＋既有 `WalerSubjectKey`（root／child／split leaf）。unordered pair 依 reference identity 正規化；同 parent 不同 subject 不相等，反向 pair 相等。不使用 W 編號、G、row index、幾何近鄰或 first-match。

目前綁定必須在 result 中唯一，W ID 也須唯一；排除、hidden parent、usage 不符、重複來源與重疊不明 root 都不綁定。測試更換 display IDs／座標後仍對應相同 source pair；位置相同不補缺失 reference。模型拒絕同實體、非 typed／非法 reference；factory 只接受既有 Waler。

## 4 Manual pair／auto exclusion／raw JSON

`double_waler_settings` format_version 1 只有 `manual_pairs`／`excluded_auto_pairs`；不保存 occupancy、validity、grant 或 G。缺 block 為空，不從 legacy suppression 反造 manual。legacy suppression 在 binder 合併為普通 auto exclusion；manual 同組可以與 exclusion 共存，原 suppression 不清除。

unknown／corrupt 保留整個 raw JSON（immutable encoded text，輸出重新 decode，避免 caller alias），整區鎖寫、不部分採用。合法 reverse duplicates／orphan 原 JSON 結構也保留。A/B、A/C 的來源缺失可能先釋放占用，因此 parser 不猜 runtime conflict；完整 bind 後衝突鎖定整區，停止所有 pair grant／群組投影，保留 raw，不選 winner。assessment 拒絕新增，prepare 拒絕用普通 draft 部分移除來繞過衝突鎖定。全面 Save／Recovery owner 屬 Gate B，尚未接線。

## 5 完整 occupancy

| 投影狀態 | 占用與驗證 |
| --- | --- |
| active | 完整兩端占用；阻擋 A/C、反向重複新增 |
| invalid_but_bound | 兩端仍唯一即持續占用；材料 C、後續 B 失效不釋放意圖 |
| unresolved_reference | 保留整組與可識別端診斷，整組不占用 |
| changed_content_requires_review | 保留紀錄、不占用；同 source pair 的 manual／auto 不 fallback 授權 |
| excluded_auto | 不占用、不壓掉有效同組 manual |
| draft_added | 只在 private 最終草稿占用，不改 baseline |
| draft_removed | 最終草稿釋放；committed manual 移除留 exclusion |
| quarantined_conflict | 整區不占用、不生半組／自動 fallback／權限 |

測試包括 active／invalid A/B 阻 A/C、先移除再新增、source 恢復撞組鎖定、只解析一端不猜占、新增再移除 no-op。每次 prepare 重算全部集合，prepared payload 不得跨 result／revision 重用；尚無持久 occupancy owner。

## 6 A／B／C issue code 分類

| 分類 | code／行為 |
| --- | --- |
| A 來源 Blocking | `WALER_PAIR_SOURCE`、Application `WALER_GROUP_MEMBERS`；缺失／不唯一／不可用來源不允許新增 |
| B 組合 Blocking | `WALER_PAIR_OCCUPIED`、`WALER_PAIR_ENGINEERING_LINE`、`WALER_PAIR_RELATION_EVIDENCE`、`WALER_SETTINGS_LOCKED`、`WALER_PAIR_OCCUPANCY_CONFLICT`；Application `WALER_GROUP_GEOMETRY`、`WALER_GROUP_BOTH_CONNECTED` |
| C 目前資格 | Application `WALER_GROUP_AXIS`、`DIRECTION`、`LENGTH`、`ELEVATION`、`MATERIAL`、`PENDING_CONNECTION`（均為 `WALER_GROUP_` 前綴） |
| unknown issue | 保守 B，撤回配對衍生 grant，不看 message 中文 substring |

`can_add` 只接受來源完整且無 A／B；`current_valid` 還要求沒有目前資格 issues。C 可形成安全設定意圖，不能表示可共同求解。pending 如果導致同源 child 沒有可靠 own line，另外產生 B；不能用 C 洗成零連接。

## 7 工程條件實際處理

`pair_engineering_data()` 建立 disposable Application model，僅用暫時 assessment group，沒有分配正式 G 或改 Project rows。`build_waler_group_contract()`／其 `build_waler_connection_facts()` 是資格來源，未複製長差、平行、方向、材料或連接演算法。

| 項目 | 實測結果 |
| --- | --- |
| 長差 | 5.0 mm 通過、5.001 mm 是 C；`require_waler_group_contract` 與實際 `WalerInputBuilder.build_all` 仍拒絕非法共同組 |
| 軸向 | 平行同向正常；不平行／反向為 C，不自動反轉／改線 |
| 高程 | 相同正常；差 1 mm／缺值為 C；缺值不補零。原同源借權若失效造成工程線不成立，則 B |
| 材料 | 相同正常、不同 C；v2 採既有 Review 有效分區解析，未指定型式不偷用來源舊值。兩支空材料沿既有 Main fallback，實際 builder 仍可建立輸入，不無條件標失效 |
| pending | 獨立線成立時 C；不能因 pending 當零連接授 paired axis／face |
| 正式關係 | 0／1 支有關係可通過；兩支均有正式關係是 B，沒有刪除關係來放行 |
| CornerBrace | 使用現有 constraint-source port 及正式 contribution。fixture 確認 `corner_brace:CB1` 在 S1 ToWaler 的 active contribution；現有 port 也輸出 inactive 欄位，Application 對其產生的保守 pending 診斷完整保留，沒有過濾成零關係 |

沒有修改 Application／Domain／Solver 的工程條件或新增工程容差；沒有需要改工程政策才能完成本 Gate 的缺資料。

## 8 原同源 child 的完整 evidence key

proof 綁定 pair／origin、assembly key、parent handles、usage、兩個精確 child subjects、evidence type、own subject、兩來源 axes／outer faces、實際 selected own line、目前 terminal evidence／side sign／zero-pending 及 topology／高程／角撐 facts signature。

operation 再綁 fingerprint、完整 input result signature、revision、source baseline、operation token、完整 manual／exclusion settings signature、政策／容差 signature，以及 review-state／draft／requires-review inputs signature。scope 驗目前 result／tolerance，且必須 metadata 在目前完整 source evidence 中、slots 0/1、原兩 subject 完全相同、目前 configured pair 相同且高程／政策可用。單有同 parent、舊 partner metadata、舊 authority 或 W ID 都不足。

先在 private copy 撤回原 pair-derived authority，從 physical source／現存正式與 pending 事實重算；若 Application 得到 B／未知 issue 或 pending 不適用，再從原 source snapshot 無該 grant 重算，避免把已授權結果當下一次獨立證據。普通材料 C 不擴張原證據，也不無故移除仍安全的 own face。

## 9 W1／W2 完整生命週期

`test_complete_auto_exclude_manual_remove_third_return_lifecycle` 使用既有 actual DXF fixture recognizer 所產的原兩 child；W1／W2 是情境代稱，測試依 subject 綁定，不依編號。

1. auto 原組有 paired-face proof；原 near child 才有真實 Strut 關係。
2. source-pair exclusion 撤銷 partner 借權；兩實體、source subjects、材料、near 自身正式 face 保留。
3. manual 同組在 exclusion 保留時重新驗證當前 operation；原 far child 只恢復自己的實際 outer face。
4. 不複製 Strut／Brace 關係，不讓 far child 多出正式連接。
5. 移除 committed manual 後保留 exclusion，原配對 proof 清空。
6. 改配第三支時舊 pair grant 全部撤銷。
7. 回原組以新 revision／operation 重驗；新 proof 與舊 operation 不同。

另測 legacy suppression 不清除也可 exact-pair manual 重建，以及沒有正式連接時只得到 own paired axes，不能當 formal contact 或 candidate intersection。

## 10 W1／W3 第三支反例

原 pure prepare 反例驗證 near child 改配第三支後不產生 paired proof、不改 third 的線／contact／references；不能只由 prepare 接受 typed 意圖推論新增資格已通過。後續 Task 3 的 Workflow API 測試補證：原 imported third 自身也有正式關係，與 near child 組合是 B 拒絕；另以沒有正式關係、已有獨立 centerline 的第三支 fixture 驗證安全新增正例，見 [task-3-review.md](task-3-review.md)「Workflow 生命週期與第三支」。需要原 partner 借權才能成立的 far child 改配 third，缺獨立線，B 拒絕。

`test_same_parent_different_subject_cannot_borrow_original_pair_proof` 另以同 parent 的不同 split-subject 反例證明：不恢復原 partner face／axis，舊原組紀錄 unresolved，不得沿用舊 operation。這個否定 fixture 不偽造新的 auto assembly；不是對 Task 5 split Recovery 接線的宣稱。reverse pair 與原 pair 同一 identity，不能用反向重新新增竊占來源。

## 11 Live state 比較

完整序列及 exception 測試比較所有 Workflow owner／cache values（含 MemberElevations、candidate store、確認、revision、初始／來源狀態等）、serialize_review_state、live debug payload、importer fingerprint／tolerances／檔案及 modelspace entity attributes，結果相同。private result 與 live 不是同物件，mapping 不 alias；修改 private prepared mapping 不影響 live，且 prepared signature 立即失效。

沒有 publish／commit，也沒有修改既有 Project；private Application rows 只供 assessment。這是無提交的隔離證據，不能代替 Task 3 的真實雙頁 publish／rollback 測試。

## 12 Failure／stale／operation 結果

- fingerprint、revision、token、source baseline、settings／exclusion 或 result 改變：拒絕重用 operation。
- pending、高程缺失／差 1 mm、policy／tolerance、source exclusion／restore、同 subject 的 source-axis 證據變更：舊 prepared result 失效，重新 prepare 不沿用失效 grant；restore 要新 operation。
- 原 parent 仍相同但 child subject 改變：不借權；目前資料中找不到原精確 child 則 unresolved。
- 在 refresh 後的 Application projection、qualification 完成後的 proof 階段注入 late exception：全部 live snapshot 不變。
- assessment exception 與執行中 mutable Review inputs 改變：不回傳可用 preparation，live 不變。
- paired axis 有 zero-pending 及來源證據才授權；不是獨立接觸面，不新增 candidate contact。

沒有執行資料庫／磁碟 rollback：這層根本不寫入 live 或持久 owner。真正提交與檔案失敗留待 Task 3／5。

## 13 測試命令與結果

最終新 focused tests：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions -q
```

**36 項通過，6.196 秒**（模型 8、projection 15、權限／隔離 13）。模型最初獨立 8 項通過後才進 Task 2。

鄰近回歸：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_double_waler_contacts tests.test_double_waler_settings tests.test_double_waler_state tests.test_double_waler_sources tests.test_double_waler_recognition tests.test_double_waler_recovery tests.test_double_waler_groups tests.test_dxf_manual_double_support tests.test_dxf_constraint_sources tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
```

**147 項通過，42.058 秒，無 skip**，包含原支撐 API、自動辨識／contact／設定／恢復、正式共同 gate、constraint-source port 及三類架構 boundary。第一次同組回歸有 1 個 boundary failure：新測試透過 package root import module，已改直接匯入 owner；未修改 assertion，最終整組重跑通過。早期新測試 fixture 的欄位／hidden-subject 建構及非平行角度設定亦已修正為現有契約。

兩組合計 **183 項測試執行**。沒有進行 Task 7 全套 unittest discover、UI／Y05／outputs 的完整驗收，不以目前通過宣稱整個 change 完成。

## 14 本輪實際 diff 與範圍

| 類別 | 檔案／改動 |
| --- | --- |
| Production 新增 | `dxf_import/waler_pair_models.py` 262 行、`waler_pair_permission_context.py` 134 行、`waler_pair_engineering.py` 81 行、`waler_pair_projection.py` 279 行，共 756 行 |
| Production 修改 | `double_waler_contacts.py` +9/−2，optional scope；`double_waler_contact_refresh.py` +43/−5，既有 wrapper／private derivation trace 與 scoped port；預設自動路徑保持原規則 |
| Tests 新增 | `tests/test_waler_pair_models.py` 121 行、`test_waler_pair_projection.py` 289 行、`test_waler_pair_permissions.py` 319 行，共 729 行 |
| Planning | 更新同 change 的 proposal／design／tasks；planning-review 加歷史紀錄說明；新增本 Gate A evidence。三份 delta specs 的已核准行為未改 |

工作區原有其他未提交修改全部保留；用 Apply 前後的 1,642 個 protected tracked files hash 比對（排除本 change、兩個核准 contact 檔及 tmp／assets／picture／project_cases），digest 相同：`d79b2ed2b2d503f2efe256046b74e794263855883d97416f074d7d5d9494413e`。因此 Domain／Application／Solver、schema、Workflow、recognizer、長期 docs／main specs／其他 tracked changes 均無本輪寫入。沒有 Git state-changing 操作、sync、archive。

## 15 OpenSpec strict validation

`openspec validate add-manual-double-waler-settings --strict` 通過。Git diff whitespace check 通過；LF／CRLF 提示僅是 checkout 換行政策。CLI 的 planning artifacts complete 不代表 implementation 全部完成；實作仍為 7/26，Gate B 及第 3～7 組尚未完成。

## 16 Stop Gate A 逐項判定

| 要求 | 證據／判定 |
| --- | --- |
| 原同源 exact children 同組恢復 | 完整 lifecycle、legacy suppression、proof fields 測試通過 |
| 跨來源不能借權、第三支無舊權限 | 獨立線／缺線、同 parent 不同 subject 反例通過 |
| live／private late failure 隔離 | 全 owner snapshot、refresh 後／proof 前 failure、private copy tamper 通過 |
| 不造 contact／joined owner | 沒有新增 source facts／持久 owner；paired axis 的 contact／candidate 負例通過 |
| 不改工程條件／新增容差 | 既有 Application port 重用、Main gate／fallback 測試、protected files digest 相同 |
| 原支撐與自動雙圍令不退步 | 147 項鄰近回歸與 boundary 通過 |

**通過範圍僅為 Task 2 的純 private projection／prepare 安全證明。**

## 17 使用者決策與限制

不需要新的產品／Domain 政策決策。無需新增來源欄位、schema 或 persistent runtime authority；操作證據足夠在本 Gate 重建原權限。已知限制：既有角撐 inactive contribution 的保守 pending 不在本案清理；unknown／corrupt／conflict 採整區鎖定，沒有修檔 UI；新設定尚未接 Workflow 的儲存／Resume／Recovery，Gate B 未通過；畫面原問題本輪尚未交付修正。

## 18 Task 3 前提與停止點

技術前提已具備：穩定意圖、單一占用投影、A／B／C assessment、可丟棄 prepared result、context 失效檢查、完整 Gate A 測試。Task 3 必須由 Workflow 提供真實 revision／fingerprint／source baseline／token，提交時重算並驗證所有來源與輸入，隔離 touched mutable owners，再一次 publish；不能直接信任 UI cache 或將本 Gate 當提交測試。

**本輪已停止，等待 review，沒有開始 Task 3。**
