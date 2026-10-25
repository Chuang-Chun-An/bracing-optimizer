# 工程資訊整筆套用設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「唯一草稿與正式資料」、D2「完整草稿驗證」、D3「一次提交與過時檢查」。動機見 [proposal.md](proposal.md)「Why」。
- **P1 實作前閱讀**：先確認 tasks §0 的前置已 apply／sync／archive，再讀 D4「全部輸入入口」及 D5「離開守衛」；各 Decision 的規格／任務對照見下表。
- **P2 需要時再讀**：相容性、驗證策略及風險；主規格 engineering-input-change-impact 的效果推導／rebase。Solver 搜尋、DXF recognition 與另案標色可跳過。

## 方案摘要

Main 保存單一當前構件的原始輸入草稿，widget只編輯這份草稿；Application 將完整草稿解析成 proposed row＋高程並一次驗證，再交既有 EngineeringInputEditing 及 runtime outcome 交易。成功才更新 Project、成果與正式預覽。原「套用斷點」移除；Jack子表單改為完成設定後帶回父草稿。單一離開守衛阻止任何入口遺漏草稿。

## 決策對照

| Decision | 選擇與原因 | 拒絕方案 | 對應 spec／task |
| --- | --- | --- | --- |
| D1 | 單一構件草稿，明確套用，避免每欄成為正式狀態 | 每個欄位各存一份獨立草稿 | 新 capability「工程欄位必須共用單筆草稿」；tasks §1、§3 |
| D2 | 完整解析後以新欄位互驗，維持原編輯層gate | 套用時逐欄呼叫舊commit；強制全案可求解 | 「套用必須驗證最終完整草稿」；tasks §1、§2 |
| D3 | 重用既有交易，基準從開始編輯保存 | 按套用才擷取expected row；UI自行清成果 | 「整筆套用必須保留既有原子交易」及影響delta；tasks §2 |
| D4 | inline、Jack、斷點、高程進同一草稿 | 保留子設定直接提交；新增方向工具 | 「子設定與表格編輯不得繞過整筆草稿」「整筆編輯不得隱含轉換工程方向或其他構件」及Jack／斷點delta；tasks §3 |
| D5 | 單一守衛提供套用／放棄／留在編輯 | 失焦自動套用、靜默保存舊值或無提示丟草稿 | 「離開或使用工程資料前必須處理未套用草稿」及驗證delta；tasks §4 |

## 現有背景與已確認限制

- `main.py` 的 `_commit_strut_detail_field`、`_commit_geometry_detail_field` 與 `_complete_cell_edit` 經 `_commit_project_field_edit` 逐欄提交，綁有 Return／FocusOut／ComboboxSelected。
- `_validate_strut_detail_value` 與 `_validate_geometry_detail_value` 以目前正式row的另一端檢查兩端相同，造成S5交換途中卡住。這是已觀察程式邏輯，沒有做本次實作或live修改。
- `_commit_required_joint_settings` 及 `_commit_strut_jack_settings` 各直接提交完整子設定；高程 `_commit_member_center_elevation` 也獨立提交。
- `_commit_engineering_row` 已經接受完整 proposed row及optional elevation，並共用效果摘要、確認期間重建、snapshot barrier、runtime outcome及projection-stale。主要缺口是呼叫入口及baseline時機，不需另建成果交易系統。
- `_complete_active_edit_before_save` 目前自動收尾一般欄位／高程；Jack／斷點則不自動套用。此操作契約由本案delta明確替換，不能只新增套用按鈕而保留舊自動commit。
- `stage_support_required_joints` 依傳入row長度驗證；應傳入整筆新草稿，避免把舊幾何當新設定的依據。既有active `validate-support-jack-side-targets` 的方向規則不更動。

### R1 前置與主規格唯讀確認（2026-10-20）

| 前置 | Apply 證據 | Archive／Sync 狀態 |
| --- | --- | --- |
| polish-support-jack-settings | archived tasks 14/14；Main Jack設定與驗證紀錄已存在 | 已封存於 `../archive/2026-10-20-polish-support-jack-settings/`；4項delta與目前主規格逐條內容相同；development history有同步／封存紀錄 |
| scope-engineering-result-invalidation | archived tasks 34/34；`EngineeringInputEditing`、`stage_result_changes`、Main確認重建均已實作 | 已封存於 `../archive/2026-10-18-scope-engineering-result-invalidation/`；5個capability共26項delta Requirement內容均與目前主規格相同；history有同步／封存紀錄 |
| enforce-same-elevation-connections | archived tasks 41/41；`application/elevation_validation.py` 的關聯／全案高程檢查等已存在 | 已封存於 `../archive/2026-10-19-enforce-same-elevation-connections/`；history記錄6個capability同步（新增19、修改5、移除2）。兩項REMOVED在主規格缺席是正確結果，部分條文之後由已封存的來源高程／復原change修訂；不把這些後續差異誤判為未同步 |
| validate-support-jack-side-targets | active tasks 17/17；`domain/support_required_joints.py::validate_required_joint_target_directions`、共用validator及自動預檢已存在 | **尚未sync／archive**；仍在 `../validate-support-jack-side-targets/`，main-project-validation及support-required-joints共6項新增Requirement均尚未進主規格 |

