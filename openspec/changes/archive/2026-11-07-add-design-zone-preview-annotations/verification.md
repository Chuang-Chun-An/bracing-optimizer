# 分區預覽標註實作驗證

## 閱讀導航

- **P0 現在必讀**：本頁「結論與範圍」「驗證結果」；可先跳過逐情境對照與截圖清單。
- **P1 實作前閱讀／維護時閱讀**：[proposal.md](proposal.md) 的範圍、[design.md](design.md) D1～D5，以及本頁「實作對照」。
- **P2 需要時再讀**：本頁「30 個情境對照」「目視驗收與限制」及完整測試 log；工程規則不在本次修改範圍。

## 結論與範圍

驗證日期：2026-11-07。使用 `openspec-verify-change` 檢查完整性、正確性及一致性。只實作 `add-design-zone-preview-annotations`。實作驗證當時尚未同步主 specs 或 archive；後續同步與封存結果見本頁「封存補記」。

上游 `unify-design-zones-forms-and-elevations` 已完成且封存於 `../2026-11-07-unify-design-zones-forms-and-elevations/`。實作前重跑其 resolver／typed assignment／輔助構件及 Main／Review 整合相關測試，31 項通過。本案直接消費 v2 contract，不實作上游設定或工程規則。

| 檢查面向 | 結果 |
| --- | --- |
| Completeness | **20／20 tasks 完成**；R1～R7、30 個情境均有實作／驗證證據；CLI state 為 `all_done` |
| Correctness | 兩入口使用各自正式 owner；分塊與 screen layout 分開；名稱／更新／可見性／非互動及圖片流程符合規格 |
| Coherence | 符合 D1～D6；依現有 scheduler、surface staging／active／dispose 與 export-only 路徑接入；沒有新 UI callback 系統 |

無 CRITICAL／WARNING／SUGGESTION 待辦。下列密集排版限制是原規格已接受的邊界，不是未完成需求。

## 驗證結果

環境：Windows、Python 3.12.6、Tk 8.6.13、Matplotlib 3.11.1；中文沿用 Main 的 Microsoft JhengHei 與 Canvas 原生字型度量。

| 執行 | 結果及證據 |
| --- | --- |
| 上游設定／resolver／來源映射前置檢查 | 31 tests，通過 |
| 最終整合回歸基線：`python -X utf8 tmp/run_zone_annotations_regression.py` | **290 tests，0 failures、0 errors、0 skips**；[log](../../../../tmp/zone-annotations-regression.log)、[summary](../../../../tmp/zone-annotations-regression.json) |
| 最後排版修正後：三個新增測試模組＋Main popout＋CAD interaction | **81 tests，全部通過**；涵蓋新增圖例避讓及單支方向保護 |
| 最後排版修正後的原生 Review／高程 GUI 補驗 | **11 tests，全部通過、0 skips**；[final native log](../../../../tmp/zone-annotations-final-native.log) |
| `openspec validate add-design-zone-preview-annotations --strict` | 通過 |

290 項回歸包含三個本案模組、既有 visibility／elevation filter／review layout／review design zones／Main popout／CAD interaction／support design settings、Application／Domain、DXF、Presentation boundary，以及原生 elevation／settings／v2 Preview GUI。這不是全 repository test suite。最後單支軸線與 fit 預留空間修正後，重跑最接近的 81 項及原生 GUI；沒有降低 assertion、刪測試或修改既有測試。

本機一般沙箱無法載入 Tcl，原生回歸在可正常建立 Tk 的執行環境補驗；290 項沒有以 GUI skip 代替通過。既有 popout failure-injection 測試會輸出 `Preview lifecycle failed` 診斷，對應測試結果均為通過。

最後 11 項補驗的 unittest 實際輸出為 11 個成功標記及 `OK`、沒有 skip。Windows PowerShell 將 unittest 的正常 stderr 經 `*>` 保存時，另外包成 `NativeCommandError`，因此該 shell wrapper 回傳 1；這是 log 轉送狀態，並非 unittest assertion 失敗。完整 log 保留原始診斷，沒有刪改成通過。

## 實作對照

| 規格／設計 | 實作入口及責任 |
| --- | --- |
| R1、R5／D1 | `bracing_optimizer/application/design_zone_annotation_projection.py`：中性 immutable facts；Project typed rows、輔助 registry 與有效 source binding；`dxf_import/design_zone_annotation_projection.py`：Review source identity 及唯一幾何對應，不按 display ID 猜設定 |
| R2～R4／D2 | `bracing_optimizer/presentation/design_zone_annotations.py`：純幾何 angular sweep、45° pairwise 規則、固定排序軸、正式別區中斷及成群後 axial mean；完整 facts 與 base visibility 分開 |
| R3／D3 | 共用 screen layout、實際 metrics、外側六 lane、固定候選順序、單支主軸保護、一次額外 fit；文字／DPI／zoom 不回改 world blocks |
| R4～R6／D4 | `dxf_import/preview.py` 的 `zone_annotations` scene layer；`dialog.py` 沿 scene／engineering／source style 更新；Canvas adapter 不註冊 component／candidate／source error 身分 |
| R5～R7／D5 | `zone_annotation_matplotlib.py` 的 native draw artist；`main.py` 共用 renderer 接入；`MainPreviewSurface.dispose()` 釋放引用，PNG／JPEG 走原 export-only surface |
| D6 | 三個新增 test modules、等價 owner fixture、原生 GUI／目視驗收；Architecture／Workflow 只補 Preview ownership 與更新流程 |

