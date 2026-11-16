# 統一分區、型式與高程的實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「In Scope／Out of Scope」、[design.md](design.md) D1／D5、本頁「實作前閱讀」。此清單依下列勾選記錄實作進度，不代表規劃文件仍缺漏。
- **P1 實作前閱讀**：依下表讀各組對應 Decision／Requirement；每組先完成緊鄰測試再往後，不需每次重讀全部 specs。
- **P2 需要時再讀**：第 6／7 組才深入舊版 codec、第三版 fixtures 與原成果適配；第 8 組再看完整回歸。可先跳過 Solver 搜尋演算法、未合入切割／雙圍令功能。

## 實作前閱讀

所有組共讀 proposal「不變事項」，不更動工程數值、評分、候選數、beam width、seed、搜尋階段或採購政策。以下規格簡稱只為任務導航，連結皆指本 change delta：

- **設定規格**：[support-design-zone-settings](specs/support-design-zone-settings/spec.md)。
- **高程規格**：[member-center-elevations](specs/member-center-elevations/spec.md)。
- **輔助規格**：[auxiliary-design-members](specs/auxiliary-design-members/spec.md)。
- **保存規格**：[member-elevation-persistence](specs/member-elevation-persistence/spec.md)。
- **連接規格**：[member-elevation-connections](specs/member-elevation-connections/spec.md)。
- **相容規格**：[project-schema-compatibility](specs/project-schema-compatibility/spec.md)。
- **驗證規格**：[main-project-validation](specs/main-project-validation/spec.md)。

| 任務組 | Proposal 範圍 | Design | 本組先讀的 Requirements |
|---|---|---|---|
| 1 設定模型／材料 | 四類唯一歸屬、五種類型式 | D1／D2 | 設定「分區與型式必須有明確關係」「型式識別碼必須可由使用者設定並同步引用」；高程「中心高程數值必須有明確單位與未設定語意」 |
| 2 輔助身分／來源 | 最小托梁／角撐清冊 | D3 | 輔助全部四條；保存「實際高程須有唯一來源並與批次歷史分開」 |
| 3 Project 交易／驗證 | 同一解析來源、pending | D1／D4／D5 | 設定完整草稿／材料來源／成果；驗證兩條；連接跨區條款 |
| 4 Review／正式交接 | 獨立 owner、資格／重建 | D3～D6 | 設定加入資格／交接／附加取代；高程完成門檻；保存來源生命週期 |
| 5 三頁介面 | 移除獨立高程、集中設定 | D2／D5 | 設定左右清單／接續焦點／改號／寬度；高程個別入口；輔助關聯顯示 |
| 6 保存相容 | schema6 與舊格式可讀 | D6 | 相容版本／保存／往返／來源驗證；保存四條 |
| 7 舊案整理 | 明確可取消轉換 | D7 | 相容「缺設定區塊的專案必須保留 legacy 編輯模式」「舊設定必須經可取消草稿明確轉入新模式」 |
| 8 整合／交付 | 工程規則與範圍不擴張 | D8／Architecture Alignment | 全部 scenario 清單及 proposal Out of Scope；只按驗證矩陣擴大回歸 |

## 1. 不可變設定、共同解析與材料引用

- [x] 1.1 擴充 `domain/support_design.py` 或同責任小模組，實作設定 v2、五類 form、四槽 zone、typed assignments 及 beam settings，保留 v1 codec；依設定規格驗證一構件一區、同型式多區、空區／空槽／空材料、錯 role、重複 id 與非法引用，延伸 `tests/test_support_design_settings.py`。
- [x] 1.2 實作純有效設計 resolver 與 type hints，分區高程／托梁高程為權威，未分區不 fallback 個別值；延伸 `tests/test_member_elevation.py`／設定測試，驗證 ±值、0、None、精度／bool／非有限值及跨區共用型式不同高程（高程數值條款、D1）。
- [x] 1.3 擴充型式改號／引用刪除／種類保護，維持全清冊識別碼唯一及純改號等價判斷；延伸 `tests/test_support_design_form_ids.py`，覆蓋四槽與托梁引用同步、錯種類、仍被引用不能刪、改回 no-op（設定改號條款）。
- [x] 1.4 擴充 `application/material_spec_editing.py` 引用摘要與材料定義五用途，保留庫存／採購兩用途原政策；延伸 `tests/test_material_spec_editing.py`、`test_material_spec_settings.py`，驗證材料改名同步、被引用用途變更／刪除拒絕、同 Spec 異 Usage 不誤合併（D2、設定材料來源）。

