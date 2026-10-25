# 工程資訊錯誤定位與顏色設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「驗證事實來源」、D2「分級與位置」、D3「資料版本與更新」。動機見 [proposal.md](proposal.md)「Why」。
- **P1 實作前閱讀**：D4「主題與可讀性」；[spec.md](specs/engineering-input-error-presentation/spec.md) 全部Requirements；tasks「實作前閱讀」。
- **P2 需要時再讀**：Architecture Alignment、相容性及視覺驗證；[構件草稿主規格](../../../specs/engineering-member-draft-editing/spec.md)「套用必須驗證最終完整草稿」「既有資料問題不得冒充未套用修改」、[全案驗證主規格](../../../specs/main-project-validation/spec.md)的共用報告與操作範圍 Requirements。需要追溯時才讀 proposal「已完成的基礎」所連歸檔案；Solver 搜尋、DXF Review 及匯出可以跳過。

## 方案摘要

沿已完成的本構件草稿解析與共用全案報告補齊可選結構化位置，將問題投影到目前構件的欄位／設定區塊。紅色代表既有 error，琥珀色代表 warning 或 readiness（計算準備問題），文字保留原因及受影響操作。報告綁定資料版本，修正與切換後重檢或失效。顏色只屬 Presentation，不改單筆套用、全案基本或計算準備的既有分工與 gate。

## 決策對照

| Decision | 選擇與原因 | 拒絕方案 | 規格／任務 |
| --- | --- | --- | --- |
| D1 | 擴充既有草稿／全案issue位置metadata並保留操作scope | 解析中文訊息、UI重算規則、重建報告 | 「問題必須標示到可辨識的欄位或區塊」「錯誤呈現不得改變工程狀態」；tasks §1 |
| D2 | 多位置與槽位、severity優先級、區塊fallback | 任意把整組欄位標紅、另增錯誤門檻 | 「顏色必須保留問題分級與文字」「關聯問題必須標示所有已知位置」；tasks §1、§2 |
| D3 | 草稿／正式報告分開且綁定版本，依原層級重檢 | 把有錯當有修改、以草稿執行全案gate、每鍵跑Solver | 「提示必須符合目前草稿或正式資料」「修正與切換後不得保留過期標記」；tasks §3 |
| D4 | ttk狀態樣式加可見fallback、文字始終可讀 | 只設底色或hover、重做Treeview逐格繪製 | 顏色與文字Requirement；tasks §2、§4 |

## 現有背景與已完成基礎

2026-10-22 依目前程式確認以下整合點。四個相關 change 已歸檔，清單及追溯入口見 proposal「已完成的基礎」，不再視為待實作依賴。

| 現有來源／介面 | 已完成 | 本案尚缺 |
| --- | --- | --- |
| `engineering_draft.py::parse_engineering_draft`、`ParsedEngineeringDraft` | 本構件格式、零長、柱／托梁範圍等檢查；`errors` 是文字 tuple | 保持原文字契約，另帶可對應欄位／槽位的位置 |
| `project_checks.py::check_project`／`ProjectCheckReport` | 共用 `basic` 與 `preparation`，以 `blockers`／`can_execute` 判定操作 | 將同份結果投影到詳情，不另組一份 gate 報告 |
| `ValidationIssue`、`ScopedReadinessIssue` | 前者有 severity、table、1-based row_index、message、optional field；後者另有 operations／member_ids／zoning | 多欄／跨列／槽位位置；顯示時不得丟掉外層操作範圍 |
| `RequiredJointTargetConflict` | 已有 `slot_index`、位置、side、斷點區域及存在目標 | `ProjectDataValidator` 目前轉成文字與 `RequiredJoints` field，需保留原結構化位置到畫面 |
| `presentation/member_draft.py` 與 Main | 草稿套用／取消／三選守衛、未修改判定、錯誤文字及全案 error 列色 | 欄位標色、報告暫存與版本失效；保留未套用列文字 |
| Jack 摘要與子視窗 | 單一入口、條件式目標欄、完成設定只回母層草稿 | 把問題標到現有摘要／入口及可見目標欄，不重做表單 |

本構件解析不檢查 partner 一致性、跨構件引用／高程、目標存在性或斷點方向；這些沿現行全案基本／計算準備分工。基本 error 阻擋四種自動計算，warning 不阻擋，readiness 只阻擋所屬操作與目標。不得復活逐欄提交或以標色改變上述邊界。

## 目標與非目標

只補問題位置、可見顏色及清除更新。保持valid、原message順序及gate不變；不增即時全案求解、不改預覽圖、不畫表格儲存格、不提供修正按鈕。新位置metadata僅是顯示資料，不成為工程事實來源。

## 設計決策

### D1：驗證事實來源

