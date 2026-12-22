# Task Group 3：雙頁草稿與原子提交驗證

## 閱讀導航

- **P0 現在必讀**：「本輪結果」、「交易與失敗隔離」、「剩餘範圍」。可先跳過檔案統計與完整測試命令。
- **P1 實作前閱讀**：進 Task 4／5 前讀「API 與 owner 邊界」、[design.md](design.md) D4／D5、[tasks.md](tasks.md) 第 4／5 組及 Gate B。
- **P2 需要時再讀**：「測試紀錄」、「實際 diff」；純模型與 operation-local proof 的前置證據見 [stop-gate-a.md](stop-gate-a.md)。

## 本輪結果

使用者在 Gate A 完成後回覆「請繼續」，本輪接續完成 **3.1、3.2、3.3**，當時 **10/26**。沒有改產品／Domain 政策；方案 B 維持。以下保留 Task 3 當時證據；後續 Task 4／目前 12/26 狀態見 [task-4-review.md](task-4-review.md)。

新增 **17 項 Workflow focused tests 通過**；**199 項非 UI 整合回歸通過**；**8 項既有雙頁 UI 回歸通過**。其中 199 項執行時新 Workflow tests 為 16 項，之後新增 v2 設計提交測試，最終 17 項整組再跑通過；不將重跑相加當不同案例數。

## API 與 owner 邊界

Workflow 新增 `waler_pair_settings` live intention owner，以及：

- `waler_pair_draft_projection()`：讀最終草稿完整占用／來源／資格。
- `assess_double_waler_addition()`：重用 Gate A 的 A／B／C assessment。
- `add_double_waler_to_draft()`：只改 immutable 外層草稿，拒絕任意文字、A／B、已占用或反向重複。
- `remove_double_waler_from_draft(..., origin=...)`：按保存 source-pair key 移除 manual 或排除 auto；unresolved manual 也可移除。
- `commit_double_support_settings()`：沿用原兩頁共同提交入口，兩頁一起驗證與 publish。

`DoubleSupportSettingsDraft` 增加完整 settings-baseline signature、typed Waler intention baseline／changes、operation token；支撐的既有欄位與較嚴新增規則保留。完整 baseline 包含 world／local result、來源、設計／高程、兩頁意圖、確認與所有 Workflow owner／candidate cache；即使 revision 沒變，輸入或 cache 已變也拒絕舊草稿。

新 source-pair 排除只寫 `waler_pair_settings`；不清除、也不雙寫 legacy assembly suppression。原 `unpair_double_waler_in_draft()` API 仍維持既有 suppression 行為，已有保存／Resume 回歸仍通過；quarantine 同樣鎖住此相容 API，不能用舊入口繞過。新 UI 將在後續改用來源配對 API。

這個 live owner **尚未接 hydration／serialize／Resume／recovery**，屬 Task 5；此處的完整 raw 保留測試是同一 live transaction，不宣稱新 block 已能安全 Save／Open。

## 最終草稿與資格

先移除 invalid-but-bound A/B，再新增 A/C，按最終草稿占用判斷，live 在套用前不變。C（例如長差）可加入／提交；A／B 仍阻擋。提交會用保留設定重新驗證每一個新增，不讓 forged manual 先隱藏 auto 或搶別組來源。

人工移除 committed pair 留普通 auto exclusion；新加後移除只撤新增。新加再移除、committed manual 移除再加回原組，最終與 baseline 相同皆 no-op，不增 revision、不添 tombstone、不替換正式 owner。manual 與同組 auto exclusion 可同時存在。

支撐仍要求原有效資格；新測試覆蓋 6 mm 長差拒絕新增及 unresolved 人工支撐仍占可識別單端。沒有把圍令方案 B 套到支撐。

## 交易與失敗隔離

`pair_settings_transaction.py` 在 private state 完成下列順序：

1. 重驗原 baseline／來源，從最終兩頁意圖準備 contacts、占用與目前資格。
2. 新增再過 A／B；保留既有失效意圖，C 不當新增 blocker。
3. 對完整 Workflow owner graph 做同一次 deepcopy，保留副本內 alias，消除與 live 的 mutable alias。
4. private Workflow 只取得 frozen fingerprint／layer names／tolerances，沒有 importer reader／document／cache capability；不分享 live importer 給可寫 staging。
5. 重建 association、Review 問題／項目、有效高程／設計、確認與 candidate store；再以最終事實重驗 Waler。工程線或連接在最後重驗改變即拒絕。
6. 建立 mutation outcome 後，最後再查 live baseline；成功才一次換入全部 private owner，保留原 importer。中間不 publish。

既有 `rebuild_component_associations()` 會先跑 legacy contact refresh，可能在新 source-pair 排除後重新授權。因此只把其「使用已解析 contacts 重建 association」部分抽成 `rebuild_component_associations_from_contacts()`；新交易使用 scoped preparation 的 contacts，舊 wrapper／預設行為不變。沒有複製工程規則或加入放寬權限的旗標。