## 2. 最小輔助清冊與既有來源投影

- [x] 2.1 在 Application 定義 `auxiliary_design_members` v1 的最小身分與驗證，與 `engineering_constraints.py` source key 一對一綁定，不引入 DXF model 依賴；新增輔助設定測試，覆蓋單一 Beam 服務兩區、角撐歸區、角色／來源／重複 ID 拒絕（輔助身分條款、D3）。
- [x] 2.2 擴充來源 format 2 與 `dxf_import/constraint_sources.py`／正式 port，保存全部可靠正式 Beam／CornerBrace facts，含無 active contribution／無成果／Brace-only；延伸 `tests/test_dxf_constraint_sources.py`、`test_engineering_constraint_sources.py`，驗證來源不遺失、未設定高程可表達、v1 codec 保持、nullable 不當零（輔助保存、相容來源條款）。
- [x] 2.3 將 `engineering_constraint_projection.py` 的有效高程接共同 resolver，原幾何／station／paired Beam qualification／host 選擇不變；延伸 `tests/test_engineering_constraint_projection.py`，覆蓋改高程失配只撤有效 contribution、人工 scalar／人工取代保留、無來源不造構件（輔助條件條款）。
- [x] 2.4 提供唯讀輔助關聯投影，列出有效支撐／Brace 接觸、所屬區、高程及可定位失效關聯，不存服務區副本；以 `tests/test_dxf_beam_brace_contacts.py` 及新增 Application 測試驗證 Brace-only 不產生 Strut station、跨區不複製身分（輔助關聯條款）。

## 3. Project 完整交易與計算準備

- [x] 3.1 擴充 `ProjectDataModel` 與 `support_design_editing.py` 完整 baseline／staging，原子採用 v2、rows 投影、高程 map、輔助來源及 results；延伸 `tests/test_support_design_editing.py`、`test_elevation_edit_transactions.py`，驗證跨三頁取消／stale／非法／no-op 無部分修改（設定完整草稿、D5）。
- [x] 3.2 將新建／CAD update／ID rename／delete／row replace 與單筆分區下拉接同一 typed 歸屬交易，v2 新建未分區無高程，拒絕個別材料／高程覆寫；延伸 `tests/test_support_design_runtime.py`、`test_project_member_elevations.py` 與原 CAD 交易測試，覆蓋 ID 重用／排序／ACK 邊界及舊模式不補舊缺值（保存生命週期）。
- [x] 3.3 將實質設定變更接 `history_input_changes.py`／既有 result staging，保留全部排列／批次／選用／人工來源／時間並 pending；延伸 `tests/test_support_design_result_changes.py`、`test_history_input_changes.py`，用 spy 驗證 mutation 不呼叫 evaluator／搜尋、不拆容器，純改號保留有效 proof／cache、原 pending 不升級（設定成果／改號條款）。
- [x] 3.4 擴充共同 validation／readiness 與 builders adapter，區分全案缺高程工程 error 與本次型式／方向／料長準備，含 Support 端點 Waler 型式依賴及由目前 assignments 推導 SharedLayoutGroup members 同一有效分區資格；延伸 `tests/test_project_solver_readiness.py`、`test_elevation_calculation_gates.py`、`test_solver_input_builder.py`，驗證同區且其他條件通過、跨區可保存但相關雙路計算／採用拒絕、同高程不同區仍拒絕、修正同區後 current validation 恢復且不需重配對，並保留原無關準備問題不擴大／cache 不繞過基本 gate；不新增 group authority 或持久失效旗標（驗證規格、連接規格四個雙路 scenarios、D4）。
- [x] 3.5 將 Main 指定關係及統一結果驗證接當前解析值，跨區不要求同 owner、改 A 不拖動 B／Beam；延伸 `tests/test_project_elevation_connections.py`、`test_support_design_integration.py` 及結果驗證測試，確認失配定位 IDs／分區／兩側高程、歷史保留，結果驗證仍可完成不相依範圍（連接跨區、輔助關聯條款）。

