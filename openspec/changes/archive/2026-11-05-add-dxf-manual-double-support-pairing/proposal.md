# DXF Review 正式雙路設定與人工新增配對

## 閱讀導航

- **P0 現在必讀**：本檔「快速摘要」「現況與目標」「主要流程」，先確認清單代表已設定關係、人工新增及一支最多一組。
- **P1 實作前閱讀**：[design.md](design.md) D1～D4、D6；[雙路 delta](specs/dxf-double-support-recognition/spec.md)「Review 必須呈現狀態、原因與操作限制」「每支支撐最多只能有一組已設定雙路關係」「人工指定可略過自動找尋門檻但不得略過工程檢查」。
- **P2 需要時再讀**：保存／舊檔工作讀 design D5、D7 與雙路 delta「人工配對必須依來源身分保存與安全恢復」；高程工作讀[高程 delta](specs/member-elevation-connections/spec.md)。可先跳過 Solver 搜尋／評分、一般柱修補與其他圍令 changes。

## 快速摘要

- 「雙路支撐設定」管理**已確定／已設定的關係**。自動只能唯一確定的 pair 才入列；未確定候選保留於 diagnostics／ProblemRecords／ReviewItems。
- 清單改為「第一支撐｜第二支撐｜來源｜狀態」四欄，沒有採用 checkbox、候選接受／拒絕列或未採用人工列。
- 人工新增使用兩個可搜尋下拉選單，排除／停用已占用支撐；通過正式 assessment 就加入設定草稿，不需再接受一次。
- 人工能裁決「partner 選誰」，不能裁決高程、來源、精確圍令、5°／5 mm 或既有設定占用等工程 blocker。
- 新增、移除及排除均先改同一份草稿，最後套用才原子提交。已保存人工設定失效時保留定義與原因、暫停正式效果，修復同一來源後恢復。

用語：**自動候選圖**是機器保留的所有可能 edges；**正式設定清單**是已設定關係，包含有效自動／人工設定，以及暫時失效但尚未移除的已保存人工定義；**有效正式集合**僅含當前可產生共享效果的設定；**設定占用**包括有效設定及可識別的已保存失效人工來源保留，不包括未正式的自動候選。

## 現況與目標

| 情境 | 現況／前版規劃 | 本次收斂後 |
|---|---|---|
| 清單用途 | 候選接受／拒絕 | 已設定雙路關係的管理 |
| 自動無法唯一判定 | candidate／pending 列供切換或等待 | 不入正式清單，問題仍可追查 |
| 機器漏配或 partner 歧義 | 只能改既有候選或到 Main 補群組 | 人工指定兩支未占用 Strut，通過正式條件即建立 |
| 一支已與另一支設定 | 曾以切換／來源優先解除另一組 | 拒絕新組，明示先移除原配對 |
| 人工設定日後失效 | 採用意圖與有效採用混用 | 定義保留、狀態失效、效果暫停、來源不改配 |
| 移除後重建同一組 | 恢復入口依賴採用欄 | 使用者已確認：用「人工新增」重建，來源為人工 |

介面參考 [ui-mockup.png](ui-mockup.png) 是**舊版五欄草圖**，僅保留兩視窗佈局參考；本輪不修改圖片。圖中「採用」欄、checkbox、未採用列與相關文案均已被本文件及 design D6 的四欄文字契約取代，不能照圖實作。

## 主要流程

1. 開啟設定，顯示當前唯一確定的自動設定、有效人工設定及保留的失效人工設定；自動 pending／incompatible／ambiguous 關係只在問題資訊查詢。
2. 按「人工新增」，從兩個搜尋式下拉選單選未占用的既有正式 Strut；占用對象不列入可用選項，或停用並顯示已與誰配對。
3. Workflow 唯讀 assessment：自動搜尋門檻超限只是 reminder，正式條件不符則不能加入。
4. 「加入配對」關閉小視窗，在外層增加來源「人工」、狀態「待套用」的設定草稿；live Review 不變。
5. 改配須先明確移除原人工設定，或排除原自動設定，再新增另一組；同一草稿可完成，不能靜默替換。
6. 外層「套用」重驗 revision、來源、完整設定集合與占用，在副本重建共享關聯、分區輸入、診斷及確認後一次提交；取消／X 丟棄全部草稿。
7. 移除 committed 人工 pair 留既有普通 auto=false 拒絕，避免同組立即自動復活；日後用人工新增重建同組，不提供隱藏恢復操作。

## 不變事項

- 僅處理既有正式 Strut，不新增構件或修改幾何、中心高程、圍令、Jack、材料。
- 自動搜尋的 1,000 ± 150 mm、目前預設 2°、90% overlap 與 250 mm 長差原值不改；完整候選圖仍保留。
- 人工正式 assessment 使用現有同高程、可靠來源與軸線、canonical exact Waler pair、無向角差 ≤ 5°、長差 ≤ 5 mm 及其他既有雙路工程限制；數值沿既有比較政策，不改 Domain／Solver 規則。
- W10→W20 與 W20→W10 依既有 canonical direction normalization 等價；W10/W20 與 W10/W21 不因同 chain 或 type 視為相同。
- 同時每支 Strut 最多一組已設定關係，不因 auto／manual 來源放寬；對失效人工來源的保留不是另一個有效 SharedLayoutGroup。
- Main 同分區、相同材料、JackCount／TargetJackRegions 與完整 Solver gates 維持；配對成功不保證可求解。
- Project schema 5、Review 頂層 version 2、正式 row contract 維持；新人工 v1 只保存 pair 定義，不保存 current validity 或 acceptance。

