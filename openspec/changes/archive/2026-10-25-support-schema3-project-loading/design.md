# schema 3 載入適配設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「版本專用入口」、D2「輸入轉換表」、D3「成果轉入歷史」。它們決定哪些舊資料可讀及如何保留。
- **P1 實作前閱讀**：改 load／hydrate 讀 D4／D5；改保存、source inspection 或錯誤處理讀 D6；每組任務閱讀範圍見 [tasks.md](tasks.md)「實作前閱讀」。
- **P2 需要時再讀**：fixture 與驗證讀 D7；schema 4 retained source 細節仍以主規格及 `2026-10-24-unify-result-history-and-validation` 封存設計為準。可先跳過 Solver 搜尋／評分及 DXF recognition。

## 方案摘要

在既有讀檔與 hydration 之間加入 schema 3 純資料適配；先確認版本、驗證原版結構，再轉成現行 rows 與 `ResultHistory`。所有正式採用、顯示、人工編輯、輸出及保存都沿用現行模型。原檔在明確保存前仍是 schema 3，記憶體中只保留一份現行工程真相。

```text
Read JSON --> Validate version --> Schema 3 adapter, if version = 3
          --> Validate canonical payload --> Hydrate staged models
          --> Inspect DXF using existing policy --> Adopt once
          --> Explicit Save / Save As --> Schema 5
```

名詞：「原版結構」指 Git 基線的 schema 3 table／serializer contract；「scalar」是舊單一 `jack_center`／`jack_region_id`；「衍生幾何」只由已保存 pieces／pile snapshot 算出接頭與 Jack 位置，不代表依目前工程規則做合法性評估。

## 決策對照

| 決策 | 選擇與原因 | 取代方案 | 對應規格／任務 |
|---|---|---|---|
| D1 版本專用入口 | 只為明確版本 3 增加已知結構轉換，避免損壞新版被猜補 | 泛用 defaults／猜版本 | 版本 delta「以版本上限…」；1、2 |
| D2 輸入轉換表 | 單 Jack 及未指定斷點有明確舊語意，其他欄位不動 | 覆蓋成目前 UI 預設 | row delta「schema 3 輸入…」；2 |
| D3 成果轉入歷史 | 直接建立 normalized 歷史，重用既有選用衝突表示 | 假造完整 schema 4 檢核結果、重跑 evaluator | 版本 delta「schema 3 舊成果…」；3 |
| D4 metadata 缺省 | 沿既有缺高程／legacy 設計模式 | 填零、猜建型式 | 版本 delta「schema 3 缺少…」；4 |
| D5 單一採用邊界 | prepare 回傳 canonical payload，所有驗證與 hydrate 用同一份 | 只驗證副本卻 hydrate 原檔 | 版本 delta「拒絕時…」及 row 首條；4 |
| D6 保存與 DXF | 不新增版本、不新增 UI，沿既有交易 | 強制另存、立即升版原檔 | 版本 delta「成功儲存…」；5 |
| D7 可追溯 fixtures | 使用真正舊 contract，覆蓋成果及往返 | 新版檔只改標籤 | 全部 scenarios；1、6 |

## 背景與已查證證據

動機見 [proposal.md](proposal.md)「Why」。本次只為已知舊格式建立明確入口。

- Git `c95d333` 的 `project_persistence.py` 宣告 `PROJECT_SCHEMA_VERSION = 3`；`project_data.py` 的 Strut 使用 `TargetJackRegion`，沒有新 count／regions／指定斷點。
- 同版 `ProjectResultModel.serialize_support_plan()` 保存 pieces、joints、gap、單值 Jack、score、valid、pile／waler centers、reason、breakdown、材料及 shared group；舊 `get_jack_center()` 取第一個 Jack，無 Jack 回傳 `-1`。目前 runtime 改為全部 Jack placements。
- Git 內 Y05／Y29 兩份 `assets/project_cases/.../project.json` 原快照為 schema 3，沒有成果、高程及新設計設定；已實際確認它們目前在 row 欄位檢查失敗。它們不能證明成果已可轉換。
- 現行 `ProjectService.load_project()` 呼叫 `ProjectSerializer.validate_for_load()` 後，仍拿原 payload inspect／hydrate；`hydrate_project()` 又會跑現行 Support result contract。只放寬版本號或只驗證轉換副本都不夠。
- 現行 `ProjectResultModel.deserialize_support_plan()` 直接讀 `jack_placements`，不能拿來直接讀 schema 3 scalar；`result_history_projection.import_legacy_items()` 已能保留隱藏候選及 `legacy_selection_conflicts`，不應另訂多重勾選政策。
- `ProjectDataModel` 的高程與設計設定本來可缺省；Domain 文件 3.1.1 已明定舊檔不補零、Open／Save 與新計算 gate 分開。

