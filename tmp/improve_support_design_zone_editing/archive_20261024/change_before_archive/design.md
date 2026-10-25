# 設計分區編輯改善的實作設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「單一可編輯識別碼」、D2／D5「原子改號與驗證保留」、D3「來源清單接續」；先掌握型式編輯及連續搬移。
- **P1 實作前閱讀**：匯入修改讀 D4；所有組別對照 [設定規格](specs/support-design-zone-settings/spec.md) 與 [tasks.md](tasks.md)，提交及測試讀「架構對齊」「驗證策略」。D5 的 proof 轉接是實作必要項，不是可選最佳化。
- **P2 需要時再讀**：保存與前置整合讀「相容性與同步順序」「風險與取捨」，以及成果歷史 change 的 design D4／D7／D8；不必重讀 Solver 內部或已被取代的立即材料重驗／拆容器設計。

## 方案摘要

在既有兩頁編輯器內，以可編輯識別碼取代使用者名稱欄位。改號經共用純轉換產生新清冊及分區引用，Main 沿已實作的成果歷史交易提交，Review 仍只改自己的 state。純改號證明工程條件相同後轉接仍有效的驗證 proof；真正換料／改派仍保留全部歷史並標 pending。搬移成功則依來源可見順序恢復接續選取。附加型式撞號退回修正。保存基準是 schema 5／成果歷史 v1／設定 v1。

「原子改號」指型式及全部分區引用一起成功或一起不變；「接續列」指規格定義的來源可見下一列，並非構件編號加一。「相容名稱」只是現有 v1 必填 name 保存值，不是第二個可編輯型式身分。「proof」是目前驗證適用於哪些 input／layout／selection／rule 的證據；「轉接」只把仍有效判定連到等價的新編號，不產生一次新驗證。

## 決策對照

| Decision | 原因／選擇 | 拒絕的替代方案 | 對應 Requirement／task |
|---|---|---|---|
| D1 單一可編輯識別碼 | 直接編輯現有 id，舊 name 僅作相容資料 | 新增 display_code 會增加第二份真相；刪 name 會擴大 schema 變更 | 「型式識別碼必須可由使用者設定並同步引用」／1、2 |
| D2 原子改號與引用 | 共用純轉換，使用原 owner 交易提交 | 只改 UI 字串會斷引用；逐區提交會留下半套狀態 | 同上及「設定引用與刪除必須保持一致」／1、2 |
| D3 來源清單接續 | 搬移前快照、搬移後明確恢復來源 UI state | 永遠選第一筆會跳回頂部；自動選目的會中斷連續加入 | 「左右清單搬移後必須接續來源清單操作」／3 |
| D4 型式碰撞拒絕 | 保留使用者編碼，明示錯誤後重試 | 自動改號或按同材料合併均不符使用者決定 | 「首次匯入必須依附加或取代交接清冊」／4 |
| D5 純改號的工程等價與 proof 轉接 | 共用 history transaction 內完整比較，僅重綁有效 proof | 只略過 pending／cache 會在 freshness 或重開再次失效；全域忽略清冊會漏掉真換料 | 「型式識別碼必須可由使用者設定並同步引用」的驗證保留情境／1.3～1.5、4.3 |

## 現況與證據（Context）

動機及範圍見 [proposal.md](proposal.md)。2026-10-24 重新查核 README、ARCHITECTURE 的設定／歷史 ownership、DOMAIN 末節及 WORKFLOW 最新交易；原分區為 44/44、尚未 sync／archive，成果歷史為 50/50 且在本次更新期間完成同步與封存，位置為 [archive/2026-10-24-unify-result-history-and-validation](../archive/2026-10-24-unify-result-history-and-validation/proposal.md)。現行 `PROJECT_SCHEMA_VERSION = 5`，成果基準以已同步主規格為準，不能回到原分區的 schema 4／成果旁路。

