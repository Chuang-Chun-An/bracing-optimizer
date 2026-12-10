# 圍令配對管理實作任務

## 閱讀導航

- **P0 現在必讀**：[verification-report.md](verification-report.md)「驗收結論」「測試結果」「WARNING」；26/26 完成、Gate A／B 已通過，全套仍有已記錄失敗，先前實作細節可先跳過。
- **P1 實作前閱讀**：依下表只讀目前 task group 對應的 design／spec，再執行 focused tests；Gate 未通過不得進指定後組。
- **P2 需要時再讀**：第 7 組回歸及長期文件，未修改的 Solver 搜尋與輸出可先跳過。

## 實作前閱讀

| Group | Proposal／review | Design | Delta Requirement |
| --- | --- | --- | --- |
| 1 模型 | 保留產品方向；review E5／E8／E9 | D1、D5 | 設定 spec「保存與恢復」 |
| 2 assessment／權限 | 資格分類、完整占用表、生命週期 | D1、D2 | 設定 spec「人工新增」「占用」「配對衍生權限」 |
| 3 草稿交易 | 主要流程、Gate A | D3 | 設定 spec「排除與移除」「雙頁草稿」；shared-layout delta |
| 4 群組轉換（無 UI） | snapshot G 語意 | D4 | 顯示 delta「群組與配對狀態」的純投影要求 |
| 5 保存與恢復 | review「保存證據」 | D5 | 設定 spec「保存與恢復」 |
| 6 UI | 主要流程、Gate B | D4、D6 | 設定 spec「清單與詳細資訊」「人工新增」；顯示 delta |
| 7 驗收 | In／Out of Scope | Architecture Alignment、風險 | 本 change 三份 delta 全部 scenarios |

完整規格：[設定](specs/dxf-double-waler-settings/spec.md)、[雙頁管理](specs/double-waler-shared-layout/spec.md)、[工程資料](specs/dxf-review-engineering-data-presentation/spec.md)。

2026-11-25 使用者已核准方案 B，並授權本輪只 Apply 第 1、2 組及 Stop Gate A。先前 planning review 的 80 項 baseline tests 不作新功能證據；本輪新增 36 項 focused tests 及 147 項鄰近回歸均通過。第 3～7 組全部未開始，完成 Gate A 後停止等待 review。

後續使用者回覆「請繼續」，本輪接續第 3 組並完成三項任務。新增 17 項 Workflow focused tests 通過；199 項非 UI 整合回歸及 8 項既有雙頁 UI 回歸通過。實測與 scope 見 [task-3-review.md](task-3-review.md)。目前共 10/26，第 4～7 組及 Gate B 尚未開始。

使用者再次要求繼續後，接續完成 4.1、4.2 的純群組轉換。共用正式命名與來源綁定，G 可重排，C 設定保留 G，既有匯入／Main gate 不變；測試與 scope 見 [task-4-review.md](task-4-review.md)。目前共 **12/26**，第 5～7 組及 Gate B 尚未開始，面板 UI 尚未接線。

## 1. 建立來源與設定模型

Task 4 後使用者要求繼續，本輪完成 5.1～5.6 及 Gate B。最終 17 項新 owner focused tests、227 項相關回歸通過；分支與 scope 見 [stop-gate-b.md](stop-gate-b.md)。目前 **18/26**，第 6～7 組尚未開始。

2026-11-26 接續完成第 6 組人工新增／移除／詳細資訊與工程面板，證據見 [task-6-review.md](task-6-review.md)。當時 **22/26**，第 7 組全套驗收尚未開始。

後續完成第 7 組，現在 **26/26**。相關 282 項全通過，10 Requirements／45 Scenarios 均有執行證據；全套 4,102 項、14 個失敗、46 個略過、0 error，已逐項定位並保留，不以完成驗收流程宣稱全套綠燈。長期文件、範圍核對及 strict validation 完成，詳 [verification-report.md](verification-report.md)，未 sync／archive。

- [x] 1.1 新增 typed source references／unordered manual pair／普通 auto exclusion，重用既有 root／child／split leaf identities，不偽造 assembly；測同 parent 不同 subjects、非法 reference、A/B 與 B/A 等價及 W ID／G 變動不影響 identity。
- [x] 1.2 實作具名 double_waler_settings format_version 1 parse／serialize，缺 block 為空、legacy suppression 保留；測完整 JSON 結構往返、unknown version／corrupt entry 原 raw 及位置保留、不得部分覆寫。current occupancy／validity／grant 不持久化。

## 2. 建立單一占用、資格與安全權限投影