目視檢查發現直向長名稱遇到自動換位的 legend 時，僅替初始一側留空會發生重疊。最終兩階段 fit 先允許量測外側候選，再一次對稱預留兩側空間，讓最後 draw 有可用的替代位置。正常繪製仍使用 D3 的原候選排序；不增加迭代 fit、分群 heuristic 或 preserve-view 自動縮放。已有 `test_vertical_long_names_full_fit_reserves_free_space_away_from_legend` 驗證此案例。

## 30 個情境對照

以下簡稱：Core＝`tests/test_design_zone_annotations.py`；Review＝`tests/test_dxf_design_zone_annotations.py`；Main＝`tests/test_main_design_zone_annotations.py`。既有原生 GUI 回歸與上述 adapter 測試共同驗證接入行為。

| Spec 情境 | 實作／驗證證據 |
| --- | --- |
| R1 兩入口標目前區名 | Core `equivalent_owners_use_own_authority...`；Review／Main rename 測試；Canvas／Matplotlib 實際截圖 |
| R1 Review 與 Project 後續設定不同 | Core 兩 owner fixture 與獨立 rename assertion |
| R1 待設定與空區 | Core `form_and_elevation_readiness...`、`legacy_v1_empty_unassigned...` |
| R1 舊模式開預覽 | 兩 projector v2 type guard；Core legacy／v1；Main project replace 清除舊 artist |
| R2 A 區分布在 B 區兩側 | Core 等價 facts 明確驗證 A／A／B 共三 blocks；Review hidden B；Main labels assertion |
| R2 正常平行排列 | Core `parallel_members_and_arbitrarily_large_blank...` 的 0／5000／10000 mm |
| R2 同區大空隙不中斷 | 同測試 0／5000／60000／65000 mm，含長 Waler 加入／移除；gap 輸出目視 |
| R2 45°以內仍為同一方向群 | Core `direction_boundary_and_reversal` 的 0°／45° |
| R2 超過45°分開標註 | 同測試 0°／46° |
| R2 反向軸線不算不同方向 | 同測試 10°／170°、端點反轉 |
| R2 沒有支撐的分區 | Core `no_strut_fallback_combines_roles_by_geometry_only`；CornerBrace source binding 測試 |
| R2 同區其他角色不因距離另拆 | Core 長 Waler 及 fallback 角色混用；supplements 僅裁切補範圍，不建方向群 |
| R2 輸入順序及畫面參數不改分塊 | Core permutation／reversal；Review cache identity；Main Home／resize／DPI blocks identity |
| R2 member ID rename 不改方向分群 | Core 所有排列＋合法 typed key 改名後比較幾何 membership／代表軸；同位不以 ID 製造中斷 |
| R2 chain merge 仍禁止 | Core 0°／40°／80° 全排列，固定 {0°,40°}、{80°} |
| R3 橫向及直向配置 | Core horizontal／vertical／oblique；Canvas 640×480 與 Main native 150% 截圖 |
| R3 長中文名稱與密集相鄰區 | Core native-independent metrics／deterministic obstacle／dense cases；Main 長名圖例避讓回歸；兩原生 renderer 目視 |
| R3 單支及異常幾何 | Core 非有限幾何不貢獻、singleton、單支在不同 zoom 沿自身主軸；single 輸出目視 |
| R3 三個方向使用群代表方向 | Core `group_axis_is_unweighted_axial_mean...`：0°／20°／40°→20° |
| R3 跨180°的無向平均 | 同測試 170°／10°→0°／180°；非法值及 deterministic fallback 保護 |
| R4 隱藏唯一可見角色 | Core 全隱藏不畫；Review hidden B／focus 不恢復標註；沿 `_member_is_base_visible` |
| R4 高程篩選與關閉外框 | Review base-visible projector 不讀外框開關；工程圖層與 source style 更新會更新標註；原生 elevation GUI 的 filter／source／hit／snapshot matrix |
| R4 中間 B 區被隱藏 | Core 不同角色且 hidden 的 B 仍中斷；Review 明確驗證兩個 A、viewport 不 fit |
| R5 改名及改派成功 | Review／Main rename／reassign／geometry 更新移除舊圖元，保留 view 及正式快照 |
| R5 取消草稿及舊 callback | 原生 v2 editor cancel 的完整正式 state 比較；Review late render／hide／Pause／Resume；Main staging rollback／shutdown／disposed callback 回歸 |
| R5 分區來源失去對應 | Core stale handle、typed role ID collision、disabled／duplicate corner source；Review 替換同 display ID source 移除舊貢獻 |
| R6 點擊區名與範圍線 | Review scene identity 字典不含 annotation items；Main contains=False、selection targets 不增；既有 CAD gestures 回歸 |
| R6 重繪與保存資料一致 | projector／Review／Main 正式 state deepcopy 比較；native v2 Pause payload、dirty、cache／結果沿既有流程，新增欄位只在 scene／surface runtime |
| R7 切換 Main 預覽視窗 | Main `popout_stage_commit_return_and_disposal...`＋完整既有 popout 回歸；native popout 截圖 |
| R7 儲存完整配置圖片 | Main `export_only_surfaces_include_annotations...` 實際 PNG／JPEG、active viewport／selection／dirty 保持、資源釋放；輸出目視 |

