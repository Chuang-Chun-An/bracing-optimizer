# 同高程連接與工程關係重驗

## 閱讀導航

| 優先級 | 文件與段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文件「快速摘要」「現況與目標」 | 先掌握同高程、零與舊檔空白的差別。 |
| P0 現在必讀 2 | 本文件「主要流程」「不變事項」 | 確認自動與人工關係如何重驗，以及哪些規則維持。 |
| P0 現在必讀 3 | 本文件「前置依賴與已確認決策」 | 確認與高程輸入、相關成果失效 change 的接續邊界。 |
| P1 實作前閱讀 | [design.md](design.md) D1～D8；[連接規格](specs/member-elevation-connections/spec.md)；[tasks.md](tasks.md)「實作前閱讀」 | 依工作模組閱讀辨識、Project、驗證或結果流程，不需一次讀完所有 delta。 |
| P2 需要時再讀 | 本 change 的 `member-center-elevations`、`member-elevation-persistence`、`dxf-waler-level-groups`、`project-schema-compatibility` 及 `paused-dxf-review-source-relink` deltas；`docs/DOMAIN.md` §3.1.1、4.2、4.7～4.8；前置 change design | 處理相容與保存時追查。Solver 搜尋／評分細節及其他 DXF 辨識門檻可先跳過。 |

## 快速摘要

- 只有保存的整數 mm 高程完全相等，構件才可依既有幾何規則連接；不採高程容差。中間柱沒有高程，維持原關聯規則。
- 不同高程的平面重疊構件分別保留；高程必須介入早期辨識、來源整合、候選及關聯，不能等構件被合併後才過濾。
- 新構件預設 `0.000 m`；舊檔 Waler／Strut／Brace 缺值仍留白，可開啟／保存，但全案資料驗證及所有求解／人工結果重算必須先通過高程檢查。Main 既有托梁位置／四個角撐長度屬輔助條件，缺少來源或其高程不影響計算資格，照原值計算；新 DXF apply 才記錄可追溯來源並隨高程重建。
- DXF Review 自動關係可重新配對；人工指定失效時保留決策、撤銷效果並標待確認。Main 保留現有 FromWaler／ToWaler，不自動換圍令。
- changed-fingerprint 復原可用完整、可追溯的原始來源幾何證明配對；這只恢復來源身分，不恢復高程、工程關係或確認。
- 高程修改接入相關成果失效與修改前確認；歷史成果仍可查看／匯出，標示「尚未依高程規則驗證」。不改材料配對、分區 Jack 協調、評分或搜尋參數。

## 現況與目標

「中心高程」是使用者設定的工程事實，不是 DXF 原始 Z。「關聯效果」包含正式連接、圍令禁接點、托梁 station 與角撐端部限制。「來源紀錄」只用來分辨這些限制是使用者明確指定或由哪個 DXF 構件推導，不是另一份工程資料。

| 項目 | Before（高程輸入功能已成立） | After（本 change 目標） |
| --- | --- | --- |
| 相同平面、不同高程 | 只保存高程，仍可能合併或競爭同一連接 | 高程隔離後才執行原有幾何與唯一性判斷 |
| 高程初值 | 新構件未設定 | 新建預設零；載入舊缺值不補零 |
| 資料驗證 | 尚未消費高程 | 全案 Waler／Strut／Brace 缺值或指定連接不同高程均回報；舊輔助 scalar 缺來源不阻擋計算 |
| 修改高程 | 保存值，保留確認及成果 | 重驗關係／確認，按有效工程輸入變化提出相關成果 effects |
| Main 指定 Waler | 依使用者欄位保存 | 繼續保存相同 IDs；不符合高程時提示修正，不改選其他 Waler |
| 舊成果 | 不含高程驗證證據 | 保留歷史布局／verdict／score，但不宣稱已通過新規則 |

## 主要流程

1. 讀取來源與既有明確高程，保留可追溯的來源構件；新建才給零，恢復失敗不以零掩蓋問題。
2. 先判定同高程，再執行原幾何、有限線段、唯一性與整支原子成立規則，產生連接及衍生限制。
3. 修改高程時，在隔離副本重驗：Review 自動關係可重配；人工關係失效保留待確認；Main 不換目前指定 IDs。
4. 比較前後有效關係與 Solver 所用輸入，沿前置 change 列出清除／保留成果及整體狀態。需要成果 effects 時先確認，接受後原子提交；取消保留全部原狀態。
5. 「驗證資料」及每個求解／人工重算入口共用全案檢查；保存與歷史查看不執行工程重算。

## 不變事項

同高程不保證可連接；既有幾何門檻、接觸面判側、Brace 兩端原子性、Joist 型式與配對門檻、Column 規則全部維持。圖層組別不是高程，不增加「RC 只能接大斜撐、鋼圍令只能接支撐」等材料／種類限制。

同一 Zoning 可含不同高程，只要各支與其指定圍令的連接成立；不自動拆區，也不改原 Jack 協調。角撐可跨高程借用合格修補模板；其他高程來源線可作遮蔽證據，但這些證據不能授權跨高程工程連接。

高程變更不使 DXF 原始來源或 XY binding stale。仍是一個 Project 匯入一次 DXF，完成後不重開 Review；不新增 Main 托梁／角撐編輯器。修改後形成同高程重複構件時，保留既有 IDs、回報重複，不自動刪除或合併。

## Why

高程輸入已提供工程事實，但目前辨識與下游約束仍可能把不同平面的構件當成同一組連接。需要在完整關係生命週期消費此事實，並使修改與既有成果的處理可解釋且可取消。