在既有 `ValidationIssue`、`ParsedEngineeringDraft` 或相容伴隨結果中增加 optional immutable locations（table、row identity／當次 row index、field、optional 槽號／subfield）與必要的 source-kind／stable code。新欄位具 default，保留 `ValidationIssue` 既有五欄建構與 field 讀取、`ParsedEngineeringDraft.errors` 的文字 tuple 及 valid 語意。草稿是否修改目前會比較解析內容與 errors；不能讓純顯示 metadata 使未改草稿變成已修改。精確類型命名是 Implementation Choice，不建立一套平行 validator。

既有 validator 在產生 issue 當下附位置；編輯 parser 用同一輕量位置表示。正式問題從 `ProjectCheckReport.basic`／`preparation` 取得，adapter 保留 `ScopedReadinessIssue` 的 operations、member_ids、zoning 與 scope_label，不只取內層 issue 後遺失適用範圍。單筆、全案及 readiness 各沿原分級，不重寫 `blockers` 的判定。

多欄或跨構件問題在原判斷處列出涉及位置，不以 message 正則猜測。斷點方向衝突在 `ProjectDataValidator` 消費 `RequiredJointTargetConflict` 時保留既有槽號／side／目標事實；不能從已格式化中文還原。其他舊 issue 沒有 metadata 時用 field 或 row／區塊 fallback；可在原產生點取得的槽位需補傳，未知者不捏造。保留原錯誤順序與彙整粒度，不為定位把一筆原錯誤拆成多筆工程判定。

Application 保持問題事實 single source of truth，Presentation 只消費。對比擴充前後原可觀察 report 的 severity、message、順序、valid、操作 scope／blockers 及輸入深度相等，證明只是 metadata；新增位置不要求整個 dataclass 與舊物件完全相等。

### D2：分級與位置

建立小型Presentation adapter，將位置映射至實際Entry、readonly Combobox、Jack摘要／設定入口、Jack子表單目標，以及RequiredJoints三槽位置／side。以可見欄位registry管理，不能把field label當定位key。

error紅色、warning/readiness琥珀色；同一位置error優先，但文字列全部保留。From=To標兩個選單；連接錯誤標指定端的waler及XY；高程不同標關係兩端的高程與必要引用；雙路不一致標兩row對應欄位；斷點方向衝突標該槽位置／side及Jack目標摘要，進子表單可見問題。不是新增群組操作，也不把相關欄位都描述成格式錯。

零長標相關四座標並說明其關係，柱／托梁越界標原位置欄位；不把合法數字描述為格式錯。雙路 partner 契約標為正式全案問題，不新增本構件套用拒絕。Zoning 定位到「分區」，TargetJackRegions 定位到千斤頂摘要／目標欄，不能因中文名稱接近而互標。子視窗數量切換後僅對可見目標欄重新投影；目標槽位不成為永久 Jack 身份。

保留全案表格列標記並新增warning列樣式；不自行繪製每格。原 `_clear_error_tags` 不得清掉與本功能無關的row tags／selection。詳情切換時由當前有效報告重新投影，而非直接沿用前列widget狀態。無精確位置者顯示已知區塊及文字fallback；材料／庫存留在原介面，不納入新工程詳情。

### D3：資料版本與更新

Presentation 保存兩類暫存：目前 active draft 的本構件問題、針對正式 Project 的 `ProjectCheckReport` 與位置投影。報告綁 table＋member identity＋必要的 baseline/revision 或內容簽章，草稿沿既有 `MemberDraft.version`；1-based issue row 轉 0-based widget index 只能在同一資料快照中轉一次。遇到 ID 改名／移位／刪除／CAD 更新，丟棄受影響報告並重檢，不把舊 row index 當永久 ID。

首次按套用／驗證／既有求解前檢查顯示來源當次可確定的問題，避免新增每次輸入都做全案檢查的成本。套用失敗接 `parse_engineering_draft` 的本構件結果；全案／計算前沿已完成的三選守衛與 `_current_project_check` 取得正式報告，不能以顯示目的重新制定 gate。

問題已顯示後，FocusOut／ComboboxSelected／Jack 完成設定觸發原本構件草稿驗證（必要時 after_idle 合併），只更新顏色／文字，不提交。正式報告仍綁正式快照；草稿值與報告位置相關的事實已不同時，受影響的正式結論不畫成草稿錯誤，該部分標示尚待套用後正式檢查。不得將草稿代入 `check_project` 或執行全案關係／準備規則來增加草稿套用錯誤。仍相符且來源未變的正式問題可繼續標為「已套用資料問題」，其他構件的有效標記保留。

正式報告重檢重用原 `check_project` 路徑；其 readiness 已使用既有唯讀幾何輸入整理，不以「禁止所有 builder」阻止此路徑，也不新增另一份 builder 結果作工程真相。標色與草稿重檢不額外建立可執行 Solver snapshot／worker、不使用候選 cache、不執行候選搜尋或材料算術可達性試算；原計算入口仍按原政策執行最終 preflight。

