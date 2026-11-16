# 新設定格式、舊案整理與保存相容

## 閱讀導航

- **P0 現在必讀（3 項）**：「以版本上限與現行結構共同判斷是否可載入」「缺設定區塊的專案必須保留 legacy 編輯模式」「舊設定必須經可取消草稿明確轉入新模式」。
- **P1 實作前閱讀**：新設定往返、Save 與缺高程條款；具體 payload 讀 [design.md](../../design.md) D1／D3／D6～D7。
- **P2 需要時再讀**：原 schema 3 成果、選用衝突、人工 scalar Jack 及 DXF repair 原子契約不變；可先跳過 Solver 與輸出欄位細節。
- **分類**：版本／引用／不破壞舊案為 Persistence contract，整理草稿為 Product contract；不以載入進行工程驗證。

## MODIFIED Requirements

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

## ADDED Requirements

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
