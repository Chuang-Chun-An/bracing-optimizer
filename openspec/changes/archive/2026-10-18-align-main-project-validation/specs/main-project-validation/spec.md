# 主畫面驗證規格

## 閱讀導航

- **P0 現在必讀**：「接受的平面連接必須進入圍令限制」「驗證前完成一般編輯」「雙路支撐設定一致」。
- **P1 實作前閱讀**：「基本資料與求解準備分開報告」「檢查保持唯讀」。
- **P2 需要時再讀**：既有 support-adjacency／support-jack-configuration 的數值邊界；高程判定及 Solver 搜尋可先跳過。

## Purpose

讓主畫面的獨立驗證與求解前檢查使用一致的正式輸入，確保已接受的構件連接會形成對應工程限制，並提早呈現各求解操作尚缺少的條件，同時保留未完成資料的編輯與保存能力。

## ADDED Requirements

### Requirement: 接受的平面連接必須進入圍令限制

Main 的 Strut／Brace 指定端點對 Waler 的平面連接 SHALL 以到有限線段的歐氏距離 `<= 50 mm` 判定，邊界包含等號。圍令 Solver input SHALL 使用同一判定，將接受點正交投影並限制在該有限線段內，以既有整數 mm station rounding 建立禁接點；MUST NOT 修改 Project XY，MUST NOT 因端點未精確共線而靜默漏掉限制。零長線段、缺座標或距離超標不得產生 station；原 validator 的座標錯誤仍獨立回報。本規則不改 DXF recognition 的幾何資格。

#### Scenario: 偏離圍令但仍在既有容許距離

- **WHEN** Waler 從 `(0,0)` 至 `(10000,0)`，合法指定端點為 `(2000,10)`
- **THEN** 平面連接 SHALL 通過且該 Waler SHALL 具有 station `2000` 的禁接點，原端點仍為 `(2000,10)`

#### Scenario: 有限端點與等號邊界

- **WHEN** 指定點距有限 Waler 最近端點恰為 `50 mm`，且其正交投影落在線段外
- **THEN** SHALL 接受並使用該端點 station；距離 `> 50 mm` SHALL 拒絕，不以無限延長線取代有限線段距離

### Requirement: 驗證前完成一般編輯

獨立「驗證資料」與求解前驗證 SHALL 先沿用既有一般 cell／detail／高程編輯收尾及修改確認。非法、取消、stale 或仍在提交中的編輯 SHALL 停止本次驗證，不顯示舊值驗證成功、不建立 Solver snapshot，也不破壞已保存成果。Jack／RequiredJoints 明確套用草稿 MUST NOT 自動提交。

#### Scenario: 驗證讀取剛提交的欄位

- **WHEN** 使用者修改一般欄位後直接按驗證，且修改成功採用
- **THEN** SHALL 對修改後的正式資料驗證，並保留既有輸入修改生命週期

#### Scenario: 取消修改不繼續驗證

- **WHEN** 使用者在驗證觸發的輸入修改確認中取消，或高程草稿無效
- **THEN** SHALL 停止，不顯示驗證成功，不建立準備報告或 Solver operation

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