- `domain/support_design.py`：`SupportForm(id, name, material_spec)` 為不可變值；id／name 必須非空、id 依精確字串唯一；`DesignZone.form_id` 指向型式，解析與序列化嚴格檢查 v1 shape。
- 共用 `SupportDesignSettingsDialog`：`add_form` 自動分配 T 編號；型式頁編輯 name，型式清單、分區選單及寬度文字顯示 name；`sync_fields` 在切頁及失焦時刷新。
- `_refresh_members` 刪除／重建兩側列，只恢復仍存在的選取；`move_right`／`move_left` 沒有下一列選取或焦點恢復，`_selected_member` 可能繼續指向搬走的列。
- Main `_update_support_design_detail` 與 `_project_support_design_draft`、Review 工程資料列都以 `form_id / form_name` 顯示，需要一起移除名稱文字。
- `SupportDesignEditing.prepare` 仍比對整體 baseline、建立新 settings 與 rows，但 `_prepare_results` 已經由 `stage_design_result_changes` 接到 `history_input_changes.stage_history_input_change`；不得恢復原材料立即重驗或分區拆容器。
- `result_validation.semantic_input` 會移除型式／分區 name，但保留型式 id 及分區 form_id。`stage_history_input_change` 用該投影判斷 substantive change，`validation_proof` 也用它計算 input signature。查核實測：只將 T1 改為 ST-A 並同步全部引用，rows 相同、方案保留，但 passed → pending，`has_result_effects = True`。因此原稿「rows 不變即無 effects」的假設不成立，需實作 D5。
- 正式成果唯一真相已是 `ResultHistory` 的 PlanRecord／CalculationBatch／selected_plan_ids／current_validation；`result_items` 僅為相容唯讀投影，不能修改它來修復驗證或保存。
- `stage_design_import` 目前對 forms／zones 都呼叫 `_allocate_ids`；需只取消 forms 的碰撞配置。分區 ID 仍屬內部身分，沿既有保留全部 incoming IDs 後配置的策略。
- `test_support_design_settings_gui.py` 目前有改名稱測試，且 `test_only_selected_shared_lane_moves` 以第一次搬移後第二次按箭頭沒有選取為假設；新操作會自動接續，必須改成驗證明確選取者才移動，另外明確清空選取驗證 no-op，不能刪除原保障。
- `test_support_design_integration.py`／`test_support_design_roundtrip.py` 有附加自動型式改號案例；新交易改測碰撞拒絕與修正重試，另保留歷史已改號檔案的載入相容測試。

## 設計目標與邊界（Goals / Non-Goals）

將新的 UI 行為限於共用編輯器與既有三處型式投影，重用設定值、owner adapters 及提交交易。純改號只能改清冊身分／引用，不應觸發材料或工程結果變更。型式與分區保持既有各自識別空間；不增加前綴、長度或大小寫規則，不重構一般構件改名框架。

## 決策（Decisions）

### D1：保留 v1 shape，識別碼是唯一使用者欄位

型式頁保留「識別碼／材料規格／引用分區」清單，將名稱 Entry 換成識別碼 Entry。`add_form` 可沿用未占用 T 編號作可覆寫建議值，不增加 modal prompt。分區選單顯示 `id / material_spec`；Main／Review 唯讀型式顯示 id；寬度資訊顯示分區、id 與材料。所有這些顯示不得再讀 name 作為標籤。

維持 `SupportForm.name` 及嚴格 v1 序列化契約：新型式建立時以當時的有效建議 id 填入 name；之後使用者改 id，不必追著更新相容 name。既有 name 原樣保留。name 不可由 UI 編輯、不用來查找引用或驗證型式唯一性，故不形成第二份編碼真相。這是本 change 的相容實作選擇，並非宣稱資料欄位已刪除。

拒絕直接刪欄位／接受缺 name 的第二格式，因為會改變嚴格保存契約；拒絕新增 code 與隱藏 id，因為現有 id 已適合引用且使用者要求自訂的正是此欄位。

### D2：共用純改號，先完整驗證再替換草稿

在 `domain/support_design.py` 既有不可變清冊旁提供小型具型別的純改號操作（例如 `rename_support_form(settings, old_id, new_id)`）。以既有 `_text` 正規化、檢查舊 id 存在、新 id 唯一，保留 forms 順序與所有其他值，使用不可變替換同步所有 `DesignZone.form_id`；一次建立並驗證完整 `SupportDesignSettings`。同碼回傳原值／等值，不新增通用 rename service。

