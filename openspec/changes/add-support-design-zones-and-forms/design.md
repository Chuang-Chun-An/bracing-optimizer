# 支撐設計分區與型式雙入口實作設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「v1／legacy 分流」、D2「共用雙入口」、D3／D9「獨立交易與一次性交接」。寬度細節可先跳過。
- **P1 實作前閱讀**：模型／引用讀 D1／D3，成果讀 D4～D5，Solver／交易讀 D6，保存讀 D7／D9；各組對照 [tasks.md](tasks.md)。
- **P2 需要時再讀**：風險、相容邊界與既有程式定位；可先跳過 Waler、DXF 辨識及舊專案轉換細節。

## 方案摘要

沿用 `Strut.Zoning`，不新增 Jack 協調分區。使用者決定 A 採 Review／Main 雙入口與同一兩頁元件：Review adapter 只提交 DXFReviewWorkflow，Main adapter 只經 support_design_editing 提交已採用 Project。共用純驗證與畫面，不共用 mutable draft 或自動互相同步。只有有效 v1 Project 啟用新欄位與成果保留政策；缺區塊保留 legacy。所有新專案含手動建立皆有空 v1，可由 Main 建設定；材料寬差 `> 1 mm` 仍只是非阻擋提醒。

```text
Review [elevation] [settings] -- Review adapter --+
                                                v
                                    shared two-tab component
                                                ^
Main [settings] [single support] -- Project adapter

Review commit --> ReviewWorkflow --> Pause / Resume
                        |
               one-time complete import + exact mapping
                        v
Project commit --> support_design_editing --> ProjectDataModel / results

No automatic synchronization between Review and Project settings.
Missing settings block --> legacy editors / original result policy.
```

「投影」是供既有 row／Solver 使用的衍生值，不是可獨立編輯的材料來源；「保留來源集合」是原同一成果容器拆分歸屬後仍可追溯的方案身分，不是人工／自動來源標記。

## 決策對照

| Decision | 對應規格 Requirement | 任務組 |
|---|---|---|
| D1 設定 ownership、模式與識別 | 設定：「分區與型式必須有明確關係」「專案模式必須以設定區塊明確分流」 | 1、7 |
| D2 共用雙入口與同頁雙清單 | 設定：「支撐歸屬必須在同頁左右清單編輯」及 Main 三個情境 | 5 |
| D3 引用與統一入口 | 設定：「主畫面與其他輸入入口必須使用相同材料來源」「設定引用與刪除必須保持一致」 | 2、5 |
| D4 換料保留排列 | 設定：「材料變更必須同步既有成果」；impact 修改條款 | 3 |
| D5 改派、改名及雙路保留 | lifecycle：「設計分區變更必須保留每個方案的身分與布局」；保存 shared 條款 | 4 |
| D6 交易／準備／背景計算 | 設定：「設定必須以完整草稿一次套用」；validation 新增條款 | 2、6 |
| D7 保存與舊檔邊界 | 保存：「設計設定必須完整往返且不得推測舊分組」 | 1、7 |
| D8 寬度分離與 1 mm 提醒 | 設定：「辨識寬度與設計寬度必須分開呈現」；validation 寬差非阻擋情境 | 5、6 |
| D9 Review 資格、來源與交接 | 設定：「只有正式且無阻擋錯誤的支撐能加入分區」「Review 設定必須隨正式匯入交接」「首次匯入必須依附加或取代交接清冊」；保存 Review 往返 | 1、2、5、7 |

## 現況與證據

動機見 [proposal.md](proposal.md)。已讀 README、DOMAIN §4.5／4.8、SOLVER §2～4、ARCHITECTURE 的 Application／state ownership、WORKFLOW 的成果與單支計算流程。

