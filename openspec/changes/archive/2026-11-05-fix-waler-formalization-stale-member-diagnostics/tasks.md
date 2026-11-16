# 圍令正式化後構件診斷修補任務

## 實作前閱讀

| 優先序／任務群 | Proposal | Design | Spec／驗收目的 |
| --- | --- | --- | --- |
| P0 現在必讀：全部任務 | [主要流程、三個範圍與三種結果、不變事項](proposal.md) | D1 的 A／R、D2 的 D 與 replacement projection、D3 | [delta](specs/dxf-waler-engineering-line-repair/spec.md)三 scope／三 outcome；affected 只有重驗義務，沒有刪除權限 |
| P1 實作前閱讀：1 | 現況與目標 | D4、背景與現有證據 | 「支撐連接恢復後舊正式連接錯誤消失」；建立自然失敗前置狀態 |
| P1 實作前閱讀：2 | What Changes、In Scope／Out of Scope | D1～D2 | Affected incomplete、完整 valid／invalid、provenance 不唯一、同碼不同 producer／role、Two IDs scenarios |
| P1 實作前閱讀：3 | 主要流程 | D3、Architecture Alignment | 點位／CAD／再次採用、投影、續作還原、完整 invalid 可提交及 incomplete 必須 rollback |
| P1 實作前閱讀：4 | Impact | D4、風險與取捨、相容性與遷移 | 全部新增 scenarios 與既有 requirement，確認未超出 scope |
| P2 需要時再讀 | 主規格的人工保存／重驗契約 | 來源身分及恢復風險段落 | 只在 replay／restore 或來源失配測試需要時追查；Solver、材料、散線辨識可先跳過 |

順序：1 → 2 → 3 → 4。以下全部是待實作工作，提案建立不代表任務已完成。若需放寬工程規則、修改保存格式或處理其他來源辨識問題，先回報並修訂 change。

2026-11-03 planning 收斂階段只修訂這份任務計畫，當時不執行 production tests、例外注入、implementation verification、apply、sync 或 archive。使用者於 2026-11-05 明確要求 apply 後才進入下列實作與驗證；不得把當時 planning strict 通過視為任務已完成。

## 1. 固定自然 DXF 失敗案例

- [x] 1.1 在 `tests/test_dxf_waler_engineering_line_repair.py` 或最接近的 `tests/test_dxf_input.py` 固定 design D4 三圍令兩支撐 natural fixture；驗證中間 Waler provisional、兩支 Strut 的 `WALER_CONTACT_FINALIZE_FAILED` 真正由現有 producer 產生且可依 role＋normalized complete source identity 各自唯一歸屬；修補前證明正式採用同線後 connection facts／structured topology 已改變且適用 gates 成立，old diagnostic 卻被 carry forward，回歸 assertion 因該殘留失敗，不能以注入文字作主要 acceptance。（對應：D4；支撐成功 scenario）
- [x] 1.2 在同一 acceptance 驗證兩支 Strut 完整 assessment 進入 ReevaluatedMemberSet，符合 ownership／producer／truth replacement 條件的 old failures 才可取代；修補後 Waler=`formal/manual_repair`、兩支支撐各自連接不同正式圍令、topology／messages／ProblemRecords／ReviewItems 一致，current valid 的對應 failure set 為空，沒有其他 blockers 時 `can_import=true`；保留 unknown support normal 與既有 adjustment 限制。（對應：三 scope、完整成功、natural DXF scenarios）

## 2. 重建受影響構件的正式連接診斷

- [x] 2.1 在既有 `_rebuild_manual_terminal_state()` 沿已成立的 old connection／topology 與 current evidence／competition 建立 AffectedMemberSet，僅決定重驗名單；新增 affected-but-incomplete 反例，驗證不能把 affected membership 當作刪訊息授權，不擴大 member／connection eligibility。（對應：D1；Affected incomplete scenario）
- [x] 2.2 對每個 affected member 執行完整 current reevaluation，重用 design D1 列出的現有 identity、canonical/formal lines、topology、finite intersection、高程、長度、uniqueness／competition 及 from/to facts／helpers；Brace 使用完整 current `BraceTerminalVerdict` resolved／failure reasons；新增另一端 provisional、BIM selected-source、Brace current failure、兩個 ID 非空但 gate 不成立與 mandatory outcome 缺漏反例，驗證不改任何工程 gate。（對應：D1、D4；BIM／Brace／Two IDs scenarios）
- [x] 2.3 只有 assessment／current connection outcome／diagnostic outcome 完整才建立 ReevaluatedMemberSet；測試完整 valid 與完整 invalid 都可進入，缺必要事實、partial／inconsistent outcome、missing complete verdict 及 current identity collision 不可進入且屬整筆 integrity failure，不可預填 R=A。（對應：D1；完整 invalid 與 Affected incomplete scenarios）
- [x] 2.4 對本案兩種 code／role 的 old messages 建立唯一 diagnostic ownership：role＋normalized complete member/source identity＋既有 producer／family＋current complete reevaluation scope；優先驗證既有可用 reference，不以 code、文字、顯示 ID、nearest geometry、handle 交集或 list position 授權。測試同碼不同 member／role／family 與 ambiguous provenance，確認沒有新增保存 provenance 欄位。（對應：D2；provenance／producer scenarios）
- [x] 2.5 僅將 owner ∈ R、ownership 唯一、family 屬本次 assessment 且 old truth 已被完整取代的 old diagnostics 納入 ReplaceableDiagnosticSet；以 S1／S2 完整、S3 affected 但 incomplete 的測試防止 `affected_members == messages_to_delete`，並防止把 Waler/global、未知碼及第三種未證實代碼納入。（對應：D2；有限 scope 與 Affected incomplete scenario）
- [x] 2.6 由完整 CurrentEvaluation 及 D 一次投影 current messages：valid 的對應 failure set 為空，complete-invalid 以目前 blocker reason 取代 stale reason，禁止先全域刪 code 再補問題；驗證 1.1～1.2 轉綠，BIM／Brace 成功與 current failure cases、原因改變案例均符合，跑最近的 `tests.test_dxf_waler_engineering_line_repair` focused suite。（對應：D1～D2；完整成功／完整 invalid scenarios）
- [x] 2.7 原樣保留本次 non-replaceable old messages，不改 severity／code／role／message／sources／member references；測試工程 assessment 完整但 old provenance 不唯一、同碼無關訊息與 Waler/global failure 保留，另測 current engineering identity collision 導致 integrity failure，不能把兩種不唯一混同。確認既有其他 producer 契約、Waler 四碼 disposition 及一般選點未變。（對應：D2；provenance 與無關問題 scenarios）

