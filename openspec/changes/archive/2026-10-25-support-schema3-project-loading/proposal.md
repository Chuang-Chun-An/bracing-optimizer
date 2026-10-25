# 開啟 schema 3 舊專案並保留成果

## 閱讀導航

| 分級 | 要回答的問題 | 文件／段落 |
|---|---|---|
| P0 現在必讀 1 | 舊案改完後能做什麼？ | 本頁「快速摘要」「現況與目標」 |
| P0 現在必讀 2 | 開啟與存檔會不會改掉舊案？ | 本頁「主要流程」「不變事項」 |
| P0 現在必讀 3 | 支援範圍到哪裡？ | 本頁「In Scope／Out of Scope」「已確認決定與重新評估條件」 |
| P1 實作前閱讀 | 怎麼辨識與轉換舊資料？ | [design.md](design.md) D1～D4；[版本相容 delta](specs/project-schema-compatibility/spec.md)「schema 3 舊成果須完整轉入現行成果歷史」；[輸入 delta](specs/project-input-row-schema/spec.md)「schema 3 輸入須按明定舊語意轉換」 |
| P2 需要時再讀 | 交易、失敗及驗證怎麼處理？ | design D5～D7；[tasks.md](tasks.md)「實作前閱讀」；主規格 `project-schema-compatibility` 的 schema 4 retained source 條款 |

可先跳過 Solver 搜尋／評分、DXF 辨識演算法、設計分區管理 UI 與 Web Demo。名詞：`schema_version` 是 Project JSON 的格式版本；「適配」是把已知舊欄位換成現行表示，保持原工程資料與材料排列；「待驗證」表示尚未依目前工程條件確認，並不代表布局已判為不合法。

## 快速摘要

- 新版至少能開啟真正的 schema 3 Project，包含輸入與既有支撐／圍令成果，不要求重新建案或重新匯入 DXF。
- 舊單 Jack 設定、尚未提供的指定斷點，以及舊成果格式，在載入邊界依明定規則轉換；不讓 UI 或 Solver 接收兩套資料結構。
- 缺高程保持未設定；缺設計分區設定維持既有 legacy 編輯模式，不自動補零、建立型式或重分區。
- 舊布局、可辨識的選用及原有計算資訊保留，當前驗證為待更新；開啟與保存不搜尋、不重驗工程。
- 開啟不覆寫來源、不標 dirty；使用者明確 Save／Save As 才依既有交易寫 schema 5，保留原子替換、備份及失敗保護。

## 現況與目標

| 面向 | Before：已查證現況 | After：本次目標 |
|---|---|---|
| schema 3 輸入 | Git 基線兩份正式範例均在欄位檢查被拒絕：有 `TargetJackRegion`，缺 `JackCount`／`TargetJackRegions`／`RequiredJoints` | 按 schema 3 明定語意轉成現行欄位後開啟 |
| 高程／新設計設定 | 原本就是選用資料；缺省不應成為載入阻擋 | 沿用缺省行為，不把版本升級當成填入工程資料的授權 |
| 支撐成果 | schema 3 保存單一 `jack_center`／`jack_region_id`；現行舊成果檢查要求逐 Jack facts | 讀取已知舊成果，保留 ordered pieces，轉入現行成果歷史 |
| 圍令成果與勾選 | 目前已有 schema 4 歷史適配及多重舊勾選衝突表示 | 重用其規則，不因 schema 3 額外挑選或丟掉方案 |
| 存檔 | 現行成功保存寫 schema 5／result format 1 | schema 3 開啟後同樣走既有 Save／Save As；不新增強制另存或額外確認流程 |

## 主要流程

1. 使用者開啟 schema 3 Project；系統先檢查版本與已知舊結構。
2. 在隔離資料中轉換舊輸入與成果，保留 Project 資訊、DXF 關聯及選用資料缺省。
3. 完整驗證轉換後的現行結構，再一次採用 Project；全部舊成果進入目前成果歷史，當前驗證待更新。
4. 使用者可檢視、保存並依現行規則匯出已選成果；要重新計算時，才依原有工程 gate 補齊高程等必要條件。
5. 明確 Save／Save As 寫出 schema 5，再開啟時不需要 schema 3 轉換；失敗不部分採用或部分保存。