- `main.py` 的支撐基本資訊直接編輯 `material_spec`、`Zoning`，Jack 另走設定視窗；情境工具列已有單支／分區配置。
- `project_data.py` 擁有五種既有 input tables；`to_case_data` 依 table contract 產生，選用高程／工程來源則由 `project_service.py` 放 top-level metadata。
- `SupportInputBuilder._build_zone` 按 Zoning 篩選；`_build_configs` 以材料查 `InventoryLookup.purchasable_lengths`。空白材料可合併使用支撐料長，皆無時退回既有預設；非空無料長不作同樣 fallback。
- `support.build_support_candidate_cache_key` 依實際料長及幾何／Jack 設定，而非單靠材料字串；`OptimizeSupportZone` 沿 clone 路徑更新命中候選的目前 material_spec。不得為本功能任意改 key。
- `engineering_input_editing.py` 現在把材料列入布局相依，`engineering_result_changes.py` 可能清方案；移區會轉移布局，但會選第一個目標容器並拒絕同支衝突。本次必須明確處理多來源，不照搬其第一筆策略。
- `support.validate_support_layout` 已有 `invalid_steel_length`，且雙 Jack 間「可購買 Steel」也依有效料長判斷；不能只改規格名稱或只更新一個問題。
- `validate_support_result_contract` 目前要求單一結果包含完整 shared lanes；`validate_lifecycles` 要求歸屬與 rows 相符。暫時跨區且保留布局需要 D5 的明確保存例外。
- `MaterialSpecEditing._references` 尚未計算型式；需擴充實際引用而非在 UI 假裝已使用。
- `DXFImportDialog._build_high_impact_settings` 已依序提供圖層／座標／雙路／高程；左側資訊已有 source_width，材料 helper 會以 HxB 的 B 推測材料，與右側設計採用值需要分開。
- `review_confirmation.py` 已有正式來源及 error／critical 資格判斷，可沿用可確認資格但不要求已人工確認；`DXFReviewWorkflow` 擁有 result、ReviewItems、revision 與 resume state，Dialog 不能另外保存正式設定。
- `ProjectService.stage_dxf_review_apply` 已沿同次 `to_project_rows_with_mapping` 交接高程／限制來源，設計分區也要走同次 mapping，不另猜來源。現行首次匯入可附加或取代既有人工／CAD 構件；完成後不開放第二次 DXF 匯入，本功能不擴大該入口。
- 相關測試已有 candidate cache／clone、工程修改、材料引用、single-support adoption、persistence 與 boundary 保護；本次新增行為測試並保留未改政策的 assertions。

## 目標與非目標

目標是集中設定及批次交易，且讓 Solver 使用的材料、保存成果、統計及合法性一致。沿用現有 Application／Domain／Algorithms／Infrastructure 分層，不引入外部套件或通用 workflow／cache 框架。非目標及搜尋不變事項以 proposal 為準；不因新 Dialog 重構 Main 全部工程編輯。

## Decisions

### D1：分階段擁有設定清冊，row 材料是受控投影

在 Application 增加小型 `support_design_settings.py` 純資料／驗證／解析模組；已採用到 Project 的正式設定由 `ProjectDataModel` 持有 `support_design_settings`。Live Review 的清冊與來源指派由 DXFReviewWorkflow 擁有；兩者分屬不同階段，不在 Review 子視窗確定時同步改 Project。共用的不可變設定值／純驗證可放 Domain，DXF Workflow 不依賴 Main 或 Application mutating service。新專案有空清冊，既有無此區塊的載入物件保留缺省狀態，不從舊 rows 建資料。

模式只看正式 Project 是否提供通過驗證的 support_design_settings v1，不用清冊是否非空、是否有 DXF、成果或 UI 狀態判斷。空 forms／zones 的 v1 仍是新模式；缺少區塊才是 legacy；存在但為 null、版本未知或結構非法必須拒絕，不可退回 legacy。

| 模式 | Main 管理入口與欄位 | 材料修改成果政策 |
|---|---|---|
| 有效 v1（含空清冊） | 顯示 Main 新入口、Zoning 下拉、型式／材料唯讀 | 新設定交易同步材料並保留排列 |
| 缺區塊 legacy | **隱藏 Main「設計分區與型式」入口**；Zoning 自由輸入、material_spec 逐支可編輯 | 原 planner 的材料變更清除及確認／cache 政策 |

本次選擇 legacy 隱藏 Main 入口，不採顯示後提示導入。legacy 的 Review 保留高程旁新入口位置但停用，提示「此專案使用舊版設定模式；請建立新專案使用設計分區與型式」；原 Review／匯入不受阻擋，也不提供 legacy→v1 轉換。所有新專案建立命令（含無 DXF 手動專案）明確建立空 v1；載入 constructor 不把缺區塊補成空 v1。只有 v1 使用後述 resolver、唯讀及材料保留例外；legacy 保留舊 rows／builders，不要求新型式。

設定資料 v1 採以下形狀；欄位識別屬實作選擇，行為依 spec：

```json
{
  "format_version": 1,
  "forms": [{"id": "T01", "name": "型式一", "material_spec": ""}],
  "zones": [{"id": "Z01", "name": "A區", "form_id": "T01"}]
}
```

