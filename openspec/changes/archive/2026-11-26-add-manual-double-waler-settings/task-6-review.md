# Task 6：圍令管理 UI 與工程資料

## 閱讀導航

- **P0 現在必讀**：「本輪結果」「行為驗證」「限制與下一步」。
- **P1 實作前閱讀**：接續整體驗收讀 [tasks.md](tasks.md) 第 7 組、[design.md](design.md) D4～D6 與本 change 三份 delta specs。
- **P2 需要時再讀**：「測試紀錄」「實際 scope」；來源權限與保存證據見 [stop-gate-a.md](stop-gate-a.md)、[stop-gate-b.md](stop-gate-b.md)。Solver 搜尋與辨識演算法可先跳過。

## 本輪結果

本文保留 Task 6 當時結果；後續 Task 7 與目前進度見 [verification-report.md](verification-report.md)。2026-11-26 接續完成 **6.1～6.4**，當時 **22/26**。原圍令頁已有人工新增、移除人工／排除自動、預設收合詳細資訊與來源待確認的明確重建流程；工程資料顯示共用 G、origin、partner、status。當時第 7 組全套驗收／長期文件尚未開始，未 sync／archive。

## 實作邊界

- `waler_pair_view.py` 提供純 source-bound 列表／選項、需求式詳細評估及面板欄位，不實作另一套工程資格。`resolve_waler_source()` 是原 binder 的小型唯讀入口，來源排除、歧義及 hidden parent 都沿原邏輯。
- `waler_settings_page.py` 管圍令頁及巢狀新增視窗，使用既有 typed Workflow 命令。兩頁仍共用原 editor／draft／一次 publish，取消、X、Escape 都丟棄對應草稿。
- 圍令列表及選列只讀輕量投影；原支撐頁在需要時切回才刷新，保留原較嚴資格規則。詳細評估僅按需呼叫，cache 綁完整 Workflow baseline 與 draft。revision、source、材料／設計或草稿改變後不採舊值；stale 顯示原因並停用操作。加入／套用仍呼叫 Workflow 重算。
- 詳細資訊包含 source references／subjects、兩端占用、原工程線 authority／assembly／證據伙伴、長度／長差、有效材料／高程、三種真實關係及 pending 與 A／B／C 原因；未知顯示未知，不拿空 station 當無連接。使用同次 private preparation 的實際 staged 工程線，另有測試證明排除後不把 live 的舊 paired grant 當成草稿結果。
- 工程面板讀已提交 result，不採未套用草稿；G 使用 Task 4 共用 helper。Main 將目前 Project rows 的命名 context 傳入 Dialog，append 使用相同保留 ID／G；切換匯入方式刷新當前面板。沒有把 Review metadata 反寫既有正式 rows。

## 行為驗證

| 需求 | 證據 |
| --- | --- |
| 搜尋／選擇 | W1、W2、W3、W4、W10 自然排序；初值空白、不自動首選；任意文字、同實體拒絕；occupied 說明目前伙伴。filter 不改已選值 |
| 兩端來源 | 原同 handles 的兩 child 經排除後可選回，成功建立 manual，普通 auto exclusion 保留。解析使用原 binder，不依顯示 W 編號猜來源 |
| A／B 與 C | 原 Workflow 阻擋來源／占用／借權問題；只含長差 C 的 UI case 可加入並套用，仍標共同配置待驗證，不修改 Main gate |
| 移除／排除 | 按 origin 切換按鈕；沒有選取停用。auto 排除後明示可人工新增同組重建；committed manual 移除仍沿既有普通 exclusion 規則 |
| 狀態 | 未配對、自動已排除、已設定但待驗證、詳細評估後已設定／目前失效、來源待確認、quarantine 分別呈現。未評估的輕量列保守標待驗證，不宣稱可算 |
| pending／quarantine | 選中 changed-content 紀錄開啟明確重建視窗，成功才同次消解舊紀錄；unknown 原資料可檢視保留說明，新增／移除停用 |
| 唯讀／快取 | 多次選列、列表刷新與面板繪製 patch 禁止 prepare／refresh；完整 live snapshot 保持不變。詳細資訊多次展開只評估一次；source／material／revision 改變失效，套用不信 UI cache |
| 原子性 | 新圍令 C 意圖與人工支撐同次套用，只增一次 revision；主面板只在成功後刷新。stale／failure 留住 editor 及草稿，未提交任一頁 |
| 取消與關閉 | 巢狀取消／Escape／X 不改外層其他草稿；外層取消／Escape／X 丟兩頁，無 dirty／Project mutation |
| 縮放 | 原生 ttk 在 100／125／150% 測可見 table、scrollbars、toolbar 與 child／outer footer；150% 的測試視窗截圖檢查通過 |
| 原 W9／W10 問題 | 面板兩端同 G，來源自動、伙伴互指；保留 W1／W3／G1 的 append context 中面板 G2 與正式 W2／W4 rows 一致 |
| G 重排／C／不完整來源 | 新增較早 pair 令原 G1→G2，面板伙伴及 source 意圖不變，與正式 mapping 相同；C 保留 G，unresolved／pending／quarantine 不猜伙伴／G |