- [x] 2.1 在純設定 binder 建立 design D1 全部 projection states；測 invalid_but_bound A/B 阻 A/C、unresolved 即使只有一端可識別也整組不占、changed-content／auto exclusion 無占用、反向 pair 等價及來源恢復撞 A/C 不任選 winner。UI／Workflow 共用此投影，serializer 不另推論 runtime 占用。
- [x] 2.2 接 Application 既有 group／connection facts 與 Review 有效設計／CornerBrace contributions，統一方案 B 的 A／B Blocking 與 C 可保存意圖；測首次及後續同樣 C、5.0／5.001 mm、缺高程／差 1 mm、平行／方向、材料 fallback、獨立線 pending 可 C、雙側正式關係 B；確認原計算 gates 對未合格組仍拒絕，不新增工程容差。
- [x] 2.3 建立 operation-local immutable proof／grant context 並接 double_waler_contacts／contact_refresh；綁 assembly、兩 subjects、usage、own evidence、configured pair、fingerprint、result／revision／operation token、manual／exclusion 簽章及政策容差。測 wrong subject／same root、stale revision／fingerprint、變更 evidence／設定皆不能重用 grant，不新增持久 source owner。
- [x] 2.4 在 pure private prepare 跑完整 W1/W2 auto→排除→manual 原組重建→移除→W1/W3→再回 W1/W2 序列；測原組只能用現存 proof 恢復、先撤舊 grant、跨來源兩支獨立線才可設定、W2 face／axis／關係不流向 W3、paired_axis 不是獨立 contact，pending 不當零關係。
- [x] 2.5 驗證 assessment 不改 live 及 private prepare 在 refresh 後／outcome 完成前晚期失敗不殘留權限，覆蓋 mutable context／cache 隔離；以實際 focused tests 與缺資料清單寫入 Gate A evidence，沒有新容差、假 contact 或 joined owner 才可判通過。

## Stop Gate A：Task 2 後、Task 3 前

**已通過（2026-11-25，pure private prepare 範圍）；當輪停止後，使用者已要求接續第 3 組。** 實測見 [stop-gate-a.md](stop-gate-a.md)，Workflow 交易驗證另見 [task-3-review.md](task-3-review.md)。2.3～2.5 逐項證明：

1. 原同源 child 同組人工重建可安全恢復既有證據權限。
2. 跨來源不能借權，改配第三支後舊 grant 消失，再回原組要重新驗證。
3. assessment／private late failure 不改 live geometry、references、權限、revision 或 cache。
4. 不需新增工程權限、Domain 規則、工程容差、假 contact 或 joined owner。

此 Gate 是 private projection／prepare 的安全證明，不冒稱 Workflow 新 manual API 已完成；真實提交失敗隔離仍在 3.2。若實際來源不足以建 proof，**停止、不進 Task 3**，列出缺少的資料及所需使用者決策，不改規格配合繞過。

## 3. 延伸共同草稿與原子提交

- [x] 3.1 延伸 DoubleSupportSettingsDraft／review_workflow 的 manual／exclusion 意圖與完整 baseline，以最終草稿算占用；測移除 invalid A/B 再新增 A/C、兩頁切換、草稿 revision／fingerprint／source stale 拒絕，支撐原較嚴新增與單端占用契約不改。
- [x] 3.2 接完整 private stage 及一次 publish，重新計算 A／B、安全 proof 與占用，C 可提交；測 permission refresh 後與 publish 前晚期 failure、任一頁失敗無部分提交，所有 touched mutable owners 都隔離，live／確認／Project／dirty／歷史／cache 完全不變；不把 copy.copy 當證明。
- [x] 3.3 實作 committed manual 移除留普通 auto exclusion、新 draft manual 移除只撤新增、排除後人工新增同組，並在 Workflow API 重跑完整改配反例；測最終回 baseline 的 no-op 不增 revision、不添 tombstone，manual 可與相同 auto exclusion 共存。

## 4. 統一群組與正式轉換的純投影

- [x] 4.1 抽出 DXFImportResult.to_project_rows 的小型唯讀 group helper，active／invalid_but_bound 完整兩端投影同組，unresolved／changed-content／quarantine 不猜組；測 source→member／保留名稱 context、角色命名空間、不產生半組及不改其他正式 rows。
- [x] 4.2 測新增排序更早 C/D 使原 A/B 的 G1→G2，但原 source pair、occupation、partner、exclusion 不變，與同 snapshot 正式轉換 mapping 相同；測只含 C 意圖可有 G，缺原匯入高程／工程線時仍被既有 completion gate 阻擋。此組不實作 UI，面板放到 Gate B 後的 6.4。

## 5. 接通具名 owner 保存與來源生命週期