`id` 是專案內穩定、不可由名稱重建的字串；以不碰撞的 T／Z 編號產生，改名不變。分區名稱去頭尾空白、以既有 casefold 慣例比較唯一性；型式名稱去頭尾空白但不限制重名。名稱不得空白。`form_id: null` 明確表示尚未選型式，未知非空 id 是引用錯誤。

完成匯入後沿用 row `Zoning` 唯一保存 Project 支撐歸屬，清冊不另存 member_ids；Review 尚無正式 Project row，以 D9 的 source-bound assignment 保存當次歸屬，完成後它只是該次 Review 歷史，不能反向覆蓋目前 Main rows。Zoning 對應清冊唯一名稱；純分區改名時由穩定 zone id 找到舊名並同步 rows／成果引用。型式不另複製到各支撐 row；Main 顯示由 resolver 即時計算。

v1 的 material_spec row 保留既有 row contract，但只能由 resolver 在正式 mutation 準備時投影。v1 Main、builders、Save 使用同一檢查；帶新設定的 persisted row 若不符應拒絕，不在 hydration 靜默覆寫。未分區或未選型式投影空字串；型式材料空白也是空字串，但準備資格不同。legacy 不套投影一致性或唯讀規則，保留原逐支值及原驗證。

替代方案：逐支另外保存型式與材料會形成三份 truth；把型式塞進 Zoning 名稱無法正確改名及重用；全改成新 SolverConfig 則擴大無關 contract。均不採用。

### D2：兩頁共用草稿，分區頁直接顯示雙清單

採用一個中立 Presentation 元件，例如 `bracing_optimizer/presentation/dialogs/support_design_settings_dialog.py`，不建兩份 GUI。Review 高程右側與 v1 Main 工程配置支撐工具列「單支支撐配置」左側都開啟此元件。共用元件只接不可變清冊／候選列／寬度 context 與 callback，不 import DXF importer、改 Workflow 或直接寫 Project。兩個 adapter 提供各自資料、資格及提交方式，每次開啟有獨立兩頁草稿。

| 入口 | 資料／加入資格 | 守衛與提交 |
|---|---|---|
| Review 高程旁 | Live Review；recognized 且無阻擋錯誤的唯一 Strut，依 source key | Review 草稿／待排除守衛，revision／fingerprint 重驗後 Workflow command |
| Main 單支配置左側 | 已採用 v1 Project；所有正式 Strut，依目前 StrutID，不套 DXF 資格 | 整筆草稿三選守衛，經 support_design_editing 的 Project 交易及成果確認 |

Main 三選為「套用後繼續／放棄修改後繼續／留在編輯」；取消、套用失敗或留在編輯即不開新視窗。Main 可在匯入後新增分區、改派、換材料，也服務完全無 DXF 的新專案。legacy Main 隱藏入口，不藉共用元件導入 v1。

分區頁上方為分區選單、新增／刪除、名稱、型式與唯讀材料，下方是左右 Treeview 及 `>`／`<`。Review 左側依 D9 過濾資格；Main 左側列所有不屬目前區的正式 Strut（含別區／未分區、手動／CAD 來源），不要求先通過完整工程驗證才能編輯歸屬。Review 失效既有指派在右側可看原因及移出。搜尋只改可見列，多選使用 adapter 穩定 key：Review 用 source key、Main 用正式 StrutID，不依 row index。

```text
DXF Review: [圖層] [座標] [雙路支撐] [高程] [設計分區與型式]
Main v1:   [設計分區與型式] [單支支撐配置] [分區支撐配置]

+--------------------------------------------------------------+
| [設計分區] [支撐型式]                                       |
| 分區 [A區 v] [新增分區] [刪除分區]                          |
| 名稱 [A區]  型式 [T01 / 型式一 / 規格甲 v]                 |
| 材料：規格甲（唯讀）  搜尋 [                    ]          |
| 未加入本區                         已加入本區                |
| +------------------+             +----------------------+    |
| | ID / 目前分區    |    [ > ]    | ID / 雙路群組        |    |
| | S3 / B區         |    [ < ]    | S1 / G1             |    |
| | S4 /             |             | S2 / G1             |    |
| +------------------+             +----------------------+    |
|                                          [確定] [取消]      |
+--------------------------------------------------------------+
```

