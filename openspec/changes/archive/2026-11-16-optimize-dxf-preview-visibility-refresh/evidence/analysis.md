# 唯讀白箱與目前版本基線（2026-11-16）

## 閱讀導航

- **P0 現在必讀（3 項）**：「結論與證據界線」「目前時序」「量測」。
- **P1 實作前閱讀**：「Role eligibility matrix」「Elevation eligibility matrix」「Focus 與各 hit collection」「PreparedPanScene 的十項回答」；搭配 [design](../design.md) D1～D5 與 [delta](../specs/dxf-review-layer-visibility/spec.md) F1～F7。
- **P2 需要時再讀**：「重現方法」「閱讀與測試索引」及原始 JSON；非本次範圍的 recognition／Solver／schema 可先跳過。

## 結論與證據界線

目前 Role 與 Elevation 的 M2 路徑都有確定重複的 source visibility 工作，**各自推薦 Strategy A**。省去前段整批寫入的同時，必須補上 pending render 的互動安全邊界。原本 non-prepared／一般場景的 partial-layer 路徑保持，不額外一律 FULL。

沒有證據支持將兩者整體當作 V1 或 V2 local。來源圖元的存在不代表工程構件／標籤／hits 已存在；PreparedPanScene 沒有 role／elevation eligibility。source 的 state-only 操作可分類為 V1，視野外預載可分類 V2，但整個切換會同時含 V3。B（只 V1）與 C（V1＋已證 V2）比較見 design D1；本輪未試作任何方案，不宣稱改善已達成。

文件將目前實作、實測、推論及規劃分開：下述 ownership／流程為 code observation，數字來自當前 probe；「A 可省」是基於確定 FULL 會刪舊項目的推論，仍需實作後驗證。歷史 audit 的 Role 651～1260 ms、Elevation 746～1194 ms 只作背景，不與本輪數字作前後比較。

## Ownership 與直接來源

| 責任 | 目前位置（repository 相對路徑） | 已確認事實 |
| --- | --- | --- |
| UI truth／Role summary | `dxf_import/dialog.py:1981`、`2043`、`9117` | Role vars、ElevationFilter 各自為 truth；summary 衍生；Elevation projection cache 消費 snapshot |
| source eligibility／focus | `dialog.py:4739`、`4820`、`4836`、`4872` | source 先通過 role 集合及目前 result 資格，focus handle 才例外；不猜來源 ownership |
| 舊 native visibility | `dialog.py:9126` | source／auxiliary items 逐個依 tags／handle 投影，focus 再 normal，最後維持 prepared adopted mask |
| request／flush | `dialog.py:7445`、`7622`、`7658`；`preview.py:91` | before_request 同步 M2 升級及 Pan interruption；after_idle 合併；FULL 優先於局部層工作 |
| full renderer | `dialog.py:7788`、`7845` | 清原場景、重建所有必要圖層／hits／tools，最後 prepared finish／mask |
| member renderer | `dialog.py:8100` 附近、`8341`、`8492` | `_preview_member_styles` 先 filter，只有其結果才 `_preview_intersects`／native 建立；Column 用 reference point |
| source geometry／text | `dialog.py:8137`、`8271` 附近 | 繪製 raw eligible geometry／text，再 source visibility；preload 按 viewport margin，非全 DXF |
| candidate／selection／temp | `dialog.py:8506`、`8514`、`8705`、`8859` | candidate valid_for 依 mode，與 Role／Elevation base filter 不同；association 額外檢查各自高程 |
| repair overlays | `dialog.py:3594`、`3625`、`8926`、`8977` | Column current choice、Waler preview plan、CornerBrace selected candidate，FULL 後由原 owner 重建 |
| coordinate／fixed | `dialog.py:9044` 附近 | coordinate_axis 專層，固定資訊不跟 world move |
| dormant annotations | `dialog.py:8062` 附近 | 清 `_zone_annotation_*` cache 與 zone_annotations layer，不呼叫 world blocks 恢復功能 |
| error／endpoint／click | `dialog.py:6810`～`6976` | error 有 stamp 與 lazy rebuild；pending 即時計算；click 只對 Pan target 先 flush |
| prepared facts | `dxf_import/preview_pan.py:16`～`156` | facts／groups／states／flags／member_hits／error certificate；沒有 filter eligibility 或完整 error geometry |
| 高程投影 | `dxf_import/preview_visibility.py` | REFERENCE_ROLES 不受高程；formal／source catalogue 的已解析讀值，source 匹配取明確對應集合聯集 |