上列「已apply」依tasks／實作路徑及既有驗證紀錄確認，不表示本次重跑全部功能回歸。最後一案紀錄有既存DXF `mappingproxy` baseline error與環境skip，本次不替它解除或重新宣稱全綠。先讓該案完成同步、主規格驗證及依原政策封存，再執行本案tasks §0；順序見proposal Impact。這不阻止本次純artifact修訂。

本change目前全部9項MODIFIED Requirement標題均存在於對應主規格（本次沒有改標題）：

| Capability | Requirement | 核對 |
| --- | --- | --- |
| engineering-input-change-impact | 先驗證完整修改並識別無變更 | 存在 |
| main-project-validation | 驗證前完成一般編輯 | 存在 |
| main-window-project-controls | File 選單與快捷鍵必須使用相同命令 | 存在 |
| support-jack-configuration | 主畫面必須以摘要提供單一千斤頂設定入口 | 存在 |
| support-jack-configuration | 設定表單必須依數量顯示完整目標欄位 | 存在 |
| support-jack-configuration | 設定互動必須保留完整套用與原正式資料 | 存在 |
| support-jack-configuration | 設定介面必須具備一致版面與鍵盤操作 | 存在 |
| support-required-joints | 主畫面每支支撐可設定三組斷點 | 存在 |
| unsaved-changes-navigation-guard | Clean Project 必須直接執行 navigation | 存在 |

既有交易code path：`EngineeringInputEditing.plan()`檢查expected row／高程、建立副本與差異，`prepare()`呼叫`engineering_result_changes.stage_result_changes()`；`main.py::_commit_engineering_row()`的while迴圈每次重讀目前Project／results並重新prepare，確認後以confirmation_token比對、continue回到重建。無關visibility變化保留、相關新布局改變token則再確認；改過的目標row由原request判stale。這些已存在，不是本案要重新建立的功能；本案只把baseline改為草稿建立時並整合完整輸入。

### R2 雙路單筆修改唯讀確認（2026-10-20）

使用記憶體中三支Strut（S2a／S2b同屬G2，S3獨立），兩端圍令同高程、長度20000、柱位5000／10000／15000，S2a／S2b初始均`1/[2]`。`ProjectDataValidator.valid=True`且`SupportInputBuilder.build_zone()`成功，確認初始群組合法且有第4區。沒有寫Project、production或test檔；Main採既有無GUIfixture，成果確認模擬接受、畫面刷新使用stub，不冒稱live Tk測試。

| 單改S2a | Local staging | EngineeringInputEditing plan／prepare（空成果及既有成果） | `_commit_engineering_row` | 後續全案驗證 |
| --- | --- | --- | --- | --- |
| Jack由1/[2]→2/[2,4]，G2不變 | `stage_support_jack_configuration`接受；`_commit_strut_jack_settings`也成功 | 接受 | committed，確認1次 | 兩lane各定位Jack設定不一致，Solver input拒絕；S2b也改2/[2,4]後該錯誤解除且builder成功 |
| ColumnPositions→4500,10000,15000 | 既有位置格式／完整row staging接受 | 接受 | committed，確認1次 | 此筆無基本錯誤；不同raw柱位不等於群組不合法，仍沿既有共同有效柱位聯集 |
| RequiredJoints槽1→4500/any，另兩槽空白 | `stage_support_required_joints`接受 | 接受 | committed，確認1次 | 此筆無基本錯誤；兩lane的own斷點可不同，後續材料／共同布局檢查照舊 |

三項皆保留S2b工程row，既有S2a／S2b支撐成果一同納入清除。code path：`project_data.stage_support_jack_configuration`／`stage_support_required_joints`→`main._commit_engineering_row`→`EngineeringInputEditing.plan/prepare`→`engineering_result_changes.stage_result_changes`。`engineering_facts.support_layout_facts`／`support_search_facts`內部呼叫builder做事實比較，partner不一致時以`UnknownFacts`處理，**不**作為編輯拒絕；修改前後的`shared_closure`擴大成果effects，再僅對保留成果做contract驗證。`solver_input_builder._build_configs`中的Jack一致性檢查及`ProjectDataValidator`群組檢查保留在原層級。

