## 閱讀導航

- **P0 現在必讀**：本頁快速摘要／不變事項、design D1「依賴與未啟用邊界」、spec R8「正式輸出不變」。只review Change 2。
- **P1 實作前閱讀**：Stage B讀design D2/D3、spec R1/R2/R5；Stage C讀D4/D5、R3/R4；Stage D讀D6、R6/R7；tasks對應group。
- **P2 需要時再讀**：planning-evidence的code／既有ledger索引與父change D1–D4/P5 B–D。B1人工identity、diagnostic producer、Resume與效能量測屬Change 3，可先跳過，不重新調查。

## 快速摘要

- Canonical finite support是同一已證明scope內真正連續的有限線形；原fragments仍完整保留作provenance（來源追溯），不提供重複幾何票數。
- 依已接受三階段拆分建立Change 2：B exact support與coverage mapping → C continuous seed與selected-body共同座標測量 → D finite terminal／ownership輸入adapter。
- 依賴已封存的`prepare-corner-brace-normalization-scope-proof`；沿用其私有proof records，不另建scope權限系統。
- **即使未來Apply本change，正式recognition仍全legacy**；新core只由focused tests／隔離驗收直接呼叫，無public開關、正式啟用或新persistent payload。
- 本輪只有Planning；不Apply、不改production/tests/golden/DXF、不建立Change 3。

## 現況與目標

| Before | After（本change未來Apply後） |
|---|---|
| Change 1已提供當次scope proof，但沒有canonical computation core | 新增可獨立驗證的pure B–D core，只接受完整同scope evidence |
| 75mm fragments無法提供100mm seed、重複endpoint可改width | 隔離core對continuous support套seed，width按唯一有限線長積分 |
| 原segment身份同時用於幾何衝突與來源追溯 | 計算interval／角色與原fragment provenance分離，有限coverage可逐段追回 |
| 正式Workflow與Importer使用legacy | **繼續全部legacy**；新core未接正式route，正式結果及serializer不變 |

## 主要流程

1. Focused caller提供原source geometry、原fragment records及Change 1同scope proof；不足即整root不建立canonical bundle。
2. B以binary64精確有理值建立同線閉區間聯集、maximal supports及atomic provenance coverage。
3. C從maximal continuous support建立方向，完整列舉tracks/pairs；每body僅用selected physical rails建立共同frame並積分width。
4. D以可見有限contacts、interval-specific sources對接原graph／ownership及selection政策，保存完整競爭證明。
5. 依synthetic與已核准physical ledger驗core；另驗正式入口仍legacy。人工／高程／diagnostics／正式啟用留Change 3。

## 不變事項

不跨root／role／高程owner／style/visibility／authority；unknown/protected/missing/conflicting整root fallback，不以兩個None、同layer或幾何重合補proof。沿用exact union、100mm seed、D3及terminal/ownership既定產品政策；不重新開啟B1/B2。

原geometry binary64（含signed zero）、segment IDs／方向／順序、source catalogue不改。既有2°、25mm spread、width `(250,600] mm`、50mm downstream seam、coverage `>=50%`、expected slenderness `>=3`、每端extension `<=600mm`及ownership數值精度不變。正式members／relationships／ownership／ambiguity／diagnostics／人工state與Project/Review/debug序列化不變。

## Why

Scope producer已獨立完成，下一個依賴是能驗證表示不變性的有限幾何核心。先把B–D與人工相容性及正式接線分開，可確認seed、D3共同frame與完整ownership輸入成立，而不讓尚未整合的政策進入產品。

## What Changes

- 新增CornerBrace限定、root/operation-local immutable support/provenance bundle與pure建構入口。
- 新core實作exact duplicate／reverse／covered／overlap／exact adjacent union，保留任何正gap與原來源範圍。
- 新core實作已核准的continuous seed、selected-only body frame、unique finite-length weighting、finite terminal／ownership adapter；既有resolver與工程規則不重寫。
- 規劃B/C/D各自focused、逐pair／ownership證據及rollback gate，並強制正式入口不呼叫canonical core。
- 父change的**BREAKING recognition policy只存在未啟用core**；本change不改正式recognition capability的外部行為。

## Capabilities

### New Capabilities

- `dxf-corner-brace-canonical-finite-support-core`：未接正式route的pure finite-support建構、provenance、D2/D3與terminal/ownership輸入契約，及legacy-only非干擾驗收。

### Modified Capabilities

無。`dxf-corner-brace-normalization-scope-proof`維持全部要求；現行occluded-rail與end-plate-ownership主spec保持原正式行為。父change的production政策delta不提前同步或複製成正式啟用要求。

## In Scope

一個擬新增的`dxf_import/corner_brace_visible_support.py`；`corner_brace_recognition.py`的私有canonical接點／body測量adapter；`recognition.py`的單一raw-source轉換與未接線pure協調入口；必要focused tests與隔離oracle驗收。Ownership/graph函式作既有consumer，不改policy、memo或LRU。

## Out of Scope

正式Importer／Workflow canonical分流、physical member identity／legacy mapping、人工repair／elevation／confirmation／Resume、diagnostic producer／近軸候選consolidation、golden更新、schema/persistence、cache、public UI/API／feature flag、跨root／近似union／填gap、cycle/BCC改動、contour/candidate刪減、Domain/Solver重構與效能優化。不得建立Change 3。

## Impact

沿用DXF subsystem的pure recognition／geometry邊界；原DXF/catalogue及Workflow人工state仍是唯一truth，沒有新runtime dependency或通用geometry framework。細部位置與相鄰tests見design及planning-evidence。

Change 1目前Y05第三層67 proved／82 fallback、149全部legacy。本change不提升此數字，也不為重現149-root歷史oracle偽造live proof。父B2的10,071-pair／514 raw bodies／513 evidence／60 formal／290 diagnostics是分層測例來源，不是本change正式workflow的新golden。

## 依賴、停止條件與交付

已核准政策沒有新增選擇；record命名及小型接點是implementation choice。若需要改D1/D2/D3、ownership／selection工程目標、scope guard、人工權限、schema或啟用正式route，停止回review，不自行擴張。Core測例失敗不能以無聲fallback或放寬expected掩蓋。

本輪交付proposal、design、delta spec、tasks、planning evidence及consistency review，執行strict後停止。Strict只驗artifact結構；未來Apply須另行授權，並不因規劃完整而開始寫程式。
