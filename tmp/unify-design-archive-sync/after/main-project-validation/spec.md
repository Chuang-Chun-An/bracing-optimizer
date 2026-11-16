# 新設定的計算準備與跨區驗證

## 閱讀導航

- **P0 現在必讀（2 項）**：「計算準備問題只阻擋受影響的操作」「分區與托梁設定須由共同解析值驗證」。
- **P1 實作前閱讀**：[design.md](../../changes/archive/2026-11-07-unify-design-zones-forms-and-elevations/design.md) D4～D5、本檔「驗證資料與計算前必須共用同一檢查報告」。
- **P2 需要時再讀**：原 [同高程連接](../member-elevation-connections/spec.md)全案 gate 與結果驗證例外；可先跳過 Solver 搜尋。
- **分類**：基本工程 gate 沿既有 Engineering Hard Constraint；型式與材料準備範圍為操作契約，不改評分。

## Purpose

讓主畫面的獨立驗證與求解前檢查使用一致的正式輸入，確保已接受的構件連接會形成對應工程限制，並提早呈現各求解操作尚缺少的條件，同時保留未完成資料的編輯與保存能力。

## Requirements

### Requirement: 接受的平面連接必須進入圍令限制

Main 的 Strut／Brace 指定端點對 Waler 的平面連接 SHALL 以到有限線段的歐氏距離 `<= 50 mm` 判定，邊界包含等號。圍令 Solver input SHALL 使用同一判定，將接受點正交投影並限制在該有限線段內，以既有整數 mm station rounding 建立禁接點；MUST NOT 修改 Project XY，MUST NOT 因端點未精確共線而靜默漏掉限制。零長線段、缺座標或距離超標不得產生 station；原 validator 的座標錯誤仍獨立回報。本規則不改 DXF recognition 的幾何資格。

#### Scenario: 偏離圍令但仍在既有容許距離

- **WHEN** Waler 從 `(0,0)` 至 `(10000,0)`，合法指定端點為 `(2000,10)`
- **THEN** 平面連接 SHALL 通過且該 Waler SHALL 具有 station `2000` 的禁接點，原端點仍為 `(2000,10)`

#### Scenario: 有限端點與等號邊界

- **WHEN** 指定點距有限 Waler 最近端點恰為 `50 mm`，且其正交投影落在線段外
- **THEN** SHALL 接受並使用該端點 station；距離 `> 50 mm` SHALL 拒絕，不以無限延長線取代有限線段距離

### Requirement: 驗證前完成一般編輯

獨立「驗證資料」與求解前驗證 SHALL 先處理單筆完整工程草稿，含一般 cell／detail、高程、Jack及RequiredJoints。未套用修改 SHALL 提供套用後繼續、放棄修改後繼續、留在編輯三種語意；成功整筆套用或明確放棄後才驗證目前正式資料。非法、取消、stale 或仍在提交中的編輯 SHALL 停止本次驗證，不顯示舊值驗證成功、不建立 Solver snapshot，也不破壞已保存成果。所有草稿 MUST NOT 因驗證／求解入口自動分開提交；留在編輯 MUST 停止本次驗證。

#### Scenario: 驗證讀取剛提交的欄位

- **WHEN** 使用者修改整筆工程草稿後按驗證，明確選套用後繼續且修改成功採用
- **THEN** SHALL 對修改後的正式資料驗證，並保留既有輸入修改生命週期

#### Scenario: 取消修改不繼續驗證

- **WHEN** 使用者在驗證觸發的套用確認中取消，或選套用後繼續但高程草稿無效
- **THEN** SHALL 停止，不顯示驗證成功，不建立準備報告或 Solver operation

#### Scenario: 明確放棄或保留草稿
- **WHEN** 使用者按驗證後選放棄修改後繼續或留在編輯
- **THEN** 放棄 SHALL 清除整筆草稿後驗證正式資料；留在編輯 SHALL 保留全部輸入並停止驗證，兩者均不自動採用Jack或斷點

### Requirement: 雙路支撐設定一致

