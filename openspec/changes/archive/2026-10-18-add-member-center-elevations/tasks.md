# 構件中心高程實作任務

## 實作前閱讀

| 優先級／task group | 必讀 | 可先跳過 |
| --- | --- | --- |
| P0 現在必讀（3 項） | `proposal.md`「主要流程」「範圍與已確認決策」「已確認的身分與確認邊界」 | Solver、Jack、成果匯出與其他 active changes |
| P1 group 1～2 | design D1～D3；center spec「數值」「四組」「勾選覆蓋」「無變更與失敗」 | recovery／Project JSON 詳節 |
| P1 group 3 | design D3～D4；persistence spec「唯一來源」「重建」「來源變更恢復」；relink delta | Main UI |
| P1 group 4 | design D5；persistence spec「完成匯入」「選用資料」「生命週期」；compatibility delta | Solver implementation |
| P1 group 5～6 | design D6／Architecture Alignment；center spec「個別修改」「完成匯入」「既有工程判定」 | 未涉及的 recognizer／solver 搜尋 |
| P2 需要時再讀 | 現行 `../../specs/dxf-waler-level-groups/spec.md`「圍令用途」「圍令編號」「來源生命週期」；歷程 `../archive/2026-10-17-add-dxf-waler-level-groups/design.md` D1／D3；既有 project-state transaction、source-relink 主規格；docs Architecture／Workflow 對應區段 | 其他無關 specs |

以下以 checkbox 追蹤 apply 與驗證進度。center／persistence 分別指本 change 的兩個新增 capability spec。

**已確認實作邊界**：高程不進 confirmation signature；人工高程直接綁既有 replay key，不新增身分機制；人工 subject 改變後有新構件時須重設，完全無目前構件可對應的舊記錄則 disabled、保留原因且不單獨阻擋完成（A）；無 key Review member 僅 session 有效；所有重複 identity 採通用碰撞保護。本次不設計切段專用 discriminator。一個 Project 只匯入一次 DXF，保留 COMPLETED 限制；首次 Append／Replace 處理既有人工／CAD 正式構件，不做跨匯入批次歷史。

前置 `add-dxf-waler-level-groups` 已完成 apply、同步主規格並封存。前次唯讀檢查重跑其 `tests.test_dxf_waler_level_groups` 共 19 tests 通過；本次 apply 另跑其既有回歸。

## 1. 前置介面與工程值

- [x] 1.1 沿用已交付的 `layer_roles.waler_groups()`／用途驗證介面，建立高程分組整合測試；涵蓋第一層、second-only W1、同組多圖層、合法 legacy fallback 與 ignore／缺分類不誤歸第一層，不重做圖層分組。既有 `tests.test_dxf_waler_level_groups` 與新增 focused tests 均須通過。（proposal 能力邊界；D2／D4）
- [x] 1.2 新增小型 Domain 高程值／parser／formatter，不修改平面 Point／Axis 或 Algorithms；新增 `test_member_elevation.py` 覆蓋正負零、未設定、尾零、1 mm 精度、非有限／bool／非法輸入及無靜默取整。（D1；center「數值」）
- [x] 1.3 建立 Review 四組純 mapping、實際 assignment 與歷史組值 DTO，使用構件自身來源的既有分組查詢，不使用會擴大競爭來源的 Dialog `_review_item_groups()`；測試 Column／背景排除、group history 不覆寫個別實際值，跨組診斷不讓一支圍令被兩列套用。Waler 無法唯一歸組須整批拒絕並定位構件，個別欄位也須先修分類。（D2～D4；center「四組」「勾選覆蓋」、persistence「唯一來源」）

## 2. Review 批次高程命令與個別編輯

