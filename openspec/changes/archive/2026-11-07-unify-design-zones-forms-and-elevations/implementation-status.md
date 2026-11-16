# 實作狀態與驗證紀錄

## 閱讀導航

- **P0 現在必讀（2 項）**：本頁「目前狀態」與「實際 DXF 回歸及修正」。本次未 archive；完整測試限制見 [verification.md](verification.md)「已知限制與結論」。
- **P1 實作前閱讀**：[連接規格](specs/member-elevation-connections/spec.md)「來源整合須保留高程隔離並取消來源拆分入口」及 [design.md](design.md) D5，區分來源圖元等價與工程同高程資格。
- **P2 需要時再讀**：[tasks.md](tasks.md) 查個別完成狀態；本頁「已執行驗證」只列部分實際證據，不能替代最終完整回歸與規格核對。

## 目前狀態

2026-11-07：來源辨識的初始化回歸已修正並通過 Y1A 生命週期驗證。先前將問題直接判定為規格缺口的結論已撤回；根因是本次新模式初始化接入既有去重的方式。最終回歸與原生補測結果仍分開記錄，不以程式存在當成驗收完成。

目前 39／39 項完成，完整 regression 已執行 3,347 tests，修正後原生補測及 implementation verification 完成。完整回歸原始紀錄為 3,340 通過、5 failures、1 error、1 缺 fixture 跳過；本次發現的問題已定向驗證修正，另保留 3 項可於本次去重修正前重現的 Y05 編號斷言失敗。最新需求覆蓋、定位及分段證據見 [verification.md](verification.md)，不宣稱全量重新執行全綠。

已實作設定 v2、有效值投影、Project／Review 私有草稿交易、輔助構件身分與保存、三頁介面與舊案顯式整理流程。變更保留於工作目錄，未 archive、未 sync 主規格、未提交 commit。

## 實際 DXF 回歸及修正

使用 `tests.sample_dxf_assets.Y1A_DXF_PATH`，以 `Y1A_LAYER_MAPPING` 及正式 `DXFImporter`／`DXFReviewWorkflow` 比較相同圖面：

| 流程 | 斜撐數量 | 每支來源 handles | 重複構件錯誤 |
|---|---:|---|---:|
| 舊模式，既有 fresh 流程 | 16 | 全部為 2 個，即 LINE 與外框 | 0 |
| 新模式，初始高程未設定 | 32 | LINE 與外框各自成為構件 | 尚未修正設定 |
| 新模式，所有可加入的一般構件指定 A 區且區高程為 0 mm，托梁亦明確設為 0 mm | 32 | 沒有建立來源 alias binding | 16 |
| 修正後新模式，首次匯入／未設定暫停恢復／指定 -3500 mm／清空高程／再次恢復 | 16 | 與舊流程相同的 LINE＋外框配對 | 0 |

最後一列是使用者明確設定值的測試情境，並非初始補零。設定後缺高程清單為空，但完成匯入仍不合格；圖面另外有原有診斷，不將其他診斷歸因於本問題。

原因已沿實作確認：

1. 新模式不建立初始 0 mm，`ElevationContext.compatible()` 不會把兩個未知高程當成相同。
2. `recognition._deduplicate_candidates()` 原先只經 `can_consolidate()` 檢查，因此 LINE 與外框初次辨識時各自成為正式構件。幾何重複判定本身沒有改動；新模式把辨識 context 的 `fresh` 改為 False，才使既有去重收到不同輸入。
3. 正式構件隨後受到 `preserved_subjects` 保護；即使使用者將兩者設為同區同高程，也不能以設定交易合併兩個獨立來源。

修正保留既有線段／path／BIM 去重條件，另以 `can_deduplicate()` 處理 v2 來源準備時尚未成立獨立身分的重複圖元。已存在高程紀錄、獨立來源或不可用來源時，不走未設定分支；既有完整 owner 只能依完全相同的 handle 集合重建。`reading()` 仍回傳 None，工程連接的 `compatible()` 仍拒絕兩個未知高程，不建立暫時零值。

另外修正 v2 保存時將來源 alias 誤升格為獨立構件的問題。正式 owner 與完整 handles 保留原來源保護，alias 不建立第二份獨立身分，無高程紀錄的 Pause／Resume 不會再拆開原構件。未改舊模式保存契約。

新增 `tests/test_dxf_unassigned_source_deduplication.py`：驗證未設定不授權工程連接、獨立／重疊 owner／高程紀錄／不可用來源保護，以及真實 Y1A 的首次匯入、JSON 暫停恢復、分區指定、清空高程、重辨識、再次恢復與失敗回滾。亦確認 alias handles 仍受來源保護。

## 已執行驗證

以下為已實際執行的代表性結果，案例有交集，不相加為總數：

- 新／既有設定編輯器原生 Tk 驗證：25 tests 通過，非沙箱跳過結果。
- 舊案整理 Application 驗證：5 tests 通過；原生 Tk 整理介面：3 tests 通過。
- Application／Presentation／DXF boundary 驗證：27 tests 通過。
- 新模式往返及既有 schema3 組合：50 tests 通過。
- Review／recovery／split／workflows 組合：98 tests 通過。
- Main 入口完整 13 tests 曾發現 2 個唯讀高程文字被錯當個別高程修改的失敗；已修正 `member_draft.py`。最終整組入口加工具列順序共 14 tests 原生通過、無 skip。
- 本次來源修正新增模組：4 tests 通過，含真實 Y1A 完整生命週期。
- 高程來源／構件高程／高程連接／新設計 Review／切割身分／切割 workflow 組合：75 tests 通過。
- 來源修正擴大至 recovery／block LINE suppression／source exclusion 等九模組：232 tests 通過；設計分區 focused 124 tests、核心／Solver／高程 gate 94 tests 通過。
- 新版原生 Tk Preview：兩份實際 DXF（含 Y1A）最新 2 tests 通過、無 skip，含實際開設定取消、搬移、正／零／負值及 Pause／Resume（144.756 秒）。四角色完整往返及跨不同方向兩區的單一 Beam 補充組合 6 tests 通過。
- 修正後原生補測中，Review layout 79 項與新 Review／來源／refresh／recovery 64 項全通過、無 skip。同值明確設定可解除合格來源的 requires_review，被動讀取不解除；重建一次，失敗／過期不採用。
- 鍵盤測試診斷發現 100 ms 時按鍵仍送往主畫布；改為在原逾時內等待正確 modal 焦點，不改產品、不放寬斷言，原生重跑通過。完整失敗及後續證據保留於 verification。
- `openspec validate unify-design-zones-forms-and-elevations --strict` 通過。原先因雙圍令 change 已合入主規格，delta 漏帶兩個同名相容情境；已原文補回，不改雙圍令行為。

已完成：七份 delta 覆蓋、完整回歸、原生補測、高程篩選專項、長期文件與最終 implementation verification。本次沒有未解 CRITICAL；已知 Y05 基線警告及缺測試圖檔的限制見 verification，不以格式 validate 或勾選取代實際測試證據。