行號是本輪定位輔助，函式名稱為追溯依據；本 change 不修改以上正式檔案。

## 目前時序

### Role 完整時序

1. checkbox／batch 寫 Role vars；batch 先寫完所有值，有差異才進 callback；summary 使用完整 snapshot。
2. `_on_preview_visibility_changed` → `_update_source_layer_visibility`。
3. 先 invalidate error index；對 source／auxiliary geometry／text 每 item 設 normal／hidden，focus_handles 再 normal，最後重套舊 prepared group mask，避免預載外露。
4. request COMPONENT_LAYER；原 before_request 在 M2 下升 FULL_SCENE。中斷舊 Pan，必要時保存最新 target 並合併 FULL|PAN；保留 mask 到 replacement。
5. 原 scheduler 合併 after_idle。**此時 member hits 未被刷新，error hits 清空；不能假設下一次輸入前一定 flush。**
6. `_flush_render_updates` → `_flush_preview_render_updates`；FULL 分支只跑完整 renderer，不再先畫 COMPONENT_LAYER。
7. FULL：renderer.clear（delete all＋scene indexes clear）→ bounds／transform → raw sources／text → filtered members＋member hits → candidates＋candidate hits → selected／association／temporary／repair → axis／fixed。
8. 再 source visibility → dormant DesignZone cleanup → error index → layer order → prepared finish（capture states／member geometry、viewport mask、必要 error rebuild）→ coverage／guard 採用。
9. 沒有其他真實 dirty 時不建清單／detail；候選 action state／diagnostics 沿原路徑更新。

非 prepared 的 COMPONENT_LAYER 仍沿原 member layer rebuild；它不是本輪要取消的既有局部路徑。

### Elevation 完整時序

1. 相同 ElevationFilter 立即 no-op；不同值寫入 session filter，更新選項並保留消失的當前數值。
2. 明確 invalidate error index，再 `_update_source_layer_visibility`（內部再 invalidate），套新高程 source predicate／focus／舊 viewport mask。
3. request COMPONENT_LAYER|TEMP_LINE；M2 升 FULL。Pan interruption、idle waiting gap 與 Role 相同，不能用 Role 可局部化推論 Elevation 可局部化。
4. FULL 流程同上，但 member/source projection 使用最新高程；關聯各自匹配、hover base eligibility 即時退出、selected／candidate／pending／工具沿原例外。
5. FULL 之後採用新的 states／groups／hits／guard；純顯示切換不刷新清單或工程資訊面板、不提交離焦草稿。

一般非 prepared 分支仍保留 source direct state＋member layer／temporary 更新，未必需要 FULL。

## Role eligibility matrix

表格說明：E＝既有 render eligibility，所有列都必須先通過 E。P＝對應 **base culled group** 可能已存在，必須具體確認，不能當保證；O＝既有 overlay，不屬 base groups。原生 item 的存在限目前 scene／prepared margin。每列「焦點／選取」明列兩種例外，不能互相推導。

