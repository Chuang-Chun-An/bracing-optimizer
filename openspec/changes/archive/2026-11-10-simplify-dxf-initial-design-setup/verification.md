# Implementation Verification：simplify-dxf-initial-design-setup

## 閱讀導航

- **P0 現在必讀**：本檔「狀態」「驗收結果」「限制」。長的 scenario 索引可先跳過。
- **P1 Review 前閱讀**：下方測試代號與 requirement 對照；`design.md` D1～D7、`tasks.md`。
- **P2 需要時再讀**：最末逐項 scenario 索引；`tmp/simplify-dxf-initial-design-setup/` 原始 logs、快照對照與 patch。

## 狀態

**實作與驗證完成；本次已發現的相關失敗均已修正並重跑通過。完整套件有已證明既有的失敗，詳列如下，不宣稱全套通過。**

| 面向 | 核對結果 |
| --- | --- |
| Completeness | 25／25 tasks；八份 delta specs，20 個正式 Requirement headings、112 個 scenarios 已建立對照 |
| Correctness | 初始化／分區／判側隔離／確認與保存 focused 驗證通過；完整 3,442 項已執行，失敗分類與最後差異重跑證據見下方 |
| Coherence | D1～D7 與既有責任分工一致；沒有 Domain／Solver 規則變更 |

## 驗收結果

