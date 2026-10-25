# 主畫面驗證規格

## 閱讀導航

- **P0 現在必讀（5 項）**：「接受的平面連接必須進入圍令限制」「驗證前完成一般編輯」「雙路支撐設定一致」「側別方向衝突必須是共用基本資料錯誤」「四個求解入口必須使用相同的設定方向驗證」。
- **P1 實作前閱讀**：「基本資料與求解準備分開報告」「檢查保持唯讀」「方向驗證必須唯讀且只使用已套用設定」；方向判定與 shared 邊界見 `../support-required-joints/spec.md`「斷點側別與目標區域不得方向矛盾」。
- **P2 需要時再讀**：既有 support-adjacency／support-jack-configuration 的數值邊界；高程判定及 Solver 搜尋可先跳過。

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

#### Scenario: 未分區仍可驗證基本資料

- **WHEN** 合法 Strut 未指定 Zoning
- **THEN** 基本驗證 SHALL 通過並提示該支撐尚未分區，不能進行其分區求解

#### Scenario: 幾何或區域不符合求解條件

- **WHEN** 已分區 Struts 違反既有分區幾何 gate，或目標區域大於有效 Column region 數
- **THEN** SHALL 提示既有拒絕原因，不搜尋、不自動拆區、不更改目標

#### Scenario: 庫存為零仍有料長

- **WHEN** 指定規格存在可購買料長但 Qty 為零
- **THEN** MUST NOT 以庫存不足或沒有可用料長拒絕資料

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