另以同一記憶體流程核對逐筆清空群組：第一支可prepare，剩一lane時全案validator／builder拒絕；第二支清空後群組錯誤解除。以上只證明輸入／提交與群組gate，不保證修改後一定有材料解。R2未發現編輯層拒絕，故不新增移除partner檢查的實作範圍或task；新草稿validator須保持此容許。

## 目標與非目標

目標是改變使用者一次修改的交易單位，保持既有資料／結果責任。單一構件草稿不等於批次交易；對雙路另一lane的局部成果effects仍沿既有規則處理，但不替使用者改另一row的工程設定；使用者明確改ID所需的既有身份／引用同步為例外。兩個ID互換、方向轉換、undo、任意多筆草稿與持久化草稿均不設計。

## 設計決策

### D1：唯一草稿與正式資料

Presentation保存一個active edit session：table、穩定構件身份、建立時row及高程baseline、相關版本、目前raw values、子設定值、modified／submitting狀態。row index只是定位提示，不是身份；同一列被換人或重新排序時必須重定位並核對，無法唯一匹配即拒絕。

raw values保留非數字等尚未合法的輸入；widget的StringVar及session必須透過同一讀寫入口保持一致，不讓兩份草稿各自生長。解析出的typed proposed data只在驗證／提交當下建立，不成為另一份長期truth。Jack子視窗可保存局部副本，但只有完成設定才更新父草稿；取消不動父草稿。

`ProjectDataModel`（含member_elevations）、`ProjectResultModel`及runtime caches仍是正式truth。草稿不觸碰這些state；Project dirty只代表已套用但未存檔變更，另用「尚未套用」顯示草稿，不擅自改dirty語意。正式preview／material summary／export仍讀正式資料。顏色與定位由下一案補上，本案先有完整可讀文字。

### D2：完整草稿驗證

在Application建立小型、無GUI依賴的草稿解析／編輯驗證入口，重用現有parser及具名規則；Presentation只收集值。流程為raw全欄解析→組成proposed row→Jack／RequiredJoints完整設定正規化→基於最終row跨欄檢查→取得可提交資料或問題集合。

將目前local field checks逐步委派給此入口，不將 `ProjectDataValidator.validate` 全案結果改成編輯套用gate。ID空白／重複、finite numeric及From／To相同等既有編輯拒絕條件保留；缺資料、新建未完成row、Zoning方向與可達性等原可保存情境仍保留。針對未改動的既有缺漏保留原編輯容許，不能全欄解析時順便新增必填；真正變更欄位及其最終關聯使用既有檢查。空白高程沿現有parser的no-op／未設定語意，不能隱含清值；同筆ID改名＋高程以既有身份轉移政策原子採用。

**雙路逐筆修改邊界**：單筆套用只檢查本構件的完整輸入及其內部格式／範圍，不把雙路成員數、兩lane的JackCount／TargetJackRegions共同契約、共同有效柱位／必要斷點等共同布局資格當作編輯層gate；既有ID唯一性、stale與交易一致性保護仍保留。可先解除一支，或先把S2a改成2/[2,4]再改S2b；中間的不完整／不一致由既有全案驗證／計算回報並阻擋計算，不能阻擋接著編輯另一支。不同raw ColumnPositions與own RequiredJoints本來就不必逐字相等，沿既有柱位聯集與own槽位語意，禁止新加相等規則。

解除或修改一支時，原雙路相關成果依修改前後的shared closure一起納入影響確認／清除；只改目標row，不自動同步另一lane的工程欄位。例外是使用者明確ID改名所要求的既有身份／引用同步，詳R6；它不屬隱含群組修改。

斷點range用本次解析後新幾何的L_nom；上游非法時只回報可確定的格式問題，不補假長度或報衍生越界。支撐方向、Jack targets等完整工程檢查仍由既有全案基本／readiness／求解檢查負責。本案輸出至少保留對應欄位的文字原因，不提前實作下一案的多位置視覺metadata。

### D3：一次提交與過時檢查

完整資料交 `EngineeringInputEditing` 建立原有 `EngineeringEditRequest`。調整Main交易入口，讓它接受active session建立時的expected row／elevation／identity，而非按套用時才copy目前row。提交前及成果確認迴圈都檢查同一baseline；相關正式輸入或來源條件已變則stale，保留草稿並提示重新載入，不做自動merge欄位。無關結果／visibility更新維持既有rebase，效果token變化才重新確認。

原效果推導、已追蹤輔助條件重建、rename、DXF binding、snapshot barrier及plain-reference commit沿既有程式。高程及row一起放進同一outcome，禁止先提交高程再提交row；子設定也不能預先清成果。成功重設baseline／草稿；失敗／確認取消保留raw輸入，no-op重設為乾淨。投影失敗保留完整新正式state並標projection_stale。

與CAD／DXF等外部流程的整合只需讓目前session正確失效／守衛，不改其辨識、ACK或持久化交易。

### D4：全部輸入入口