- Y1A：4 Waler／15 Strut；S1～S15 均正式 W3→W2，方向 `(0,1)`、排序 S15…S1；同一正常初始支撐區，不依賴 topology-missing heuristic。
- 型式材料全空；來源材料判讀／寬度／provenance 在 Review 工程資訊保留。HATCH RC 與一般 350 mm 的原生 GUI 驗證通過，沒有新預設提示。
- 兩層來源：第二層 100 mm，其餘 0 mm；同 XY 跨高程判側不搶正式端點，不進 CandidatePoint 採用；正式 Waler input 只有第一層有支撐 forbidden point，第二層為空。
- D4：可靠 pair 優先，缺拓樸只用全組 5°、common／row direction、unit projection；1 mm tie、方向鏈與 competing assignment 保守各自成區。沒有新增 gap／距離／長度／縱向重疊門檻，accepted shared lanes 不拆。
- 原子性：辨識、初始化、分區與材料投影失敗、精確 subject 碰撞、revision／fingerprint 過期均不發布私有副本；後出現 Beam 做有界補齊，發布後 bootstrap context 清除。
- 續作：人工改材料／名稱／高程／歸屬／清空、舊 paused 缺值、requires_review、排除還原、split／double 精確子身分及新增 live 集合有對應保護測試；沒有新增保存欄位或版本。
- D7：52 個 Y1A 角撐各自確認後不再互覆；全部必要構件未確認數為 0，same-fingerprint 記憶體與無快取磁碟 Resume 均保留，Project 交接與載入一致。舊 root 不擴散到 siblings，真正 subject 碰撞或來源與投影 subject 不一致不採用確認。
- Y1A SHA-256：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`；原始素材未修改。

## 測試代號

- **T1**：`tests/test_dxf_initial_design_settings.py`（Workflow／SourcePolicy／Lifecycle／PlanarSideAuthority）；包含正式 Y1A 交接載入、精確子身分、atomic failure injection、stale、collision、late auxiliary、Append／Replace。
- **T2**：`tests/test_dxf_initial_support_zoning.py`、`test_dxf_initial_zoning.py`；涵蓋 A～H、5.000／5.001°、1.000／1.001 mm、0／4／8°、重排／改號／反向、mode／shared 保護。
- **T3**：`tests/test_dxf_waler_contact_face_recognition.py`、`test_dxf_elevation_relations.py`、`test_double_waler_contacts.py`；配合 T1 跨高程 query 的 direct／extension／finite／reversal、formal-port 否定及真正 forbidden points assertions。
- **T4**：`tests/test_dxf_member_elevations.py`、`test_dxf_elevation_sources.py`、`test_dxf_waler_level_groups.py` 等既有單位、用途／來源隔離與高程回歸。
- **T5**：`tests/test_dxf_member_design.py`、`test_member_design_roundtrip.py`、`test_project_service.py`、`test_project_persistence.py`、Review recovery／workflow suites；保留原交接、取消、失敗回滾及成果 lifecycle。
- **T6**：`tests/test_dxf_initial_design_gui.py`、`test_member_design_settings_gui.py`、`test_member_design_preview_gui.py`、`test_dxf_elevation_review_refresh.py`；原生 Tk 顯示、編輯、取消、續作，未改 completion gate 為預設豁免。
- **T7**：`tests/test_support_adjacency_geometry.py`、`test_support_adjacency_phase2.py`；Domain／Solver 原工程 contract 維持。
- **T8**：`tests/test_dxf_review_confirmation.py`、`test_dxf_corner_brace_repair.py::CornerBraceConfirmationIdentityTests`；既有六種角色、paired joist、CornerBrace source isolation／簽章失效及新增精確確認。

## 執行紀錄

- `focused-final.log`：88 項通過。
- `final-affected.log`：129 項，0 failures／1 error；唯一 error 為既有 tmp probe BOM 的 repository AST 掃描，詳見限制。
- `final-delta.log`：最後差異的 core／Y1A／分區／確認驗證，70 項通過（完整回歸起跑後的最後差異另由此 focused run 檢核）。
- 原生 GUI：初始工程資訊 2 項通過；更新後高程 Review refresh 3 項通過；設計設定與 Preview 的既有原生驗證見 logs。早期失敗 log 保留，不冒充最終通過結果。
- `full.log`／`full-summary.json`：完整 `unittest discover -s tests` 共 3,442 項，原始結果 13 failures（含 7 個同方法 subtests）／2 errors／1 skip。最後載入後差異以 focused 重跑驗證，未回寫原紀錄。唯一 skip 為缺少既有 `source_配置標註.dxf` fixture。
- `openspec validate simplify-dxf-initial-design-setup --strict` 已通過；這只證明 artifacts 格式，不替代功能測試。

- lifecycle-final.log：Project service／persistence、設定交接、Review recovery／confirmation 共 155 項通過。

- `y1a-disk-resume-final.log`：Y1A 無快取磁碟辨識、全部確認、設定及交接載入 1 項通過。

- unassigned-source-final.log：4 項通過；先驗證新 v2 初值，再明確清空，保留原去重／來源保護／回滾／續作檢查。
- level-groups-final.log：22 項通過；保留所有 recovery 待確認與零連接／零確認復活檢查，幾何未改變案例改驗正常匹配路徑。
- `source-info-compat-final.log`：3 項通過；缺少新 runtime 來源材料欄位的既有物件仍可顯示工程資訊，原設計材料／寬度比較 assertions 保留，另涵蓋新來源資訊與 0.100 m 顯示。

## 完整回歸的失敗分類

完整回歸在最後幾項修正前已載入模組，因此原始 log 保留當時結果；以下 focused 重跑才代表這些最後差異的修正結果，不回寫原 log，也不將全套描述為全綠。

| 原始回歸項目 | 分類與後續證據 |
| --- | --- |
| CornerBrace confirmation source isolation | 本次修正；`final-delta.log` 通過，精確 subject 必須匹配來源，其他角色原簽章不變 |
| Y1A unset／Pause／clear／Resume | 新 v2 契約更新；`unassigned-source-final.log` 4 項通過，先驗初值，再明確清空以保留原 missing 行為檢查 |
| 第二組圍令 changed-fingerprint recovery | D3 判側後幾何不變的正常匹配路徑；`level-groups-final.log` 22 項通過，requires_review／零連接／不復活確認仍驗證 |
| Review engineering material／width GUI | 本次相容性修正；`source-info-compat-final.log` 3 項通過，缺 runtime 欄位的既有物件可正常顯示 |
| Y05 三個既有 Waler 顯示編號預期 | apply 前快照同樣失敗；未修改該測試或既有編號規則 |
| WalerForbiddenPointAdoptionTests 的 invalid-producer error 訊息 | 同一方法 7 個 subtests；`baseline-forbidden-confirmed.log` 全部重現，原子拒絕仍成立，但先被完整集合 gate 擋住；未修改此測試或採用規則 |
| repository AST boundary | 既有 tmp probe 的 BOM，保留原 error；補充 runtime audit 不替代原測試 |

## 限制與優先級

- **CRITICAL**：無本次 change 未解項目。完整測試套件仍非全綠，不等於可宣稱整個 repository 無問題。
- **WARNING**：既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 UTF-8 BOM 使 repository-wide AST test 報 U+FEFF。沒有修改 probe、assertion 或忽略錯誤；其餘 focused boundary 檢查通過。補充唯讀 runtime AST audit：200 個 production Python files、零 package-root import offenders；此 audit 不冒充原 test 通過。
- **WARNING**：Y05 三項舊顯示 Waler 編號預期失敗；三項均已用 apply 前唯讀快照重現（`baseline-confirmed.log`、`baseline-extra-confirmed.log`）。
- **WARNING**：圍令 invalid-producer 採用測試有 7 個子案例錯誤訊息預期差異，apply 前快照全部重現；詳見 `baseline-forbidden-confirmed.log`。
- 原始 15 個 failure／error entries 中，本次相關 4 項已經修正並重跑通過；剩餘 10 個 assertion failures（4 個 test methods）及 1 個 AST error 均屬上述既有問題，未忽略或降低 assertions。
- 沒有同步 main specs、archive 或 commit。沒有修改 Solver 演算法、scoring、材料比例、搜尋、Jack／Shim／RequiredJoint 或 schema；既有使用者工作區其他修改保留。

## Requirement 對照

| Capability／Requirement | 實作證據（相對 repository） | 測試 |
| --- | --- | --- |
| dxf-review-initial-design-settings／新 v2 DXF 來源必須在辨識前取得初始高程 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／初始分區與空材料型式必須成為一般設定 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／圖面判讀與實際設計材料必須分離 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／預設資料不得增加匯入例外或特殊提醒 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／初始化不得覆蓋已接受來源與人工設定 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／初始化與正式交接必須原子且可重現 | `initial_design_settings.py:24/55；review_workflow.py:1229；member_design_projection.py:35` | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings／同來源正式角撐確認不得互相覆蓋 | `review_confirmation.py:66；validation.py:build_review_items；models.py:ReviewItem` | T8、T1 |
| dxf-waler-contact-face-recognition／接觸面選擇必須先建立 member-to-Waler 關係 | `waler_contact_face.py:1646；recognition.py；double_waler_contact_refresh.py` | T3 |
| dxf-waler-contact-face-recognition／支撐側必須由 member 軸線朝構件本體的方向判定 | `waler_contact_face.py:1646；recognition.py；double_waler_contact_refresh.py` | T3 |
| dxf-waler-contact-face-recognition／下游正式幾何與診斷必須使用同一接觸面 truth | `waler_contact_face.py:1646；recognition.py；double_waler_contact_refresh.py` | T3 |
| dxf-waler-level-groups／圍令用途必須區分同一支撐層內的兩組 | `layer_roles.py（既有）；initial_design_settings.py:24；importer.py` | T1、T3、T4 |
| dxf-waler-level-groups／兩組必須共用既有辨識與材料規則 | `layer_roles.py（既有）；initial_design_settings.py:24；importer.py` | T1、T3、T4 |
| dxf-waler-level-groups／分組不得改寫正式 Project 與 Solver 契約 | `layer_roles.py（既有）；initial_design_settings.py:24；importer.py` | T1、T3、T4 |
| member-center-elevations／中心高程數值必須有明確單位與未設定語意 | `elevation_context.py:reading；initial_design_settings.py:55；review_workflow.py:_rebuild_derived_state` | T1、T4、T5 |
| member-elevation-connections／同高程是必要條件而非連接保證 | `waler_contact_face.py:1646；elevation_relations.py（正式 gate 保留）；WalerInputBuilder（未修改）` | T1、T3、T4 |
| member-elevation-connections／正式候選與平面判側證據必須分開 | `waler_contact_face.py:1646；elevation_relations.py（正式 gate 保留）；WalerInputBuilder（未修改）` | T1、T3、T4 |
| support-adjacency／v2 DXF 新匯入支撐必須建立可編輯初始分區 | `initial_support_zoning.py:78/118/147；domain/support_adjacency.py（未修改）` | T1、T2、T7 |
| support-design-zone-settings／分區與型式必須有明確關係 | `initial_design_settings.py:55；member_design_projection.py:35；main.py:8433；support_design_import.py（原交接）` | T1、T5、T6 |
| support-design-zone-settings／Review 設定必須隨正式匯入交接 | `initial_design_settings.py:55；member_design_projection.py:35；main.py:8433；support_design_import.py（原交接）` | T1、T5、T6 |
| dxf-corner-brace-repair-tool／修補決策必須可追溯且安全重播 | `review_confirmation.py:66；validation.py:build_review_items`；repair／replay 原工程條件未修改 | T8、T5 |

## D4 Case A～H

| Case | 預期／結果 | 證據 |
| --- | --- | --- |
| A 同 pair | 通過全組方向／排序後同區 | T2 formal_same_pair；T1 Y1A |
| B 不同 pair | 分區，不猜 chain 等價 | T2 different_formal_subjects |
| C 無拓樸但排序唯一 | 全組資格成立可同區 | T2 missing_topology_unique_order |
| D 距離很遠 | 不因遠拆；無 proximity policy | T2 同上（含 1e9 位移、長短與錯開） |
| E projection tie | 獨立 units，不硬排或猜另一 anchor | T2 projection_tie、tie_is_ambiguity |
| F 0／4／8° | 三個 singleton units，所有排列一致 | T2 direction_chain |
| G 孤立支撐 | 正常獨立區 | T2 single_unit；T1 all_role_settings |
| H 正式雙路 | 不可拆 unit，lane midpoint 平均；pending 不提升 | T2 accepted_shared、T2 mode ingress tests |

## Scenario 索引（P2）

每個 scenario 都沿上述 requirement 的同一實作邊界核對；測試代號可含多個互補 assertions，不代表每一 scenario 都有獨立同名測試。此索引保留全部正式 headings，包含沿用舊 contract 的情境。

| Capability | Scenario | 測試證據組 |
| --- | --- | --- |
| dxf-review-initial-design-settings | Y1A 新模式直接辨識 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 第二層單獨成區 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 型式存在而材料空白 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 自動名稱避開既有資料 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 圖面為 350 mm 但設計未選料 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 保留預設即可完成 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 真正沒有接觸側證據 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 人工改值與清空後重辨識 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 舊 paused Review 的缺值 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 中途失敗與重試 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 附加保存後重開 | T1、T2、T5、T6、T8 |
| dxf-review-initial-design-settings | 同來源兩個角撐分別確認 | T8、T1 |
| dxf-review-initial-design-settings | 舊確認不可擴散 | T8、T1 |
| dxf-review-initial-design-settings | 精確確認延續與失效 | T8、T1 |
| dxf-waler-contact-face-recognition | BIM Strut 保留已選 Waler identity | T3 |
| dxf-waler-contact-face-recognition | 鄰近 Waler 不因接觸面決策被合併 | T3 |
| dxf-waler-contact-face-recognition | Terminal-to-Waler 關係不唯一 | T3 |
| dxf-waler-contact-face-recognition | Side-only evidence 不建立正式連接 | T3 |
| dxf-waler-contact-face-recognition | 雙圍令限定行為 | T3 |
| dxf-waler-contact-face-recognition | 異高程判側候選不增加正式競爭 | T3 |
| dxf-waler-contact-face-recognition | Endpoint 已投影到 Waler reference axis | T3 |
| dxf-waler-contact-face-recognition | Member start/end 反轉 | T3 |
| dxf-waler-contact-face-recognition | 無關構件不影響 Waler | T3 |
| dxf-waler-contact-face-recognition | 同一 terminal 對兩支候選 Waler 提供同側方向 | T3 |
| dxf-waler-contact-face-recognition | 退化方向不得作為 side evidence | T3 |
| dxf-waler-contact-face-recognition | 第二層以第一層支撐選實體外緣 | T3 |
| dxf-waler-contact-face-recognition | 不分高程仍有衝突或沒有證據 | T3 |
| dxf-waler-contact-face-recognition | Contextual Strut endpoint 使用最終表面 | T3 |
| dxf-waler-contact-face-recognition | 接觸面失敗不提交 Project | T3 |
| dxf-waler-contact-face-recognition | 高程變更重驗關係而不創造副作用 | T3 |
| dxf-waler-level-groups | 同時指定兩組 | T1、T3、T4 |
| dxf-waler-level-groups | 只使用第二層 | T1、T3、T4 |
| dxf-waler-level-groups | 同組有多個來源圖層 | T1、T3、T4 |
| dxf-waler-level-groups | 第二層初值與後續改派 | T1、T3、T4 |
| dxf-waler-level-groups | 第二層 HATCH 維持 RC | T1、T3、T4 |
| dxf-waler-level-groups | 同組可混合材料 | T1、T3、T4 |
| dxf-waler-level-groups | 人工修改第二層材料 | T1、T3、T4 |
| dxf-waler-level-groups | 分組不改變幾何門檻 | T1、T3、T4 |
| dxf-waler-level-groups | 分組隨 DXF state 保存但不增加輸入欄位 | T1、T3、T4 |
| dxf-waler-level-groups | 手動專案保持可用 | T1、T3、T4 |
| dxf-waler-level-groups | 原案例結果不因改名而改變 | T1、T3、T4 |
| member-center-elevations | 正負零與精度 | T1、T4、T5 |
| member-center-elevations | 清空分區高程與新建 | T1、T4、T5 |
| member-center-elevations | 個別欄位空白提交不變更 | T1、T4、T5 |
| member-center-elevations | 正負與零都可設定 | T1、T4、T5 |
| member-center-elevations | 精度不可被靜默捨入 | T1、T4、T5 |
| member-center-elevations | 局部座標與中間柱 | T1、T4、T5 |
| member-center-elevations | 初次 0 與第二層 100 是有效資料 | T1、T4、T5 |
| member-center-elevations | 已有缺值不初始化 | T1、T4、T5 |
| member-elevation-connections | 完全相等與一毫米差 | T1、T3、T4 |
| member-elevation-connections | 同高程但幾何不成立 | T1、T3、T4 |
| member-elevation-connections | 雙方缺值 | T1、T3、T4 |
| member-elevation-connections | 判側成功仍不是跨高程連接 | T1、T3、T4 |
| member-elevation-connections | 排除其他平面後唯一 | T1、T3、T4 |
| member-elevation-connections | 同平面仍兩解 | T1、T3、T4 |
| member-elevation-connections | 側向幾何相同但高程不同 | T1、T3、T4 |
| member-elevation-connections | 其他高程不能搶走既有正式身分 | T1、T3、T4 |
| support-adjacency | 初次 Replace 已有分區 | T1、T2、T7 |
| support-adjacency | 長短及縱向錯開仍可同區 | T1、T2、T7 |
| support-adjacency | 角度及投影邊界 | T1、T2、T7 |
| support-adjacency | 不同排與不確定歸屬 | T1、T2、T7 |
| support-adjacency | 沒有 topology 但完整幾何集合唯一 | T1、T2、T7 |
| support-adjacency | 兩群很遠仍不以距離拆分 | T1、T2、T7 |
| support-adjacency | Projection tie 不以縱向位置解開 | T1、T2、T7 |
| support-adjacency | 方向鏈無唯一分組時各自成區 | T1、T2、T7 |
| support-adjacency | 判側證據不得成為分區 topology | T1、T2、T7 |
| support-adjacency | Y1A 由可靠正式 pair 直接分區 | T1、T2、T7 |
| support-adjacency | 雙路與孤立支撐 | T1、T2、T7 |
| support-adjacency | 重排與端點反向 | T1、T2、T7 |
| support-adjacency | Append 與人工修改 | T1、T2、T7 |
| support-adjacency | 非新模式保持未分區 | T1、T2、T7 |
| support-adjacency | 完成匯入仍不自動分區 | T1、T2、T7 |
| support-adjacency | Append 保留舊分組 | T1、T2、T7 |
| support-adjacency | 雙路關係保留但分區不猜測 | T1、T2、T7 |
| support-adjacency | 未分組不阻擋已分組求解 | T1、T2、T7 |
| support-design-zone-settings | 一區各類材料不同但同高程 | T1、T5、T6 |
| support-design-zone-settings | 多區共用型式 | T1、T5、T6 |
| support-design-zone-settings | 沒有斜撐的區與未完成設定 | T1、T5、T6 |
| support-design-zone-settings | 選錯種類與多重歸屬 | T1、T5、T6 |
| support-design-zone-settings | 空白材料與空型式不同 | T1、T5、T6 |
| support-design-zone-settings | 多區使用同一型式仍分別計算 | T1、T5、T6 |
| support-design-zone-settings | 不同編號同規格型式仍可區別 | T1、T5、T6 |
| support-design-zone-settings | 材料留白不同於尚未選型式 | T1、T5、T6 |
| support-design-zone-settings | 預設資料可直接編輯 | T1、T5、T6 |
| support-design-zone-settings | 正式重新編號及輔助對映 | T1、T5、T6 |
| support-design-zone-settings | 未分區先暫停 | T1、T5、T6 |
| support-design-zone-settings | 暫停後恢復分區 | T1、T5、T6 |
| support-design-zone-settings | 正式 ID 重新編號仍正確帶入 | T1、T5、T6 |
| support-design-zone-settings | 子視窗確定後取消整次匯入 | T1、T5、T6 |
| support-design-zone-settings | 保留空材料初始型式完成交接 | T1、T5、T6 |
| dxf-corner-brace-repair-tool | 相同來源安全重播 | T8、T5 |
| dxf-corner-brace-repair-tool | 顯示 member ID 重編但 stable reference 未變 | T8、T5 |
| dxf-corner-brace-repair-tool | Target顯示編號位移但source identity未變 | T8、T5 |
| dxf-corner-brace-repair-tool | Target source identity缺失或不唯一 | T8、T5 |
| dxf-corner-brace-repair-tool | CornerBrace confirmation只發生顯示編號位移 | T8、T5 |
| dxf-corner-brace-repair-tool | CornerBrace confirmation的工程內容改變 | T8、T5 |
| dxf-corner-brace-repair-tool | Preferred repaired ID衝突 | T8、T5 |
| dxf-corner-brace-repair-tool | S14 target實體與顯示編號基準 | T8、T5 |
| dxf-corner-brace-repair-tool | Stable reference 無匹配 | T8、T5 |
| dxf-corner-brace-repair-tool | Stable reference 匹配不唯一 | T8、T5 |
| dxf-corner-brace-repair-tool | Stable reference 對齊後工程輸入改變 | T8、T5 |
| dxf-corner-brace-repair-tool | Body relationship selection 保存不含 template | T8、T5 |
| dxf-corner-brace-repair-tool | Body relationship selection 安全重播 | T8、T5 |
| dxf-corner-brace-repair-tool | exact target source identity 不再唯一 | T8、T5 |
| dxf-corner-brace-repair-tool | 參考角撐後續改變 | T8、T5 |
| dxf-corner-brace-repair-tool | Local transfer 無法重建相同工程線 | T8、T5 |
| dxf-corner-brace-repair-tool | Legacy version 2 repair payload | T8、T5 |
| dxf-corner-brace-repair-tool | Resume 後只剩 repaired references | T8、T5 |
| dxf-corner-brace-repair-tool | Changed-content recovery 不因 stable reference match 恢復 repair | T8、T5 |
| dxf-corner-brace-repair-tool | 同一來源多個正式角撐各自確認 | T8、T5 |
| dxf-corner-brace-repair-tool | 舊 root 確認不得擴散 | T8、T5 |
| dxf-corner-brace-repair-tool | 精確確認碰撞與來源失配 | T8、T5 |
