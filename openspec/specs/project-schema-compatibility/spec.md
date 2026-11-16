# 新設定格式、舊案整理與保存相容

## 閱讀導航

- **P0 現在必讀（3 項）**：「以版本上限與現行結構共同判斷是否可載入」「缺設定區塊的專案必須保留 legacy 編輯模式」「舊設定必須經可取消草稿明確轉入新模式」。
- **P1 實作前閱讀**：新設定往返、Save 與缺高程條款；Review 暫停／來源恢復及 Project 隔離讀「Review 分區設定與來源綁定必須往返」；具體 payload 讀 [design.md](../../changes/archive/2026-11-07-unify-design-zones-forms-and-elevations/design.md) D1／D3／D6～D7。
- **P2 需要時再讀**：原 schema 3 成果、選用衝突、人工 scalar Jack 及 DXF repair 原子契約不變；可先跳過 Solver 與輸出欄位細節。
- **分類**：版本／引用／不破壞舊案為 Persistence contract，整理草稿為 Product contract；不以載入進行工程驗證。

## Purpose

本 capability 定義 Project JSON 在版本標籤與資料結構不同步時的相容邊界，使可安全讀取的檔案能開啟，未知未來格式與無法通過現行格式驗證的內容則被明確拒絕。

## Requirements

### Requirement: schema_version 必須是有效整數

Project JSON 的 `schema_version` 欄位不存在時，系統 SHALL 將其分類為 missing。欄位存在時，系統 SHALL 只接受大於等於 `1` 的 JSON 整數，且 MUST 明確排除布林值；字串、浮點數、`null`、`true`、`false`、`0` 與負整數一律是格式錯誤，系統 MUST 在版本分類、結構驗證及採用任何 Project state 前拒絕載入。`schema_version: null` MUST NOT 被視為 missing。

#### Scenario: 非正常 schema_version 一律拒絕

- **WHEN** Project JSON 存在 `schema_version`，且其值為 `"3"`、`3.0`、`true`、`false`、`null`、`0` 或 `-1` 中任一值
- **THEN** 系統 SHALL 以 `schema_version` 格式錯誤拒絕載入
- **AND** 系統 MUST NOT 將該值轉型、視為 missing、進入版本分類或採用任何 Project state

#### Scenario: 只有欄位不存在才是 missing

- **WHEN** Project JSON 完全不存在 `schema_version` 欄位
- **THEN** 系統 SHALL 將其分類為 missing 並繼續執行現行結構驗證

### Requirement: 以版本上限與現行結構共同判斷是否可載入

現行 Project schema 上限 SHALL 升至 6，以保護新設定及輔助身分不被舊程式忽略。schema 6 SHALL 支援合法未轉換舊模式或設定 v2，成果歷史、原 input row shape 及其格式版本維持原契約，不因本案改寫計算 snapshot。schema 5／4 及明確整數 schema 3 SHALL 按既有已知輸入／成果 adapter 可讀，包含標籤 3 但完整較新結構的原相容情況；缺版本／其他舊標籤依原結構已符合政策，不猜版本或新增泛用轉換。

未知未來版本、非整數／bool、非法 metadata、損壞 row／成果引用 SHALL 依原政策採用前整筆拒絕，保留目前 Project、成果、DXF state、cache、path 及 dirty，不刪區塊、不丟單筆、不把壞 4／5／6 降級成 3。新設定 v2／新輔助清冊 SHALL 僅由 schema 6 承載；不能標成舊版讓舊 reader 忽略。產品「第三版」與檔案 schema SHALL 分開，實際載入使用明確版本與結構，不用軟體發布號猜格式。

#### Scenario: 第三版舊格式正常載入
- **WHEN** 使用者開啟符合已知 schema 3 原版結構且無高程的 Project
- **THEN** SHALL 沿原 adapter 保留輸入／成果及未設定，不要求重建或重匯 DXF，也不因載入啟用 v2

#### Scenario: 舊 reader 與未來檔案
- **WHEN** 新設定保存為 schema 6 交給最高支援 5 的程式，或目前 reader 收到版本 7
- **THEN** SHALL 由版本上限拒絕，不能忽略分區高程／輔助設定而假裝成功

#### Scenario: 壞資料不能降級
- **WHEN** schema 6 含非法設定或 schema 4／5 結構毀損
- **THEN** SHALL 整筆拒絕並保留原 state，不剝除新欄位、猜測版本或部分載入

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
- **WHEN** Project 的 schema_version 等於 6
- **THEN** SHALL 按 schema 6 型別／引用／投影與既有成果歷史 contract 驗證，通過才採用；工程過時可保存為 pending

#### Scenario: future — 高於支援版本
- **WHEN** Project 整數 schema_version 大於 6
- **THEN** SHALL 拒絕並提示較新程式，保留目前 Project／path／dirty，不忽略新欄位

#### Scenario: old-structure — 版本舊或缺少且無法通過現行格式驗證
- **WHEN** Project 缺少或使用受支援的較舊版本標記，但不符合可解析的舊／新結構
- **THEN** SHALL 拒絕不符合支援結構的檔案，列可行修正方向且保持目前 state，不猜補 rows 或 scalar Jack。

#### Scenario: 舊格式即使改版本標籤仍拒絕
- **WHEN** 不支援的 scalar Jack／缺必要結構檔案僅被改標為 schema 5
- **THEN** SHALL 只改標籤不能豁免結構，缺必要 contract 須整筆拒絕，不猜補資料。