## 目標與非目標

目標是明確、可測試、只執行一次的讀取適配，canonical row／歷史模型保持單一真相。保存只用既有 schema 5／result format 1。

不建立跨任意版本 migration framework、不新增可寫 legacy runtime、不增加第二份成果排列、不把本次當成 solver correctness 重整。schema 4／5 原拒絕契約與既有支援入口保持。

## 決策

### D1：版本專用入口

`ProjectSerializer` 保留「版本格式與上限先檢查」的責任。新增回傳 canonical payload 的 preparation 接點（建議 `prepare_for_load()`），版本為 3 時呼叫 Application 小型純函式模組（建議 `schema3_project_adapter.py`），其餘版本走原路徑。`validate_for_load()` 可委派同一 preparation 接點後丟棄回傳值，以保留目前回傳 `None` 的呼叫契約；不能有兩套相容判斷。

Application adapter 接受 mapping、deep-copy 後回傳資料；不讀檔、不操作 Tkinter、不執行搜尋，不 import Infrastructure。凍結舊 table／row 欄位集合與必要欄位，來源為 `c95d333`。只檢查已知 schema 3 原形或原本就支援的完整較新形狀，不依某幾個欄位猜格式後隨意補齊。

版本 `true`、`3.0`、`"3"`、null、非正及未來版本繼續先拒絕。版本 1／2／missing 若內容本來符合原支援結構仍沿舊政策；本次不新增其舊結構轉換。schema 4／5 缺必要欄位不得透過 adapter 救回。

版本 3 標籤但已使用完整較新表示時，原 scalar 成果、schema 4 placement 成果與現行 format 1 歷史須分別以明確完整形狀分流；較新表示沿其原完整結構驗證，不以 scalar defaults 改寫。已是 format 1 時保留原 plan／batch ID 與合法 freshness 證明，不再次 legacy import；原版 scalar 或既有 schema 4 舊容器適配才使用 D3 的 pending 初始化。

替代方案：直接放寬 `TABLE_COLUMNS` 或在 mapper／hydration 補 defaults，會使所有版本及消費端接受不完整資料，故不採用。

### D2：輸入轉換表

| 原資料 | preparation 後 | 保護條件 |
|---|---|---|
| 合法舊 `TargetJackRegion = r` | `JackCount = 1`、`TargetJackRegions = [r]`，移除舊欄 | 不從成果數量回推輸入，不把 r 改成 2 |
| 舊版沒有 `RequiredJoints` | 三個獨立 `{"position": null, "jack_side": "any"}` | 僅完整舊版 row 適用；不共用可變槽物件 |
| 已是完整現行 row 的版本 3 | 原值驗證後保留 | 不降 count、不去重 targets、不清側別／槽位 |
| 同 row 混新舊欄，或只有部分新欄 | 拒絕並指出 table／row／field | 不任選一套覆寫 |
| 其餘共同欄位與 table | 保持原值 | 未知欄位／table、原版已必要欄位缺漏不得靜默刪除或補值 |

必要 table／型別先按原版 contract 檢查，再檢查 canonical table contract 與原有 Domain mapping。目標區域仍是 Preference，新增空槽表示沒有新增指定斷點，不新增工程限制。此處的合法 target 為排除 bool 的正整數；非法型別不強制轉型。

### D3：成果轉入現行歷史

先驗證舊 envelope、result ID 唯一、每案的 type／owner、pieces 型別／有限正長度、原 scalar／來源快照等內部一致性。舊容器重複 ID 不得被 dict 覆寫掩蓋；無 owner、未知 owner、非有限數值及不可解析排列在任何採用前失敗。

直接以既有 `ResultHistory`／`PlanRecord`／`CalculationBatch` contract 正規化；可在 `result_history_projection.py` 抽出必要的少量純 helper 共用，但不改 schema 4 的原版驗證或 shared cohort 規則。不要把 schema 3 先冒充 schema 4 並補一整套 `validation_issues`／`not_evaluable_checks` 來通過新版舊成果 validator。