| 內容 | Role 影響 | 焦點／選取例外 | native state 或新增刪除 | hits 變更 | Prepared 擁有 | exclusion／source style |
| --- | --- | --- | --- | --- | --- | --- |
| 1 source geometry | display key＋適用外框；wall／aux 不受外框 | focus_handles 限必要來源；selected 不自動例外 | 已預載可改 state；未預載要建圖 | 僅符合 unresolved error 才有 source hit | P，按 geometry 觀察分組 | 有：E、muted／pending／issue／focus style |
| 2 source text | 同 geometry | 同 handle focus；無獨立 selected 例外 | 已預載可 state；缺 text item 需建 | 文字不新增 error／member hit | P，與同 handle geometry 可不同 group | 有：E／來源投影，不能借 geometry item 證明 text |
| 3 engineering member | 各自 display key，包括 Waler 兩組 | focus_member_ids 不繞 base；selected 另見下列 | **先 filter 才建 native／label**，重新開啟可能需新增 | 隱藏移除 member hits，重顯須合法 geometry | P 只含當時通過 filter 者 | E／formal／provisional authority 先決，不以來源樣式代替 |
| 4 selected member | base 受 Role；selection overlay 不強制 base | 有 selected overlay；不擴張 source focus | O 已有 marker／line 可改；base 可缺需建 | selection overlay 不新增 base hits | O，不是 P 證明 | 先 E／合法 selected subject |
| 5 focus member | base 仍受 Role，focus 改線色／定位 | focus ID 本身無全域 bypass；若也是 selected 走第4列 | filtered-out member 可根本無 native | 不因 focus ID 補 base hit | P 只有通過 base 者 | E，保留原問題樣式 |
| 6 focus source | 在 E 內可繞 Role／Outline | 有 focus_handles；selected 只透過原 focus contract | 原 item 可 normal；缺 coverage 要建 | 合法 error focus 可 hit，其餘不加身分 | P 僅已準備的 source | E 不放寬；已排除來源可依原 muted／focus 顯示 |
| 7 unresolved error source | base 隨 Role／Outline | unresolved 本身無例外；focused 才第6列 | raw source 可 state；缺預載需建 | 需重新篩 unresolved error／critical；不可 stale | P source，無完整 prepared error geometry | excluded 不成 unresolved error target |
| 8 CandidatePoint | 不直接受 base Role；依 selected store／mode | 工具例外；非 focus 開啟整角色 | O；FULL 會重建，純 filter 不改 store | 依原 valid_for；不與 member／error 混用 | O，非 culled groups | 只依既有工具 subject／候選資格 |
| 9 selected CandidatePoint | 同第8列 | selected marker，無 base 例外擴張 | O marker state／coords | selected 不增加正式 hit 身分 | O | 不繞 candidate eligibility |
| 10 pending endpoint | 不直接受 base Role | selected 工具草稿例外；focus 不新增端點 | O marker／pending line | 每次以目前 IDs 即時計算 | O | 原 store／工具資格 |
| 11 association overlays | 原 selected／工具語意；程式不另套 base Role | selected 關聯提示，非一般 base bypass | 關聯變更可 delete／create O | 不新增 member／error hits | O | 既有合法關聯，不重算工程 |
| 12 temporary line | 原 pending／hover／mode | 工具必要提示；非 base 例外 | 已有 O line state／coords | 無正式 hits | O | 原 candidate／tool contract |
| 13 Waler adjustment | 原 active preview plan，非 base Role filter | 僅該 plan 提示；不開同角色 | FULL／plan 更新重建 O | 無新增正式 hits | O | 原 planning／subject，filter 不重做 plan |
| 14 Column repair | 原視窗／plan／current choice | 僅該 current choice | clear→redraw O，生命週期 owner 保留 | 無新增正式 hits | O | 原 Column／Strut eligibility，非新 engineering rule |
| 15 CornerBrace repair | 原 plan／selected candidate | 僅 selected repair candidate | residual／axis／anchor O 可重建 | 無新增正式 hits | O | 原 repair eligibility |
| 16 coordinate axis | 不直接受 Role；可見內容會影響 bounds 資訊 | 無 focus／selected 例外 | 依 origin 在 viewport 與 axis layer 重畫 | 無 hits | 非 P | 不適用來源樣式 |
| 17 fixed information | 不直接受 Role，空圖／zoom 文字會隨顯示更新 | 無 | 專層 O，可需重畫文字 | 無 | 非 P | 不適用 |
| 18 dormant DesignZone | 始終停用 | 無例外 | 清 cache／delete layer，不建立 | 無 | 無合法 group | 不適用，不恢復功能 |

## Elevation eligibility matrix

E／P／O 定義同上；Role／Outline 仍同時適用，不因高程匹配而被開啟。