#### Scenario: 現行成果結構須完整
- **WHEN** schema 4 input 合法但 Support results 仍只有舊的單值 Jack center／region 或缺少完整 facts
- **THEN** SHALL 缺原版必要 facts／仍用不支援 scalar Jack 的舊檔拒絕，不藉新歷史適配放寬壞結構。

#### Scenario: 真正的 schema 3 舊檔
- **WHEN** 整數版本 3 的檔案符合原版輸入與成果結構，但沒有高程或設計設定
- **THEN** SHALL 完整轉換並開啟輸入及全部保存成果，不要求重算或重建

#### Scenario: schema 3 標籤的完整較新內容
- **WHEN** 版本為 3，但已完整符合原本可讀的較新 row／成果結構
- **THEN** SHALL 沿原相容政策開啟，不反向轉成舊欄位或覆蓋既有合法設定

#### Scenario: 明定轉換不擴及其他版本
- **WHEN** schema 4／5 缺必要新欄位，或 schema 2／缺版本仍為舊單值結構
- **THEN** SHALL 沿原結構拒絕政策，不以 schema 3 相容入口補值或重標版本

#### Scenario: 雙圍令限定行為
- **WHEN** 原本可讀 schema 3／4／5 開啟，或現行 schema 6 缺新欄
- **THEN** 舊檔 SHALL 只補空分組、不 dirty、不配對；schema 6 壞檔拒絕且不降級

### Requirement: 成功儲存一律寫入現行版本

成功明確 Save／Save As SHALL 原子寫入 schema 6；未轉換舊模式可以使用 schema 6 保持設定缺省或 v1，不因保存補 v2、補零、改分區或重驗成果。已採 v2 SHALL 完整保存設定、輔助身分、可靠來源及一致解析投影，維持既有成果格式、選用及 current validation 序列化規則。結構合法但工程設定／成果待驗證 SHALL 可保存，不能為了保存啟動 Solver／evaluator。

Open／檢視／匯出／關閉不覆寫來源檔、不因適配 dirty；只有明確 Save 才使用既有 temporary／backup／atomic replace 交易。任一保存驗證／檔案失敗 SHALL 保留原正式檔及目前 dirty，不把部分新 payload 寫回。新檔不能保證舊程式可開，舊來源及原備份保護維持，不提供逆向匯出降版。

#### Scenario: 舊模式另存仍是舊模式
- **WHEN** 舊案沒有確認轉換，只明確 Save As 後重開
- **THEN** SHALL 讀到 schema 6 但仍保留原設定模式、材料／分區及未設定高程，不補新清冊

#### Scenario: 保存失敗
- **WHEN** v2 payload 驗證失敗或 atomic replace 前寫入失敗
- **THEN** SHALL 保留舊 JSON／資產及 dirty，不覆寫部分設定或降版重試

#### Scenario: 開舊檔另存
- **WHEN** 新程式開啟相容 schema 4，使用者另存
- **THEN** SHALL 寫 schema 6、保留可可靠適配的方案及選用；開啟至另存前不修改原檔

#### Scenario: 相容舊標籤檔案再次儲存
- **WHEN** 使用者開啟缺少版本號或版本號小於 `4`、但結構符合現行 schema 的 Project，之後成功儲存
- **THEN** SHALL 只有明確成功 Save／Save As 寫 schema 6／result format 1，保留所有可解析歷史與選用，不重驗、不猜過去計算次數。

#### Scenario: 僅開啟或關閉而未儲存
- **WHEN** 系統成功載入缺少版本號或版本號小於 `4` 的相容 Project，且使用者只開啟或關閉而未實際執行成功儲存
- **THEN** SHALL 不寫回來源、不改版本／dirty，也不執行結果驗證。

#### Scenario: schema 3 保存為現行格式並重開
- **WHEN** 使用者開啟 schema 3 後明確 Save／Save As，再開啟輸出檔
- **THEN** SHALL 寫 schema 6／result format 1，保留全部方案、唯一選用或舊勾選衝突、已知來源及整案原計算時間，不搜尋或結果驗證；重開不再新增既有批次

#### Scenario: 開啟並非同意覆寫
- **WHEN** schema 3 開啟後只檢視、匯出或關閉，未成功明確保存
- **THEN** SHALL 不改來源 JSON 位元內容，不建立 Project 備份或升版檔、不因適配 dirty；既有獨立 DXF source repair 仍依原 workflow

#### Scenario: 另存及保存失敗
- **WHEN** schema 3 開啟後另存成功，或明確 Save 在既有寫檔交易中失敗
- **THEN** 另存 SHALL 保留原 JSON；Save 失敗 SHALL 沿既有備份／rollback 保護原 JSON、managed DXF 及目前 path／dirty，不提交部分轉換

#### Scenario: 雙圍令限定行為
- **WHEN** schema 6 含雙圍令分組及兩份成果
- **THEN** Save／Open SHALL 完整恢復，舊版應以未來版本拒絕，不忽略新分組

### Requirement: 拒絕時提供可行的下一步並保留目前狀態

系統 SHALL 讓拒絕原因可辨識：未來版本指向較新程式；明定 schema 3 轉換失敗須指出版本、table／row 或 result／member 位置及不能解析的欄位／引用，不將所有合法 schema 3 一律指向重新建案。其他 missing／older／current 的 row／table mismatch SHALL 維持既有「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」及底層錯誤。