Dialog 先把目前有效草稿轉為設定值，將成功的改號結果一次替換 forms／zones／current_form／選單 ID 對照及選取。同步順序須先保存目前分區選單選到的 id，再改號全部引用，最後刷新，避免舊索引把新引用覆寫回去。材料等同次欄位也先 staging，只有完整驗證成功才替換有效草稿。

輸入中的識別碼字串與有效草稿分開：空白／重複時保留 Entry 及錯誤，不重設成舊碼，也不允許確定、切型式或切頁時忽略錯誤。`sync_fields` 需有明確成功／失敗結果；呼叫端在失敗時不繼續新增、刪除、切換或搬移。取消／關閉始終能丟棄草稿。刷新設定選取可能觸發 Treeview／Notebook 事件，採小型重入保護及選取相等檢查，避免事件遞迴或重新覆蓋使用者輸入。

提交維持 settings＋assignments callback 及各 owner 的 baseline／revision／fingerprint 守衛。Main 從 `SupportDesignEditing` 經共用 history transaction 採用 D5，不另外恢復舊成果 adapter。成功純改號會改設定並 dirty，但經完整等價與 proof 轉接後不產生 result statuses、不清兩類 cache、不啟動 Solver barrier 或驗證；Review 只更新自己的 revision。改號改回且無其他差異仍是 no-op。只要同次有真實材料／成員等工程變化，就按現行統一 pending 與 cache／snapshot 政策處理；不彈舊清成果確認。

### D3：搬移命令擁有接續選取，普通刷新不自動選列

兩個方向共用一個小型 Presentation 搬移／恢復流程：

1. 以來源 `get_children()` 取得目前搜尋下的穩定 keys 順序；將 selection 與可見 keys 取交集，依可見順序記錄所選集合。沒有選取、缺目前分區或欄位同步失敗即保留狀態返回。
2. 記錄第一個被移動位置，建立其後未選 keys 的候選序列，再接其前未選 keys 的反向序列。只對明確所選 keys 改 assignments。
3. 依原搜尋及資格刷新兩側；從候選序列選第一個仍在來源可見 keys 的 key。清除目的選取／列焦點，來源 `selection_set`、列 `focus`、`see`，最後 `focus_set` 回來源 widget。
4. 同步 `_selected_member` 與寬度／工程詳細資訊至接續 key。來源空時清 `_selected_member`、文字與警告樣式，避免 `_refresh_width` 因 member 不存在提早 return 而留下舊資料。

恢復過程與 queued selection events 必須依目前有效來源及選取重驗；清空目的清單的事件不得反向覆蓋接續支撐。清單順序沿目前 members 順序，不新增數字排序。接續只在成功箭頭操作發生，`_refresh_members` 被搜尋、切區或切頁呼叫時不套用此行為。

拒絕刷新後固定選第一列，因為會把操作帶回頂部；拒絕只做 selection_set，因為鍵盤焦點、捲動與詳細資訊仍可能留在別處。

### D4：附加型式撞號整筆拒絕，分區內部改號保留

`stage_design_import` 在 append 分支先蒐集 current／incoming forms 的精確相同 id，若有衝突，丟出包含所有衝突及「回 Review 修改識別碼後重試」的錯誤。先完成型式／分區名稱衝突與清冊驗證，再配置分區 mapping、建立最終 settings 或寫 caller 的 staged rows；不因同材料或舊同名例外合併。

型式 mapping 為 incoming id 到自身；仍可沿現有 mapping 組裝分區引用，不重建一套交接服務。只有 zones 使用現有 `_allocate_ids`，保留本批未撞號內部 IDs。replace 分支沿用 incoming，舊 Project 型式撞號不參與拒絕。

在 `ProjectService.stage_dxf_review_apply` 的既有隔離／原子 adoption 上測碰撞失敗：Project settings／rows／results／dirty 及正式 ID 不變，Review 原稿可繼續修改。Review 改號命令接受後 revision 會變，重試必須用新 revision／mapping，不能重用失敗 outcome。只改當前操作政策，不限制歷史保存檔中已存在的 T01／T02。

