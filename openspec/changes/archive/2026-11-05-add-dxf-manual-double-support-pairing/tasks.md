# 正式雙路設定管理與人工新增實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「主要流程」「不變事項」，以及本檔目前任務組的閱讀入口。
- **P1 實作前閱讀**：依下表選讀 [design.md](design.md) D1～D7 及兩份 delta；不要把正式設定清單實作成候選接受清單。
- **P2 需要時再讀**：保存／復原問題讀舊 auto compatibility、相同／不同 fingerprint contract；可先跳過其他 changes、Solver 搜尋與幾何修補。

以下 checkbox 追蹤本次已獲使用者指示的 apply 進度；完成實作及對應驗證後才勾選。先前提案收斂階段僅修 planning 的限制已完成其階段目的；本次依實作任務執行 production tests、implementation verification 與必要文件更新，不自動 sync 或 archive。

## 實作前閱讀

「雙路 delta」指 [specs/dxf-double-support-recognition/spec.md](specs/dxf-double-support-recognition/spec.md)；「高程 delta」指 [specs/member-elevation-connections/spec.md](specs/member-elevation-connections/spec.md)。每組開始前確認 proposal 的 scope，保留其他工作樹修改。

| 任務組 | Proposal | Design | Spec Requirement |
|---|---|---|---|
| 1 定義／assessment | 用語、不變事項 | D1、D2 | 人工正式條件、一支最多一組；高程 delta |
| 2 自動圖／正式投影 | 自動與人工目標、失效 lifecycle | D1、D2、D4 | 自動候選分層、Waler topology、deterministic 歧義、正式效果、canonical 重建 |
| 3 集合交易／明確移除 | 主要流程 4～7 | D3、D7 | 草稿原子套用、移除設定與重新建立必須可逆 |
| 4 保存／恢復 | 保存邊界、已確認重建方式 | D5、D7 | 人工來源保存、manual existence 與普通 auto=false 分工 |
| 5 四欄 UI | 清單定義、舊圖過期說明 | D6、D2、D7 | Review 四欄呈現、兩下拉選單、占用提示 |
| 6 最終驗證／文件 | 不變事項、Impact | Architecture Alignment、風險 | 本案所有 scenarios；未來實作完成後才全量對照 |

## 1. Formal pair definition、來源與 assessment

- [x] 1.1 在 `dxf_import/models.py`／`support_pairing.py` 定義 unordered normalized source pair、manual configured definition 與 current validity projection；保留舊 auto decisions 為獨立 compatibility facts。以 focused tests 驗證完整 handles／反向選擇去重、定義存在即 configured、沒有人工 acceptance 新模型，舊 auto 真／假不誤轉 manual。（D1、D5；定義／保存）
- [x] 1.2 實作純人工 assessment，重用現存正式 Strut、source identity 唯一性、可靠非退化軸線、同高程與 canonical terminal facts；測試空白／自我 pair／任意 ID／非 Strut／已排除／來源碰撞／缺值與高程差 1 mm 均阻擋，且不修改工程資料。（D2；人工條件、高程 delta）
- [x] 1.3 使用既有正式 axis predicates 與方向 normalization，測試 3° 可人工但不通過預設 2° 自動門檻、5°／5 mm 等號與明確超界、1,280 mm 只提醒、90% overlap 等自動設定不變；明測 W10→W20／W20→W10 等價，W10/W21 不因 chain／type 等價。（D2；canonical Waler／工程條件）
- [x] 1.4 定義 setting occupation 與可識別失效 manual reservation，候選 graph 不形成占用；測試 auto／manual／混合設定每支最多一組、失效人工仍保留可識別來源、orphan 不猜 current member，衝突資料不靠排序選 winner。（D2；每支最多一組）

## 2. 自動候選圖、唯一正式投影與人工 lifecycle