成功修正只清掉已解決位置；仍有問題的其他欄／構件保留。取消草稿回到目前正式報告；成功套用後舊draft report失效，正式報告重新驗證或標待檢查；guard選留在編輯不清掉有效草稿錯誤。任何async／idle回呼先比對draft generation與構件身份，舊結果不能畫到新選取。

問題狀態不得參與是否修改的判斷。未修改的舊零長／越界資料可呈現正式問題，但不新增「未套用」列文字、project dirty 或離開守衛；取消後仍能檢視／保存原正式資料。no-op 沿原文字說明，不能因沒有修改或顏色消失宣稱工程驗證通過。

### D4：主題與可讀性

集中定義正常／error／warning的ttk style或相鄰狀態標記，不修改全域widget預設樣式。Entry與Combobox的readonly、disabled、focus狀態保持；Windows主題可能忽略fieldbackground，因此在欄位容器邊框或相鄰色條補可見fallback。Jack摘要需有明顯紅／琥珀提示並能開啟原子表單，文字說明不藏在hover。

目前構件的問題區可按欄位列出多個原因、換行並可捲動；標籤包含錯誤／警告／求解準備及草稿／已套用資料，不只用色碼。套用／取消保持可達，不以新增modal取代欄位定位。100%／150%縮放與長中文訊息做真Tk視覺驗證；不額外引入第三方theme依賴。

## Architecture Alignment

沿用Presentation→Application→Domain。Application提供驗證facts與位置，Presentation負責色彩、索引快照投影及生命週期；Domain與Algorithms不依賴widgets、不改規則。Infrastructure及Project schema不保存顏色、issue cache或草稿。限定調整既有issue產生點與主畫面，不能因metadata順便重構全部驗證系統。

## 相容性與遷移

四案已完成的交易、離開守衛、Jack 母子草稿與 no-op 政策保持。`ValidationIssue`／草稿結果擴充採 default optional 欄位，既有 API／文字輸出／tests 維持相容；`ProjectCheckReport`／`ScopedReadinessIssue` 保留操作判定與 scope。無新 Project 版本或 migration；歷史資料與成果照原流程讀取。全案驗證成功與失敗條件均不因顏色改變。實作完成後更新必要 Workflow 顯示說明，現在不先改長期 truth。回退本案只移除 metadata 消費及樣式，不改資料。

## 風險與取捨

- [issue目前沒有欄位或槽位] → 在原失敗點補metadata，無法定位用區塊fallback，禁止字串猜測。
- [顏色暗示新的拒絕範圍] → 保留 severity 與受影響操作；基本 error 仍全案阻擋、warning 不阻擋、readiness 只阻擋原操作，不增套用／保存 gate。
- [舊錯誤被當成新修改] → 問題暫存不影響 `_member_draft_modified`，回歸未改非法值、取消與 no-op 流程。
- [草稿與正式報告互相污染] → 分開保存並比對identity／generation，外部更新及切換測試覆蓋。
- [Windows readonly樣式不顯示] → 實際render檢查fallback及縮放，不只assert style名稱。
- [自動重檢成本] → 合併少量編輯事件，限定唯讀驗證；禁止Solver／候選計算及每鍵完整全案執行。

## 驗證策略

先跑 issue metadata／adapter 單元測試與原 parser／validator／scoped report 輸出相容測試，再測草稿／正式／readiness 的整合及部分標記清除。涵蓋零長／位置範圍、原槽號傳遞、雙路逐筆修改、舊錯誤不冒充修改，以及支撐準備問題不擋圍令／其他分區的操作矩陣。真 Tk 涵蓋 Entry、readonly Combobox、Jack 子視窗、三槽 side、長訊息、兩種縮放與問題恢復；記錄可重現步驟及實際視覺證據。最後執行 `test_validation_levels*`、`test_validation_operation_entries`、主畫面 validation／engineering draft／edit／Jack／navigation 與 boundary 回歸，對照所有 spec scenarios 及已完成四案的相容性。

此次規劃檢視基線為 70 項測試中 33 項通過、37 項 GUI 測試因找不到 `init.tcl` 跳過；不代表 GUI 或標色已驗證。實作時須在可用的 Tcl／Tk 環境完成真 Tk 與 Windows 100%／150% 視覺驗收，不能將 skip 當通過。

### 本次視覺驗收決定

實作時確認 Tcl／Tk 可在本機執行環境使用，真 Tk 測試已實際執行。2026-10-22 使用者明確接受以 Windows `vista` 原生主題下的 100%／150% Tk 字體比例實際截圖作本次驗收，並記錄原生 DPI 限制。測試螢幕只有 120 DPI（125%），未切換 Windows 全域設定，也不宣稱已完成原生 100%／150% 或跨螢幕 DPI 驗收；此為本次驗收範圍的已確認例外，不修改功能行為要求。
