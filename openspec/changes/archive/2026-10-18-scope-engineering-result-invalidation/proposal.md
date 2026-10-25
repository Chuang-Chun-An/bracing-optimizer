# 工程資訊修改的成果失效範圍與修改前確認

## 閱讀導航

| 優先級 | 文件／段落 | 回答的問題 |
| --- | --- | --- |
| P0 現在必讀 | 本文件「快速摘要」「現況與目標」 | 修改後會保留與清除什麼？ |
| P0 現在必讀 | 本文件「逐支選取與整體評估」「範圍」 | 為何逐支選取仍有整體狀態？這次做到哪裡？ |
| P0 現在必讀 | 本文件「主要流程」「不變事項」 | 何時確認？取消會如何？ |
| P1 實作前閱讀 | [design.md](design.md) D1～D5；[影響規格](specs/engineering-input-change-impact/spec.md) | 欄位相依、清除單位與交易如何決定？ |
| P1 實作前閱讀 | [成果規格](specs/partial-result-lifecycle/spec.md)；[tasks.md](tasks.md) | 部分成果、時間、快取與保存如何一致？ |
| P2 需要時再讀 | design D6～D9 與各既有 capability delta | 處理 runtime、保存或追查 R1～R3 證據與待確認項目時再讀。 |

本次先跳過同高程連接、DXF recognition／repair specs 及 Solver 搜尋演算法細節；精確欄位矩陣與取捨留在 design，不必先讀完所有 spec。

## 快速摘要

- 現在修改圍令、支撐或斜撐工程資訊，就會清空全案成果與快取；改為比較修改前後的實際相依輸入，只清除受影響方案。
- **使用者決定 A＋A1：純改名不使成果失效。** 三類 ID 的成果、可見性、來源、整體評估引用與高程原子轉移；WalerID 改名同時改寫 Strut／Brace 的連接引用，仍視為同一構件。其他工程欄位依實際相依判斷，受影響方案直接清除，不先重驗救回。
- **歷史文字可保留舊 ID。** 正式引用依已確認格式完整轉移；歷史診斷／原始來源文字原樣保存。未知內容若無法排除承載正式引用，先拒絕該次改名並列出待確認位置，不猜測替換。
- 有成果要清除或整體狀態要失效時，先列明構件、方案、人工修改與原因，再讓使用者確認。支撐逐支記錄自動產生／人工修改來源，舊成果無記錄時顯示「來源未知」，不猜成自動方案。取消、無變更或輸入錯誤都不改正式狀態。
- 保留的逐支方案照常顯示、統計及匯出；缺失成果不假裝存在，舊的分區檢核或全域最佳化結論不冒充目前結論。
- 接受且有成果清除／整體狀態失效的修改時，全部 open／running Solver snapshots 失效、取消執行中 workers，並清空兩類 runtime cache。沒有這類成果 effects 的修改（含純改名、Remark、no-op、取消）不取消 Solver、不清 cache；不改 Jack、評分、材料或同高程連接規則。

## 現況與目標

| 項目 | Before | After |
| --- | --- | --- |
| 工程欄位修改 | 以 table 判斷，清除全案 | 依前後有效輸入、關係與保存單位決定 |
| 無 Solver 用途的資料 | 仍可能清除成果 | 例如圍令備註不清成果；正常 dirty／顯示更新 |
| 人工修改方案 | 隨全案一起清除 | 無關者原樣保留，受影響者在確認前明列 |
| 支撐分區缺一支成果 | 沒有部分失效流程 | 留下其他布局，列出缺少者；撤銷不再適用的分區檢核／總分／搜尋判定 |
| 全域圍令 | 各支帶全域選擇資訊 | 單支有效性與原全域選擇的適用性分開 |
| 修改確認 | 清完才顯示「結果已失效」 | 先預告實際 effects，接受後一次提交 |
| 明確 ID 改名 | 只同步高程，現行不更新連接引用，且沿全案失效 | A＋A1 原子轉移全部已確認成果引用；Waler 連接引用同步，布局及整體適用性保留 |
| Runtime | 現有全取消／清 cache primitives | 本 change 只在接受且有成果 effects 時重用全取消／清空；scoped 保留另案 |

## 主要流程

