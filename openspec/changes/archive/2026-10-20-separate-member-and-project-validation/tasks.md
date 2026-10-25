# 實作任務

## 閱讀導航

- **P0 現在必讀**：下方「實作前閱讀」與第 0 組前置；產品決策先看 [proposal.md](proposal.md)「快速摘要」「不變事項」。
- **P1 實作前閱讀**：依下表逐組閱讀 [design.md](design.md) 決策與兩份 delta spec，毋須先通讀所有主規格。
- **P2 需要時再讀**：Solver／DXF 詳細規格及錯誤標色案可先跳過；只有改到既有前置或旁路時才回查對應段落。

## 實作前閱讀

| task group | proposal | design | 精確規格／驗證重點 |
| --- | --- | --- | --- |
| 0 | Impact 前置與順序 | D5 | MODIFIED 標題存在，前置整筆套用已 sync／validate |
| 1 | 現況與目標、In Scope | D1、D4 | 構件 spec「套用必須驗證最終完整草稿」「既有資料問題不得冒充未套用修改」 |
| 2 | 主要流程、不變事項 | D2、D3、Architecture Alignment | 全案 spec 三項 Requirements；唯讀、分級、A 方案範圍矩陣 |
| 3 | In Scope／Out of Scope | D3、D4、D5 | 四操作、公開 builder、草稿守衛、固定鄰支與新鮮度 scenarios |
| 4 | Impact、與既有規格差異 | D5、風險與遷移 | 全部新／修改 scenarios 的實作證據，無不相關變更 |

已依使用者的 apply 要求完成實作與驗證；逐項程式、測試與範圍證據見 [verification.md](verification.md)。下方保留規劃時的歷史檢查結果，不代表目前進度。

## 0. 確認前置與規格基準

- [x] 0.1 唯讀確認 `edit-engineering-members-atomically` 的實作驗證及主規格 sync／strict validate 已完成，並核對 `engineering-member-draft-editing`「套用必須驗證最終完整草稿」與 `main-project-validation`「基本資料與求解準備分開報告」兩個 MODIFIED 標題均存在於當時主規格；將結果記錄於本案驗證紀錄。前置未完成即停止本案 production／tests 實作，不自動同步或封存他案。（D5）
- [x] 0.2 核對當時 `highlight-engineering-input-errors` 進度及本案受影響檔案；建立相關 focused tests 基線，記錄既存失敗。驗收為確認本案只負責檢查規則／文字報告及操作範圍，不覆蓋標色案或既有使用者修改。（proposal Out of Scope、D5）

## 1. 統一本構件合理性檢查

- [x] 1.1 在 Application 加入最小共用本構件 predicate，讓 `engineering_draft.py` 與 `project_validation.py` 使用一致的長度／ColumnPositions／BeamPositions 邊界，沿用 Jack／RequiredJoints／高程 helpers；同步在 `test_engineering_member_draft.py` 及 `test_project_validation_rules.py` 測三類零長、p=-1／0／L／L+1、小數 station、無效數字與不以舊幾何 fallback，確認無 Tk／builder／搜尋依賴。（D1、構件完整草稿 Requirement）
- [x] 1.2 在 Application／交易測試加入同次縮短與柱位／托梁／斷點修改、未改空欄逐步補完、多項可確定錯誤、重複 station 仍為 warning、舊越界資料只改備註須同筆修正，以及雙路逐筆解除／Jack 修改與 own 柱位／斷點不必相等。驗收為失敗保留完整草稿及正式 state；合法時沿既有一次成果確認、shared closure、ID 引用同步及 stale／rebase。（D1、完整草稿全部 scenarios）
- [x] 1.3 修正 `presentation/member_draft.py` 將驗證失敗等同已修改的判定，沿既有 no-op／取消語意保留真實非法輸入差異；加入未改舊非法值、純表示差異、失敗後取消、無變更套用及真的改壞數字的測試。驗收為不憑舊問題新增未套用標記／守衛，不 dirty／清 cache，不把 no-op 稱為工程驗證成功。（D4、「既有資料問題不得冒充未套用修改」）

## 2. 共用全案報告與操作範圍

- [x] 2.1 以 Application 封裝共用全案報告，分開基本合法性與操作可執行判定，保留既有 `ProjectValidationReport`／`ValidationIssue` 呼叫相容；基本 errors／warnings 重用現有 validator，再彙整準備 findings。同步以 Application 測試確認基本錯誤優先、來源無效不捏造準備問題，反覆檢查 rows／高程／成果／cache／dirty／時間／visibility 深度相等且不呼叫搜尋或材料算術試算。（D2、全案共用報告 Requirement）
- [x] 2.2 擴充 `project_solver_readiness.py` 與必要準備 helper，以型別化操作／member ID／Zoning 表達 scope，不解析中文訊息；驗證不同分區失敗分別回報。加入單支／全部圍令、單支／分區支撐 × 目標／非目標的 A 方案矩陣：缺 Zoning、target 超界、混向、shared 長差、投影問題、指定料長缺失；基本錯誤仍全案阻擋，固定鄰支自動準備不誤擋目標，RC／空白材料／Qty0 邊界維持。（D3、「計算準備問題只阻擋受影響的操作」）
- [x] 2.3 整理 Application 協調器、公開 builder 與私有準備核心的單向呼叫，避免 builder→report→builder 遞迴或把全案 gate 引入 local 套用；執行 `test_application_domain_boundaries.py`、`test_presentation_module_boundaries.py` 及對應 builder／readiness 測試。驗收為公開 builder 的基本 gate 保留、人工布局不新增自動目標 hard constraint、既有 final preflight／算術不被報告取代。（Architecture Alignment、D5）