型式頁列固定 id、名稱、材料與引用分區，可新增／刪除／修改；材料選項沿支撐用途，保留空值。選單標籤含 id，因此同名同規格也能區別。兩頁修改、搜尋與切換均不 commit；無額外支撐選擇 Dialog、未指派專區／數量或自動帶走雙路 partner。

### D3：引用與所有寫入入口採同一服務

新增 support_design_editing.py 協調已採用 v1 Project 的清冊新增／改名、membership、材料重指定及 prepared outcome。Main 管理入口與單筆分區下拉共同使用此 Project 服務，含 D4 材料同步、D5 改派、D6 成果確認及 snapshot／cache 政策；不能從 Main 呼叫 Review command 代替提交。Review adapter 使用純 design_zones helper 與 DXFReviewWorkflow command，不呼叫 Project mutation service。兩邊共用純驗證，但不共用 mutable state 或寫入 callback。

Main 成功只刷新 Project 表格、成果及材料，不寫 active／paused／completed Review；Review 確定只更新 Review，不跑 Project effects。D9 完成匯入是一次性交接，不是持續同步。legacy 欄位仍走原 engineering editing；planner 只有有效 v1 才啟用材料保留例外。

有效 v1 的手動／CAD 新支撐在 Current Project adoption 邊界使用未分區、空材料；legacy 保留原逐支欄位輸入。v1 DXF 正式 adoption 改用 D9 明確來源指派：已指定者帶入設定，未指派者才留白；不能在附加時重設既有支撐 Zoning，不能以原寬度推測規格取代分區材料。不修改 DXF 辨識出的原始材料 metadata；v1 Review 工程資料以 overlay 顯示採用材料。既有幾何更新保留明確分區，其他幾何 effects 仍走既有服務。首次 append／replace 的新清冊政策見 D9，原構件／成果處理不變，不新增第二次匯入入口、不自動比對舊 rows；legacy 匯入不建立或交接新清冊。

`MaterialSpecEditing.ReferenceSummary` 擴充 forms 引用；定義改名同步同用途的 inventory／forms／rows／保存成果，使用現有 rename request baseline 及確認語意，禁止引用中刪除／改用途。清冊只選材料，不定義新的材料或庫存真相。純材料定義改名若只改身分名稱、可用料長及布局事實相同，不視為甲改乙的材料重指定。

### D4：換料同步全部成果，只更新材料相依檢核

本節僅適用有效 v1 Project 的已接受設定交易；缺區塊 legacy 沿原材料變更清除政策。以修改前後 resolver 結果比對每支有效材料及可用料長。對 ProjectResultModel 的所有 Support plans 逐筆處理，不以 visible／selected／origin 過濾。先 clone 成果，換 material_spec，保留 pieces／joints／gap／jack_placements／來源／可見性／時間。

以新材料及既有局部上下文呼叫現有 `support.validate_support_layout` 的 deterministic validation，不執行 `evaluate_single_support` 的評分或任何候選生成；更新材料相依 issues，包括 `invalid_steel_length` 及依可購買 Steel 判定的雙 Jack separation。用 typed issue code／facts 區分新材料問題，不能靠文字刪 reason；合併其他原有 still-applicable issues，不把未知／舊問題洗成合法。若來源不完整不能安全重建，保留原布局並將材料檢核標為未完成，不能猜測合法。

材料有效料長沿 `InventoryLookup`；空白保留原 fallback；非空且無料長保留空集合，不能退回其他規格。局部 config 建立不應借用全案自動 gate，避免另一區準備未完成或跨區 shared 阻止這筆設定同步；既有資料本身不可解析時仍整筆拒絕。

改新材料後相依搜尋結論失效；材料 issues 改變則更新單支 verdict 並撤銷相關整區工程結論。原 score／breakdown 只作歷史值，不套入舊的「已穩定／目前最佳」標籤。材料摘要重用 collect_visible_material_usage，以更新後 plan labels 彙整；其他隱藏方案雖不計入可見用量，仍更新規格。

本例外限材料／分區／型式設定；同次其他長度／柱位／端型／shared 成員變更仍按既有相依 policy 清除相應布局。Waler 的材料與 RC transition 行為不變。拒絕「一律清除」「只換顯示文字」「自動換料長」「為新規格重搜」四種替代方案。

### D5：分區改派保留來源，暫時雙路跨區只回報

本節設定交易僅適用有效 v1；legacy 自由 Zoning 編輯沿原工程修改政策，不假造穩定 zone id。純分區改名由 zone id 識別，同步 row Zoning、正式結果 scope／keys 與已確認引用；先檢查碰撞再原子改寫。來源、可見性、布局及評估 applicability 維持；歷史 diagnostics 原文不替換。不得以任意全文搜尋推測未知引用。