- 詳情一般欄位、高程、三槽及side的失焦／選取事件只同步草稿；Enter不commit、Esc不局部回滾正式state，畫面說明改為使用整筆取消修改。
- 取消原套用斷點command及可見按鈕；三槽保留既有版面／側別停用規則，清空槽位在草稿內一起清回any。
- 保留Jack小視窗避免重做表單；「完成設定」驗證數量與所有目標，canonicalize後帶回父草稿。依數量顯隱、反序與重複語意不變，子Enter只完成設定，Esc只取消子視窗。
- 表格一般編輯結束時寫入active session並刷新詳情，Project表格值維持正式值；**該列本身**須持續具有可見的「未套用」文字、圖示或等價標記，不可只在詳情或短暫status顯示。標記不依賴下一案錯誤標色；套用成功／no-op／取消後清除、失敗保留，切換列不得串標。Jack欄雙擊同一路徑。
- 套用／取消操作列放在detail可達位置，100%／150%縮放、長內容捲動仍可操作。本案不建立錯誤顏色系統。

手動調整座標不等於自動方向對調；不推導station／side鏡射。原已追蹤來源的重建是既有Application行為，不在UI複製。

### D5：離開守衛

提供單一 `resolve_pending_engineering_draft(intent)` 類型入口（名稱為實作建議），供樹列選取、工程頁籤、資料增刪／排序、DXF採用、專案切換／關閉、save／save-as、validate及四類求解入口呼叫；只在草稿確實改變時提示。三種結果為apply-and-continue、discard-and-continue、stay；先完成子表單，禁止以focusout隱式提交。

草稿守衛開啟時的預設按鈕（Enter）為「套用後繼續」，Esc為「留在編輯」。保留三種明確操作；Enter觸發的套用仍完整驗證並遵守成果影響確認，不可繞過或誤觸放棄。這只定義草稿守衛鍵盤行為，不改Jack子視窗或既有成果確認視窗的預設操作。

套用後還需寫檔、既有dirty守衛與原操作gate，不當成save成功。Open仍先取得有效目標，取消選擇不得引發草稿放棄／套用或dirty守衛；固定目標後依序草稿守衛→既有dirty守衛→load。clean直接導航條件以草稿處理後的正式dirty為準。驗證／求解先完成此守衛再讀正式資料或register snapshot；取消／invalid／stale不顯示舊值驗證成功，也不開始worker。選擇明確放棄才可以舊正式值繼續。guard設reentrancy保護，恢復選取／頁籤不重新觸發無窮提示。export仍讀正式結果；若原流程會取工程資料或離開目前編輯，也先用同一守衛。

## Architecture Alignment

本案沿用分層。Presentation→Application→Domain，Infrastructure不接收widget或草稿UI state。Presentation管理raw draft與操作守衛，Application負責解析、驗證及工程修改交易，Domain／Algorithms工程計算不變。不新增UI依賴到Application、不把效果推導複製進Main、不藉機拆整個main.py。

## 相容性與遷移

- 操作行為明確變更：逐欄立即儲存／舊子套用／驗證自動收尾由本案delta替換。既有單元測試需按新需求改測草稿，再測按套用正式採用，不能單純刪測試。
- 既有Project schema4、Jack canonical multiset、三槽形狀及高程格式不變，不做migration、不改範例Project。
- 材料／庫存、成果Editor、DXF Review及CAD事件原有流程不改；僅在與Main工程草稿相遇的邊界使用守衛／stale。
- 實作完成後更新Workflow，若增加Application草稿驗證owner則更新Architecture相應段落；現在不提前改長期truth。回退實作只撤UI／Application新草稿流程，不轉資料格式。

## 風險與取捨

- [遺留FocusOut或inline直接commit] → 列出所有入口並用真Tk測試驗證raw改動不觸發交易。
- [套用意外加入全案合法性門檻] → 保留暫時無效分區／未完成資料的既有測試，新增final-draft跨欄case。
- [切換頁籤重入／草稿串列] → 身份＋baseline與單一guard，切換取消、排序及外部更新分別測。
- [舊local驗證比較錯row] → 對調案例用最終草稿，測任意輸入次序及失敗零部分提交。
- [整筆修改仍不保證工程語意正確] → 本案只保證原子提交；不鏡射station或提供自動修正，讓既有驗證報告最終問題。

## 驗證策略

最接近的Application草稿／工程交易測試先行，接著真Tk測一般／inline／Jack／斷點／高程同改、S5手動交換、no-op、取消、同筆外部更新、成果effects、投影失敗及所有操作守衛；擴至既有project editing／validation／navigation／solver entry tests及boundary tests。無Solver core改動時不重跑性能／調參實驗。完整新功能與相關回歸通過後對照全部delta／tasks及proposal scope，再進實作完成Review。
