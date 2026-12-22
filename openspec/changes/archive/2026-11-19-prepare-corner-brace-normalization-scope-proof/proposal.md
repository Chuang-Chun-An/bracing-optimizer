## 閱讀導航

- **P0 現在必讀**：本頁快速摘要、不變事項、Stop gate；只review Change 1，主change的geometry細節可先跳過。
- **P1 實作前閱讀**：design D1–D5、scope-proof delta R1–R6、tasks對應階段；implementation仍須另行Apply授權。
- **P2 需要時再讀**：planning-evidence的code與上游核准索引、planning-consistency-review；B1/B2 raw、terminal及Solver不需重讀。

## 快速摘要

- Scope proof是「來源、顯示屬性、高程owner及人工權限都可證明屬同一範圍」的當次唯讀證據；目前CornerBrace入口缺完整證據，不能憑缺值判安全。
- 只補Importer展開metadata、Workflow既有state的投影、primitive/group傳遞及保守eligibility evaluator。
- Protected、unknown、metadata缺失／矛盾或不能唯一partition的root全部標legacy fallback；每項proof都有來源與具名reason。
- **即使完整proved，所有正式recognition仍使用原legacy路徑。** 不新增canonical geometry、不改任何工程結果、人工state、diagnostics或序列化輸出。
- 本輪只建立planning，不Apply、不跑tests／recognize；不建立後續兩個changes。

## 現況與目標

| Before | After（本change未來Apply後） |
|---|---|
| Primitive只有XY geometry及root handle，缺leaf／resolved style／scope evidence | 另附當次immutable metadata，原geometry欄位不改 |
| Workflow有高程與人工狀態，但group入口沒有完整proof | 單向傳既有owner/status/authority facts，unknown不被推定auto-only |
| 無可供後續使用的同scope資格／fallback理由 | 私有evaluator輸出proved／fallback與來源；不取得啟用權限 |
| 正式流程由原fragments建立CornerBrace | **仍完全相同**，safe proof不改分流 |

## 主要流程

1. Workflow凍結本次既有elevation／source activity／人工authority facts。
2. Importer沿原展開保留effective child layer/usage、resolved style/visibility、leaf path／transform／有效Z；不重算或改寫來源幾何。
3. `_Primitive`／`_GeometryGroup`帶私有metadata，evaluator核對每項proof及root完整partition，輸出具名fallback理由。
4. 無論結果為何，都呼叫同一既有legacy recognition；metadata隨operation結束丟棄，不進result／payload。

## 不變事項

DXF bytes、原source catalogue／SourceGeometry及binary64端點、group角色與handles、RailTrack／body／CornerBrace／relationships／ownership、messages及ordering、人工／pending／excluded／elevation／confirmation／Resume與Project／Review序列化全不變。新reason只供私有record與focused檢查，不加入既有EntityDebugInfo、diagnostics、ReviewItem或debug JSON。沒有新persistent schema、cache、UI、跨root機制或通用framework。

## Why

已核准主change需要可靠scope證據才可研究後續正規化，但目前入口沒有完整metadata。先獨立建立可追溯、保守且不啟用新辨識的契約，可避免將缺值、顯示繼承或人工target誤判成可合併來源。

## What Changes

- 新增operation-local scope metadata producer→carrier→eligibility result的內部契約。
- 保存layer/usage/role、BYLAYER/BYBLOCK style/visibility、leaf instance／transform／有效Z、高程owner/status/proof、active/excluded owner及auto-only/protected/unknown authority。
- 定義metadata不足、矛盾、跨scope與人工保護的整root fallback；同一資料只重排entities不改proof結論。
- 明定proved不等於canonical啟用，及所有既有工程／persistent observable輸出完全不變。

## Capabilities

### New Capabilities

- `dxf-corner-brace-normalization-scope-proof`：內部可檢查的scope evidence與legacy-only observable contract；不定義canonical geometry。

### Modified Capabilities

無。既有CornerBrace／repair／exclusion／elevation規格維持；不提前套用主change的D2/D3／B2新expected。

## In Scope

`DXFImporter._extract_entity/_geometry_groups/convert`、`recognition._Primitive/_GeometryGroup`、Workflow到convert的現有接點，以及一個CornerBrace限定的小型私有ephemeral scope模組。Focused／輸出／serialization驗收只在tasks規劃，不在本輪執行。

## Out of Scope

Canonical union、support/seed／D2/D3、terminal、ownership、physical identity／legacy mapping、diagnostic分類或排序改動、B1/B2重查、schema migration、cache、通用metadata framework、UI／withdraw、跨root與Domain／Solver。後續兩個implementation changes不建立；主changeartifacts亦不修改。

## Impact

只在DXF subsystem現有Workflow→Importer→recognition boundary傳唯讀projection；實際caller與record見design D1/D2。不改Architecture、Domain／Solver、Workflow交易或persistence truth，正式工程及user-visible行為預期零變化。無新runtime dependency；現有ezdxf屬性解析不render、不依賴Tk。

## Stop gate

需要persistent schema／通用framework、無法從既有Workflow取得人工authority、接線會改既有辨識輸出、unknown/protected可能成proved，或必須改D1/D2/D3/B1/B2政策時，停止並列具體矛盾，不自行擴張。一般單root資料不完整是既定fallback，不是猜safe或重開政策的理由。

目前未發現需新產品決策的問題；B1/B2維持已解除。完成planning及strict後等待review，不Apply或archive。Strict只驗artifact結構，不證明實作已完成。