- [x] 2.1 在 Workflow 增加 snapshot 高程查詢及 staged batch command，驗證已勾選列後一次提交；測試多組一組無效、取消、無勾選、未勾選草稿、revision stale 皆零副作用。（D2；center「勾選覆蓋」「無變更與失敗」）
- [x] 2.2 實作同輸入組值仍覆蓋例外；實際值、組歷史及 review 狀態皆不變才 no-op，changed-subject outcome 反映實際變更；測試只選斜撐不動其他三組，以及第一層／支撐／角撐一次一起覆蓋。（D2；center 對應 scenarios）
- [x] 2.3 新增 Review 個別高程 command，支援五類工程角色（圍令含兩組），禁止 Column；測試只改指定實體、不反寫組歷史、之後批次可覆蓋，paired Beam 分別可設不同值。Review／Main 個別空白提交須保留原值／dirty／確認／results，未設定也不建立值；批次勾選空白仍拒絕。（D1／D3～D4；center「數值」「個別修改」）
- [x] 2.4 驗證高程批次／個別變更不改 confirmation signature、不使既有確認失效，涵蓋 paired Beam 共享 assembly、組歷史及高程專用 review 狀態。投影欄位須避免 asdict 隱性納入，高程提示不進原 confirmation problems；第二層 waler_groups discriminator／第一層 legacy signature、其他 facts 的既有重驗及原 diagnostics 均不變。（D4 W4；center「既有工程判定」；persistence「高程變更不影響確認簽章及既有確認」）

## 3. Review 重建、暫停與恢復

- [x] 3.1 在選用 `center_elevations` extension 保存 version／四組歷史／source-keyed assignments；讀取時完整驗證型別與唯一引用，缺少 extension 不補值。測試 paused serialization 無勾選／草稿，且缺值合法保存。（D3～D4；persistence「唯一來源」「重建」）
- [x] 3.2 將相同 fingerprint replay 接入 `_recognize_staged()`／rebuild／same-session cache／disk resume，保留完整來源用途 cache gate並驗證高程投影一致；測試第一層復原使第二層 W2→W3 的高程來源綁定、second-only W1、同 fingerprint 不同用途 cache 拒絕、座標切換、同來源修補、移組、新構件與排除後還原，不以顯示 ID 猜配或 group history 補值。（D4；persistence「重建」各 scenarios）
- [x] 3.3 對共享 root 的 Beam 使用既有 slot／assembly discriminator，加入雙 Beam 具有不同個別高程的 disk resume regression；歧義 identity 不採用 first match。（D4；persistence「雙 Beam 不串值」）
- [x] 3.4 延伸 Review source recovery：Exact Match 原樣保留；changed-content 不套用舊高程，列 requires_review／disabled 並沿既有接受及 atomic commit；測試 exact、相似幾何、subject 消失、拒絕、fingerprint/state stale、提交失敗。（D4；relink delta 全部 scenarios）
- [x] 3.5 依 D4 W1 直接綁既有 replay key（source_exclusion 的 role＋handles 唯一匹配；人工角撐原 repair_subject_key），先 replay 人工起終點／CAD 工程線／正式化圍令／接觸面，再恢復高程，不新增身分機制。測試「人工正式化→設高程→暫停→無 cache 續作→重新辨識自動線改變→高程保留」；有替代或新 subject 時未設定、requires_review、阻止完成，不從舊值猜配。完全無目前構件可對應時，舊記錄 disabled、保留原因、不單獨阻擋；補保存續作仍停用且其他條件通過可完成的 regression，不新增確認或清除操作。（persistence「人工正式化圍令高程跨暫停與重新辨識保留」「人工 subject 改變或消失不得移轉舊高程」「人工 subject 完全消失只停用舊記錄」「停用記錄保存續作不再造成阻擋」）
- [x] 3.6 雙路支撐各用自身 Strut source identity，自動 compound CornerBrace 使用既有 body evidence，人工角撐只用既有 replay 的原 repair key。測試兩路不同個別高程在 pair 順序、G*／顯示 ID 改變後不串值；無唯一對應走通用碰撞保護，不採 first match 或排序 heuristic。（D4 W2；persistence「雙路支撐不串值」「身分碰撞」）
- [x] 3.7 實作通用身分碰撞保護，不設計切段專用 discriminator；以 fixture 人工構造兩個不同 member 解析出相同高程 identity，測相同／不同值及批次／個別／舊 assignment 來源，兩者皆不採用、不保存、requires_review、阻止完成並提示檢查來源。交換順序／ID 不改結果；驗證 paused assignments、dormant、auxiliary、正式映射均無碰撞值，個別輸入不得繞過，來源修正唯一後才能明確設定。（D4 W2；persistence「高程身分碰撞須全面拒絕採用與保存」）
- [x] 3.8 排除保留 dormant；還原時與最新組歷史比較，不同則保留舊值並 requires_review、阻止完成，明確個別設定或勾選覆蓋才解除。測試同值／無組歷史可恢復，異值不自動選邊，空白 no-op 不解除。（D4；persistence「排除後原樣還原」「還原 dormant 值與最新組歷史不同」）
- [x] 3.9 依 D4 無 key 邊界加入五類角色的空 handles／無 repair key fixture；允許當次 session 明確設定，UI 提示只在本次有效，不保存相關 assignments／dormant／auxiliary／debug snapshot 或正式 Project 暫存高程。測試無 cache 續作／重新辨識後未設定、requires_review、阻止完成且須重設；不以清單 key／ID／index 建新持久身分，空白不解除 review，碰撞不能冒用此例外。（persistence「無 replay key 的構件高程僅當次 session 有效」；center「無 replay key 構件顯示當次有效限制」）