MUST NOT 依欄位特徵猜檔案版本或提供獨立 legacy upgrade tool；只有明確 schema 3 入口可執行本次明定適配。任一版本、轉換、metadata 或結構驗證失敗 SHALL 在採用前整筆拒絕，保留目前 Project input、results、DXF state、cache、path 及 dirty，不可丟單筆或非法區塊後部分開啟。

#### Scenario: 未來版本拒絕不改變目前 Project

- **WHEN** 使用者嘗試開啟高於支援版本的 Project
- **THEN** 系統 SHALL 顯示需使用較新程式的拒絕資訊
- **AND** 目前已開啟的 Project state 與 dirty state SHALL 保持不變

#### Scenario: 無法以現行格式讀取時不改變目前 Project

- **WHEN** 使用者嘗試開啟 missing／older version、但無法通過現行結構驗證的 Project
- **THEN** 系統 SHALL 顯示「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」及底層驗證錯誤
- **AND** 目前已開啟的 Project state 與dirty state SHALL 保持不變

#### Scenario: current version 的 row schema mismatch 使用相同復原指引

- **WHEN** 使用者嘗試開啟 `schema_version: 4`，但任一 Project row 或 table 無法通過現行 schema contract 的 Project
- **THEN** 系統 SHALL 顯示「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」
- **AND** 系統 SHALL 附上指出 table、row及missing／unsupported field或unsupported table的底層驗證錯誤
- **AND** 目前已開啟的 Project state 與dirty state SHALL 保持不變

#### Scenario: schema 3 成果壞引用
- **WHEN** 輸入可轉換，但某成果指向不存在構件、result ID 重複、材料長度非有限或排列不可解析
- **THEN** SHALL 整案拒絕並指出成果位置，保留原 Project／成果／DXF state／cache／path／dirty，不先採用其餘輸入或成果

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

### Requirement: 選用高程缺少不得被視為舊結構損壞

未轉換舊模式 SHALL 保留原選用高程區塊的缺省語意：缺值為未設定，可 Open／Save，不補零或猜值。已存在 v1 個別高程區塊 SHALL 完整驗證格式／型別／引用，非法不當缺省。v2 SHALL 以分區／托梁高程為權威，容許未設定但不容許非法引用及衍生投影漂移；三類 input rows 不新增高程必要欄位。schema 6 取代本條原 schema 4 寫出標籤，不改舊格式讀取能力。

#### Scenario: 缺高程與 null 壞資料不同
- **WHEN** 舊案缺高程區塊，另一檔案明確給非法 null／未知版本／bool 高程
- **THEN** 前者 SHALL 正常載入為未設定，後者沿原格式驗證整筆拒絕，均不猜補

#### Scenario: 現行合法檔案未含高程
- **WHEN** schema 4 或相容 missing／older label Project 未含高程區塊，其餘現行結構合法
- **THEN** 系統 SHALL 開啟，顯示未設定且不 dirty，不修改 rows 或來源檔

#### Scenario: 舊 rows 本身不合法
- **WHEN** Project 缺少高程且其 input rows 也不符合原有現行契約
- **THEN** 系統 SHALL 依既有 schema error 拒絕，不以高程相容性略過原驗證

#### Scenario: 有區塊但內容非法
- **WHEN** 原三類 member_elevations v1 區塊含未知 format_version、null、float／bool 高程或未知 member 引用
- **THEN** SHALL hydration 前拒絕，不丟區塊部分採用；新設定 v2 的合法 None 高程只出現在其明定可未設定欄位

#### Scenario: 保存未設定與已設定
- **WHEN** 使用者在舊模式只設定一支高程，或 v2 只設定某區高程後明確保存重開
- **THEN** SHALL 恢復各模式權威來源及原未設定者，寫 schema 6，不把未設定補零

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

### Requirement: 選用逐支支撐來源須往返且不補造歷史

schema 4 的選用成果 lifecycle metadata SHALL 支援逐支 Support 來源；存在時 SHALL 保存每個 retained physical plan 的自動／人工／未知狀態，來源引用集合 SHALL 恰與該成果實際保留的 plans 一致，型別及合法值 SHALL 完整驗證。來源紀錄缺漏、額外引用、非法值或錯誤型別 SHALL 使整筆 Open 在採用前失敗，保留目前 state。整個來源欄位或 lifecycle 缺少時 SHALL 沿既有相容政策載入，唯讀呈現未知，不要求 loader 補欄位，也不推測過去人工紀錄。Save／Save As SHALL 保留已存在紀錄與原缺省狀態，不補造歷史、不重跑 Solver 或 evaluator。

ID 修改後的中心高程 SHALL 沿既有選用高程資料格式保存與驗證，不複製到成果來源欄位；成功 A＋A1 重新命名後 Save／Open SHALL 維持新 ID 對應原成果、input 連接、visibility、support_plan_origins、selection provenance、lifecycle current／retained／evaluated IDs 與高程，已確認正式引用不殘留舊 ID；布局、來源值及 engineering／optimization applicability不變。取消、stale 或失敗 SHALL 保持全部舊 ID 及引用。歷史診斷／原始來源文字 SHALL 原樣往返，容許舊 ID，不作目前正式引用；已確認不含 member 引用的擴充亦原值保留。未知 JSON／binding 若不能排除承載正式引用 SHALL 依 impact 規格在改名 staging 拒絕整次修改，不產生部分轉移 payload；signature SHALL 使用 design D4 version 1 明確格式，不以猜測替換補完。此為改名的 staging 規則，MUST NOT 僅因歷史文字／未知擴充存在而新增一般 Open 的拒絕條件。MUST NOT 為上述 metadata 新增 Project schema migration、改 row contract 或啟用同高程連接。

