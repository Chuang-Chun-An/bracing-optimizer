# 歷史成果保存與目前驗證相容性

## 閱讀導航

- **P0 現在必讀**：「選用成果狀態可保存且不重驗載入」「部分成果仍須通過來源與完整 shared 結構驗證」與新增歷史格式。
- **P1 實作前閱讀**：design D7、既有 row／schema 邊界，tasks 第 1、8 組。
- **P2 需要時再讀**：高程／DXF binding 格式保持；可先跳過來源資產複製細節。

## MODIFIED Requirements

### Requirement: 以版本上限與現行結構共同判斷是否可載入

系統 SHALL 分開判斷版本標籤及實際資料結構。現行版本上限為 5；schema 5 須符合新歷史契約，schema 4、支援的較舊或缺版本標記須符合原可解析 row／成果結構，才可適配進新模型。版本低不保證可讀，版本未來或型別非法須拒絕；不得為載入而猜補舊 row 欄位、修復壞引用或執行搜尋。沒有新歷史的相容舊成果可在記憶體保留，當前驗證待更新，不自動另存或 dirty。

#### Scenario: schema 4 結構完整
- **WHEN** schema 4 含現行可解析 rows 與原格式結果
- **THEN** SHALL 可開啟及保留方案，不要求先重新計算

#### Scenario: 舊標籤但結構損壞
- **WHEN** 版本雖低於上限但原有必要欄位缺失或數值非有限
- **THEN** SHALL 在採用前拒絕並保留目前 Project，不以版本相容跳過結構檢查

#### Scenario: missing — 缺少版本號但符合現行結構
- **WHEN** Project JSON 缺少 `schema_version`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，保留可解析歷史／選用並標 pending，不寫來源或 dirty。

#### Scenario: older — 較舊版本號但符合現行結構
- **WHEN** Project JSON 的整數 `schema_version` 小於 `4`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，不因標籤舊補缺欄位；當前驗證 pending。

#### Scenario: current — 現行版本正常驗證
- **WHEN** Project JSON 的 schema_version 等於 5
- **THEN** SHALL 按 schema 5 歷史 contract 驗證型別／引用及排列結構，通過才採用；工程 context 過時可保存為 pending。

#### Scenario: future — 高於支援版本
- **WHEN** Project JSON 的整數 schema_version 大於 5
- **THEN** SHALL 拒絕高於 5 的 Project，提示較新程式並保留目前 Project／path／dirty。

#### Scenario: old-structure — 版本舊或缺少且無法通過現行格式驗證
- **WHEN** Project 缺少或使用受支援的較舊版本標記，但不符合可解析的舊／新結構
- **THEN** SHALL 拒絕不符合支援結構的檔案，列可行修正方向且保持目前 state，不猜補 rows 或 scalar Jack。

#### Scenario: 舊格式即使改版本標籤仍拒絕
- **WHEN** 不支援的 scalar Jack／缺必要結構檔案僅被改標為 schema 5
- **THEN** SHALL 只改標籤不能豁免結構，缺必要 contract 須整筆拒絕，不猜補資料。

#### Scenario: 現行成果結構須完整
- **WHEN** schema 4 input 合法但 Support results 仍只有舊的單值 Jack center／region 或缺少完整 facts
- **THEN** SHALL 缺原版必要 facts／仍用不支援 scalar Jack 的舊檔拒絕，不藉新歷史適配放寬壞結構。

### Requirement: 成功儲存一律寫入現行版本

成功 Save／Save As SHALL 寫入本次現行 Project schema 5 及明確版本的成果歷史格式；input row contract、Review version 與高程資料語意不變。新版本可開啟結構仍符合原支援格式的 schema 4／相容較舊標記專案，於記憶體適配，不因開啟而覆寫來源或標 dirty。未來 Project 版本與非整數／bool 版本仍在採用前拒絕；舊版程式因版本上限應拒絕新歷史檔，不靜默忽略方案。

#### Scenario: 開舊檔另存
- **WHEN** 新程式開啟相容 schema 4，使用者另存
- **THEN** SHALL 寫 schema 5、保留可可靠適配的方案及選用；開啟至另存前不修改原檔

#### Scenario: 相容舊標籤檔案再次儲存
- **WHEN** 使用者開啟缺少版本號或版本號小於 `4`、但結構符合現行 schema 的 Project，之後成功儲存
- **THEN** SHALL 只有明確成功 Save／Save As 寫 schema 5／result format 1，保留所有可解析歷史與選用，不重驗、不猜過去計算次數。