同一 SharedLayoutGroup 兩條 lane 的 JackCount 與 canonical TargetJackRegions（含重複數）SHALL 完全相同。基本資料驗證 SHALL 在兩列定位不一致錯誤；各列設定本身非法時 SHALL 保留原逐列錯誤，不以任選 lane 修正。普通同 Zoning Struts SHALL 仍可有不同設定。

#### Scenario: 兩 lane 數量或區域不同

- **WHEN** 同一雙路群組兩支數量不同，或數量相同但完整目標區域不同
- **THEN** 基本驗證 SHALL 失敗並指出兩列與 Jack 設定衝突

#### Scenario: 普通支撐允許不同數量

- **WHEN** 同區域兩支普通支撐各設一支及兩支 Jack，且其餘資料合法
- **THEN** MUST NOT 以雙路群組規則拒絕

### Requirement: 基本資料與求解準備分開報告

基本資料合法後，主畫面驗證 SHALL 另外唯讀彙整：未指定 Zoning、各已指定區域的既有 geometry／direction／shared gates、不存在的 local target region，以及已指定 non-RC Waler／Support 材料規格沒有可購買料長。提示 SHALL 指明相關構件／分區及受影響求解；MUST NOT 將這些提示改成基本資料錯誤或 Save gate。既有求解入口的最終 gate SHALL 保持，不因準備提示放行。RC 排除、空白材料 fallback、Qty 零可採購維持。空 Project SHALL 可通過基本驗證，但不得宣稱已有可求解構件。

全案報告 SHALL 明確區分「基本資料有錯誤」「警告」「計算準備未完成」，並列出準備問題涉及的構件／分區與受影響操作。有準備問題時 MUST NOT 僅以「所有資料驗證成功」或單一成功布林值暗示所有計算均可執行；基本合法與操作可執行 SHALL 分開表示。一般 warning 不阻擋；準備問題依本 capability 的操作適用範圍阻擋。基本錯誤存在時 SHALL 優先完整回報可安全判定的基本錯誤，不對來源無效的準備項目捏造結論。

#### Scenario: 未分區仍可驗證基本資料
- **WHEN** 合法 Strut 未指定 Zoning
- **THEN** 基本驗證 SHALL 通過並提示該支撐尚未分區，不能進行其分區求解

#### Scenario: 幾何或區域不符合求解條件
- **WHEN** 已分區 Struts 違反既有分區幾何 gate，或目標區域大於有效 Column region 數
- **THEN** SHALL 提示既有拒絕原因，不搜尋、不自動拆區、不更改目標

#### Scenario: 庫存為零仍有料長
- **WHEN** 指定規格存在可購買料長但 Qty 為零
- **THEN** MUST NOT 以庫存不足或沒有可用料長拒絕資料

#### Scenario: 有準備問題不宣稱所有計算就緒
- **WHEN** 基本資料合法，但 S5 的目標第四區不存在
- **THEN** SHALL 顯示基本合法、S5 自動計算未就緒及原因；圍令可計算的判定不因這個問題失敗

### Requirement: 檢查保持唯讀

基本驗證及準備檢查 SHALL 不改 Project rows、高程、成果、快取、dirty、可見性或歷史合法性，不執行搜尋。已明確採用一般編輯造成的 effects 仍沿既有生命週期執行。準備檢查 SHALL 使用既有正式幾何與區域 helper，MUST NOT 在 UI 複製工程算法。

#### Scenario: 重複檢查不改正式狀態

- **WHEN** 使用者沒有草稿，連續執行驗證或準備檢查
- **THEN** 所有正式輸入與成果 SHALL 深度相等，且不清 cache 或改 dirty

### Requirement: 庫存數值必須為整數

基本資料驗證 SHALL 要求庫存料長為正整數 mm、數量為非負整數，拒絕 bool、非有限數字及非整數值；MUST NOT 以取整讓原本不同的料長／數量通過。數值為整數的表示如 `6000.0` SHALL 可接受；Qty `0` SHALL 仍保留可採購料長資格。本規則不增加儲存 gate，也不自動改寫既有輸入。

#### Scenario: 小數與布林值不可當整數庫存

