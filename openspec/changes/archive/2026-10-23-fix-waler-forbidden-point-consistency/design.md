# 圍令禁接點數值一致性設計

## 閱讀導航

| 優先級 | 文件／段落 | 目的 |
| --- | --- | --- |
| P0 現在必讀 | D1「保留數值的窄契約」、D2「人工評估依原值」 | 理解如何修復套用失敗及合法性差異 |
| P0 現在必讀 | D3「編輯基準」、D4「快取隔離」 | 確認兩種識別不再遺失小數 |
| P1 實作前閱讀 | D5、Architecture Alignment；[tasks](tasks.md) 各組閱讀表 | 確定來源、保存與分層責任 |
| P2 需要時再讀 | D6、風險與取捨、相容性與回復 | 驗證範圍及舊檔處理；不需重讀整個封存 change |

## 方案摘要

保留既有 builder 的 station projection、角撐距離加減及排序／去重，只驗證產出的禁接點為有限 `int／float`。Application 的人工評估、來源紀錄、編輯基準與快取鍵重用這個窄契約，傳遞相同原值；Algorithms 繼續用原距離公式。來源 version 1 與 schema 4 不變，只有單支 runtime cache 更新 namespace。

「來源紀錄」指一次全域選擇保存的 `global_selection_provenance`；「語意基準」指 Editor 開啟時對 target 身分、segments 與計算條件的快照。兩者記錄輸入，不取代 builder 成為另一份工程真相。

## 決策對照

| 決策 | 選擇原因與替代方案 | 對應 spec／task |
| --- | --- | --- |
| D1 保留有限數值 | 自動求解已使用小數；拒絕全面 round／int，避免改變距離 | 評估 delta「禁接點數值不得在流程間遺失精度」；1.x |
| D2 人工依原值 | 使用既有 evaluator 的 >= 300，不新增另一套寬鬆判定 | 評估 delta「自動與人工流程使用共用核心評估」；2.x |
| D3 基準精確比較 | 保留 target-scoped stale；拒絕顯示字串／epsilon 比較 | Editor delta 全文；3.x |
| D4 快取保留精度並升 namespace | 鍵反映實際請求；拒絕只靠其他清快取保護或重用舊鍵 | 評估 delta「禁接點不同的求解請求不得誤用相同快取」；4.x |
| D5 保持來源格式 | 修正欄位驗證，不新增 schema migration／歷史重算 | 採用、保存兩份 delta；5.x |
| D6 分層驗證證據 | 區分函式漏洞與 UI 可達性，保留 guard | proposal「差異決策與證據界線」；0.x、6.x |

## 現況與限制

