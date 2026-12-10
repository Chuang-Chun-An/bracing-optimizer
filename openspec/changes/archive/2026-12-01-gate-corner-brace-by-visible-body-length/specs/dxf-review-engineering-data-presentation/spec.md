# dxf-review-engineering-data-presentation Spec Delta

## 閱讀導航

- **必讀**：「角撐前段停止必須顯示原因與量測」。
- **條件式閱讀**：實作formatter時，閱讀主規格「診斷說明必須保留判讀所需資訊」「顯示重算必須重用既有helper」「顯示補強不得改變診斷identity」。
- **可先跳過**：斷點、構件寬度、Waler直接連接與雙圍令群組顯示；本change不修改它們。

## ADDED Requirements

### Requirement: 角撐前段停止必須顯示原因與量測

DXF Review全部問題清單、選取subject問題明細及CornerBrace修補入口 SHALL以一致繁體中文區分：找不到合格finite Waler／Strut relationship、存在多組relationships、expected slenderness不足、任一端connection extension超過`600 mm`及visible-length不足。Visible-length不足時，顯示 MUST包含`D`、threshold、左側visible union與右側visible union，長度使用`mm`並維持既有顯示精度。多關係時 SHALL在structured identities可取得時列出候選Waler／Strut正式ID或source handle，但不得推薦或預選winner。

顯示 MUST只格式化recognition保存的structured admission／stop evidence。Presentation不得重新列舉rails、計算interval union、建立finite intersections、改判verdict、解析message取得工程數值，或因顯示候選而改變diagnostic owner、`source_handles`、`member_ids`、severity、ordering及blocking truth。Structured值缺失時 SHALL顯示保守中文說明，不得補零或猜測。

#### Scenario: 可見長度不足顯示完整量測
- **GIVEN** `D=4600 mm`、threshold=`2000 mm`、左側=`1850 mm`、右側=`1720 mm`
- **WHEN** 系統顯示該blocking diagnostic
- **THEN** 說明 SHALL明示「可見長度不足」及四項帶`mm`量測
- **AND** SHALL提示使用者檢查角撐線或使用修補工具

#### Scenario: 多組關係顯示候選但不推薦
- **WHEN** stop evidence包含兩組不同active Waler／Strut identities
- **THEN** 說明 SHALL明示「存在多組關係」並列出可定位候選
- **AND** MUST NOT使用「建議採用」「目前採用」或預選標記

#### Scenario: 零組關係與可見長度不足不得混淆
- **WHEN** Body沒有合格finite relationship，因而無法計算可靠`D`與threshold
- **THEN** 說明 SHALL顯示「找不到合格關係」
- **AND** MUST NOT顯示為visible-length不足或虛構四項量測

#### Scenario: 顯示不改變診斷identity
- **WHEN** 前段停止說明加入reason、candidate identities及量測
- **THEN** 原diagnostic code、severity、role、owner、`source_handles`、`member_ids`、順序及Review completion blocker SHALL維持不變

#### Scenario: Structured量測缺失時保守顯示
- **WHEN** 舊result或legacy fallback只有可證實stop category而缺少某項量測
- **THEN** 系統 SHALL顯示可證實原因並將缺少量測標為不可取得
- **AND** MUST NOT從畫面geometry、鄰近構件或message文字近似重算

#### Scenario: 清單與明細使用同一投影
- **WHEN** 同一stop diagnostic同時出現在全部問題清單、subject明細與修補入口
- **THEN** 三處 SHALL使用相同reason、候選identity與量測來源
- **AND** 版面縮短不得改變工程語意或隱藏多關係事實