## 目視驗收與限制

使用本案等價幾何 fixture：同一 A／B／A 正式歸屬，分別送 Canvas 與 Main；Main 以原生 `FigureCanvasTkAgg`、embedded／popout 顯示，輸出另用原共用 renderer。原生 Canvas 工作區為 640×480；Main 900×650，實際截圖包含 Windows 顯示縮放及視窗邊框。Tk scaling 以 100／72、150／72 設定，Matplotlib 分別以 100／150 DPI 量測；沒有變更使用者系統 DPI。

| 案例 | 目視證據 |
| --- | --- |
| Canvas 橫向 A／B／A，長中文名稱，100%／150% | [100%](../../../../tmp/zone-annotations-qa/canvas-100.png)、[150%](../../../../tmp/zone-annotations-qa/canvas-150.png) |
| Canvas 直向，640×480，150% | [最終畫面](../../../../tmp/zone-annotations-qa/canvas-vertical-150.png) |
| Main embedded 橫向 100%，直向 150% | [100%](../../../../tmp/zone-annotations-qa/embedded-100.png)、[最終直向 150%](../../../../tmp/zone-annotations-qa/embedded-vertical-150.png) |
| Main native popout | [獨立預覽](../../../../tmp/zone-annotations-qa/popout-150-1.png)；最後 fit 修正另由 Main popout／dispose 回歸覆蓋 |
| 實際 Y1A DXF＋v2 正式提交設定 | [Review 截圖](../../../../tmp/zone-annotations-qa/actual-y1a-review.png)；五個顯示區塊完整保留兩個正式區名，沒有新增 hit identity |
| PNG／JPEG，800×500／1200×750 | [A／B／A PNG](../../../../tmp/zone-annotations-qa/export-aba-100.png)、[45° JPEG](../../../../tmp/zone-annotations-qa/export-oblique-150.jpg)、[大空白 PNG](../../../../tmp/zone-annotations-qa/export-gap-100.png)、[單支 PNG](../../../../tmp/zone-annotations-qa/export-single-150.png) |

名稱完整、方向可讀；大空白不拆，A／B／A 分別顯示，單支沿自身方向。原生與輸出沒有以 screenshot 像素相同作為等價條件。實際 Y1A 的既有來源文字本身較密，標註外移不重排原 DXF 來源文字。任意密度不保證零碰撞；超長名稱可能超出最小畫布，保留全文並以固定最小遮擋候選呈現。preserve-view／pan／zoom 可裁切畫外標註，全圖才重新 fit。這些邊界與原 D3／風險段一致。

## 範圍檢查

與本輪開始前保存的六個既有檔案副本比對，變更僅為 Main／Review 接入、scene／surface ownership、Architecture／Workflow 說明；另有五個小型新模組、三個測試模組及共用 fixture。本工作區原已有其他 change 的修改，未回退或整理它們。無 Domain／Solver／辨識／切割／persistence schema 修改，DXF／Excel 輸出無新增內容。

## 封存補記

2026-11-07 依使用者要求封存。封存前重新確認四份 planning artifacts 均完成、20／20 tasks 完成；本輪未重新執行程式測試，沿用上方已記錄的實作驗證。

已建立主規格 `openspec/specs/design-zone-preview-annotations/spec.md`，轉為標準 `## Requirements`，保留閱讀導航並修正 design 閱讀連結。Purpose 及全部 7 條 requirement／30 個 scenario 與 delta 逐字比對一致。`openspec validate --specs --strict --json` 結果為 **70／70 通過、0 失敗**。

封存位置為 `openspec/changes/archive/2026-11-07-add-design-zone-preview-annotations/`；未變動產品程式、未執行 Git commit。開發歷程由專案 `tools.development_history` updater 另行記錄。
