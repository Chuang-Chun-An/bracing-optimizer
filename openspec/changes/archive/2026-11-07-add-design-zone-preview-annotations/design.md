# 分區標註的資料、分塊與排版設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「正式資料與相依」、D2「世界座標分塊」、D3「螢幕座標排版」。先理解名稱從哪裡來、為什麼分開及如何擺放，可先跳過各 renderer 的細節。
- **P1 實作前閱讀**：Review 讀 D4；Main 讀 D5；測試及交付讀 D6。對應 [標註規格](specs/design-zone-preview-annotations/spec.md) R1～R7 及 [tasks.md](tasks.md) 各組。
- **P2 需要時再讀**：「風險與取捨」「部署與相容性」及既有 `main-preview-popout` 失敗恢復條款。Solver／辨識演算法、上游 schema 遷移可先跳過。

## 方案摘要

只讀正式分區與幾何，轉成與 UI 無關的顯示輸入；在世界座標先拆出區塊，再以各畫布的文字度量及座標轉換安排外側標註。兩邊重用同一個純排版核心，各自建立 Canvas 圖元或 Matplotlib artist。

主要構件只指用來建立方向及排列的現有幾何，不是工程新身分。有正式 Strut 時以 Strut 建立主要方向群；沒有時合用正式 Waler／Brace／CornerBrace 幾何。分塊先讀完整正式 assignments 與 geometry，base visibility 之後才決定標註內容。

## 決策對照

| Decision | 行為／取捨 | Spec | Tasks |
| --- | --- | --- | --- |
| D1 | 直接投影上游正式歸屬，不另存區名與位置 | R1、R5、R6 | 1.1～1.3 |
| D2 | 無向方向差 45° 分群、空白不拆、別區介入中斷 | R2、R4 | 1.4～1.6 |
| D3 | 共用確定性排版，外側線＋置中名稱 | R3、R4 | 2.1～2.4 |
| D4 | Review 獨立非互動圖層與既有更新生命週期 | R1、R4～R6 | 3.1～3.3 |
| D5 | Main 共用 renderer、surface 與 export | R1、R5～R7 | 3.4～3.6 |
| D6 | 幾何案例、跨入口契約與視覺驗收 | R1～R7 | 4.1～4.4 |

## 現況與限制（Context）

動機見 [proposal.md](proposal.md)「Why」。本次讀取到的程式仍為既有支撐設定 v1：`DesignZone` 有 id／name／form_id，Review assignments 是來源到 zone id；上游統一設定 change 已規劃 v2 typed assignments，但 tasks 尚未實作完成。因此本案明確依賴上游完成，不在此補做其模型或開第二套 v1 adapter。

- Main `_commit_support_design_edit()` 已在成功提交後呼叫 `update_preview(preserve_view=True)`；`_render_preview_surface()` 會清除 axis、畫幾何／構件文字／成果、計算 home viewport、恢復保留視野，再 `canvas.draw()`。
- Main embedded、popout、export-only 重用 `MainPreviewSurface` 及同一 renderer，surface 有 generation、dispose 及 callback 管理；不得繞開。
- Review `_open_support_design_settings()` 的 submit 透過 workflow 更新，再同步 snapshot／刷新。`_rebuild_preview_scene()` 計算可見點及 Canvas transform，`_draw_engineering_members()` 畫構件與 ID；`_rebuild_engineering_member_layer()` 可局部重建。
- Review `PreviewRenderer` 有固定 LAYERS、`PreviewScene` 圖元索引及 `RenderScheduler` dirty flags。現有角色／高程更新有純 Preview 路徑；不能改用會連帶刷新清單的路徑。
- Review Canvas 與 Main Matplotlib 的文字度量、Y 軸方向與 DPI 不同；應共用幾何及排版語意，而不強求像素完全相同。

## 設計目標與非目標（Goals / Non-Goals）

目標是小型可測的顯示函式、單一歸屬來源及確定性排版。工程驗證不得成為分區標註的前置計算；合法可解析的正式設定可在準備未完成時顯示。精確施工邊界與通用 CAD 標註編輯器不在本設計內；完整範圍見 proposal。

## 決策（Decisions）

### D1. 正式資料與相依

實作起點須確認上游 v2 設定／resolver、Main 輔助構件清冊與幾何對應、Review typed source mapping 已實作並通過其 focused tests；缺任一項即回報前置相依，不能以同 ID 猜來源或在本案實作上游功能。