1. 在既有工程資訊表、詳細欄位、Jack 或三槽必要斷點設定提出完整修改。
2. 先解析、沿用既有編輯驗證與 no-op 判斷；不套求解前置 gate 阻止暫時無效的工程資料編輯。
3. 先把明確改名及 A1 連接引用同步納入隔離副本；改名不算 layout facts 或連接對象改變。再比較其他欄位，列出「清除方案」「保留方案」「整體狀態失效」及引用轉移摘要。真正的連接改動仍追查原與新關係。
4. 有成果清除／適用性失效 effects 才顯示修改前確認，並告知全部 Solver／cache effects；取消丟棄提案。純改名僅列引用改寫資訊，不彈出成果清除確認。
5. 接受後檢查提案仍對應目前 state，再一次提交資料、成果、狀態、快取 effects、DXF binding 與 dirty，最後刷新畫面。沒有成果 effects 的有效修改直接沿相同交易提交。

## 不變事項

仍由逐支可見性決定預覽、材料摘要與匯出內容，同一構件多個可見方案的既有衝突限制維持。保留布局仍可使用；整體狀態失效不等於該支被判不合法。既有明確確認保存的 engineering-invalid 人工成果，如相依輸入未變，亦保留原 verdict，不藉機清理。

不自動求解、不為保留成果改寫 pieces／segments／stations／Zoning，不新增選取方案時的一般性全場檢查或匯出確認。既有人工編輯確認、取消、no-op 與可保存 invalid 方案的規則維持。

明確重新命名 WalerID／StrutID／BraceID 不改變構件工程身分：其成果、visibility、支撐來源、selection provenance、lifecycle current／retained／evaluated IDs 與高程引用同次原子轉移，工程／最佳化 applicability 不因改名失效。WalerID 的 Strut／Brace FromWaler／ToWaler 引用依 A1 改寫為新 ID，並列入確認／資訊摘要；這是同構件引用同步，不是重選連接對象。目標 ID 或引用衝突、取消、stale 或 staging 失敗時全部不轉移。未設定高程仍未設定，其他欄位的實際影響仍依矩陣判斷。

## Why

全案清除把無關的已計算成果和人工配置一起丟棄，使用者也無法在修改前判斷代價。需要讓影響範圍能被解釋、確認與可靠保存，同時避免留下過時的整體工程或最佳化宣稱。

## What Changes

- 新增 Application 主持的工程資訊修改影響計畫與確認交易；Main 只呈現計畫及採用結果。
- 分開管理單支布局、支撐分區評估、全域圍令選擇的目前適用狀態，支援部分成果而不捏造缺失方案。
- Runtime 採保守範圍：接受且有成果 effects 時，全部 snapshots 失效、取消 running executions，清空 Support Phase1 cache 與 Waler memory，沿用 stale completion guard；沒有成果 effects 不動 Solver／cache。
- 為新失效狀態增加可保存的選用 metadata，保持 schema 4 與既有 row contract；保存／重開不執行工程重驗。
- 支撐來源標記逐支保存；新求解成功採用標為自動，人工布局有實際變更且確認採用才標為人工。來源未知不改變布局的保留／清除規則。
- 依 design D9 的 R3 清單將三類 ID、成果／證據／metadata 及高程引用原子轉移，Waler 另同步 Strut／Brace 連接引用。未知引用位置先列待確認，不自行猜測 mapping。

## 逐支選取與整體評估

**Zoning** 是需要共同協調 Jack 的支撐分區；**SharedLayoutGroup** 是兩支共用 ordered pieces 的雙路支撐，不只是顯示群組。

畫面逐支勾選是「顯示哪些布局」。支撐的分區求解另檢查相鄰 units 的全部實際 Jack 投影間距、雙路共同排列，並計算全區材料比例及總分。例：Z1 原含 S1／S2／S3，清除 S2 後保留 S1／S3，不能再把原包含 S2 的完整檢核或總分當成現在結果；也不能把缺少 S2 誤作 S1／S3 已相鄰而直接檢查。

全域圍令選擇是在已產生的有限候選中，協調全場材料比例、Out materials 與 local regret 的組合取捨。清除 W1 不表示 W2 單支布局不合法，但原組合的全域選擇結論不再適用。它也沒有跨支庫存扣用的工程保證。

使用具體提示，例如「缺少 S2 成果；原分區整體檢核不再適用」或「單支方案保留；原全域最佳化判定已失效」，避免以籠統「全區尚未評估」暗示不能使用其他成果。完整性、工程檢核適用性、搜尋結論是不同資訊。

