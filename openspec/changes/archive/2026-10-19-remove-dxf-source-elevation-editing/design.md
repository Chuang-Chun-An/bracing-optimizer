# 構件高程入口簡化設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | [proposal.md](proposal.md)「主要流程」「Out of Scope」 | 確認只移除來源操作，只有圍令沿用兩組分類 |
| P0 現在必讀 | 本文件 D1、D2 | 理解兩處 UI 移除與目前構件命令邊界 |
| P1 實作前閱讀 | D3、D4；兩份 [delta spec](specs/member-center-elevations/spec.md) 與 [tasks.md](tasks.md) | 修改恢復、測試或驗收時確認資料保護與回歸範圍 |
| P2 需要時再讀 | `../../../docs/ARCHITECTURE.md`「State ownership」；主保存規格「相同來源重建須恢復個別高程」 | 舊資料失敗時才追查；Solver／材料及其他 UI change 可先跳過 |

## 方案摘要

沿用 `Dialog → DXFReviewWorkflow → MemberElevations`：Dialog 只建立四組批次草稿及目前構件的個別草稿；Workflow 在使用者個別命令處確認目標為目前適用構件，再走既有 stage／commit／projection。來源清冊與 owner 綁定保留作辨識及恢復用途，不再是可選的編輯目標。

「目前構件」包含已辨識、仍待檢核的適用構件，不等於已確認或已可完成匯入；因此缺 replay key 的當次 session 編輯仍合法。「owner 綁定」是原外框／中心線共用一筆構件高程的對照，不是第二份高程。

## 決策對照

| Decision | 選擇與原因 | 被拒絕的替代方案 | 對應 spec／tasks |
| --- | --- | --- | --- |
| D1 移除兩處來源 UI | 同時移除高程視窗區塊及工程資料來源切換，讓對象與構件選取一致 | 只藏高程視窗而保留另一入口，仍會誤拆來源 | 操作 delta「四組高程視窗」「個別修改」；tasks 2.1～2.2 |
| D2 命令限制目前構件 | 在 Workflow 驗證 role／ID 唯一對應且非 catalogue-only，防止殘留來源 context 提交 | 只檢查 `source:` 字串；會把顯示格式當資格規則 | 操作 delta「個別修改」；tasks 1.1～1.2 |
| D3 保留來源與舊資料 | 保留 source catalogue、綁定與恢復，不改 schema 或辨識策略 | 刪除所有 source elevation 資料，會破壞續作及隔離 | 連接 delta「來源整合須保留高程隔離並取消來源拆分入口」；tasks 1.3、3.1 |
| D4 只維持圍令既有分組 | 不改 importer／recognition 去重範圍，回歸第一／第二層保護與 Y1A 整合 | 將全部圖層升級成工程組別，超出已確認需求 | 同上；tasks 3.2～3.4 |

## 現況與限制

動機與操作對照見 proposal。已查核的實作如下：

- `dialog.py::_open_elevation_settings` 從 `catalogue_only` subjects 建立來源下拉選單及「套用此來源」。
- `dialog.py::_update_engineering_data_panel` 透過 `elevation_source_options` 提供另一來源選單；選取會改寫 `center_elevation_context`，讓個別欄位可提交來源 ID。
- `review_workflow.py::elevation_source_options` 現行回傳目前構件加上同角色／同組來源候選，並非只列該構件自己的 constituent；移除時不能只改標籤。
- `set_member_elevation` 現行直接交由 `MemberElevations.set_individual`；後者可以透過 `_split_source` 分離 owner。純 UI 移除仍會留下使用者命令的來源目標。
- importer 的來源清冊、`elevation_context.py` 的綁定，以及 `member_elevations.py` 的 reconcile／序列化支援辨識與續作。這些責任與可見編輯入口分開。
- Y1A 以內建圖層分類初次辨識得到 16 支斜撐、32 筆 catalogue-only 斜撐來源，皆為 LINE／LWPOLYLINE 成對綁定。觀察可由 `tmp/y1a_source_catalogue_inspection/report.json` 複核；正式回歸應讀 `assets/sample_dxf/Y1A擋土支撐簡化版.dxf`，不依賴 tmp 檔。

## 目標與非目標

目標是讓使用者命令只更新目前適用構件，同一 owner 的所有證據繼續讀取一致值。非目標是刪除低階來源資料能力或改變多層工程支援；保留的內部機制不代表 UI 還要提供來源拆分。

## 設計決策

### D1：兩處來源 UI 一起移除

刪除高程視窗來源區塊、其區域變數／callbacks 與占位布局；保留四列、錯誤提示、套用／取消及視窗生命週期。工程資料面板刪除 `elevation_source_options` 呼叫、來源 picker 與切換 callback；每次刷新都由目前 `member.id` 建立 `center_elevation_context`，不沿用舊來源選取。

保留 `_commit_review_member_elevation` 的原錯誤顯示與成功刷新路徑。空白、同值、取消或無效值不建立第二套 UI mutation；現有 revision／fingerprint 保護與完成 gate 沿用。