- **支撐**：保留原 ordered pieces、owner、score／breakdown、材料及可用原計算資料。由原 pieces 與 saved pile snapshot，重用純幾何 projection 得到全部 Jack placements／joints；先用舊版規則核對 saved scalar，不能套目前工程高程／piles／材料重新評估。唯一 Jack 核對中心及 region；多 Jack scalar 只代表第一個 Jack；零 Jack 接受舊 sentinel／serializer 占位，不製造 Jack。中心使用現行結構投影具名容差，fixture 必須證明與原 serializer 數值相容；不增加新的工程容差。
- **圍令**：重用 `_waler_material_pieces()` 的已知 pieces 或 segments＋tail 表示轉換，保存完整尾端 Shim，不呼叫尾端修復、evaluate 或搜尋。明確 `waler_id` 優先，只有既有正式支援的 result ID fallback 可用，不猜其他命名。
- **來源及選用**：重用既有 legacy import 的 grouping、visibility 交集與 `legacy_selection_conflicts`。每構件唯一有效舊勾選才建立選用；多個時保留衝突且不指定一案。已保存明確 manual 來源保留，缺可靠來源標 unknown。不把方案內容相同當成同一歷史而合併。
- **時間與分數**：整案 `last_calculated_time` 原值放回模型；沒有逐批次時間就用缺值。score／breakdown 是原計算資訊，不能當目前合法性或可比較的搜尋證明。保存新 ID 及明確來源容器標籤可用於追溯，不宣稱恢復過去全部計算次數。
- **狀態**：轉入 normalized 模型後單案／組合一律 pending；舊 valid／reason 不成為當前 proof，也不新增舊 verdict 展示歷程。缺新式 issues 是尚未按新規則驗證，不能偽裝已完成檢核。顯示與輸出讀同一份現行歷史，不並存另一份 authoritative scalar 排列或 visibility。

工程上無效但內部可解析的零／多 Jack、700 mm Jack、現在不可購買料長可讀；與原始 pieces／原 scalar 自相矛盾仍拒絕。幾何結構推導不改變 pieces，不等同工程 evaluator。

替代方案：開檔重跑 evaluator／Solver 會改判定、需要缺少的高程並可能改排列；逐筆丟錯後載入會違反成果保留與原子交易，均不採用。

### D4：metadata 缺省及旁路沿用

`member_elevations` 缺少仍是未設定；`support_design_settings` 缺少仍是 `None`／legacy 模式，保留自由 Zoning／逐支材料與原本入口 gate。`engineering_constraint_sources` 缺少不猜來源，保留 BeamPositions／四個角撐輔助長度的數值語意。存在的選用 metadata 一律走現行版本／型別／引用檢查，非法區塊不能刪除降級。

Project 資訊與 DXF state／asset／workflow 原值傳遞，沿既有 source inspection、paused Review resume 與 relink 契約，不重辨識 DXF。舊檔沒有高程不阻擋檢視／保存／既有可解析輸出；新計算與人工重算維持全案 gate。輸出保留既有未選、舊勾選衝突及狀態限制，不為 schema 3 開第二套規則。

### D5：同一份 canonical payload 與原子採用

`load_project()` 讀出 raw JSON 後保存原物件不動，呼叫 preparation 得到 canonical 副本，schema 3 適配完成的副本以現行 schema 5／result format 1 表示；此為記憶體表示，不寫來源。接續現行完整結構驗證、staged hydration、結果 history owners／freshness 檢查都用此副本，不能驗證副本後又 hydrate raw scalar。

`LoadProjectResult.payload` 與 `hydrated` 須描述同一份已驗證資料。`hydrate_project()` 的前提仍是 canonical rows／成果，不在 hydration 內另做舊欄位 migration。若 direct caller 需要從檔案格式載入，使用共同 preparation 邊界。

所有可能的輸入／成果結構失敗必須在具副作用的 DXF repair 前完成；先把 hydrated models 建好，再執行既有 DXF inspect policy。若調整呼叫順序，保持 inspect 原有 status、候選來源及既有恢復語意；不藉本次改掉已授權的 source repair。必要時同步調整 `_payload_has_solver_result()`，以辨識 normalized 歷史；raw 的 legacy-no-state 判斷仍從原資料取得。

Main 沿原 load transaction 一次採用新 state。轉換、驗證或 hydration 失敗時原 input／成果／cache／path／dirty 保持；不丟單筆後開啟。成功 Open clean，純顯示不修改工程 rows。錯誤沿既有 persistence error 包裝，補足 table／row／result／member 與底層原因，不新增成功開檔確認。

### D6：保存及相容邊界