#### Scenario: 逐支來源混合往返
- **WHEN** 同一部分分區保留自動、人工及未知來源的布局，保存並重開
- **THEN** SHALL 逐支恢復相同來源、布局、visibility 與 verdict，不把全區統一成一種來源

#### Scenario: 舊來源缺省不回填
- **WHEN** 舊相容成果沒有逐支來源欄位，使用者 Open 後未實際修改而 Save／Save As
- **THEN** SHALL 保留缺省，來源仍唯讀顯示未知，不寫入猜測的自動／人工標記或新計算時間

#### Scenario: 來源引用或值錯誤
- **WHEN** 已存在的來源 map 缺少某 retained plan、包含不存在的 plan，或含不支援值／錯誤型別
- **THEN** SHALL 整筆拒絕 Open，保留目前 Project、成果、cache、path 及 dirty，不丟來源後繼續載入

#### Scenario: A＋A1 重新命名後成果及引用保存重開
- **WHEN** S1→S1A 或 W1→W1A 等明確改名成功並 Save／Open
- **THEN** SHALL 以新 ID 恢復原成果、visibility、人工／自動／未知來源值、selection provenance、lifecycle current／retained／evaluated IDs 及高程；Waler 改名後的 Strut／Brace FromWaler／ToWaler SHALL 引用新 ID，所有已確認正式 member 引用不殘留舊 ID，原布局及整體 applicability不變，未設定高程仍未設定

#### Scenario: 目標成果引用衝突不覆寫
- **WHEN** 改名會占用已存在的成果 key、高程或同 namespace 目標引用
- **THEN** SHALL 在提交及保存前拒絕整次修改，保留原資料及引用，不產生部分改名 payload

#### Scenario: 改名後歷史文字原樣往返
- **WHEN** 改名成功的 Project 保存並重開，歷史診斷或 DXF 原始來源文字仍含舊 ID
- **THEN** SHALL 恢復新 ID 的正式成果與引用，原樣保留歷史文字；不因文字中的舊 ID 拒絕 Open、不改寫來源，也不將其解析為目前正式引用

### Requirement: 全域來源 version 1 須完整往返與驗證

選用 `lifecycle.global_selection_provenance` 存在時 SHALL 按 design D4 version 1 保存與驗證：selection_id 為 UUID 字串，participant_ids 為唯一 WalerID 有序清單，input_signature 為 version 1 object，其 waler_facts key 集合恰等於 participant_ids；global_ratio_targets、search_policy 與逐支 facts 型別完整、數值有限。相同 selection_id 的 retained copies SHALL 一致。未知版本、型別／集合矛盾或副本不一致 SHALL 在採用前整筆拒絕 Open，原 state 保留。已失效 selection 的歷史參與 ID 不必仍存在目前 input，但 MUST NOT 冒充目前涵蓋。缺省 provenance SHALL 維持缺省；Save／Open MUST NOT 呼叫 Solver／evaluator 或建立新 selection_id。

#### Scenario: 改名後全域來源往返
- **WHEN** W1→W1A 並保存重開，原 selection 存在 version 1 provenance
- **THEN** SHALL 恢復相同 selection_id／參與順序／有效 facts／applicability，全體副本的正式 participant_ids 及 waler_facts key 都對應 W1A，沒有舊正式引用

#### Scenario: 全域來源格式或副本錯誤
- **WHEN** provenance 的 participant_ids 與 waler_facts 不符、版本不支援或同 selection_id 的副本不一致
- **THEN** SHALL 拒絕整筆 Open，原 Project、成果、cache、path 與 dirty 保持不變

### Requirement: 選用高程關聯來源須驗證且不得猜測

Project SHALL 允許保存有明確版本的工程限制來源資料，描述已記錄人工／DXF 限制、來源身分與同次正式 mapping。新 DXF apply 記錄可追溯來源；schema 6 的新模式使用來源 format 2 支援輔助 member 引用、完整可靠來源及可未設定的衍生高程，舊格式來源 v1 仍按原 codec 可讀。Review 外層 version 2、input row shape 與三類整數高程 map 格式維持；不因來源升版猜補 row 或零值。

來源缺省的非空 BeamPositions／四個角撐長度 SHALL 保留並沿原數值語意驗證／計算，不作輔助來源高程資格檢查、不要求重新指定或唯一來源證明、不設 unknown blocker；正式三類構件缺高程仍全案阻擋。來源已提供 SHALL 完整驗證版本、型別、namespace、唯一引用、幾何證據、正式 host 及同一輸出來源一致性，v2 另驗輔助清冊／設定投影一致性。非法／未知版本／壞引用在 hydration 或任何檔案寫入前整筆拒絕，不丟 metadata；純序列化／顯示不做工程重驗、不改高程／限制／dirty。