## 3. 整合驗證按鈕與四個自動計算入口

- [x] 3.1 將 `main.py` 的 `validate_data` 改為呈現共用報告，文字區分基本錯誤、warning、計算準備及阻擋範圍；保留既有列標記，不加入新顏色元件。更新 `test_main_project_validation.py`，確認 target 第4區不存在但圍令可計算的訊息、基本合法與操作可執行分開、空專案不宣稱就緒，且與直接計算的原因一致。（D2、分開報告 Requirement）
- [x] 3.2 整合單支圍令與全部圍令入口，完成目標選取後以共用規則判定，不再只使用基本 bool；以入口測試確認 W2 無料長不擋 W1、全部圍令包含 W2 必擋、支撐準備問題不擋圍令、任一基本 error 仍阻擋兩入口，取消不殘留可執行 snapshot／worker。（D3、A 方案材料與基本錯誤 scenarios）
- [x] 3.3 整合單支支撐與分區支撐入口，含 shared 目標單元及必要分區／鄰支輸入；以 `test_single_support_input.py`、`test_single_support_dialog.py`、`test_solver_input_builder.py` 及 GUI 入口測試驗證 Z1 問題不擋 Z2、目標問題擋包含它的操作、固定鄰支自動目標問題不誤擋、雙路基本不一致仍全案阻擋，且仍執行既有 preflight／算術／鄰支檢查。（D3、D5）
- [x] 3.4 補入口與交易整合測試：未先按驗證仍同樣阻擋；驗證後正式修正解除、驗證後改壞重新阻擋；選取／確認期間外部 mutation、取消、stale、pending／Jack 子表單保留。驗收為依當前正式資料重新判定，未通過前不使用候選 cache／worker／可執行 snapshot，未改成果；合法套用既有 effects 不被驗證回滾。（D4、全案新鮮度／草稿 scenarios）
- [x] 3.5 補真 Tk 測試與最小記憶體手動驗收：本筆越界拒絕、同次修正允許、取消舊非法值後可切換／保存；報告列出 S5 問題但可繼續 W1、S5 自動計算阻擋。確認 Enter／Esc 草稿守衛、文字可讀與長訊息可操作；只能用 disposable fixture，不改 Y05／Y29 原檔，不把真 Tk skip 當通過。（D1～D4、兩份 spec 的使用者可觀察行為）

## 4. 回歸與實作驗證

- [x] 4.1 實作驗證後更新 `docs/WORKFLOW.md` 的兩層檢查／共用報告流程，必要時補 `docs/ARCHITECTURE.md` 的 report owner 及單向依賴；檢查主張與實際 code path 相符，Domain／Solver 工程數值不變，不提前改主規格或 archive。（D5、Architecture Alignment）
- [x] 4.2 執行受影響 final regression：構件 draft／transactions／navigation／GUI、project validation／readiness／main、public builders、四入口／single support、elevation calculation gates、operation registry／file controls／no-op、Application／Presentation boundaries。記錄命令、通過／失敗／skip，保留原 assertions，不改 Solver scoring／search／schema；只有新失敗或新風險才擴大測試。（proposal 不變事項、全部重要 scenarios）
- [x] 4.3 執行 `openspec validate separate-member-and-project-validation --strict` 及 `$openspec-verify-change` 的 implementation verification，逐項建立 Requirement／scenario／task 與測試證據對照，回查 proposal scope 及前置。驗收為無未處理實作矛盾、無不相關修改，回報已知限制；sync／archive 由後續明確工作另行處理。（全部 artifacts）

## 規劃檢查結果（2026-10-20）

proposal、design、兩份 delta specs 與本 tasks 均已建立；16 項實作任務全部未勾選。`openspec validate separate-member-and-project-validation --strict` 回傳 valid。CLI 同時回報 INFO：`engineering-member-draft-editing` 的 target spec 尚不存在，archive 會拒絕其 MODIFIED delta；這正是 0.1 的前置，不能把 strict 通過解讀成已能 sync／archive 或跳過前置。前置完成後須重跑此驗證確認 INFO 解除。本次僅驗證規劃文件，沒有執行實作測試，也未修改 production、tests、主規格、前置／標色案或 archive。