#### Scenario: 僅開啟或關閉而未儲存
- **WHEN** 系統成功載入缺少版本號或版本號小於 `4` 的相容 Project，且使用者只開啟或關閉而未實際執行成功儲存
- **THEN** SHALL 不寫回來源、不改版本／dirty，也不執行結果驗證。

### Requirement: 新格式成果一致性與工程合法性必須分開

成果保存 SHALL 嚴格驗證型別、有限正長度 pieces、唯一 identity、可解析排列、批次／構件／選用引用及內部衍生 facts 一致性；未知引用、重複 ID、非有限數值及矛盾結構須在採用前整筆拒絕。布局不符合目前長度、材料、柱梁、JackCount、必要接點、高程或 shared 關係，屬待驗證／工程問題，不得僅因此阻擋保存及載入歷史。不得執行搜尋或工程 evaluator 以決定能否載入。當前問題與無法驗證狀態可保存，不虛構 valid。結構所需的 pieces 衍生內部一致性檢查不等同依當前工程條件驗證。

#### Scenario: 舊排列與目前長度不同
- **WHEN** 保存方案自身結構完整，但工程長度已修改且尚未結果驗證
- **THEN** SHALL 允許 Save／Open，保留排列、勾選與待驗證，不以 context stale 視為結構損壞

#### Scenario: 非有限或錯誤正式引用
- **WHEN** 方案含 NaN、未知 member 或選用指向不存在的 plan
- **THEN** SHALL 整筆拒絕，原正式 Project、path、dirty 及檔案保持不變

#### Scenario: 無Support成果的Project
- **WHEN** canonical schema4 Project的Support result為null／不存在
- **THEN** SHALL 允許沒有 Support 結果、空成果或只含 Waler 的 Project，不虛構支撐方案或必填假評估。

#### Scenario: Count-invalid 成果不是結構毀損
- **WHEN** input數量2，但已確認保存的invalid result只有一支／零支Jack，actual placements完整一致
- **THEN** SHALL 允許可解析的零／一支 Jack 排列保存，保留實際 pieces；最新合法性依證明或 pending，不修正數量以載入。

#### Scenario: 結構矛盾整筆拒絕
- **WHEN** 任一 actual pieces／衍生 placement 的內部索引、center、order、count 或正式引用自相矛盾；不含單純與目前工程 piles 不同
- **THEN** SHALL 非有限數值、壞 piece／owner／plan 引用或結構矛盾整筆拒絕，保留目前正式 state。

#### Scenario: 保存的工程verdict維持
- **WHEN** parseable engineering-invalid成果的projection及metadata結構正確
- **THEN** SHALL 有當前 freshness 證明的最新驗證可恢復；舊 saved verdict 無新證明時顯示 pending，不因 Open 重新評估。

#### Scenario: Minimum null 恢復
- **WHEN** 新格式成果min_jack_distance保存為null
- **THEN** SHALL 保留 null 及其可解讀狀態，缺證明則待驗證，不用 0／Infinity 替代或憑 null 宣稱無 pair 已通過。

### Requirement: 選用成果狀態可保存且不重驗載入

schema 5 SHALL 保存全部方案、批次及唯一勾選，以及最新各方案／組合的狀態、原因與適用目前資料的證明。型別、支援版本、引用與證明對應 SHALL 完整驗證；證明缺失／目前語意不相同則顯示待驗證，不用舊 saved verdict 補綠燈。Open／Save／Save As 不執行 Solver 或結果驗證，不保存歷次合法性版本。新格式載入適用性證明的語意過時不得當成輸入結構損壞；格式本身損壞仍須拒絕。舊相容檔缺新 metadata 可適配為來源未知的既有保存方案，最新驗證預設待驗證，不猜造歷史。

#### Scenario: 新格式往返
- **WHEN** 有三個歷史方案、一個勾選及待驗證組合，Save 後 Open
- **THEN** SHALL 恢復三案、相同勾選與提示，不新增計算或驗證

#### Scenario: 驗證版本不相符
- **WHEN** 最新判定的工程規則版本已過時，而方案結構正常
- **THEN** SHALL 開啟為待驗證，不沿用舊通過、不執行自動驗證

