# Task 4 群組轉換 review

## 閱讀導航

- **P0 現在必讀**：「本輪結果」「測試與限制」；保存與 UI 尚未交付。
- **P1 實作前閱讀**：接續 Task 5 前讀 [design.md](design.md) D5、[tasks.md](tasks.md) 第 5 組與 Stop Gate B。
- **P2 需要時再讀**：「實際 scope」及測試命令；先前交易證據見 [task-3-review.md](task-3-review.md)，Solver 與辨識演算法可先跳過。

## 本輪結果

使用者再次要求繼續，接續完成 **4.1、4.2**，當時 **12/26**。以下保留 Task 4 當時純投影證據；後續 Task 5、Gate B 與目前 18/26 狀態見 [stop-gate-b.md](stop-gate-b.md)，畫面工程資料仍待 Task 6.4 接線。

`project_row_context()` 抽出原正式轉換的 W／S／B 名稱配置，包含既有 rows 保留的名稱與 Waler 群組；`project_waler_groups()` 以相同 context 回傳 immutable source pair、origin、目前 member ID、正式 ID 及 G 號。`to_project_rows()` 使用這個群組 helper，沒有另建一套 UI／正式組號規則。Strut 與 Waler 的 G 命名空間維持分開。

群組 helper 使用原 assessment 的同一來源 binder，完整且無衝突的兩端才成組。它只回答來源與組號，不執行 engineering assessment、contact refresh、recognition 或 Solver，也不授予 face／axis。C 類資格問題不清除已設定的 G；資格與狀態仍由既有 assessment 及 Main contract 判斷，不把輕量來源綁定結果當成資格通過。

Workflow 重建及 operation-local prepared result 攜帶 immutable 設定輸入快照，沒有新增 G／validity／permission 持久化欄位。debug serializer 不另寫這些 runtime 輸入；Task 5 才實作具名 owner 的保存與恢復。

## 驗證行為

- 自動與人工完整組的兩端得到相同 G，且與同 snapshot 正式 ID mapping 相符；單支 `Waler.to_project_row()` 仍無組號責任。
- 新舊自動排除都不生 G；同組 manual 可覆蓋自動效果而保留排除意圖。移除人工設定成功後，正式轉換清空 G，不沿用舊組號。
- 單端缺失、全缺失、duplicate source／ID、已排除來源及用途不符不形成半組。changed-content、unknown／corrupt quarantine 及完整來源占用衝突不 fallback 為 auto 組。
- 新增排序較早 pair 使原 G1→G2，原 source pair、伙伴、兩端 occupancy owner 與 exclusion 不變；反向 pair 等價。重新命名、排序及座標變更依來源重綁，不搬移舊 W ID 關係。
- append 情境保留 W1／W3，使新正式 ID 為 W2／W4／W5／W6；既有 Waler G1 令新 Waler 用 G2，同時既有 Strut G2 不妨礙新 Strut 用 G1。helper 與轉換 rows 完全一致，既有 rows 不變。
- 長差 C 的 prepared result 仍有 G，正式 rows 仍由原 Main `WalerInputBuilder` 拒絕非法共同計算。缺高程仍被 Review completion gate 阻擋；provisional 工程線及既有阻擋訊息也不因讀取 G 而取得權限或繞過轉換 gate。
- 草稿未套用時正式快照無新增效果；移除草稿未套用時保留原組。轉換前後比較完整 Workflow owner／snapshot／payload 與 result signature，皆不變。
- Waler 只更動群組欄位；Strut、Column、Beam、CornerBrace 等其他 rows、附屬關係、座標正規化不變。

## 測試與限制

新增 `tests/test_waler_group_projection.py` 共 12 項，最終 focused tests 全數通過。

較廣整合回歸：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_group_projection tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions tests.test_waler_pair_workflow tests.test_double_waler_contacts tests.test_double_waler_settings tests.test_double_waler_state tests.test_double_waler_sources tests.test_double_waler_recognition tests.test_double_waler_recovery tests.test_double_waler_groups tests.test_double_waler_schema tests.test_double_support tests.test_dxf_manual_double_support tests.test_dxf_constraint_sources tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
```

267 項，150.158 秒，無失敗，9 項依既有 fixture 條件略過。涵蓋 Gate A／Task 3 新功能回歸及 DXF／Application／Presentation boundaries。

另執行轉換、成果與服務回歸：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_group_projection tests.test_double_waler_results tests.test_double_waler_global tests.test_double_waler_editing tests.test_double_waler_outputs tests.test_project_service -q
```

67 項全部通過，7.685 秒，包含補強的附屬構件不變與 manual 移除後群組清空測試。以上集合部分重複，不相加成唯一測試數。

這輪未實作新 UI，也未做縮放／互動驗收；未執行整套 discover，完整驗收留 Task 7。保存、Pause／Resume、source lifecycle 與 recovery 的新 owner 接線仍未完成，不能宣稱人工設定已可安全跨存檔保留。

## 實際 scope

round-start byte snapshot 位於 `tmp/waler_pair_task4_baseline/`，避免把原有 dirty workspace 當成本輪修改。

| 區域 | 本輪變更 |
| --- | --- |
| 既有 production | `models.py` +14／−36：runtime 意圖輸入、抽出命名及群組；`review_workflow.py` +2：提交意圖快照；`waler_pair_projection.py` +14／−1：共用 source binder port 與 prepared 意圖快照 |
| 新 production | `project_row_context.py`、`waler_group_projection.py` |
| 新 tests | `test_waler_group_projection.py` |
| Planning | 本 change 的 proposal／design／tasks 狀態、Task 3 歷史說明及本報告 |

1652 個既有 protected files 雜湊與 round-start 相同；沒有修改 Solver、Domain、自動辨識政策、ProjectService、schema、正式既有 rows、長期 docs 或其他 change。針對本輪檔案的 whitespace check 與 OpenSpec strict validation 通過。全 workspace diff 另有原先 DXF fixture 的 whitespace 與 tmp 存取問題，未修改它們。

不 sync、不 archive。下一步為 Task 5 與 Stop Gate B，通過後才進新 UI；沒有新增產品／Domain 政策決策。
