# 工程資訊整筆套用實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「不變事項」「Out of Scope」及下方「實作前閱讀」。本文件是未實作清單，規劃完成不代表功能完成。
- **P1 實作前閱讀**：依task group只讀對應[design.md](design.md) Decision及spec Requirement。
- **P2 需要時再讀**：主規格的成果effects／rebase與state transaction契約；Solver搜尋、DXF recognition、匯出及下一案標色可以跳過。

## 實作前閱讀

以下R1～R6依序指[engineering-member-draft-editing](specs/engineering-member-draft-editing/spec.md)的六項Requirement，代號只供導航。既有規格delta簡稱I＝engineering-input-change-impact，V＝main-project-validation，J＝support-jack-configuration，B＝support-required-joints，F＝main-window-project-controls，N＝unsaved-changes-navigation-guard。

| Task group | 開始前必讀 |
| --- | --- |
| §0 前置檢查 | proposal Impact「前置唯讀確認」「實作與封存順序」；design「R1 前置與主規格唯讀確認」「R2 雙路單筆修改唯讀確認」 |
| §1 完整草稿解析 | proposal「主要流程」；design D1／D2；R1／R2及I |
| §2 原子套用交易 | proposal「不變事項」；design D3／Architecture Alignment；R3、I及主規格成果影響／確認重建 |
| §3 主畫面整合 | proposal「現況與目標」；design D1／D4；R1／R4／R6、J全部及B |
| §4 操作守衛 | proposal「主要流程」；design D5；R5、V／F／N及既有navigation guard |
| §5 回歸與完成驗證 | proposal「Out of Scope」「Impact」；design相容性／驗證策略；全部R及六份delta |

## 0. 實作前置檢查（未完成即停止）

- [x] 0.1 在任何production／tests實作前，唯讀重查polish-support-jack-settings、scope-engineering-result-invalidation、enforce-same-elevation-connections、validate-support-jack-side-targets的apply／sync／archive證據；依design R1目前最後一案只有apply 17/17，尚未sync／archive，須先於該案完成主規格同步、驗證及既有政策的封存，再回本案繼續。任一前置未完成 SHALL 停止tasks §1～§5，不自行封存、同步或修改其他change；本次純artifact修訂不受此實作gate阻止。
- [x] 0.2 前置完成後逐條核對目前9項MODIFIED Requirement標題及所依據的Jack／高程／成果交易契約仍符合主規格，重新確認design R2三種單lane修改的實際路徑；以核對清單與記憶體probe結果作證，發現差異先回報並修訂artifacts，不擅改Domain或移除Solver gate。

## 1. 完整構件草稿與編輯驗證

- [x] 1.1 於Application建立無GUI依賴的完整草稿解析／驗證入口，重用現有欄位parser、Jack canonicalization及三槽驗證；以Application測試驗證R2的最終From／To比較、finite值、ID唯一性與非法輸入整筆拒絕，原Project深度相等（D2、I）。
- [x] 1.2 將新座標／高程／Jack／斷點解析成同次proposed data；測原L=10000→新L=8000配新r=7000成功、r=9000失敗、上游座標非法不產生假越界、空白高程沿原語意、未完成row可逐步補完及暫時無效分區不新增gate。補Application測試：a.S1／S2同屬G1，先清空S1群組允許套用，validator／計算因成員不足拒絕，再清空S2後解除；b.合法四區雙路S2a／S2b初始均1/[2]，先只改S2a為2/[2,4]且群組不變，允許套用、全案／計算拒絕不一致，再改S2b相同後解除。兩情境均驗證原雙路成果沿shared closure處理、partner工程row不自動改寫；另保留單lane柱位／own斷點可不同，不新增partner相等gate（R2、D2及R2唯讀確認）。
- [x] 1.3 在Presentation建立單一active member draft與baseline生命週期，widget／inline使用共同raw values入口；測raw非法值保留、乾淨／modified轉換、取消載入目前正式值與草稿不改dirty／results／cache／DXF／snapshot（R1、D1）。

## 2. 整筆套用與既有工程交易

- [x] 2.1 調整Main工程提交入口以接受草稿建立時expected row／elevation／identity，重用EngineeringInputEditing及現有runtime outcome原子採用；工程交易測試涵蓋同次row＋高程＋Jack＋斷點，一次套用無外部變動只確認一次。增加WalerID明確改名＋其他工程欄位同筆套用的交易測試，驗證Strut／Brace的FromWaler／ToWaler及既有成果／高程引用同次同步，effects只來自實際其他欄位；取消／stale不部分改名或轉移（R3／R6、I、D3）。
- [x] 2.2 增加或調整工程交易測試，驗證非法／取消確認／no-op不清成果cache或改dirty；same-member CAD更新、刪除／列重用拒絕stale；無關visibility／results更新保留，effects token改變依原規則重確認（R3、D3）。
- [x] 2.3 驗證成功後更新baseline、草稿及正式projection；以既有projection-failure測試確認commit後顯示失敗保留完整新state並標projection_stale，snapshot／cache及DXF效果仍只由既有交易處理（R3、D3）。

## 3. 詳情、表格及子設定整合