membership 變動重用既有 lifecycle 的 current／retained／evaluated IDs，但不將來源方案塞進任意第一個目標容器。有多個來源時，按「原來源集合＋目標區」產生不碰撞的保留容器，不覆寫已有方案。移出到空分區沿既有 retained-unzoned 容器。兩邊整區工程／搜尋狀態按變動撤銷；不重新計算間距或新增布局。

為支援保留同一次原方案的雙路完整性，在拆分的結果 item 加選用 `retained_design_source: {format_version: 1, set_id: <opaque stable id>}`。每個原結果在第一次拆分時建立不同 set_id，後續改派沿用；同一 set 下每支布局唯一，跨 item 收集完整 shared lanes，嚴格驗證 current input group、共用 pieces／local centers、piles／Jack facts，不准不同原候選或重複 lane 拼組。每個 item 的 lifecycle 仍只描述其目前區內成員。這是窄範圍的成果結構擴充，不是放寬雙路求解合法性；無 metadata 的舊結果維持單 item 完整 shared 驗證。

Main 提示同時列兩支與現況分區。允許只改其中一支的設定交易，驗證／計算 gate 拒絕跨區，不讓設定編輯服務先自動修正或清掉半組。若配對來源不明、結構已不完整則拒絕整筆 staging。修回同區保持原來源集合，可保留多個獨立容器，不任選候選或重算。完整保存例外見 schema delta。

### D6：獨立提交 adapter 與既有交易／snapshot 政策

Review adapter 先檢查名稱、引用、source-bound membership 及辨識資格，以 Workflow revision／fingerprint 防過時提交；確定只更新 Review，不動 Project／成果／cache／時間。Main adapter 在整筆草稿三選守衛後，驗證 v1 Project baseline 與正式 StrutIDs，透過 support_design_editing 準備清冊／材料同步／改派 effects、摘要及所有可失敗檢查；沿原可取消成果確認、snapshot／cache policy 及 adoption 邊界一次提交 settings／rows／results／persisted projection／dirty，再刷新 Main。Main 確認取消／失敗／no-op 不改 Project 或 Review，Review 確定不提前套用 Project effects。完成匯入仍是 D9 的獨立明確交接，UI 失敗沿既有 projection guard。

| v1 Project 最終變更 | 布局 | 工程／搜尋適用性 | runtime |
|---|---|---|---|
| 無差異／取消／staging 失敗 | 全保留 | 全保留 | 不清 cache／不取消 |
| 純分區／型式改名 | 全保留並同步引用 | 保留 | 沿既有模態，不取消／不清 cache |
| 區未選型式／支撐未分區 | 保留 | 準備未完成；變動範圍整區失效 | 有 committed effects 才沿既有全取消／清兩類 cache |
| 分區改派 | 保留每個來源並改歸屬 | 原、新相關整區失效 | 同上 |
| 有效材料重指定 | 全部 plan 同步新材料 | 材料問題更新、搜尋失效；不偽造新評分 | 同上 |
| 另含幾何／Jack／共同布局工程變更 | 依原 policy | 依原 policy | 依原 policy |

僅 v1 沿 project_checks／ProjectSolverReadiness 增加型式缺失準備原因；legacy 不增加型式準備 gate、不要求分區名稱在新清冊中存在。單支／分區 scope、空白材料 fallback、無料長、雙路錯誤及高程政策保持。Main 的「所有正式 Strut 可加入」是編輯資格，不表示資料必定可計算；運算前仍執行原工程 gate。

Review 及 Main 設定模態期間不開放 Solver 並行編輯；Review 原確認 gate 維持，不把可加入誤當已人工確認，也不把此 gate 套到 Main。兩入口的寬度 comparison 只讀，不使成果／snapshot 失效。正式 Project 的實際 effects 才沿既有全 snapshot／合作取消／兩類 cache policy；legacy 材料編輯仍按原 planner 決定 effects，不因本功能改為保留。新求解 cache key／clone 政策不變。

`allow-initial-single-support-calculation` 屬獨立 change，實作前核對其實際合併狀態。本次不改是否需既有容器，僅在當時存在的單支入口共用 resolver／preflight；任一合併順序都需驗證，不修改另一 change artifacts。

### D7：新設定獨立選用區塊，舊檔導入另案