#### Scenario: 部分成果往返
- **WHEN** 部分構件沒有勾選方案而其餘歷史仍在，使用者 Save／Save As 後 Open
- **THEN** SHALL 恢復全部現存歷史、選用、缺失與目前狀態，不把一般修改後保留的方案在 Save 時刪掉。

#### Scenario: 舊相容檔沒有 lifecycle metadata
- **WHEN** Project 符合既有現行結構但缺少新選用 metadata
- **THEN** SHALL 保留可解析歷史，來源未知、當前驗證 pending，不猜全域批次或過去計算次數。

#### Scenario: 新狀態矛盾
- **WHEN** metadata 聲稱完整目前分區涵蓋，但缺少所列必要 member 或包含未知成果引用
- **THEN** SHALL 對未知引用／型別損壞整筆拒絕；只有可解析證明語意過時可 pending，不能丟單筆後部分載入。

### Requirement: 部分成果仍須通過來源與完整 shared 結構驗證

新歷史格式 SHALL 驗證每個實體方案有存在的正式 member、其排列及歷史關聯可解析；內部必要配對引用不得懸空。若目前 shared membership／piles／必要接點與計算時不同，或刪除其中一支後只剩 partner 的歷史，SHALL 允許保存存留構件的方案並標待驗證／無法完成，不強迫歷史按目前群組成對存在。當前共同排列是否合法留給結果驗證，不以複製另一 lane／刪 partner 歷史補齊。source snapshot 若保留只能當計算資料，不當目前 piles；新式評估 facts SHALL 以目前驗證產生並標新鮮度。

schema 4 舊格式若有 `retained_design_source` v1，SHALL 先依其明確 set_id 跨全部來源容器檢查原資料結構的 shared 完整性、唯一 lane、ordered pieces 及 actual Jack facts，不要求每個目前分區容器各含兩 lane，也不得混用另一 set 的候選補齊。合法舊結構再轉為 normalized records／batch；此為結構適配，不執行目前工程重驗。schema 5 不再用此欄位作 shared 結構或 runtime 拼回依據。

**Reason**: 已實作的舊契約允許以 retained source 跨容器驗 shared；新模型必須讀得進既存資料，但不能永久並存兩套分組真相。

**Migration**: v1 跨容器驗證只留於 schema 4 adapter，同 set 轉同一既有成果批次；新格式用直接的 plan／batch 引用與目前結果驗證，刪 partner 後的合法存留歷史不再因舊容器規則拒存。

#### Scenario: 改雙路分組後保存
- **WHEN** S1／S2 共同排列歷史仍存在，但目前分組已改
- **THEN** SHALL 可保存並重開為待驗證，不報原 schema 4 的 source-group mismatch，也不默默改寫排列

#### Scenario: 部分普通分區含完整 shared 單位
- **WHEN** Z1 缺普通 S3，但 G1 的兩支成果均存在且結構、有效 piles 及 source 相符
- **THEN** SHALL 允許保存／載入全部現存方案，兩 lane 各計材料；當前契約是否通過由最新驗證決定。

#### Scenario: 半組或 stale piles
- **WHEN** schema 5 的歷史與目前 group／piles 不同，或 partner 已真正刪除
- **THEN** SHALL 允許 schema 5 保留存留歷史並標待驗證／無法完成；資料自身型別／懸空 plan 引用仍拒絕，不 clone 補 partner。

#### Scenario: 明確改派後仍可驗證完整兩 lane
- **WHEN** schema 4 中 G1 兩 lane 分別位於 A、B 容器，同一 retained set_id 且原資料結構完整
- **THEN** SHALL 可載入並跨容器檢查原資料完整性，同 set 轉同一既有批次的兩個實體方案，最新工程驗證為 pending，不複製 lane

#### Scenario: 不同原方案不能拼出完整雙路
- **WHEN** schema 4 中兩 lane 來自不同 retained set_id 卻被申報成同一完整來源，或來源內重複 member／排列矛盾
- **THEN** SHALL 拒絕不一致舊結構，不任取候選、平均排列或從另一 set 補 missing lane

## ADDED Requirements

### Requirement: 歷史格式須保存唯一方案批次與選用

新成果格式 SHALL 有明確 format version、唯一方案與批次身分、逐構件目前選用、實際排列與人工標記、可靠的時間／來源及最新驗證。多個方案可有相同排列，但不得因同一事件重送重複建立。批次只引用現存方案；刪除構件同步修剪批次，空批次移除。新檔不得同時保存可互相矛盾的另一份 authoritative visible／valid 狀態。恢復既有檔時來源不可靠者 SHALL 顯示「既有成果／來源未知」及時間缺值，方案數不冒充曾計算次數。