規劃新增 `bracing_optimizer/presentation/design_zone_annotations.py`，定義 immutable 的 `ZoneAnnotationMember`、`ZoneDisplayBlock`、`ZoneAnnotationLayout` 及具名顯示 policy；這些都是 Presentation 值，不進入 Domain／Algorithms。輸入至少含 owner scope、zone id／目前 name、typed member key、有限幾何點、role、無向幾何方向、正式高程識別及 base visibility。不傳 SharedLayoutGroup、工程資格、Jack／Shim、pair origin 或 Solver unit；普通幾何已足以讓兩 lane 依同區同方向群顯示，沒有不可替代的 group fact。不直接傳整個 Project 或 Review workflow 給排版核心。

typed key 僅供完全幾何等價時的最後 tie-break、最終穩定輸出排序及 block 成員身分識別；不參與方向群建立順序、幾何歸屬或代表軸選擇。合法改名須按相同幾何及正式歸屬比較等價區塊，允許識別字串改變，不允許顯示分段或代表方向改變。

Main 從 Project 當前 resolver 與可唯一對應的 rows／輔助幾何建立輸入；Review 從同 snapshot 的 `support_design_state`、正式 result 及上游來源 mapping 建立輸入。可將純讀取幾何整理放在 `application/design_zone_annotation_projection.py` 與 `dxf_import/design_zone_annotation_projection.py`，但它們只回傳中性的 typed facts，不能依賴 Presentation dataclass、Tk 或 Matplotlib。Presentation 再轉顯示輸入；如果上游已提供完整 typed facts，直接重用，不為了分層增加 wrapper。

傳入全部目前有效且已指派正式 DesignZone 的成員作為分區中斷證據；base visibility 另有明確欄位，不以角色／高程篩選先刪掉正式中斷，也不把 viewport 裁切、focus overlay 或來源文字視為基礎可見成員。未分區構件可作既有畫面障礙，但不是其他正式 DesignZone 的中斷證據。無效 geometry 略過其顯示貢獻；失效 mapping 不參與有效名稱解析。分塊與文字皆由最新 snapshot 重建，不保存螢幕座標，也不改工程 gate。

**替代方案**：從 DXF 的 TYPE text 或 Main `Zoning` 相容欄回推所有種類，會形成第二套歸屬來源；重開 completed Review 取 Main 資料會違反 owner 邊界，均不採用。

### D2. 世界座標分塊

分區標註先依正式 DesignZone 分類，再按構件無向軸線的方向分群；方向差 45° 以內視為同群，超過 45° 分開。同一區同一方向群即使中間有很大空白仍只標一次；只有其他正式 DesignZone 在排列中形成中斷時，前後同區才分開標示。可見性只決定目前是否繪製，不會消除其他正式分區造成的中斷。