| 內容 | Elevation 影響 | 焦點／選取例外 | native state 或新增刪除 | hits 變更 | Prepared 擁有 | exclusion／source style |
| --- | --- | --- | --- | --- | --- | --- |
| 1 source geometry | 工程角色使用 source owner／candidate 明確讀值聯集；reference 不受限 | focus_handles 限必要來源；selected 不自動例外 | 已預載可 state；缺 native 仍要建 | 非匹配 error source 移除，focus 例外保留 | P，不含完整高程 eligibility | E＋排除對 projection 的影響；樣式不等於高程 |
| 2 source text | 同 source projection，reference 例外 | 同 handle focus；無獨立 selected 例外 | text 可有自己的 cull group，缺 text 需建 | 無文字 hit | P，不能只查 geometry group | E，候選值無效不能向較大 owner 借值 |
| 3 engineering member | Waler／Strut／Brace／CornerBrace／Beam 精確匹配；Column 不受限 | focus ID 不繞 base；selected 另見下列 | **先高程 filter 再觀察／建圖**，數值→all 可缺 member／label | filtered member hits 移除；現有幾何不完整 | P 只含當時匹配者 | E；source union 不授權別的 member |
| 4 selected member | base 受高程；selected overlay 保留 | 有最小 selected 例外；不擴張同高程 | O 線可已有；base 仍可缺 | overlay 不增加 member／error 身分 | O | E／合法選取 |
| 5 focus member | focus ID 不自動越過高程 | 無全域 focus-member bypass；selected 分開處理 | 非匹配 member 可無 native | 不新增 base hits | P 僅匹配者 | E／原問題樣式 |
| 6 focus source | E 內必要 focus 來源可跨高程 | 有 focus_handles；只該集合 | 已有可 state，未準備需建 | 實際顯示的 unresolved error 可 hit | P，viewport mask 仍適用 | E；muted／focus 保留，不復活 invalid |
| 7 unresolved error source | 無正式／合格來源對應時為 unset；all／unset 可匹配 | unresolved 本身無例外，focused 才跨值 | 可預載但 filter-hidden；缺時需建 | exact 下非匹配退出，合法 focus 恢復 | P source，無 error geometry 全集 | excluded 不能成 error hit；blocking 不變 |
| 8 CandidatePoint | 不直接按 member 高程篩 store，依原 selected／mode | 必要工具例外，不開整個高程 | O；純 filter 不改 store，FULL 重建 | 原 valid_for，selected base 隱藏仍可合法 hit | O | 原工具資格，不以高程新增候選 |
| 9 selected CandidatePoint | 同第8列 | selected marker 保留 | O state／coords | 不加正式 hit 身分 | O | 不繞原候選合法性 |
| 10 pending endpoint | 不直接按高程篩草稿 | 合法 selected 工具例外 | O marker／line | 即時以 store／pending IDs 計算 | O | 不提交／取消草稿 |
| 11 association overlays | **每個關聯 member 自己匹配高程**；Column 參考例外 | 不繼承 selected 跨高程例外 | 高程改變可新增／刪除關聯線 | 無新增正式 hits | O，非 base | 原 association／tool eligibility |
| 12 temporary line | 原 pending／mode 決定，非 base 高程 | 必要工具提示 | O state／coords | 無正式 hits | O | 原 store／工具資格 |
| 13 Waler adjustment | 原 active plan 提示保留 | 僅必要 proposed members | O full 後投影 plan | 無新增正式 hits | O | 不更動工程高程或重做 planning |
| 14 Column repair | Column 無高程；plan／current choice 顯示沿原工具 | 僅必要提示，不能放大來源例外 | O clear／redraw | 無新增正式 hits | O | 原 plan subject，不新增高程工程規則 |
| 15 CornerBrace repair | 原 active plan／candidate 提示 | 僅既有修補提示 | O 重建 | 無新增正式 hits | O | 原 repair eligibility |
| 16 coordinate axis | 不直接受高程；bounds／空圖可影響顯示資訊 | 無例外 | 依 viewport 重建 | 無 | 非 P | 不適用 |
| 17 fixed information | 依最新內容與原 viewport 顯示 zoom／空圖 | 無例外 | 專層 O，可重畫文字 | 無 | 非 P | 不適用 |
| 18 dormant DesignZone | 始終停用，不能因高程再開 | 無 | cache／layer 清理 | 無 | 無 | 不適用 |

