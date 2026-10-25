# 工程資訊錯誤提示實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「不變事項」「Out of Scope」及下方「實作前閱讀」。所有核取項目為尚未實作，不將規劃完成當驗證完成。
- **P1 實作前閱讀**：依task group閱讀[design.md](design.md)與[spec.md](specs/engineering-input-error-presentation/spec.md)對應段落。
- **P2 需要時再讀**：[全案驗證主規格](../../../specs/main-project-validation/spec.md)的共用報告／操作範圍、[構件草稿主規格](../../../specs/engineering-member-draft-editing/spec.md)的完整套用／舊錯誤與修改區分、[Jack 主規格](../../../specs/support-jack-configuration/spec.md)的摘要／設定表單及 [斷點主規格](../../../specs/support-required-joints/spec.md)的方向 facts。Solver 搜尋、DXF、匯出可先跳過。

## 實作前閱讀

E1～E6 依序指本案 spec 的六項 Requirement，只是導航代號。整筆套用、Jack 設定改版、斷點方向檢查與本構件／全案驗證分工均已完成，見 proposal「已完成的基礎」。本案從現有程式接入定位與標色，不補做或重新定義上述提交／檢查行為，也不把其他 change 的完成計入本案核取項目。

| Task group | 開始前必讀 |
| --- | --- |
| §1 問題定位資料 | proposal「已完成的基礎」「主要流程」；design D1／D2；E1／E4／E6及現有ParsedEngineeringDraft／ValidationIssue／ScopedReadinessIssue產生點 |
| §2 顏色與欄位對應 | proposal「現況與目標」；design D2／D4；E1／E2／E4 |
| §3 生命週期整合 | proposal「不變事項」；design D3；E3／E5／E6及主規格的整筆守衛／有錯不等於有修改／操作範圍 |
| §4 回歸與完成驗證 | proposal「Out of Scope」「Impact」；design驗證策略／相容性；E1～E6全部scenarios |

## 1. 沿既有驗證提供結構化問題位置

- [x] 1.1 在Application的既有issue／ParsedEngineeringDraft或相容伴隨結果增加可選多位置／field／slot／subfield資料，保留ValidationIssue原五欄建構、field讀取及草稿errors文字tuple；測原severity、message、順序、valid與輸入深度相等，並確認新增metadata不影響草稿是否修改的比較（E1／E6、D1）。
- [x] 1.2 在engineering_draft、ProjectDataValidator、必要的elevation_validation及readiness原產生點附已知位置；測格式、零長四座標、負／超長柱位及托梁、From=To雙欄、端點XY＋圍令、跨構件高程／雙路衝突。方向錯誤直接保留RequiredJointTargetConflict的原槽號／side／目標，測空槽與非位置排序仍標正確槽；不解析中文、不複製Domain規則或改錯誤粒度（E1／E4、D1／D2）。
- [x] 1.3 沿ProjectCheckReport與ScopedReadinessIssue提供顯示adapter，保留operations／member_ids／zoning與blockers判定；測Zoning與TargetJackRegions分別定位、未知位置使用field／區塊／row fallback而不猜槽號，error／warning／readiness分級及操作範圍不變（E1／E2／E6、D1／D2）。

## 2. 主畫面顏色與文字投影

- [x] 2.1 建立小型Presentation欄位registry／problem adapter，接到Main三類詳情、中心高程、現有Jack摘要／設定入口／子視窗及三槽位置／side；以adapter與真Tk測試驗證問題落在正確欄／槽、Jack數量切換後只投影可見目標、全案其他構件不串列，表格保留列提示與既有未套用文字而不逐格繪製（E1／E4、D2）。
- [x] 2.2 增加error紅色、warning/readiness琥珀色樣式及可讀問題區，保留多原因、原操作影響範圍且error優先；測readonly／disabled／focus等狀態不被破壞、無hover也能讀文字、數值關係不被稱為格式錯、長訊息不遮套用／取消按鈕（E2、D2／D4）。
- [x] 2.3 在Windows主題不顯示fieldbackground時提供可見邊框或相鄰色標fallback；以真Tk實際render證據確認Entry、readonly Combobox及Jack／斷點的標示可見，不僅檢查style字串（E2、D4）。

## 3. 草稿、正式報告與標記更新

