# 首次單支計算實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「In Scope／Out of Scope」；下方「實作前閱讀」；本頁 §1～§2。
- **P1 實作前閱讀**：依下表閱讀各組的 [design.md](design.md) Decision 與 [delta spec](specs/single-support-reoptimization/spec.md) Requirement。
- **P2 需要時再讀**：§5 的保存／匯出案例及 §6 的完整驗證；可先跳過 Waler、DXF 辨識實作及搜尋調參。所有任務的驗證條件仍須在結案前完成。

## 實作前閱讀

| 任務組 | proposal 段落 | design Decision | delta spec Requirement |
|---|---|---|---|
| §1 來源與輸入 | 現況與目標、主要流程 1～3 | D1、D3 | 只重算指定支撐或完整雙路單位；套用前必須確認目前工程與鄰支快照 |
| §2 首次採用 | 主要流程 4～5、In Scope | D2、D3 | 採用只替換目標並更新衍生資訊；局部檢核不得冒充完整分區最佳解 |
| §3 狀態變動與原子性 | In Scope 的快照與衝突 | D3 | 套用前必須確認目前工程與鄰支快照；採用只替換目標並更新衍生資訊 |
| §4 入口及顯示 | 現況與目標、主要流程 | D4 | 只重算指定支撐或完整雙路單位；局部檢核不得冒充完整分區最佳解 |
| §5 保存與 Y1A 驗收 | In Scope、Out of Scope | D2、D4、驗證與導入 | 首次成果須以既有格式保存並可接續 |
| §6 文件與總驗證 | Impact、不變事項 | 架構對齊、風險與取捨 | 本次全部 delta 及主規格未變更的工程／搜尋要求 |

每個結構性修改前重新閱讀該受影響模組目前內容。先完成各組 focused tests，再進下一組；不得為首次入口修改 Solver seed／候選數／評分、工程規則或 DXF 分區政策。

## 1. 建立無既有成果的單支輸入

- [x] 1.1 在 `single_support_input.py` 的 session contract 明確區分首次無來源與既有來源，保留 Apply 後 `result_id`；補 `tests/test_single_support_input.py` 驗證空成果可建立普通與完整雙路 request、來源為缺席、兩側無鄰支，且不修改 results／rows／cache。（入口要求，D1）
- [x] 1.2 在 builder 加入首次目標 ID 的避碰與 snapshot 缺席資訊；測試分區同名 key 被無關成果占用時選用未占用 ID、保留原 item，及明確指定已失效來源仍拒絕；相關來源解析錯誤不得降為首次。驗證既有一來源接續、多來源明選、隱藏成果及其他分區來源仍符合原規則。（入口／快照要求，D1／D3）
- [x] 1.3 更新原「沒有成果必須拒絕」案例，保留獨立的 row reorder、未分區、shared、幾何與基本驗證測試；在 `tests/test_optimize_single_support.py` 用首次 request 驗證沿原候選流程與排序取得最多 5 方案、不執行分區 Phase 2，無鄰支顯示不適用而不是零距離。執行這兩個 focused suites。（入口與原搜尋契約，D1）

## 2. 首次套用與逐支接續

- [x] 2.1 擴充 `single_support_adoption.py`，在重驗通過後才於 staged results 建立 support item，套用完整 target／shared plans、可見性與 automatic 來源；依 D2 初始化既有 lifecycle。於 `tests/test_single_support_adoption.py` 測試首次普通部分成果及雙路兩實體原子新增、正確缺失 IDs、材料數量、時間／dirty／cache outcome 與其他成果保留。（採用要求，D2／D3）
- [x] 2.2 接續既有完整工程摘要路徑：分區恰有一普通或雙路單位時首次即可完成完整工程檢核；部分首次成果的 `evaluated_member_ids=[]`、完整評估不適用且沒有虛構 diagnostics。測試上述兩種完整單位、部分狀態與無外部 pair 的 `None` 間距，確認沒有分區搜尋呼叫。（完整性要求，D2）
- [x] 2.3 測試首次套用後計算第二支會接續同一容器、保留既有布局與來源／visibility、使用已勾鄰支；最後補齊只重算完整摘要、不重排舊布局且整區最佳化結論不適用。保留既有 hidden target、新增 target、雙路與 no-op 測試並執行 adoption focused suite。（接續／完整性要求，D2）

## 3. 驗證缺席快照與原子提交

- [x] 3.1 在 builder／adoption 重建路徑完整驗證首次來源模式及預計 ID：補測同區新增可見或隱藏成果、同區以不同 key 新增成果、預計 ID 被占用，以及 input／membership／shared 變更均拒絕舊首次候選；拒絕後不改目前 results、時間、dirty 或 cache。（快照要求，D3）
- [x] 3.2 補測其他分區正常成果更新未使 registry 失效且不占本次 ID 時，首次 Apply 仍在目前 state 副本新增並保留該更新；既有全量失效、CAD cancellation、模態無成果 effects 修改 guard 與 stale completion 測試保持。依失敗位置執行 `tests/test_single_support_adoption.py`、`tests/test_solver_dialog_operation_gate.py` 及相關 registry 案例。（快照要求，D3）
- [x] 3.3 為首次分支加入取消、零候選、worker 錯誤、summary／serialization staging 失敗、提交後 projection 失敗案例；驗證提交前沒有空容器或正式副作用，提交後保留完整新 state 並沿原 projection guard。測試 Main 同次採用成果及 staged cache，沿用原 no-op 語意。（採用及原子性要求，D2／D3）