- **WHEN** 庫存料長為 `6000.4` 或數量為 `1.5` 或 bool
- **THEN** 基本驗證 SHALL 失敗並定位該欄，不改寫或自動取整

#### Scenario: 零庫存與整數值表示

- **WHEN** 料長為 `6000.0` 且數量為 `0`
- **THEN** SHALL 通過整數檢查且保留 `6000 mm` 可採購資格

### Requirement: 側別方向衝突必須是共用基本資料錯誤

全案基本資料驗證 SHALL 審查 `support-required-joints`「斷點側別與目標區域不得方向矛盾」的設定一致性規則。任一可判定衝突 SHALL 為 error 並使基本驗證失敗，MUST NOT 僅列為 warning、求解準備提示或「側別不適用」。即使未指定 Zoning，只要必要來源可判定，SHALL 執行此檢查。

錯誤 SHALL 定位至實際支撐列及 `RequiredJoints` 欄位，以槽為單位，每個失敗槽最多一筆 error。訊息 SHALL 包含支撐 ID、使用者原槽號、斷點位置 mm、側別、斷點區域，以及該槽全部存在目標的區域，保留原順序與重複；MUST NOT 逐目標項次報錯或將重複區域去重。多槽衝突 SHALL 穩定按列／槽號排序，不按目標項次排序，也不因 UI 槽位而遺失事實。無法判定的非法來源 SHALL 顯示原始錯誤，不新增猜測出的方向錯誤；其他來源可判定的普通支撐仍 SHALL 被檢查。

不存在的目標區域、缺 Zoning、無料長及原有幾何求解準備項目 SHALL 維持既有提示／最終 gate，不因本規則一併升級。檢查 SHALL 不進行 Solver 或材料算術可達搜尋。

#### Scenario: 基本驗證直接失敗並定位

- **WHEN** S5 位於支撐第 5 列，槽 1 為第 1 區的 5000／inside，完整存在目標為 `[2]`
- **THEN** SHALL 就槽 1 回報第 5 列 `RequiredJoints` 的一筆 error 與完整衝突原因，使驗證回傳失敗並標記該列，不顯示基本資料全部通過

#### Scenario: 雙 Jack 錯誤彙整至槽位

- **WHEN** S5 槽 1 為第 1 區的 2000／inside，完整存在目標為 `[2,2]`
- **THEN** SHALL 就槽 1 只回報一筆 error，訊息包含「斷點 1（2000 mm，第 1 區）設定以內，但目標第 2、2 區皆位於斷點後方」，不拆成兩筆目標錯誤

#### Scenario: 多槽錯誤依列及槽排序

- **WHEN** 多列支撐各有多個槽位全部存在目標反向，且槽位位置未按 mm 排序
- **THEN** SHALL 依列號／原槽號穩定列出每槽一筆錯誤，各筆列出該槽全部存在目標；不按斷點 mm 或目標項次重排槽位

#### Scenario: 未分組仍審查設定

- **WHEN** 普通支撐未指定 Zoning，但柱位、斷點及目標均合法可解析，且 inside 目標在後方區域
- **THEN** SHALL 回報方向基本錯誤，不延後到選定分區後才發現

#### Scenario: 不合法來源不假裝只有一區

- **WHEN** 一支支撐的 ColumnPositions 非法，另一支普通支撐有可判定的方向衝突
- **THEN** SHALL 保留前者柱位錯誤並回報後者方向錯誤，不把前者補成空柱位，也不因前者失敗跳過後者

### Requirement: 四個求解入口必須使用相同的設定方向驗證

單支圍令、全部圍令、單支支撐、分區支撐的 Project 求解入口及其公開輸入建立入口 SHALL 使用同一全案基本資料驗證規則。全案任一支撐存在此方向錯誤時，SHALL 在建立可執行的 Solver snapshot／worker 及候選快取使用前停止，不因本次選取其他構件、其他分區或只算圍令而繞過。