#### Scenario: 沒有來源與非法來源不同
- **WHEN** 合法舊案沒有來源區塊，另一檔案的 v2 source 引用不存在輔助 member
- **THEN** 前者 SHALL 保留 scalar 並依原語意處理，後者整筆拒絕，不生造身分或丟區塊

#### Scenario: 暫無作用的正式輔助來源
- **WHEN** 新模式托梁有可靠幾何來源，但高程未設定或沒有 active contribution
- **THEN** SHALL 仍可保存該身分與來源，衍生高程未設定，不用零或舊來源值製造有效限制

#### Scenario: 舊檔無來源區塊
- **WHEN** 合法舊檔沒有新增來源資料
- **THEN** SHALL 可開啟並保留非空 BeamPositions／四個角撐長度，通過正式構件高程／關係及原有數值檢查後照原值計算；不要求來源證明／重新指定、不作輔助條件高程資格檢查、不設 unknown blocker，也不猜測或補造來源 metadata

#### Scenario: 非法來源區塊
- **WHEN** 區塊存在但版本未知或正式 host 引用無法唯一對應
- **THEN** SHALL 拒絕載入／保存，保留目前正式 state 及既有檔案，不刪 metadata 假裝成功

### Requirement: 成果高程規則證據缺省代表未驗證

成果 SHALL 以有版本的選用證據記錄高程規則版本及實際採用範圍的工程輸入依據。缺省舊成果 SHALL 可讀、保持原布局／verdict／score／可見性／來源／時間，投影為「尚未依高程規則驗證」，MUST NOT 自動標為非法或已驗證。Open／Save／Save As、單純資料驗證成功 MUST NOT 補造證據或重新計算。

提供的證據 SHALL 驗證結構、版本與正式成果範圍；非法 metadata SHALL 拒絕整筆採用，不能以降級未驗證方式掩蓋損壞。證據 SHALL 隨實際布局保留／刪除／明確改名原子同步，改名只轉移身分引用，不視為新計算。新規則計算成功採用才 SHALL 建立本次實際計算範圍的證據；不升級未參與的舊布局。

#### Scenario: 保存不升級舊結果
- **WHEN** 使用者開啟合法舊成果、保存後重開
- **THEN** SHALL 保持未依高程規則驗證，不修改其 verdict／score／時間或為了保存而啟動工程計算

#### Scenario: 只重算部分範圍
- **WHEN** 新計算正式採用 S1，S9 舊布局依政策保留
- **THEN** SHALL 僅為 S1 寫入此次高程規則證據，S9 仍為未驗證，不以全案資料 gate 已通過升級它

### Requirement: 全域來源禁接點有限數值須完整往返

schema 4 Project 的 version 1 `lifecycle.global_selection_provenance.input_signature.waler_facts` 中，`forbidden_points` SHALL 接受有限整數或浮點數，包含非整數值；Save／Open SHALL 保留原數值、順序與同 selection 副本一致性，不因數值型別表示拒絕，不截斷、round、clamp 或丟棄位置。此接受範圍 MUST NOT 放寬 total_length、purchasable_lengths、schema/version、高程或其他明確整數欄位。MUST NOT 新增 schema migration、來源升版、Solver 呼叫或歷史 verdict 重驗；缺省 provenance 仍缺省。

#### Scenario: 浮點禁接點來源可保存重開
- **WHEN** 現行結構合法的成果來源包含 `[3500.0, 4000, 4500.25]`，並經 Save／Open
- **THEN** 相同數值、順序、selection_id、來源副本、布局、保存 verdict 與 applicability SHALL 完整保留
- **AND** 系統 MUST NOT 呼叫 Solver／evaluator 或自行補造新 selection

#### Scenario: 舊整數來源與無來源成果
- **WHEN** 合法舊成果來源僅含整數，或根本沒有 provenance
- **THEN** 系統 SHALL 沿既有保存／載入政策處理，不為了本次修復補寫來源或重判合法性

#### Scenario: 非法禁接點或其他型別矛盾
- **WHEN** 待載入來源含 bool、字串、null、NaN、正負無限值，或把其他整數欄位改成不合契約的浮點數，或來源副本矛盾
- **THEN** 系統 SHALL 拒絕整筆 Open，保留目前 Project、成果、cache、path 與 dirty，不丟棄單筆後繼續載入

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

schema 6 SHALL 保存有自身版本的多種類設定 v2、四類唯一 typed 分區歸屬、分區高程／型式槽、托梁獨立設定，以及輔助身分／可追溯來源引用。Live Review 暫停／保存 SHALL 保存對應來源綁定設定，完成匯入透過同次 mapping 採用。新設定往返 SHALL 保留空清冊、未完成但合法的設定、未用型式／空區、使用者識別碼、穩定分區 ID 及 Project／Review ownership；不依同名、材料、座標或顯示碼合併／猜配。

型式／區／角色／來源／member 引用 SHALL 完整驗證；重複身分、錯種類型式、一般構件多區歸屬、無效材料引用、未知版本／欄位、當前投影不一致 SHALL 整筆拒絕，不能靜默丟值或自動修補。有效清冊未選型式／高程是可保存待設定，不等於壞引用。可靠輔助資料 SHALL 在沒有成果或沒有有效 contribution 時仍完整保存，否則單靠成果／station 無法恢復構件身分。舊結果顯示及 DXF source snapshot 不作新模式設定來源。

