# 簡化 DXF 初次辨識與設計設定

## 閱讀導航

| 優先序 | 要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 使用者會看到什麼改變？ | 本文件「快速摘要」「現況與目標」「不變事項」 | 先決定流程，不必先看技術方案 |
| P0 現在必讀 | 哪些工程判斷會放寬？ | 本文件「範圍」與「既有規格衝突」 | 分清選接觸側與正式連接 |
| P0 現在必讀 | 如何算完成？ | 本文件「驗收重點」 | 核對 Y1A 與第二層案例 |
| P1 實作前閱讀 | 如何避免初始化覆蓋人工資料？ | [design.md](design.md) D1～D6；[初始設定規格](specs/dxf-review-initial-design-settings/spec.md) | 交易、來源身分與生命周期 |
| P1 實作前閱讀 | 精確規則怎麼改？ | 本 change 的 `member-center-elevations`、`member-elevation-connections`、`support-adjacency`、`support-design-zone-settings`、`dxf-waler-level-groups`、`dxf-waler-contact-face-recognition` delta specs | 按受影響模組選讀 |
| P2 需要時再讀 | 過去為何可自動分區？ | `32ad37a:dxf_import/initial_zoning.py` 與封存的 `2026-09-23-geometry-based-support-adjacency` | 僅作歷史參考，不直接恢復舊限制 |

本次可先跳過 Solver 評分、搜尋參數、Jack 排列算法、輸出排版，以及其他無關 main specs。

## 快速摘要

- Y1A 在新設定模式下，尚未分區／填高程便失去支撐辨識所需的圍令資訊，四支圍令也報接觸側不明；既有模式用初始 0 mm 可辨識四支圍令與十五支直撐。
- 新的 v2 DXF Review 在辨識前準備可用高程：第二層圍令 `100 mm = 0.100 m`，其餘適用構件 `0 mm`；接著自動建立一般可編輯的分區與型式，材料全部空白。
- 圍令「接觸側」指朝支撐本體的那一側：選這一側可借用不同高程的合格平面幾何證據；正式連接與工程限制仍須同高程。
- 支撐優先用可靠正式圍令兩端關係分區；不足時只重用全組方向與唯一橫向排序，歸屬不明者自行成區，不新增距離分群 heuristic，也不要求普通支撐等長。自動設定不新增確認、預設值警告或匯入豁免分支。
- 只初始化新來源；使用者修改、既有專案、續作缺值及來源失配不被自動補值或重新分區。

## 現況與目標

| 項目 | 現況 | 目標 |
| --- | --- | --- |
| 新 v2 Review 高程 | 新來源未分區即無高程，可能先失去構件 | 初始 0／100 在辨識前可用，發布時成為正常分區／托梁設定 |
| 支撐分區與型式 | 須人工建立才可繼續設定 | 自動建立、可直接修改，材料空白 |
| 第二層圍令 | 缺同高程 member 時無法選接觸側 | 可借同 XY 幾何的異高程 member 選實體外緣，不建立跨高程連接 |
| 來源資訊 | 有圖面辨識寬度及材料判讀 | 保留圖面資訊，實際設計材料仍由使用者決定 |
| 預設資料提示 | 缺設定可能衍生大量問題 | 正常初始化不出特殊提醒；真正幾何錯誤照常處理 |

## 主要流程

1. 讀圖與圖層用途分類，對新來源準備 0／100 mm 初始高程。
2. 辨識構件；用平面合格 member 證據選圍令接觸側，用同高程證據建立正式連接。
3. 支撐依「可靠正式 topology → 既有方向資格與唯一排序 → 不確定者自行成區」建立初始分區，指派空材料型式；其餘一般構件取得相符高程的初始分區，托梁保留獨立設定。此處 topology 指正式同高程的兩端圍令身分／可靠 chain 對應，不含判側證據。
4. 在同一 staged Review 交易完成來源綁定、設定投影與驗證，一次發布；使用者可直接檢查、編輯及完成匯入。
5. 後續重新辨識與續作沿用已保存決策，只處理真正新增來源，不重置人工設定。

## 不變事項

- 正式連接要求有效整數 mm 高程完全相同；來源整合與去重仍受原來源／高程隔離規則約束。
- 原幾何門檻、有限交點、來源唯一性、unique-first 判側優先序及無證據／衝突時的人工修正維持。
- Solver 評分、候選數、Beam Width、Random Seed、Jack 與雙路工程限制不變。
- 空白材料沿原備援與準備檢核，不新增材料推測、採購政策或計算放行。
- 保存、暫停、附加／取代、人工正式化及成果保留使用既有交易與來源映射契約。

## Why

缺少初始設計設定不應反過來阻止辨識出可供設定的構件。將預設值集中在初次初始化，並分清「看哪一側」與「是否真的連接」，可恢復 Y1A 的順暢匯入，減少例外流程。

## What Changes