## V1／V2／V3 判斷

| 分類 | Role 證據 | Elevation 證據 | 本次決策 |
| --- | --- | --- | --- |
| V1 state-only | 已存在的 source geometry／text 可只改 state；但整體 Role 關閉亦影響 member hits／styles／overlays | 已存在 source 可投影；all→exact 仍需 member／association／hover 一致 | 不新增整體 visibility local；一般場景既有 partial 保留 |
| V2 prepared-hidden | viewport 外已建 source group；states 可能是該 Role 的 hidden，flags 沒有 Role | 同一 handle geometry／text 可各自預載；states 可能是舊高程的 hidden | 不能只更新 flags／normal；本輪未證安全 |
| V3 missing／membership | Role off 建圖時不建立該 member／label／hit；on 需要新增 | 不匹配 member 不被 observe／建圖；數值→all、數值換值可新增 | 必須正常 FULL／guarded fallback，不為零 FULL 缺圖 |

## Focus 與各 hit collection

**Focus exception**：focus_member_ids 只改已通過 base predicate 的樣式／範圍；selected member 另有最小 selection overlay。focus_handles 可使 E 內特定來源／文字跨角色／高程／外框；unresolved 不是全域例外。selected CandidatePoint／pending 依目前已選構件與 mode 保留，不增加 base hits。解除 focus 只關回該來源，不能改開關或擴大為同角色／同高程集合。

**Member hits**：`_draw_engineering_members` 從新篩選後內容建立，Column reference 另計；re-visible 若 native／prepared geometry 缺失就必須重建。M2 `member_hits` 只覆蓋曾被工程 renderer 建立的集合，未含被 filter 拿掉者。handler 返回仍留舊集合，在本輪 no-focus Role off gap 可見 S1～S15 仍在 hits；這是可確定的風險窗口，未以實際 pointer click 改動 selection 作產品缺陷驗收。

**Error-source hits**：`_unresolved_error_review_keys_by_handle` 依 ReviewItems unresolved＋error／critical；visible geometry 同時用 source role／outline／focus／elevation，並經目前 viewport 投影。index stamp 含 viewport transform、render_generation、visibility_signature（outline、Role、focus_handles、ElevationFilter、projection signature）、review_items_signature、active result identity／fingerprint。Role／Elevation 都需要失效；單純換 filter 不改 ReviewItems，但仍需重新篩合法可見來源。目前沒有全來源 prepared error geometry 能直接恢復，故 A 保留 `_rebuild_error_source_hit_index`；prepared finish 在非空 hits 下可能再呼叫一次。未來可否只重篩 unresolved subset 不在本次去重範圍。

**Candidate hits**：selected member 的 canonical store points 經 mode valid_for 建立；Role／Elevation 隱藏其 base，不直接取消合法 candidates。原 FULL 重建一次；不應為 request safety 額外全部重建。候選／端點優先於正式 member，再 error-source，歧義維持原規則。

**Pending hits**：沒有獨立 cache；每次從目前 selected_component_id、pending IDs、store、當前 transform 計算。hidden base member 不代表工具提示非法，也不能因舊端點座標存在就跳過 pending gate。

Source Outline 獨立入口直接投影且不 request COMPONENT_LAYER，本輪不優化。source exclusion／pending source 的樣式與 eligibility 也是獨立 owner：excluded source 可 muted drawable／focused，但不因此成 unresolved error hit；ignore／invalid 不復活。

## PreparedPanScene 的十項回答

