## 閱讀導航

- **P0 現在必讀**：下方「2026-11-23 母案追溯狀態」、planning-evidence.md「母案承接追溯」的需求表及38項task表；舊Phase 5摘要可先跳過。
- **P1 實作前閱讀**：既有R1–R8、design D1–D7與P5所選Stage、tasks.md對應group；產品方向與B1/B2已接受，implementation plan仍待review，未授權Apply。
- **P2 需要時再讀**：planning-evidence.md 原始證據索引；既有 ownership 的 memo 要求、中心線延伸細節、Solver specs 可先跳過。

## 2026-11-23 母案追溯狀態

本案為原始規劃母案；實作已分別由三份子change承接並封存：Change 1 `2026-11-19-prepare-corner-brace-normalization-scope-proof`、Change 2 `2026-11-19-build-corner-brace-canonical-finite-support-core`、Change 3 `2026-11-23-integrate-corner-brace-visible-support-review-compatibility`。

使用者本輪授權追溯與文件收尾。完整承接證據集中於[planning-evidence：母案承接追溯](planning-evidence.md#母案承接追溯2026-11-23)，9項requirements及38項tasks皆有對照；其中5項tasks必須連同後續核准的驗收限定／取捨閱讀，不能宣稱原文無條件逐字完成。沒有發現需再Apply的產品缺口；GUI未執行範圍及52筆歷史高程saved-only限制保留。

本輪不勾選原38項tasks、不修改兩份舊delta、不Apply或同步main specs，也不封存母案。CLI strict通過仍提示ADDED requirement已存在，不能據此直接一般同步封存；母案結案方式留待review。下方「本輪／目前／未實作」等語句均為拆分前Phase 5的歷史快照，不能用其0/149或513-body數字取代當前scope-gated正式結果。現行產品契約以main specs及已封存三案為準。

## 快速摘要

- Canonical visible finite support 指同工程 scope 內真正連續、有界的可見線形；DXF 任意切段不應改變本體寬度或使合法方向消失。
- **BREAKING recognition policy**：100 mm seed 改作用於 maximal continuous support；width／offset 以不重複的有限線長積分，不以 fragments 票數平均。
- 原 fragments 完整保留作 provenance（來源追溯），但不提供額外幾何票數、隱藏端板邊界或唯一交點權限。
- 使用者已接受B1人工state相容性及B2新D3工程expected，解除Planning Blocking；本輪只進Phase 5 implementation planning。B3入口目前仍0safe/149fallback，未改production，沒有Apply授權。

## 現況與目標

| 現況 Before | 目標 After |
|---|---|
| Covered short 令 width 290→293.333→295 mm | 相同可見支持固定290 mm |
| 雙rail拆75 mm後1→0支 | Continuous-support seed恢復同等工程結果 |
| 隱藏endpoint影響terminal evidence | Visible finite junction與terminal proof分工 |
| Body／track signature依fragment IDs | Physical identity不依分段；舊人工權限不被新自動結果覆蓋 |

## 主要流程

既有root與工程scope確認 → exact interval union＋原始provenance mapping → continuous方向seed／RailTrack／body → visible intersections／完整terminal與ownership證明 → relationships → canonical診斷 → 既有Review流程。

Scope不能證明時保留原fragments與既有流程；不得用canonicalization猜測scope。舊人工target不能唯一對應時停止該subject的自動採用，要求review，不丟決策。

## 不變事項

不跨root、role、高程、style/visibility、人工authority。不近似合併、不填正gap、不將50 mm seam當visible線、不以像素辨識。Width hard range、2°方向容差、25 mm offset spread、50 mm downstream seam、coverage／extension／slenderness等數值不變。Ownership全部競爭證明、人工最高權限及Domain／Solver不變。這些是engineering constraints；normalization及身分編碼是recognition policy／implementation contract，不是Solver heuristic。

## Why

目前不可見的DXF表示差異會改變正式width或方向成立與否，違反角撐可見工程幾何的目的。前輪反事實已證明問題，也揭露diagnostics與人工identity不能當成純去重旁效應略過。

## What Changes

- 定義exact／reverse duplicate、covered、相交及首尾相接共線閉區間的同scope正規化。
- 定義兩層資料：canonical computation geometry與不可刪減的原fragment provenance。
- **BREAKING** 改100 mm seed、width／offset weighting與hidden terminal endpoint語意；不放寬既有body／relationship gates。
- 提出physical signature與人工compatibility契約，無唯一映射時review；不假設schema不用遷移。
- Diagnostics依physical body與真實問題，不以raw multiplicity生警告；Y05完整新D3 expected已review接受，未來implementation須逐筆驗收。

## Capabilities

### New Capabilities

- `dxf-corner-brace-visible-finite-support`：R1–R8涵蓋表示不變性、exact union、seed／width、junction／terminal、provenance、identity／人工安全、diagnostics與效能透明。

### Modified Capabilities

- `dxf-corner-brace-occluded-rail-recognition`：「完整候選必須全部列舉並優先於遮蔽 fallback」改以continuous support建立seed及width；保留完整列舉、ownership與關聯判斷順序。

既有end-plate ownership已允許等價重疊正規化；本案不重寫其唯一歸屬或完整有限支持門檻。Repair／elevation／Resume相容性由新R6約束；既有規格若需要外部行為修改，必須先補delta並review，不自行擴張。

## In Scope

同既有CornerBrace root內的exact finite support、representation-independent seed／offset／terminal輸入、interval provenance、physical identity設計與相容性阻擋、canonical diagnostics預期；synthetic與Y05驗收計畫。

## Out of Scope

近似共線、SOURCE_PRECISION_MM merge、填gap、跨root重組、全DXF framework、cycle／contour刪減、ownership演算法重寫、memo優化、Y29 _same_line、elevation cache、Solver、C/native。Schema／persistence migration **沒有實作授權**；若必要，先提出payload與舊檔方案回review。

## Impact

預期影響dxf_import的Importer展開metadata、recognition、corner_brace_recognition、finite graph／ownership輸入adapter及signature consumers（repair、source_exclusion、member_elevations、review_confirmation、workflow／Resume）。最小實際函式與擬新增單一私有support模組見design P5 A–F；serialized models不得順帶增加runtime payload。D5/B1已核准，仍須implementation plan review及Apply授權後才動程式。

沿用既有DXF subsystem架構；原始source catalogue／Workflow committed state仍各自是truth，不新增Domain／Solver依賴。Recognition產品契約會變；長期DOMAIN／相關文件僅在未來實作驗收後更新，本輪不改。

## 已核准基線與停止條件

B1 Planning evidence已完成：11/11真實template targets對完整新D3重建成功且adopted line exact相同；104/104真實corner elevations對唯一新正式member、明確relationship、原值及legacy trace均保留。既有serializer／public API最小fixtures涵蓋body relationship selection、confirmation、cached manual Resume、pending／excluded／restore及無唯一有效replay時保留原record、阻擋automatic採用與完成。沒有CornerBrace專屬withdraw，不新增此能力。Schema結論仍為「目前不需要，但不可由未驗證範圍推論全面免 migration」；沒有新schema或實際Project寫入，改檔fingerprint／recovery gate不變。

B2 Planning expected已由完整新D3產生：149 roots、10,071 track pairs，442舊raw bodies全部保留，另增72個；保留非等價interpretations後structured body evidence為513。Formal CornerBrace／relationships各60，均唯一對應原physical target與原Waler／Strut；完整流程產生290筆diagnostics。這是新結果，不是用舊441／290作golden。164／165筆歷史候選consolidation不生成正式user warning，不搬root；競爭body、ownership與BODY_UNRESOLVED保留，逐筆全文／owner／順序見新evidence，golden未修改。

使用者已確認D3：root合法continuous supports供應方向seed，body frame只由selected physical supports決定，不重套100mm；兩側共同frame作長度積分。Root track projection／原selection評分不回改；測量projection不消除既有ambiguity。本輪完成證據放在`tmp/corner_brace_visible_support_d3_selected_frame_20261119/`，舊證據保留。Expected是可證明同scope的canonical branch oracle，不能直接套到unknown／protected fallback；metadata仍須按既定producer contract實作及驗收。

B3 Planning已關閉：目前normalization入口完整scope proof為0 roots，149都須fallback，原因與最小producer→consumer欄位見planning-evidence B3表。這不是宣告實際149roots都不安全；metadata尚未實作，生產資格仍0。後續屬已定範圍的metadata傳遞與驗收，不新增一般framework。

詳細證據及限制見planning-evidence與planning-consistency-review。B1/B2已接受、無需重查；本輪Phase 5只細化下面的實作計畫，不Apply或archive。只有發現與核准證據直接矛盾、新產品政策、人工權限風險或實際payload不足才停止要求決策；一般implementation容器／caller接合不重新當產品Blocking。

## 實作拆分（建議，不建立新change）

| 順序 | 建議Change ID | 最小交付與review界線 |
|---|---|---|
| 1 | `prepare-corner-brace-normalization-scope-proof` | Stage A：Importer／Workflow→group的scope metadata與guard；所有正式辨識仍legacy，驗raw輸入與既有輸出不變 |
| 2 | `build-corner-brace-canonical-finite-support-core` | Stage B–D：operation-local exact support／provenance、D2/D3與terminal/ownership輸入；先pure tests，不啟用正式route |
| 3 | `integrate-corner-brace-visible-support-review-compatibility` | Stage E–F：B1既有consumers、diagnostic producer、再作最小正式接線；完整correctness後才controls／performance |

拆3份是為讓scope可先驗、geometry core不提前改人工state、最後一次接合相容與diagnostics；每份內仍逐Stage review／停止。沒有新UI／public flag／schema／persistent cache，亦不跨root。Protected、unknown或不能唯一partition的root完整legacy；scope proof不足不是部分normalization的理由。六Stage的8項實作契約集中design P5，tasks列每步verification，不在各文件重複完整方案。所有tests、recognize及performance都只規劃，本輪不執行。