- [x] 2.1 保留完整 automatic candidate graph，另建立 uniquely resolved auto formal projection；測試 eligible 但 partner 不唯一、pending、incompatible 與混合 competing edges 都不進正式清單／無效果，原圖與 diagnostics 仍完整。舊 explicit auto true 不授予不唯一 pair 正式資格。（D1；自動分層與 topology）
- [x] 2.2 合併唯一 auto settings 與 manual definitions 成正式設定 rows，再派生 active formal pairs；測試 manual 合法可裁決 S1/S2 vs S1/S3 partner 歧義，未正式 edge 不阻擋效果，真正高程／Waler／來源／5°／5 mm／既有 occupation 仍阻擋，不能用 manual 來源優先覆蓋既有 auto pair。（D1、D2；authority boundary）
- [x] 2.3 在 `review_workflow.py`、`elevation_relations.py`、`candidate_points.py`、Waler contact／engineering-line rebuild 及 source exclusion／restore 接線 immutable manual context；測試 canonical 改變後 auto 不再唯一即撤回、manual 合法維持原 source pair、失效留列／保留占用／can_import=false、修復同來源後恢復且不改 partner。（D4；安全重建）
- [x] 2.4 讓 association、`models.py` Project 轉換／summary 與 Application initial grouping 使用同一 active formal pair contract；測試有效 pair 有單一 SharedLayoutGroup／各自 Column station／原 Beam crossing，invalid／draft／orphan／未正式 candidate 無效果，initial Zoning 實際執行時機維持既有完成交接。（D4；正式效果）
- [x] 2.5 更新 diagnostics／ProblemRecords／ReviewItems 的歧義分類與中文原因：保留完整 evidence，但 partner selection 經合法 manual 裁決後不再作未解決 blocker；測試其他真實 Waler／來源／高程問題仍阻擋、auto unresolved 不入正式清單、舊失效 explicit 指定仍可由明確問題處理命令解除。（D2、D4、D6；問題追查與 can_import）

## 3. Add／remove／exclude 的 atomic setting transaction

- [x] 3.1 擴充 Workflow immutable snapshot 與 typed 設定草稿，操作只含 add manual definition、remove manual definition、exclude formal auto pair；測試加入即增加人工／待套用列，沒有再接受一步，兩層取消、選列／搜尋／詳細開合都不改 live state／確認／revision。（D3；設定草稿）
- [x] 3.2 套用時從 source keys 重解完整集合、重驗保留 pair outcomes 及所有新增工程條件、檢查最終 occupation，staging 完成全部關聯／診斷／確認才一次 commit；測試先移除 S1/S2 再加入合法 S1/S3 可同次提交，未移除則明示原組拒絕，不產生中間雙重占用。（D3、D2；原子／唯一性）
- [x] 3.3 在 `tests/test_dxf_review_workflow.py`／`test_dxf_review_settings.py` 補 stale、待提交來源排除、偽造 validity／ID、重複設定、非法新增及注入 staging 失敗的 rollback；驗證正式定義／result／確認／revision 全不變，過期草稿要求重開，失敗保留視窗。（D3；整批拒絕）
- [x] 3.4 實作 baseline-aware 移除／排除及 no-op：committed manual 移除與 formal auto 排除只寫既有普通 auto=false，新加未提交列移除不寫拒絕；測試同組不自動回清單、可再次人工新增且來源人工、false 不占用或阻擋人工、完整集合回 baseline 不增 revision／不留第二種拒絕模型。（D3、D7；可逆重建，使用者已確認）

## 4. 人工定義 format v1 與 legacy auto compatibility

- [x] 4.1 新 `manual_double_support_pairs` v1 只保存兩支完整 normalized source identities／pair definition，origin 由區塊表示；測試有效／失效 manual 的保存形狀相同、不含 acceptance／derived validity／量測，只有已提交定義被保存，schema 5／Review version 2／正式 row shape 不變。（D5；authoritative facts）
- [x] 4.2 維持舊 `double_support_decisions` 真／假解析及往返，缺新區塊視為無 manual；測試舊 true 不被標人工、不讓 ambiguous auto 成設定、舊 false 仍抑制 auto、同 key false＋manual definition 合法共存且不抑制 manual，不虛構前版 planning 的 manual 接受格式 migration。（D1、D5、D7；舊檔相容）
- [x] 4.3 處理未知版本、不完整來源、自我 pair、source collision 及相互 occupation 的異常定義；測試問題保留、無排序 winner、不產生衝突正式列／效果、不透過完成或覆存靜默丟失；來源缺失人工紀錄仍可移除。（D5；不可安全恢復）
- [x] 4.4 相同 fingerprint 續作依當前來源／軸線／高程／terminal facts 重驗，changed fingerprint 對 manual 僅留 requires_review 紀錄；測試 ID 重編安全、同來源失效／修復、orphan／排除復原，以及不同內容即使同 ID／handles 也不搬人工效果／占用，原 auto recovery contract 保留。（D4、D5；來源 lifecycle）
- [x] 4.5 補 completed Project Open／Save 與 Pause／Resume 往返，確認人工定義與普通拒絕保留、current validity 不被當權威保存，Open／Save 不重算正式 rows／station／初始分區或歷史成果。（D5；既有 persistence 邊界）

