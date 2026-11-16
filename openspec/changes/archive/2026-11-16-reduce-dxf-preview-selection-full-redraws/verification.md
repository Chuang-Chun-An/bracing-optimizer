# B2 實作與驗證紀錄

## 閱讀導航

- **P0 現在必讀（2 項）**：文末「z-order attribution and refinement」的最終量測與驗證；下方「結果／Y1A 量測與限制」是原始 B2 歷史紀錄，可先跳過。
- **P1 實作前閱讀**：若繼續修改，先讀 [design.md](design.md) D1～D6、兩份 delta 的 R1～R6，再對照下方實作證據。
- **P2 需要時再讀**：「回歸與重現」、「逐場景對照」與 `tmp/reduce_dxf_preview_selection_b2/` 的原始樣本、來源快照及 log。

以下至「完成度與範圍」保留原始 B2 apply 當時的數字與結論，不代表後續歸因／refinement 的最新效能。後兩階段分列於文末，不改寫歷史資料。

## 結果

採用已核准的 B2，24／24 tasks 完成。7 個 requirements、42 個 scenarios 已逐項對照；最終合併回歸結果為 444 passed、0 failed、0 skipped。OpenSpec strict validation 另以 CLI 驗證。未同步 main specs，未 archive。

固定 viewport、正式資料／候選／顯示資格不變且前後 idle 的 member、candidate、pending 更新保留 base scene；只有成功完成 overlays、hits、登記、base invariants 與 live 資源檢查後才採用 selection guard 差異。press 排空既有 scheduler，正常局部更新不新增準備 FULL；release 的一次 final FULL 保留。

request／flush 均檢查完整更新、mode、focus、viewport、snapshot、revision 與候選資料代次。`CandidatePointStore` 的同一物件 rebuild／register 也會使舊顯示記錄失效。局部失敗由正常 FULL 修復，必要 FULL 失敗不認證 partial scene。

失效時撤銷 reuse，保留原 prepared flags 對應的已採用 mask，直到 native replacement；新 zoom／fit bounds 不會讓直接 visibility 投影露出舊場景的預載內容。pending line 有獨立 ownership；圖層順序沿用 `PreviewRenderer.LAYERS`。

## 實作與規格對照

| Requirement | 實作證據 | 主要驗證 |
| --- | --- | --- |
| Detail（MODIFIED） | 保留同步 panel 與 `_selection_detail_refreshed`，失敗修復亦保留有效去重記錄 | interaction refresh、LocalWorkflowTests |
| R1 member | `_preview_local_kind`、`_update_preview_bounds(fixed_view=True)`、candidate／selection／temporary helpers | base IDs／hits、outlier zoom、快速改選、refit／focus／hidden 控制 |
| R2 candidate | controller-owned idle 分類；保留 candidate base items／hits | canvas／tree／programmatic、資料／資格／pick／recenter 負例 |
| R3 pending | 同 member、同正式端點的 idle pending 分類 | swap／restore／cancel、關聯替換、多工具共存、正式序列化 |
| R4 B2 | 完成記錄、base coverage／native 登記檢查、受限 guard 採用、same-press flush | stale overlay inventory、mask、5000／4x 等號及超界、guard／coverage／partial fallback |
| R5 等價與 lifecycle | 現有 renderer helpers、layer order、pending ownership、原 Column lifecycle | independent NormalReference、三類 hits／endpoints、Column／Waler／CornerBrace |
| R6 成本 | 真實 Dialog／Y1A，handler＋同步 UI＋render＋Tk drain，native 建刪及 hits 計數 | 下列全樣本與分階段表；fallback 全保留 |

正式 owner、Domain／Solver 規則、Pan margin 10%、5000／4x 政策、8 ms timer 與 release 算法未改。Architecture／Workflow 僅補充顯示層責任、guard 採用與 press flush；不需修改 Domain／Solver 文件。先前 planning-only 限制於使用者「請 apply」後進入本次獨立實作階段。

## Y1A 量測與限制