## 4. 正式 Project 資料與保存

- [x] 4.1 在 ProjectDataModel 加入選用三類 metadata 及查詢／staged individual edit service，既有 TABLE_SPECS／rows 不變；測試 constructor、deepcopy、hydrate、無 DXF Project、未知 ID／型別拒絕。（D3／D5；persistence「選用資料」）
- [x] 4.2 在同一次 DXF row mapping outcome 帶出 source→正式 ID mapping，ProjectService stage 同次採用高程；測試首次 Append ID 碰撞保留既有正式值、Replace 淘汰舊正式值、失敗不部分採用。維持完成後禁止再次匯入與續作的既有 guards。（D5；persistence「完成匯入」「完成後不再啟動另一份匯入」）
- [x] 4.3 本次 completed DXF state 保存角撐／托梁高程，新增完成後 Save／Save As／Load regression，證明 auxiliary 可持久化值保留且無 Main 編輯入口；不新增跨匯入批次 history 或 import identity。（D5；persistence「本次 auxiliary 保存」）
- [x] 4.4 Project payload builder／serializer／hydrate 支援 version 1 選用 `member_elevations`，維持 schema 4 與 Review version 2；測試缺區塊及缺 member entry 可開、非法區塊整筆拒絕、其餘 row 驗證不放寬、僅開檔不寫回。（D5；compatibility delta）
- [x] 4.5 逐條對照 D5 W3 整合 Main detail／inline edit、ID rename、add／delete／move、property setters／replace_table／replace_row、CAD add/update、Replace／Append、New／reset／Load 的 metadata lifecycle；測試合法 rename 原子搬值、非法／重複 rename 無副作用、新增未設定、同 member update 保留、delete 後重用 ID 不繼承。Material Spec staging、單一支撐／單一圍令／全域圍令及人工結果 adoption 均保留 metadata，不誤寫成新增 member 路徑。（D5 W3；persistence「生命週期」）
- [x] 4.6 將高程納入既有 stage／commit／projection 及 error rollback 範圍；測試 save failure、hydrate failure 保留原 state，commit 後 projection failure 保留完整新 state並啟用既有 guard。（D3／D5；center「無變更與失敗」）
- [x] 4.7 Save／Save As 在 active editor 提交後且任何 Project／backup／DXF asset 寫入前驗證全部 metadata references；不存在／錯表／歧義 ID 必須拒絕並指出 role／ID，不自動刪除或修復 records。新增非法記憶體引用 regression，驗證 metadata、dirty、舊檔／備份／managed DXF 保留且無新檔。（D5；persistence「存檔前必須驗證高程引用且不得自動刪除」）

## 5. 畫面與完成條件