## What Changes

- **BREAKING（工程驗證）**：缺高程的舊 Project 不再可直接通過驗證／求解；Open／Save 仍可用且不補值。
- 新增同高程必要條件、早期來源保護、候選／接觸／雙路／托梁／角撐關聯重驗與全案驗證。
- 改為新建預設零；把高程有效值與工程關係納入確認及有效相依事實，取代前置功能「高程不影響工程」的限定。
- 新 DXF apply 保存必要的衍生限制來源與正式 ID mapping；僅對有可追溯來源者重建，人工及未附來源的既有 scalar 照原值計算，不猜測來源、不要求重新指定。
- 為歷史成果增加高程規則適用性標示；沿用既有結果生命週期與匯出投影，不重新計算舊結果。

## 範圍

**In Scope**：Waler、Strut、Brace、CornerBrace、Beam 的高程必要條件；Column 例外；辨識與來源去重；連接候選、方向證據、既有關係、人工修正與確認；Project 衍生限制來源；全案驗證與所有計算旁路；高程修改交易、選擇性成果失效、歷史成果標示及必要保存／回歸測試。

**Out of Scope**：重新設計高程輸入視窗／圖層用途、Main 批次或 auxiliary 編輯器、三維幾何／工程基準轉換、以 DXF Z 推定高程、新材料配對限制、分區拆分、Solver scoring／權重／候選數／Beam Width／Seed／搜尋階段／Jack 與材料比例政策、改成選擇性取消 worker 或保留部分 runtime cache、重做 CAD／Inventory 的成果失效政策、大規模重構。

完成匯入後不提供托梁／角撐高程編輯。

## Capabilities

### New Capabilities

- `member-elevation-connections`：同高程、完整流程隔離、關係重驗、來源可追溯限制、全案計算 gate、修改 effects 與歷史結果語意。

### Modified Capabilities

- `member-center-elevations`：新建零值、工程用途、Review 確認及 Main 成果影響。
- `member-elevation-persistence`：早期恢復與新建區分、高程確認簽章及生命週期初值。
- `dxf-waler-level-groups`：維持跨組來源保護，工程重疊／競爭改依同高程條件，不再宣稱未提供高程隔離。
- `paused-dxf-review-source-relink`：允許完整原始來源幾何作復原證明，保留高程／關係待確認及原交易保護。
- `project-schema-compatibility`：選用衍生來源與高程規則證據 metadata；舊檔保持可讀，載入不等同工程驗證通過。

## Impact

沿用現有分層。Domain 提供整數高程必要條件；DXF workflow 主持來源恢復、辨識及重驗；Application 主持 Project 限制投影、全案驗證、有效相依比較與成果交易；UI／export 只投影狀態。預期影響 `dxf_import/importer.py`、`recognition.py`、`candidate_points.py`、`waler_contact_face.py`、`joist_recognition.py`、Review／repair／validation，以及 Application 的高程、Project、builder、editing、result lifecycle 與 persistence 邊界。

不新增第三方依賴；維持 Project schema 4、Review state 2 與 input row shape，使用有版本的選用 metadata。Domain／Workflow truth 將改變；Architecture 需記錄新 ownership，Solver 文件只補輸入 gate，不改搜尋政策。長期文件在 apply 驗證後才更新。

## 前置依賴與已確認決策

- `add-member-center-elevations` 已完成並封存；本 change 明確取代其「新建未設定」「高程不改確認／Solver」等限定，不修改封存文件。
- 唯讀確認：`scope-engineering-result-invalidation` 已有實作及驗證紀錄，34/34 tasks，尚未封存。`tmp/scope_engineering_result_invalidation/verification.json` 記錄 focused／Solver／GUI 檢查通過；完整回歸 2,229 項中 2,220 通過、8 skip、1 error，該 DXF snapshot deepcopy 的 mappingproxy 錯誤已在 apply 前模組重現，不能宣稱全套全綠。本 change 接續其 Main／Application 已有的有效相依及原子交易，不另建清全案政策。
- `add-single-support-reoptimization` 目前 0/24、尚無新 use case／Dialog／toolbar 入口。若實作本 change 時該入口已存在，同一階段納入全案驗證；目前先約定共用 gate，不代做其搜尋流程，也不拆出本 change 的後續 change。
- 本 change 維持單一 change，tasks 1～9 在同一階段依相依順序實施，不分期、不拆分。
- 四項 A 決策均已確定：只有 Review 自動重配；人工 scalar 視為 host Strut 現高程條件、可追溯 DXF 限制重建；舊成果可看／匯出但標未驗證；改高程造成重複保留 IDs 並報錯。
- 使用者後續明確決定：未附 `engineering_constraint_sources` 的既有非空 BeamPositions／四個角撐長度保留並照常參與原驗證／計算，不作高程資格檢查、不設 unknown blocker、不要求重新指定。此例外只適用 Main 輔助條件，不豁免 Waler／Strut／Brace 本身的全案高程 gate，也不放寬 DXF Review 的構件關聯規則。
- 沒有剩餘產品決策。若實作證據顯示必須放寬既有幾何、猜測來源或更改以上使用者行為，須回報衝突，不自行降級規格。
- 2026-10-19 使用者選擇復原方案 A：正式工程線因高程待確認而改變時，允許用完整原始來源幾何配對；沿用原幾何容差、來源角色／用途組別及唯一性保護，高程與連接效果仍待確認，不補零、不套用舊高程。