schema 4 存在有效 `retained_design_source` v1 時 SHALL 以同 set_id 全範圍對應同一既有成果批次，而非每個拆分容器一批；不同 set 保持獨立，不依目前分區／同名／相同排列合併。schema 5 SHALL 只寫 normalized 方案與批次，不再寫 `retained_design_source` 欄位或另存一份原容器副本；原 `support_design_settings` v1 內容不因結果適配改動。

#### Scenario: 舊檔只有 Top 5 保存結果
- **WHEN** 舊檔有五個 Waler 方案但無可靠逐次計算身分
- **THEN** SHALL 保留五案與可解析原選用，顯示既有成果來源，不宣稱曾計算五次

### Requirement: 舊格式多選衝突不得默默丟失

舊相容檔同構件多個勾選無法滿足新唯一選用時，SHALL 保留所有方案並清楚回報需選一案；不得按第一筆、最新或最低分代選，不得刪除其餘方案。衝突構件在未解決前無有效唯一選用，組合顯示未完成／選用衝突；載入不自動驗證或寫來源。新 schema 5 本身若存入多選則是結構錯誤，應拒絕。

#### Scenario: 舊檔 W1 同時勾兩案
- **WHEN** 載入可解析的舊資料有兩個 W1 可見方案
- **THEN** SHALL 保留兩案並呈現選用衝突，等待使用者明確選一案，不由 loader 代選

### Requirement: 設計設定必須完整往返且不得推測舊分組

schema 4 已保存的 `support_design_settings` v1 SHALL 依原契約驗證並載入；適配及保存為 schema 5 時 SHALL 原樣保留 form／zone 身分、名稱、引用、材料、歸屬及空值，不重新分配 ID、合併同名或猜測分區。提供區塊時的型別、版本、唯一性、引用及 row 材料投影檢查維持，非法區塊整筆拒絕；目前材料料長是否適用於某個歷史排列由結果驗證判斷，不混同 row／設定結構矛盾。新專案仍初始化空 v1，缺區塊 legacy 仍缺省，Project／Review 各自 v1 不互相覆寫。結果格式升版不改 v1 設定格式或重新做正式匯入交接。

**Reason**: 舊設定區塊已可保存；不能為統一成果格式重建設定或把設定模式與舊成果清除例外綁定。

**Migration**: 原 v1 設定 serializer／resolver／匯入 mapping 保持，只改結果適配與後續 pending 政策。

#### Scenario: 新設定保存重開
- **WHEN** A、B 區引用 T01，另有同名 T02，T01 材料空白，schema 4 載入後另存再開
- **THEN** SHALL 原值保留兩個型式身分、引用、區名、材料空白與歸屬，不因 schema 5 合併或重編

#### Scenario: 提供區塊但引用不一致
- **WHEN** 設定引用不存在型式，或正式 row 材料投影與分區型式矛盾
- **THEN** SHALL 整筆拒絕並指出位置，不刪欄位退回 legacy，也不靠結果驗證修補壞設定

#### Scenario: 缺少新設定不自動建型式
- **WHEN** 相容檔案未含設定區塊
- **THEN** SHALL 保留缺省，不依 Zoning／材料／幾何猜清冊；結果歷史仍走新統一保存契約

#### Scenario: 手動新專案保存空 v1
- **WHEN** 手動新專案尚無分區／型式而 Save 再 Open
- **THEN** SHALL 原樣保存空 v1 及新模式，不能誤降為 legacy

### Requirement: 缺設定區塊的專案必須保留 legacy 編輯模式

沒有 `support_design_settings` 的相容專案 SHALL 在載入、clone、一般編輯、保存與重開後持續缺省；Main 自由 Zoning／逐支材料及新入口隱藏、Review 新設定入口停用提示維持，不自動升級 v1。成果政策則 SHALL 與 v1 相同：改材料／改派只保留全部方案與勾選、標 pending，不依舊 legacy 清除／成果確認旁路。Project／Review 模式矛盾與存在但非法設定仍在採用前拒絕。legacy 原匯入辨識／rows／設定缺省交接不因結果 schema 升版改變，不新增清冊遷移。

**Reason**: 需保留上游已實作的編輯模式，而明確取消其 legacy 成果清除例外。