Project schema 維持 4，五種 input tables 與 Strut row shape 不變。ProjectService 以 top-level 選用 support_design_settings 保存模式，經 model／load／Save／Save As／clone 明確傳遞。所有新專案（包括手動 New、尚無 DXF 或零構件）建立並保存空 v1；不能因清冊空白省略區塊而在重開後變 legacy。載入提供區塊時驗證格式、版本、識別／引用及 rows 投影一致性，不以 fallback legacy 接受 null／未知版本／毀損 v1。

Review resume state 另保存當次清冊與 D9 的來源 assignment，遵循現有 Review 外層版本與來源恢復政策。它不是 top-level 已採用設定的副本真相：暫停只保存 Review，完成匯入才同次交接。寬度衍生值與 warning 不另存新權威欄位；恢復時由可靠來源及材料重建。

未選型式、空白材料、未分區以及 typed 暫時跨區工程問題皆可保存；未知 id、錯誤 projection／piles／shared 來源是結構失敗，不可假裝工程 invalid 放行。新材料 issues 使用既有完整 issue schema，loader 原樣恢復 saved verdict／分數，不重驗料長。`retained_design_source` 以自己 v1 驗證，未知格式拒絕；它不更動既有 lifecycle v1 的欄位語意。

缺區塊 legacy 的 load／clone／一般編輯／Save／Save As 保持區塊缺省，不補成空 v1，不投影覆寫逐支材料。Main 隱藏新管理入口，保留自由 Zoning、逐支 material_spec 與原材料修改清除 policy；builders 也不啟用型式 gate。這些保留行為屬本次驗收，完整 legacy→v1 導入仍另案，不藉一般保存或 Review 交接自動升級。不得修改 seeded projects、主規格、其他 change 或實際測試檔來替代本次 artifacts 修訂；後續實作測試任務分別使用明確 v1 與缺區塊案例。

legacy 首次匯入或恢復舊 paused Review，均由原模式繼續；Review adapter 接受明確的 Project 模式，不依 Review 清冊或是否有來源推斷升級。新管理入口依 D1 停用，不初始化／保存新 Review 清冊、不把原辨識材料改套 v1 resolver；完成附加／取代沿原 row 轉換、材料與成果政策，Project 區塊繼續缺省。若提供與 legacy 模式矛盾的非缺省新 Review 設定區塊，應在採用前拒絕並指出模式不一致，不靜默丟設定或藉此升級。此處只保護原流程，不實作資料導入或遷移。

### D8：分離辨識寬度與設計寬度，警告不回饋幾何

DXF 資訊面板原 source_width 改標籤為「程式辨識寬度（mm）」，保留來源量測。Review 工程面板由自身設定 overlay 顯示分區／型式／材料／唯讀設計寬度；Main 共用元件則讀已採用 Project。Main adapter 只有在既有 DXF provenance 與目前 Strut 有明確對應、可讀可靠來源寬度時才提供 optional source width；沒有 DXF、手動／CAD 來源或無可靠對應均為 None、顯示無法比較，不從設計值反推來源或重開 Review。Main 材料修改不能更新歷史 Review 寬度／材料。legacy 逐支材料編輯不因此改唯讀。

既有 `dxf_import/material_recognition.py:section_plan_width_mm` 解析 HxB 的第二個尺寸。將這個純解析抽到可由 Domain／DXF 共用的小 helper，DXF 保留原函式入口委派以維持既有測試與引用；不讓 Application 依賴 DXF importer。工程寬度由材料解析而來，不另設逐支數字欄位，無法解析就回 None。

比較 helper 回傳 immutable projection：source_width、design_width、absolute_difference、status（match／mismatch／not_comparable）。使用具名 `SUPPORT_DESIGN_WIDTH_WARNING_TOLERANCE_MM = 1.0`，以未四捨五入值比較 `difference > 1.0`；等於 1.0 不警告。此具名門檻數值與現有材料辨識容差相同，但責任獨立，不能改 GeometryTolerances 或套用 1 mm 排序規則。顯示可沿既有三位小數，有限正數才可比較；空材料、未知來源或非 H 斷面等解析失敗顯示「—／無法比較」。

黃色 warning 在兩入口均只顯示可靠的兩值與差值，不新增 blocking record、不中斷 Review 確認／匯入或 Main 設定／計算、不改 ProjectResultModel verdict／score／時間。沒有 DXF 寬度時明確顯示無法比較；材料料長仍由 v1 D4 或 legacy 原 policy 處理。拒絕覆寫來源、精確相等比較、顯示取整比較、缺值補 0 及把 warning 升為辨識錯誤。