- [x] 5.1 在 Review 設定列新增「高程」按鈕及四列小視窗，所有開窗一律不勾選，顯示上次套用值，無可設定構件組停用；延伸 `test_dxf_review_settings.py`／layout 測試，確認沒有首次分支、全案共用或圖層設定高程。（D2；center「四組」）
- [x] 5.2 Review 工程資料提供適用構件個別欄位，草稿只由 command 提交；測試各角色與 paired Beam、Column 無欄位、未設定顯示、非法輸入保留原值。（D6；center「個別修改」）
- [x] 5.3 Main 的 Waler／Strut／Brace 工程資訊加入 metadata-backed 高程欄位，接共用 parser、mutation guard、save 前 active-editor commit；測試三類 edit／Save 重開，無新增批次或角撐／托梁編輯入口。（D6；center「完成後只編輯正式三類」）
- [x] 5.4 Review 高程 completion gate 只檢查目前所有未排除適用構件有有效實際高程，移除組套用值／曾批次的條件；測試全部個別設定、四組歷史全空仍可完成，目前構件缺值／dormant requires_review／替代或新 subject 未設定／無 key 重建／identity 碰撞可 Pause／Save 但不能 complete。完全無目前構件可對應的 disabled 舊記錄須保留原因、不列入缺值或 review 阻擋，其他 gates 通過即能完成。原 coordinate／blocking／confirmation gates 保留，高程變更不使確認失效；舊 completed Project 仍可 Open／Save／Solver。（D6；center「完成匯入」「消失構件的停用歷史不阻擋完成」）
- [x] 5.5 驗證純高程 Main edit 只更新 metadata／dirty／顯示，不清 Solver results／cache、不 stale XY binding、不改輸出或算法；更新既有跨組問題文案，明示可設定高程但尚未依高程區分連接，並調整 `test_dxf_waler_level_groups.py` 的文案 assertion、保留診斷 identity／severity／blocking assertions。新增整合回歸並檢查 typed changed-subject 查詢。（D6；center「既有工程判定」「跨組說明區分輸入能力與連接能力」）

## 6. 最終驗證與文件

- [x] 6.1 每組實作後先執行新增 focused tests，再跑相關既有 `test_dxf_waler_level_groups.py`、`test_dxf_review_settings.py`、`test_dxf_review_workflow.py`、`test_dxf_review_confirmation.py`、`test_main_project_editing.py`、`test_project_service.py`、`test_project_persistence.py`、`test_cad_builder_integration.py`、`test_interface_presentation.py`，以及 Solver result adoption 相關的 `test_project_state_transactions.py`、`test_project_results.py`、`test_waler_global_apply.py`、`test_waler_global_persistence.py`、`test_plan_editing.py`，再跑實際 discovery 到的 boundary tests；記錄完整命令與結果，不修改無關已知失敗。（全部 specs；AGENTS testing；D5 W3）
- [x] 6.2 完成跨流程端到端 regression：四組各設值→個別例外→只選一組重刷→Pause／Save→無 cache Resume→完成／Append→Main 個別修改→Save As／Load，另測合法無高程 Project；以值與來源 identity assertions 驗證，不只看畫面文字。（persistence 全部 Requirements）
- [x] 6.3 實作驗證後更新 `docs/DOMAIN.md` 的中心高程名詞、`docs/ARCHITECTURE.md` 的 owner／選用 metadata、`docs/WORKFLOW.md` 的設定／重建／保存；不把高程寫成連接已實作，也不更新未變動 Solver 規則。逐段對照已驗證行為。（proposal Impact；D1～D6）
- [x] 6.4 執行 `openspec validate add-member-center-elevations --strict` 及 openspec-verify-change；逐項對照 proposal scope、全部 scenarios 與實作，交付測試結果、前置依賴狀態及連接／舊版往返限制。未完成 implementation verification 不 sync／archive。（Definition of Done）

## Apply 驗證紀錄（2026-10-18）