1. **幾何來源**：有正式有效 Strut 時，以全部正式 Strut 幾何建立主要方向群與排列；同區 Waler／Brace／CornerBrace 只補足既有區塊範圍與避讓障礙，不按距離另建區塊。沒有 Strut 時，將全部正式有效 Waler／Brace／CornerBrace 幾何合用，套用相同方向及別區中斷規則；沒有角色優先序、跨角色吸收或距離門檻。Beam 不從關聯猜分區；Column 不作方向來源。
2. **純幾何方向群**：軸角正規化至 `[0°, 180°)`，`angle_diff = min(abs(a-b), 180°-abs(a-b))`，值域 `[0°, 90°]`。`DISPLAY_DIRECTION_TOLERANCE_DEG = 45°` 契約不變。對每區主要構件的不同有效方向作角度排序，於 180° 週期中最長的無方向角弧之後開始掃描；最長角弧同值時取正規化起始角較小者。由此起點展開一圈，依角度順序加入目前群，且新方向須與群內每個方向皆符合 `<= 45°`，否則開始下一群；相同方向的全部構件一起歸群。這個簡單角度掃描以純幾何選定多種合理 partition 中的一種，不依 member ID／typed key／row／來源順序，不使用 graph optimizer、clustering library 或迭代搜尋。0°／40°／80° 固定得到 {0°、40°} 與 {80°}，不得經 40° 鏈式合成一群；170°／10° 則同群。角弧只處理無向角度的週期起點，不是空間距離門檻。
3. **正式空間中斷**：群形成後，以該群上述純幾何掃描中最早的有效方向作固定的空間排序基準軸 `u_order`，其法向為 `v_order`；Strut 群沿 `v_order` 排列，無 Strut 群沿 `u_order` 排列。此基準不取 member ID，也不以後續標註代表軸重新計算。同一排列帶中的其他正式 DesignZone 構件，依完整正式 geometry 的投影位置介入兩側本區成員之間時，中斷該 run，形成 A／B／A。另一軸的幾何投影交集僅用來辨識是否介入同一排列帶，不作拆開本區成員的條件；本區成員彼此不接觸、沒有投影重疊或相距很遠，本身均不拆。中斷證據包含其他正式分區的 Waler／Strut／Brace／CornerBrace，不限定相同角色、可見狀態或目前高程篩選；未分區、無效 mapping 或無有效幾何者不作正式別區中斷。位置同值先依正規化幾何（無向端點及方向）處理；完全幾何等價者作同位批次，不以 typed key 的前後製造或消除中斷。typed key 的最後 tie-break 只排列等價輸出，不改幾何分段，也不借用 Solver 鄰接。
4. **只有空白不拆**：同區同方向群中，0／5000／60000／65000 mm 且中間無其他正式分區介入時為一個區塊。範圍線可跨中間空白；同區長 Waler 存在或不存在都不改分塊。範圍線不得跨過已形成的其他正式分區中斷；同區其他角色只能在既有 run 的投影範圍內補足外側輪廓／障礙，不能把 A／B／A 重接或因遠近另拆。沒有中斷的 run 取其本區幾何估算範圍，不需要判斷「太遠」。
5. **可見性與排版分開**：正式 assignments＋geometry 先決定方向群、空間順序與 block membership，再用 base-visible members 決定該區塊是否有標註內容及目前可見範圍；完全無基礎可見內容則不畫。B 被 role visibility／elevation filter 隱藏，兩側 A 仍是兩塊。zoom、DPI、viewport size、文字度量或避讓結果均不得回頭改 membership；原有正式高程／owner scope facts 不被改寫。區塊 key 可用 owner scope、zone id 及穩定主要構件 key 集合識別，改名後識別可相應更新，但對應的幾何群、A／B／A 分段及代表軸必須等價。
6. **成群後的代表軸**：對方向群內每個有效主要構件的無向角 `theta` 等權計算 doubled-angle mean：`C = mean(cos(2*theta))`、`S = mean(sin(2*theta))`，`theta_rep = normalize_180(atan2(S, C) / 2)`；三角函數使用 radians。依正規化幾何角度的固定順序穩定求和，不使用 ID 或長度權重。0°／20°／40° 的代表軸約為 20°；170°／10° 接近同一 0°／180° 無向軸，不作普通算術平均得到 90°。代表軸只在方向群與正式空間分段確定後計算，作 block 的標註範圍投影、線／文字方向及外側 placement 的幾何基礎；不取代 `u_order`／`v_order`，不重新決定 direction-group membership、A／B／A 分段、DesignZone、工程連接或計算資格。使用完整正式方向群計算，不因 visibility 只剩其中一支便改代表軸。合法群內 pairwise 差 `<= 45°` 時平均應穩定；若數值退化或非法輸入使結果無法取得有限有效軸，僅退回該群正規化有效幾何角中的最小值，無可用方向則沿既有異常幾何保護略過該筆貢獻。不新增使用者錯誤、工程 blocker 或保存欄位；typed key 不決定 fallback 角度。

範圍起訖取各已確定正式 run 中可見幾何在代表軸 `u_rep`／法向 `v_rep` 的投影 min／max，不推施工分界。Strut 群優先沿 `v_rep` 標範圍、放在 `u_rep` 兩端外側；無 Strut 群優先沿 `u_rep`。這一步只畫既定區塊，投影跨度、空白或不重疊均不得另作拆分或合併。單支或零跨度時改沿該有效構件主軸；非有限或零長的無方向幾何不提供方向，沿既有單支／異常幾何保護處理，不使其他區塊失敗。

45° 不重用或改動 Support Solver 的 5° 工程 gate，不影響 Zoning、SharedLayoutGroup、工程連接、計算資格或結果驗證。兩 lane 直接按正式歸屬及普通無向幾何處理；不讀 group 資格，也不為顯示合成 Solver unit。

**選擇理由**：正式歸屬是使用者確認的顯示基礎，空白不推翻它。採方向群及別區中斷即可保留 A／B／A 語意，不需要距離 clustering、線段連通分群或雙路專用規則；screen-space 排版僅安排既定區塊。

### D3. 螢幕座標排版

世界座標區塊轉換到各畫布後，排版核心接收 drawable rectangle、幾何／既有文字／圖例的障礙框、文字量測 callback 及比例。不依賴 UI 套件；兩個 adapter 提供自身 transform 及文字度量。主畫面 legend、counts text 及目前可見成果文字也算障礙，Review 來源文字在實際顯示時才算障礙。