## Why

目前辨識與設定操作綁在候選接受／拒絕，機器漏配時無法直接在 Review 建立關係。將內部候選分析與外部正式設定分離，可讓使用者管理確定關係、人工解決 partner 選擇，同時不把未解決工程問題混入設定清單。

## What Changes

### In Scope

- 自動候選圖、唯一自動正式投影、人工定義集合、有效正式集合及設定占用分層。
- 四欄正式清單、兩個可搜尋下拉選單、小視窗 assessment、詳細資訊與明確移除命令。
- 人工可裁決未正式 auto edges 的 partner-selection ambiguity；已占用或工程不合法一律阻擋。
- 保留已保存失效人工設定與 orphan 可移除紀錄，支援同來源修復／恢復及阻止自動改配。
- 新增／移除設定的整批草稿交易，所有正式 consumer 共用有效關係投影。
- 保存 manual pair existence；舊 auto decisions 保留 internal compatibility。移除 committed manual 寫普通 auto=false，重新建立走已確認的人工新增。
- 白箱已確認現有 auto rejection 產品能力，保留為選取自動列時的「排除自動配對」命令，與人工移除共用來源對應操作區；不增加候選恢復清單。

### Out of Scope

- 與本功能無關的程式、測試、文件及其他 changes；不修改正式 DXF assets，不重畫已標示過期的 `ui-mockup.png`。
- 主規格同步與 archive 另依對應工作流程執行，不是 apply 的自動步驟。
- 新增未辨識構件、幾何／端點修正工具、預覽／定位／圖面選取、批次配對。
- 新增 accepted checkbox、候選審核頁、隱藏接受操作或「恢復自動配對」入口。
- 修改自動搜尋門檻、Domain／Solver 工程規則、Project schema 或正式 row format；不建立第二種拒絕／tombstone 模型。

## Capabilities

### New Capabilities

無；收斂既有雙路 capability。

### Modified Capabilities

- `dxf-double-support-recognition`：候選圖與正式設定投影分離、人工設定／occupation／失效生命週期、四欄管理、交易、移除重建與保存。
- `member-elevation-connections`：人工可解 partner selection，不能繞過高程及精確 canonical Waler／其他正式工程條件；同步設定失效／恢復語意。

## Impact

後續實作接點仍為 `support_pairing.py`、`models.py`、`review_workflow.py`、`dialog.py`、各 canonical rebuild 及 `review_recovery_planner.py`。沿用 Review owner 與純 assessment；Domain 函式僅重用，Application 使用同一有效關係的 association／SharedLayoutGroup／initial grouping contract。實際 initial Zoning 計算維持既有完成交接時機，Review staging 只重建其正式關係輸入。

### 規劃階段限制與後續實作範圍

先前「只修改五份 planning artifacts、不改程式與測試、不更新長期文件」的限制，僅適用於當時的規劃修訂回合，並非本 change 的永久範圍限制。圖片仍保留為已標示過期的佈局參考。

後續明確啟動 apply 時，應依 `tasks.md` 修改本功能相關程式與測試、執行必要驗證，並在實作驗證後更新確實受影響的長期文件。這些工作屬於本 change 的實作範圍；功能規格、工程規則與其他 Out of Scope 邊界不因此改變。本次文件更正只釐清階段界線，不啟動 apply。

## 決策與 planning 狀態

- 使用者本輪已確認：移除後重建同組使用「人工新增」，來源記為人工。普通 auto=false 只限制自動正式化，不禁止合法人工重建；同 key 的人工定義與 auto 拒絕表達不同事實。
- 白箱依據：現有 `dialog.py` 的切換接受／不接受與 `commit_double_support_candidates()` 支援拒絕，自動排除命令是既有能力的明確呈現；現有恢復只有同一候選切換，沒有獨立入口。本案不保留這套候選 UI。
- 所有產品待決事項已關閉；本輪 strict planning validation 與唯讀一致性 review 已通過。**READY FOR APPLY** 僅代表 planning artifacts 就緒，不代表功能已實作或通過 production tests。

## 本輪 planning 檢查紀錄

- 使用者要求的 20 項一致性已逐項對照：清單定義／自動未確定關係排除／唯一 auto／人工加入（1～4）；partner authority／工程 blocker／一支一組／占用拒絕（5～8）；無接受 UI 與新接受模型／人工失效保留、不改配及同來源恢復（9～13）；既有效果 contract／canonical Waler／atomic draft／不保存 current validity（14～17）；問題可追查／工程規則不變／五份文件與四欄文字 UI 一致（18～20）。
- strict planning：`openspec validate add-dxf-manual-double-support-pairing --strict` 通過；唯讀文件檢查確認 5 份 Markdown、13 項 Requirement、65 個 Scenario、連結與保留的主規格情境標題無遺漏，27 項未來任務全部未勾選。
- 可逆性已定案：移除 committed manual／排除 formal auto 使用既有普通 auto=false；之後由人工新增重建同組、來源人工。沒有第二種 tombstone 或隱藏恢復流程。
- 只修五份指定 Markdown，舊 `ui-mockup.png` 保持原檔並標記過期。未執行 apply、production tests、implementation verification、sync、archive；未修改 production code、tests、主規格、其他 active changes、Project schema、正式 DXF assets、Domain／Solver 或長期 docs。