## 範圍

**In Scope**：Main 現有圍令／支撐／斜撐工程資訊修改（含 identifier、關係、材料選項、stations、Zoning、SharedLayoutGroup、Jack 設定與 RequiredJoints）；相依輸入比較、既有人工成果保留、修改前確認、部分結果與整體狀態、cache／Solver lifecycle、必要 UI／保存整合及測試。

**Out of Scope**：新增／刪除構件、CAD event、DXF Apply／Append／Review、Inventory 及材料規格 definition 的既有 mutation 政策改版；不把它們全部改接新流程。保留這些入口的既有行為並測試不回歸。本次修改 row 的 material_spec 在 scope，材料規格管理頁的 rename／Usage／delete 不在 scope。

依相依範圍選擇性取消 Solver、有成果 effects 後保留部分 cache、補強 cache key／context 命中政策均留待後續 change；本次不建 scoped registry 或通用 runtime dependency graph。沿用既有模態 Solver 操作，開啟前先完成待提交的欄位編輯及確認，再建立新輸入；晚到的舊編輯不得改掉快照所對應的資料。純改名保留 runtime cache 原 key／原值，不建立 ID alias 或重新編 key；使用既有命中及當前候選投影路徑，無須保證改名後仍命中舊 cache。詳見 design D6。

中心高程輸入 change 與未來同高程連接 change 維持獨立。本次提供 old/new effective dependency 與 effects 邊界供後續沿用，不實作高程連接或預定容差。只有新增、尚未進入工程／Solver 用途的高程事實時，不據此猜測成果失效。

## Capabilities

### New Capabilities

- `engineering-input-change-impact`：欄位／關係影響、確認、no-op、取消及原子修改。
- `partial-result-lifecycle`：逐支保留、部分分區、整體狀態、快取、計算時間、UI 與 Solver snapshot 一致性。

### Modified Capabilities

- `global-waler-result-adoption`：失效後保留無關單支選擇、撤銷原整體選擇結論及工程修改晚到回呼隔離。
- `support-editor-result-mutation`：部分分區中的人工編輯、逐支人工來源更新、受影響 context stale 與不偽造完整分區評估。
- `project-schema-compatibility`：選用 result lifecycle／支撐來源 metadata 的驗證、保存與無重驗載入。

## Impact

涉及 `main.py`、Application 的 `project_service.py`、`solver_input_builder.py`、`project_results.py`、`plan_editing.py`、`solver_operation_registry.py`、`support_result_contract.py`／`support_comparison.py`，以及 result persistence 與既有顯示／匯出投影。將新增小型工程修改 Application 服務，不把 domain／algorithm 規則搬進 UI，不引入新套件。

預期更新 Architecture 的修改服務與成果 metadata ownership、Workflow 的工程修改及部分成果生命週期、Solver 文件中「搜尋證據與目前適用性」的說明；工程規則與搜尋政策不變，不需要新增 Domain 規則。本輪不提前修改長期文件。現行測試對全案清除的 assertion 將在 apply 時依新規格替換為精確範圍 assertion，不刪測試。

## 決策與重新評估條件

已確認：清除受影響方案而不先重驗救回；未受影響逐支布局繼續顯示、統計與匯出。針對使用者對「全區尚未評估」的疑問，本提案將其拆成可理解的缺失構件、跨支撐檢核及整體最佳化適用性，不新增使用門檻。

來源資訊不足的舊支撐方案明示「來源未知」，以後逐支保存可靠來源。改名政策已改為 A＋A1，不再以 ID 改變清除成果；成果與連接、高程引用同次 staged 採用。Runtime 已縮為「接受且有成果 effects 才全取消／清空」。這些是 Workflow／資料一致性要求，不新增工程規則。

若未來要求保留「工程輸入已改但重驗仍合法」的原方案、補算完整組合、改為跨結果混選工程驗證，或將 CAD／DXF／Inventory 納入同一政策，須另行更新需求，不能在 implementation 擴張。A＋A1 與保守 runtime 政策已確定；U1 的未知引用處理、U2 的 version 1 provenance、U3 的模態入口序列化與 cache 原樣保留均已在 design D4／D6／D9 定案。沒有剩餘產品決策；仍須於 apply 完成實作及行為驗證，不能以格式 validation 通過宣稱功能已完成。