## 不變事項

不改工程硬限制、評分、候選數、搜尋階段、Seed、材料比例政策、現有計算／人工編輯 gate、DXF Review 格式或辨識演算法。schema 4／5 原本可讀資料繼續可讀，未知未來版本及損壞結構繼續拒絕。舊檔缺高程不等於高程零；載入成功不等於舊成果已符合新工程規則。

## Why

近期欄位及成果格式變動，使仍有效的 schema 3 舊案無法開啟，使用者因此不能延續已輸入資料與既有配置。需要明確的版本相容入口，取代目前「較舊標籤仍須符合較新結構」的有限相容政策。

## What Changes

### In Scope

- 明確支援 `schema_version: 3` 的既有正式輸入及支撐／圍令成果結構，以及既有允許的「標籤為 3、內容已符合較新結構」相容檔。
- 版本專用的輸入轉換、成果歷史適配、選用／衝突保留及現行結構再驗證。
- 高程、新設計設定、輔助限制來源缺省語意；Project 資訊、既有 Zoning／材料、DXF workflow／來源資料保留。
- Open／Save／Save As 的零暗中重算、原檔保護、錯誤定位與交易回歸。
- 舊版來源可追溯的 regression fixtures 與 schema 3→5→5 往返驗證。

### Out of Scope

- schema 1／2 或無版本舊結構的新增 migration、任意混合格式修補、獨立升級工具及批次改寫使用者 `project_cases/`。
- 新版存回 schema 3、讓舊程式讀 schema 5、自動填高程、猜建設計分區／型式、重新配對或修復工程幾何。
- 丟掉不能解析的單筆成果後勉強開案、唯讀原始資料回收區或其他新的救援模式。
- 恢復已被舊版覆蓋的歷史、建立新的舊 verdict 展示歷程、搜尋／評分與其他 change 的實作。

## Capabilities

### New Capabilities

無。沿用既有 Project 相容與輸入契約。

### Modified Capabilities

- `project-schema-compatibility`：將明定 schema 3 結構納入可讀範圍，保存既有成果並適配歷史；Open 不改來源，Save 輸出現行版本，錯誤保持原 state。
- `project-input-row-schema`：允許 schema 3 專用載入邊界依舊語意轉換；現行 canonical row 驗證、hydration 與 UI 的零修補責任維持。

## Impact

主要影響 `ProjectSerializer`、`ProjectService.load_project()`／hydration、Application 的小型 schema 3 adapter，以及既有 `result_history_projection.py`／`ProjectResultModel` 成果適配接點和測試。沿用 Presentation→Application、Infrastructure→Application／Domain contract 的方向，不新增 Domain→Infrastructure 依賴或第二套 Solver。

本次改變 Persistence／Workflow 的長期相容政策；實作及驗證後更新 README、ARCHITECTURE 與 WORKFLOW 的相關說明。Domain 工程規則與 Solver truth 不變，Project 最高版本仍為 5。

## 既有規格的明確取代

本次 delta 明確取代「不為任何 legacy row 建立轉換例外」及「舊 scalar Jack 一律不支援」在 **schema 3 專用載入入口**的適用範圍。schema 4／5 缺必要欄位仍拒絕，不把 schema 3 相容擴成通用補值。`support-jack-configuration` 的現行複數 runtime／保存契約不變；adapter 完成後只留下現行表示。schema 4 retained source 與 schema 5 歷史、legacy 設計模式及多重選用衝突規則繼續沿用。

## 已確認決定與重新評估條件

已確認：至少支援 schema 3，輸入及舊成果都保留；缺高程與設計設定沿用現行相容語意。目前沒有待使用者決策的產品問題。

已找到 Git `c95d333` 的 schema 3 serializer／row contract，及兩份不含成果的正式範例；有成果案例須從同版 serializer／既有測試模型製成固定測試資料，記錄來源，不能把新版檔改標 3 冒充。這是具體驗證工作，不是接受任意未知舊格式的承諾。若實際合法 schema 3 寫入資料超出本設計列出的格式、或可靠轉換需要改動工程規則，先說明證據與差異再修訂本 change，不默默丟成果或擴大猜測。
