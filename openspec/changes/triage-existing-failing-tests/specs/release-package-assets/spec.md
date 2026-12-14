# Spec Delta：release-package-assets

## 閱讀導航

- **必讀**：「正式發行包提供四份 DXF 使用者素材」。這條移除 `Y29_test.dxf`，並把 Y05 第三層 `S-BEAM` 的預設改為連續壁，與角撐的正式 76-root 基準一致。
- **條件式閱讀**：「正式發行包只預置核准 Project 與 runtime 資產」。只是把對上一條的引用從「五份」改成「四份」，其他內容不變。
- **可先跳過**：本 capability 的其他 Requirement 不受影響。

## RENAMED Requirements

- FROM: `### Requirement: 正式發行包提供五份 DXF 使用者素材`
- TO: `### Requirement: 正式發行包提供四份 DXF 使用者素材`

## MODIFIED Requirements

### Requirement: 正式發行包只預置核准 Project 與 runtime 資產

正式 build output SHALL NOT 預置任何未核准 Project payload，也 SHALL NOT 包含 regression-only fixture directory。Release resource list MUST 只包含以下四類：
- 應用程式 runtime 必要資產；
- 軟體資訊視窗所需的「起始歷史紀錄」精確投影；
- 「四份 DXF 使用者素材」Requirement 指定的檔案；
- 「正式發行包提供兩個 Project 案例」Requirement 指定的兩個 Project。

該歷程 resource SHALL 完整對應 `docs/DEVELOPMENT_HISTORY.md` 的「起始歷史紀錄（截至 2026/09/28 早上）」表格，且 MUST NOT 包含其他 Project payload、regression fixture、OpenSpec artifact 集合、完整 `docs/DEVELOPMENT_HISTORY.md` 或其他 repository 文件樹。

#### Scenario: 檢查乾淨 checkout 的正式 build output

- **WHEN** 從只含 tracked files 的乾淨 checkout 建立正式發行包
- **THEN** package SHALL 只在 `project_cases/` 預置兩個指定案例，且不含 `tests/fixtures/`、`test_cases/` 或其他 Project
- **AND** package SHALL 保留應用程式啟動、inventory、圖片、DXF symbol、CAD bridge、軟體資訊視窗的起始歷史紀錄投影與四份指定使用者素材

#### Scenario: 首次開啟 Project 清單

- **WHEN** 使用者首次啟動尚未另行建立 Project 的正式發行版本
- **THEN** Project 清單 SHALL 只包含兩個指定預置案例
- **AND** SHALL NOT 將 `sample_dxf/` 內素材或起始歷史紀錄 resource 顯示為已建立 Project

#### Scenario: 正式發行包可離線顯示起始歷史紀錄

- **WHEN** 使用者從正式 build output 在沒有 repository 與網路連線的環境開啟軟體資訊
- **THEN** package SHALL 提供顯示完整起始歷史紀錄所需的 runtime resource
- **AND** 該 resource SHALL NOT 要求存取 `openspec/changes/` 或外部服務

#### Scenario: 正式發行包排除其他歷程區段

- **WHEN** 檢查軟體資訊視窗使用的 release history resource
- **THEN** resource SHALL 逐筆對應「起始歷史紀錄」的日期與紀錄文字及原始順序
- **AND** MUST NOT 包含「Codex／OpenSpec 封存紀錄」、「人工補充紀錄」或「AI 對話統計」區段

### Requirement: 正式發行包提供四份 DXF 使用者素材

正式 build output SHALL 在 `sample_dxf/` 直接包含且僅包含下列四份 DXF，檔名 MUST 保持不變：

- `y29第一層.dxf`
- `Y1A擋土支撐簡化版.dxf`
- `670-CO-Y05-FW-圖紙 - 005 - Y05站 安全支撐系統 第一層支撐平面圖.dxf`
- `Y05第三層支撐平面圖.dxf`

`Y29_test.dxf` 已依使用者 2026-12-14 決定移出正式素材，MUST NOT 再列入 build allowlist。

這四份檔案屬於正式 user materials，不得被歸類為 regression-only fixture；使用者 SHALL 能以既有 DXF 匯入流程自行選取它們。`y29第一層.dxf` SHALL 使用獨立的檔名限定圖層預設，其內容 SHALL 只引用該圖檔實際存在的圖層名稱。

`Y05第三層支撐平面圖.dxf`（Y05-03 範例）SHALL 以不分大小寫的精確檔名，優先選用獨立預設：

| 圖層 | 預設用途 |
| --- | --- |
| `S-COLS` | 中間柱 |
| `S-GRID`、`S-GRID-IDEN` | 輔助線 |
| `支撐` | 支撐 |
| `圍令` | 圍令（第一層） |
| `角撐` | 角撐 |
| `S-BEAM` | 連續壁 |
| `托梁` | 托梁 |

其餘圖層預設忽略，包含 `0` 與 `I-WALL`。

第三層圖面名稱不改變「圍令（第一層）」在同一開挖支撐層內的來源分組語意。既有 Y05 第一層與專案代碼 fallback 預設 MUST 保持不變；已保存的合法人工分類 SHALL 沿用既有優先序，不因新增預設而覆寫。

#### Scenario: 檢查 sample_dxf 內容

- **WHEN** 正式 build 成功完成
- **THEN** `sample_dxf/` SHALL 存在且恰好包含上述四個檔名
- **AND** 四份檔案 SHALL 可作為 DXF 開啟，不得是 placeholder、捷徑或缺漏副本

#### Scenario: 同站不同圖使用獨立圖層預設

- **WHEN** 使用者首次匯入 `y29第一層.dxf`
- **THEN** 系統 SHALL 依其精確檔名套用獨立圖層預設，不受已移除的 `Y29_test.dxf` 舊預設影響
- **AND** 預設中的每個圖層名稱 SHALL 存在於該圖檔，例如 `SE-DW` 為輔助線、`ES-壓樑` 為托梁

#### Scenario: Y05 第三層與第一層使用獨立預設

- **WHEN** 使用者首次匯入 `Y05第三層支撐平面圖.dxf` 與既有 Y05 第一層素材
- **THEN** 第三層 SHALL 使用上述八個圖層用途（`S-BEAM` 為連續壁，角撐只來自 `角撐` 圖層），其餘圖層忽略
- **AND** 第一層 SHALL 保持 `0`、`I-WALL` 為連續壁及 `S-BEAM` 為角撐的既有預設
- **AND** 第三層的精確檔名預設 SHALL 優先於一般 `Y05` 專案代碼 fallback

#### Scenario: 指定素材來源缺少

- **WHEN** build workspace 缺少任一 allowlisted DXF source
- **THEN** build SHALL 失敗並指出缺少的素材
- **AND** SHALL NOT 產生被視為成功的缺件正式包