### D9：Review 加入資格、來源綁定與完成交接

本節新清冊／辨識／source eligibility 僅適用 v1 模式的 Review adapter；legacy 沿 D7 原流程，不開啟新設定。Main adapter 不呼叫這些辨識資格 predicate，候選為目前 Project 全部正式 Strut，含手動、CAD 及沒有 DXF／確認資訊者。兩入口使用同一純設定驗證但不同 membership key 與資格提供者。

加入資格從當前 authoritative ReviewItems／result 唯讀建立，沿用 `review_confirmation_identity`／可確認資格的概念，但不查已人工確認 flag：role=strut、status=recognized、唯一來源對應正式 member，該支撐原辨識／連接問題不含 error／critical。其他構件／全圖錯誤不影響；一般 warning、寬差／缺寬度、未選型式及本功能分區問題不反向取消辨識資格。重新辨識、修復、來源排除／復原後由 Workflow 同一處重建資格，Dialog 不另判。

Review 指派使用目前既有 canonical source identity／明確 member slot，與 source fingerprint 及 revision 一起驗證；顯示 S1 等 ID 不作 durable key。無唯一來源身分時不允許新增指派。已指派來源失去資格後保留「待處理」record 與原 zone id，在右清單顯示原因並可移出，不能靜默轉給新 ID；唯一來源恢復且重新合格後可恢復指派。構件分裂／合併或來源改變而無安全 mapping 時保持待處理，不用幾何／寬度推測。未曾指派者不因缺分區新增完成匯入 gate；已有待處理指派則須移出或修正才能安全交接。

DXFReviewWorkflow 擁有當次清冊／source assignment，snapshot 只提供 immutable 投影；子視窗 command stage 完整草稿後一次更新 revision。序列化將確定的設定寫入選用 Review 設定區塊（自有 format_version=1），包含清冊及 source→zone assignment／待處理狀態；不存 UI 選取、搜尋字串、未確定草稿或第二份 warning truth。相同／相容來源恢復沿現有 fingerprint 與 replay 邊界重驗 assignment，不新建一套相容流程，也不假造人工確認。

完成匯入由 DXF port 在 `to_project_rows_with_mapping` 同次轉換提供已驗證的 source→正式 ID／分區資料及設定 DTO，ProjectService 只消費明確 mapping，原子採用 rows、清冊與材料投影。不能讓 `Strut.to_project_row()` 的空 Zoning 預設沖掉明確指派，也不能讓 Review 顯示 ID 被重編後套錯支撐；不另猜 member mapping。Project 的已採用 rows 成為目前正式歸屬，completed Review 的指派是歷史，之後 Main 改派不回灌它。取消整次匯入、mapping 失效或 staging 失敗保留原 Project，沿原 replace／其他既有模式結果政策，不新增第二次匯入。

#### 首次附加／取代的清冊交易

Main 可在首次 DXF 匯入前建立 v1 分區／型式及人工／CAD 支撐，因此首次匯入必須同時考慮 Project 與 Review 兩份獨立清冊；兩者 ID 相同不表示同一設計身分。

| 首次匯入方式 | Project 清冊與歸屬 | Review 設定交接 |
|---|---|---|
| append／附加 | 保留既有 forms／zones 的 ID、名稱、引用及既有支撐歸屬／材料 | 加入完整 Review 清冊及新構件；衝突處理如下 |
| replace／取代 | 既有工程構件及整份設計清冊由 Review 取代，含未使用的舊分區／型式 | 採用完整 Review 清冊、來源指派與材料投影，不與舊清冊合併 |

附加時先按 D1 的 trim／casefold 規則檢查兩份清冊的分區名稱。任何重名（含大小寫或頭尾空白差異）都整筆停止交接，訊息列出兩邊分區，讓使用者回原 Review 設定改名後重試；不自動合併、改名或改派，即使兩區材料相同。型式同名依原規則可並存，不依名稱或相同材料合併。

無名稱衝突才準備明確 Review form id→Project form id 與 zone id→Project zone id 對照。未占用 ID 可保留；撞號者配置同類別新 ID，先保留全部既有及本批未撞號 ID，避免新配置又占用本批其他身分。Project 既有 ID 不變；Review 每個身分均保持獨立，材料同名同值也不免除此映射。原子 staging 同步改寫新清冊的 form_id、來源 assignment 的 zone_id 及正式 rows 的歸屬／材料；不改原 Review 清冊、來源 key 或歷史指派，也不將清冊 ID 當 Strut ID。取代沒有清冊合併，因此可保留合法 Review ID；舊同字串 ID 不作跨次身分延續。