- [x] 3.1 在member_draft.py與Main接入現有整筆套用失敗／三選守衛／_current_project_check報告，分開草稿與正式問題並綁member identity及版本；測草稿abc不被正式合法值清錯、雙路Jack可逐筆套用但正式基本錯誤仍全案擋計算，未選套用不commit，準備問題不新增套用／保存gate且只擋原操作（E2／E3／E6、D1／D3）。
- [x] 3.2 問題已顯示後於失焦／選單完成／Jack完成設定以原本構件parser無副作用重檢，合併重複事件；測只修一欄只清已解決草稿問題、受影響正式關聯投影撤下並標待正式檢查、其他構件報告保留。不以草稿呼叫全案gate，不額外建可執行snapshot／worker、使用候選cache、搜尋或每鍵全案檢查；正式重檢沿既有check_project唯讀幾何路徑（E3／E5／E6、D3）。
- [x] 3.3 整合取消／成功套用、切換、改名／刪除／排序、專案載入及CAD等外部更新的標記失效；測列號重用、晚到idle回呼及父子視窗版本不能串標，清除只影響本功能標記、不清其他row tags或selection（E5、D2／D3）。
- [x] 3.4 加入狀態保留整合測試，對標記顯示／清除／重檢前後比較input、草稿內容、results、cache、dirty、DXF、snapshot與時間；測未修改的舊零長／越界資料不新增未套用文字或草稿守衛、no-op不宣稱合法、取消後可切換／保存。驗證未改工程規則、歷史成果及Project schema（E3／E6、D1／D3）。

## 4. 回歸、視覺檢查與實作驗證

- [x] 4.1 先執行新增metadata／adapter／生命週期測試，再執行test_project_validation_rules、test_main_project_validation、test_validation_levels／test_validation_levels_gui、test_validation_operation_entries、test_engineering_member_draft*、test_engineering_edit_gui、test_support_jack_settings_gui及導航回歸；記錄命令與結果。驗證基本error仍擋全部、warning不擋、S5準備問題不擋圍令或合法Z2但仍擋相關支撐，覆蓋E1～E6全部scenarios及原valid／gate相容。
- [x] 4.2 執行application／domain boundary tests並在Windows100%／150%縮放檢視紅色／提示色、readonly下拉、disabled side、長中文與多原因、修正後恢復；記錄步驟及實際視覺證據，不以無display跳過當通過。依使用者2026-10-22明確決定，本次接受100%／150% Tk字體比例實際畫面，另記原生DPI僅125%、未切換原生100%／150%的限制（E2／E5、D4）。
- [x] 4.3 實作驗證通過後更新docs/WORKFLOW.md必要的問題顯示／重檢描述；核對無新增Domain／Solver規則、檔案格式、方向對調／群組工具或主題全域變更（proposal Impact／Out of Scope）。
- [x] 4.4 執行本change的OpenSpec嚴格驗證及implementation verification，逐項對照E1～E6、tasks及四個已完成change的相容性，記錄完成證據與限制，再進scope review；本案不重做既有功能的實作驗證或自動封存。

## 規劃重新檢視紀錄（非實作完成證據）

2026-10-22 已對照四個歸檔案、現行主規格與程式，確認剩餘工作是位置metadata、欄位／槽位顏色與標記生命週期。原有分級文字／列色、完整草稿及操作scope不算本案新增完成項目，規劃檢視當時14項均未勾選，實作進度以目前核取項目為準。

本次基線命令：`.\.venv\Scripts\python.exe -m unittest tests.test_validation_levels tests.test_validation_levels_gui tests.test_validation_operation_entries tests.test_main_project_validation tests.test_engineering_member_draft_gui tests.test_support_jack_settings_gui`。結果70項中33項通過、37項GUI測試因缺少可用`init.tcl`跳過；不得當作視覺驗收通過。未新增或執行標色功能測試，實作時依§4重新驗證。

## 實作完成紀錄

2026-10-22 完成14項任務。實作、六項Requirement／16個scenario對照、分階段測試、scope review及視覺證據見 [implementation verification](../../../../tmp/highlight-engineering-input-errors/verification.md)。新加8項Application與17項真Tk測試；主回歸150項通過，追加套件所發現的子視窗分類問題已修正並重跑通過；最後22項定位／架構邊界與3項子設定／no-op測試通過。Tcl/Tk在本機環境可用，實作驗收未以GUI skip作通過。

使用者已明確接受100%／150% Tk字體比例的實際畫面檢查並記錄原生DPI限制；Windows原生125%，未另驗原生100%／150%或跨螢幕DPI。此驗收決定已同步proposal／design／spec，沒有變更工程功能要求。strict validation與文件連結／格式檢查通過，未自動封存。