實測包括 refresh／proof、association、problem／ReviewItems、confirmation、mutation-outcome 階段例外，及 candidate store 真實 rebuild 已寫入其 private generation／indices 後才 throw。每一步都比較 live 全 owner、payload／snapshot 及 importer facts／document，皆不變。

另在 private rebuild 完成後才出現新的雙側正式關係 B，確認兩頁整筆拒絕；在 outcome 後模擬較新的 live 確認變更，最後 freshness check 拒絕 publish，保留那個較新變更，沒有用 rollback 覆蓋它。Project／成果／dirty 不由此交易寫入，測試外層資料保持原值。

## Workflow 生命週期與第三支

actual DXF fixture 的原 auto children：排除 → 原 grant 撤回 → manual 重建原 exact pair → 移除 manual → 改配安全的獨立第三支 → 再回原 pair，全部透過 Workflow API 與真實 commit 執行。原 far child 恢復自己的 face，但沒有多出 Strut／Brace 正式關係；改配第三支後沒有 paired authority 殘留。成功四次只增四次 revision。

**補強 Gate A 的第三支判讀**：原 imported fixture 的另一支獨立 Waler 本身有 Strut 關係。即使兩條線都獨立合法，它與 near child 仍是 `WALER_GROUP_BOTH_CONNECTED`，Workflow 必須 B 拒絕；不能僅以「各自有線」宣稱可新增。正例另提供一支沒有正式關係、已有獨立 centerline 的既有 Waler fixture，驗證此時可建立安全意圖。未偽造 auto assembly、contact 或 parent／child。

## 測試紀錄

最終新增測試：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_workflow -q
```

17 項通過，11.156 秒，含 v2 有效分區材料／高程在原子提交後保留。

整合回歸：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions tests.test_waler_pair_workflow tests.test_double_waler_contacts tests.test_double_waler_settings tests.test_double_waler_state tests.test_double_waler_sources tests.test_double_waler_recognition tests.test_double_waler_recovery tests.test_double_waler_groups tests.test_dxf_manual_double_support tests.test_dxf_constraint_sources tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
```

199 項通過，51.034 秒。新的非 typed 文字防護與 v2 case 加入後，另重跑全部 17 項 Workflow tests 通過；既有有效 typed 路徑未改。

既有 UI：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_dxf_manual_double_support_ui tests.test_double_waler_settings_ui -q
```

sandbox 執行時 8 項均在 Tk 初始化失敗（`init.tcl`），未進 UI assertions；即使指定已存在的 Tcl library 路徑仍相同。以相同命令在本機完整執行環境重試，**8 項全部通過，8.682 秒**，包括切頁／取消、失敗保留 editor、成功一次提交及原 DPI 可達操作。未安裝套件、未修改 UI 或降低 assertions；workspace tmp 的 library 複本僅供診斷，不是產品依賴。

早期新測試的 snapshot helper 曾直接呼叫會 prune confirmations 的既有 serializer，造成 stale 確認被測試自身清掉；已改在隔離 probe 讀 payload，完整 live owner 比對不變。沒有修改既有 serializer 行為。

## 實際 diff

以 Task 3 開始時的檔案副本比對，保留其他既有未提交變更：

| 檔案 | 本輪修改 |
| --- | --- |
| `dxf_import/models.py` | +5 行，draft fields／typed imports，未加 result／Project schema 欄位 |
| `dxf_import/review_workflow.py` | 新 owner／API、完整 baseline、scoped prepare、提交 delegate；取代原 shallow staging，不改其他命令 |
| `dxf_import/candidate_points.py` | +15 行，抽出已解析 contacts 的 association port，既有 core 保持 |
| `dxf_import/pair_settings_transaction.py` | 新增 221 行，私有交易協調 |
| `tests/test_waler_pair_workflow.py` | 新增 368 行、17 項測試 |
| 本 change artifacts | 更新目前進度與閱讀導航，新增本紀錄；requirements／delta specs 不改 |

排除這三個核准既有 production files、同 change 及原先 tmp／assets／picture／project_cases，**1,641 個 protected tracked files 內容完全相同**，digest：`95f599e644807edb3b1c328a8532218c8b4145db6080bbcf9234cbcced1b0d9d`。其中含 Domain／Solver／Application、其他既有 contacts／recognizer、長期 docs／main specs；沒有本輪寫入。

OpenSpec strict validation 與 whitespace check 通過。沒有 Git state-changing 操作、sync 或 archive。

## 剩餘範圍

第 4 組正式 G／row mapping、第 5 組保存／Resume／source lifecycle／recovery／Gate B、第 6 組新 UI 及第 7 組整體驗收尚未開始。這輪尚未交付畫面新增按鈕或修正工程資料群組顯示，也不保證新 live owner 能跨 Pause／Open 保存；必須依後續 tasks 完成。

沒有新增需要使用者決策的 Domain／產品問題。下一個實作群組是 Task 4 的唯讀群組轉換。