1. `states`：finish 時讀 Canvas 的當次 renderer state；**已套當前 Role／Elevation source visibility，但尚未套最終 viewport mask**。不是跨 filter 的 universal normal state，且包含準備當時 overlay IDs。
2. `applied_states`：初始複製 states，再由 visibility_changes 更新 mask 後 state；直接 source itemconfigure 不全面同步它，不能假設永遠等於 live Canvas。
3. `flags`：只算 `group.fact.intersects(view)`，**不包含 Role／Elevation**。
4. 舊 facts：只保留被 observe 的幾何 bounds／preparation visibility，正式幾何不變時這些 bounds 仍有用；對新 filter 未觀察 member 不完整，不能認證新全場集合。
5. groups：source raw 的 geometry／text 觀察大致與 filter 無關，但 native 是否存在受有限 prepared bounds；member groups 在 `_preview_member_styles` filter 後才建立，**不獨立於 Role／Elevation**。
6. 重算 flags：只能更新視域相交，無法補 missing member／label、source owner eligibility、base states 與 hits，故不足以開 local。
7. `outside_items(view)`：列出視域外 group items；直接投影後必須維持 adopted mask。現碼用 `_pan_coverage or _pan_mask_coverage` 與已採用 flags 重新 hidden，避免 queued fit／zoom 的新 bounds 把預載外露。
8. member／error hits：member_hits 有已準備且通過 filter 的 screen geometry；error 只有 `has_prepared_error_hits` 布林，不是完整 unresolved geometry。非空 error 在 mask 改變時走重建；空證明只能在 guard／資格不變時沿原 Pan 使用。
9. source hits：現在只建立 error-source subset，沒有一般 source hit collection；重建方法會遍歷目前 visible sources 並篩 unresolved。A 沿原重建，不引入新 spatial index 或另一份 canonical geometry。
10. candidates：不在 CULLED_LAYERS／base groups；selection／mode／store 控制。B2 不要求同步舊 overlay inventory；filter 變更也不能藉更新 selection guard 把 base 資格變更當安全。

## 量測

### 方法與條件

原始資料：[current-baseline.json](current-baseline.json)、[synthetic-baseline.json](synthetic-baseline.json)。原始 probe：[probe.py](probe.py)、[supplement.py](supplement.py)。只觀察目前 production 的真實 handlers、scheduler、native Canvas；patch 僅在診斷 process 計數／計時，**沒有改函式行為或套用 proposed A／local**。