## 測試紀錄

較廣非 GUI 回歸：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_view tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions tests.test_waler_pair_workflow tests.test_waler_group_projection tests.test_waler_pair_persistence tests.test_double_waler_settings tests.test_double_waler_contacts tests.test_double_waler_state tests.test_double_waler_recovery tests.test_dxf_review_layout tests.test_project_service tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
```

260 項，95.002 秒，無失敗，13 個 layout GUI case 因 sandbox Tcl 環境略過。後續 view 型別／cache 與 UI 刷新補強後，又跑 view／layout／三種 boundary 共 113 項，32.559 秒，無失敗，同 13 個環境 skip。

原工程資料／成員選取 GUI 在完整本機環境補跑：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_dxf_review_layout -q
```

79 項全部通過，109.487 秒，無 skip；補足上述 sandbox GUI 略過。

新舊配對的真實 ttk 測試在完整本機環境驗證（sandbox 無法載入已存在的 Tcl runtime）：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_manual_double_waler_ui tests.test_dxf_manual_double_support_ui tests.test_double_waler_settings_ui -q
```

16 項全部通過，39.189 秒，含 stale details 停用操作。之後新增同次 staged 工程線接點與撤權顯示測試，最終合併驗證如下。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_view tests.test_manual_double_waler_ui tests.test_dxf_manual_double_support_ui tests.test_double_waler_settings_ui -q
```

**25 項全部通過，46.027 秒，無 skip**：9 項純 view、8 項新 Waler UI、8 項原支撐／雙頁 UI。包括排除後 staged 工程線已撤權、live 不變、新增後選列及面板 G 排序重排。

最終 Workflow 唯讀 preparation 接點另跑 view／Workflow／permissions／三種 boundaries **65 項全部通過，111.224 秒**。測試集合重複，不加總成唯一測試數。

原 `test_double_waler_settings_ui` 的「只有解除、沒有新增」assertion 已按新核准規格更新為三個管理按鈕及普通 source-pair exclusion；保留原跨頁／取消／失敗／一次提交與縮放驗證。原支撐測試未刪除或降低 assertion。

版面圖：`tmp/waler_pair_task6_baseline/waler-page-150.png`。以測試 Toplevel 的 window handle 擷取並檢視，只作版面 QA，不是正式使用者工程資料。

## 實際 scope

本輪 baseline 位於 `tmp/waler_pair_task6_baseline/`。1656 個既有 protected files 雜湊不變；Main 與新增唯讀接點前的 Workflow 亦有獨立 byte snapshot。

| 類別 | 本輪變更 |
| --- | --- |
| `main.py` | +2：向 Dialog 提供當前正式 rows 命名 context |
| `dialog.py` | +9：接 context／面板四欄與匯入方式切換刷新 |
| `double_support_settings.py` | +20／−53：將原圍令頁替換為專責 page，保留支撐流程，lazy 跨頁刷新 |
| `waler_pair_projection.py` | +5：暴露相同 source resolver 的唯讀 wrapper |
| `review_workflow.py` | +6／−1：暴露同次 disposable preparation，原 projection 委派至相同接點，供詳細資訊使用準確 staged 工程線 |
| `field_labels.py` | +3：配對來源／伙伴／狀態中文名稱 |
| 新 production | `waler_pair_view.py`、`waler_settings_page.py` |
| Tests | 新 `test_waler_pair_view.py`、`test_manual_double_waler_ui.py`；更新原圍令 UI 過時契約（+8／−6） |
| Planning | 本 change proposal／design／tasks、Gate B 歷史說明與本報告 |

Domain、Algorithms、來源辨識政策、schema、已完成 Project rows、其他 change 及長期 docs 均未改。whitespace check 與 OpenSpec strict validation 通過。

## 限制與下一步

本輪是程式碼與專用 UI／回歸驗證，尚未執行 Task 7 全套 discover、完整 scenario verification 及長期文件更新；未產生新的打包執行檔。已開啟的舊程式需重新啟動才會載入修改。

新設定的舊 reader 限制仍如 Gate B：舊程式進 Review 再存可能遺失未接管的新欄位。畫面顯示 G 代表設定存在，正式匯入／Main 計算 gate 仍照原規則。沒有新產品／Domain 政策需要裁定；下一步 Task 7，不 sync／archive。