兩模式都維持 Project 材料規格定義／庫存及既有匯入成果政策，不把 D4 的設定換料保留例外套到整批匯入。提交前重驗目前 Project baseline、Review revision／來源與所有 mapping，並完成最終引用／名稱／row 投影檢查；再一次採用完整 Project state。取消、重名、對應失效或 staging 失敗不部分採用、不耗用正式 ID、不改原 Project 清冊／rows／成果；保留當次 Review 供修改／暫停／重試。若重試期間 Project 已改動，必須重新準備 mapping。完成後 Save／Open 保存正式 Project 清冊及原 Review 各自的 ID，不重新合併或同步。

## Architecture Alignment

沿用既有依賴方向。共用兩頁元件置於中立 Presentation，由 Review／Main adapters 提供資料與 callback；它不依賴 DXF importer 或兩個狀態 owner。ReviewWorkflow 與 ProjectDataModel 分別擁有自己的正式 state，純資料／驗證／寬度 helper 可共用；Project 交易仍由 support_design_editing 協調，legacy 原編輯路徑保留。DXF→Project 僅於完成匯入一次性透過 DTO／mapping 交接，不建立 Main→Review 回寫；Domain 不依賴 GUI，Application 不反向讀 importer。

Single source of truth 分階段為：Review 的清冊／來源指派在 Workflow；已採用的歸屬在 row Zoning、分區→型式→材料在 Project 清冊；來源辨識寬度在原 DXF geometry，工程寬度及黃色 warning 是衍生投影；正式成果與材料 issues 在 ProjectResultModel。不在 GUI 保存第二份正式值，歷史 Review 不與目前 Project 雙向同步。

## 風險與取捨

- [換料只更新標籤] → D4 同步全部方案，重用材料檢核，測試 3000→不可用及雙 Jack separation。
- [多個來源被混合／覆寫] → D5 每來源保留集合與不碰撞容器，測隱藏人工及雙路跨區後修回。
- [新功能誤加必填／高程門檻] → D6 將未選型式、空材料及無料長分開，沿既有 numeric 邊界。
- [保存帶入另一份 truth] → D7 只驗一致、不在 loader 補建；舊專案另案。
- [任務擴大改搜尋] → baseline 比較同一解析後 SupportConfig 的候選／分數及 cache 命中，不調參。
- [加入資格依賴已分區或人工確認而形成循環] → D9 只看正式辨識及本構件阻擋問題，測未人工確認／別處有錯／黃色寬差仍可加入。
- [Review 暫存提前污染 Project，或 ID 重編後誤指派] → D9 分階段 ownership、來源 key 與同次 mapping，測暫停恢復、重編號、來源失效及取消完成匯入。
- [寬度選用反過來改變圖面事實] → D8 source-width 不覆寫、typed comparison 狀態與精確 1 mm 邊界，與料長工程判定分開。
- [共用元件誤用另一入口的 owner／資格] → D2／D3 adapter 明確分流，測 Main 全部正式 Strut 可加入、兩邊提交互不改值。
- [空 v1 被當 legacy，或 legacy 被靜默升級] → D1／D7 以區塊存在與有效版本判斷，測空 v1 保留、缺區塊往返及 legacy 材料原清除行為。
- [首次附加覆蓋人工設定或撞號套錯型式] → D9 保留 Project 原清冊、分區重名停止交接、清冊與構件各自明確 mapping；測 T01 材料不同、同名型式、多個 ID 撞號、失敗重試及取代後無舊引用。

## 導入與回復

先做模型與格式，再接交易／成果、UI，最後做整合驗證；不直接更新主 specs 或長期文件來假設功能已成立。實作驗證後再依 tasks 更新文件及同步規格。每次設定套用本身支援取消及 staging rollback；已正式套用後的 UI 失敗沿 projection guard，不用部分回滾造成新舊混合。部署版本回退及舊程式對新區塊的支援不在本次保證範圍，不宣稱舊版本能安全改寫新資料。

## 待辦決策

無未決產品行為。Treeview 欄寬、搜尋 debounce 與內部 ID 產生小工具可在實作時調整，只要保持上述可觀察契約與穩定身分。