- 線段使用細實線、兩端短記號，文字在中央留白處置中，保留原區名。線條及文字由 UI theme 的具名樣式提供；不複製參考照片的紅圈。
- 在區塊範圍軸兩側建立候選外側位置，以全場基礎幾何外緣作起始；從較靠近區塊的一側開始。預設 `ANNOTATION_OFFSET_PX=24`、`ANNOTATION_LANE_STEP_PX=20`、`ANNOTATION_LANE_COUNT=6`、`ANNOTATION_TEXT_GAP_PX=6`、`ANNOTATION_TICK_PX=6`，都按既有 DPI 縮放規則解讀為 logical pixels。
- 各區塊依 zone id／block key 穩定排序。候選以「超出 drawable rectangle 的面積、遮擋文字面積、遮擋幾何量、外移距離、固定側／lane 序號」的 tuple 比較，依序選最小值；已放置標註加入障礙。完全相同輸入得到相同結果，不用 random seed 或迭代尋優。
- 中文完整字串由 renderer 實際量測；字級採具名 `ANNOTATION_FONT_SIZE`，預設 10 pt，Canvas 按現行 DPI 換算、Matplotlib 用 points。依實際 metrics 留範圍，文字角度正規化至 `(-90°, 90°]`；Canvas 的 Y 軸反轉由 adapter 處理。範圍太短容不下文字時擴大中央線段斷口，保留兩端短記號及中心位置，不改世界範圍。
- 全圖／初次 fit 在固定的兩階段計算：幾何初始 fit → 計算文字與外側所需 logical padding → 一次重新 fit 並最終排版；不得反覆把上次標註範圍累加到下一次 fit。正常驗收案例須完整包含區名。超密案例採最小遮擋候選，保留各標註。
- preserve-view 更新只在既有 viewport 重排，不為裝下標註自動 fit；使用者可全圖取得含標註的畫面。pan／zoom 不重做世界座標分塊；結束互動或既有 delayed redraw 時更新 screen layout，避免同步掛多個 callback。resize 也沿原 scheduler。

**替代方案**：單純固定世界座標 offset 在不同比例難以閱讀；加入人工拖曳與位置保存超出 scope；保證任意密度零碰撞需要更大的排版產品，均不採用。

### D4. Review 非互動圖層與更新

在 `PreviewRenderer.LAYERS` 與 `PreviewScene` 新增專用 `zone_annotations` 層及其圖元集合；清除／重建只處理該層。以線／文字繪製，但不填 component_id、source handle 或 candidate 身分，不加到 `canvas_member_hit_lines`、來源 error index 或任何選取字典。檢查現行 `_register()`／clear_layer 路由，不能讓未識別的新 layer 落入工程構件索引。

完整 scene build 在 transform、基礎幾何及既有文字位置可用後產生標註。engineering layer 的角色／高程改變需要連帶重建此層；可新增對應 `RenderDirty.ZONE_ANNOTATIONS` 或由現行局部更新同輪帶出，但不得讓 hover-only／selection-only 刷新觸發整圖／清單。來源文字或外框顯示改變也更新避讓障礙。隱藏別區仍是分塊中斷證據，不是被重新繪製的內容。

提交設定後使用最新 workflow snapshot，保留原改名／改派刷新路徑。Pause／Resume、來源 replay、mapping 改變及幾何切割只消費其正式更新結果，不參與操作本身。層跟既有 scene 及 generation 一起清除；預覽隱藏時不重建不可見 Canvas，重開時用最新 snapshot。

### D5. Main surface、更新及圖片

在 `_render_preview_surface()` 取得最新 Project facts，先畫既有幾何／成果／文字，再度量障礙及加入標註 artists。`MainPreviewSurface` 只持有自身 view-only artists、必要量測結果及 callback id；不持有正式 assignments。ax.clear／dispose 必須清除標註引用；不新增 preview target，也不把標註加入 legend。

接入現有 geometry edit、設定交易後 `update_preview(preserve_view=True)`、Project load／replace、刪除及 active surface resize 路徑；僅修補缺少標註 invalidation 的路徑，不調整原成果 effects、pending 或 worker barrier。

標註遵守 staging、active check、projection generation、shutdown 及 late callback guard；不另開 hidden interactive surface。既有 export-only surface 使用同一 renderer，在匯出 DPI／尺寸量測與排版，完整配置圖含標註。取消、完成及 failure 皆保留 shared selection、active viewport／toolbar／dirty，資源沿原 dispose。