#### Scenario: 空型式槽與錯引用
- **WHEN** v2 A 區沒有角撐且角撐槽空白，另一檔案卻引用不存在型式
- **THEN** 前者 SHALL 完整往返，後者整筆拒絕，不因兩者都無材料而混為同一狀態

#### Scenario: 沒有成果的跨區托梁
- **WHEN** Project 沒有任何計算成果，但已保存一支托梁及其設定／來源
- **THEN** Save／Open SHALL 仍完整恢復，關聯依當前工程事實投影，不依結果存在與否遺失身分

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
- **WHEN** 已有合法空 v1 舊案保存重開，或建立尚無分區／型式的新專案
- **THEN** 前者 SHALL 保留 v1 不自動轉換，後者保存空 v2；兩者不得因空清冊誤降為 legacy

### Requirement: 缺設定區塊的專案必須保留 legacy 編輯模式

缺設定區塊的合法舊案 SHALL 在 Open／一般 Save 後保持 legacy，不自動建立型式、改 Zoning／材料、啟用新模式或補高程。有效設定 v1 同樣可讀，不假裝已轉換。Main 管理入口 SHALL 可開啟明確的整理草稿；只有使用者在該草稿確定後才採用 v2，取消／stale／失敗全不變。此修改明確取代原「legacy 永遠隱藏管理入口／不能轉換」的限制，不把開啟入口當成啟用完成。

未轉換模式原自由材料／Zoning 與個別高程相容語意保留，成果處理一律保留＋pending；不能藉新 UI 重啟舊清除政策。尚未轉換的 Project／Review 與新清冊模式矛盾 SHALL 在採用前拒絕，不因匯入或保存偷轉換。legacy 新搜尋仍須原高程／工程 gate，舊成果可依原規則檢視／匯出。

#### Scenario: 單純開舊案
- **WHEN** 第三版舊案成功開啟但未進行設定轉換
- **THEN** SHALL 保留原構件／材料／Zoning／成果，缺高程未設定且不 dirty；不能直接宣稱可依新規則重算

#### Scenario: 取消轉換
- **WHEN** 開管理入口產生候選分區／型式後取消
- **THEN** SHALL 保留原模式與全部資料，不因顯示候選就建立正式清冊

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

### Requirement: schema 3 舊成果須完整轉入現行成果歷史

系統 SHALL 讀取 schema 3 原版支撐及圍令成果，將每個實際保存方案轉入現行成果歷史，保留構件身分、ordered pieces 種類／長度／次序、可解析材料與來源資訊、分數／breakdown、明確人工標記及原有整案計算時間。MUST NOT 依目前工程長度、材料、高程、JackCount、指定斷點或 shared 條件重驗來決定能否載入；結構正常但工程條件過時 SHALL 保留布局並待驗證。型別、有限數值、正式引用與內部結構仍 SHALL 驗證。

舊 scalar Jack 記錄 SHALL 只在 schema 3 adapter 讀取，新模型及輸出 SHALL 使用現行格式。實際 Jack／joint 等內部幾何 SHALL 依原 ordered pieces 與原已保存來源事實推導，不從輸入期望數量製造或刪除 Jack。可解析但工程無效的零 Jack、多 Jack、非標準 Jack／Steel 長度 SHALL 保留原排列；唯一 Jack 的 scalar 與原 pieces／原 pile snapshot 自相矛盾 SHALL 拒絕，不默默修正。零 Jack 時舊 serializer 的 scalar 預設只是占位，不生成虛構 Jack；多 Jack 時 scalar 只按原版明定投影語意驗證，不當作完整多 Jack 證據。

唯一選用 SHALL 沿既有 legacy 規則：每構件只有一個有效舊勾選時選用該案；無勾選保持未選；多個時保留全部方案及明確舊勾選衝突，不任選首／末案、不自動隱藏或刪候選、不重複計量。visibility SHALL 同時尊重容器及逐支旗標。有明確人工來源 SHALL 保留，沒有可靠來源 SHALL 標未知，不推定自動。

所有舊成果的當前單案／組合驗證 SHALL 待更新，不把 saved valid／reason 當目前驗證證明。只有整案時間時 SHALL 保留原值，不複製成各批次假時間；既存容器可作既有成果來源批次，不冒充過去總計算次數或已遺失歷史，不新增舊 verdict 展示歷程。無 result、null、空成果、只含 Waler 或部分構件成果 SHALL 均可開啟，不虛構布局。適配 MUST NOT 呼叫搜尋、工程 evaluator 或生成新的計算時間。

版本標籤為 3 但成果已完整符合現行歷史格式者，SHALL 沿既有歷史格式及 freshness 驗證，不再次建立 legacy 批次、重編 ID 或僅因舊標籤清除仍有效的目前證明；此為既有完整較新內容的相容路徑，不是將原版 scalar 成果標成已驗證。

#### Scenario: 支撐與圍令布局保留
- **WHEN** schema 3 有單 Jack 支撐與明確人工圍令，含尾端調整塊、分數及整案時間
- **THEN** SHALL 保留全部方案的 owner、材料次序／長度、已知人工來源、分數及原時間；當前驗證待更新，不修尾端或重搜

#### Scenario: 隱藏候選保留
- **WHEN** 同一圍令存五個候選，其中一個 visible，其餘隱藏
- **THEN** SHALL 保存五案，唯一選用原勾選案，其他候選仍可從歷史選用