## 4. 主入口與成果範圍顯示

- [x] 4.1 更新 `main.py` 入口及 `single_support_solver_dialog.py` 的首次／替換呈現；在 `tests/test_validation_operation_entries.py` 將「無成果拒絕」案例改為能開啟首次流程但尚無正式成果，保留「未分區」提示與材料／幾何阻擋。以 `tests/test_single_support_dialog.py` 驗證首次標題、Run／切換預覽／取消不變更主結果，Apply 才新增。（入口／採用要求，D4）
- [x] 4.2 對 `result_lifecycle` 與 Main 共用範圍投影做必要局部調整，首次部分成果顯示缺失及完整工程評估不適用，不能把 placeholder valid／score／minimum 當整區判定，亦不暗示曾完成分區最佳化；補成果樹、詳細資訊、材料範圍與重開後的文字／狀態測試，保留舊成果判定語意。（完整性要求，D4）

## 5. 保存、輸出與 Y1A 流程驗收

- [x] 5.1 在 `tests/test_single_support_adoption.py`／既有 persistence 測試加入首次部分、首次單普通完整、首次雙路完整的 schema 4 round trip；斷言 visibility／automatic／時間／lifecycle 一致、部分成果可重新接續，且 Save／Open 不呼叫求解或局部 pair evaluator、不保存其他候選／session keys。沿既有 serializer 驗證，不增加 schema 或 migration。（新增保存要求，D2／D4）
- [x] 5.2 在既有匯出／單支整合測試加入首次部分成果的 Excel 與 DXF 匯出，驗證只含正式已勾布局與材料、沿既有格式與範圍語意，沒有新增局部報告欄位、未計算支撐或未採用候選；匯出時不得重算。（新增保存要求，D4）
- [x] 5.3 以 `tests.sample_dxf_assets.Y1A_DXF_PATH` 與既有 Y1A mapping／Review／`ProjectService.stage_dxf_review_apply` 路徑建立隔離驗收：完成必要 Review、高程與依設計可成立的固定測試分區後，不跑分區計算，直接開啟目標首次單支、生成、Apply、保存／重開並接續另一支。將所用目標 IDs、分區與 Review 決策寫入可重現的測試或驗收紀錄；assert 分區求解未呼叫、原始 DXF／使用者 Project 未修改。（DXF 首次情境及保存要求，D4）

## 6. 文件更新、回歸與 OpenSpec 驗證

- [x] 6.1 實作驗證後更新 `docs/WORKFLOW.md`「單支支撐重算」及 `openspec/specs/single-support-reoptimization/spec.md` 的 Purpose，移除只能已有成果才啟動的描述並清楚保留先分區與單支非整區最佳化的邊界；Architecture／Domain／Solver 長期文件僅在既有相關文字確實失真時局部更新，review 不得改變既有工程／搜尋規則。（proposal Impact）
- [x] 6.2 執行最接近本次的回歸：`tests.test_single_support_input`、`tests.test_optimize_single_support`、`tests.test_single_support_adoption`、`tests.test_validation_operation_entries`、`tests.test_single_support_dialog`、`tests.test_project_results`、`tests.test_engineering_result_lifecycle`、`tests.test_project_persistence`，以及 `tests.test_application_domain_boundaries`；確認原 500 mm 邊界、候選上限、排序／雙路、既有來源選擇與 no-op 契約不變，再依實際改動執行相關 exports／DXF cases。記錄 pass／failure／skip，GUI 缺環境或既有 DXF 測試替身錯誤不得算通過、降低 assertion 或順手修無關流程。（全規格／D1～D4）
- [x] 6.3 依本次 delta 全部 Scenario、tasks 與 proposal scope 完成 OpenSpec implementation verification，執行 `openspec validate allow-initial-single-support-calculation --strict`；核對差異限於本 change 影響模組，回報 Y1A 驗收證據、已知限制與尚未完成項，不能把純 artifact validation 當成功能驗證。（Definition of Done）

## 驗證紀錄原則

本頁 checkbox 在真正實作並驗證前維持未勾選。前次環境中 GUI 無法建立 Tk，且一個舊分區入口測試替身缺少 `_check_calculation_basics`；實作時重新確認並區分現存問題與本次 regression，不把任一限制默認為已解決。Y1A 若被 Review／高程／幾何 gate 阻擋，應記錄實際原因並完成合法測試前置，不修改工程規則來通過。