## 5. 四欄正式設定視窗與搜尋式新增小視窗

- [x] 5.1 在 `dxf_import/dialog.py` 使用第一支撐／第二支撐／來源／狀態四欄，僅呈現唯一 auto、manual valid／invalid／orphan 與新增 draft；以 UI tests 驗證沒有採用 checkbox／接受欄／Space toggle／未採用人工模式，未正式 auto candidates 不入清單，pending 問題仍可追查。（D6；正式清單）
- [x] 5.2 接入兩個可搜尋 combobox，從目前可安全解析的既有 Strut 依來源 key 綁定及自然排序；已占用項排除或 disabled 並提示原 partner，測試搜尋占用 ID 可理解、不接受任意字串、不自動選首筆、不丟已選值；graph-only pair 可人工新增，已設定 unordered pair 不重複。（D6、D2；選項與占用）
- [x] 5.3 Assessment 摘要與預設收合詳細資訊由 Workflow 投影，正式 blocker 停用加入、auto reminders 不阻擋；測試加入後小窗關閉且直接成外層人工／待套用列，不修改幾何、Review 選取或正式 state，詳細可看 Waler／高程／來源／量測／原因。（D6；新增與 authority）
- [x] 5.4 來源對應操作區對 manual 顯示移除人工配對、對 auto 顯示排除自動配對，既有失效 auto 原指定解除保留於明確問題處理入口；測試點列只選取、沒有接受切換或隱藏恢復，移除後以人工新增重建同組來源為人工，所有命令都先改草稿。（D6、D7；既有拒絕與可逆流程）
- [x] 5.5 檢查單一新增小視窗 focus、兩層 X／取消、失敗留窗、stale 重開及成功才正式刷新；日後在 Windows 100%／125%／150% 縮放驗收四欄與兩視窗不裁切、鍵盤可完成新增，舊 `ui-mockup.png` 的五欄／checkbox 不作實作依據，不新增預覽／定位。（D6；完整操作與縮放）

## 6. 後續實作階段的回歸、文件與規格對照

- [x] 6.1 日後實作時執行最接近的 double-support／Review settings／workflow／confirmation／recovery／initial zoning／elevation relations 與新測試；新增 regression assertions：formal list 無 unresolved auto、每 Strut 最多一組設定、manual 只裁決 partner、工程 blocker 不變、invalid manual 保留與恢復、沒有接受 UI 語意。依新產品契約改寫舊 UI 斷言但保留 diagnostics／工程安全覆蓋，不刪測試來通過。（兩份 delta 整合）
- [x] 6.2 日後實作時執行 DXF／Application boundary、support adjacency geometry／phase2 及受影響 Waler rebuild／Project persistence 回歸，確認反向依賴、5°／5 mm、canonical Waler、Jack spacing／Solver 規則未改；只有實際改 Solver 才按 AGENTS 擴跑 Solver regression，不自行調參。（Architecture Alignment／不變事項）
- [x] 6.3 僅在未來實作驗證完成後，依已成立的 formal-setting workflow／owner 補長期文件必要敘述；如確有需要再補 Domain 中辨識門檻與正式規則的區分，不改 Domain／Solver 工程限制。本輪不得執行此任務或修改 docs。（proposal Impact）
- [x] 6.4 未來實作完成後才做 OpenSpec implementation verification：對照 proposal scope、design D1～D7、兩份 delta 所有 scenarios、四欄及兩視窗實際操作；記錄測試命令／結果與已知限制，執行本 change strict validation，不自動 sync／archive。本輪只做 planning strict validation 與唯讀一致性 review，不能把本項勾成完成。（Definition of Done）