### D5：在共用歷史交易證明純改號，僅轉接仍有效的驗證

沿用 `history_input_changes.py` 已有 typed rename 的「完整前後比較＋有效 proof 轉接」模式，為型式識別碼變動提供小型、限於設計設定的等價檢查。不要在 Dialog 設 changed=false、繞過 transaction，或只令 `has_result_effects` 回傳 false。

等價檢查先驗證兩份完整清冊，再檢查型式數量／順序及所有非識別碼資料、分區 id／名稱與完整引用關係、成員歸屬、rows、材料／庫存／幾何／高程／來源等全部現行 semantic input。僅容許型式 id 一對一替換，以及同一替換套用於所有 form_id。可在局部比較副本以清冊順序建立一致的匿名節點、同步正規化 id 與 form_id，再比較完整資料；匿名節點只證明工程等價，不能用列位置、同材料或舊名稱決定型式身分／實際改號，正式引用仍由 D2 明確改號命令產生。數量、引用邊、材料或其他工程條件不相同，便走原 substantive／pending，不得只刪掉 id／form_id 而失去引用拓樸。

此局部比較只供本次設定交易辨識純改號，**不修改全域 `semantic_input`／signature 格式或規則版本**。在 staging 的 ResultHistory 副本上：

1. 按改號前完整 Project 及 history 檢查原 proof；必須與現行 `validation_proof(before, history)` 完全一致，且確實只有上述純改號差異，才可保留目前各方案及組合判定。
2. 用原判定與原因／驗證時間建立等值驗證資料，只將 proof 重綁為 `validation_proof(after, staged_history)`。保留全部 PlanRecord、批次、選用、原計算時間及方案分數，不呼叫 evaluator、不新增事件。
3. 原本 pending 保持 pending；原 proof 缺失／過期／規則不符則沿既有 freshness 邏輯保持或標 pending，不轉接成有效 verdict。真實換料／改派等非等價變更同樣只 pending；舊判定不能因改號獲得新適用性。
4. 重新產生唯讀結果投影與 persisted payload 後，在同一正式設定提交採用。測刷新、`ensure_validation_fresh`、schema 5 Save／Open 仍接受轉接後 proof。過期 baseline 仍整筆拒絕；改號前驗證 worker 的 proof 不符新 input，沿既有 guard 丟棄，不自動重跑或覆寫新 state。

拒絕全域忽略型式清冊，因為會漏掉真實材料及型式引用差異；拒絕改 `semantic_input` 後不處理版本相容，因為那會讓未改號的既有 schema 5 proof 也全部過時。此方案不新增 proof 版本、schema 或第二套 verifier，只在證明等價的設定交易內重用現有 proof 產生／freshness API。

## 架構對齊（Architecture Alignment）

沿用既有 Architecture，沒有新的依賴方向或 ownership。

| Layer／元件 | 這次責任 |
|---|---|
| Domain | 不可變設定、文字／引用驗證及純改號；不依賴 GUI、Application 或檔案。 |
| Presentation | Entry、清單、焦點、捲動及顯示；只使用設定純轉換與原提交 callback。 |
| Application | 共用 history／pending 交易、純改號完整等價與有效 proof 轉接、附加交接碰撞拒絕；不操作 Tkinter。 |
| DXF subsystem | 沿既有 Review 設定 command／來源綁定與獨立 revision；顯示 id。 |
| Infrastructure | 沿 schema 5／成果歷史 v1／設定 v1 的序列化、既有舊檔 adapter 與 Project 原子保存，不改 shape 或 loader 接受範圍。 |
| Algorithms | 無修改；不增加搜尋、評分或合法性分支。 |

正式清冊唯一真相分別是 `ProjectDataModel.support_design_settings` 與 `DXFReviewWorkflow.support_design_state`；兩者不同 owner，不同步。Project membership 仍只有 row Zoning，Review 仍以 source-bound assignment 保存。Dialog forms／zones 是草稿，name 是非顯示相容值；不另存成員或 display code。正式歷史與目前驗證由 `ProjectResultModel` 的 ResultHistory 擁有；D5 透過 staged API 改 proof，不直接 mutation 相容 `result_items`。目前狀態、材料摘要、人工 Editor 及輸出繼續讀同一份歷史／resolver 投影，不增加另一套工程判斷。