使用 `openspec-apply-change`／`openspec-verify-change`；32 項 tasks 完成。使用者於 apply 明確決定「一個專案只匯入一次 DXF」，因此 proposal／design／persistence／本 tasks 已同步取消跨匯入批次封存，COMPLETED guards 維持。新增高程測試位於 `test_member_elevation.py`、`test_dxf_member_elevations.py`、`test_project_member_elevations.py`、`test_member_elevation_workflows.py`；Review UI 行為亦由既有 settings／layout／confirmation tests 覆蓋。

完整命令與結果如下（重複執行的早期 focused runs 不累加為獨立測試數）：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_member_elevation tests.test_dxf_member_elevations tests.test_project_member_elevations tests.test_member_elevation_workflows tests.test_dxf_waler_level_groups tests.test_dxf_review_settings tests.test_dxf_review_layout tests.test_dxf_review_confirmation tests.test_main_project_editing tests.test_project_service tests.test_project_persistence tests.test_cad_builder_integration tests.test_interface_presentation tests.test_project_state_transactions tests.test_project_results tests.test_waler_global_apply tests.test_waler_global_persistence tests.test_plan_editing tests.test_material_spec_settings tests.test_application_domain_boundaries tests.test_dxf_module_boundaries tests.test_presentation_module_boundaries -q
```

結果：505 tests passed（109.793 s）。包含當時 52 項新增高程測試、指定的既有回歸與三組實際 discovery 到的 boundary tests。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_dxf_review_recovery tests.test_dxf_source_exclusion tests.test_dxf_review_workflow -q
```

結果：159 tests passed（295.998 s）。ezdxf 對既有實際 DXF 的 FIELD copy 警告未造成測試失敗。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_dxf_member_elevations tests.test_dxf_corner_brace_repair.CornerBraceRepairWorkflowTests -q
.\.venv\Scripts\python.exe -B -m unittest tests.test_project_member_elevations tests.test_member_elevation_workflows tests.test_project_service -q
.\.venv\Scripts\python.exe -B -m unittest tests.test_member_elevation tests.test_dxf_member_elevations tests.test_project_member_elevations tests.test_member_elevation_workflows -q
```

結果依序為 33、53、54 tests passed。後兩輪涵蓋 hydration 前選用區塊驗證及最終新增的相同 facts 確認延續、第一層復原導致第二層 W2→W3 的來源綁定；52 項新增測試因此增為最終 54 項。人工角撐首次修補依已驗證命令搬到原 replay key、後續續作及原修補的 atomic failure 皆有驗證。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_main_window_layout_smoke -v
openspec validate add-member-center-elevations --strict
```

Tk smoke：1 skipped，環境找不到可用 `init.tcl`，未完成真實 Tk 視覺驗證；未修改環境或降低 assertion。OpenSpec strict validation 通過。11 個受影響 production 模組另已通過 AST parsing。

### Implementation verification

| 面向 | 結果與實作證據 |
| --- | --- |
| 完整性 | 32/32 tasks；19 requirements／73 scenarios 已逐項對照；無未實作 requirement |
| 數值與操作（center 7 項） | Domain parser／formatter；Workflow staged commands／typed snapshot；Dialog 四列與個別欄位；Main 三類欄位及 active-editor commit；獨立完成 gate |
| 保存與生命週期（persistence 10 項） | Review exact-key reconciliation／碰撞與無 key 保護／manual replay；同次正式 ID mapping；ProjectDataModel rename／replace／delete；payload／hydration／pre-write validation；recovery summary |
| Relink 與相容性（2 項） | Exact Relink 保留完整 extension；changed-content 不轉移值；version 1 選用區塊完整驗證；原 schema 4／Review 2／row contract 維持 |
| 一致性 | 符合 D1～D6 與唯一 owner；未新增切段 heuristic；高程不進 signature、Solver input、連接或匯出；COMPLETED 單向流程維持 |
| 限制 | Tk 視覺 smoke 因環境略過；未聲稱填高程可解除 overlap／連接阻擋；不承諾舊版往返保存選用區塊 |

驗證未發現 CRITICAL 實作缺口；唯一環境限制為上述 Tk smoke。前置圖層分組已交付，其回歸通過。未 sync／archive，本 change 保留供審閱。