- [x] 5.1 在 Workflow hydration／serialize 的有 result／無 result 分支明確接新 owner，延伸既有 double_waler_persistence／project_persistence validator 接點；測舊 v2 無 block、新合法 block、其他 Review 修改及 Pause／Resume 完整往返，schema 6／Review 2／result 1 不變，避免 debug dict 重建掉 key。
- [x] 5.2 完成 whole-block raw quarantine 及圍令鎖寫：unknown／corrupt／conflict 不占用、不挑 winner、不自動 fallback；測完整原 JSON 結構保留（不聲稱 bytes 相同）、禁止部分圍令修改／靜默 Complete、僅支撐或其他 Review 修改在 raw 不變時仍可套用及 Save。
- [x] 5.3 接 same-fingerprint recognize／source 排除還原／split 及取消的雙端 source binding；測重新編號、同 handles 兩 child 不誤綁、隱藏 parent 不借位、部分及全部缺失無占用且可按保存 key 移除、來源恢復衝突轉 quarantine。
- [x] 5.4 接 changed-content recovery planner 的 fresh candidate state／最終 serialize：人工意圖進 requires_review，無 occupancy／G／grant，原 raw 不靜默丟失；測明確選目前兩支重建且同次處理舊待確認記錄，auto source recovery 僅沿既有嚴格證明，不猜近鄰／W ID。
- [x] 5.5 用新設定 fixtures 驗 Completed prepare／hydrate／payload／實際 Save/Open 保留 JSON、正式 rows 及歷史，patch recognition／pair refresh／建組禁止被呼叫；執行外層 JSON／managed DXF atomic failure tests，確認舊檔保留且不新增另一套存檔交易，明列舊程式進 Review 再存會掉未知 key 的限制。
- [x] 5.6 彙整新 owner 在全部分支的 serializer 證據與測試，驗 parse→serialize→同 source bind 的 occupancy 一致但未持久化 projection，寫入 Gate B evidence；維持 v2 必須由這些實測支持，不以「optional」或 strict validation 代替。

## Stop Gate B：Task 5 後、Task 6 UI 前

**已通過。** 新設定專用 fixtures、分支 owner、測試及相容限制見 [stop-gate-b.md](stop-gate-b.md)。以下五項均有實際證據：

1. 舊 Review 可讀；新 block 及有 result／其他 Review 修改後完整結構往返。
2. unknown version raw 保留並鎖寫；corrupt／conflict 無半組、無 winner、無 auto fallback。
3. changed-content 人工紀錄不生效、不占用、不靜默丟失。
4. Completed Open／Save 不辨識、不刷新 pair、不重建 G、不改正式 rows；atomic failure 保留舊檔。
5. Review v2 具名 owner 的讀寫安全成立，且已列明舊 reader 限制。

任一不成立，**停止、不進 Task 6**；提出所需最小安全替代或版本策略，必要時向使用者決策，不自行把新 block 丟掉或改外層版本。不能只跑現有人工支撐測試就宣告新 owner 通過。

## 6. 完成 UI 與工程資料

- [x] 6.1 在原 DoubleSupportSettingsEditor 圍令頁新增搜尋小視窗，接純選項／A、B、C assessment；測自然排序、不自動首選、同實體／任意文字拒絕、同 root child 可選、occupied 提示及只含 C 的設定仍能加入草稿。
- [x] 6.2 提供依 origin 切換的移除人工／排除自動按鈕、預設收合詳細資訊及六類狀態文字；測 invalid／unresolved／changed-content／quarantine 分別顯示，移除 manual 只剩 auto exclusion 時明示「自動配對目前已排除，可人工新增同組重建」。
- [x] 6.3 將列表限制為輕量 pair／origin／occupancy／status／partner projection，詳細 assessment 按需且 cache 綁 draft revision／source baseline／result revision；測任何相關變更 cache 失效、套用強制重算、選列／展開唯讀、取消／X／Escape、100／125／150% scaling 所有操作可達，原支撐 UI tests 不退步。
- [x] 6.4 在 dialog._engineering_data_rows／field_labels 顯示共用 G／origin／partner／status；測自動 W9/W10 不再空白、C 意圖仍顯示組別、未套用草稿不外洩、來源不完整不顯示假伙伴、成功刷新及排序重排後與正式轉換一致，不因 render 授權或重建全案。

## 7. 驗收、文件與範圍核對

- [x] 7.1 執行新設定／contacts／Workflow／occupancy／保存／UI focused tests，再跑既有 double-waler group／results／global／editing／outputs／Y05 及 manual-support regressions；逐項對照本 change scenarios，標記實際證據而非推論。
- [x] 7.2 執行 DXF／Application／Presentation boundary tests，最後 .\.venv\Scripts\python.exe -m unittest discover -s tests -v；記錄通過、環境跳過及既有失敗，不刪測試、不降低 assertions。
- [x] 7.3 實作驗證通過後僅更新與新 owner／意圖及 Gate 相符的 docs/WORKFLOW.md／ARCHITECTURE.md；確認 Domain、Solver、自動辨識、已完成 rows 及成果輸出契約未改，無無關重構。
- [x] 7.4 執行 openspec validate add-manual-double-waler-settings --strict 及 implementation verification，彙整 Gate A／B、全 scenarios、已知限制及 scope diff；完整證據見 verification-report.md，不 sync／archive，不可在必要工作未完成時標完成或封存。