共用的是基本資料規則，MUST NOT 因本 change 強制四個入口顯示相同 dialog 或把全部求解準備提示改成阻擋。沒有衝突時，各入口 SHALL 繼續原有 RC 排除、材料、幾何、目標存在性、斷點算術及鄰支檢查。

#### Scenario: 四個 GUI 入口一致阻擋

- **WHEN** 全案含方向錯誤的 S5，使用者分別啟動單支圍令、全部圍令、單支支撐或分區支撐
- **THEN** 四者 SHALL 都指出相同 S5 設定事實並停止，不建立 worker 或開始搜尋；錯誤呈現可沿用各入口既有方式

#### Scenario: 公開 builder 不依賴驗證按鈕

- **WHEN** 程式直接要求建立圍令輸入、支撐輸入或單支重算 session，而全案另有方向錯誤
- **THEN** SHALL 經共用基本 gate 拒絕，不要求呼叫者先按主畫面驗證按鈕

### Requirement: 方向驗證必須唯讀且只使用已套用設定

本方向審查 SHALL 只讀正式 Project 的已套用 `RequiredJoints`／`TargetJackRegions` 與有效柱位，沿既有一般編輯收尾與取消／stale 政策。MUST NOT 自動提交 Jack／斷點明確套用草稿，不改 rows、成果、cache、可見性、dirty 或計算時間。已明確採用的一般編輯之既有 effects SHALL 繼續適用。

格式合法但尚待修正的設定 SHALL 繼續可保存及載入；MUST NOT 把此基本驗證 gate 新增到 Save／Open 路徑。修正正式設定後 SHALL 重新讀目前輸入判定，不殘留舊方向錯誤或採用舊快取 verdict。

#### Scenario: 草稿不參與判定

- **WHEN** 正式設定方向相符，但未套用草稿存在方向矛盾，使用者執行驗證
- **THEN** SHALL 只驗證正式設定，不提交草稿或因草稿新增方向錯誤

#### Scenario: 反覆驗證不改正式狀態

- **WHEN** 無一般編輯草稿，對方向錯誤 Project 連續驗證兩次
- **THEN** SHALL 產生相同穩定錯誤，Project／成果／cache／dirty／時間及可見性保持原樣

#### Scenario: 修正後解除新錯誤

- **WHEN** 使用者沿既有流程將 5000／inside、目標 `[2]` 改成 5000／outside 並正式套用
- **THEN** 重新驗證 SHALL 不再回報該方向衝突，後續仍接受其他既有檢查，MUST NOT 將方向通過說成保證可求解

### Requirement: 驗證資料與計算前必須共用同一檢查報告

明確「驗證資料」與單支圍令、全部圍令、單支支撐、分區支撐計算前 SHALL 對目前正式資料使用同一組本構件、全案基本及既有計算準備規則。全案 SHALL 重檢本構件規則，MUST NOT 假定每一筆都經 Main 套用，亦 MUST NOT 因規則曾在編輯層執行就略過舊檔、CAD 或其他入口的非法資料。編輯容許空白不等於全案基本合法。全案既有引用、50mm 平面資格、高程、duplicate、材料／庫存、雙路、來源及斷點方向規則與 warning 分級 SHALL 保留。

同一正式輸入、同一計算種類及目標範圍 SHALL 得到相同問題原因、受影響範圍與可否繼續判定；差別只在驗證呈現全部、計算使用本操作的判定。未套用草稿 SHALL 先沿已成立的整筆三選守衛處理；取消、非法、stale、仍在提交或 Jack 子表單未收尾 SHALL 停止外層操作。檢查本身 SHALL 唯讀，不搜尋、不試算材料算術可達性、不建立或採用成果、不建立可執行 snapshot／worker 或使用候選快取。

計算入口 SHALL 重新讀取當前資料，不要求先按驗證，不使用過期報告放行。需要選擇目標時 SHALL 先完成必要選擇，再作對應判定；取消選擇 SHALL 不建立可執行操作。公開輸入建立入口 SHALL 保留既有全案基本 gate；實際運算仍 SHALL 執行既有操作專屬最終 preflight／算術／布局及鄰支檢查，不以報告取代或放寬。全案報告 MUST NOT 將驗證通過描述為保證找到解，也 MUST NOT 把自動目標限制套到人工布局評估。