## 相容性與同步順序（Migration Plan）

- 維持現行 Project schema 5、成果歷史 format_version 1、設定 format_version 1、proof／rule 版本與 Review 外層版本。舊名稱、空材料、未完成設定、legacy 缺區塊及歷史已改號資料仍沿現行 loader；schema 4 只按已有 adapter 讀取，成功 Save 寫 schema 5，不寫新的 retained source 或提供降版工具。
- 原分區 44/44 仍未同步／封存；成果歷史 50/50 已同步／封存。main 的 `support-design-zone-settings` 目前只有設定交易、換料、模式分流三條最新契約，缺本 delta 的三個 MODIFIED 基準標題。實作不用等原分區封存；同步前須補齊原分區尚缺條款，與 main 同名者保留／合併既有較新政策，再套本 delta。不能讓原分區的舊 ADDED 恢復材料重驗／拆容器／legacy 清除。此工作另循 sync 流程，本次只更新本 change。
- 本次新的拒絕政策只作用於之後的 append 命令；取代、已保存完成狀態及一般載入不做碰撞重驗。
- 回退到本 change 前、仍支援 schema 5 的程式時，歷史／設定結構仍相容；舊 UI 可能重新顯示相容名稱，型式附加碰撞又自動改號，且其舊 freshness 比較可能讓純改號後資料 pending。這不是可回退至 schema 4 程式的保證，沒有資料降版流程。

## 風險與取捨（Risks / Trade-offs）

- [型式換 key 後選單保留舊 id] → 純轉換覆蓋全部引用，Dialog 一次更新 key／current_form／選單對照，以多區及切頁整合測試保護。
- [失焦驗證及重建清單觸發事件覆寫輸入／詳細資料] → 明確驗證結果與刷新重入保護，跑真實 Tk event loop，不只測 assignments。
- [接續選取讓舊「按第二次無事」假設失效] → 測每次只移明確選取者；測 no-op 前主動清空選取，保留雙路 partner 不自動搬移保障。
- [既有匯入測試都用相同 T01] → 成功 append fixtures 使用不同型式碼；同碼案例改測拒絕，另獨立保留歷史重編檔的讀取測試，不能削弱 persistence assertions。
- [相容名稱仍存在資料內] → 文件明述僅移除使用者欄位／顯示，避免誤以為已刪 schema 欄位；未來刪除需另案。
- [只略過 pending，proof 仍含舊型式碼] → D5 以完整工程等價及有效舊 proof 為必要條件，一起轉接目前判定適用性；測通過／失敗／未完成／原 pending、過期 proof、刷新及重開，不能只測 status_changes 為空。
- [同步較舊 change 恢復換料重驗／拆容器／legacy 清除] → 補齊原分區條款時保留／合併 main 已有的成果歷史三條最新契約與 schema 5，再套本次 delta；這是封存前規格依賴，不能誤寫為程式仍未實作。

## 驗證策略

依 tasks 分組先跑 focused tests，再跑整合及 boundary tests。D5 必測 `test_history_input_changes`、`test_result_validation` 與設計設定／runtime suites：純改號保留 plan IDs／批次／勾選／目前判定與時間、有效 proof 重綁後 freshness／schema 5 往返仍有效、原 pending／過期不恢復綠燈、真實換料／改派仍 pending 且不重驗／拆容器、過時 worker 拒絕。其餘涵蓋自訂碼、多區引用、取消／失敗、全部型式顯示、來源選取／焦點／可見性／詳細資訊、撞號修正重試及歷史 schema 4 相容讀取。

2026-10-24 apply 前查核執行 111 項近距離測試，90 項通過、21 項因 Tcl/Tk 初始化失敗略過，無 failures／errors；這只證明修改前基準，不能當成本 change 已完成或 GUI 驗收證據。實作後需修復測試執行環境或明示限制，執行真 Tk 流程、最終完整回歸、strict validation 與 openspec-verify-change。