- **BREAKING（v2 全新 DXF 來源）**：以正式可編輯的初始設定取代未設定高程／未分區／未選型式；第二層圍令初值 100 mm，其餘 0 mm，不推測真實樓層。
- **BREAKING（DXF 辨識政策）**：允許跨高程 side-only evidence 選圍令實體外緣；正式 terminal identity、endpoint、連接與限制仍同高程。
- **BREAKING（v2 DXF 初始分區）**：恢復幾何導向的初始分組，普通支撐不加長度一致門檻；預設材料一律空白，保留圖面量測資訊。

## 範圍

### In Scope

v2 新 DXF Review／新來源的初始化、重新辨識保留、Pause／Resume、附加／取代交接；空材料型式與可編輯初始分區；跨高程判側與正式同高程關係的隔離；圖面資訊呈現及不新增預設提醒；對應回歸與實作完成後的文件更新。

同時修正 Y1A 完成流程揭露的角撐確認身分衝突：沿既有可靠 body／repair subject 區別同一 DXF 根來源的正式角撐，保留逐構件確認及原簽章失效規則，不新增工程資格或 schema。技術邊界見 design D7。

### Out of Scope

既有檔案自動 migration、載入補零、legacy／v1 自動轉 v2、Main／CAD 人工新建構件的自動歸區、使用者刻意移出分區或清空高程後的自動修復、分區改派自動跟隨、Solver 規則調整，以及無可靠側向證據時自動將來源軸當正式接觸面。

### 既有規格衝突

明確取代 v2「新 DXF 不補零」與「新 DXF 支撐保持未分組」政策，並對「判側只用同高程」新增有界例外；第二層用途僅在初始化時決定 100 mm。不是繞過目前規則的 bug fix，實作必須依本 change deltas 更新對應行為。既有資料、人工設定及正式同高程連接規則不藉此改寫。

## Capabilities

### New Capabilities

- `dxf-review-initial-design-settings`：集中定義新來源初始值、型式、分區、無特殊提示、來源生命週期與原子發布。

### Modified Capabilities

- `dxf-corner-brace-repair-tool`：以既有精確 subject 修正同根來源角撐確認 key，明確取代原 root-only 確認條款；其餘 repair／replay 與 signature 失效條件保留（D7）。

- `member-center-elevations`：v2 新 DXF 來源採有效初始 0／100，不將已有缺值視為零。
- `member-elevation-connections`：跨高程證據只可選圍令側，正式關係仍隔離。
- `support-adjacency`：v2 DXF 恢復保守初始分區；可靠正式 topology 優先，不足時只用既有方向／排序 facts，不確定者自行成區，不恢復舊等長或增加距離限制。
- `support-design-zone-settings`：初始分區／空材料型式直接作一般資料，沿既有設定與交接規則。
- `dxf-waler-level-groups`：第二層新來源的 100 mm 初始值與材料建議／設計值分離。
- `dxf-waler-contact-face-recognition`：分開判側 evidence 與正式 terminal topology，維持單一接觸面結果。

## 驗收重點

- 正式 v2 流程讀 Y1A 原始 DXF，不先人工設分區／高程即可保留 W1～W4 與 15 支 Strut；空材料型式及分區可保存、續作與交接。其餘必要人工確認照原規則。
- 第二層圍令 100 mm、member 0 mm：可唯一選出真實接觸外緣，第二層可單獨成區，沒有假 From／To、候選採用或 forbidden point。
- 真正沒有側向證據或證據衝突仍 blocking；其他高程不造成正式連接競爭。
- 自動分組在來源重排／端點反向下等價；無 topology 但全組方向／排序唯一者可同區，相隔很遠不單獨構成拆區理由；1 mm tie、互斥歸屬及 0°／4°／8° 方向鏈不任選分法，競爭 units 自行成區。正式雙路仍為不可拆 unit。
- Y1A 的唯讀查證顯示 S1～S15 均正式指向 W3→W2、方向 `(0,1)`、橫向排序唯一；初始支撐分區應直接由這些 facts 成立，不需要 topology-missing spatial heuristic。這是既有 fixture 證據，不是新 v2 流程已完成實作的宣告。
- 編輯後重辨識、Pause／Resume、Append、來源變動、失敗回滾不覆蓋已接受資料，不以任何初始化身分額外提醒。

## Impact

主要涉及 `dxf_import/review_workflow.py`、`elevation_context.py`、`recognition.py`、`waler_contact_face.py`、`design_zones.py`、`member_design_projection.py`、Importer 的 cache/context 與對應 UI adapter；分區幾何重用 `bracing_optimizer/domain/support_adjacency.py`。設定沿現行 `MemberDesignSettings`、Project schema 6、Review state 2 保存，無新依賴、無版本 migration。

沿用既有架構邊界；會改變 Domain 的初始高程／辨識政策與 Workflow truth，實作驗證後才更新長期文件。Solver 算法不改，只需視需要更新輸入來源說明。本提案沒有未決的產品問題；精確模組切分與內部名稱屬實作選擇。