#### Scenario: 未按驗證也同樣拒絕
- **WHEN** S5 存在已可判定的基本方向錯誤，使用者未按驗證而直接開啟四個自動計算入口中的任一個
- **THEN** SHALL 與明確驗證回報相同 S5 錯誤，並在可執行 snapshot／worker／候選快取使用前阻擋

#### Scenario: 非Main入口仍重檢本構件
- **WHEN** 載入或其他入口形成已知零長或柱位越界的正式構件
- **THEN** 全案基本驗證與公開 builder SHALL 拒絕，不因未經單筆草稿而漏檢，不自動改值

#### Scenario: 修正後不沿用舊報告
- **WHEN** 先驗證得到不存在的目標區域，之後正式套用合法目標，再直接計算
- **THEN** SHALL 重新讀目前資料解除舊準備問題；若後續又改成非法，先前通過的報告 MUST NOT 放行

#### Scenario: 草稿與選取取消不產生計算
- **WHEN** 草稿守衛選留在編輯、套用失敗或目標選取取消
- **THEN** SHALL 停止原操作且不建立可執行 snapshot／worker；成果、cache 及原正式資料除已明確完成的合法套用外保持不變

#### Scenario: 重複檢查不改工程狀態
- **WHEN** 無草稿且連續執行報告或計算前檢查而不開始計算
- **THEN** 正式輸入、高程、成果、dirty、計算時間、可見性、快取與歷史合法性 SHALL 保持不變，不呼叫搜尋或材料算術可達試算

### Requirement: 計算準備問題只阻擋受影響的操作

全案基本 error SHALL 阻擋四種自動計算；一般 warning 不阻擋。v2 缺分區造成正式 Waler／Strut／Brace 無有效高程時 SHALL 仍依原全案缺高程工程 gate，不把缺值降成局部準備問題。已具有效高程但缺本種類型式、無自動目標、分區幾何／方向不合或材料無料長 SHALL 帶結構化操作／構件／分區範圍，只阻擋真正受影響的操作，不依中文訊息猜測。

單支圍令 SHALL 檢查目標 non-RC Waler 的圍令槽，全部圍令檢查全部參與 non-RC Walers，不略過缺型式／料長者；RC 原排除維持，但未知型式不能當作已確定 RC 而略過。分區支撐 SHALL 檢查該區全部參與支撐；單支支撐檢查目標單元及雙路 partner 的設定、既有分區幾何／鄰支資格。支撐必要端點 Waler 的相符型式須可解析，不把尚未選型式誤當空材料 fallback 推定 RC／Steel；不把未參與本次工程依賴的 Waler 型式缺漏擴大。固定鄰支的自動目標／料長問題不擴大成目標 gate。其他種類缺型式在本案沒有對應 Solver，不新增全案材料或搜尋阻擋，但其實際高程／有效關係／來源限制仍參與原工程 gate。

舊模式有高程且仍無新設定清冊者 SHALL 保留原計算準備語意，不強制因開新程式就選 v2 型式。空白材料原 fallback、Qty=0 可採購、無目標明示及原 shared／Jack／必要接點條件維持。Open／Save／草稿套用不套計算 gate；獨立結果驗證依既有受影響範圍繼續，不以某範圍不可驗證清除全部歷史或升級舊 proof。

#### Scenario: 缺型式不擴大到其他操作
- **WHEN** v2 全案高程／基本工程合法，A 區缺支撐型式但 W1 的圍令設定及料長完整
- **THEN** A 支撐自動計算 SHALL 停止，W1 不因 A 的型式準備問題停止；不要求建立不存在的斜撐／角撐型式

#### Scenario: 未分區造成缺高程仍全案阻擋
- **WHEN** v2 S5 未分區而沒有有效高程，使用者只算 W1
- **THEN** SHALL 依原全案工程 gate 停止，定位 S5 並指向設定入口，不藉 scoped 計算／cache 繞過