### D2：在使用者命令邊界驗證目前構件

`DXFReviewWorkflow.set_member_elevation` 先做既有 request guard，再從 staging 用的同一 `_elevation_state()` 找出符合 `(role, member_id)` 的 subject。必須唯一且 `catalogue_only=False`，才交由原 `set_individual`；查無、非唯一或僅 catalogue-only 一律拋既有 UI 可顯示的錯誤，提示重新選取目前構件。檢查在 parser／no-op 之前，包含對來源提交空白或相同數值也拒絕。

資格不依是否有 replay key、是否已確認、字串前綴或 XY 位置判定。Column 不會出現在適用 subjects，因此保持不可設定；無 key 的目前構件仍保有 session-only 行為。純查詢 `elevation`、批次 `set_elevation_groups` 及內部 reconcile 不新增此使用者命令限制。

移除 production 已無呼叫的 `elevation_source_options` helper；同步修改其原來源選項測試為目前構件邊界的行為測試。`MemberElevations` 的來源恢復、綁定與既有低階方法不做順便清理。

### D3：保存資料與既有分離來源保持相容

保留 `source_member_catalogue`、`source_elevation_bindings`、`center_elevations`、歷史獨立來源身分及其 decoder／reconcile／工程隔離。既有 source→owner 共用 assignment 的讀值，不因刪除 picker 變成不同來源各持一個值。

舊 paused Review 曾用來源命令分離的構件，只要依原規則可恢復，就繼續出現在構件清單，並能以各自目前構件 ID 編輯。來源失配、碰撞與 requires_review 的拒絕／待確認語意不變。完成匯入後的 Project 同樣不經此 UI 重新解釋或遷移。

既有來源測試中，使用舊公開命令製造「已分離」前置條件者，改以可解碼的舊版 serialized fixture 或低階測試資料建立條件；保留不同高程隔離、HATCH suppression、LINE merge、同值不重併及磁碟續作斷言。原本要求來源可編輯的產品測試則依新規格改為來源拒絕及目前構件可編輯，不能整批刪測試或降低工程斷言。

### D4：維持圍令兩組與原辨識策略

本次不改 `importer.py`／`recognition.py` 的整合演算法，也不增加 `layer_roles.py` 的用途值。圍令第一／第二層在同高程仍不跨組合併；同高程幾何問題照原規格回報。其他兩圖層都分類為斜撐時仍走原去重範圍，不能用「刪掉來源 UI」推導出新圖層隔離保證。

Y1A 驗收應確認 16 支斜撐、每支 LINE／LWPOLYLINE 綁定及 B5 的 `CF856`／`CF85A` 對照。編輯 B5 共用高程後仍保留 16 支及來源綁定；關係、確認或問題可依高程合理改變。這些數量只針對該實檔與內建分類，不作通用材料或構件數規則。

## Architecture Alignment

沿用既有 Architecture，不新增 layer 或 dependency：

- Presentation（DXF Dialog）持有草稿與目前選取，只移除來源選取 UI。
- DXF Workflow 擁有 subject 資格、交易與 canonical state；新增的目標檢查放在既有使用者命令邊界。
- `MemberElevations`／來源 context 保有高程與綁定的 single source of truth，Dialog 不複製來源映射或工程規則。
- Domain 高程精度、工程完全相等條件、Application 的 Main 修改與 Solver validation 均保持。

工程資料、批次、續作、diagnostics 及 Preview 仍讀相同 snapshot／來源 context，不建立替代數值或旁路。實作完成後，只更新 `docs/ARCHITECTURE.md` 的來源改值敘述與 `docs/WORKFLOW.md` 的高程操作範圍；Domain／Solver 沒有政策變更，不修改其規則。

## 相容性與遷移計畫

無 schema migration，無依賴更新，無來源檔案寫回。交付包含移除兩處 UI、命令資格檢查與相關測試；保存 round-trip 比對來源值／綁定及既有構件身分。單純開啟或取消不應產生 dirty；明確保存的檔案 I/O 沿原規則執行，不為本案重置工程資料。

若需回退，可回復本案 UI 與命令限制；保存格式未變，不需要逆向資料轉換。封存時才同步本 change 的 delta 主規格；規劃階段不改長期文件為已實作。

## 風險與取捨

- 只刪一處 UI 仍留另一入口 → D1 同時驗證兩處實際 widget 與提交目標。
- 嚴格檢查誤擋尚未確認或無 key 構件 → D2 只檢查目前 subject 資格，保留 session-only 回歸。
- 測試改寫時誤刪來源隔離保護 → D3 保留 serialized 舊資料情境與工程斷言，拒絕僅刪測試。
- 既有工作樹及另一清單 UI change 也修改 Dialog → 僅編輯兩個高程方法與相關命令，不覆寫整檔；先確認當下工作樹，不把原差異歸入本案。
- 未來出現其他構件多層需求 → 另案設計；本次明確接受取消使用者來源拆分能力。

## 未決事項

無需求層級未決事項；widget 測試沿用現有 fake UI 或 Tk 測試基礎，屬實作選擇，不改驗收行為。