動機見 [proposal Why](proposal.md#why)。已查讀的主要路徑：

| 模組／函式 | 已觀察行為 |
| --- | --- |
| `project_mapper._numeric` | 角撐 scalar 映射為 float |
| `WalerInputBuilder._build_prepared/add_projected_point` | 投影取得整數 station，再加減角撐；例如 `[3500.0, 4000, 5700.4]`；最後 sorted／set |
| `OptimizeWaler._build_config`、`wales.evaluate_waler_plan` | 原值傳入 support_points，直接比較 abs 距離 |
| `global_provenance`／`validate_lifecycles` | 前者複製原值，後者只接受 int；`stage_waler_global_result` 在 commit 前呼叫驗證 |
| `WalerPlanEditing.recalculate/validate/semantic_baseline` | 前兩者 round 禁接點，基準也 round 後比較 |
| `OptimizeWaler.build_cache_key` | int 截斷禁接點；cache namespace 現為 `waler_tail_adjustment_v2` |
| `ProjectSerializer` 驗證路徑 | 重用 validate_lifecycles；載入不應執行 evaluator |

來源：本次 `tmp/waler_numeric_audit/reproduce.py` 四組 assertions。它使用 public builder 與實際 staging／評估／基準／鍵函式；Global candidate 來自隔離 fixture，未執行整輪 GA，也未讀寫使用者 Project。baseline 與 cache 證據不足以宣稱正常 UI 已發生過時覆寫／錯誤命中。

## 目標與非目標

目標為同一禁接點從 input 到評估、識別與來源保存數值一致，並沿既有原子交易拒絕非法輸入。只新增足夠小的數值驗證入口，不建立通用 Numeric framework、不新增保存中的平行 normalized context，也不把 Algorithms 改成依賴 Application。

## 決策

### D1：保留數值的窄契約

在現有 Application 輸入契約旁（優先 `solver_input_builder.py`）放置純函式，例如 `validate_waler_forbidden_points(values) -> tuple[int | float, ...]`，供 Application consumers 使用。此函式驗證並產生不可變 sequence，**不改值、不改順序、不去重**；builder 自身原有 sorted／set 繼續只在原處執行。

- `type(value) is int`：保留原值；不先轉 float，避免大整數精度遺失。
- `type(value) is float` 且 finite：保留原值；不要求 is_integer。
- 其他值（包含 bool）拒絕；錯誤 context 可附 WalerID、forbidden_points 及 index。
- 不檢查位置是否在 `[0, total_length]`，不 clamp；角撐加減可產生線段外數值，維持原判斷語意。
- 5700 與 5700.0 使用 Python 數值等值語意；仍保存 producer 的值與表示，無須先轉同一型別。

更新 `WalerProblemInput.forbidden_points` 與 `wales.Config.support_points` 型別標註為能表達 int／float。Algorithms 僅型別與禁接點 issue facts 的原值保留對齊，不 import Application helper，不改 core traversal、公式或參數。公開 Application 入口在產生正式 effects／寫 cache 前驗證；既有 lifecycle validator 對來源數值也使用同一契約，不重驗歷史布局。

被拒絕的替代方案：在 builder 對所有位置 round（改變已有自動結果）；只把 `.0` 轉 int（真正小數仍失敗）；一律 float（大整數與表示改變）；全面 Decimal／新 schema（超出範圍）。

### D2：人工評估依原值

`WalerPlanEditing.recalculate` 與 `validate` 移除禁接點的 `int(round(...))`，驗證後直接送入原 `wales.Config`／`evaluate_waler_plan`；總長、segments、料長與 clearance 設定的既有正規化不在本次範圍。

實作前補充發現：`wales._waler_issue` 亦會對 scalar facts 呼叫 `int()`。依 delta 要求的原始 forbidden-point facts，僅保留 `forbidden_point` 這個欄位原值；其他 issue facts 的既有正規化不變。此為原驗收 scope 內診斷精度修復，不改任何合法性 branch、allocation 或 score。

規劃採用 B1：6000 joint 到 5700.4 forbidden point 為 299.6 mm，兩條路徑都 invalid；5700／5700.0 的等號仍合法，不新增 epsilon。差異報告及實作前確認見 proposal；本輪僅形成方案，不視為已確認 B1。人工 valid→invalid 的必要結果變化須在測試單獨標示，其餘合法 plan 的 allocation／score exact equality 維持。

對仍可由既有人工操作確認保存的 invalid draft，保持既有 policy；不增加自動修補、不把 invalid 改成 staging exception。不重算或修復舊檔的 verdict。

### D3：編輯基準精確比較

`semantic_baseline` 保留驗證後的禁接點 tuple，移除 round。沿用既有 sequence 比較、target identity、segments 及其他 context；不額外重排、改名或加入全案版本。

相同順序的 `[...5700]` 與 `[...5700.0]` 相符；`[...5700.4]` 不符。`semantic_baseline_matches` 與 Main 確認採用路徑仍沿原 stale／錯誤處理，保留較新 state。單元／交易測試可以直接供給目前 state，但必須標示這是在驗證確認邊界，不能為建構情境去鬆綁 live Editor 的模態或工程修改 guard。

### D4：快取隔離

`build_cache_key` 使用驗證後的原數值排序 tuple，替換 `sorted(int(point)...)`，維持原排序／重複處理。其他既有 key components、policy token 與 context scope 不變。將 `CACHE_SCHEMA` 改為新的明確 namespace，讓保留在同一 process 的舊 v2 entries 也無法命中；不加 migration、fallback 或 ID alias。

測試用合法新鍵預先放入 entry，確認5700.4不能取回5700的entry；另測舊namespace miss、5700／5700.0等值、stale操作仍不得寫回或採用。此舉不擴張材料規格／庫存 key，亦不要求實作新 cache service。

### D5：全域來源與保存

`global_provenance` 保留 request 原數值與順序；`validate_lifecycles` 只對 forbidden_points 改採 D1 接受範圍。total_length 正整數、purchasable_lengths 正整數、stock／ratio／policy checks、UUID、versions、participants與副本一致性均保留。

`ProjectResultModel.stage_waler_global_result` 與 Infrastructure validator 繼續重用此檢查：非法值在 staging／load 採用前拒絕。若需要診斷調整，只附上 WalerID／欄位位置，不重寫其他錯誤訊息或把錯誤當成缺料。

schema 4／provenance version 1 的 JSON list／object shape 不變。符合現行格式的整數來源、浮點來源及沒有來源的舊成果可沿原政策往返；不補來源、不升版、不執行 Solver／evaluator、不重算來源或歷史 verdict。純 rename 仍同步參與 IDs 與 map keys，數值 facts 保留。

### D6：驗證與證據分級

將最小 reproducer 的必要資料移入正式 tests fixtures，使用 public builder（兩條12000 mm平行圍令、x=4000的垂直支撐、同高程、blank material fallback），不可讓正式測試依賴 tmp 或使用者專案。

驗收矩陣包括：500整數角撐→`.0`、500.25真小數、1700／1700.4兩種clearance、邊界兩側與等號；非法型別逐項負例；global採用與來源副本、serializer保存重開、rename facts保留；manual validate／recalculate一致；baseline差異與無關變更；cache隔離與原stale guard。

全域端到端測試可 stub local search 輸出，必須讓真實 builder、全域協調／採用與 serializer 執行；core 判定須實際執行 evaluator，不能 mock合法性。選一組小型固定seed的既有Solver regression驗證原整數輸入排序／score不變，不以重跑昂貴全案GA作為唯一證據。

## Architecture Alignment

沿用既有 Architecture，無新架構決策。Application 擁有 input contract、cache keys、Editor baseline、provenance／lifecycle；Domain 的工程門檻不變；Algorithms 擁有共用評估；Infrastructure 使用 Application validation；Presentation 只顯示並呼叫原staging／guard。

single source of truth：數值為正式builder／request的禁接點；合法性為既有evaluator；來源是當次輸入的只讀紀錄；基準與快取僅識別，不推導新條件。依賴維持 Presentation → Application → Domain／Algorithms，Infrastructure → Application contract。

## 風險與取捨

- [人工歷史判定與新重算不同] → B1在proposal及驗收明列，apply前確認；Open／Save不改歷史結果。
- [浮點邊界敏感] → 使用原儲存數值與原公式，不加入epsilon；測試300等號及兩側。不宣稱可恢復來源未保存的精度。
- [數值helper影響其他欄位] → 只處理禁接點，明確整數欄位維持；boundary tests防止跨層依賴。
- [模擬漏洞被誤述為UI事故] → 分開記錄比較函式證據與正常UI可達性，保留所有guard，不要求新增可繞過的流程。
- [舊版程式不能開啟含小數來源的新成果] → 已知原版validator限制；修復後可讀現有格式，回退舊程式不保證讀取這類成果，不自動改檔解決。

## 相容性與回復計畫

先完成正式測試與修正，再執行既有回歸；更新Solver／Workflow實際契約說明後交付。不遷移磁碟Project。Runtime cache升namespace，舊鍵保持不可命中，無須存取或轉換使用者檔案。

回退程式時只丟棄可重建的runtime cache；不得批次round檔案中的禁接點或重寫歷史verdict來迎合舊程式。本次propose不執行部署、回退、主spec同步或封存。