## 4. Live Review 原子設定與正式交接

- [x] 4.1 擴充 `dxf_import/design_zones.py` source-bound 四類 assignments／托梁設定及加入資格，分開可修正設定診斷與幾何／來源 blocker；延伸 `tests/test_dxf_review_design_zones.py`，覆蓋缺高程仍可設定、warning／未確認可加入、候選／碰撞／排除拒絕、無關錯誤不擴大（設定加入資格）。
- [x] 4.2 合成 `review_workflow.py` 設定及高程 stage／重辨識／人工 replay／確認重驗，全部成功後一次 commit revision，不串兩次正式提交；延伸 `tests/test_dxf_elevation_review_refresh.py`、`test_dxf_review_workflow.py`，注入失敗驗證清冊／高程／關聯／確認／dirty 全保留（D5、高程失敗條款）。
- [x] 4.3 更新 fresh v2 初始化、來源 replay、Pause／Resume 及 changed-content 恢復，保持原高程隔離／唯一來源／requires_review 保護；延伸 `tests/test_dxf_member_elevations.py`、`test_dxf_elevation_sources.py`、`test_dxf_review_recovery.py`，驗證不補零、同顯示 ID 不繼承、缺 key／碰撞不藉分區繞過（連接來源條款、保存生命週期）。
- [x] 4.4 更新完成匯入檢查及定位：一般構件需要有效分區高程、托梁獨立高程，型式可未完成，Pause／Save 允許未設定；延伸 `tests/test_dxf_review_application.py`、`test_member_elevation_workflows.py`，覆蓋無某類構件、缺分區、型式空槽、人工確認／幾何 blocker 不放寬（高程完成條款）。
- [x] 4.5 擴充 `ProjectService`／`support_design_import.py`／DXF builder 的一次性 role mapping port，含 auxiliary source／id、附加／取代與全引用採用；延伸 `tests/test_support_design_roundtrip.py`、`test_project_member_elevations.py`，驗證全清冊型式碼碰撞拒絕、區名碰撞拒絕、內部 ID 正確重配、取消／stale 不部分採用、completed 不重開（設定交接兩條）。

## 5. 共用介面與編輯入口