`PROJECT_SCHEMA_VERSION` 保持 5；正式保存輸出 canonical input 與 `ResultHistory` format 1，scalar 不再寫回。Save 沿現有覆寫／`.bak`／atomic replace／managed DXF rollback；Save As 沿原目的地策略。這次不新增強制另存、升級警告對話或批次處理。

只有明確成功保存才更新 path／dirty；未保存不改來源 JSON、不建 Project 升版檔。Save 失敗的 JSON／DXF 恢復與 recovery artifact 行為不變。schema 3→5→5 必須保持方案、選用／衝突、來源、原整案時間與 missing metadata，第二次開檔不再建立新 legacy 批次或重設 ID。

回用舊程式須保留原 schema 3 檔或既有備份；不提供 schema 5→3 降版，避免歷史被舊版忽略。這是相容讀取，不承諾新格式能被舊程式讀取。

### D7：驗證資料及完成門檻

先從 `c95d333` 取兩份 schema 3 正式 Project 的原 JSON 作固定 fixtures，記錄 commit／原路徑／雜湊。成果 fixtures 依同 commit 的 serializer 與原有測試模型製作：在隔離暫存環境執行所需舊版純模型／serializer，或逐欄按該明確輸出建立固定 JSON 並與舊 serializer 對照；不能用新版 canonical payload 改標 3。fixtures README 須區分原封存實檔及按原 contract 建立的測試案例，不能宣稱後者是使用者實案。

案例至少含普通／雙路支撐、柱梁 snapshot、多個 Waler 候選／尾端 Shim、manual／unknown、隱藏／多重勾選、null／空／部分成果、零／多 Jack、內部矛盾與非有限值。驗證材料次序／長度與數量、原時間、選用及 metadata 缺省；mock 搜尋／工程 evaluator 為被呼叫即失敗，證明開啟與保存沒有暗中重算。

先跑新增 schema 3 與最近 persistence／history 測試，再跑 Application boundary、Project state transaction、DXF load／save 及輸出相關回歸，最後跑完整 unittest discovery。不得刪除或降低 schema 4／5 的拒絕測試；原禁止 schema 3 的明確案例才依本次 delta 更新期望。

## Architecture Alignment

沿用既有架構，不改依賴方向。Infrastructure 的 serializer 負責格式檢查／轉換入口與 IO；Application adapter 負責純版本資料轉換及 normalized model coordination；Domain／Algorithms 的既有純 projection 可重用，不加入 filesystem 或 UI。Presentation 繼續只接收現行 staged model。Implementation 不需修改 Solver 搜尋模組；若擬修改保護清單檔案，須先依 AGENTS 閱讀 SOLVER 及相關測試並確認沒有擴大 scope。

正式輸入 single source of truth 是 canonical `ProjectDataModel`；成果是單一 `ResultHistory`。raw JSON 只在載入 staging 用於格式辨識與錯誤，不成為可編輯的第二份工程狀態；舊原始計算資訊不能反向覆蓋目前工程輸入。

## 風險與取捨

- **舊成果樣本覆蓋不足** → 兩份既有實檔無成果，必須先固定原 serializer 對照案例；發現另一種合法舊結構時明列證據修訂，不能自作 fallback。
- **較舊格式在版本 3 期間曾變動** → 支援範圍以已查證的正式 contract 及原本可讀較新表示為準；原版必要欄位缺漏、任意混合格式不猜補。
- **舊 scalar 的邊界與新純 projection 不同** → 原來源 snapshot 與明確舊規則核對，只推導結構；若實際有差異用 fixture 指定相容解讀，不改工程邊界。
- **適配副本沒有被所有接點使用** → service／serializer／hydrate 的整合測試比對同一 canonical payload，驗證無 scalar 殘留及零重算。
- **多重舊勾選無法直接變成唯一選用** → 沿既有 conflict 狀態全部保留，讓使用者使用現有選用操作處理。

## 上線與復原

實作完成並通過 focused／regression／OpenSpec implementation verification 後才更新 README、ARCHITECTURE、WORKFLOW 的相容性段落及交付新版。主規格同步與封存另依專案流程執行，本次提案不提前改長期真相。

功能撤回可停止 schema 3 adapter dispatch，原本 schema 4／5 路徑不變；尚未保存的原檔未被轉換，明確另存可保留原檔，明確覆寫則沿既有備份復原。不得以 Git reset／checkout 或重寫使用者專案作為回復步驟。

## 尚待問題

無待產品決策；adapter 檔名及最小 helper 切分屬實作選擇。任何需要丟成果、填高程、變更工程規則或新增救援模式的發現都超出本設計，須先回報差異。