- [x] 3.1 改Main圍令／支撐／斜撐詳情及高程為草稿輸入，加入「套用」「取消修改」及尚未套用狀態；真Tk測Return／Tab／FocusOut／選單均不提交，按套用才完整採用（R1、D1／D4）。
- [x] 3.2 移除「套用斷點」按鈕及所有獨立提交路徑，三槽／side改讀寫父草稿，清空位置同步清side；真Tk測新長度＋新斷點一起套用、非法保留整筆、取消恢復整筆及無舊按鈕（R4、B、D4）。
- [x] 3.3 將Jack子視窗主要操作改「完成設定」，初值讀父草稿、canonical完整驗證後只帶回父草稿，摘要標示尚未套用；更新test_support_jack_settings_gui.py驗證重複／反序、第二欄顯隱與留白、重開保留父草稿、Esc／取消子視窗不丟父草稿其他修改（R4、J、D4）。
- [x] 3.4 將工程inline及Jack表格雙擊導向相同active草稿，非工程材料／庫存入口沿舊行為；測結束cell editor不commit、詳情保留草稿、表格／正式預覽仍用正式資料、切換列不能串改。真Tk驗證該列本身有持續可見未套用標記，不依賴下一案錯誤顏色；成功／no-op／取消清除，失敗保留，切換不串標。新增一個真Tk雙路逐筆修改測試（可用subtests覆蓋R2情境a／b）：先改一lane可整筆套用，validator阻擋計算，再編輯另一lane後對應群組問題解除，全程不自動同步partner（R2／R4、D2／D4）。
- [x] 3.5 使用Y05既有S5資料的唯讀複本或最小等價fixture，驗證手動依不同順序輸入W6→W5改W5→W6與XY後成功整筆套用；測station／side不自動鏡射、不修改其他構件的工程設定（明確ID改名所需既有ID／引用同步為例外，含Strut／Brace的FromWaler／ToWaler），介面未新增對調／群組工具（R2／R6、D4）。

## 4. 未套用草稿與操作守衛

- [x] 4.1 建立單一草稿處理入口並接到構件／工程頁籤切換、資料增刪／排序及DXF採用等會替換工程資料的動作；測套用／放棄／留在編輯三分支、guard重入、取消恢復選取、子表單未完成不遺失輸入，乾淨草稿不提示。新增真Tk鍵盤測試：守衛初始Enter預設套用後繼續，非法／成果確認取消則停止原操作；Esc等同留在編輯且保留目標與草稿，不套用或放棄，不改其他dialog原鍵盤契約（R5、D5）。
- [x] 4.2 取代save／save-as及validate／各Solver入口的工程逐欄收尾，保留非工程active editor流程；測選單與快捷鍵一致、非法或取消不呼叫persistence／builder／snapshot／worker，明確放棄才用正式值繼續，Jack／斷點不分開自動提交（R5、V／F、D5）。
- [x] 4.3 整合New／Open／關閉的草稿守衛與既有dirty守衛，維持Open先選有效目標；測取消目標不改草稿、原clean但有草稿不能直接跳過、套用後dirty仍須既有Save／Discard／Cancel、Save失敗／Save As取消不回滾已套用資料（R5、N／F、D5）。

## 5. 回歸、文件與實作驗證

- [x] 5.1 先執行最接近的新增草稿及工程交易測試，再執行test_main_project_editing、test_engineering_edit_gui、test_support_jack_settings_gui、test_main_project_validation、test_project_navigation_guard、既有工程／高程／snapshot入口回歸；記錄命令與結果，驗證R1～R6及I／V／J／B／F／N無遺漏，不以刪測試或放寬assertion掩蓋差異。
- [x] 5.2 執行application／domain及DXF相關boundary tests；Windows真Tk確認100%／150%縮放下整筆套用／取消可達、長支撐編號與三槽可操作，記錄實際檢查結果；若任何視覺環境不可用需回報未驗證而非標通過（D4、Architecture Alignment）。
- [x] 5.3 實作與驗證完成後才更新docs/WORKFLOW.md的整筆草稿／子設定／save及validate流程；必要時只更新docs/ARCHITECTURE.md的新增owner段落，核對無Domain／Solver政策及schema變更、未修改Y05／Y29原始專案（proposal Impact／Out of Scope）。
- [x] 5.4 執行本change的OpenSpec嚴格驗證與implementation verification，逐項對照六份既有delta及新capability的scenarios／tasks，記錄證據、已知限制及scope review；確認未實作下一案標色、方向對調或群組修改，通過後才準備另行封存。

## Apply 前置核對紀錄（2026-10-20）

- 四項前置均已封存；最新 `archive/2026-10-20-validate-support-jack-side-targets` 為17/17，development history記錄兩份主規格同步共6項Requirement／26 scenarios。先前design R1表為修訂當時的歷史快照，本次以現況通過§0，沒有代為封存其他change。
- 9項MODIFIED標題逐一存在。以記憶體合法雙路四區資料重跑Jack 1/[2]→2/[2,4]、ColumnPositions、RequiredJoints修改，local staging／prepare空及既有成果／Main commit均接受、partner row不變，雙路相關成果一起處理；Jack暫時不一致由全案驗證阻擋。

## 實作驗證紀錄（2026-10-20）

- 功能與自動測試完成 20/20；逐項 Requirement／61 scenarios、測試命令與 log、scope review 見 [verification.md](verification.md)。
- §5.2 的 application／domain／DXF boundary 已通過；原先Computer Use原生服務不可用（os error 2）的阻塞已解除。本次完成實際Windows 100%（96 DPI）／150%（144 DPI）視覺驗收，並還原125%（120 DPI）；補驗時修正摘要換行與詳情捲軸，35項真Tk回歸及32項核心／邊界回歸通過。詳 [dpi-visual-acceptance.md](dpi-visual-acceptance.md)。未進行本案sync／archive。