- Python 3.12.6、Tk 8.6.13、scaling 1.334646962；Canvas 1000×600。
- Y1A source SHA256：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`。
- 使用既有 `tmp/selection_attribution/recognized-input.pickle`，SHA256 `d86800a117fb621eeb164cd34db0fae676ca044e7108e34e55a066435cac5fbe`；只讀，不重新辨識或改正式資料。若檔案日後不在，須從相同來源依既有 mapping 建立等價輸入並重新核對，不能宣稱原樣重現。
- bounds：`(311265.31840565265, 454552.80769001367, -750259.3858663574, -670373.4405131295)`；來源 982 geometry、68 texts；高程有效值只有 0，測 all→0→all；Role 為 strut on→off→on。
- no_focus、S1 focus source、S1 selected、S1 pick_start pending/tool，各執行四種操作一次低干擾及一次診斷，共32 samples。沒有 unresolved error／critical，明確用 synthetic 補足。
- 各 operation 在 handler 後另做約數 ms 的 gap 觀察；raw total 包含這段 overhead。`handler_ms + tk_drain_ms` 為可比的操作工作，raw total 不冒充純 UI latency／螢幕 FPS。
- 診斷 wrappers 對 native delete／tags 查詢會增加成本；只以 counters 及分項 inclusive time 歸因，不與低干擾樣本混估分布。scheduler 持有原 bound flush callback，所以 `_flush_render_updates` wrapper 可能沒有計到；`_rebuild_preview_scene`、draw／visibility／hits 已直接觀察，未據此捏造 flush 自耗時。
- 一次方向／context 的樣本不足以估 p95；setup、recognition cache 載入、refit／選取準備不計入操作。未控制桌面遮擋與 compositor，非人工拖曳驗收。

### 低干擾 Y1A 結果

以下為四種 context 的範圍；每列 n=4，含 gap observation 的 raw total。每次 FULL=1，formal／selection／focus／viewport 保留，callback errors=0。

| 操作 | handler ms | Tk drain ms（原始值見 JSON） | raw total ms |
| --- | --- | --- | --- |
| Role on→off | 11.5～13.8 | 169.5～181.9 | 186.7～199.3 |
| Role off→on | 11.9～18.1 | 約 178～307 | 192.9～322.4 |
| Elevation all→0 | 17.0～18.9 | 191.0～198.1 | 212.5～221.4 |
| Elevation 0→all | 12.6～13.1 | 177.6～182.0 | 193.5～198.6 |

### no-focus 診斷：確定的 pre-FULL 重複工作

| 指標 | Role off／on | Elevation all→0／0→all |
| --- | --- | --- |
| source visibility calls | 各2 | 各2 |
| pre-FULL itemconfigure | 各1,115 | 各1,115 |
| FULL 內 itemconfigure（含必要 overlays） | 各1,127 | 各1,127 |
| error index invalidations | 各3 | 各4（setter 額外一次） |
| 原 request → effective dirty | 4→5（COMPONENT→FULL＋COMPONENT） | 132→133（COMPONENT＋TEMP→加 FULL） |
| FULL count | 各1 | 各1 |
| FULL renderer inclusive ms | 100.9／101.9 | 112.0／105.9 |
| source visibility 兩次合計 inclusive ms | 28.1／31.4 | 38.8／30.8 |
| source geometry draw inclusive ms | 42.2／44.4 | 45.0／42.5 |
| source text draw inclusive ms | 7.4／4.7 | 4.5／6.5 |
| engineering draw（含 member hits）ms | 13.7／15.6 | 16.0／17.4 |
| member／error／candidate rebuild calls | 各1／1／1 | 各1／1／1 |
| error hits rebuild inclusive ms | 4.5／3.1 | 7.1／3.0 |
| candidate rebuild inclusive ms（無選取，空集合） | 0.30／0.19 | 0.14／0.18 |

這些 inclusive time 互相包含，**不能相加成 total**。前段 source visibility 並未單獨分出 ms；handler 耗時是它加摘要／選項／失效／排程的可觀察上界，不能把兩次合計當成可省時間。

### native create／delete 歸因

| native 類別 | Role off | Role on | Elevation all→0／0→all |
| --- | --- | --- | --- |
| source_geometry lines 建立／刪除 | 1029／1029 | 1029／1029 | 各1029／1029 |
| auxiliary geometry lines 建立／刪除 | 18／18 | 18／18 | 各18／18 |
| source text（位於 auxiliary layer）建立／刪除 | 68／68 | 68／68 | 各68／68 |
| engineering lines＋labels 建立／刪除 | 290／320 | 320／290 | 各320／320 |
| 其中 engineering labels 建立／刪除 | 122／137 | 137／122 | 各137／137 |

Source geometry/text 在 FULL 前被修改後仍全部刪掉重建，是去重證據；**不是要取消新場景必要 create／delete**。Y1A no-focus 來源均在有效視域群組，沒有額外 outside-mask writes；focus／selected／tool 的詳細 counts 保留於 JSON，不能外推所有 DXF 恆為1,115。

### Synthetic 補查

使用現有 `PreparedNativePanTests` 的 native fixture：W1=-3500、W2=-6000、無高程 error:ERR、相同 handle 的預載外部 geometry／text；no-error-focus（仍有 fixture 選取）、focused ERR、focus_member W2、selected candidate P1、pick_start／pending 五種 context。all→-3500→-6000→unset→all，加 beam role off→on，共30操作／normal FULL reference comparisons。

- 全部 reference 等價，callback errors=0；outside items 維持 hidden；selection 保留。
- 未 focus ERR 時，exact 高程下 error hits 為空，unset／all 恢復 error:ERR；focus ERR 後 exact 下仍可 hit，beam role off 也僅保留該 focus error。
- W2 只有 focus_member_id 時，選 -3500 不使 W2 加回 member hits。selected W1 的 candidates P1／P2 在選 -6000 時仍沿既有工具顯示，沒有新正式 hit 身分。
- 每次 filter／Role 操作仍 FULL=1；比較器在獨立 Canvas 建正常 renderer，不計入被測 dialog FULL count。
- Synthetic 是現有 Presentation fixture，未走新的 recognition／engineering pipeline，不以它估大型 DXF 延遲。Waler／Column／CornerBrace plan 路徑由既有 prepared／interaction tests 及 code inspection 補足，沒有宣稱 Y1A 操作了所有 repair 工具。

## Strategy A 的九個問題

| 問題 | 已觀察／規劃答案 |
| --- | --- |
| FULL 前有 stale-but-clickable 風險？ | 有：member hits retained，click 只為 Pan target flush。實測 gap 與白箱支持風險，未修改產品做補丁驗證。 |
| request 時應 invalidate 哪些？ | member／error evidence 立即不可用；candidate／pending 純 filter 不改資格，但進入原互動前也要確保畫面採用，不能一律重算所有 hits。 |
| flush 前點擊怎辦？ | 提案 D3 先用原 scheduler flush 最新畫面，再原優先序；不可安全完成就不命中、不改草稿。 |
| idle 是否保證足夠快？ | 無次事件先後／延遲上界保證，不以「同輪」掩蓋輸入窗口。 |
| 可否只 invalidate 而不逐 item？ | 可規劃為小型 pending gate＋最小容器／stamp 失效，不需要舊 sources 整批 mutation；實作後仍須驗證。 |
| active Pan？ | 原 before_request 中斷並保存最新合法 target，A 不改演算法／timer／release。 |
| hidden／unmapped？ | 沿既有 deferred render，不認證 stale hits、不自動恢復。 |
| 可省多少？ | no-focus 各操作前段1,115次 itemconfigure；不能把整個651～1260ms歷史 audit 當作可省成本。本輪前段僅約十多ms。 |
| Role／Elevation 都適用？ | 對「實際已確定 FULL」兩者成立；非 FULL 一般場景保留原 partial。差異在高程 projection／association 與 TEMP_LINE，不合併 local 資格。 |

## 重現方法與限制

從 repository 根目錄，使用 `.venv/Scripts/python.exe -B` 執行本目錄的 `probe.py`／`supplement.py`；兩者只寫本 change evidence。需可用 Tk display 及系統 Tcl/Tk runtime，必要時設定目前安裝的 TCL_LIBRARY／TK_LIBRARY；受限制環境讀 runtime 失敗時不能當產品 failure。本輪在允許存取 runtime 的唯讀 probe 環境完成。

偏好路徑隔離至本目錄的不存在 `isolated-ui.json`，不呼叫完成／Pause／取消的保存入口，結束只 destroy；不覆寫原 DXF 或本機偏好。probe 的 `root.update()` 僅屬觀測 harness，**產品不能照搬此事件迴圈**。

第一次 probe 有 import 名稱修正與 runtime 權限問題，另因 Y1A 沒有 unresolved 項目補上 fixture guard；最終 JSON 僅記成功完整32／30操作。第一次基線 unittest 指令誤列不存在的 `test_dxf_preview_error_selection`，已保留 [原始日誌](current-focused.log)；該次205個實際測試通過但多一個載入錯誤，後以六個真實模組更正重跑，見 [更正日誌](current-focused-corrected.log)。不把 harness 失敗當成產品通過，亦不刪測試。

## 閱讀與測試索引

已閱讀 `README.md`、`docs/WORKFLOW.md` 的 OpenSpec artifact 結構與 DXF Preview 高程／Pan、`docs/ARCHITECTURE.md` DXF subsystem／state ownership、`docs/DOMAIN.md` DXF→Project boundary。未修改 Solver，未擴張讀取無關 solver code。

直接規格：`dxf-review-layer-visibility`（完整含 scenarios）、`dxf-review-preview-pan`、`dxf-review-preview-local-refresh`、`dxf-review-member-selection`、`dxf-review-preview-error-selection`。既有 selection／Pan archive 僅用作基線引用，未改其他 changes。

近端測試：visibility 中 hidden-member／candidate／source focus／Role request／source hit stamp；elevation filter／GUI 中 source text／跨高程 selected／association／hover／no-list-refresh／session；prepared 中 outside-mask／same-handle geometry-text／tool／budget／ratio／error certificate；Review layout／focus 中 keyboard focus／latest selection／unresolved source。來源排除近端讀取 muted drawable、pending style、partial style 與 excluded error-hit tests；維持既有政策。

執行結果及 scope integrity 統一見 [planning-review.md](../planning-review.md) 與 [integrity.json](integrity.json)。本輪的測試／probe 是讀取既有行為，不是執行 tasks.md 的 implementation tasks。