#### Scenario: 方向及固定鄰支
- **WHEN** A 區混向、B 區合法且全案基本工程合法，或固定鄰支只缺自動目標
- **THEN** SHALL 只阻擋 A 的相關支撐計算，B／合法 Waler 不擴大阻擋；固定鄰支仍按原實際排列與間距驗證

#### Scenario: RC、零庫存及無目標
- **WHEN** 只剩 RC、沒有工程構件或取消選取，或合法可採購材料 Qty=0
- **THEN** 前三者 SHALL 不建立可執行的相應計算；Qty=0 本身不拒絕，原空白材料備援不改

#### Scenario: 支撐目標不存在仍可算圍令
- **WHEN** 全案基本合法，S5 有效區域只有1～3但目標為[4]，W1 的計算準備皆合法
- **THEN** 驗證 SHALL 列出 S5 準備問題；單支 W1 與條件合法的全部圍令 SHALL 可繼續，S5 自動計算及包含 S5 的分區計算 SHALL 阻擋

#### Scenario: 未分區不阻擋其他合法分區
- **WHEN** 未轉換舊模式的 S5 未分區但已有有效高程且基本工程合法，Z2 準備完整
- **THEN** SHALL 保留只阻擋 S5 支撐計算的原行為；v2 未分區導致缺高程時仍依新條款的原全案工程 gate 阻擋

#### Scenario: 分區混向只阻擋相關支撐計算
- **WHEN** 基本資料合法但 Z1 混向，Z2 與 W1 的計算條件合法
- **THEN** Z1 支撐計算 SHALL 阻擋，Z2 與 W1 SHALL 不因 Z1 此準備問題而拒絕

#### Scenario: 材料準備依本次參與範圍
- **WHEN** 基本合法的 W2 指定規格沒有可採購料長，但 W1 與支撐計算條件合法
- **THEN** 單支 W1 與支撐 SHALL 可繼續，單支 W2 及包含 W2 的全部圍令 SHALL 阻擋，不自動略過 W2

#### Scenario: 固定鄰支不套自動目標gate
- **WHEN** 單支支撐重算的目標單元及必要幾何合法，固定已保存鄰支只有其自動目標不存在的準備問題
- **THEN** SHALL 保留既有固定鄰支資格與實際間距檢查，不因鄰支不參與本次搜尋的自動目標而阻擋目標單元

#### Scenario: 基本錯誤仍阻擋無關計算
- **WHEN** 全案存在非法引用、缺高程、雙路成員不足、Jack partner 不一致或可判定的斷點方向 error
- **THEN** 即使使用者只計算其他分區或 W1，SHALL 在執行前全案阻擋，不把基本錯誤降為局部準備提示

#### Scenario: 無目標與零庫存邊界
- **WHEN** 空專案、只剩 RC 圍令或使用者取消目標選取
- **THEN** SHALL 不宣稱可啟動相應自動計算且不建立可執行操作；有合法可採購料長但 Qty=0 的參與構件 MUST NOT 因零庫存被拒絕

### Requirement: 新模式圍令批次準備必須限定所選分區

有效統一分區設定 v2 的圍令批次操作 SHALL 以所選區的全部圍令判定型式、有效材料與 RC 資格，再對全部 eligible non-RC 審查可採購料長等準備條件，不以全案 non-RC 代替選區。此條 SHALL 將「計算準備問題只阻擋受影響的操作」中的全部圍令範圍，在 v2 批次操作明確限定為所選區；已知舊模式仍審查全案 non-RC，單支仍只審查目標。

檢查 SHALL 使用與獨立驗證相同的結構化報告及共同有效設定解析值，不依錯誤文字篩選、不把區外準備問題誤列為本區阻擋。全案基本 error 仍先阻擋；缺高程、非法引用等不得因 scope 縮小而降級。已確定 RC 排除、空材料型式的原 fallback、Qty=0 可採購及其他必要契約維持；未知型式不得當 RC 排除。

此範圍 SHALL 同樣用於開始計算、cache 入口與採用前重驗，不讓先以全案 builder 失敗或使用過期清單改變相同報告的結論。檢查不修改資料／成果／dirty，不作 Save／Open／修正設定的新 gate。