- [x] 5.1 擴充 `support_design_settings_dialog.py` context／三頁草稿，新增區高程與四槽、種類篩選及托梁頁，保留同窗新增／刪除／搜尋／多選箭頭；延伸 `tests/test_support_design_settings_gui.py`，驗證一區無斜撐可留白、型式頁不收構件、托梁不出現在分區搬移清單（設定左右清單、D2）。
- [x] 5.2 保留改號錯誤可修正與來源清單接續焦點／捲動，新增種類切換不串選取；延伸 `tests/test_support_design_form_ids.py`、GUI 測試，覆蓋多選首位置、尾列、搬空、搜尋下接續、無選取／拒絕、目的側不自動選，並確認 Main／Review 只搬明確選取的雙路成員、partner 不跟隨、單支搬移不被阻止、group／pair origin 保留、可提交保存跨區設定，不新增配對搬移對話框（設定改號／接續／只移動雙路其中一支條款）。
- [x] 5.3 在 `dxf_import/dialog.py` 移除獨立高程按鈕／四組視窗與正常命令入口，將未設定／失配提示導向共用設定；在 Main 三類工程上下文提供同一入口，保留草稿三選守衛與 Solver 限制；延伸 `tests/test_support_design_entry_gui.py`、`test_dxf_elevation_editing_gui.py`，確認無停用占位／舊批次旁路且兩 owner 隔離（高程移除條款）。
- [x] 5.4 將 v2 Main／Review 一般構件材料／高程改唯讀、顯示來源分區／型式，托梁關聯呈現有效與待處理對象及雙側高程；延伸 `tests/test_support_design_runtime.py` 與 GUI 測試，驗證個別命令拒絕、Beam 跨兩區只一列、舊模式原個別入口不抹值（高程個別入口、輔助關聯）。
- [x] 5.5 接入五用途材料定義選項及所有型式引用摘要，維持庫存用途原選項與支撐寬差 >1 mm 黃警告；延伸材料 GUI／`tests/test_support_design_integration.py`，驗證 1／1.1 mm、無來源顯示、三類新材料不產生採購 rows 或搜尋（設定寬度、D2）。

## 6. schema 6 與可靠保存

- [x] 6.1 在 `project_persistence.py`／`ProjectService` 加入 schema 6 與 settings v2／auxiliary v1／sources v2 codec，保留 result format／input row shape／Review 外層版本；延伸 `tests/test_support_design_roundtrip.py`、`test_schema3_project_loading.py`，驗證 3／4／5 可讀、未來／bool 版本拒絕、新設定不寫舊標籤（相容版本條款）。
- [x] 6.2 在 hydration 及任何檔案寫入前驗證完整 typed refs、材料用途、來源清冊一對一及 canonical 投影一致；延伸保存／來源測試，覆蓋錯 role、同構件多區、dangling ref、投影漂移、None 與非法型別區分，不 silent prune／repair（相容往返／來源條款）。
- [x] 6.3 完成 schema 6 的無成果／無 contribution 輔助身分、空區／未用型式／未設定及 paused Review 往返；延伸 `tests/test_project_member_elevations.py`、`test_dxf_review_recovery.py`，確認 Main 修改不被 completed snapshot 蓋回、不依顯示碼重猜（保存真相／交接條款）。
- [x] 6.4 驗證 Open 不 dirty／不改來源檔、舊模式普通 Save 不啟用 v2、Save As／備份／temporary／atomic replace 保護；在原 Project persistence 測試注入驗證及檔案失敗，確認正式 JSON／資產與 dirty 保持（相容成功保存條款）。

## 7. 第三版及既有模式的明確整理

- [x] 7.1 建立小型 Application 轉換草稿 adapter，僅由使用者開新設定啟動；原 Zoning／可確定材料帶入候選、型式碼可編輯且不碰撞、空高程不猜零，Waler／Brace owner 不依連接猜；以既有 schema3 fixtures 延伸測試，驗證開草稿不改正式模式／資料／dirty（相容舊設定轉換、D7）。
- [x] 7.2 提供逐構件材料／高程差異及待處理表，混料／混高程要求使用者明確拆區／改派／統一，不自動代表值；驗證同區甲／乙、v1 混高程、未用型式／空區與未分區舊材料不丟失，原缺高程可留白（相容轉換 scenarios）。
- [x] 7.3 在共用 Dialog 整理模式及確定摘要接單次 Project 交易，處理已有 paused Review 的兩份獨立設定模式一致性；延伸 `tests/test_support_design_editing.py`／新轉換測試，驗證取消／stale／失敗全不變、確認後 v2＋pending＋原時間／選用保留、無計算／重辨識／檔案副作用（D5／D7）。
- [x] 7.4 用 `tests/fixtures/schema3_projects/` 的原 fixtures 驗證第三版普通／雙路／零 Jack／多 Jack／人工 Waler／無來源 scalar 可讀及轉換後 schema6 往返，保留原 fixture 雜湊與產生來源；不藉重產 fixtures 遷就新格式，確認舊結果仍可依原規則檢視／匯出（相容 schema3 條款）。