### D6. 驗證與交付

新增 `tests/test_design_zone_annotations.py` 驗證共同幾何／排版，Review 及 Main adapter 分別新增測試檔。沿現有 Canvas fake／Agg／surface 測試方式，不建立新的 UI 測試框架。

幾何案例包括 R2 的普通排布、同區大空白仍一次、A／B／A 及 B 隱藏仍保留兩 A、0°／45° 同群、0°／46° 分群、10°／170° 無向差 20° 同群、不同高程／owner、單支、無 Strut 的三種其他角色、同區長圍令存在與否、端點反轉及輸入打亂。驗證 UI zoom／DPI／viewport size 不改 membership；Main／Review 等價 facts 得到相同世界座標區塊。不規劃距離 heuristic 或 SharedLayoutGroup 專用分塊測試。

本輪補 ID rename／typed key permutation／row 及來源 reorder 不改幾何分群、A／B／A 分段與代表軸，以及 0°／20°／40° 代表軸約 20°、170°／10° 代表軸約 0°／180°、0°／40°／80° 禁止 chain merge；代表軸退路只驗證既有非法幾何保護，不增加新的分群 heuristic。

兩 adapter 以等價正式 facts、相同 policy 驗證 zone id／區名／區塊成員及世界範圍一致；螢幕像素不同不作失敗。模擬改名／改派／取消／過期／刪除／來源失配，確認圖元替換及正式狀態快照。驗證 role／elevation／source visibility、focus 不擴張、命中排除、surface lifecycle 及圖片資源釋放。

視覺驗收需實際檢視兩種 renderer：使用等價合成平面及可用的已完成統一設定實案，涵蓋橫／直向、多區、A／B／A、長中文名稱、640×480 Review、Main embedded／popout、100%／150% DPI 及 PNG／JPEG。記錄版本、尺寸、截圖與殘留限制；純 assertion 不替代目視檢查。

## 架構對齊（Architecture Alignment）

沿用既有 Architecture。正式分區與 resolver 位於 Domain／Application／Review workflow；中性幾何 facts adapter 只讀 owner。排版、顯示分塊與 artists 位於 Presentation，不進 Solver。DXF dialog 可使用共用 Presentation 排版核心，workflow／recognition 不反向依賴它；Application 不 import Presentation。

依賴方向維持 `Presentation -> Application/Domain`；DXF workflow 透過現有純來源契約供應資料。顯示方向契約及別區中斷不用於 validation、計算資格、工程連接、材料摘要或人工編輯，也不新增 Solver dependency。新增模組須通過 Application／Domain、DXF 及 Presentation boundary tests。

## 風險與取捨（Risks / Trade-offs）

- [沒有精確施工邊界，範圍線會跨過同區空白] → 這是已確認顯示語意；不保存或產生正式 zone geometry。若需要人工施工邊界，先修訂規格。
- [混合方向或無支撐區可能產生較多標註] → 方向分群及確定性 fallback；保留名稱，不借 Solver 合法性消除標註。
- [密集／重合高程的文字無法完全避開] → 外側多 lane、實際文字度量、固定最小遮擋退路；不承諾任意密度零重疊。Review 可沿原高程篩選查看。
- [文字度量造成額外 draw 或 fit 漂移] → 有界兩階段 fit、僅必要時重建、每 surface 自有狀態；重複全圖的 viewport 應穩定。
- [上游與切割等 change 還在進行] → 只依已驗證上游 contract，切割結果按目前 typed 身分讀取；不改並行 change artifacts。

## 部署與相容性（Migration Plan）

先完成上游統一設定，再依 tasks 接入本案。沒有資料遷移、schema 升版或新本機偏好；legacy／v1 原畫面保留，合法 v2 開啟即派生標註。回退本案只移除顯示層，不需回寫資料。PNG／JPEG 由既有共用 renderer 增加標註；DXF／Excel 原輸出維持。

本案規劃階段不更新長期真相。實作驗證完成後，僅在 `docs/ARCHITECTURE.md` 補 Preview projection ownership，`docs/WORKFLOW.md` 補正式設定更新後的標註流程；不改 Domain／Solver 文件。

## 可延後的實作細節（Open Questions）

無阻擋本輪 planning 修正的產品問題。45°、空白不拆與正式別區中斷已鎖定，不能作為可調參數。色彩、字型及 D3 的 screen-space 排版常數可在既有驗收條件內調整並記錄，不得改變 world-space membership。實作仍保留 D1 的上游統一設定前置相依。