#### Scenario: B 缺型式或料長不阻擋 A
- **WHEN** 全案基本工程合法，A 的圍令準備完整，B 缺圍令型式或可採購料長
- **THEN** 驗證報告 SHALL 列出 B 問題，A 區求解可繼續，B 區求解停止；舊模式全部求解仍審查全案

#### Scenario: 本區任一必要成員不準備不得部分求解
- **WHEN** A 的 W1 合法，但 W2 缺型式或可採購料長
- **THEN** SHALL 定位 W2 及 A 區並拒絕 A 操作，不略過 W2 或只採用 W1

#### Scenario: 區外缺高程仍是全案基本錯誤
- **WHEN** B 的正式構件缺有效高程，即使 A 本身準備完整
- **THEN** SHALL 沿原基本 gate 拒絕 A，定位缺高程而非宣稱 A 無料長

#### Scenario: RC 與零庫存仍沿原規則
- **WHEN** A 同時有確定 RC 及 non-RC，non-RC 可採購料長合法而 Qty=0
- **THEN** SHALL 排除 RC 搜尋但保留歷史，non-RC 不因 Qty=0 被拒絕，不新增庫存下限

### Requirement: 分區與托梁設定須由共同解析值驗證

驗證資料、自動／cache 計算、候選採用、人工重算與統一結果驗證 SHALL 讀取已採用設定的同一解析值，不從草稿、completed Review、歷史組值或舊個別投影取不同答案。分區同高程、typed 歸屬、角色相符及托梁獨立值 SHALL 可定位到具體設定；跨區工程關係以原同高程完全相等及幾何資格判斷，不要求同區。

同一共同驗證契約 SHALL 對每個非空 SharedLayoutGroup 解析兩個正式 Strut members，再解析其目前 zone assignment；任一未分區或不是同一有效 DesignZone SHALL 回報該 group 的雙路計算資格 error，包含 group ID、成員 ID 及分區／未分區資訊。即使兩區高程完全相同仍須拒絕；同區後繼續全部既有雙路資格，不增加 generic connection 同區條件。所有需要該 group 為有效雙路支撐的計算／cache／採用入口 SHALL 拒絕並定位；阻擋範圍沿本規格「計算準備問題只阻擋受影響的操作」的原基本工程 gate／operation readiness 分層，不新增另一套 validator，也不另擴大無相依合法操作的阻擋。

跨區設定 SHALL 可提交、關閉視窗及保存，驗證不得解除 SharedLayoutGroup、刪 pair、改 partner／pair origin 或自動搬移；歷史成果與選用沿既有保留＋pending。此結果只從目前 assignment、DesignZone 與 SharedLayoutGroup 推導，不保存 pair-zone／group owner 或失效旗標。使用者修正同區後 SHALL 重驗 current facts，其他資格全成立即恢復雙路計算資格，不須額外配對／建立 group／匯入／restore command，也不自動升級歷史 pending 成果判定。

托梁跨區失配 SHALL 明示托梁、實際關聯支撐／斜撐、分區與兩側高程；共用圍令失配明示唯一設定歸屬及跨區指定關係。驗證 SHALL 唯讀，不改分區、材料、高程、幾何、歷史、時間、dirty、cache 或自動選對象。無來源舊輔助 scalar 保留原語意，不新增未知來源 blocker。來源限制重建用同一目前設定，不沿固定舊高程製造有效限制。

#### Scenario: 多入口同一結果且不連動改值
- **WHEN** A 區改高程使 Beam1 或 A 區 W1 與 B 區 S1 的關係失配
- **THEN** 各入口 SHALL 回報一致的具體問題，不改 B／Beam1 值、同名來源或歷史選用；獨立結果驗證不對失配範圍發布通過

#### Scenario: 缺來源 scalar 仍可使用
- **WHEN** 舊案有人工 BeamPositions／角撐長度且沒有可證實實體來源
- **THEN** SHALL 沿原數值及範圍驗證，不為建立托梁清冊而新增 unknown source error