## 8. 跨入口回歸、文件與實作驗證

- [x] 8.1 完成端到端矩陣：四類分區、獨立 Beam 跨同高程不同向兩區、共用 Waler、改一區失配、型式共用、缺設定可暫存、Main／Review 不同步、同名來源不繼承；在 `tests/test_support_design_integration.py` 及新 integration 測試驗證所有七份 spec scenarios 有對應，現有材料摘要／匯出取同一當前值且無新增欄位（design D8）。
- [x] 8.2 執行 focused 回歸 `.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_support_design_*.py' -v`，再執行本次修改的高程／來源／材料／schema3 測試；通過後依失敗／新變更才重跑，記錄命令、案例數、失敗原因與實際涵蓋（各任務組驗證整合）。
- [x] 8.3 執行 boundary tests：`tests.test_application_domain_boundaries`、`tests.test_presentation_module_boundaries`、`tests.test_dxf_module_boundaries`；確認 Domain／Algorithms 無 UI／Infrastructure 反向依賴，新增來源 port 不讓 Application import DXF models（Architecture Alignment）。
- [x] 8.4 執行 Solver／結果回歸，至少涵蓋 `tests.test_support_adjacency_geometry`、`test_support_adjacency_phase2`、`test_solver_input_builder`、`test_elevation_calculation_gates`、`test_waler_solver_guard` 及受影響歷史／驗證測試；確認 5°／同向／1 mm 排序／500 mm／RC／shared／Jack／Shim／必要接點與評分搜尋參數不變（proposal 不變事項）。
- [x] 8.5 執行最終 regression `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` 並完成實際 Windows GUI 三頁操作驗證，含失焦／切頁、取消、改號、焦點、跨區關聯與舊案整理；如有既有失敗，定位並分開記錄，不降低 assertions 或刪測試，不宣稱未執行者通過。
- [x] 8.6 只在新行為實作驗證成立後更新 README、`docs/DOMAIN.md`、`docs/ARCHITECTURE.md`、`docs/WORKFLOW.md`，SOLVER 僅更新輸入來源／新模式同區高程；用 spec 對照確認沒有把新 Solver／切割／雙圍令規則寫成已成立，必要時驗證已合入子構件身分相容（design D8）。
- [x] 8.7 完成 OpenSpec implementation verification，逐條核對七份 delta、tasks 與 proposal scope，記錄實際測試／GUI 證據、已知限制及暫定共用圍令規則的實案結果；執行 `openspec validate unify-design-zones-forms-and-elevations --strict`，確認無未解規格／實作矛盾後才可另行考慮 archive，本次不自動封存。
- [x] 8.8 依使用者要求，待本 change 功能實作完成後，再專項驗證 DXF 匯入／Review 預覽的高程篩選；先讀既有 [dxf-review-layer-visibility](../../../specs/dxf-review-layer-visibility/spec.md)「高程以實際值單選篩選圖面」「工程來源須使用可追溯的高程顯示投影」「高程切換與更新須保持互動及生命週期一致」。延伸 `tests/test_dxf_preview_elevation_filter.py`、`tests/test_dxf_preview_elevation_gui.py` 並以實際 DXF 操作，確認一般構件按目前分區有效高程、托梁按獨立高程篩選，同高程不同區共同顯示；修改分區高程、搬移構件及清空設定後，選項、幾何、標籤、來源外框與命中同步更新，不沿用舊個別值／批次歷史。覆蓋「全部／未設定／正值／零／負值」、取消草稿不影響預覽、跨高程選取例外及 Pause／Resume 原有生命週期，並確認純顯示切換不改清單、工程資料或 dirty。記錄實際命令、GUI 證據與結果；實際結果參見 verification.md（design D1／D8、高程數值與交易條款、保存真相來源條款）。