## 3. 驗證 Workflow、投影與人工決策生命週期

- [x] 3.1 在 `tests/test_dxf_review_workflow.py` 經 repair plan／commit 驗證點位、CAD 與再次採用使用同一 pure repair operation 及 replacement semantics；確認 plan 不改 live state，commit 後 world/projected result、messages、ProblemRecords、ReviewItems、confirmation invalidation、candidate store 與 `can_import` 全來自同一 staged result，不以 UI filtering 處理。（對應：D3；兩種來源／再次採用及投影 scenarios）
- [x] 3.2 在既有 Workflow／`tests/test_dxf_source_exclusion.py`／恢復測試中，驗證相同 fingerprint 的 Pause／Resume、合法人工 replay、exact source 排除／還原後不帶回已解決的兩種舊錯誤；同時驗證來源失配、人工線失效及非唯一來源沿 needs-review／disabled 契約處理，不新增 schema 或正式化權限。（對應：D3；續作／還原 scenario）
- [x] 3.3 驗證完整 current-invalid 可原子提交合法 manual formal line＋current blocker，stale reason 已取代且 `can_import=false`；另驗證全部 assessment 完整但 old provenance ambiguous 時，該訊息原欄位保留、其他唯一可取代訊息正常投影，完成資格依 retained severity 與 current blockers 決定，不猜 owner。（對應：D2～D3；完整 invalid／provenance scenarios）
- [x] 3.4 在 S1／S2 完整、S3 需要重驗卻 missing mandatory outcome、例外、partial／inconsistent result、missing Brace verdict／current identity collision 等情境及 stale revision／fingerprint guards，驗證整筆 rollback：committed Waler、connections／topology、messages、Problems、ReviewItems、manual decision、confirmations、candidate state 皆不變，無部分提交且不清 S3 old failure。（對應：D3；Affected incomplete／診斷重建失敗 scenarios）

## 4. 最終回歸與規格驗證

- [x] 4.1 執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_engineering_line_repair tests.test_dxf_review_workflow tests.test_dxf_waler_contact_face_recognition tests.test_dxf_source_exclusion tests.test_dxf_waler_contact_adjustment tests.test_dxf_member_elevations`，並執行新增 natural fixture 所在的具體 test case；保留 Y29／既有歧義與 overlap assertions，記錄實際命令、通過／失敗／skip 與任何無關基準失敗。若調整模組責任或 import 邊界，另跑 `tests.test_dxf_module_boundaries`。（對應：D4；全部受影響行為）
- [x] 4.2 逐項審閱 regression 證據：同 code 不代表同 owner、不同 role／producer 不誤刪、complete-invalid current reason replacement、ambiguous old provenance 原樣保留、A／R／D 分離與 atomic failure；確認 natural acceptance 有 producer／完整 owner／facts 改變而舊訊息 carry-forward 的修補前證據及 current outcome 正確取代的修補後證據。（對應：六個 contract 收斂 scenarios、D4）
- [x] 4.3 只在後續實作驗證後檢查長期文件是否需澄清；必要時僅局部更新相關 Workflow 正式化描述，否則記錄既有 truth 已足夠的理由，確認 Architecture／Domain／Solver 規則與 schema 未改。此任務不授權本輪 planning 修改任何 docs。（對應：proposal Impact、相容性）
- [x] 4.4 在後續 apply 完成後使用 `openspec-verify-change` 對照 proposal、design、delta spec 與 tasks，驗證本 change 14 個新增／補強 scenarios 均有對應證據，原 14 個 scenarios 無退化，並執行 `openspec validate fix-waler-formalization-stale-member-diagnostics --strict`；本輪不得執行此 implementation verification，不把 planning strict 通過當作實作驗收。（對應：後續 OpenSpec implementation verification）
- [x] 4.5 Review 實際差異與測試結果，確認沒有覆寫其他工作樹變更、混入散線辨識／一般選點／Solver、改 LOCKED engineering gates 或降低 assertion；確認無新增 schema／handled flag／diagnostic persistence／UI filtering／全域刪訊息框架，回報修補效果、驗證與限制，未完成 task 保持未勾選。（對應：範圍與 Definition of Done）

## 實作驗收紀錄

2026-11-05：18／18 tasks 完成。詳細命令、首次 import 邊界失敗及修正後結果、28 個 scenarios 對照與限制見 [verification.md](verification.md)。本次未執行主規格 sync、archive 或 Git commit。