#### Scenario: 支撐 visibility 與多重勾選
- **WHEN** 舊容器有逐支 visibility，或同構件同時有兩個有效 visible 方案
- **THEN** SHALL 尊重兩層旗標；多選時保留兩案及衝突、暫無唯一選用，不刪案或重複計量

#### Scenario: 舊工程無效仍保留
- **WHEN** 舊成果有零／多 Jack、700 mm Jack 或現在不可購買料長，但內部資料一致可解析
- **THEN** SHALL 保留實際排列並待驗證，不補 Jack、剪料或以現行工程規則拒絕

#### Scenario: 舊 scalar 內部矛盾
- **WHEN** 原排列有唯一 Jack，但 saved center／region 與原 pieces／原 pile snapshot 的純幾何投影不一致
- **THEN** SHALL 指出結構矛盾並整案拒絕，不覆寫舊值；單純與目前工程輸入不同仍屬待驗證

#### Scenario: 不補造檢核或來源
- **WHEN** 舊檔沒有新式完整 issues、高程證明、逐支來源或批次時間
- **THEN** SHALL 可適配且待驗證，不把缺 issues 當已檢查無問題，不推定自動、不以開檔時間補原計算時間

#### Scenario: 無成果及部分成果
- **WHEN** schema 3 無 result、result null、空 best_solution、只含圍令或部分支撐
- **THEN** SHALL 開啟全部輸入與實際保存方案，不要求其他虛構成果或評估資訊

#### Scenario: 已是現行歷史格式不重建
- **WHEN** 版本標籤為 3，但 rows 及成果歷史均已完整符合原本可讀的現行結構
- **THEN** SHALL 保留 plan／batch ID 與選用，沿原 freshness 規則決定狀態，不重建 legacy 批次或僅因標籤舊而降級有效證明

### Requirement: schema 3 缺少新 metadata 須維持原相容語意

明確 schema 3 缺高程、設計設定或輔助來源 SHALL 不阻擋開啟、檢視、保存及依原規則匯出可解析已選成果。高程保持未設定，不從 DXF Z／圖層／XY／群組填零；原 Zoning／材料／非空 BeamPositions／角撐長度 SHALL 保留，不新增 unknown source blocker，不重辨識／改名／重算或補 proof。已存在 metadata 必須按明確版本／型別／引用驗證，非法區塊不能丟棄後載入；Project／DXF state 沿原恢復契約。

使用者明確轉換前 SHALL 維持原模式；轉換後依 v2 設定，不因相容讀取預先獲得新計算資格。schema 3 已知輸入／成果轉換、scalar Jack、多選衝突及來源證據適配仍按既有 requirements，不用當前材料／長度／高程是否合法決定舊成果能否載入。

#### Scenario: 第三版無高程但有輔助長度
- **WHEN** 合法 schema 3 包含原 Zoning／材料及人工輔助長度，沒有新 metadata
- **THEN** SHALL 原樣開啟、高程未設定且不 dirty，不造托梁／角撐身分；新計算仍須補工程資格

#### Scenario: 新 metadata 缺省
- **WHEN** 合法 schema 3 有原 Zoning／材料／輔助位置，沒有新 metadata
- **THEN** SHALL 開啟並保留原值，顯示高程未設定及 legacy 模式，不 dirty、不建型式或補零

#### Scenario: 開啟與新計算分開
- **WHEN** 舊案已開啟但正式構件缺高程，使用者檢視、保存或提出重新計算
- **THEN** 檢視／保存 SHALL 可用；新計算 SHALL 依原工程 gate 阻擋並指出缺值，舊布局保留

#### Scenario: 非法 metadata 不降級
- **WHEN** schema 3 提供 null／未知版本／壞引用的高程或設計設定
- **THEN** SHALL 整案拒絕並保留目前 state，不刪區塊再開啟

### Requirement: 舊設定必須經可取消草稿明確轉入新模式

管理入口 SHALL 為已支援的舊模式建立隔離整理草稿，保留原正式資料直到使用者明確確定。已有支撐 Zoning SHALL 可按原名稱帶入候選分區；可確定的原材料按種類帶入候選型式，但不自動認定 Waler／Brace／輔助構件屬哪區，不從連接猜唯一設定歸屬。型式識別碼候選須可編輯並避免碰撞，材料相同不授權合併原分區。缺高程 SHALL 留未設定，不因產品第三版假設舊案為零。

同一舊區混材料／混高程或無法唯一表達的原設定 SHALL 列出具體構件與原值，不能以第一筆、最多數、同名或自動拆區處理。使用者須明確改派、拆區或統一設定；確定轉換前 SHALL 顯示將改變的材料／高程及未完成項目，保證非空舊材料／既有高程的每項差異已明確處理，不默默丟舊值。允許原本缺高程仍未設定及合法空槽，不要求先完成計算才能轉換。

合法確認 SHALL 一次採用 v2、歸屬與解析投影，保留全部原成果排列／選用／計算時間，標 pending，沿原 worker／cache 交易並標 dirty；取消、非法、stale 或任一轉換失敗 SHALL 完整保留舊模式，不寫檔、不部分換料、不重建來源。轉換不回開 completed Review，不為缺來源舊 scalar 生造實體。僅明確 Save 才寫 schema 6，原檔保護維持。