**Migration**: 保留缺省設定狀態與 UI gate，成果一律使用 normalized 歷史及 pending；本次不是 legacy→v1 設定轉換。

#### Scenario: legacy 編輯並保存重開
- **WHEN** 缺設定區塊的舊專案自由改分區／逐支材料後 Save／Save As 再 Open
- **THEN** SHALL 保留缺區塊及編輯方式，方案／勾選保留且 pending，不執行舊清除或建立型式

#### Scenario: 非法 v1 不可退回舊模式
- **WHEN** 設定為 null、未知版本或引用矛盾
- **THEN** SHALL 整筆拒絕且保留目前 Project，不移除區塊再載入

#### Scenario: 舊暫停 Review 完成並保存不升級
- **WHEN** legacy 恢復原 paused Review，完成附加／取代後保存重開
- **THEN** SHALL 保留原無新清冊的交接及 Main 編輯模式；本次正式成果的後續修改不得再走舊換料清除路徑

### Requirement: 材料問題與分區保留狀態不得被當成檔案毀損

schema 4 含合法 v1 設定、保存的材料 invalid 問題、明確 retained source 關聯及跨區 shared 時，SHALL 可按原資料結構讀取並轉為逐構件歷史，不能因它來自舊換料同步／分區拆分而拒絕。`retained_design_source` 的格式必須為精確 v1 object、非空 set_id、正確 Support owner／lifecycle；未知版本、bool 版本、錯型別、缺 set、重複同 member、原資料缺必要 shared lane 或混合來源排列仍拒絕。合法同 set 全部容器轉同一既有批次，各實際方案與選用／來源／原時間保留；不沿舊材料 verdict 恢復目前通過。latest validation SHALL 為 pending，載入不重驗工程或重新拆分。

保存為 schema 5 SHALL 不再寫 `retained_design_source`，但 `support_design_settings` v1 完整原值往返；重開新檔只用 normalized plan／batch，不依舊容器拼回。同 set 只表示同一既有成果來源，不能宣稱一次新求解或猜補歷史時間。原規格兩種設定模式的成果清除差異取消，結構／工程分離適用全部可載入專案。

**Reason**: 已實作 serializer 與 Python fixtures 已能產生此類 schema 4 資料；只支援沒有 retained source 的舊檔會丟失或拒絕合法歷史。

**Migration**: 舊 retained source 只讀，按 set_id normalize 成新批次；新檔停止寫該欄位，不刪方案或改 v1 設定來規避適配。

#### Scenario: 新規格不符成果往返
- **WHEN** schema 4 保存乙標籤、含 3000 mm 的人工排列及舊材料問題，載入後另存 schema 5 再重開
- **THEN** SHALL 保留實際排列／來源／勾選、目前材料來源與 v1 設定，latest validation pending；不重驗、不把舊 issue 當新的有效判定，也不寫 retained source

#### Scenario: 暫時跨區仍保留原雙路配對
- **WHEN** schema 4 同 set 的 G1 兩 lane 位於不同分區且舊結構完整
- **THEN** SHALL 轉為同一既有批次的兩個實體方案，保留原選用及目前歸屬；不為每個容器建立獨立批次或複製 lanes

#### Scenario: 同一 set 的拆分容器只建立一個既有批次
- **WHEN** 兩個來源候選分別有不同 set_id，各自又因分區拆為兩容器，共四個容器
- **THEN** SHALL 只得到兩個既有成果批次，每個 set 的所有實體方案同批，不能按容器／目前分區切成四批

#### Scenario: 相同排列但不同 set 不合併
- **WHEN** 兩個 set_id 保存完全相同的實體排列
- **THEN** SHALL 保留兩個獨立批次及各自方案，不以 layout hash 或同名分區合併

#### Scenario: 非法 retained source 仍拒絕
- **WHEN** 舊來源為未知版本／bool 版本／空 set_id／壞欄位型別，或 set cohort 缺 lane／重複 member／混來源排列
- **THEN** SHALL 拒絕舊檔且保留目前 state，不刪掉欄位後假裝一般舊容器，也不以 pending 豁免結構毀損

#### Scenario: 適配與保存不呼叫舊成果路徑
- **WHEN** 載入合法舊 retained source、Save 為 schema 5 並重開
- **THEN** SHALL 不呼叫換料 issue 重驗、容器 regroup、source consolidation 或搜尋；只做結構適配及 normalized 保存，Project／Review v1 各自原值保留