Fixture SHA-256：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`。Python 3.12.6、Tk 8.6.13，canvas 1000×600、scaling 1.334646962233169；全部角色／來源開啟、高程全部、137 members、982 geometry、68 texts。配對三組 environment 完全相同。

固定 bounds：`[311265.31840565265, 454552.80769001367, -750259.3858663574, -670373.4405131295]`。before 使用 apply 前工作樹來源快照；final after 樣本保存實際載入來源的 SHA-256，與目前產品檔案核對一致。

total 包含實際 handler、同步 member／candidate detail 與 tree、render 及 Tk 排空。沒有停用 UI。獨立 normal renderer 比對與正式序列化檢查在計時外執行；每個樣本均保存最終畫面／hits 等價及正式資料隔離結果。

| 操作 | 配對數 | 每次 FULL | total 中位 ms（before → after） | total p95 ms（before → after） |
| --- | ---: | --- | --- | --- |
| member：每輪固定 prior C，再 A→B→C | 9 | 1 → 0 | 1754.8 → 1124.9 | 3287.9 → 1614.8 |
| candidate | 9 | 1 → 0 | 178.8 → 306.0 | 374.7 → 462.4 |
| 候選清單實際事件 | 3 | 1 → 0 | 185.8 → 216.6 | 230.1 → 360.2 |
| pending swap | 3 | 1 → 0 | 155.9 → 194.2 | 162.0 → 272.1 |
| pending restore | 3 | 1 → 0 | 153.8 → 189.2 | 477.3 → 206.7 |
| 有實際差異的 cancel | 3 | 1 → 0 | 161.2 → 228.5 | 183.8 → 233.1 |

p95 使用 nearest-rank；小樣本僅描述本次分布。原長序列的首個 member 在兩個跨輪狀態中曾為 no-op，原樣本仍保存於 `after-final.json`；上表改用固定相同 prior member 的完整九次配對，沒有把 no-op 算成 1→0 改善。原 restore 後 cancel 也屬 no-op（before／after 均 FULL=0），另以確有差異的 cancel 配對。

member 的完整 UI 時間在長序列中仍有明顯波動，不能因 FULL 減少宣稱整體延遲穩定下降，也不保證小於 50 ms。所有同步 UI 與 fallback 成本均保留。

本次最終重測的 candidate／pending total 中位高於 before；已達成的量化目標為 FULL 與基礎圖元建刪次數下降，不能宣稱端到端全面加速。尚未對耗時增加做已驗證的歸因。

成功的 local 樣本來源／工程圖元 create-delete=0，member／error hits rebuild=0；candidate／pending 的 candidate-layer rebuild=0。Y1A 此正常視域 live `N=1456, G=1435, V=1435, normal_count=1456`；實際值逐樣本保存。native tests 另外驗證真實 5000／5001、4x 等號、隱藏 unculled items 與非 prepared 場景無全域 5000 限制。

| local → Pan 階段 | member FULL | candidate FULL | pending FULL |
| --- | ---: | ---: | ---: |
| selection | 0 | 0 | 0 |
| press／preparation | 0 | 0 | 0 |
| covered motion（每次） | 0 | 0 | 0 |
| release | 1 | 1 | 1 |

三類各三輪：selection、press、covered motion 均無 FULL；每段 release 一次，整段 FULL=1。原始資料分列各階段 handler／drain／total、native 建刪、overlay 更新及三類 hits。cancel 的補測亦保留 press／motion／release。

| fallback／控制組 | after 次數 | FULL／次 | total 中位 ms | 原因／範圍 |
| --- | ---: | ---: | ---: | --- |
| coverage 不足 | 3／3 | 1 | 76.0 | 較小視域選擇未 prepared 的真實 culling fact |
| guard mismatch | 3／3 | 1 | 433.6 | 注入 guard mismatch |
| live budget 資格 | 3／3 | 1 | 1406.9 | 注入 prepared max_items=1；產品常數仍為 5000 |
| live ratio 資格 | 3／3 | 1 | 1322.8 | 注入 prepared max_ratio=0.1；產品常數仍為 4 |
| unknown registration | 3／3 | 1 | 1565.8 | 注入未登記 native item |
| partial local | 3／3 | 1 | 1546.5 | overlay 更新後注入一次例外 |
| 一般清單 refit | 3／3 | 1 | 1624.2 | 保留重新定位 |
| pick begin | 3／3 | 1 | 419.7 | 候選資格改變 |
| pick cancel | 3／3 | 1 | 458.7 | 候選資格改變 |
| zoom | 3／3 | 1 | 358.0 | 既有 FULL，無額外 recovery |
| 正式 Workflow mutation | 3／3 | 1 | 5953.9 | set_coordinate_origin ＋ refresh；既有 FULL，無額外 recovery |

fallback 表是刻意安排的情境頻率，非使用者日常發生率。covered motion 與 fallback 分列，不刪除慢樣本；partial local 是 after-only 注入，before 沒有相同 local path，不虛構配對改善。正式 mutation 是唯一明確改正式序列化的命令，其餘每個 UI 樣本均檢查不變。診斷 reason 欄保留上次原因；新 fallback 依情境名稱及該次 FULL／native 計數歸因。

## 回歸與重現

最終合併 444 個不同測試全部通過，0 skipped，包含新增 local suites 與既有 detail／Column、Pan／prepared／invariants、visibility、elevation、layout、Workflow、repair、controller 及 module boundaries。

第一次完整 batch 為 442 passed／1 error，原因是 repository-wide AST scan 掃到暫存腳本的 UTF-8 BOM。已移除本次三個診斷檔及既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 BOM；既有檔原 bytes 保存為 `probe_review.py.bom-backup.bin`。未改測試 assertion。mask 修補後重跑受影響全部 preview、controller 與 boundary suites，以最新結果覆蓋初次結果。

診斷用 Tcl runtime 副本含舊版 Python 範例，曾阻止全 repository AST 掃描；已移除該副本並改用系統原始 Tcl/Tk，boundary 最終為 13／13 通過。範例內容及 boundary assertion 均未更動。

| suite | passed | failed | skipped |
| --- | ---: | ---: | ---: |
| test_dxf_preview_interaction_refresh | 17 | 0 | 0 |
| test_dxf_preview_visibility | 32 | 0 | 0 |
| test_dxf_preview_elevation_filter | 22 | 0 | 0 |
| test_dxf_preview_elevation_gui | 9 | 0 | 0 |
| test_dxf_preview_pan | 28 | 0 | 0 |
| test_dxf_preview_pan_gui | 8 | 0 | 0 |
| test_dxf_preview_pan_prepared | 20 | 0 | 0 |
| test_dxf_preview_pan_invariants | 2 | 0 | 0 |
| test_dxf_preview_local_refresh | 39 | 0 | 0 |
| test_dxf_review_layout | 79 | 0 | 0 |
| test_dxf_review_workflow | 53 | 0 | 0 |
| test_dxf_waler_contact_adjustment | 44 | 0 | 0 |
| test_dxf_corner_brace_repair | 64 | 0 | 0 |
| test_dxf_module_boundaries | 13 | 0 | 0 |
| test_dxf_input | 14 | 0 | 0 |

Tk 在 sandbox 中不能載入 Tcl，原生測試及量測使用已核准的 sandbox 外執行，Tk 8.6.13 實際可用；未以 skip 代替 native 驗證。每個 GUI fixture 均正常清理。

PowerShell 的共用前置與完整重現命令（每個測量程序序列執行）：

```powershell
$env:TCL_LIBRARY='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
$env:TK_LIBRARY='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/final_regression.py
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/focused_recheck.py
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure.py before-final
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure.py after-verified
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure_member.py before-final-member
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure_member.py after-verified-member
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure_supplement.py before-final-supplement
.\.venv\Scripts\python.exe -B tmp/reduce_dxf_preview_selection_b2/measure_supplement.py after-verified-supplement
openspec validate reduce-dxf-preview-selection-full-redraws --strict
```

上述 JSON／log、`baseline.json`、`before/`、`scope.json` 保存在 `tmp/reduce_dxf_preview_selection_b2/`。產品修改限 dialog／preview／candidate store；文件為 Architecture／Workflow、tasks 與本紀錄；新增測試為 `tests/test_dxf_preview_local_refresh.py`。未改其他 active／archive changes、main specs、Domain、Solver 或資料格式。

## 逐場景對照

證據代號：A＝LocalRefreshTests member／outlier／coalescing；B＝LocalWorkflowTests（含原 detail tests）；C＝candidate／recenter／eligibility tests；D＝idle pending／association 多工具；E＝B2 inventory／resource／mask／guard／failure tests；F＝既有 Pan native／prepared／invariants；G＝LocalColumnLifecycleTests（含原 Column lifecycle）；H＝Workflow／Waler／CornerBrace regression；M＝上述真實 UI 配對樣本。測試檔案與完整方法名均可在相應 suite 中定位。

| delta scenario | 證據 |
| --- | --- |
| dxf-review-member-selection：滑鼠清單與程式選取 | B |
| dxf-review-member-selection：重選與快速改選 | A、B |
| dxf-review-member-selection：Preview hidden 或尚未建立 | B |
| dxf-review-member-selection：真實 mutation 仍更新 | B、H |
| dxf-review-member-selection：合併候選與工具事件 | B、D |
| dxf-review-member-selection：固定視野改選 A 到 B | A、B、M |
| dxf-review-member-selection：Same-member 與快速改選 | A、B |
| dxf-review-member-selection：一般清單選取仍需重新定位 | B |
| dxf-review-member-selection：Focus 或來源顯示發生變更 | A、B |
| dxf-review-member-selection：Hidden 與尚未建立的 Preview | B |
| dxf-review-member-selection：選取後合併完整更新或更換畫布 | A、F |
| dxf-review-member-selection：選取後立即拖曳 | A、M |
| dxf-review-member-selection：不同候選範圍影響角落縮放資訊 | A |
| dxf-review-preview-local-refresh：idle 選取既有點與改高亮 | C、B、M |
| dxf-review-preview-local-refresh：candidate data 本身變動或被移除 | C、E |
| dxf-review-preview-local-refresh：pick 模式轉換與點選完成 | C |
| dxf-review-preview-local-refresh：清單候選需要 recenter | C |
| dxf-review-preview-local-refresh：swap restore 與 cancel pending | D、B、M |
| dxf-review-preview-local-refresh：改選構件帶來關聯提示更換 | D |
| dxf-review-preview-local-refresh：套用仍為正式工程操作 | G、H |
| dxf-review-preview-local-refresh：member candidate 或 pending local 完成後 immediate Pan | A、C、D、M |
| dxf-review-preview-local-refresh：local 未 flush 前開始 Pan | A、C、D |
| dxf-review-preview-local-refresh：overlay inventory 改變仍保留 base authority | E |
| dxf-review-preview-local-refresh：保留的 base mask 不暴露預載內容 | E、F |
| dxf-review-preview-local-refresh：local overlay 意外進入 base culled groups | E |
| dxf-review-preview-local-refresh：guard 只採用已成功的合法 UI 差異 | E、F |
| dxf-review-preview-local-refresh：live 資源資格的等號邊界 | E |
| dxf-review-preview-local-refresh：live 資源超界或資格無法證明 | E、M |
| dxf-review-preview-local-refresh：coverage 不足或 prepared scene 原本不可用 | E、F |
| dxf-review-preview-local-refresh：active Pan guard mismatch 與收尾合併 | E、F |
| dxf-review-preview-local-refresh：local partial 或失敗不認證完成 | E |
| dxf-review-preview-local-refresh：local 後 zoom 或正式更新由原 FULL 接手 | B、C、M |
| dxf-review-preview-local-refresh：resize full replacement 與生命週期 | F、G |
| dxf-review-preview-local-refresh：local 後 press 無位移及普通 hover | E、F |
| dxf-review-preview-local-refresh：分集合更新命中 | A、C、D |
| dxf-review-preview-local-refresh：局部插入後仍有相同疊放順序 | A、D、G |
| dxf-review-preview-local-refresh：Column current choice 不被局部選取或重建覆蓋 | G |
| dxf-review-preview-local-refresh：正式資料隔離 | B、G、H、M |
| dxf-review-preview-local-refresh：同條件配對量測 | M |
| dxf-review-preview-local-refresh：連續 local-only 選取不重建全場 | A、C、M |
| dxf-review-preview-local-refresh：immediate Pan 首步與 release 分列驗收 | A、C、D、M |
| dxf-review-preview-local-refresh：fallback 與既有完整更新成本不能被排除 | E、M |

## 完成度與範圍

Completeness：24／24 tasks，7／7 requirements，42／42 scenarios 已對照。Correctness：對應 native／Workflow tests 與真實 UI 樣本通過。Coherence：沿用唯一 renderer、scene ownership、既有 Pan 與正式 Workflow；沒有新增第二套顯示資格、scene graph、per-motion ratio 政策或完整 overlay inventory 同步。

沒有剩餘 blocking；已知限制為 UI 延遲波動、測量為單機 Y1A 情境，以及刻意注入的 fallback 頻率不能推論日常發生率。當前變更留待 review／archive，未自動執行封存。

## z-order attribution and refinement（2026-11-16）

### 三個階段與證據

1. **原始 B2 實作**：上方表格、444 項回歸及 `tmp/reduce_dxf_preview_selection_b2/` 全部保留。其 before 是 B2 apply 前 FULL，after 是初版 B2；小樣本 Candidate／Pending 中位變慢的結論是該階段紀錄。
2. **read-only 歸因**：[`tmp/selection_attribution/report.md`](../../../../tmp/selection_attribution/report.md) 保存 543 筆正式樣本及 189 組低干擾配對；原 B2 的 Candidate／Pending 多數較 FULL 快，沒有穩定退步證據。z-order ablation 的 15／15 樣本在未修復下通過 reference，total 配對約省 54～201 ms。這是決定最小後續工作的依據，沒有放寬 safety。原始歸因 46 個檔案以 SHA-256 確認未被本次覆寫。
3. **最終 z-order refinement**：本節 before 為本次小修前的 B2 工作樹快照，after 僅多本次排序修正；不是拿原始 FULL 時間作本次 before。新證據位於 `tmp/selection_zorder_refinement/`，不得與前兩階段樣本混合推論。

### 最小實作與結構判定

production 只修改 `dxf_import/dialog.py` 五個既有 methods。既有 `_preview_local_kind` 已判為 candidate／pending 時，flush 才傳 `preserve_layer_order` 給 selection／temporary helpers。`_ensure_preview_overlay_items` 用當次建立分支回報 `created`；只有明確 `False` 且不處理 association 時，才證明該 helper 僅設定既有 coords／state／文字，可略過完整 `PreviewRenderer.LAYERS` restore。

沒有持久 z-order cache、額外 scene model 或新 framework。補建 selection／temporary 圖元、association 增刪、unknown proof 與其他 callers 都保留 restore；new hidden temporary 或 early return 也先恢復層序。R1 candidate replacement、Canvas replacement、FULL／fallback 都沿既有排序路徑。R2／R3 的這些 helpers 沒有 layer membership 修改分支；未知 membership／registration 仍由原安全檢查導向 FULL。

`source-audit.json` 確認 qualification、registration、local 分類、base signature、guard、stamp、Pan press／move／release 等 methods 與原 B2 相同；包含 changed wrapper 中的 post-local qualification／guard adoption／stamp body 及 fallback body 亦 AST 相同。`preview.py`、`preview_pan.py`、`candidate_points.py` bytes 相同。5000／4x、reverse indexes、coverage／mask、hits eligibility 與 candidate generation 未改。

### 最終同條件效能

沿 attribution 同一 Y1A SHA、recognized input、W3／P01／P02、全部角色／來源、高程全部、1000×600 canvas 及相同 bounds／scale／Tk。三輪順序 BA／AB／BA，每版本每類每輪 10 次有效 state changes，共 300 筆、150 配對；每類每版本 n=30，另外每程序每類兩次 warmup 不列入統計。所有 initial／final UI、rows／detail／tree／status、resource／coverage 與環境逐配對相同。沒有排除慢樣本。

| 操作 | full restore 次數／次 | tag_raise 次數／次 | total 中位 ms | total p95 ms | 較快配對 |
| --- | --- | --- | --- | --- | --- |
| Candidate canvas/source entry | 1 → 0 | 8 → 0 | 101.6 → 69.3 | 174.9 → 83.9 | 30／30 |
| Candidate Treeview natural event | 1 → 0 | 8 → 0 | 112.5 → 78.2 | 139.0 → 94.1 | 29／30 |
| Pending swap | 2 → 0 | 16 → 0 | 96.0 → 63.8 | 102.0 → 79.5 | 29／30 |
| Pending restore | 1 → 0 | 8 → 0 | 96.0 → 66.0 | 109.0 → 93.5 | 29／30 |
| Pending changed cancel | 1 → 0 | 8 → 0 | 97.7 → 63.6 | 104.6 → 113.5 | 26／30 |

| 操作 | flush 中位 ms | residual 中位 ms |
| --- | --- | --- |
| Candidate canvas/source entry | 23.3 → 22.9 | 81.3 → 46.9 |
| Candidate Treeview | 22.9 → 20.6 | 90.5 → 57.5 |
| swap | 24.6 → 23.8 | 71.6 → 41.2 |
| restore | 24.5 → 24.4 | 71.4 → 41.5 |
| changed cancel | 24.1 → 24.2 | 73.3 → 39.6 |

total 含真實 handler、同步 UI 與 Tk drain；flush 含完整 local flush 及既有 safety；residual＝total−flush，仍包含 handler／queue／Tk／OS 工作，不能當成純 native paint。每筆另存 handler／drain、flush 起迄與 GC。僅輕量計數 restore／raise／create／delete／hit rebuild，不使用歸因階段的高干擾逐項 profile，也沒有 ablation 或停用 UI。

三輪各類中位均下降，150 組中 143 組較快，未見系統性效能退步。**cancel p95 上升 8.9 ms**，第二輪 after 中位 93.2 ms（配對 before 97.7 ms），最慢 after 119.3 ms；這些慢樣本全部保留，不宣稱尾延遲全面改善或所有機器都加速。收益主要反映在 residual；沒有額外推論 DWM／GPU 或繼續瘦身 qualification。

300／300 FULL=0、native create/delete=0（含 base）、member／candidate／error hits rebuild=0、native IDs 保留。所有獨立 normal FULL reference（實際 native drawing order／types／coords／options 與三類 hits）、UI 內容與正式序列化隔離均通過，callback errors=0。此處 Candidate canvas 是使用相同 source handler entry；不將其稱為實體 pointer click，Treeview 為自然 virtual event。

### Focused correctness 與結構控制

`tests/test_dxf_preview_local_refresh.py` 新增四個測試，既有 association 測試加強 restore／native-order assertions：

- `test_property_only_candidate_and_each_pending_skip_restore_and_pan_once`：分別驗 P1→P2、swap、restore、changed cancel，全部確有 state change；零 restore／raise／FULL、ID／三類 hits／coverage identity 保留。同次 press flush、covered motion 零 FULL，release 恰一次；每階段比對獨立 FULL reference。
- 同一測試包含重疊 Candidate／selected marker 及實際 Waler／CornerBrace repair lines；用 `find_all()` 的原生 draw positions 檢查 candidate < selection < temporary < coordinate_axis，`find_overlapping()` 再檢查實際重疊處的 candidate／marker 順序，包含其他 temporary repair items；不是只檢查 tags 存在。
- `test_local_missing_selection_or_temporary_items_restore_native_order`：實際刪層後由 local helper 補建，仍 restore 且 reference 等價。
- `test_temporary_helper_restores_created_hidden_item_and_unknown_proof`：真正新建 hidden pending line 仍 restore；ensure 無明確證據也 restore。
- `test_candidate_replacement_canvas_replacement_and_fallback_keep_restore`：candidate replacement、Canvas replacement、unknown registration、layer membership 異常均保留安全 restore，後兩者正常 fallback FULL=1。
- `test_association_replacement_and_other_tool_overlays_survive_local_pan`：association 真正建立與移除都 assert restore，工具提示保留，native stacking／reference 通過。Column current second／both／clear／replacement／apply／withdraw 等仍由原 lifecycle 與完整回歸覆蓋。

第一輪 focused suite 43 tests 全過；初次 PowerShell 重導向因 unittest stderr 產生 NativeCommandError 外殼，`focused.log` 末尾為 `Ran 43 tests ... OK`，不將外殼 exit=1 當作正式程式回歸結論。完整回歸另以 Python 原生 log 與 JSON result 記錄。

### 最終 regression 與 implementation verification

本次完整回歸 **448 passed、0 failed、0 skipped**，native Tk 實際可用，程序 exit=0。相較原始 444 項只新增上述四項，沒有刪除／skip／放寬既有 assertion；Column 與三類 repair 的原 tests 全保留。加強後的 hidden temporary 與 membership 控制亦在本次回歸通過。

| suite | passed | failed／skipped |
| --- | ---: | --- |
| test_dxf_preview_local_refresh | 43 | 0／0 |
| test_dxf_preview_interaction_refresh（含 Column lifecycle） | 17 | 0／0 |
| test_dxf_preview_pan／prepared／invariants／pan_gui | 28／20／2／8 | 0／0 |
| test_dxf_preview_visibility | 32 | 0／0 |
| test_dxf_preview_elevation_filter／elevation_gui | 22／9 | 0／0 |
| test_dxf_review_layout | 79 | 0／0 |
| test_dxf_review_workflow | 53 | 0／0 |
| test_dxf_waler_contact_adjustment | 44 | 0／0 |
| test_dxf_corner_brace_repair | 64 | 0／0 |
| test_dxf_module_boundaries | 13 | 0／0 |
| test_dxf_input.DXFSelectionArchitectureTests | 14 | 0／0 |

| verification 面向 | 最終結論 |
| --- | --- |
| Completeness | 原 24 項與本次 4 項合計 28／28 tasks；7／7 requirements、42／42 scenarios 的上方逐項映射仍成立 |
| Correctness | 原行為回歸全過；R2／R3 新測試及 300／300 native reference／hits／UI／formal checks 通過，沒有新增 correctness regression |
| Coherence | 只沿原 Dialog／renderer ownership；D1～D6 與新 implementation note 相符，所有 B2 safety 與 release final FULL 保留 |
| Blocking | 無；沒有 CRITICAL／WARNING／SUGGESTION 待修項，cancel p95 與單機量測限制如上保留 |

逐 requirement 核對：Detail／R1 的 routing／detail／member replacement 沒有放寬；R2／R3 只減少既有屬性更新的排序副作用；R4 所有 base、guard、registration、resource、coverage、mask 與 failure 邊界不變；R5 actual native stacking、overlap、工具共存與三類 hits 由新增測試和獨立 reference 核對；R6 本次三輪完整樣本、residual、結構計數與慢樣本均保存。42 個既有 scenarios 仍逐項列於上方，新增控制對應 R2／R3／R4／R5，不修改 requirement 或 main specs 來遷就實作。

`openspec validate reduce-dxf-preview-selection-full-redraws --strict` 通過。`openspec-verify-change` 的 completeness／correctness／coherence review 完成；機械證據另存 `implementation-verification.json`，不是把 strict schema validation 當成 implementation correctness。

本次正式檔案範圍僅 `dxf_import/dialog.py`、`tests/test_dxf_preview_local_refresh.py` 與本 change 的 `design.md`／`tasks.md`／`verification.md`，共五檔，無新增正式檔案。1322 檔 baseline 的其他檔案相同；沒有修改其他 active change、main specs、archive、docs、Domain、Solver、schema 或 persistence。舊 B2 與 attribution raw data 均保留。

證據與重現入口皆在 `tmp/selection_zorder_refinement/`：

- `before/dxf_import/`、`baseline.json`：本次修正前 B2 來源快照與正式檔案 SHA baseline。
- `before-refine-1..3.json`、`after-refine-1..3.json` 及同名 logs：三輪全部 300 筆樣本；`runs.json` 保存 BA／AB／BA 與六個 exit=0。
- `analysis.json`／`analyze.py`：分布、每輪中位、restore／raise counts、150 配對一致性與 scope／history hashes audit；p95 同樣使用 nearest-rank。
- `source-audit.json`：受保護 methods 與 guard adoption／fallback AST 比較。
- `regression.py`、`regression.log`、`final-regression.json`：完整 448 項結果與逐 suite counts，265.8 秒。
- `verify.py`／`implementation-verification.json`：task／requirement／scenario coverage、source safety、回歸與歷史檔案完整性核對。

重現時沿用前述 Tcl/Tk 環境；先複製本證據資料夾到另一個 `tmp/` 子目錄，保留 before snapshots，在副本執行 `run.py`、`regression.py`、`analyze.py`／`verify.py`，避免覆寫歷史樣本。產品及測試 import 使用 `-B`，原生量測程序序列執行，不與 GUI regression 並行。

**建議現在可以 archive**，保留 cancel 尾延遲與單機樣本限制。未同步 main specs、未自動 archive；等使用者確認。本 change 的優化在此停止，不再追 qualification、guard、registration 或其他 Preview 路徑。