#### Scenario: 原區混料
- **WHEN** 舊 A 區 S1 用甲、S2 用乙，使用者開啟整理草稿
- **THEN** SHALL 同時列出兩值與待處理，不自動挑甲／乙或拆區；未明確處理差異前不能確定轉換

#### Scenario: 未設定高程可以先轉換保存
- **WHEN** 第三版舊案材料／歸屬已明確整理，高程仍留白，使用者確認摘要
- **THEN** SHALL 可採用並保存 v2 待設定，保留全部歷史；新計算依 gate 停止，不補零或冒充已驗證

#### Scenario: 尚未發布的有高程舊格式
- **WHEN** 支援的 schema 4／5 設定 v1 含同區不同高程
- **THEN** SHALL 保留其可讀能力；轉換時列出具體差異，使用者明確處理後才採 v2，不以「只發布第三版」刪除既有 reader 支援

### Requirement: Review 分區設定與來源綁定必須往返

具有有效設計設定的 Paused Review SHALL 保存已確定的清冊、材料引用、明確來源指派及可追溯的待處理指派，不將尚未確定的視窗草稿寫入正式 resume state。v1 保留原相容設定語意，v2 另保存其分區高程、各種類型式槽及托梁設定；缺設定且未明確轉換的 legacy 不因暫停或恢復自動建立清冊。

恢復 SHALL 以來源身分及當前辨識資格重驗綁定。失去資格或無法唯一對應的原指派 SHALL 保留可追溯資料並重建待處理問題，不啟用為有效成員，也不根據顯示 ID、列順序、寬度或鄰近位置猜綁另一來源。既有安全且唯一的相容來源恢復成功後 SHALL 可恢復原指派，不要求先人工確認。已知來源待處理與未知引用、未知設定版本或毀損格式 SHALL 分開；後者仍在採用前整筆拒絕，不能以待處理標記豁免。

程式辨識寬度 SHALL 保留來源事實；設計寬度及 `> 1 mm` 黃色比較 SHALL 從目前材料與可靠量測重建，不另存可獨立覆寫的工程寬度或比較判定。來源失配、重辨識、排除／復原與相容來源恢復 SHALL 使用既有來源驗證，不藉恢復推測新的成員或設定。

完成匯入 SHALL 依「Review 設定必須隨正式匯入交接」及「首次匯入必須依附加或取代交接清冊」使用同次正式構件／清冊 mapping 一次採用。v2 完成前的有效高程及既有人工確認／blocking gate 維持，暫停／保存不要求設定已完成。取消、過時 mapping 或失敗 SHALL 不部分更新 Current Project、成果、路徑或 dirty；Save／Open 不補做交接或猜測 mapping。

交接後 Project 目前清冊及 Review 原清冊／來源指派 SHALL 各自保存。Main 後續換料、增區或改派不回寫 active／paused／completed Review；Review 草稿或確定也不同步 Project。Save／Save As／Open SHALL 保留各自已接受的識別碼與引用，不再次碰撞改號、依同名／同材料合併，或用其中一份覆寫另一份。當前附加的型式識別碼碰撞 SHALL 按現行規則拒絕；可讀舊檔中已完成的歷史映射仍原值保存，不藉本條重新啟用自動改型式碼。取代後 SHALL 只恢復已採用清冊，不從歷史或相同字串 ID 復活舊設定；材料定義／庫存沿原保存契約。

#### Scenario: 保存 Review 不提前寫入工程設定
- **WHEN** 在 Review 子視窗確定 A 區指派後暫停並儲存專案，尚未完成匯入
- **THEN** SHALL 將已確定設定保存於 resume state，Current Project 已採用清冊／rows 保持原值，恢復後可繼續設定而不提前交接

#### Scenario: 重編號與寬差可正確恢復
- **WHEN** 相同來源恢復時支撐顯示編號改變，原指派具有唯一可用來源綁定
- **THEN** SHALL 恢復正確來源歸屬，依可靠原量測及目前材料重建 1 mm 比較，不套給舊顯示編號的新來源

#### Scenario: 來源失去資格仍可回來修正
- **WHEN** 已指派來源在重辨識後失去加入資格，再暫停並恢復
- **THEN** SHALL 保留原來源／指派並重建待處理問題，允許查看與移出，不假造正式成員或默默移除紀錄

#### Scenario: Main 改料後保存不覆寫 Review 歷史
- **WHEN** 已匯入專案在 Main 把 T01 甲改乙並保存，completed Review 仍記載甲
- **THEN** SHALL 各自保存 Project 乙及 Review 歷史甲，重開 Main 讀 Project 乙，不用舊 Review 覆蓋目前設定

#### Scenario: 附加撞號映射保存後保持獨立
- **WHEN** 可讀舊檔已保存早期附加的型式映射，或目前附加已明確排除型式碼衝突、只將碰撞內部分區 ID 映射到新 Project ID，再 Save／Save As／Open
- **THEN** SHALL 保留 Project 已採用識別碼／引用及 Review 原識別碼／來源指派，不再重編或合併；新附加遇到相同型式碼仍拒絕，不能從舊檔可讀推導允許自動改型式碼

#### Scenario: 取代後保存不復活舊清冊
- **WHEN** 首次取代移除舊 Project 分區／型式後 Save 再 Open
- **THEN** SHALL 僅恢復已採用清冊作為 Project 設定，不從歷史或同字串 ID 復原淘汰引用，材料定義／庫存按原契約往返
