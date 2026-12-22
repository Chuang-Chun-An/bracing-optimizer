# 開發歷程

本文件保存專案的長期開發紀錄。Codex／OpenSpec 封存紀錄由 archive workflow
自動維護；GPT、Copilot、LINE、會議及其他來源可由使用者補充。

## Codex／OpenSpec 封存紀錄

<!-- codex-archive-log:start -->

<!-- codex-archive-log:entry-start key="2026-12-22-join-late-recognized-members-to-design-zone" -->
### 2026-12-22｜`join-late-recognized-members-to-design-zone`

- Archive：[openspec/changes/archive/2026-12-22-join-late-recognized-members-to-design-zone](../openspec/changes/archive/2026-12-22-join-late-recognized-members-to-design-zone)
- 完成內容：排除來源或修改分區後才辨識出的構件（如 Y29 排除重疊圍令後出現的 30 支角撐），若同類構件都在同一個分區且該分區已有此類形式，會自動加入該分區；先前已出現或被使用者移出分區的構件、還原的來源與人工構件不受影響。
- Capabilities：`dxf-review-initial-design-settings`
- 驗證：tasks 全部完成；focused、boundary、full --clean 結束碼 0（4780 通過、新失敗 0）；openspec validate --strict 通過
- Specs：已同步 dxf-review-initial-design-settings（新增 1 項、修改 1 項）
<!-- codex-archive-log:entry-end key="2026-12-22-join-late-recognized-members-to-design-zone" -->

<!-- codex-archive-log:entry-start key="2026-12-22-recognize-corner-braces-on-switched-off-layers" -->
### 2026-12-22｜`recognize-corner-braces-on-switched-off-layers`

- Archive：[openspec/changes/archive/2026-12-22-recognize-corner-braces-on-switched-off-layers](../openspec/changes/archive/2026-12-22-recognize-corner-braces-on-switched-off-layers)
- 完成內容：被指定為角撐的圖層在 CAD 關閉時，角撐照常辨識，結果與圖層打開相同（Y29 專案圖角撐 0→52 支、「無法完成檢核」錯誤 82→0 則）；圖層凍結、圖元單獨隱藏、同一來源部分關閉仍拒絕，並以白話寫出原因與處理方式。四張範例圖結果不變。
- Capabilities：`dxf-corner-brace-normalization-scope-proof`、`dxf-review-engineering-data-presentation`
- 驗證：10/10 tasks complete；full --clean 通過（HEAD e47e169d 含本案，4762 passed，新失敗 0）；四張範例圖快照逐位元相同
- Specs：已同步 dxf-corner-brace-normalization-scope-proof、dxf-review-engineering-data-presentation
<!-- codex-archive-log:entry-end key="2026-12-22-recognize-corner-braces-on-switched-off-layers" -->

<!-- codex-archive-log:entry-start key="2026-12-22-speed-up-dxf-review-apply-steps" -->
### 2026-12-22｜`speed-up-dxf-review-apply-steps`

- Archive：[openspec/changes/archive/2026-12-22-speed-up-dxf-review-apply-steps](../openspec/changes/archive/2026-12-22-speed-up-dxf-review-apply-steps)
- 完成內容：加快 Y29 操作中三個慢步驟，結果不變：問題清單建立時角撐連接檢查每次只算一次（排除與 LISP 預覽約快 2～3 倍）；雙路支撐視窗的設定摘要改用等價的快速算法（開啟 47.8→7.2 秒）；排除、還原或改高程後的成果帶上版本標記，暫停後重開可沿用（92→2.5 秒）。同時修正排除採用後略過整理步驟、材料來源標記變空的舊問題。
- Capabilities：`dxf-source-exclusion-workflow`、`paused-dxf-review-source-relink`
- 驗證：13/13 tasks complete；full --clean 通過（HEAD e47e169d，4762 passed，新失敗 0）；Y29 新舊逐步比較只有材料標記差異
- Specs：已同步 dxf-source-exclusion-workflow、paused-dxf-review-source-relink
<!-- codex-archive-log:entry-end key="2026-12-22-speed-up-dxf-review-apply-steps" -->

<!-- codex-archive-log:entry-start key="2026-12-22-defer-beam-relation-preview-until-beam-page" -->
### 2026-12-22｜`defer-beam-relation-preview-until-beam-page`

- Archive：[openspec/changes/archive/2026-12-22-defer-beam-relation-preview-until-beam-page](../openspec/changes/archive/2026-12-22-defer-beam-relation-preview-until-beam-page)
- 完成內容：設計分區與型式視窗改成切到托梁頁才重算托梁關聯，在分區頁移動構件或開啟視窗不再重算整張圖的連接（Y29 每次約 2.4～5 秒降到 0.02 秒以內），關聯結果不變。
- Capabilities：`auxiliary-design-members`
- 驗證：6/6 tasks complete；full --clean 通過（HEAD 499b4d36，passed 4751、skipped 1、新失敗 0）；Y29 新舊比較關聯文字與草稿相同
- Specs：已同步 auxiliary-design-members（托梁必須獨立設定並顯示跨區關聯）；86 份主規格驗證通過
<!-- codex-archive-log:entry-end key="2026-12-22-defer-beam-relation-preview-until-beam-page" -->

<!-- codex-archive-log:entry-start key="2026-12-21-clean-unused-code-and-skipped-tests" -->
### 2026-12-21｜`clean-unused-code-and-skipped-tests`

- Archive：[openspec/changes/archive/2026-12-21-clean-unused-code-and-skipped-tests](../openspec/changes/archive/2026-12-21-clean-unused-code-and-skipped-tests)
- 完成內容：刪除 14 個沒人用的 DXF 函式／類別與舊 raw_sources 分支（約 580 行），相關測試改接正式流程；長期跳過的 54 個測試恢復 48 個、刪除 5 個、1 個因太慢維持跳過。四份範例圖辨識結果不變。
- Capabilities：無 spec-level capability
- 驗證：18/18 tasks complete；full --clean 通過（HEAD 2cd476f6，passed 4735、skipped 1、新失敗 0）；四份範例圖快照逐位元相同；Codex 審查 3 次
- Specs：skip_specs：無規格變更
<!-- codex-archive-log:entry-end key="2026-12-21-clean-unused-code-and-skipped-tests" -->

<!-- codex-archive-log:entry-start key="2026-12-21-remove-retired-corner-brace-recognizer" -->
### 2026-12-21｜`remove-retired-corner-brace-recognizer`

- Archive：[openspec/changes/archive/2026-12-21-remove-retired-corner-brace-recognizer](../openspec/changes/archive/2026-12-21-remove-retired-corner-brace-recognizer)
- 完成內容：刪除正式流程早已不呼叫的舊角撐辨識程式（6 個函式）與只測它的測試；以舊程式產生資料的測試改用現行統一核心，退役測試改為檢查名稱不存在，並移除兩個只由舊程式產生的診斷代碼。範例圖辨識結果刪除前後完全相同。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-normalization-scope-proof`
- 驗證：15/15 tasks 完成；full --clean 通過（passed 4686、新失敗 0）
- Specs：已同步：dxf-corner-brace-canonical-finite-support-core R8/R9、dxf-corner-brace-normalization-scope-proof R6
<!-- codex-archive-log:entry-end key="2026-12-21-remove-retired-corner-brace-recognizer" -->

<!-- codex-archive-log:entry-start key="2026-12-20-lazy-load-dxf-dialog" -->
### 2026-12-20｜`lazy-load-dxf-dialog`

- Archive：[openspec/changes/archive/2026-12-20-lazy-load-dxf-dialog](../openspec/changes/archive/2026-12-20-lazy-load-dxf-dialog)
- 完成內容：`dxf_import` 套件入口改為延後載入公開名稱，只使用 DXF 資料結構、審查流程或存檔檢查時不再載入 Tkinter 與 DXF 視窗程式（匯入資料結構 2.36 秒 → 0.17 秒）；公開 API 不變。架構文件補記存檔程式與 cad_builder 對 DXF 子系統的既有依賴。
- Capabilities：`dxf-import-package-boundary`
- 驗證：tasks 全部完成；focused、boundary 通過；full --clean exit 0（新失敗 0，6 個已知偶發重跑通過）；Codex 審查 4 點全部成立並修正
- Specs：新增 main spec dxf-import-package-boundary（2 項 Requirement）
<!-- codex-archive-log:entry-end key="2026-12-20-lazy-load-dxf-dialog" -->

<!-- codex-archive-log:entry-start key="2026-12-19-name-waler-envelope-sources" -->
### 2026-12-19｜`name-waler-envelope-sources`

- Archive：[openspec/changes/archive/2026-12-19-name-waler-envelope-sources](../openspec/changes/archive/2026-12-19-name-waler-envelope-sources)
- 完成內容：圍令外框分析產生的其他錯誤（補缺口後多種外框、互相重疊的外框、組不出完整外框）也改為「圍令來源 <handle> <白話原因>；請檢查來源圖元。」，審查清單會顯示成「W15（16A349）」這種可定位的代號；錯誤代碼、嚴重度與是否擋住匯入不變。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：tasks 全部完成；focused、boundary 通過；full --clean 0 新失敗，1 模組在高負載下逾時、單獨重跑 9/9 通過
- Specs：已同步 dxf-review-engineering-data-presentation（MODIFIED 1 項）
<!-- codex-archive-log:entry-end key="2026-12-19-name-waler-envelope-sources" -->

<!-- codex-archive-log:entry-start key="2026-12-18-plain-ambiguous-waler-envelope-message" -->
### 2026-12-18｜`plain-ambiguous-waler-envelope-message`

- Archive：[openspec/changes/archive/2026-12-18-plain-ambiguous-waler-envelope-message](../openspec/changes/archive/2026-12-18-plain-ambiguous-waler-envelope-message)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：tasks 全部完成；focused、boundary 通過；full --clean 唯一新失敗為焦點偶發，使用者決定列為偶發
- Specs：已同步 dxf-review-engineering-data-presentation（新增 1 條 Requirement），validate --specs --strict 85/85
<!-- codex-archive-log:entry-end key="2026-12-18-plain-ambiguous-waler-envelope-message" -->

<!-- codex-archive-log:entry-start key="2026-12-18-explain-provisional-waler-brace-endpoints" -->
### 2026-12-18｜`explain-provisional-waler-brace-endpoints`

- Archive：[openspec/changes/archive/2026-12-18-explain-provisional-waler-brace-endpoints](../openspec/changes/archive/2026-12-18-explain-provisional-waler-brace-endpoints)
- 完成內容：斜撐端點碰到接觸面未確定的圍令時，斜撐自己報未連接（只算正式接觸面的端點，辨識與重新連接一致）並加註原因；高程也不同時兩個原因並列；套用前提醒依原因區分（接觸面未確定、競爭、距離）。範例圖只有 y29 B28、B29 加註改變。
- Capabilities：`brace-axis-waler-extension`、`member-elevation-connections`
- 驗證：4/4 artifacts、10/10 tasks 完成；focused、boundary 通過；full --clean 新失敗 2 個 GUI 焦點測試列為偶發（使用者決定）
- Specs：已同步 brace-axis-waler-extension、member-elevation-connections 主規格；openspec validate --specs --strict 85/85
<!-- codex-archive-log:entry-end key="2026-12-18-explain-provisional-waler-brace-endpoints" -->

<!-- codex-archive-log:entry-start key="2026-12-18-unify-manual-brace-reconnect-rule" -->
### 2026-12-18｜`unify-manual-brace-reconnect-rule`

- Archive：[openspec/changes/archive/2026-12-18-unify-manual-brace-reconnect-rule](../openspec/changes/archive/2026-12-18-unify-manual-brace-reconnect-rule)
- 完成內容：人工端點斜撐（cad_manual、manual_candidate_points）的正式重新連接、高程加註、待補試算與套用前提醒，改用與辨識相同的圍令外框端點規則（可延伸 <= 600 mm、端點取軸線交點、接觸面未確定的圍令不可作端點）；高程加註排除接觸面未確定的圍令（y29 B28、B29 少了加註）。
- Capabilities：`brace-axis-waler-extension`、`member-elevation-connections`
- 驗證：全部文件與 10 項任務完成；full --clean（4f2fe9b0）exit 0，新失敗 0
- Specs：已同步 brace-axis-waler-extension、member-elevation-connections 主規格，openspec validate --specs --strict 85/85 通過
<!-- codex-archive-log:entry-end key="2026-12-18-unify-manual-brace-reconnect-rule" -->

<!-- codex-archive-log:entry-start key="2026-12-17-unify-brace-reconnect-rule" -->
### 2026-12-17｜`unify-brace-reconnect-rule`

- Archive：[openspec/changes/archive/2026-12-17-unify-brace-reconnect-rule](../openspec/changes/archive/2026-12-17-unify-brace-reconnect-rule)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`brace-axis-waler-extension`、`member-elevation-connections`
- 驗證：artifacts 4/4 完成；tasks 14/14 完成；focused、boundary、full --clean 結束碼 0；Codex review_1 已處理
- Specs：已同步：brace-axis-waler-extension（ADDED 1）、member-elevation-connections（MODIFIED 1）
<!-- codex-archive-log:entry-end key="2026-12-17-unify-brace-reconnect-rule" -->

<!-- codex-archive-log:entry-start key="2026-12-17-fix-brace-initial-zone-and-elevation-messages" -->
### 2026-12-17｜`fix-brace-initial-zone-and-elevation-messages`

- Archive：[openspec/changes/archive/2026-12-17-fix-brace-initial-zone-and-elevation-messages](../openspec/changes/archive/2026-12-17-fix-brace-initial-zone-and-elevation-messages)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`dxf-review-initial-design-settings`、`member-elevation-connections`
- 驗證：tasks 全部完成；focused 456 passed、boundary 27/27；full --clean 唯一新失敗為已登記偶發 GUI 測試（單獨模組 5/5）；Codex 審查 3 輪
- Specs：已同步 dxf-review-initial-design-settings、member-elevation-connections 主規格（ADDED 各 1）；openspec validate --specs 85/85
<!-- codex-archive-log:entry-end key="2026-12-17-fix-brace-initial-zone-and-elevation-messages" -->

<!-- codex-archive-log:entry-start key="2026-12-17-skip-connector-lines-in-corner-brace-blocks" -->
### 2026-12-17｜`skip-connector-lines-in-corner-brace-blocks`

- Archive：[openspec/changes/archive/2026-12-17-skip-connector-lines-in-corner-brace-blocks](../openspec/changes/archive/2026-12-17-skip-connector-lines-in-corner-brace-blocks)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`dxf-corner-brace-body-group-selection`
- 驗證：全部 artifact 與 tasks 完成；focused、boundary 通過；full --clean 無本案相關失敗（GUI 焦點偶發已列清單）；Codex 審查完成
- Specs：已同步至主規格並通過 validation
<!-- codex-archive-log:entry-end key="2026-12-17-skip-connector-lines-in-corner-brace-blocks" -->

<!-- codex-archive-log:entry-start key="2026-12-17-bind-design-zones-through-corner-brace-repair" -->
### 2026-12-17｜`bind-design-zones-through-corner-brace-repair`

- Archive：[openspec/changes/archive/2026-12-17-bind-design-zones-through-corner-brace-repair](../openspec/changes/archive/2026-12-17-bind-design-zones-through-corner-brace-repair)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`support-design-zone-settings`
- 驗證：全部 artifact 與 tasks 完成；focused、boundary 通過；full --clean 無本案相關失敗（GUI 焦點偶發已列清單）；Codex 審查完成
- Specs：已同步至主規格並通過 validation
<!-- codex-archive-log:entry-end key="2026-12-17-bind-design-zones-through-corner-brace-repair" -->

<!-- codex-archive-log:entry-start key="2026-12-16-relax-double-waler-pair-corner-brace-blocking" -->
### 2026-12-16｜`relax-double-waler-pair-corner-brace-blocking`

- Archive：[openspec/changes/archive/2026-12-16-relax-double-waler-pair-corner-brace-blocking](../openspec/changes/archive/2026-12-16-relax-double-waler-pair-corner-brace-blocking)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`dxf-double-waler-settings`、`dxf-review-engineering-data-presentation`
- 驗證：全部工作完成；full --clean 通過（新偶發經使用者 2026-12-16 決定列入 KNOWN_FAILING §1.3）
- Specs：已同步主規格（openspec archive，validate --specs --strict 85 項通過）
<!-- codex-archive-log:entry-end key="2026-12-16-relax-double-waler-pair-corner-brace-blocking" -->

<!-- codex-archive-log:entry-start key="2026-12-16-fix-review-resume-preservation" -->
### 2026-12-16｜`fix-review-resume-preservation`

- Archive：[openspec/changes/archive/2026-12-16-fix-review-resume-preservation](../openspec/changes/archive/2026-12-16-fix-review-resume-preservation)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`paused-dxf-review-source-relink`
- 驗證：全部工作完成；full --clean 通過（新偶發經使用者 2026-12-16 決定列入 KNOWN_FAILING §1.3）
- Specs：已同步主規格（openspec archive，validate --specs --strict 85 項通過）
<!-- codex-archive-log:entry-end key="2026-12-16-fix-review-resume-preservation" -->

<!-- codex-archive-log:entry-start key="2026-12-16-recover-elevation-blocked-block-struts" -->
### 2026-12-16｜`recover-elevation-blocked-block-struts`

- Archive：[openspec/changes/archive/2026-12-16-recover-elevation-blocked-block-struts](../openspec/changes/archive/2026-12-16-recover-elevation-blocked-block-struts)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`member-elevation-connections`
- 驗證：4/4 artifacts 完成；tasks 全部完成；全套 clean 驗證通過（eb2bdebc）
- Specs：member-elevation-connections 已同步 3 條 MODIFIED requirements，validate --strict 通過
<!-- codex-archive-log:entry-end key="2026-12-16-recover-elevation-blocked-block-struts" -->

<!-- codex-archive-log:entry-start key="2026-12-15-explain-missing-elevation-blocking" -->
### 2026-12-15｜`explain-missing-elevation-blocking`

- Archive：[openspec/changes/archive/2026-12-15-explain-missing-elevation-blocking](../openspec/changes/archive/2026-12-15-explain-missing-elevation-blocking)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`member-elevation-connections`
- 驗證：全部 artifact 完成，tasks 15/15；全套 clean 驗收通過（新失敗 0）
- Specs：member-elevation-connections 新增 2 條 Requirement，已同步主規格
<!-- codex-archive-log:entry-end key="2026-12-15-explain-missing-elevation-blocking" -->

<!-- codex-archive-log:entry-start key="2026-12-15-speed-up-corner-brace-hot-paths" -->
### 2026-12-15｜`speed-up-corner-brace-hot-paths`

- Archive：[openspec/changes/archive/2026-12-15-speed-up-corner-brace-hot-paths](../openspec/changes/archive/2026-12-15-speed-up-corner-brace-hot-paths)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`
- 驗證：artifacts 4/4 done；tasks 全部完成；全套 clean 驗收經使用者決定新增 1 個偶發後重新判定通過
- Specs：R11 已同步至 dxf-corner-brace-canonical-finite-support-core 主規格
<!-- codex-archive-log:entry-end key="2026-12-15-speed-up-corner-brace-hot-paths" -->

<!-- codex-archive-log:entry-start key="2026-12-15-add-local-verification-entrypoint" -->
### 2026-12-15｜`add-local-verification-entrypoint`

- Archive：[openspec/changes/archive/2026-12-15-add-local-verification-entrypoint](../openspec/changes/archive/2026-12-15-add-local-verification-entrypoint)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`local-verification`、`regression-test-baseline`
- 驗證：artifacts 4/4 完成；tasks 17/17 完成；全套驗收以新清單判定通過（verification.md）
- Specs：已同步：新增 local-verification 主規格；regression-test-baseline 新增 1 條 Requirement；兩份主規格 strict validation 通過
<!-- codex-archive-log:entry-end key="2026-12-15-add-local-verification-entrypoint" -->

<!-- codex-archive-log:entry-start key="2026-12-10-add-cad-waler-source-repair" -->
### 2026-12-10｜`add-cad-waler-source-repair`

- Archive：[openspec/changes/archive/2026-12-10-add-cad-waler-source-repair](../openspec/changes/archive/2026-12-10-add-cad-waler-source-repair)
- 完成內容：擴充 Waler 工程線修補目標，納入 active、未排除、完整且零 durable Waler subject 佔用的 unresolved root source。；以 source occupancy resolver 取代「目前沒有 visible Waler」的簡化判斷；hidden、split、orphan、manual、requires-review 與衝突 subject 都會阻止 source-create。；將 CAD bridge 擴充為 request-envelope handshake；repair event 必須能證明它屬於目前 APP session 的目前 generation。
- Capabilities：`dxf-waler-engineering-line-repair`、`paused-dxf-review-source-relink`
- 驗證：Artifacts 4/4 done; tasks 40/40 complete; openspec validate --strict passed; openspec validate --specs passed
- Specs：Synced dxf-waler-engineering-line-repair and paused-dxf-review-source-relink; post-sync requirement comparison passed
<!-- codex-archive-log:entry-end key="2026-12-10-add-cad-waler-source-repair" -->

<!-- codex-archive-log:entry-start key="2026-12-10-classify-default-elevation-connections-as-pending" -->
### 2026-12-10｜`classify-default-elevation-connections-as-pending`

- Archive：[openspec/changes/archive/2026-12-10-classify-default-elevation-connections-as-pending](../openspec/changes/archive/2026-12-10-classify-default-elevation-connections-as-pending)
- 完成內容：圍令來源可分離出多個完整圍令外框（y29 第一層 W15，來源 16A349）時，錯誤說明改為白話並寫出來源，審查清單顯示為「圍令來源 W15（16A349） 可拆出多支完整圍令…」；代碼、嚴重度與阻擋不變。
- Capabilities：`brace-axis-waler-extension`、`dxf-elevation-pending-connections`、`dxf-review-engineering-data-presentation`、`support-design-zone-settings`
- 驗證：Artifacts complete; tasks 25/25 complete; focused regression tests 7 passed; strict OpenSpec validation passed
- Specs：Synced 4 delta specs to main specs; post-sync comparison complete; 83 main specs strict validation passed
<!-- codex-archive-log:entry-end key="2026-12-10-classify-default-elevation-connections-as-pending" -->

<!-- codex-archive-log:entry-start key="2026-12-08-simplify-corner-brace-activation-lifecycle" -->
### 2026-12-08｜`simplify-corner-brace-activation-lifecycle`

- Archive：[openspec/changes/archive/2026-12-08-simplify-corner-brace-activation-lifecycle](../openspec/changes/archive/2026-12-08-simplify-corner-brace-activation-lifecycle)
- 完成內容：退役 `_CornerBraceRecognitionOperation.candidates()` 的私有 `_roles` 提前計算分支及 `shadow_admissions()`；保留 protected legacy deferred 與晚期 activation。；移除無 reader 的 `_CornerBraceRootRoute.legacy_bodies`，不連帶清除其他仍用於診斷或測試觀測的欄位。；在現有 activation 模組內集中少量狀態轉換入口；不新增通用 state-machine 框架、不改 exact route type、不搬 registry 責任。
- Capabilities：無 spec-level capability
- 驗證：Artifacts complete; 13/13 tasks complete; implementation verification with restrictions retained. 48 related modules: 755 cases, 731 passed, 5 failed cases, 7 error cases, 12 skipped; all 12 nonpassing cases reproduced at the same point with pre-change source, no observed new regression. Four formal corpora exact World/Review equivalence; Y05 76 formal/264 Bodies retained. Archive-time change strict passed. No full-repository green claim; performance inconclusive and separate double-Waler cost retained.
- Specs：skip_specs: true; no delta specs; no sync required; main specs unchanged; archive-time strict main-spec validation 82/82 passed.
<!-- codex-archive-log:entry-end key="2026-12-08-simplify-corner-brace-activation-lifecycle" -->

<!-- codex-archive-log:entry-start key="2026-12-07-skip-corner-brace-template-outline-reanalysis" -->
### 2026-12-07｜`skip-corner-brace-template-outline-reanalysis`

- Archive：[openspec/changes/archive/2026-12-07-skip-corner-brace-template-outline-reanalysis](../openspec/changes/archive/2026-12-07-skip-corner-brace-template-outline-reanalysis)
- 完成內容：**2026-12-06 核准範圍修訂**：本 change 僅納入供模板使用的完整清冊／可靠本體／獨立性／誤差資格、多組模板及其必要 consumer 接線；移出一般 principal 分組缺口修補，不改一般分組或本體選擇行為。；建立者可以保存已由純本體證據可靠辨認、但當地連接失敗的組；不能從失敗或同分候選猜一支本體。；合格後續實例只省略重型端部分析；Terminal cuts、carrier witness、工程線選項／候選點及來源清冊保持。
- Capabilities：`dxf-corner-brace-block-body-template`、`dxf-corner-brace-body-group-selection`、`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-end-plate-ownership`、`dxf-corner-brace-normalization-scope-proof`、`dxf-corner-brace-visible-finite-support`
- 驗證：27/27 tasks完成；change strict通過；既有安全/交易/boundary 68/68通過；原suite 4438項：4351 passed、23 failures、13 errors、51 skipped，剩35案例為B32/C3，未稱全綠；Y05 76 formal/264 Bodies保持；效能inconclusive，另有已確認且未修復的雙圍令簽章效能成本
- Specs：6份main specs已同步：新增T8 1項、修改26項；27項逐筆符合delta、全部原有scenarios與未涉及requirements保留；main specs strict 82/82通過
<!-- codex-archive-log:entry-end key="2026-12-07-skip-corner-brace-template-outline-reanalysis" -->

<!-- codex-archive-log:entry-start key="2026-12-05-preserve-double-waler-identity-through-connection-errors" -->
### 2026-12-05｜`preserve-double-waler-identity-through-connection-errors`

- Archive：[openspec/changes/archive/2026-12-05-preserve-double-waler-identity-through-connection-errors](../openspec/changes/archive/2026-12-05-preserve-double-waler-identity-through-connection-errors)
- 完成內容：對完整原同源 auto assembly，分開判斷「雙圍令身分／原組工程線 proof」與「目前連接及禁止點是否完整」。；只屬於有連接側的 CornerBrace／支撐／斜撐 blocker，不得單靠共同 root handle 撤回無連接側的原組工程線。；將直接連接 blocker 投影至有連接的 Waler 為 error，並將同一 blocker 以伙伴連動原因投影至另一支 Waler。
- Capabilities：`dxf-double-waler-settings`、`dxf-review-engineering-data-presentation`
- 驗證：Artifacts complete; tasks 24/24. Archive-time strict change validation passed; implementation test evidence retained in verification.md. Known unrelated parser failure retained: tests.test_double_waler_sources.DoubleWalerSourceTests.test_both_child_manual_inputs_capture_and_replay_without_root_collision; no full-repository green claim.
- Specs：Both delta capabilities synced to main specs: 1 modified and 2 added requirements. All delta requirements re-compared, prior scenarios and unrelated requirements preserved; openspec validate --specs passed 82/82.
<!-- codex-archive-log:entry-end key="2026-12-05-preserve-double-waler-identity-through-connection-errors" -->

<!-- codex-archive-log:entry-start key="2026-12-05-add-dxf-recognition-progress-feedback" -->
### 2026-12-05｜`add-dxf-recognition-progress-feedback`

- Archive：[openspec/changes/archive/2026-12-05-add-dxf-recognition-progress-feedback](../openspec/changes/archive/2026-12-05-add-dxf-recognition-progress-feedback)
- 完成內容：新增 10 個固定、可理解的辨識粗階段：準備來源與圖層、辨識圍令、辨識支撐、辨識斜撐、辨識角撐、辨識中間柱、辨識托梁、建立工程關聯、驗證辨識結果、建立檢核畫面。；DXF Review 左下方狀態區在執行期間顯示目前 `n/10` 階段、階段名稱、適用時的圖層名稱及已耗時。；使用不定進度提示；`n/10` 明確代表流程位置，不代表已花費或剩餘時間比例。
- Capabilities：`dxf-recognition-progress-feedback`
- 驗證：4/4 artifacts done; 16/16 tasks complete; implementation verification report checked; strict change validation passed
- Specs：Synced dxf-recognition-progress-feedback: 5 requirements, 13 scenarios; exact comparison passed; main specs validation 82 passed, 0 failed
<!-- codex-archive-log:entry-end key="2026-12-05-add-dxf-recognition-progress-feedback" -->

<!-- codex-archive-log:entry-start key="2026-12-05-reuse-corner-brace-block-body-templates" -->
### 2026-12-05｜`reuse-corner-brace-block-body-templates`

- Archive：[openspec/changes/archive/2026-12-05-reuse-corner-brace-block-body-templates](../openspec/changes/archive/2026-12-05-reuse-corner-brace-block-body-templates)
- 完成內容：新增狹義、operation-local 的 Block 本體模板路徑，第一版僅支援完整可證來源的頂層、單一已證明單位、無 clipping／nested INSERT、單位正縮放與標準 XY 平面的平移／旋轉。；新增同 root 的不可變支持證據檢核結果重用；保留 consumer 當下的 authority／context 及逐 Body 有限來源檢查。；**行為變更**：合格模板實例使用第一支的本體幾何，不要求與其自行重選完全相同，也不再產生每個舊候選。Formal 結果數、工程關係與真正阻擋仍須逐筆驗收。
- Capabilities：`dxf-corner-brace-block-body-template`、`dxf-corner-brace-body-group-selection`、`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-normalization-scope-proof`、`dxf-corner-brace-visible-finite-support`
- 驗證：All 4 artifacts and 29/29 tasks complete; implementation verification and change strict passed. Y05 formal 76 and relationship identities preserved; 8 prototypes, 67 template hits, 1 full fallback; T7 geometry budgets passed. Formal GUI suite 4355: 4270 passed, 23 failed cases, 11 error cases, 51 skipped; raw blocks B38/C2/D1, outstanding new product regressions 0. Remaining existing and environment cases retained; two test-only observer migrations separately verified. Five matched normal-wall pairs: median 99.485826 to 74.884979 seconds, reduction 24.600847 seconds (24.7%). Separate root-reuse/template attribution remains single-observer evidence; historical B1/B2 performance inconclusive remains; no fixed 70-second promise.
- Specs：Synced 5 capabilities: 7 requirements added, 16 modified, 120 delta scenarios; all 23 blocks exact, 14 unaffected requirements and all old scenarios/Purpose preserved. Main specs strict 81/81 and change strict passed. See evidence/archive-sync/sync-report.md.
<!-- codex-archive-log:entry-end key="2026-12-05-reuse-corner-brace-block-body-templates" -->

<!-- codex-archive-log:entry-start key="2026-12-03-select-complete-corner-brace-body-per-source-group" -->
### 2026-12-03｜`select-complete-corner-brace-body-per-source-group`

- Archive：[openspec/changes/archive/2026-12-03-select-complete-corner-brace-body-per-source-group](../openspec/changes/archive/2026-12-03-select-complete-corner-brace-body-per-source-group)
- 完成內容：新增 operation-local 分組、完整度排序及 active／落選處置證據，保留原 root owner。；**行為相容性變更**：已證明單位內不再要求所有替代幾何都先被證偽；以完整度選唯一最佳本體，並讓其落選假設退出獨立競爭。；端板附屬證明仍使用既有幾何規則；另行選擇落選者不會被標為已證明附屬。跨組 active 本體的真實衝突仍阻擋。
- Capabilities：`dxf-corner-brace-body-group-selection`、`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-end-plate-ownership`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-visible-finite-support`
- 驗證：Artifacts 4/4 and tasks 30/30 complete; verified with warnings, CRITICAL 0. Y05 formal 76 with original 60 and all 602 Body/admission facts retained. Formal GUI suite 4302: 4217 passed, 24 failure methods, 10 error methods, 51 skipped; 41 blocks A0/B38/C2/D1, no confirmed B2 regression. Final metadata delta supplemented by focused/boundary/Replay and full Y05 comparison; suite snapshot limitation and protected Resume review requirement retained. Full wall-time performance inconclusive; no speedup claim.
- Specs：Synced 5 capabilities: 5 requirements added, 8 modified, 114 delta scenarios; all 13 blocks exact, 27 unaffected requirements and all old scenarios/Purpose preserved. Main specs strict 80/80 and change strict passed. See evidence/archive-sync/sync-report.md.
<!-- codex-archive-log:entry-end key="2026-12-03-select-complete-corner-brace-body-per-source-group" -->

<!-- codex-archive-log:entry-start key="2026-12-01-require-unassign-before-zone-reassignment" -->
### 2026-12-01｜`require-unassign-before-zone-reassignment`

- Archive：[openspec/changes/archive/2026-12-01-require-unassign-before-zone-reassignment](../openspec/changes/archive/2026-12-01-require-unassign-before-zone-reassignment)
- 完成內容：**BREAKING**：移除從其他分區直接加入目前分區的操作；既有一步改派改為先退出、再加入。；左側可加入清單只顯示目前未分區且具加入資格的同類構件，不顯示其他分區構件。；向右搬移只接受搬移當下仍未分區的明確選取構件；過期或偽造的別區選取不得覆寫原歸屬。
- Capabilities：`support-design-zone-settings`
- 驗證：All 4 artifacts complete; all 9 tasks complete; focused GUI tests 27/27 passed; non-GUI regression 9/9 passed; strict change validation passed
- Specs：Synced support-design-zone-settings delta to main spec; openspec validate --specs passed 79/79
<!-- codex-archive-log:entry-end key="2026-12-01-require-unassign-before-zone-reassignment" -->

<!-- codex-archive-log:entry-start key="2026-12-01-gate-corner-brace-by-visible-body-length" -->
### 2026-12-01｜`gate-corner-brace-by-visible-body-length`

- Archive：[openspec/changes/archive/2026-12-01-gate-corner-brace-by-visible-body-length](../openspec/changes/archive/2026-12-01-gate-corner-brace-by-visible-body-length)
- 完成內容：**BREAKING recognition policy**：以「任一側可見聯集長度 `> 0.5 × (D - 600 mm)`」取代automatic eligibility中的雙側coverage、逐gap occluder及complete／occluded分類。；**BREAKING processing order**：在Terminal／Contour／Ownership前，對每個provisional Body完成唯一有限關係、extension、slenderness與visible-length admission；前段失敗Body不得進入這些下游工作。；**BREAKING repair availability**：新前段的多關係停止不建立或預選`body_relationship_selection`候選；Review可顯示競爭來源，使用者須修補／排除來源，之後由目前active facts完整重算。既有已保存repair payload仍須保持可讀並依相容性安全重播。
- Capabilities：`dxf-corner-brace-end-plate-ownership`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-repair-tool`、`dxf-corner-brace-visible-finite-support`、`dxf-review-engineering-data-presentation`
- 驗證：35/35 tasks、所有artifacts完成；direct regression 249 passed、1既存非本change failure、7舊Y29 fixture skips；change strict validation通過
- Specs：5份delta specs已語意同步，保留後續tolerant R2契約；main specs 79/79通過
<!-- codex-archive-log:entry-end key="2026-12-01-gate-corner-brace-by-visible-body-length" -->

<!-- codex-archive-log:entry-start key="2026-12-01-preserve-valid-corner-brace-railtrack-subwindows" -->
### 2026-12-01｜`preserve-valid-corner-brace-railtrack-subwindows`

- Archive：[openspec/changes/archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows](../openspec/changes/archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows)
- 完成內容：RailTrack window 先以同一 direction frame 的全部有限端點驗證方向與 `25.0 mm` normal spread，再在 valid windows 中判定 set maximality。；無效超集合不得 suppress 其中合法的 singleton 或子視窗；合法非等價視窗仍須完整保留。；Track identity、內容及 ordering 仍由既有 deterministic geometry／source facts建立，輸入順序與線段正反向不得影響結果。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`
- 驗證：26/26 tasks complete; formal GUI validation passed for 41/41 prior Tcl/Tk cases and 216/228 B1 direct tests with 12 skips; no B1 regression; remaining failures classified as 31 existing/independent non-B1 and 2 environment/sample-asset methods; full wall-time performance remains inconclusive
- Specs：R3 finite-window requirement synced to main spec with 10 scenarios; openspec validate --specs passed 79/79; B2 and H350 formalization excluded
<!-- codex-archive-log:entry-end key="2026-12-01-preserve-valid-corner-brace-railtrack-subwindows" -->

<!-- codex-archive-log:entry-start key="2026-11-28-allow-tolerant-corner-brace-visible-support-equivalence" -->
### 2026-11-28｜`allow-tolerant-corner-brace-visible-support-equivalence`

- Archive：[openspec/changes/archive/2026-11-28-allow-tolerant-corner-brace-visible-support-equivalence](../openspec/changes/archive/2026-11-28-allow-tolerant-corner-brace-visible-support-equivalence)
- 完成內容：**BREAKING recognition representation／diagnostics**：新增極小誤差有限支持等價，依合併後supports完整重算automatic結果；允許舊automatic候選及衍生證據重組，不刪原始source或人工record、不無證據搬移authority。；將直接代表證據送到 seed、tracks、body、terminal／ownership、工程線／點 catalogue 及人工 mapping consumers，而非只在 sidecar 保存 raw。；以 R1–R4 驗 76 Block roots，狹義吸收已證明的 resolved style partitions；不全域移除 style guard。6 composites 僅只讀盤點共同 owner 事實。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-normalization-scope-proof`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-visible-finite-support`
- 驗證：Artifacts 4/4 done; tasks 31/31 complete; implementation verification reports 344 passed, 0 failures/errors/skips; change strict validation passed.
- Specs：Synced 4 capabilities: 14 requirements modified, 2 renamed, 1 added; 15 synced blocks exactly matched; main specs validation 79/79 passed.
<!-- codex-archive-log:entry-end key="2026-11-28-allow-tolerant-corner-brace-visible-support-equivalence" -->

<!-- codex-archive-log:entry-start key="2026-11-28-extend-cad-source-repair-to-strut-brace" -->
### 2026-11-28｜`extend-cad-source-repair-to-strut-brace`

- Archive：[openspec/changes/archive/2026-11-28-extend-cad-source-repair-to-strut-brace](../openspec/changes/archive/2026-11-28-extend-cad-source-repair-to-strut-brace)
- 完成內容：新增 Waler／Strut／Brace 共用的 source engineering-line repair target、occupancy、plan與commit contract。；exact source 沒有 owner 時 staged 建立一支構件；唯一 exact owner 時更新該構件；多重、跨角色或部分占用時拒絕。；source-create 不依原始 DXF entity type、source catalogue member、elevation、width或material完整度決定能否建立。
- Capabilities：`dxf-source-engineering-line-repair`、`paused-dxf-review-source-relink`
- 驗證：artifacts done; tasks 51/51; strict validation passed; implementation verification passed
- Specs：delta specs synced to main specs and openspec validate --specs --strict passed
<!-- codex-archive-log:entry-end key="2026-11-28-extend-cad-source-repair-to-strut-brace" -->

<!-- codex-archive-log:entry-start key="2026-11-28-preserve-corner-brace-waler-contact-position" -->
### 2026-11-28｜`preserve-corner-brace-waler-contact-position`

- Archive：[openspec/changes/archive/2026-11-28-preserve-corner-brace-waler-contact-position](../openspec/changes/archive/2026-11-28-preserve-corner-brace-waler-contact-position)
- 完成內容：CornerBrace finite relationship 先依既有幾何與 scope 建立 Waler 接觸，再把同一有限工程位置的重疊證據分組。；在不同 Waler 接觸位置中，只允許角撐 Waler 端唯一最近的位置進入 relationship；等距多解保持 unresolved。；Admission evidence 保存接觸位置 identity、有限交點、所有貢獻 Waler subjects／source handles及 deterministic ordering。
- Capabilities：`dxf-corner-brace-occluded-rail-recognition`
- 驗證：Artifacts 4/4 done; tasks 27/27 complete; change strict validation passed.
- Specs：Synced 1 MODIFIED requirement to dxf-corner-brace-occluded-rail-recognition; 34/34 scenarios exactly matched; main specs validation 78/78 passed.
<!-- codex-archive-log:entry-end key="2026-11-28-preserve-corner-brace-waler-contact-position" -->

<!-- codex-archive-log:entry-start key="2026-11-28-move-waler-contact-adjustment-to-repair-tool" -->
### 2026-11-28｜`move-waler-contact-adjustment-to-repair-tool`

- Archive：[openspec/changes/archive/2026-11-28-move-waler-contact-adjustment-to-repair-tool](../openspec/changes/archive/2026-11-28-move-waler-contact-adjustment-to-repair-tool)
- 完成內容：一般工程資料保留圍令唯讀圖面寬度，移除該區的可編輯背填／寬度面板。；將既有圍令接觸位置調整放入 DXF Review「修改工具」，保留背填厚度與圍令寬度的圖面值／採用值、預覽影響及套用。；在工程資料顯示「圖面寬度 vs. 設計型式寬度」比較。
- Capabilities：`dxf-review-engineering-data-presentation`、`dxf-waler-contact-adjustment`、`support-design-zone-settings`
- 驗證：All artifacts complete; 16/16 tasks complete; strict validation and implementation verification passed; 243 DXF Review regression tests passed with 8 skipped for unavailable Tcl/Tk.
- Specs：Synced 3 main specs: 4 requirements added and 1 modified; openspec validate --specs passed 78/78.
<!-- codex-archive-log:entry-end key="2026-11-28-move-waler-contact-adjustment-to-repair-tool" -->

<!-- codex-archive-log:entry-start key="2026-11-26-add-manual-double-waler-settings" -->
### 2026-11-26｜`add-manual-double-waler-settings`

- Archive：[openspec/changes/archive/2026-11-26-add-manual-double-waler-settings](../openspec/changes/archive/2026-11-26-add-manual-double-waler-settings)
- 完成內容：圍令人工新增（含安全但目前不具共同計算資格的設定意圖）、一致占用投影、移除人工設定、排除自動設定、以人工方式重建。；搜尋小視窗、四欄清單、預設收合詳細資訊及清楚的失效原因。；兩頁草稿、來源安全保存／恢復及失效設定的可檢視／可移除行為。
- Capabilities：`double-waler-shared-layout`、`dxf-double-waler-settings`、`dxf-review-engineering-data-presentation`
- 驗證：All artifacts complete; all 26 tasks complete; implementation verification report recorded; strict change validation passed
- Specs：Synced 3 delta specs; all 10 delta requirements matched main specs; openspec validate --specs passed 78/78
<!-- codex-archive-log:entry-end key="2026-11-26-add-manual-double-waler-settings" -->

<!-- codex-archive-log:entry-start key="2026-11-26-fix-waler-split-corner-brace-transfer-identity" -->
### 2026-11-26｜`fix-waler-split-corner-brace-transfer-identity`

- Archive：[openspec/changes/archive/2026-11-26-fix-waler-split-corner-brace-transfer-identity](../openspec/changes/archive/2026-11-26-fix-waler-split-corner-brace-transfer-identity)
- 完成內容：角撐切割保護事實與 staged 關係核對 SHALL 使用能區分同來源內不同 CornerBrace relation 的完整 relation preservation evidence 進行 exact matching。；同一 source handle 對應多支角撐時，系統 SHALL 對每筆 committed relation 找到其唯一、語意等價的 staged relation，而不是把同來源的 sibling 全部視為同一候選。；核對 SHALL 同時保護原 CornerBrace、Strut terminal、目標 Waler child、接點、固定長度與孔位 station 等既有工程事實。
- Capabilities：`dxf-waler-splitting`
- 驗證：All artifacts complete; all 12 tasks complete; focused and regression tests passed; strict change validation passed
- Specs：Synced dxf-waler-splitting delta to main specs; openspec validate --specs passed 77/77
<!-- codex-archive-log:entry-end key="2026-11-26-fix-waler-split-corner-brace-transfer-identity" -->

<!-- codex-archive-log:entry-start key="2026-11-23-normalize-corner-brace-visible-finite-support" -->
### 2026-11-23｜`normalize-corner-brace-visible-finite-support`

- Archive：[openspec/changes/archive/2026-11-23-normalize-corner-brace-visible-finite-support](../openspec/changes/archive/2026-11-23-normalize-corner-brace-visible-finite-support)
- 完成內容：定義exact／reverse duplicate、covered、相交及首尾相接共線閉區間的同scope正規化。；定義兩層資料：canonical computation geometry與不可刪減的原fragment provenance。；**BREAKING** 改100 mm seed、width／offset weighting與hidden terminal endpoint語意；不放寬既有body／relationship gates。
- Capabilities：`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-visible-finite-support`
- 驗證：Implemented and verified through archived child changes; parent tasks were not directly executed. Original 0/38 checkboxes preserved; 38/38 inherited dispositions (33 original-contract, 5 approved-qualified), no remaining product gap. Not a new Apply or rerun of product tests. Three child archives verified; prior 993 passes and GUI limits retained: 9 Tcl method skips, 1 class setup skip, 2 methods not executed. Performance measurement and review completed; accepted with documented runtime cost. Y29 +1.11s, Y1A +1.88s, both Y05 near flat; no universal speedup. Y29_test excluded.
- Specs：Main-spec synchronization already completed through archived child changes; parent delta synchronization intentionally skipped. Main specs strict 77/77 and all hashes unchanged; 9 requirements and 44 original scenario names retained. Original parent deltas byte-exact.
<!-- codex-archive-log:entry-end key="2026-11-23-normalize-corner-brace-visible-finite-support" -->

<!-- codex-archive-log:entry-start key="2026-11-23-integrate-corner-brace-visible-support-review-compatibility" -->
### 2026-11-23｜`integrate-corner-brace-visible-support-review-compatibility`

- Archive：[openspec/changes/archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility](../openspec/changes/archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility)
- 完成內容：**BREAKING recognition representation／diagnostics**：合法 canonical scope 採 visible finite support；fallback 僅收斂已證明的候選 consolidation warning，不改其原幾何或 body evidence。變更須逐工程 subject 與 provenance 驗收，不能把 canonical 的允許差異擴及 fallback。；將穩定 physical target 與一次性 legacy mapping 接入既有 consumers，無唯一證明時保留原人工及高程、阻止該 subject automatic 採用並要求 review。；拒絕缺政策／當前 context proof 的舊 derived cache，沿既有隔離 rebuild/replay 恢復，不清除原 state、不繞過 fingerprint。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`、`dxf-corner-brace-normalization-scope-proof`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-visible-finite-support`
- 驗證：27/27 tasks complete; accepted final implementation verification; prior final regression 993 pass, 0 failure, 0 error; four controls full payload exact. Product tests not rerun during archive. Performance measurement and review completed; accepted with documented runtime cost. Y29 +1.11s, Y1A +1.88s; Y05 first/third layers near flat; no universal speedup claim. GUI limits: 9 Tcl method skips, 1 class setup skip, 2 methods not executed; actual GUI not fully verified. Y29_test explicitly retired/excluded. Current Y29 SHA256 1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63. Historical failures and all samples retained.
- Specs：Synced 4 main specs: 8 added requirements, 3 modified requirements, 64 delta scenarios; unrelated requirements/scenarios retained. Pre-archive strict: change 1/1 and main specs 77/77 passed. Original 12 artifact bytes preserved; archive integrity report in tmp/corner_brace_change3_archive_20261123/report.md.
<!-- codex-archive-log:entry-end key="2026-11-23-integrate-corner-brace-visible-support-review-compatibility" -->

<!-- codex-archive-log:entry-start key="2026-11-19-build-corner-brace-canonical-finite-support-core" -->
### 2026-11-19｜`build-corner-brace-canonical-finite-support-core`

- Archive：[openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core](../openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core)
- 完成內容：新增CornerBrace限定、root/operation-local immutable support/provenance bundle與pure建構入口。；新core實作exact duplicate／reverse／covered／overlap／exact adjacent union，保留任何正gap與原來源範圍。；新core實作已核准的continuous seed、selected-only body frame、unique finite-length weighting、finite terminal／ownership adapter；既有resolver與工程規則不重寫。
- Capabilities：`dxf-corner-brace-canonical-finite-support-core`
- 驗證：Implementation verification PASS; 26/26 tasks complete; 22 boundary tests passed; 474 remaining regression tests without failure/error; 6 retained Tcl environment skip records; five DXFs exact equivalent; formal canonical runtime calls=0. Tests not rerun during archive.
- Specs：Synced dxf-corner-brace-canonical-finite-support-core: 9 requirements, 31 scenarios; main specs strict validation 76 passed, 0 failed; change strict validation passed; formal recognition remains legacy.
<!-- codex-archive-log:entry-end key="2026-11-19-build-corner-brace-canonical-finite-support-core" -->

<!-- codex-archive-log:entry-start key="2026-11-19-prepare-corner-brace-normalization-scope-proof" -->
### 2026-11-19｜`prepare-corner-brace-normalization-scope-proof`

- Archive：[openspec/changes/archive/2026-11-19-prepare-corner-brace-normalization-scope-proof](../openspec/changes/archive/2026-11-19-prepare-corner-brace-normalization-scope-proof)
- 完成內容：新增operation-local scope metadata producer→carrier→eligibility result的內部契約。；保存layer/usage/role、BYLAYER/BYBLOCK style/visibility、leaf instance／transform／有效Z、高程owner/status/proof、active/excluded owner及auto-only/protected/unknown authority。；定義metadata不足、矛盾、跨scope與人工保護的整root fallback；同一資料只重排entities不改proof結論。
- Capabilities：`dxf-corner-brace-normalization-scope-proof`
- 驗證：Artifacts 4/4 and tasks 21/21 complete; implementation verification and change strict validation passed; prior regression 469 and final focused 104 had 0 failures/errors, with the same 4 Tk skips; product tests not rerun during archive
- Specs：Synced 6 added requirements / 22 scenarios; exact blocks and Purpose verified; target strict validation and all 75 main specs passed
<!-- codex-archive-log:entry-end key="2026-11-19-prepare-corner-brace-normalization-scope-proof" -->

<!-- codex-archive-log:entry-start key="2026-11-17-optimize-corner-brace-end-plate-evidence-reuse" -->
### 2026-11-17｜`optimize-corner-brace-end-plate-evidence-reuse`

- Archive：[openspec/changes/archive/2026-11-17-optimize-corner-brace-end-plate-evidence-reuse](../openspec/changes/archive/2026-11-17-optimize-corner-brace-end-plate-evidence-reuse)
- 完成內容：白箱證明所有 `finite_junctions` caller、實際輸入、數值相依與 return contract。；僅規劃 root-local finite-junction memo 與傳遞依賴的最少介面調整；保留未提供依賴時的原始呼叫。；同 root 的四類原呼叫路徑都可使用同一 memo；這不代表重用其他 predicate 的結果。
- Capabilities：`dxf-corner-brace-end-plate-ownership`
- 驗證：16/16 tasks; implementation verification passed; strict change validation passed
- Specs：Synced 7 added requirements; 4 original requirements preserved; target strict validation passed; all 74 main specs passed
<!-- codex-archive-log:entry-end key="2026-11-17-optimize-corner-brace-end-plate-evidence-reuse" -->

<!-- codex-archive-log:entry-start key="2026-11-16-fix-diagnostic-inventory-export-classification" -->
### 2026-11-16｜`fix-diagnostic-inventory-export-classification`

- Archive：[openspec/changes/archive/2026-11-16-fix-diagnostic-inventory-export-classification](../openspec/changes/archive/2026-11-16-fix-diagnostic-inventory-export-classification)
- 完成內容：在 `tests/test_dxf_review_items.py` 抽出可直接測試的最小 lexical helper，按 module-level export occurrence 分類。；增加 export-only、同名真正 code、`_POLICY` 真 code、既有 code 路徑、未知 code 失敗及 conservative dynamic 邊界 fixtures。；保存前後 inventory、產品回歸、strict validation、implementation verification 與 production／catalogue／archive 雜湊證據。
- Capabilities：無 spec-level capability
- 驗證：8/8 tasks、A1～A8 implementation verification 通過，無本 change Blocking；相關回歸 259 passed、0 failed、0 errors、0 skipped。原 inventory 107→106，catalogue 維持106，extra／missing／classification overlap 均0。Policy signature 不是 diagnostic；只排除靜態 __all__ export-name occurrence，沒有 token／suffix ignore。封存前 strict validation 通過；本輪未重跑產品測試，production／catalogue／tests 雜湊已核對。
- Specs：skip_specs: true 保留；無產品 delta，完全沒有 main spec sync 或產品 requirements 修改。歷史90-code數字差異僅保留為 follow-up。
<!-- codex-archive-log:entry-end key="2026-11-16-fix-diagnostic-inventory-export-classification" -->

<!-- codex-archive-log:entry-start key="2026-11-16-optimize-dxf-preview-visibility-refresh" -->
### 2026-11-16｜`optimize-dxf-preview-visibility-refresh`

- Archive：[openspec/changes/archive/2026-11-16-optimize-dxf-preview-visibility-refresh](../openspec/changes/archive/2026-11-16-optimize-dxf-preview-visibility-refresh)
- 完成內容：Role 與 Elevation 分別採用 Strategy A；對已決定 FULL 的操作消除無最終貢獻的舊場景 visibility mutation，不把原本一般場景的局部層刷新一律升 FULL。；最新顯示意圖、member／error／candidate／pending 的互動一致性，以及 focus、selection、工具提示保留。；M2 mask 保護、舊 Pan 中斷、完成切換後 immediate Pan、hidden／unmapped／replacement／destroy 的安全邊界。
- Capabilities：`dxf-review-layer-visibility`
- 驗證：Artifacts 4/4、tasks 20/20 完成；implementation verification 7/7 requirements、18/18 scenarios；Role／Elevation Strategy A、兩個 local gate 均 closed。本 change 未觀察到新增 regression；相關回歸 371 個案例中 370 通過，另有 1 項 Apply 前已存在且與本 change 無關的 diagnostic inventory failure，另行追蹤。WALER_CONTACT_GEOMETRY_POLICY failure 未修正或接受為正確行為；本次封存未重跑產品測試。
- Specs：已同步 dxf-review-layer-visibility：7 ADDED requirements、18 scenarios 全文一致，既有 18 requirements／89 scenarios 保留；change strict validation 通過；封存前全部 main specs strict validation 74/74 通過。
<!-- codex-archive-log:entry-end key="2026-11-16-optimize-dxf-preview-visibility-refresh" -->

<!-- codex-archive-log:entry-start key="2026-11-16-reduce-dxf-preview-selection-full-redraws" -->
### 2026-11-16｜`reduce-dxf-preview-selection-full-redraws`

- Archive：[openspec/changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws](../openspec/changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws)
- 完成內容：**R1**：只對滿足局部條件的正式構件改選，將 FULL count 從 1 降至 0；保留來源／工程圖元 identity 與既有明細規則。；**R2／R3**：idle 選既有候選點及 idle pending endpoint 草稿局部更新；候選重算、移除、模式資格改變不降級。；**R4**：合法 local 保留 base coverage；目前提示清冊可不同，仍須正確登記、命中、層序及既有 world-tag move。成功 local 後才採用 guard，原 prepared native budget 5000／adoption ratio 4x 不變；無法證明時 fallback。
- Capabilities：`dxf-review-member-selection`、`dxf-review-preview-local-refresh`
- 驗證：Artifacts 4/4、tasks 28/28 完成；implementation verification 7 requirements／42 scenarios 通過；既有最終回歸 448 passed、0 failed、0 skipped，三輪 z-order 配對 300 筆全部 reference／hits／UI／formal 通過；cancel p95 上升限制保留。封存本輪未重跑產品測試。
- Specs：兩份 main specs 已同步：6 ADDED、1 MODIFIED，7 requirements／42 scenarios 逐條一致，3 條其他既有需求保留；全部 main specs strict validation 74/74 通過，change strict validation 通過。
<!-- codex-archive-log:entry-end key="2026-11-16-reduce-dxf-preview-selection-full-redraws" -->

<!-- codex-archive-log:entry-start key="2026-11-15-fix-dxf-preview-interaction-refresh" -->
### 2026-11-15｜`fix-dxf-preview-interaction-refresh`

- Archive：[openspec/changes/archive/2026-11-15-fix-dxf-preview-interaction-refresh](../openspec/changes/archive/2026-11-15-fix-dxf-preview-interaction-refresh)
- 完成內容：R1：Preview cursor 單一 ownership；相同要求不產生多餘 native 設定。；R2：消除同次純構件 selection 的第二次相同完整明細刷新；其他內容變更仍更新。；R3：修補 overlay 與當前工具草稿一致，clear 同步清除 native items、scene registration 及 runtime references。
- Capabilities：`dxf-column-association-repair`、`dxf-review-member-selection`、`dxf-review-preview-cursor`
- 驗證：8/8 tasks；3 requirements／15 scenarios evidence 核對完成；focused 17/17 通過紀錄與受測檔案雜湊一致（本輪未重跑 runtime tests）；implementation verification 通過。23 組較廣檢查：532 tests、530 passed、1 failure、1 error、0 skipped。兩項既有問題皆已 before／after 重現，未觀察到新增 regression，因此不宣稱 repository 全綠。
- Specs：已同步本 change 的 3 個 requirements／15 個 scenarios 至 3 份 main specs；原有 requirements 完整保留；main specs strict validation 73/73 通過，change strict validation 通過。
<!-- codex-archive-log:entry-end key="2026-11-15-fix-dxf-preview-interaction-refresh" -->

<!-- codex-archive-log:entry-start key="2026-11-14-optimize-dxf-preview-pan" -->
### 2026-11-14｜`optimize-dxf-preview-pan`

- Archive：[openspec/changes/archive/2026-11-14-optimize-dxf-preview-pan](../openspec/changes/archive/2026-11-14-optimize-dxf-preview-pan)
- 完成內容：新增 DXF Review Preview 的拖曳場景重用、最新事件合併及單次收尾機制。；補齊 coverage 不足時的受控重畫、命中同步、場景失效與視窗中斷處理。；保留 M1，依調查採用專用父容器游標及 M2 有限預備；每個完整場景限制 prepared attempt 的圖元數與相對放大量，超限同次回正常 full，不建立 subset renderer 或 spatial index。
- Capabilities：`dxf-review-preview-pan`
- 驗證：4/4 artifacts done；47/47 active tasks complete；implementation verification 無 CRITICAL；目前 M2＋8ms 人工 UX 已接受。既有 inventory 測試失敗、BOM 掃描錯誤、歷史 foreground／診斷程序警告及未達工程效能目標均保留；歸檔未重跑產品測試。
- Specs：已同步新增 dxf-review-preview-pan：6 requirements、21 scenarios；Purpose 及需求全文與 delta 一致；主規格嚴格驗證 72/72 通過。
<!-- codex-archive-log:entry-end key="2026-11-14-optimize-dxf-preview-pan" -->

<!-- codex-archive-log:entry-start key="2026-11-10-suspend-design-zone-preview-annotations" -->
### 2026-11-10｜`suspend-design-zone-preview-annotations`

- Archive：[openspec/changes/archive/2026-11-10-suspend-design-zone-preview-annotations](../openspec/changes/archive/2026-11-10-suspend-design-zone-preview-annotations)
- 完成內容：停用全部預覽入口及 PNG／JPEG 完整配置圖的分區標註。；停止標註專用 facts／分塊／文字量測／排版在正常繪圖路徑執行，移除標註專用額外 fit。；清除可能殘留的分區圖元與顯示快取，沿用既有 viewport、scheduler 及 surface 生命週期。
- Capabilities：`design-zone-preview-annotations`
- 驗證：Artifacts 4/4 and tasks 13/13 complete; feature tests and native visual acceptance passed; regression 175 passed with 1 pre-existing BOM error, retained in verification.md; archive recheck reproduced that baseline error.
- Specs：Synced design-zone-preview-annotations: 4 added requirements, 12 scenarios, 7 removed requirements; all operations compared; strict main specs validation passed 71/71.
<!-- codex-archive-log:entry-end key="2026-11-10-suspend-design-zone-preview-annotations" -->

<!-- codex-archive-log:entry-start key="2026-11-10-simplify-dxf-initial-design-setup" -->
### 2026-11-10｜`simplify-dxf-initial-design-setup`

- Archive：[openspec/changes/archive/2026-11-10-simplify-dxf-initial-design-setup](../openspec/changes/archive/2026-11-10-simplify-dxf-initial-design-setup)
- 完成內容：**BREAKING（v2 全新 DXF 來源）**：以正式可編輯的初始設定取代未設定高程／未分區／未選型式；第二層圍令初值 100 mm，其餘 0 mm，不推測真實樓層。；**BREAKING（DXF 辨識政策）**：允許跨高程 side-only evidence 選圍令實體外緣；正式 terminal identity、endpoint、連接與限制仍同高程。；**BREAKING（v2 DXF 初始分區）**：恢復幾何導向的初始分組，普通支撐不加長度一致門檻；預設材料一律空白，保留圖面量測資訊。
- Capabilities：`dxf-corner-brace-repair-tool`、`dxf-review-initial-design-settings`、`dxf-waler-contact-face-recognition`、`dxf-waler-level-groups`、`member-center-elevations`、`member-elevation-connections`、`support-adjacency`、`support-design-zone-settings`
- 驗證：artifacts 與 tasks 25/25 完成；本次相關 focused 驗證通過；完整回歸 3442 項仍有已查證的既有失敗，詳見 verification.md
- Specs：八份 delta specs 已同步；71 份 main specs 驗證通過；兩個更名與所有條款逐一核對完成
<!-- codex-archive-log:entry-end key="2026-11-10-simplify-dxf-initial-design-setup" -->

<!-- codex-archive-log:entry-start key="2026-11-07-add-support-design-zones-and-forms" -->
### 2026-11-07｜`add-support-design-zones-and-forms`

- Archive：[openspec/changes/archive/2026-11-07-add-support-design-zones-and-forms](../openspec/changes/archive/2026-11-07-add-support-design-zones-and-forms)
- 完成內容：Review 高程旁及 Main 單支配置左側雙入口，共用兩頁／左右清單元件及純驗證；資料來源、加入資格與提交 adapter 明確分離，不互相同步。；v1 Main 設定交易含新增分區、匯入後改材料／改派、成果同步、成果確認及 snapshot／cache 政策；既有整筆草稿三選守衛維持，全部正式 Strut 都可加入。；依 v1 區塊存在與有效性分流新舊編輯：legacy 隱藏 Main 新管理入口、停用 Review 新設定入口，原自由分區／逐支材料、成果清除及首次匯入／暫停恢復流程保留，不建立或交接新清冊；所有新專案包括手動建立初始化空 v1。
- Capabilities：`engineering-input-change-impact`、`main-project-validation`、`partial-result-lifecycle`、`project-schema-compatibility`、`support-design-zone-settings`
- 驗證：Artifacts 4/4、tasks 44/44 完成；本次保存／設定準備／Review focused tests 20/20 通過；原功能驗證已完成但全量有記錄的基線失敗，本次未重跑全量。
- Specs：五份 delta 22 條需求／81 個情境完成語意同步及後續取代對照；2 份主規格補入 3 條需求／14 個情境，65 條既有需求完整保留；70/70 主規格 strict 通過。原歷史 delta strict 與後續基線的差異見 sync-report.md。
<!-- codex-archive-log:entry-end key="2026-11-07-add-support-design-zones-and-forms" -->

<!-- codex-archive-log:entry-start key="2026-11-07-add-design-zone-preview-annotations" -->
### 2026-11-07｜`add-design-zone-preview-annotations`

- Archive：[openspec/changes/archive/2026-11-07-add-design-zone-preview-annotations](../openspec/changes/archive/2026-11-07-add-design-zone-preview-annotations)
- 完成內容：統一設定模式的 Main 與 Live DXF Review 分區範圍及名稱標註，涵蓋預覽獨立視窗。；按正式 DesignZone、無向方向群及其他正式分區中斷辨別區塊，自動推算範圍及安排線／文字；大空白不拆，無支撐區以現有圍令／斜撐／角撐幾何套用同一原則。；沿目前角色／高程等顯示條件更新標註，保留原 viewport 及生命週期。
- Capabilities：`design-zone-preview-annotations`
- 驗證：All 4 planning artifacts done; 20/20 tasks complete; implementation verification recorded in verification.md.
- Specs：Synced design-zone-preview-annotations: 7 requirements, 30 scenarios; main specs strict validation passed 70/70.
<!-- codex-archive-log:entry-end key="2026-11-07-add-design-zone-preview-annotations" -->

<!-- codex-archive-log:entry-start key="2026-11-07-unify-design-zones-forms-and-elevations" -->
### 2026-11-07｜`unify-design-zones-forms-and-elevations`

- Archive：[openspec/changes/archive/2026-11-07-unify-design-zones-forms-and-elevations](../openspec/changes/archive/2026-11-07-unify-design-zones-forms-and-elevations)
- 完成內容：**BREAKING（新設定模式）**：多種類型式、一般構件唯一分區歸屬、分區高程、唯讀材料／高程及新建待設定；不再允許新模式同區異高程或逐支材料／高程覆寫。；Main／Review 共用三頁設定元件、完整草稿與資格／來源重驗；移除獨立高程按鈕／四組命令；缺設定造成的問題不能反向阻擋修正設定。；托梁／角撐的最小 Project 設定清冊、來源映射與既有衍生限制連接；五類材料定義／型式引用管理，不新增斜撐／角撐／托梁配置搜尋或採購政策。
- Capabilities：`auxiliary-design-members`、`main-project-validation`、`member-center-elevations`、`member-elevation-connections`、`member-elevation-persistence`、`project-schema-compatibility`、`support-design-zone-settings`
- 驗證：Artifacts 4/4、tasks 39/39 完成；沿用 implementation verification：無未解 CRITICAL，保留 3 項 Y05 基線警告及 1 項缺 fixture 跳過；封存未重跑 production tests
- Specs：7 份 delta 已同步（新增 1 份、更新 6 份；7 ADDED、31 MODIFIED、2 REMOVED），44 條其他需求原文保留；全部 69 份主規格 strict validation 通過
<!-- codex-archive-log:entry-end key="2026-11-07-unify-design-zones-forms-and-elevations" -->

<!-- codex-archive-log:entry-start key="2026-11-07-add-zone-waler-optimization" -->
### 2026-11-07｜`add-zone-waler-optimization`

- Archive：[openspec/changes/archive/2026-11-07-add-zone-waler-optimization](../openspec/changes/archive/2026-11-07-add-zone-waler-optimization)
- 完成內容：**BREAKING（僅新分區模式的批次入口）**：以一次一區取代全案求解；舊模式及單支入口保留。；正式分區單選、空區／全 RC／未完成設定提示、Application 範圍解析與操作準備、完整工程 context 的 scoped builder。；分區摘要、完整參與集合及 stale 比對、範圍限定的原子採用、歷史來源識別及既有格式往返。
- Capabilities：`global-waler-result-adoption`、`main-project-validation`、`zone-waler-optimization`
- 驗證：Artifacts 4/4 and tasks 26/26 complete; archive strict change validation passed. Implementation verification records 153 targeted integration tests passed; existing Y05 failures and environment skips remain documented; production tests were not rerun during archive.
- Specs：Three capabilities synced: 7 added and 2 modified requirements; all 9 requirements and 31 delta scenarios verified; unrelated requirements and existing scenarios preserved. Strict main-spec validation: 68 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-11-07-add-zone-waler-optimization" -->

<!-- codex-archive-log:entry-start key="2026-11-06-add-double-waler-shared-layout" -->
### 2026-11-06｜`add-double-waler-shared-layout`

- Archive：[openspec/changes/archive/2026-11-06-add-double-waler-shared-layout](../openspec/changes/archive/2026-11-06-add-double-waler-shared-layout)
- 完成內容：新增同一來源組內的雙圍令辨識與子構件身分、無連接配置軸、最近合法接觸面及安全解除流程。；新增兩支共同排列的驗證、計算、候選、成果採用／選用／人工編輯、計數與輸出。；**BREAKING**：Waler 正式 row 增加 `SharedLayoutGroup`，Project 寫入版本升至 6；明定已知舊格式的空白分組適配，不猜補未知壞檔、不自動重辨識。
- Capabilities：`double-waler-shared-layout`、`dxf-double-support-recognition`、`dxf-double-waler-recognition`、`dxf-waler-contact-face-recognition`、`dxf-waler-loose-line-recognition`、`dxf-waler-source-topology-recovery`、`global-waler-result-adoption`、`project-input-row-schema`、`project-schema-compatibility`、`single-waler-candidate-selection`、`waler-editor-result-mutation`
- 驗證：49/49 tasks；實作驗證保留三項已證明的既有失敗及一項缺圖跳過；封存未重跑 production tests
- Specs：11 份 delta 已同步（2 份新增、9 份更新）；全部 67 份主規格 strict validation 通過
<!-- codex-archive-log:entry-end key="2026-11-06-add-double-waler-shared-layout" -->

<!-- codex-archive-log:entry-start key="2026-11-06-relocate-preview-validation-status" -->
### 2026-11-06｜`relocate-preview-validation-status`

- Archive：[openspec/changes/archive/2026-11-06-relocate-preview-validation-status](../openspec/changes/archive/2026-11-06-relocate-preview-validation-status)
- 完成內容：移除主畫面及獨立預覽繪圖區中的驗證狀態、原因與逐構件驗證清單，也不在這兩處另加狀態列或徽章。；保留結果區底部提示、結果驗證／驗證明細按鈕與既有詳細清單。；PNG／JPEG 使用同一當前驗證來源，在圖框外呈現一行組合狀態，不包含原因、逐構件清單、問題數或「完整原因請見程式驗證明細」；完整原因仍由驗證明細及既有 Excel／DXF 輸出提供。
- Capabilities：`result-validation`
- 驗證：10/10 任務完成；封存前嚴格驗證通過。沿用本次實作已完成的 96 tests（0 skipped）、補強選取高亮測試與目視驗收紀錄；封存時未重跑程式測試。
- Specs：result-validation 已同步 2 項 MODIFIED 與 2 項 ADDED requirements，保留其他 7 項；openspec validate --specs：65 passed、0 failed。
<!-- codex-archive-log:entry-end key="2026-11-06-relocate-preview-validation-status" -->

<!-- codex-archive-log:entry-start key="2026-11-06-add-dxf-waler-splitting" -->
### 2026-11-06｜`add-dxf-waler-splitting`

- Archive：[openspec/changes/archive/2026-11-06-add-dxf-waler-splitting](../openspec/changes/archive/2026-11-06-add-dxf-waler-splitting)
- 完成內容：DXF Review 距離輸入、再次切割及全 Review 成功切割紀錄的後做先取消。；Gate 0 目標局部合法性、Gate 1 committed pre-split 禁止點 300 mm 與長度檢查、Gate 2 staged children／原有效關係及雙路保護；具身分的 station、確認重驗及原子提交。Split／cancel 均不能利用自身消除的關係削弱保護證據。；真實原來源與獨立子構件身分、設定初始繼承、既有材料／高程等編輯的身分整合。
- Capabilities：`dxf-double-support-recognition`、`dxf-source-exclusion-workflow`、`dxf-waler-splitting`、`paused-dxf-review-source-relink`
- 驗證：Artifacts 4/4 and tasks 36/36 complete; implementation verification recorded 49 new tests passed; full regression 3144 tests: 3140 passed, 3 pre-existing Y05 failures confirmed against baseline, 1 missing-fixture skip, 0 errors; archive strict change validation passed.
- Specs：Four capabilities synced; 16 added and 1 modified requirements; all 17 requirements and 60 delta scenarios compared; unrelated requirements preserved; strict main-spec validation 65 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-11-06-add-dxf-waler-splitting" -->

<!-- codex-archive-log:entry-start key="2026-11-05-add-dxf-chinese-layer-preselection" -->
### 2026-11-05｜`add-dxf-chinese-layer-preselection`

- Archive：[openspec/changes/archive/2026-11-05-add-dxf-chinese-layer-preselection](../openspec/changes/archive/2026-11-05-add-dxf-chinese-layer-preselection)
- 完成內容：新增固定中文關鍵字表及由左至右的通用 literal 預選，適用未知檔案與已知案例未列入對照的圖層；同起點長詞優先只作未來擴充的 deterministic fallback，不改本版詞表或預選結果。；定義逐圖層優先序：可恢復的已保存設定 → 適用案例的明確對照 → 通用名稱 → 忽略。；明確修訂既有分組規格中「未知檔案沿用原本安全預設」的敘述；仍禁止借用不適用案例的圖層表。
- Capabilities：`dxf-layer-name-preselection`、`dxf-waler-level-groups`
- 驗證：Artifacts 4/4; tasks 9/9; implementation verification passed; observed regression logs: 225 DXF tests and 87 double-support tests passed without skips.
- Specs：Both delta capabilities synced and compared with main specs; strict main-spec validation passed 64/64; strict change validation passed.
<!-- codex-archive-log:entry-end key="2026-11-05-add-dxf-chinese-layer-preselection" -->

<!-- codex-archive-log:entry-start key="2026-11-05-add-dxf-manual-double-support-pairing" -->
### 2026-11-05｜`add-dxf-manual-double-support-pairing`

- Archive：[openspec/changes/archive/2026-11-05-add-dxf-manual-double-support-pairing](../openspec/changes/archive/2026-11-05-add-dxf-manual-double-support-pairing)
- 完成內容：自動候選圖、唯一自動正式投影、人工定義集合、有效正式集合及設定占用分層。；四欄正式清單、兩個可搜尋下拉選單、小視窗 assessment、詳細資訊與明確移除命令。；人工可裁決未正式 auto edges 的 partner-selection ambiguity；已占用或工程不合法一律阻擋。
- Capabilities：`dxf-double-support-recognition`、`member-elevation-connections`
- 驗證：所有 artifacts 已完成；tasks 27/27；implementation verification 已通過（verification.md）；本次 strict validation 通過。
- Specs：兩份 delta specs 已同步，13 項 Requirements／65 個 Scenarios 逐項比對一致；main specs validation：63 passed、0 failed。
<!-- codex-archive-log:entry-end key="2026-11-05-add-dxf-manual-double-support-pairing" -->

<!-- codex-archive-log:entry-start key="2026-11-05-add-corner-brace-end-plate-ownership" -->
### 2026-11-05｜`add-corner-brace-end-plate-ownership`

- Archive：[openspec/changes/archive/2026-11-05-add-corner-brace-end-plate-ownership](../openspec/changes/archive/2026-11-05-add-corner-brace-end-plate-ownership)
- 完成內容：新增完整端板外框及唯一本體歸屬的純幾何判定，分類為 DXF recognition policy／Implementation Detail，不新增工程設計限制。；在本體集合選擇前排除已證明的端板附屬假候選，保留原始線、來源、被排除的 body signature 與理由。；明確維持證據不足、真本體競爭及未連接角撐的原失敗處理，補上五份既有 DXF 與程式化反例回歸。
- Capabilities：`dxf-corner-brace-end-plate-ownership`、`dxf-corner-brace-occluded-rail-recognition`
- 驗證：4/4 artifacts、21/21 tasks 完成；verification.md 記錄 359 個不同測試案例通過。現有五份 DXF 尚無來源通過完整端板排除證明，依保守契約保留 B/C 與原未解結果。封存前 change strict validation 通過。
- Specs：兩份 delta 已同步至主規格：新增端板歸屬 4 項 requirements／31 個 scenarios；更新本體列舉 1 項 requirement，保留原 14 個 scenarios 並新增 2 個。逐項內容比對一致；openspec validate --specs --strict：63 passed、0 failed。
<!-- codex-archive-log:entry-end key="2026-11-05-add-corner-brace-end-plate-ownership" -->

<!-- codex-archive-log:entry-start key="2026-11-05-fix-waler-formalization-stale-member-diagnostics" -->
### 2026-11-05｜`fix-waler-formalization-stale-member-diagnostics`

- Archive：[openspec/changes/archive/2026-11-05-fix-waler-formalization-stale-member-diagnostics](../openspec/changes/archive/2026-11-05-fix-waler-formalization-stale-member-diagnostics)
- 完成內容：明確涵蓋受影響 Strut／Brace 的 `WALER_CONTACT_FINALIZE_FAILED` 與 Strut 的 `BIM_BLOCK_WALER_FINALIZE_FAILED`；只有進入 ReevaluatedMemberSet 且舊診斷符合 ReplaceableDiagnosticSet 條件才取代。後者已在受控案例確認殘留，實際 BIM 路徑另以測試驗證。；保留無關構件、Waler-role 的整體 finalization failure、未能唯一歸屬及仍成立的連接問題；不擴充四種 Waler 自動診斷的直接取代清單。；增加實際 DXF 最小案例、Workflow／Review 投影、負向案例及人工決策重播驗證。
- Capabilities：`dxf-waler-engineering-line-repair`
- 驗證：All 4 artifacts done; tasks 18/18 complete; implementation verification records 28 focused tests passed, 312 related regression tests passed and 13 boundary tests passed after import fixes; no unresolved blocking findings; archive workflow strict change validation passed.
- Specs：Synced dxf-waler-engineering-line-repair: 1 modified requirement with 28 scenarios (14 original retained, 14 added); 6 unrelated requirements preserved; every delta requirement matches main specs; strict main-spec validation 62 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-11-05-fix-waler-formalization-stale-member-diagnostics" -->

<!-- codex-archive-log:entry-start key="2026-11-05-revise-waler-loose-line-recognition" -->
### 2026-11-05｜`revise-waler-loose-line-recognition`

- Archive：[openspec/changes/archive/2026-11-05-revise-waler-loose-line-recognition](../openspec/changes/archive/2026-11-05-revise-waler-loose-line-recognition)
- 完成內容：新增只適用頂層圍令 LINE 的候選整合與對稱／最寬選擇政策。；**BREAKING**：取消該路徑單線直接成為工程線；新辨識／重新辨識可能增加待人工處理來源，舊測試的單線成功預期須依本案調整。；明定沒有端板的合格散線配對可產生 qualified envelope，修改既有接觸面規格的來源資格例外。
- Capabilities：`dxf-waler-contact-face-recognition`、`dxf-waler-loose-line-recognition`、`dxf-waler-source-topology-recovery`
- 驗證：Artifacts complete; tasks 27/27; implementation verification records no unresolved new failure; 3 pre-existing Y05 assertion warnings retain baseline evidence; OpenSpec strict validation passed.
- Specs：Synced 3 capabilities: 11 added and 5 modified requirements; all delta requirements matched main specs; main spec validation 62 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-11-05-revise-waler-loose-line-recognition" -->

<!-- codex-archive-log:entry-start key="2026-11-03-suppress-lines-contained-in-waler-blocks" -->
### 2026-11-03｜`suppress-lines-contained-in-waler-blocks`

- Archive：[openspec/changes/archive/2026-11-03-suppress-lines-contained-in-waler-blocks](../openspec/changes/archive/2026-11-03-suppress-lines-contained-in-waler-blocks)
- 完成內容：在散線分組前加入 protection → same usage → reliable envelope → containment → geometry equivalence 的固定判斷。；containment 改為必要條件；移除「內部未重合線也略過」及所有 suppression elevation eligibility。；凍結圖塊一次來源結果；active／excluded 圖塊皆由原始幾何提供可重建證據，不恢復被排除圖塊的工程效果。
- Capabilities：`dxf-waler-block-line-suppression`、`dxf-waler-level-groups`
- 驗證：All 4 artifacts done; all 21 tasks complete; implementation verification records 425 passing tests; archive workflow change strict validation passed. Remaining D8E/DA9 recognition diagnostics are explicitly preserved by scope.
- Specs：Both delta specs synced and compared: 9 added requirements, 1 modified requirement; 35 new-capability scenarios and 12 modified-requirement scenarios; 8 unrelated requirements preserved; main specs strict validation passed 61/61.
<!-- codex-archive-log:entry-end key="2026-11-03-suppress-lines-contained-in-waler-blocks" -->

<!-- codex-archive-log:entry-start key="2026-11-03-preserve-dxf-member-list-focus" -->
### 2026-11-03｜`preserve-dxf-member-list-focus`

- Archive：[openspec/changes/archive/2026-11-03-preserve-dxf-member-list-focus](../openspec/changes/archive/2026-11-03-preserve-dxf-member-list-focus)
- 完成內容：將構件清單引發的定位與視窗開啟／提升分開，涵蓋正式構件、待修與已排除來源列。；保留即時明細更新、既有選取與定位效果；快速切換後以最新選取為準。；明定未建立、已存在但不可顯示、可顯示三種狀態；隱藏畫布的舊顯示範圍不是定位依據，最新既有選取才是。
- Capabilities：`dxf-review-member-selection`
- 驗證：All 4 artifacts done; all 12 tasks complete. Prior apply records document 279 passing tests, 0 skipped, and Windows GUI checks on one monitor; dual-monitor hardware not verified. Archive checks: strict change and main-spec validation passed; all 60 main specs validated.
- Specs：Synced dxf-review-member-selection: created main spec with 3 requirements and 15 scenarios; requirement bodies and Purpose match the delta; strict validation passed.
<!-- codex-archive-log:entry-end key="2026-11-03-preserve-dxf-member-list-focus" -->

<!-- codex-archive-log:entry-start key="2026-10-25-support-schema3-project-loading" -->
### 2026-10-25｜`support-schema3-project-loading`

- Archive：[openspec/changes/archive/2026-10-25-support-schema3-project-loading](../openspec/changes/archive/2026-10-25-support-schema3-project-loading)
- 完成內容：明確支援 `schema_version: 3` 的既有正式輸入及支撐／圍令成果結構，以及既有允許的「標籤為 3、內容已符合較新結構」相容檔。；版本專用的輸入轉換、成果歷史適配、選用／衝突保留及現行結構再驗證。；高程、新設計設定、輔助限制來源缺省語意；Project 資訊、既有 Zoning／材料、DXF workflow／來源資料保留。
- Capabilities：`project-input-row-schema`、`project-schema-compatibility`
- 驗證：All 4 artifacts done; 21/21 tasks complete; implementation verification records 2867 tests across 167 modules, 0 failures, 0 errors, 1 known missing DXF fixture skip; change strict validation passed.
- Specs：Both delta specs synced and compared: 5 modified and 3 added requirements, 56 scenarios; 20 unrelated requirements preserved; main specs strict validation passed 59/59.
<!-- codex-archive-log:entry-end key="2026-10-25-support-schema3-project-loading" -->

<!-- codex-archive-log:entry-start key="2026-10-25-simplify-single-member-solver-dialogs" -->
### 2026-10-25｜`simplify-single-member-solver-dialogs`

- Archive：[openspec/changes/archive/2026-10-25-simplify-single-member-solver-dialogs](../openspec/changes/archive/2026-10-25-simplify-single-member-solver-dialogs)
- 完成內容：單支圍令採方案 B 的版面、工程摘要／評分拆解及唯讀執行紀錄檢視。；進度、錯誤、搜尋不足、未找到方案、記憶載入及失效狀態的可見性與紀錄保留。；單支支撐的前後側顯示映射，涵蓋上方鄰支摘要及每案局部檢核明細。
- Capabilities：`single-support-reoptimization`、`single-waler-candidate-selection`
- 驗證：All 4 planning artifacts done; 15/15 tasks checked; implementation verification records 2839 passed, 1 external fixture skipped, 0 failures; Windows OS DPI manual visual review remains a documented environment limitation.
- Specs：Both delta specs synced and compared: 1 modified and 6 added requirements, 24 scenarios; 14 unrelated requirements preserved; main specs strict validation passed 59/59; change strict validation passed.
<!-- codex-archive-log:entry-end key="2026-10-25-simplify-single-member-solver-dialogs" -->

<!-- codex-archive-log:entry-start key="2026-10-24-flatten-analysis-result-tabs" -->
### 2026-10-24｜`flatten-analysis-result-tabs`

- Archive：[openspec/changes/archive/2026-10-24-flatten-analysis-result-tabs](../openspec/changes/archive/2026-10-24-flatten-analysis-result-tabs)
- 完成內容：取消「配置結果」容器與其內層頁籤，建立固定順序的五個同層分析頁。；調整既有跳轉結果入口、目前區域文字、兩個歷史頁的刷新與驗證提示。；更新匯出等頁面的導覽說明，避免指向已移除的「配置結果」頁籤。
- Capabilities：`result-history-selection`
- 驗證：All 4 artifacts complete; 12/12 tasks complete; implementation verification passed; observed logs: 105 regression, 13 history UI and 14 boundary tests passed.
- Specs：result-history-selection synced: 1 modified, 2 added; all 59 main specs validated successfully.
<!-- codex-archive-log:entry-end key="2026-10-24-flatten-analysis-result-tabs" -->

<!-- codex-archive-log:entry-start key="2026-10-24-improve-support-design-zone-editing" -->
### 2026-10-24｜`improve-support-design-zone-editing`

- Archive：[openspec/changes/archive/2026-10-24-improve-support-design-zone-editing](../openspec/changes/archive/2026-10-24-improve-support-design-zone-editing)
- 完成內容：新增／修改型式的自訂識別碼、唯一性驗證、引用同步與取消／失敗保護。；純改號的完整工程等價檢查、有效驗證證據轉接及 cache 保留；同次真實工程修改仍走統一 pending，不能只跳過 dirty 或 cache 判斷而留下失效驗證。；移除管理視窗、Main 型式欄位及 Review 工程資訊中的型式名稱顯示；保留識別碼與材料資訊。
- Capabilities：`support-design-zone-settings`
- 驗證：Artifacts 4/4 done；tasks 20/20。實作紀錄：164 項 focused 通過；完整回歸 2804 項，2799 通過、4 項同步改檔來源檢查失敗已用 52 項完整模組重跑通過、1 項缺外部圖面跳過。本次封存未重跑程式測試。
- Specs：support-design-zone-settings 已補齊前置八條需求並同步本次兩條新增、三條修改；最終 13 條，原主規格三條成果歷史規則完整保留。59 份主規格 strict 驗證全通過，本 change strict valid 且無 issues。
<!-- codex-archive-log:entry-end key="2026-10-24-improve-support-design-zone-editing" -->

<!-- codex-archive-log:entry-start key="2026-10-24-unify-result-history-and-validation" -->
### 2026-10-24｜`unify-result-history-and-validation`

- Archive：[openspec/changes/archive/2026-10-24-unify-result-history-and-validation](../openspec/changes/archive/2026-10-24-unify-result-history-and-validation)
- 完成內容：上述候選介面、雙頁籤、逐構件方案／批次／唯一勾選、人工覆寫、刪除與改名引用一致性。；**BREAKING（成果政策）**：以保留方案＋待驗證取代工程／材料／高程／分區等輸入修改後的布局清除及破壞性覆蓋；適用所有可開啟專案，不依設計分區 v1 與否維持兩套清除規則。；統一驗證的觸發、完整性、目前輸入與選用版本檢查、目前狀態／全部原因、無法評估與不合法的區分。
- Capabilities：`dxf-result-export`、`engineering-input-change-impact`、`excel-result-export`、`global-waler-result-adoption`、`member-elevation-connections`、`partial-result-lifecycle`、`project-schema-compatibility`、`rc-waler-optimization-exclusion`、`result-history-selection`、`result-validation`、`single-support-reoptimization`、`single-waler-candidate-selection`、`support-design-zone-settings`、`support-editor-result-mutation`、`waler-editor-result-mutation`
- 驗證：全部 artifacts 完成；tasks 50/50；既有完整測試紀錄為 2777 tests、2776 passed、1 skipped；本次封存未重跑程式測試。
- Specs：15 個 capability 已同步並逐條核對（新增 31、修改 40、移除 1）；openspec validate --specs：59 passed、0 failed；change strict 驗證通過。
<!-- codex-archive-log:entry-end key="2026-10-24-unify-result-history-and-validation" -->

<!-- codex-archive-log:entry-start key="2026-10-23-fix-waler-forbidden-point-consistency" -->
### 2026-10-23｜`fix-waler-forbidden-point-consistency`

- Archive：[openspec/changes/archive/2026-10-23-fix-waler-forbidden-point-consistency](../openspec/changes/archive/2026-10-23-fix-waler-forbidden-point-consistency)
- 完成內容：明定 Waler 禁接點接受有限 `int／float`，保留實際數值，拒絕 bool、字串、null、NaN 與無限值。；修正全域來源驗證與保存／載入的數值契約，保持 version 1 格式與 schema 4。；移除人工計算、編輯基準及單支快取鍵對禁接點的有損整數轉換；更新快取版本隔離舊鍵。
- Capabilities：`global-waler-result-adoption`、`project-schema-compatibility`、`waler-editor-result-mutation`、`waler-plan-evaluation`
- 驗證：All artifacts complete; 15/15 tasks complete; implementation verification recorded as passed; Y1A DXF rerun passed.
- Specs：Four delta specs synced to main specs; openspec validate --specs passed 55/55.
<!-- codex-archive-log:entry-end key="2026-10-23-fix-waler-forbidden-point-consistency" -->

<!-- codex-archive-log:entry-start key="2026-10-23-allow-initial-single-support-calculation" -->
### 2026-10-23｜`allow-initial-single-support-calculation`

- Archive：[openspec/changes/archive/2026-10-23-allow-initial-single-support-calculation](../openspec/changes/archive/2026-10-23-allow-initial-single-support-calculation)
- 完成內容：沒有可接續分區成果時允許首次單支計算，沿用目前同一非空分區的完整幾何與驗證。；首次套用原子建立成果與既有 lifecycle（涵蓋範圍、工程／最佳化判定適用性及逐支來源）；保存目前實際布局，不補出未計算支撐。；正確處理首次快照中的「尚無成果」、套用前出現新成果或 ID 衝突，以及逐支接續、單一完整單位及雙路首次套用。
- Capabilities：`single-support-reoptimization`
- 驗證：All 4 planning artifacts complete; 17/17 tasks complete; implementation verification report present
- Specs：single-support-reoptimization synced: 4 modified and 1 added requirements; 55 main specs validated, 0 failed
<!-- codex-archive-log:entry-end key="2026-10-23-allow-initial-single-support-calculation" -->

<!-- codex-archive-log:entry-start key="2026-10-22-highlight-engineering-input-errors" -->
### 2026-10-22｜`highlight-engineering-input-errors`

- Archive：[openspec/changes/archive/2026-10-22-highlight-engineering-input-errors](../openspec/changes/archive/2026-10-22-highlight-engineering-input-errors)
- 完成內容：Main 圍令／支撐／斜撐詳情、Jack 設定與三槽斷點的欄位／區塊顏色及文字原因。；最小、向後相容的結構化問題定位；支援多欄、槽位及跨構件關聯，不以解析中文訊息猜欄位。；草稿套用、明確全案驗證與既有求解前檢查的共用顯示；問題解決／資料改變後的清除與重檢。
- Capabilities：`engineering-input-error-presentation`
- 驗證：Artifacts 4/4 done; tasks 14/14 complete. Implementation verification reviewed (recorded main regression 150 passed; later focused fixes passed); no production tests rerun during archive. Change strict validation and main specs strict validation 55/55 passed. User accepted 100%/150% Tk font-scale screenshots; native Windows DPI 125%, native 100%/150% and multi-monitor DPI untested.
- Specs：Created engineering-input-error-presentation main spec: 6 added requirements and 16 scenarios; all requirement bodies and Purpose match the delta exactly. Main specs strict validation 55 passed, 0 failed. Archived links rebased and verified.
<!-- codex-archive-log:entry-end key="2026-10-22-highlight-engineering-input-errors" -->

<!-- codex-archive-log:entry-start key="2026-10-20-separate-member-and-project-validation" -->
### 2026-10-20｜`separate-member-and-project-validation`

- Archive：[openspec/changes/archive/2026-10-20-separate-member-and-project-validation](../openspec/changes/archive/2026-10-20-separate-member-and-project-validation)
- 完成內容：**BREAKING（編輯操作契約）**：非空且可判定的零長構件、負柱位／托梁位置及超長位置，提前到單筆套用拒絕；使用同次新座標，不猜缺漏值。；共用本構件規則與明確的編輯／全案模式，避免兩套公式或全案必填規則反向阻止逐步編輯。；共用全案檢查報告與操作適用範圍，整合單支／全部圍令、單支／分區支撐四個自動計算入口。
- Capabilities：`engineering-member-draft-editing`、`main-project-validation`
- 驗證：Artifacts 4/4 done; tasks 16/16; implementation verification maps 5 requirements and 29 scenarios. Recorded core 267 passed, final focused 97 passed, real Tk 30 passed; expanded GUI 43/44 with one keyboard timeout, unchanged isolated retry 4/4 passed; no production tests rerun during archive. Archive-time strict change validation and main specs 54/54 passed.
- Specs：Synced both capabilities: 2 modified and 3 added requirements, all 29 delta scenarios matched; 13 unrelated requirements and original Purpose preserved; main specs strict validation 54 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-20-separate-member-and-project-validation" -->

<!-- codex-archive-log:entry-start key="2026-10-20-edit-engineering-members-atomically" -->
### 2026-10-20｜`edit-engineering-members-atomically`

- Archive：[openspec/changes/archive/2026-10-20-edit-engineering-members-atomically](../openspec/changes/archive/2026-10-20-edit-engineering-members-atomically)
- 完成內容：**BREAKING（操作契約）**：Main 三類工程資料由逐欄立即提交改為整筆套用；表格欄位編輯也進同一構件草稿，不能繞過。；統一詳情套用／取消修改、待套用狀態及離開守衛；整合斷點與 Jack 子視窗。；完整草稿編輯驗證、同一 baseline／stale 檢查，以及既有 Application 交易的一次採用。
- Capabilities：`engineering-input-change-impact`、`engineering-member-draft-editing`、`main-project-validation`、`main-window-project-controls`、`support-jack-configuration`、`support-required-joints`、`unsaved-changes-navigation-guard`
- 驗證：20/20 tasks complete; prior implementation verification and Windows 100%/150% DPI acceptance passed; archive-time main specs strict validation 54/54 passed; change strict validation passed
- Specs：Synced all 7 capabilities: 6 requirements added, 9 modified; all delta requirements/scenarios match; unrelated main-spec content preserved
<!-- codex-archive-log:entry-end key="2026-10-20-edit-engineering-members-atomically" -->

<!-- codex-archive-log:entry-start key="2026-10-20-validate-support-jack-side-targets" -->
### 2026-10-20｜`validate-support-jack-side-targets`

- Archive：[openspec/changes/archive/2026-10-20-validate-support-jack-side-targets](../openspec/changes/archive/2026-10-20-validate-support-jack-side-targets)
- 完成內容：新增可重用的斷點側別／目標區域方向判定，以及普通／雙路支撐的一致有效柱位置來源。；接入 `ProjectDataValidator` 與整體／單支支撐自動預檢；四個 GUI 求解入口、公開 builders 及既有基本驗證呼叫者沿同一 gate 生效。；可定位錯誤訊息、唯讀失敗語意、直接 use case／warm cache 防繞過、回歸測試及實作後的 Domain／Solver／Workflow 文件更新。
- Capabilities：`main-project-validation`、`support-required-joints`
- 驗證：Artifacts complete; tasks 17/17; 6 requirements and 26 scenarios verified; focused 271 tests (1 skipped), boundary 14 tests passed. Full suite 2475 tests: 1 pre-existing DXF mappingproxy error reproduced on preapply modules, 57 environment/fixture skips; repository suite is not fully green. Change strict validation passed.
- Specs：Synced main-project-validation and support-required-joints: 6 added requirements, 26 scenarios; original requirements preserved; openspec validate --specs --strict: 53 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-20-validate-support-jack-side-targets" -->

<!-- codex-archive-log:entry-start key="2026-10-20-polish-support-jack-settings" -->
### 2026-10-20｜`polish-support-jack-settings`

- Archive：[openspec/changes/archive/2026-10-20-polish-support-jack-settings](../openspec/changes/archive/2026-10-20-polish-support-jack-settings)
- 完成內容：支撐詳情的合併摘要、選取／未選取狀態及單一設定入口。；設定彈窗的緊湊版面、支撐識別、單選數量、條件式第二欄、短說明與錯誤呈現。；套用、取消、鍵盤操作、stale 及 no-op 與既有提交流程的整合驗證。
- Capabilities：`support-jack-configuration`
- 驗證：4/4 artifacts and 14/14 tasks complete; implementation verification recorded 164 related tests passed, 0 skipped; user manual UI acceptance, no screenshots; no production tests rerun during archive.
- Specs：Synced support-jack-configuration: 4 added requirements and 13 scenarios; original 8 requirements preserved; main specs validation 53/53 passed; strict change validation passed.
<!-- codex-archive-log:entry-end key="2026-10-20-polish-support-jack-settings" -->

<!-- codex-archive-log:entry-start key="2026-10-19-remove-dxf-source-elevation-editing" -->
### 2026-10-19｜`remove-dxf-source-elevation-editing`

- Archive：[openspec/changes/archive/2026-10-19-remove-dxf-source-elevation-editing](../openspec/changes/archive/2026-10-19-remove-dxf-source-elevation-editing)
- 完成內容：**BREAKING（操作契約）**：取消整合前來源的個別高程設定及藉此拆分構件的使用者命令；包括高程視窗與工程資料面板兩處入口。；保留正式 Review 構件的個別編輯及批次設定；來源識別碼不能再作為使用者個別編輯目標。；以新的來源整合 requirement 取代現行 `member-elevation-connections` 中含「初次零值後仍可分開來源」承諾的 requirement，明確撤銷該操作，完整保留不同有效高程的來源隔離及圍令分組保護。
- Capabilities：`member-center-elevations`、`member-elevation-connections`
- 驗證：11/11 tasks complete; implementation verification passed; recorded 248 related cases passed
- Specs：Synced both delta specs and verified exact requirements; main specs validation 53 passed, 0 failed
<!-- codex-archive-log:entry-end key="2026-10-19-remove-dxf-source-elevation-editing" -->

<!-- codex-archive-log:entry-start key="2026-10-19-remove-dxf-review-member-list-filter" -->
### 2026-10-19｜`remove-dxf-review-member-list-filter`

- Archive：[openspec/changes/archive/2026-10-19-remove-dxf-review-member-list-filter](../openspec/changes/archive/2026-10-19-remove-dxf-review-member-list-filter)
- 完成內容：移除構件檢核上方的四選一篩選下拉選單及僅供其使用的 UI 狀態與判斷。；清單固定採用原「全部構件」語意，保留角色分類、組別標示、已排除來源與選取定位。；修改對應規格，並在實作驗證後更新 `docs/WORKFLOW.md` 的清單操作說明。
- Capabilities：`dxf-waler-level-groups`
- 驗證：4/4 artifacts and 7/7 tasks complete; recorded implementation verification passed; full run 323/324 with old test premise, latest 31 tests passed; no product tests rerun during archive.
- Specs：Synced dxf-waler-level-groups: 1 modified requirement, 7 scenarios; 53/53 main specs validated; strict change validation passed.
<!-- codex-archive-log:entry-end key="2026-10-19-remove-dxf-review-member-list-filter" -->

<!-- codex-archive-log:entry-start key="2026-10-19-add-dxf-elevation-display-filter" -->
### 2026-10-19｜`add-dxf-elevation-display-filter`

- Archive：[openspec/changes/archive/2026-10-19-add-dxf-elevation-display-filter](../openspec/changes/archive/2026-10-19-add-dxf-elevation-display-filter)
- 完成內容：在 Preview 顯示控制附近提供唯讀單選高程下拉選單，以整數 mm 精確篩選並以 m 顯示三位小數。；統一工程構件、標籤、來源外框／文字與圖面命中的高程顯示投影，保留最小 focus 及既有工具例外。；正式高程或目前構件集合更新時，刷新衍生選項與圖面；新增選項不由清單可見性或角色開關決定。
- Capabilities：`dxf-review-layer-visibility`
- 驗證：Artifacts 4/4 done; tasks 20/20 complete; implementation review covers 7 requirements and 32 scenarios. Recorded Preview regression: 63 passed including 9 real Tk cases. Full DXF batch: 1150 tests, 1148 passed, 1 pre-existing mappingproxy deepcopy error reproduced before apply, 1 missing-fixture skip; not fully green. Archive workflow did not rerun production tests; change strict validation passed.
- Specs：Synced dxf-review-layer-visibility: 6 added and 1 modified requirement; all 32 delta scenarios matched; 11 unrelated requirement blocks and Purpose preserved. Main specs strict validation: 53 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-19-add-dxf-elevation-display-filter" -->

<!-- codex-archive-log:entry-start key="2026-10-19-enforce-same-elevation-connections" -->
### 2026-10-19｜`enforce-same-elevation-connections`

- Archive：[openspec/changes/archive/2026-10-19-enforce-same-elevation-connections](../openspec/changes/archive/2026-10-19-enforce-same-elevation-connections)
- 完成內容：**BREAKING（工程驗證）**：缺高程的舊 Project 不再可直接通過驗證／求解；Open／Save 仍可用且不補值。；新增同高程必要條件、早期來源保護、候選／接觸／雙路／托梁／角撐關聯重驗與全案驗證。；改為新建預設零；把高程有效值與工程關係納入確認及有效相依事實，取代前置功能「高程不影響工程」的限定。
- Capabilities：`dxf-waler-level-groups`、`member-center-elevations`、`member-elevation-connections`、`member-elevation-persistence`、`paused-dxf-review-source-relink`、`project-schema-compatibility`
- 驗證：Artifacts 全部完成，41/41 tasks；封存前 change strict validation 通過；實作驗證紀錄為 2384 tests：2361 pass、22 skip、0 failure、1 個前置 mappingproxy deepcopy error，未宣稱全綠；Y1A 未提供實際雙高程設定，不宣稱真實雙層驗證。封存流程未重跑程式測試。
- Specs：6 個 capability 已同步，新增 19、修改 5、移除 2 項 requirement；全部 delta 逐項核對一致，保留未提及的既有情境；openspec validate --specs --strict：53/53 通過。
<!-- codex-archive-log:entry-end key="2026-10-19-enforce-same-elevation-connections" -->

<!-- codex-archive-log:entry-start key="2026-10-18-align-main-project-validation" -->
### 2026-10-18｜`align-main-project-validation`

- Archive：[openspec/changes/archive/2026-10-18-align-main-project-validation](../openspec/changes/archive/2026-10-18-align-main-project-validation)
- 完成內容：共用有具名 50 mm 容許值的有限線段投影，涵蓋 Strut／Brace 的 Waler 禁接點。；驗證按鈕新增既有編輯收尾，基本 validator 補雙路 Jack 契約。；新增唯讀求解準備報告，沿用既有 builders／local region helper，不呼叫搜尋、不清成果或快取。
- Capabilities：`main-project-validation`
- 驗證：Artifacts 4/4; tasks 9/9. Recorded regression: 336 tests, 329 passed, 7 GUI skipped (Tcl initialization), 0 failures/errors. No production tests rerun during archive.
- Specs：Created main-project-validation; all 6 added requirements and 12 scenarios matched. Main specs strict validation: 52 passed, 0 failed; change strict validation passed.
<!-- codex-archive-log:entry-end key="2026-10-18-align-main-project-validation" -->

<!-- codex-archive-log:entry-start key="2026-10-18-add-single-support-reoptimization" -->
### 2026-10-18｜`add-single-support-reoptimization`

- Archive：[openspec/changes/archive/2026-10-18-add-single-support-reoptimization](../openspec/changes/archive/2026-10-18-add-single-support-reoptimization)
- 完成內容：在「工程配置 → 支撐」並列新增獨立單支重算按鈕，開啟單支／雙路單位的搜尋、局部鄰支篩選、前五名及預覽套用流程。；新增勾選集合的局部鄰接契約；局部檢核只在 Dialog 顯示，不寫入 diagnostics、metadata、保存檔或 Excel／DXF。；將成功採用的目標布局記為自動產生；其餘布局原樣保留，衍生整體資訊按目前完整性重建。
- Capabilities：`single-support-reoptimization`、`support-adjacency`
- 驗證：Artifacts 4/4 done; tasks 24/24 complete; change strict validation passed. Reviewed implementation verification: 13 requirements / 46 scenarios, required regression 322 passed / 1 environment skip, 13 distinct real Tk GUI cases passed. Full repository is not fully green: 10 unrelated DXF issues and one extra predecessor GUI failure recorded; independent reproduction documented. No production tests rerun during archive.
- Specs：Synced both capabilities: 13 added requirements and 46 scenarios matched exactly; all 19 existing support-adjacency requirement blocks and its Purpose preserved. Main specs strict validation: 51 passed, 0 failed. Archived files verified against pre-move SHA-256 manifest, including .openspec.yaml.
<!-- codex-archive-log:entry-end key="2026-10-18-add-single-support-reoptimization" -->

<!-- codex-archive-log:entry-start key="2026-10-18-scope-engineering-result-invalidation" -->
### 2026-10-18｜`scope-engineering-result-invalidation`

- Archive：[openspec/changes/archive/2026-10-18-scope-engineering-result-invalidation](../openspec/changes/archive/2026-10-18-scope-engineering-result-invalidation)
- 完成內容：新增 Application 主持的工程資訊修改影響計畫與確認交易；Main 只呈現計畫及採用結果。；分開管理單支布局、支撐分區評估、全域圍令選擇的目前適用狀態，支援部分成果而不捏造缺失方案。；Runtime 採保守範圍：接受且有成果 effects 時，全部 snapshots 失效、取消 running executions，清空 Support Phase1 cache 與 Waler memory，沿用 stale completion guard；沒有成果 effects 不動 Solver／cache。
- Capabilities：`engineering-input-change-impact`、`global-waler-result-adoption`、`partial-result-lifecycle`、`project-schema-compatibility`、`support-editor-result-mutation`
- 驗證：Artifacts 4/4; tasks 34/34; implementation verification recorded. Focused and Solver regression passed; real Tk GUI 5/5 passed. Full suite: 2229 tests, 2220 passed, 8 skipped, 1 pre-existing DXF mappingproxy deepcopy error reproduced before apply; suite is not fully green.
- Specs：Synced all 26 added requirements across 5 capabilities (2 new, 3 updated); all existing requirement blocks preserved; main-spec validation 50/50 passed; change strict validation passed.
<!-- codex-archive-log:entry-end key="2026-10-18-scope-engineering-result-invalidation" -->

<!-- codex-archive-log:entry-start key="2026-10-18-add-member-center-elevations" -->
### 2026-10-18｜`add-member-center-elevations`

- Archive：[openspec/changes/archive/2026-10-18-add-member-center-elevations](../openspec/changes/archive/2026-10-18-add-member-center-elevations)
- 完成內容：新增中心高程值、四組選取套用、Review 個別編輯、完成條件與 Main 三類構件個別編輯。；取消討論早期的全案共用值、持續繼承預設、保留個別例外及首次自動勾選方案；批次高程是明確覆蓋操作。；新增選用 Project 高程資料及 Review 高程決策保存／重建；不變更既有 `input_data` row shape，不提供舊結構 migration。
- Capabilities：`member-center-elevations`、`member-elevation-persistence`、`paused-dxf-review-source-relink`、`project-schema-compatibility`
- 驗證：Artifacts done; 32/32 tasks complete; strict change validation passed. Recorded implementation verification passed; 1 Tk smoke skipped due to missing init.tcl. No production tests rerun during archive.
- Specs：Synced all 4 capabilities: 19 added requirements and 73 scenarios matched; 21 existing requirements preserved. Main specs strict validation: 48 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-18-add-member-center-elevations" -->

<!-- codex-archive-log:entry-start key="2026-10-18-simplify-support-projected-spacing" -->
### 2026-10-18｜`simplify-support-projected-spacing`

- Archive：[openspec/changes/archive/2026-10-18-simplify-support-projected-spacing](../openspec/changes/archive/2026-10-18-simplify-support-projected-spacing)
- 完成內容：**BREAKING（比較語意）**：取消同共同區域篩選，跨區Jack也須滿足500 mm；同一局部布局的新全域valid／minimum／選中方案可能與舊結果不同。；取消整組重疊gate、共同柱列matching／boundary對齊、strict common targets及候選後common target filter。局部target本身仍須存在且候選符合。；自動、人工、Phase2、minimum及顯示共用無區域篩選的physical pair集合；空pair只可能源自沒有鄰居或某側沒有實際Jack，不因區域不同。
- Capabilities：`support-adjacency`、`support-common-regions`、`support-jack-configuration`
- 驗證：spec-driven artifacts done；25/25 tasks；既有 implementation verification 無 critical。全量 2110 項：2106 pass、3 skip、1 fixture error 已修正，57 項重跑通過；修正後未再次全量重跑。
- Specs：三份主規格已同步：新增10、修改18、移除14條；逐條合併核對一致，openspec validate --specs：46 passed、0 failed。
<!-- codex-archive-log:entry-end key="2026-10-18-simplify-support-projected-spacing" -->

<!-- codex-archive-log:entry-start key="2026-10-17-add-dxf-waler-level-groups" -->
### 2026-10-17｜`add-dxf-waler-level-groups`

- Archive：[openspec/changes/archive/2026-10-17-add-dxf-waler-level-groups](../openspec/changes/archive/2026-10-17-add-dxf-waler-level-groups)
- 完成內容：以「圍令（第一層）」取代用途清單中的「圍令」，新增「圍令（第二層）」；原有 `waler` 資料與程式入口繼續代表第一層。；兩組共用 Waler 工程角色；辨識結果、Review 來源與重建流程能依來源圖層查回組別。；所有 destructive source consolidation 都以組別隔離，包含 HATCH 等價外框 suppression、LINE 群組合併、outline／centerline 整合及 candidate 去重；工程驗證仍在兩組聯集上進行。
- Capabilities：`dxf-review-layer-visibility`、`dxf-waler-level-groups`
- 驗證：All artifacts complete; 23/23 tasks complete. Recorded implementation verification passed; one existing missing-fixture skip. Strict change validation passed; no production tests rerun during archive.
- Specs：Synced both delta specs: 9 added requirements, 8 modified requirements including 1 rename; 17 delta requirements and 91 scenarios matched, 4 unaffected visibility requirements preserved. Main specs strict validation: 46 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-17-add-dxf-waler-level-groups" -->

<!-- codex-archive-log:entry-start key="2026-10-17-revise-support-zoning-common-regions" -->
### 2026-10-17｜`revise-support-zoning-common-regions`

- Archive：[openspec/changes/archive/2026-10-17-revise-support-zoning-common-regions](../openspec/changes/archive/2026-10-17-revise-support-zoning-common-regions)
- 完成內容：**BREAKING（行為，非新增檔案版本）**：移除 DXF initial Zoning 建議及 `"DXF"` fallback；新匯入支撐需由使用者指定分區才能參與該分區求解。；解除一般 Zoning 的 5 mm 長度差限制，新增全組共同重疊及共同柱列區域。；嚴格檢查自動目標唯一對應與全組 multiset／subset；局部長支撐可使用共同重疊外、但仍在其正確目標柱列區域內的 Jack 位置。
- Capabilities：`support-adjacency`、`support-common-regions`、`support-jack-configuration`
- 驗證：All artifacts complete; 50/50 tasks complete. No tests rerun during archive.
- Specs：All 3 delta specs already synced; main specs validation: 45 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-17-revise-support-zoning-common-regions" -->

<!-- codex-archive-log:entry-start key="2026-10-17-add-required-support-joints" -->
### 2026-10-17｜`add-required-support-joints`

- Archive：[openspec/changes/archive/2026-10-17-add-required-support-joints](../openspec/changes/archive/2026-10-17-add-required-support-joints)
- 完成內容：每支固定三組一般斷點，以位置及可留白的 Jack 側別成對設定；所有啟用位置及適用側別同時成立。；主畫面 Strut detail 直接呈現三欄兩列，透過 Application 一次採用；未選支撐停用，不新增整排統一設定或只在結果 Editor 設定。；正式共用驗證增加側別 facts／issues；生成、shared、cache、diagnostics 與人工 stale 同步承接。
- Capabilities：`project-input-row-schema`、`support-editor-result-mutation`、`support-required-joints`、`support-shim-joint-validation`
- 驗證：Artifacts done; tasks 29/29; recorded implementation verification passed; unittest 2017 OK (1 existing fixture skip)
- Specs：Synced all 4 capabilities; 19 requirements and 96 scenarios matched; main specs validation 44 passed, 0 failed; strict change validation passed
<!-- codex-archive-log:entry-end key="2026-10-17-add-required-support-joints" -->

<!-- codex-archive-log:entry-start key="2026-10-14-compact-dxf-preview-visibility" -->
### 2026-10-14｜`compact-dxf-preview-visibility`

- Archive：[openspec/changes/archive/2026-10-14-compact-dxf-preview-visibility](../openspec/changes/archive/2026-10-14-compact-dxf-preview-visibility)
- 完成內容：增加單行摘要、可收合分組面板與角色批次操作。；將「疊加工程原始外框」簡稱為「原始外框」，展開面板提供完整用途說明。；改用留白與分隔線，不增加圖示系統、配色設定或新顯示分類。
- Capabilities：`dxf-review-layer-visibility`
- 驗證：All 4 artifacts complete; 19/19 tasks complete; strict change validation passed. Implementation verification recorded: DXF regression 1038 passed and 1 existing fixture skip; six native Windows Tk layout cases passed. See tasks.md verification evidence and known limitations.
- Specs：Synced dxf-review-layer-visibility: 3 added requirements, 2 modified requirements, 7 unchanged requirements preserved; all 31 delta scenarios verified against main spec. Strict validation passed for all 43 main specs.
<!-- codex-archive-log:entry-end key="2026-10-14-compact-dxf-preview-visibility" -->

<!-- codex-archive-log:entry-start key="2026-10-14-add-independent-support-jacks" -->
### 2026-10-14｜`add-independent-support-jacks`

- Archive：[openspec/changes/archive/2026-10-14-add-independent-support-jacks](../openspec/changes/archive/2026-10-14-add-independent-support-jacks)
- 完成內容：新增每支 Strut 的數量及複數區域設定、完整 Jack facts、雙 Jack 分離檢核與候選生成。；同區域 spacing 統一供自動求解、人工重算、shared units、最小距離與診斷使用，且適用單 Jack 與雙 Jack 的混合分區。；明確擴充接頭計數與端部 preference 至全部實體 Jack；實際恰一支的單 Jack Phase 1 scores／候選保持既有行為。使用者選擇 A：數量不符的人工布局也按實際 Jack 計算端部分數，actual 0 時為 0，不沿用舊缺值 -1 造成的 5000 分；仍為 invalid，其他權重／公式不變。Phase 2 跨區語意依本次需求改變。
- Capabilities：`project-input-row-schema`、`project-schema-compatibility`、`support-adjacency`、`support-jack-configuration`、`support-shim-joint-validation`
- 驗證：Artifacts 4/4 done; tasks 40/40 complete; strict change validation passed. Implementation verification and regression evidence retained in archived tasks.md; no implementation tests rerun during archive.
- Specs：Five delta specs synced and verified: 32 requirements and 153 scenarios match, unrelated requirements/scenarios preserved; 13 added, 19 modified, 1 renamed. openspec validate --specs --strict: 43 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-14-add-independent-support-jacks" -->

<!-- codex-archive-log:entry-start key="2026-10-13-rebuild-waler-formalization-diagnostics" -->
### 2026-10-13｜`rebuild-waler-formalization-diagnostics`

- Archive：[openspec/changes/archive/2026-10-13-rebuild-waler-formalization-diagnostics](../openspec/changes/archive/2026-10-13-rebuild-waler-formalization-diagnostics)
- 完成內容：明定legacy message disposition與current-state diagnostic rebuild的責任邊界；前者不得冒充後者。；對四個allowlisted codes建立producer／cause contract：Waler-role automatic envelope/contact outcome可在唯一歸屬且cause被取代時解除；member-role terminal problem不可因同code被清除。；明定人工正式化後必須依A2重建structured terminal topology：抽出中性pure terminal relation core，由automatic／manual adapters共用；人工線不偽裝成envelope，也不進入automatic face selection。
- Capabilities：`dxf-waler-engineering-line-repair`
- 驗證：OpenSpec strict validation passed; focused and expanded suites passed; full regression 1910 passed, 2 skipped
- Specs：Synced two MODIFIED requirements to dxf-waler-engineering-line-repair; openspec validate --specs: 42 passed, 0 failed
<!-- codex-archive-log:entry-end key="2026-10-13-rebuild-waler-formalization-diagnostics" -->

<!-- codex-archive-log:entry-start key="2026-10-11-use-single-active-main-preview" -->
### 2026-10-11｜`use-single-active-main-preview`

- Archive：[openspec/changes/archive/2026-10-11-use-single-active-main-preview](../openspec/changes/archive/2026-10-11-use-single-active-main-preview)
- 完成內容：popout 必須先以最新正式 state 完成 staged render 與 final commit validation；first render 後若正式 preview input、shared selection 或 canonical target projection 改變，必須在 commit 前合併並重新 render，直到 staged surface 對應最新 generation。；popout 成功 commit 後，embedded SHALL 設為 inactive 後完整 dispose，並解除其 Tk／Matplotlib UI 資源；主畫面原區域改為不含工程圖面的輕量 placeholder。；placeholder SHALL 提供叫回既有 popout、恢復 embedded 的操作；recovery placeholder 另提供重試 embedded、重新開啟 popout與圖片匯出，不得建立隱藏 preview。
- Capabilities：`main-preview-popout`
- 驗證：Artifacts 4/4 done; tasks 28/28 complete; strict validation passed; affected tests 182/182 passed; full suite 1890 tests had 1 unrelated DXF layer-default failure and 1 missing-fixture skip, archived after explicit user confirmation
- Specs：Synced main-preview-popout: 5/5 requirements and 41/41 scenarios matched delta; openspec validate --specs passed 42/42
<!-- codex-archive-log:entry-end key="2026-10-11-use-single-active-main-preview" -->

<!-- codex-archive-log:entry-start key="2026-10-10-enrich-dxf-review-diagnostic-details" -->
### 2026-10-10｜`enrich-dxf-review-diagnostic-details`

- Archive：[openspec/changes/archive/2026-10-10-enrich-dxf-review-diagnostic-details](../openspec/changes/archive/2026-10-10-enrich-dxf-review-diagnostic-details)
- 完成內容：補強 warning 顯示 contract：所有可取得的正式構件 ID、候選／競爭對象、端別、採用結果、量測值與單位都必須保留，且不得以通用文案抹除關鍵差異。；明定顯示補強不得修改 `source_handles` 或 `member_ids`；候選、競爭、暫採與忽略對象只能來自既有 candidate outcome、terminal topology、association result、producer message，或既有 helper 的唯讀重算結果。；中間柱候選使用既有 `column_association_options()`、`ambiguous_column_repair_options()`、`plan_column_association_repair()`；authoritative Strut 距離／投影與 Corner Brace 初始連接原因也必須從既有 helper 取得，formatter 不自行複製幾何規則。
- Capabilities：`dxf-double-support-recognition`、`dxf-review-engineering-data-presentation`
- 驗證：OpenSpec strict valid；focused 528 passed、1 個使用者核准忽略的 Y29 mapping mismatch；full 1881 passed、1 skipped、同一個已核准 mismatch；boundary 13 passed；core 168 passed
- Specs：2 份 delta specs 已同步；openspec validate --specs：42 passed、0 failed
<!-- codex-archive-log:entry-end key="2026-10-10-enrich-dxf-review-diagnostic-details" -->

<!-- codex-archive-log:entry-start key="2026-10-09-unify-dxf-preview-visibility-controls" -->
### 2026-10-09｜`unify-dxf-preview-visibility-controls`

- Archive：[openspec/changes/archive/2026-10-09-unify-dxf-preview-visibility-controls](../openspec/changes/archive/2026-10-09-unify-dxf-preview-visibility-controls)
- 完成內容：在 DXF 圖面預覽提供一致的「顯示項目」控制區。；提供圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線八個獨立開關；預設全部顯示。；保留原始來源外框的疊加總開關，並使其與各角色開關有明確、可測試的組合規則。
- Capabilities：`dxf-review-layer-visibility`
- 驗證：artifacts 4/4 complete; tasks 15/15 complete; OpenSpec strict validation passed; main specs validation passed; relevant test run retained 1 pre-existing unrelated Y29 mapping failure explicitly accepted for archive
- Specs：dxf-review-layer-visibility synced to main specs and verified: 9 requirements, 32 scenarios
<!-- codex-archive-log:entry-end key="2026-10-09-unify-dxf-preview-visibility-controls" -->

<!-- codex-archive-log:entry-start key="2026-10-09-add-detachable-main-preview" -->
### 2026-10-09｜`add-detachable-main-preview`

- Archive：[openspec/changes/archive/2026-10-09-add-detachable-main-preview](../openspec/changes/archive/2026-10-09-add-detachable-main-preview)
- 完成內容：在主畫面 Preview navigation toolbar 新增「另開視窗」按鈕。；提供可調整大小、非模態且同時間僅一個實例的主畫面預覽視窗。；讓獨立視窗依目前 Project input、committed results、可見狀態與選取狀態顯示最新預覽；主畫面重畫時同步刷新已開啟的獨立視窗。
- Capabilities：`main-preview-popout`
- 驗證：All 4 artifacts complete; all 15 tasks complete; strict change validation passed; focused preview and affected regression suites passed; full suite ran 1850 tests with 1847 passed, 1 unrelated pre-existing DXF layer-mapping failure, and 2 environment/fixture skips.
- Specs：Synced main-preview-popout to main specs: created canonical spec with 5 requirements and 19 scenarios; exact delta merge comparison passed; openspec validate --specs passed 41 specs with 0 failures.
<!-- codex-archive-log:entry-end key="2026-10-09-add-detachable-main-preview" -->

<!-- codex-archive-log:entry-start key="2026-10-09-recover-waler-source-topology" -->
### 2026-10-09｜`recover-waler-source-topology`

- Archive：[openspec/changes/archive/2026-10-09-recover-waler-source-topology](../openspec/changes/archive/2026-10-09-recover-waler-source-topology)
- 完成內容：新增 Waler source-topology recovery authority tier，適用於一般 `LINE` group、open／closed `LWPOLYLINE` 與 Waler-role root `INSERT` 的來源內幾何。；新增具名 `waler_topology_recovery_gap_mm = 5.0` recognition boundary；每個必要虛擬閉合距離 `<= 5.0 mm` 才可參與復原，且不得取代數值精度常數或共用 endpoint tolerance。；以 whole-source evidence 產生、去重並驗證 envelope hypotheses；只有唯一完整、無衝突的 component envelope 才可自動採用。
- Capabilities：`dxf-waler-contact-face-recognition`、`dxf-waler-source-topology-recovery`
- 驗證：22/22 tasks complete; strict change validation passed; focused tests passed; full suite ran 1835 tests with one user-accepted scope-external known exception for ES-圍令RC mapping expectation
- Specs：Synced and verified: dxf-waler-contact-face-recognition modified; dxf-waler-source-topology-recovery created; openspec validate --specs passed 40/40
<!-- codex-archive-log:entry-end key="2026-10-09-recover-waler-source-topology" -->

<!-- codex-archive-log:entry-start key="2026-10-09-confirm-manual-result-edits" -->
### 2026-10-09｜`confirm-manual-result-edits`

- Archive：[openspec/changes/archive/2026-10-09-confirm-manual-result-edits](../openspec/changes/archive/2026-10-09-confirm-manual-result-edits)
- 完成內容：Support 與 Waler 編輯器改為 session-local draft，不在每次表格操作後修改正式 result state。；兩個編輯器新增「確認」，用來重新 staging 並一次提交確認當下的完整輸入；最近一次 successful draft 只供 Editor 顯示與繼續修正，不得在目前輸入失敗時作為 fallback 提交來源。；原「關閉」改為「取消」；取消與視窗關閉共用 discard semantics。
- Capabilities：`support-editor-result-mutation`、`waler-editor-result-mutation`
- 驗證：Artifacts 4/4 done, tasks 15/15 complete, strict validation passed, focused regression 196 passed, unrelated DXF failure recorded
- Specs：Synced and verified, support spec updated, waler spec created, openspec validate specs 39/39 passed
<!-- codex-archive-log:entry-end key="2026-10-09-confirm-manual-result-edits" -->

<!-- codex-archive-log:entry-start key="2026-10-07-fix-project-menu-label-and-tab-colors" -->
### 2026-10-07｜`fix-project-menu-label-and-tab-colors`

- Archive：[openspec/changes/archive/2026-10-07-fix-project-menu-label-and-tab-colors](../openspec/changes/archive/2026-10-07-fix-project-menu-label-and-tab-colors)
- 完成內容：將 Project cascade 的動態 label 更新改為穩定識別，不再依賴未驗證的固定數字 index。；保證狀態刷新前後頂層選單仍只有一個 Project cascade，且「檔案」與「說明」名稱不被改寫。；為主 Notebook 與巢狀次 Notebook 定義不同 ttk style，採用低彩度藍灰色；選取狀態使用較深底色與白字，次層使用較淡色階，並保留 disabled／focus 可讀性。
- Capabilities：`main-window-project-controls`
- 驗證：Artifacts 4/4 done; tasks 12/12 complete; implementation verification passed.
- Specs：main-window-project-controls synced; openspec validate --specs: 38 passed, 0 failed.
<!-- codex-archive-log:entry-end key="2026-10-07-fix-project-menu-label-and-tab-colors" -->

<!-- codex-archive-log:entry-start key="2026-10-07-simplify-main-window-project-controls" -->
### 2026-10-07｜`simplify-main-window-project-controls`

- Archive：[openspec/changes/archive/2026-10-07-simplify-main-window-project-controls](../openspec/changes/archive/2026-10-07-simplify-main-window-project-controls)
- 完成內容：移除主視窗頂部 Project toolbar，以及其中的 New、Project Combobox、Open、Save、Save As、完整重新投影按鈕與快速狀態文字。；將「檔案」選單整理為：新建專案、開啟專案…、儲存專案、另存新專案…、結束，並提供 `Ctrl+N`、`Ctrl+O`、`Ctrl+S`、`Ctrl+Shift+S`。；Save與Save As新增共用的active-editor completion gate：合法pending值先提交並納入本次payload；不合法時保留editor並取消儲存，不執行任何persistence。
- Capabilities：`main-window-project-controls`、`unsaved-changes-navigation-guard`
- 驗證：29/29 tasks complete; strict validation passed; 1787 tests passed, 2 skipped
- Specs：Synced and verified: main-window-project-controls created; unsaved-changes-navigation-guard updated; openspec validate --specs passed 38/38
<!-- codex-archive-log:entry-end key="2026-10-07-simplify-main-window-project-controls" -->

<!-- codex-archive-log:entry-start key="2026-10-07-bundle-seeded-project-cases" -->
### 2026-10-07｜`bundle-seeded-project-cases`

- Archive：[openspec/changes/archive/2026-10-07-bundle-seeded-project-cases](../openspec/changes/archive/2026-10-07-bundle-seeded-project-cases)
- 完成內容：將目前 `Y05車站第一層支撐` 與 `Y29車站第一層支撐` 的正式內容建立為 tracked release asset 快照。；修改 `SupportSolver.spec`，把兩個案例的 `project.json` 與 `source/source.dxf` 複製到成品 `project_cases/` 的相同 managed layout。；明確禁止將兩個案例的 `project.json.bak`、其他 Project、`test_cases/` 或 `tests/fixtures/` 帶入正式包。
- Capabilities：`release-package-assets`
- 驗證：all artifacts complete; 11/11 tasks complete; implementation verification passed
- Specs：release-package-assets synced; openspec validate --specs --strict passed
<!-- codex-archive-log:entry-end key="2026-10-07-bundle-seeded-project-cases" -->

<!-- codex-archive-log:entry-start key="2026-10-07-stage-multiple-dxf-source-exclusions" -->
### 2026-10-07｜`stage-multiple-dxf-source-exclusions`

- Archive：[openspec/changes/archive/2026-10-07-stage-multiple-dxf-source-exclusions](../openspec/changes/archive/2026-10-07-stage-multiple-dxf-source-exclusions)
- 完成內容：將既有來源排除入口從「立即建立單筆plan」改為「逐筆加入或取消pending exclusion draft」；即使只有一筆也必須先標記，再由「重新辨識並套用」處理，且不保留或新增立即排除入口。標記操作本身不得呼叫full recognition。；Pending draft以canonical source identity正規化及去重，並綁定建立時的Review revision與source fingerprint；每筆加入時仍執行來源存在性、角色、normalized handles及shared-handle安全檢查。；DXF Review新增「重新辨識並套用」入口；無pending時disabled，有pending時顯示數量，並針對整組candidate exclusions只呼叫一次既有canonical staging路徑。
- Capabilities：`dxf-source-exclusion-workflow`
- 驗證：All artifacts complete; 35/35 tasks complete; strict change validation passed
- Specs：Synced dxf-source-exclusion-workflow main spec; strict main-spec validation passed (37/37)
<!-- codex-archive-log:entry-end key="2026-10-07-stage-multiple-dxf-source-exclusions" -->

<!-- codex-archive-log:entry-start key="2026-10-07-stabilize-corner-brace-repair-reference-identity" -->
### 2026-10-07｜`stabilize-corner-brace-repair-reference-identity`

- Archive：[openspec/changes/archive/2026-10-07-stabilize-corner-brace-repair-reference-identity](../openspec/changes/archive/2026-10-07-stabilize-corner-brace-repair-reference-identity)
- 完成內容：CornerBrace repair reference以stable source identity／subject key作為主要對齊依據；依順序產生的member ID不再是exact match的必要條件。；Stable match必須唯一；零筆或多筆match不得依幾何距離、display ID或first match自行挑選。；Match成功後仍依目前result重驗reference geometry、唯一CornerBrace-to-Waler／Strut connection、primary／secondary eligibility、confirmation、provenance及既有candidate validation。
- Capabilities：`dxf-corner-brace-repair-tool`
- 驗證：All 4 artifacts complete; 27/27 tasks complete; 1722 tests passed, 1 skipped; strict change validation passed
- Specs：Synced dxf-corner-brace-repair-tool MODIFIED requirement; 19/19 scenarios matched; main specs validation 37 passed, 0 failed
<!-- codex-archive-log:entry-end key="2026-10-07-stabilize-corner-brace-repair-reference-identity" -->

<!-- codex-archive-log:entry-start key="2026-10-07-add-software-information-dialog" -->
### 2026-10-07｜`add-software-information-dialog`

- Archive：[openspec/changes/archive/2026-10-07-add-software-information-dialog](../openspec/changes/archive/2026-10-07-add-software-information-dialog)
- 完成內容：在主視窗增加「說明」選單，並提供「軟體資訊」命令。；新增獨立、可重複開啟的軟體資訊視窗，集中顯示產品名稱、版本、作者與開發歷程。；建立不依賴 Tkinter 的產品資訊模型／provider，讓 UI 與測試共用同一份顯示資料。
- Capabilities：`release-package-assets`、`software-information-presentation`
- 驗證：all artifacts done; 18/18 tasks complete; implementation verification passed
- Specs：synced: release-package-assets modified; software-information-presentation created; main specs validation 37 passed
<!-- codex-archive-log:entry-end key="2026-10-07-add-software-information-dialog" -->

<!-- codex-archive-log:entry-start key="2026-10-06-add-waler-tail-adjustment-block" -->
### 2026-10-06｜`add-waler-tail-adjustment-block`

- Archive：[openspec/changes/archive/2026-10-06-add-waler-tail-adjustment-block](../openspec/changes/archive/2026-10-06-add-waler-tail-adjustment-block)
- 完成內容：將 `100／150／200／300 mm` 定義為 Waler 可用的單一尾端調整塊尺寸，`0` 代表不配置。；將 Waler 完成長度契約改為 `steel_length + tail_adjustment + gap = required_length`，Gap 合法閉區間為 `0～150 mm`。；定義 deterministic 選擇順序：短差在 `0～150 mm` 時 `tail_adjustment = 0`、Gap 等於短差；短差大於 `150 mm` 時，選擇能使 `0 <= Gap <= 150 mm` 的最小調整塊。
- Capabilities：`waler-plan-evaluation`
- 驗證：All artifacts complete; 25/25 tasks complete; strict change validation passed.
- Specs：Synced waler-plan-evaluation to main specs; openspec validate --specs passed (36/36).
<!-- codex-archive-log:entry-end key="2026-10-06-add-waler-tail-adjustment-block" -->

<!-- codex-archive-log:entry-start key="2026-10-06-optimize-dxf-source-exclusion-workflow" -->
### 2026-10-06｜`optimize-dxf-source-exclusion-workflow`

- Archive：[openspec/changes/archive/2026-10-06-optimize-dxf-source-exclusion-workflow](../openspec/changes/archive/2026-10-06-optimize-dxf-source-exclusion-workflow)
- 完成內容：維持現有單一 `ReviewItem` 來源排除入口與確認流程，不新增多選或 batch state。；CornerBrace replay 採方案 D：只加速單次 `plan_corner_brace_repair()`。候選 validation 使用相同工程規則，只計算暫時角撐自身的 connection，並以相同 duplicate predicate逐一比較既有角撐；同次呼叫另預建 Waler／Strut lookup、template、relationship frame與方向／anchor索引。；所有方案 D 暫存資料在單次 plan 結束後丟棄，不跨 repair 共用，不建立 dependency footprint或 repair input fingerprint，也不沿用舊 repair outcome。
- Capabilities：`dxf-source-exclusion-workflow`
- 驗證：36/36 tasks complete; OpenSpec strict validation passed; 602 focused tests passed; full suite 1672 tests passed with 1 skipped
- Specs：Synced dxf-source-exclusion-workflow main spec with 6 requirements and 23 scenarios; openspec validate --specs passed 36/36
<!-- codex-archive-log:entry-end key="2026-10-06-optimize-dxf-source-exclusion-workflow" -->

<!-- codex-archive-log:entry-start key="2026-10-06-expand-global-waler-candidate-pool" -->
### 2026-10-06｜`expand-global-waler-candidate-pool`

- Archive：[openspec/changes/archive/2026-10-06-expand-global-waler-candidate-pool](../openspec/changes/archive/2026-10-06-expand-global-waler-candidate-pool)
- 完成內容：為 `OptimizeWaler` 定義明確的 Single／Global candidate retention profile，預設仍是 Single Top 5。；Global profile 收集每個實際執行 stage 最終 population 中所有合法且完整 solution signature 不重複的候選。；跨已執行 stages 合併候選、依既有 deterministic local ordering 排定可能大於 5 的 rank。
- Capabilities：`global-waler-candidate-pool`、`waler-plan-evaluation`
- 驗證：24/24 tasks complete, artifacts complete, strict validation passed
- Specs：synced and verified, openspec validate --specs 35 passed and 0 failed
<!-- codex-archive-log:entry-end key="2026-10-06-expand-global-waler-candidate-pool" -->

<!-- codex-archive-log:entry-start key="2026-10-06-separate-waler-positioning-from-formal-adoption" -->
### 2026-10-06｜`separate-waler-positioning-from-formal-adoption`

- Archive：[openspec/changes/archive/2026-10-06-separate-waler-positioning-from-formal-adoption](../openspec/changes/archive/2026-10-06-separate-waler-positioning-from-formal-adoption)
- 完成內容：候選點區與Preview不新增正式化按鈕；兩處只保留一般幾何選點操作。；在 DXF Review「修改工具」新增「圍令正式化」，顯示／啟用方式比照「中間柱關聯修補」：只依目前選取的唯一 repair-eligible Waler決定入口，不在顯示階段建立plan。；專用視窗提供互斥的「線的來源」單選：預設「點位清單」，並顯示合法起終點、預選目前`selected_start_point_id`／`selected_end_point_id`；只有目標member存在最新CAD pair時才enable「已讀取的CAD線」。
- Capabilities：`dxf-waler-engineering-line-repair`
- 驗證：All artifacts complete; 22/22 tasks complete; strict validation passed
- Specs：Synced to main specs and openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-10-06-separate-waler-positioning-from-formal-adoption" -->

<!-- codex-archive-log:entry-start key="2026-10-06-resolve-provisional-waler-manually" -->
### 2026-10-06｜`resolve-provisional-waler-manually`

- Archive：[openspec/changes/archive/2026-10-06-resolve-provisional-waler-manually](../openspec/changes/archive/2026-10-06-resolve-provisional-waler-manually)
- 完成內容：為具有唯一 source identity 的 provisional Waler 提供明確的「採用為正式圍令」修補操作。；允許使用既有候選點配對或 CAD 指定工程線作為人工正式線來源，並使用一致的驗證與原子提交語意。；將已採用人工線設為該 Waler 的正式工程線兼接觸線，記錄人工裁決 provenance，並重建所有依賴正式 Waler geometry 的衍生結果。
- Capabilities：`dxf-waler-contact-face-recognition`、`dxf-waler-engineering-line-repair`、`paused-dxf-review-source-relink`
- 驗證：All artifacts complete; 32/32 tasks complete; full DXF suite 874 passed, 1 skipped; strict change validation passed.
- Specs：Synced: dxf-waler-contact-face-recognition modified; dxf-waler-engineering-line-repair created; paused-dxf-review-source-relink updated; openspec validate --specs passed (34/34).
<!-- codex-archive-log:entry-end key="2026-10-06-resolve-provisional-waler-manually" -->

<!-- codex-archive-log:entry-start key="2026-10-06-clarify-dxf-review-diagnostics" -->
### 2026-10-06｜`clarify-dxf-review-diagnostics`

- Archive：[openspec/changes/archive/2026-10-06-clarify-dxf-review-diagnostics](../openspec/changes/archive/2026-10-06-clarify-dxf-review-diagnostics)
- 完成內容：為 DXF Review 問題建立一致的使用者可見投影：中文類型、白話說明、可執行的處理建議。；主要問題清單與選取項目明細使用同一份投影，不再把原始 diagnostic code 當作主要類型文字。；將內部英文與程式狀態詞改成工程人員可直接理解的繁體中文；保留必要的正式構件 ID、來源 handle、量測值與阻擋狀態。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：All artifacts complete; 16/16 tasks complete; strict change validation and full DXF regression passed.
- Specs：Synced to main spec dxf-review-engineering-data-presentation; openspec validate --specs passed.
<!-- codex-archive-log:entry-end key="2026-10-06-clarify-dxf-review-diagnostics" -->

<!-- codex-archive-log:entry-start key="2026-10-05-calculate-waler-width-orthogonally" -->
### 2026-10-05｜`calculate-waler-width-orthogonally`

- Archive：[openspec/changes/archive/2026-10-05-calculate-waler-width-orthogonally](../openspec/changes/archive/2026-10-05-calculate-waler-width-orthogonally)
- 完成內容：將可靠 Waler envelope 的代表寬度定義為兩條已選外側 supporting lines 的正交間距。；讓縱向端點錯位、斜端長度及有限 segment overhang 不再改變同一外側 rail pair 的寬度。；新增 Y29 W18 source `69F` regression，固定約 `400.000 mm` 的寬度，以及在目前材料規格中改為匹配 `H400x400`、不再匹配 `H414x405` 的結果。
- Capabilities：`dxf-waler-contact-face-recognition`
- 驗證：All artifacts complete; all 11 tasks complete; strict change validation passed.
- Specs：Synced dxf-waler-contact-face-recognition main spec; openspec validate --specs passed.
<!-- codex-archive-log:entry-end key="2026-10-05-calculate-waler-width-orthogonally" -->

<!-- codex-archive-log:entry-start key="2026-10-05-rigidly-translate-braces-on-waler-adjustment" -->
### 2026-10-05｜`rigidly-translate-braces-on-waler-adjustment`

- Archive：[openspec/changes/archive/2026-10-05-rigidly-translate-braces-on-waler-adjustment](../openspec/changes/archive/2026-10-05-rigidly-translate-braces-on-waler-adjustment)
- 完成內容：對每支受影響的一般 Brace，使用兩端最終 Waler 有限線段聯立求解共同平移，而非只更新被編輯端。；將 Brace baseline 方向與長度列為 Engineering Hard Constraint；調整後兩端差向量必須與 baseline 幾何等價。；即使只編輯一端 Waler，也同步更新 Brace 另一端接點及兩端 Waler station。
- Capabilities：`dxf-waler-contact-adjustment`
- 驗證：17/17 tasks complete; OpenSpec strict validation and full test suite passed (1,572 tests, 1 skipped).
- Specs：Synced dxf-waler-contact-adjustment main spec; openspec validate --specs passed.
<!-- codex-archive-log:entry-end key="2026-10-05-rigidly-translate-braces-on-waler-adjustment" -->

<!-- codex-archive-log:entry-start key="2026-10-05-separate-release-and-regression-assets" -->
### 2026-10-05｜`separate-release-and-regression-assets`

- Archive：[openspec/changes/archive/2026-10-05-separate-release-and-regression-assets](../openspec/changes/archive/2026-10-05-separate-release-and-regression-assets)
- 完成內容：從 `SupportSolver.spec` 移除 `project_cases/`、`test_cases/` 及其他 regression-only 資產的發行複製。；將下列三份 DXF 定義為正式使用者素材，統一輸出至成品 `sample_dxf/`：；以明確 allowlist 與 package contract test 保證三份素材完整存在，且不會因來源目錄新增檔案而自動擴大發行內容。
- Capabilities：`release-package-assets`
- 驗證：18/18 tasks complete; OpenSpec strict validation passed
- Specs：Synced release-package-assets main spec (4 requirements, 9 scenarios)
<!-- codex-archive-log:entry-end key="2026-10-05-separate-release-and-regression-assets" -->

<!-- codex-archive-log:entry-start key="2026-10-04-reconcile-post-audit-documentation" -->
### 2026-10-04｜`reconcile-post-audit-documentation`

- Archive：[openspec/changes/archive/2026-10-04-reconcile-post-audit-documentation](../openspec/changes/archive/2026-10-04-reconcile-post-audit-documentation)
- 完成內容：新增 `dxf-corner-brace-repair-tool` MODIFIED delta，限縮 template requirement、provenance 與 replay 全稱文字，明確分開兩種 mode；只修正規格文字，runtime 行為不變。；更新 `docs/WORKFLOW.md`，同時描述 reference-template 與 body-relationship repair。；修正 README Qty 摘要，明確指出 Support Qty／purchase 尚未進入 score。
- Capabilities：`dxf-corner-brace-repair-tool`
- 驗證：9/9 tasks complete; change strict validation passed
- Specs：Synced dxf-corner-brace-repair-tool; openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-10-04-reconcile-post-audit-documentation" -->

<!-- codex-archive-log:entry-start key="2026-10-04-retire-unused-dxf-legacy-functions" -->
### 2026-10-04｜`retire-unused-dxf-legacy-functions`

- Archive：[openspec/changes/archive/2026-10-04-retire-unused-dxf-legacy-functions](../openspec/changes/archive/2026-10-04-retire-unused-dxf-legacy-functions)
- 完成內容：Audit `_legacy_corner_brace_candidates_from_group`、`_associate_components_to_struts_legacy`、`_select_waler_inner_lines`。；驗證 repository executable code、package exports、dynamic attribute lookup、PyInstaller entry、維護腳本與 tests 均無 consumer。；三者全部通過 gate 後，只移除這三個 private function definitions，並修正 live docstring 的 dangling name reference。
- Capabilities：無 spec-level capability
- 驗證：All artifacts complete; all 15/15 tasks complete; strict validation passed.
- Specs：No delta specs (skip_specs: true).
<!-- codex-archive-log:entry-end key="2026-10-04-retire-unused-dxf-legacy-functions" -->

<!-- codex-archive-log:entry-start key="2026-10-04-cancel-stale-solves-on-cad-update" -->
### 2026-10-04｜`cancel-stale-solves-on-cad-update`

- Archive：[openspec/changes/archive/2026-10-04-cancel-stale-solves-on-cad-update](../openspec/changes/archive/2026-10-04-cancel-stale-solves-on-cad-update)
- 完成內容：新增三種 Solver 共用的 runtime snapshot handle、operation identity、thread-safe cancellation token、stale adoption gate 與 cancelled outcome；handle 從 snapshot 建立起即受 registry 管理，而不是等 worker start 才登記。；在 Support、Single Waler 與 Global Waler 的既有安全搜尋邊界加入 cancellation checkpoint；未取消路徑必須維持相同結果與排序。；讓有效且非 no-op 的 CAD add／update 在 Project mutation 前 invalidate 所有已登記且未關閉的 Solver snapshot handle，並取消其中的 running worker，但不等待 worker 才套用更新。
- Capabilities：`global-waler-result-adoption`、`solver-cad-update-cancellation`
- 驗證：Artifacts complete (4/4); tasks complete (21/21); strict change validation passed
- Specs：Synced to main specs: global-waler-result-adoption modified; solver-cad-update-cancellation created; main-spec validation passed
<!-- codex-archive-log:entry-end key="2026-10-04-cancel-stale-solves-on-cad-update" -->

<!-- codex-archive-log:entry-start key="2026-10-04-mark-invalid-results-in-exports" -->
### 2026-10-04｜`mark-invalid-results-in-exports`

- Archive：[openspec/changes/archive/2026-10-04-mark-invalid-results-in-exports](../openspec/changes/archive/2026-10-04-mark-invalid-results-in-exports)
- 完成內容：建立共用成果匯出 projection，正規化每個 member plan 的 `valid` 與 ordered reasons。；Excel 材料明細加入「是否合法」與「不合法原因」欄位；合法方案原因保持空白。；DXF 新增專用 invalid-result warning layer，以紅色文字在對應構件附近標示構件編號與原因。
- Capabilities：`dxf-result-export`、`excel-result-export`
- 驗證：All artifacts complete; 10/10 tasks complete; change strict validation passed.
- Specs：Synced to main specs; openspec validate --specs --strict passed (30 specs).
<!-- codex-archive-log:entry-end key="2026-10-04-mark-invalid-results-in-exports" -->

<!-- codex-archive-log:entry-start key="2026-10-04-align-solver-validation-contracts" -->
### 2026-10-04｜`align-solver-validation-contracts`

- Archive：[openspec/changes/archive/2026-10-04-align-solver-validation-contracts](../openspec/changes/archive/2026-10-04-align-solver-validation-contracts)
- 完成內容：修改 Waler material context，保留未提供與明確空可購買集合的語意差異。；明確空集合使有 Steel segment 的 Waler plan 產生 non-purchasable issues，且不進行 allocation／score。；明確空集合進入自動求解時仍以既有 invalid-candidate penalty 作為 fitness；Single／Global 無合法方案時回傳既有失敗結果與 diagnostics，不以 exception 表示正常的不可行結果。
- Capabilities：`support-shim-joint-validation`、`waler-plan-evaluation`
- 驗證：11/11 tasks complete; strict change validation, main-spec validation, verification review, targeted tests, and 1500-test full suite passed.
- Specs：Synced support-shim-joint-validation and waler-plan-evaluation delta specs; openspec validate --specs passed (29/29).
<!-- codex-archive-log:entry-end key="2026-10-04-align-solver-validation-contracts" -->

<!-- codex-archive-log:entry-start key="2026-10-04-harden-project-state-transactions" -->
### 2026-10-04｜`harden-project-state-transactions`

- Archive：[openspec/changes/archive/2026-10-04-harden-project-state-transactions](../openspec/changes/archive/2026-10-04-harden-project-state-transactions)
- 完成內容：定義 Project load、Support／Single result adoption、CAD input mutation 與 Material Spec mutation 的一致 transaction outcome，並禁止 commit 呼叫 setter、trace、callback、filesystem 或 collection mutation。；將結果失效、metadata、cache replacement 與 dirty finalization 納入 staged state；projection 失敗後鎖住修改，新增完整重新投影入口。；CAD mutation 已 commit 但 ACK 失敗時停止監聽並阻止 save，直到 pending event 被明確處理；相同 event ID 不得重複套用。
- Capabilities：`project-state-transaction-consistency`
- 驗證：All 4 artifacts complete; all 14 tasks complete; full suite 1488 passed, 1 skipped; strict change validation passed.
- Specs：Synced project-state-transaction-consistency to main specs; openspec validate --specs passed (29 specs).
<!-- codex-archive-log:entry-end key="2026-10-04-harden-project-state-transactions" -->

<!-- codex-archive-log:entry-start key="2026-10-01-reconcile-repository-documentation" -->
### 2026-10-01｜`reconcile-repository-documentation`

- Archive：[openspec/changes/archive/2026-10-01-reconcile-repository-documentation](../openspec/changes/archive/2026-10-01-reconcile-repository-documentation)
- 完成內容：將 README 的定位從「程式碼完整鏡像」收斂為 repository 入口、系統概覽、操作／開發導覽與真相來源索引。；修正已確認的過時內容：測試案例 UI、移除的方法、legacy schema 升級、Waler 評分重複、舊測試失敗、過時 UI 結構及可由程式自動取得而不應手寫維護的數量。；對齊這次已完成的 Support Shim、暫時庫存政策、schema compatibility、manual Project result-only DXF、Material Spec editing ownership、legacy normalization 移除及 Waler evaluator 共用狀態。
- Capabilities：無 spec-level capability
- 驗證：Artifacts complete: proposal/design/tasks done, specs skipped; tasks 18/18 complete; openspec validate --all --strict passed 29/29.
- Specs：No delta specs; skip_specs true; main specs unchanged.
<!-- codex-archive-log:entry-end key="2026-10-01-reconcile-repository-documentation" -->

<!-- codex-archive-log:entry-start key="2026-10-01-recognize-skew-cut-brace-outlines" -->
### 2026-10-01｜`recognize-skew-cut-brace-outlines`

- Archive：[openspec/changes/archive/2026-10-01-recognize-skew-cut-brace-outlines](../openspec/changes/archive/2026-10-01-recognize-skew-cut-brace-outlines)
- 完成內容：修改一般及 component-like Brace closed-outline eligibility：完整、無分支且只有一個可靠 body interpretation 的封閉外框，可由 topology 證明完整 extent，不要求兩條 rail 各自達到共用 `0.8` coverage。；定義斜切 terminal cuts 的資格：必須各自有限連接兩側 outer rails，並與唯一 body midline 形成合法有限交點。；將 closed skew-cut outline 的 source-supported axis 端點定義為 body midline 與兩個 terminal cuts 的交點；不得以 bounding projection extrema 或為碰觸 Waler 而任意外插。
- Capabilities：`bim-block-brace-recognition`
- 驗證：All artifacts complete; all 18 tasks complete; 232 related unittest cases passed
- Specs：Synced 3 added requirements to bim-block-brace-recognition; openspec validate --specs passed (28 specs); strict change validation passed
<!-- codex-archive-log:entry-end key="2026-10-01-recognize-skew-cut-brace-outlines" -->

<!-- codex-archive-log:entry-start key="2026-10-01-unify-waler-plan-evaluation" -->
### 2026-10-01｜`unify-waler-plan-evaluation`

- Archive：[openspec/changes/archive/2026-10-01-unify-waler-plan-evaluation](../openspec/changes/archive/2026-10-01-unify-waler-plan-evaluation)
- 完成內容：新增可由自動 Solver 與人工編輯共同呼叫的 Waler plan evaluation 契約。；將 segment legality、joint clearance、purchasable length、exact-length allocation、材料比例與 local score 收斂到同一評估結果。；為評估問題定義穩定、具名的 issue code，並讓分類／去重依 code 與結構化內容進行。
- Capabilities：`waler-plan-evaluation`
- 驗證：All 23 artifacts/tasks complete; openspec verify-change checks passed; 247 related tests passed; strict validation passed
- Specs：Synced new waler-plan-evaluation main spec; openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-10-01-unify-waler-plan-evaluation" -->

<!-- codex-archive-log:entry-start key="2026-10-01-remove-legacy-strut-position-normalization" -->
### 2026-10-01｜`remove-legacy-strut-position-normalization`

- Archive：[openspec/changes/archive/2026-10-01-remove-legacy-strut-position-normalization](../openspec/changes/archive/2026-10-01-remove-legacy-strut-position-normalization)
- 完成內容：新增 Project input row 的通用現行欄位驗證，依 table contract 回報缺少及不支援欄位，不針對特定 legacy key 寫特例。；**BREAKING**：移除 `Beam1`／`Beam2`、`Column1`／`Column2` 等 legacy Strut position 的 Application normalization、Brace row legacy `Type` cleanup 與 Main lazy migration；不符合現行 row schema 的 persisted Project 不再可藉由載入或顯示流程轉換，runtime row builders也不再包含legacy-specific cleanup。；移除 `tools/upgrade_project_schema.py` 及其 legacy upgrade tests／文件入口；試行期不掃描或轉換既有 Project 檔，舊檔由使用者自行刪除。
- Capabilities：`project-input-row-schema`、`project-schema-compatibility`
- 驗證：19/19 tasks complete; strict validation passed; full test suite 1468 passed with 1 skipped
- Specs：Synced project-input-row-schema and project-schema-compatibility; openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-10-01-remove-legacy-strut-position-normalization" -->

<!-- codex-archive-log:entry-start key="2026-10-01-align-support-shim-joint-validation" -->
### 2026-10-01｜`align-support-shim-joint-validation`

- Archive：[openspec/changes/archive/2026-10-01-align-support-shim-joint-validation](../openspec/changes/archive/2026-10-01-align-support-shim-joint-validation)
- 完成內容：將零塊或一塊非零 Shim 定義為唯一合法數量；`shim = 0` 表示沒有 Shim piece。；將 Steel／Steel、RC／Steel、Steel／RC、RC／RC 的 Shim placement 規則集中在共用 validator。；將缺失、空白或無法辨識的 Waler 類型一律視為 Steel。
- Capabilities：`support-shim-joint-validation`
- 驗證：All 18/18 tasks complete; strict change validation passed; implementation verification passed (9 requirements, 32 scenarios).
- Specs：Synced new capability support-shim-joint-validation to main specs; openspec validate --specs passed (26 specs).
<!-- codex-archive-log:entry-end key="2026-10-01-align-support-shim-joint-validation" -->

<!-- codex-archive-log:entry-start key="2026-10-01-export-result-only-dxf-for-manual-projects" -->
### 2026-10-01｜`export-result-only-dxf-for-manual-projects`

- Archive：[openspec/changes/archive/2026-10-01-export-result-only-dxf-for-manual-projects](../openspec/changes/archive/2026-10-01-export-result-only-dxf-for-manual-projects)
- 完成內容：在 DXF 匯出前只依 `dxf_import_state` 是否存在判定模式：欄位不存在或 `None` 為 `result-only`；存在（含 `{}`）則必須以 source-backed 規則解析，資訊不完整即失敗。`dxf_workflow_status` 不參與模式判定。；手動 Project 走 result-only 模式時，將 Project 座標直接視為 WCS，採 identity transform。；Result-only DXF 只建立實際有結果的 Solver 成果圖層與必要結果符號，不輸出背景 DXF 或 `SD_PROJECT_*` geometry 圖層。
- Capabilities：`dxf-result-export`
- 驗證：16/16 tasks complete; strict validation passed; focused and full test suites passed
- Specs：synced: created openspec/specs/dxf-result-export/spec.md; openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-10-01-export-result-only-dxf-for-manual-projects" -->

<!-- codex-archive-log:entry-start key="2026-10-01-move-material-spec-editing-to-application" -->
### 2026-10-01｜`move-material-spec-editing-to-application`

- Archive：[openspec/changes/archive/2026-10-01-move-material-spec-editing-to-application](../openspec/changes/archive/2026-10-01-move-material-spec-editing-to-application)
- 完成內容：新增 Application material-spec editing use case，涵蓋 rename、Usage 修改限制、引用查找、刪除保護、跨表同步及 input-change effect planning。；定義明確 request、成功 staged result 與結構化失敗結果；失敗不得改動傳入的 live Project state。；將 Main 縮減為收集 UI 輸入／確認、呼叫 use case、顯示既有錯誤及採用 staged result。
- Capabilities：無 spec-level capability
- 驗證：All artifacts complete; all 18 tasks complete; strict validation passed
- Specs：No delta specs
<!-- codex-archive-log:entry-end key="2026-10-01-move-material-spec-editing-to-application" -->

<!-- codex-archive-log:entry-start key="2026-10-01-define-project-schema-compatibility-policy" -->
### 2026-10-01｜`define-project-schema-compatibility-policy`

- Archive：[openspec/changes/archive/2026-10-01-define-project-schema-compatibility-policy](../openspec/changes/archive/2026-10-01-define-project-schema-compatibility-policy)
- 完成內容：定義 Project 載入的版本分類與結構驗證順序。；`schema_version` 存在時只接受排除 bool、且大於等於 `1` 的真正整數；字串、浮點數、`null`、布林值、`0` 與負數均以格式錯誤拒絕。；允許版本號缺少或低於 3、但資料結構完整符合現行 schema 3 的檔案開啟。
- Capabilities：`project-schema-compatibility`
- 驗證：10/10 tasks complete; openspec validate --strict passed; focused project regression 109 tests passed; presentation boundary 32 tests passed
- Specs：project-schema-compatibility synced to openspec/specs/project-schema-compatibility/spec.md
<!-- codex-archive-log:entry-end key="2026-10-01-define-project-schema-compatibility-policy" -->

<!-- codex-archive-log:entry-start key="2026-09-30-decouple-waler-side-evidence-from-terminal-identity" -->
### 2026-09-30｜`decouple-waler-side-evidence-from-terminal-identity`

- Archive：[openspec/changes/archive/2026-09-30-decouple-waler-side-evidence-from-terminal-identity](../openspec/changes/archive/2026-09-30-decouple-waler-side-evidence-from-terminal-identity)
- 完成內容：把 terminal candidate 的幾何來向保存為只供 Waler contact-face finalization 使用的 side-only evidence；不要求該 terminal 已唯一選定 Waler identity。；對每支候選 Waler 分別判定 member 本體位於 provisional axis 的哪一側；只有合法、非退化且對該 Waler 可追溯的候選才可參與。；採用 unique-first evidence precedence：可靠 unique evidence 是接觸側的 authoritative set；competing side-only evidence 只在沒有可靠 unique evidence 時參與選側，與 authoritative set 相反時只產生不阻擋的可追溯 warning。
- Capabilities：`brace-axis-waler-extension`、`dxf-waler-contact-face-recognition`、`dxf-waler-overlap-diagnostics`
- 驗證：All four artifacts complete; all 22 tasks complete; openspec validate --specs and openspec validate decouple-waler-side-evidence-from-terminal-identity --strict passed; focused and full DXF, review/layout/settings, and architecture boundary tests passed.
- Specs：Synced brace-axis-waler-extension, dxf-waler-contact-face-recognition, and dxf-waler-overlap-diagnostics main specs before archive.
<!-- codex-archive-log:entry-end key="2026-09-30-decouple-waler-side-evidence-from-terminal-identity" -->

<!-- codex-archive-log:entry-start key="2026-09-30-focus-column-association-repair-on-selection" -->
### 2026-09-30｜`focus-column-association-repair-on-selection`

- Archive：[openspec/changes/archive/2026-09-30-focus-column-association-repair-on-selection](../openspec/changes/archive/2026-09-30-focus-column-association-repair-on-selection)
- 完成內容：「中間柱關聯修補」只在目前唯一選取的 Review 構件角色為 `column` 時可見且可啟動。；開啟工具時只向 Workflow 規劃目前選取的 Column ID；不再掃描所有柱形成 subject list。；修補視窗移除待修／已修中間柱清單，直接呈現該柱狀態、候選支撐、距離、station 與 Preview overlay。
- Capabilities：`dxf-column-association-repair`
- 驗證：13/13 tasks complete; focused and expanded test suites passed; py_compile passed; strict validation passed
- Specs：dxf-column-association-repair delta synced to main spec; openspec validate --specs passed; archived with --yes
<!-- codex-archive-log:entry-end key="2026-09-30-focus-column-association-repair-on-selection" -->

<!-- codex-archive-log:entry-start key="2026-09-30-align-review-problem-identifiers" -->
### 2026-09-30｜`align-review-problem-identifiers`

- Archive：[openspec/changes/archive/2026-09-30-align-review-problem-identifiers](../openspec/changes/archive/2026-09-30-align-review-problem-identifiers)
- 完成內容：問題說明引用已形成正式 Review member 的結構化來源時，改用 `正式 ID（來源 handle）`。；替換候選只來自該則 `ValidationMessage.source_handles` 或該訊息明確保存的 structured competing identities；文字中未被結構化列出的 handle 不替換。；緊接 `mm`、`°`、`%` 的 token，以及小數或座標的一部分不替換，避免全數字 handle 與工程數值碰撞。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：10/10 tasks complete; strict validation passed; focused and workflow regression tests passed
- Specs：Synced to main spec and openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-09-30-align-review-problem-identifiers" -->

<!-- codex-archive-log:entry-start key="2026-09-30-enforce-unique-brace-waler-terminals" -->
### 2026-09-30｜`enforce-unique-brace-waler-terminals`

- Archive：[openspec/changes/archive/2026-09-30-enforce-unique-brace-waler-terminals](../openspec/changes/archive/2026-09-30-enforce-unique-brace-waler-terminals)
- 完成內容：將 Brace 自動辨識的正式成立條件明確化為：start 與 end 各自恰好一個可識別有限 Waler，且兩端 Waler 不同。；補齊正式成立的其餘必要條件：兩端 Waler contact faces 均已正式完成、Brace 軸線與各 selected face 均有合法有限交點，且提交後 Brace 長度合法；任一條件失敗皆使整支 Brace unresolved 並 blocking。；direct 與 extension 共用同一 terminal uniqueness gate；不能因 direct 候選多解而改走 extension，也不能用 Candidate Point 或來源端點規避歧義。
- Capabilities：`brace-axis-waler-extension`
- 驗證：All artifacts complete; all 18 tasks complete; openspec strict validation passed.
- Specs：brace-axis-waler-extension synced to main specs; openspec validate --specs passed.
<!-- codex-archive-log:entry-end key="2026-09-30-enforce-unique-brace-waler-terminals" -->

<!-- codex-archive-log:entry-start key="2026-09-30-select-error-components-from-preview" -->
### 2026-09-30｜`select-error-components-from-preview`

- Archive：[openspec/changes/archive/2026-09-30-select-error-components-from-preview](../openspec/changes/archive/2026-09-30-select-error-components-from-preview)
- 完成內容：為 Preview 中可見的 error／critical 未解析來源建立 source-handle hit-test 索引。；Hit index 記錄建立時的 viewport transform 與 render generation，並在 viewport、來源可見性、ReviewItems 或 active result 改變時失效；點擊不得使用 stale index。；唯一命中時，使用既有 unresolved ReviewItem 選取流程同步構件清單、問題明細與來源聚焦。
- Capabilities：`dxf-review-preview-error-selection`
- 驗證：All artifacts complete; 12/12 tasks complete; strict change validation and main-spec validation passed.
- Specs：Synced to main specs: dxf-review-preview-error-selection (new main spec created; 3 requirements, 16 scenarios).
<!-- codex-archive-log:entry-end key="2026-09-30-select-error-components-from-preview" -->

<!-- codex-archive-log:entry-start key="2026-09-30-detect-waler-overlap-errors" -->
### 2026-09-30｜`detect-waler-overlap-errors`

- Archive：[openspec/changes/archive/2026-09-30-detect-waler-overlap-errors](../openspec/changes/archive/2026-09-30-detect-waler-overlap-errors)
- 完成內容：新增跨不同 Waler source identities 的重大共線有限重疊診斷；只使用兩支可靠 source-supported provisional axes 的有限長度，並以「正有限投影重疊長度 ÷ 較短 provisional axis 長度」計算，`>= 50%` 才成立。；對每組符合條件的 Waler 建立可定位 warning；只有既有 terminal topology 或 contact-resolution outcome 直接證明該 pair 的完整 identities 同時競爭同一 terminal／finalization，才建立 blocking Review problem。Generic unresolved 或其他 pair 的競爭不得誤升級。；延伸 Waler contact-face contract：重疊造成 terminal identity 或接觸面不唯一時，provisional axis 只能作為診斷事實，不得成為正式 Waler engineering line、Project 或 Solver truth。
- Capabilities：`dxf-review-engineering-data-presentation`、`dxf-waler-contact-face-recognition`、`dxf-waler-overlap-diagnostics`
- 驗證：All artifacts complete; all 19 tasks complete; focused, regression, boundary and strict OpenSpec validation passed.
- Specs：Three delta specs synced to main specs; openspec validate --specs passed 22/22.
<!-- codex-archive-log:entry-end key="2026-09-30-detect-waler-overlap-errors" -->

<!-- codex-archive-log:entry-start key="2026-09-30-redesign-corner-brace-occlusion-recognition" -->
### 2026-09-30｜`redesign-corner-brace-occlusion-recognition`

- Archive：[openspec/changes/archive/2026-09-30-redesign-corner-brace-occlusion-recognition](../openspec/changes/archive/2026-09-30-redesign-corner-brace-occlusion-recognition)
- 完成內容：**BREAKING**：建立 `BodyGeometryEvidence` 與 `BodyRelationshipAssessment` 兩層契約；complete／occluded classification 只存在於 relationship assessment。；**BREAKING**：完整與遮擋候選都要求兩條 selected rails 各自 `coverage >= 50%`。；正式確認 CornerBrace Waler 端與 Strut 端 outward extension 各自 `<= 600 mm`；此限制與 coverage 必須同時通過。
- Capabilities：`dxf-corner-brace-centerline-extension`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-repair-tool`
- 驗證：All artifacts complete; all 40 tasks complete; full test suite 1313 passed with 1 skipped; OpenSpec strict validation passed
- Specs：3 delta specs synced; 11 requirements modified; main specs updated and validated by archive
<!-- codex-archive-log:entry-end key="2026-09-30-redesign-corner-brace-occlusion-recognition" -->

<!-- codex-archive-log:entry-start key="2026-09-29-accept-joist-brace-connection" -->
### 2026-09-29｜`accept-joist-brace-connection`

- Archive：[openspec/changes/archive/2026-09-29-accept-joist-brace-connection](../openspec/changes/archive/2026-09-29-accept-joist-brace-connection)
- 完成內容：新增共用的托梁連接 validation contract：`beam.crossings` 或 `beam.brace_contacts` 任一非空即滿足 runtime「已連接」。；將 `BEAM_NOT_ASSOCIATED` 的觸發條件改為上述兩個 collections 同時為空；訊息明確區分「未連接」與「沒有 Strut 禁止點」。；將 BIM recognition 已建立的 Brace contact 保留到 runtime Beam／DXF Review state，不在 importer projection 時遺失。
- Capabilities：`beam-member-connection-validation`、`bim-joist-recognition`
- 驗證：OpenSpec artifacts complete; all 16 tasks complete; openspec validate --strict and openspec validate --specs --strict passed; focused 174 tests and full 1305-test suite passed.
- Specs：Synced beam-member-connection-validation (new main spec) and modified bim-joist-recognition; openspec archive reported specsUpdated=true (added 4, modified 2).
<!-- codex-archive-log:entry-end key="2026-09-29-accept-joist-brace-connection" -->

<!-- codex-archive-log:entry-start key="2026-09-29-add-waler-connected-member-engineering-data" -->
### 2026-09-29｜`add-waler-connected-member-engineering-data`

- Archive：[openspec/changes/archive/2026-09-29-add-waler-connected-member-engineering-data](../openspec/changes/archive/2026-09-29-add-waler-connected-member-engineering-data)
- 完成內容：選取正式 Waler 時，在右側工程資料新增「直接連接支撐」、「直接連接斜撐」及「直接連接角撐」。；使用既有正式關聯反向彙整構件 ID，對重複關聯去重並提供 deterministic 顯示順序。；明定 selected Waler 與各類 formal connection 使用相同 Waler member identity domain 進行 exact equality；若未來 domain 不同，只能使用既有正式 mapping。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：Focused/regression tests passed; full unittest discovery was stopped during long-running real-DXF recognition without observed failure.
- Specs：Delta spec synced to openspec/specs/dxf-review-engineering-data-presentation/spec.md; openspec validate --specs and change strict validation passed.
<!-- codex-archive-log:entry-end key="2026-09-29-add-waler-connected-member-engineering-data" -->

<!-- codex-archive-log:entry-start key="2026-09-29-repair-ambiguous-column-support-associations" -->
### 2026-09-29｜`repair-ambiguous-column-support-associations`

- Archive：[openspec/changes/archive/2026-09-29-repair-ambiguous-column-support-associations](../openspec/changes/archive/2026-09-29-repair-ambiguous-column-support-associations)
- 完成內容：為有明確兩支候選的中間柱歧義警告提供專用修補清單、幾何預覽與人工採用操作。；保存選中的 Column-to-Strut 關係；重建時重新計算各支撐自己的 station 與衍生禁止點。；人工單選不疊加原自動最近關聯；有效採用後移除該柱未解決的距離歧義警告，可保留「已人工判定」資訊。
- Capabilities：`dxf-column-association-repair`
- 驗證：18/18 tasks complete; 366 related tests passed; openspec validate --specs passed 20/20; strict change validation passed
- Specs：Synced new main spec dxf-column-association-repair; main specs validation passed; archive delta now already synced
<!-- codex-archive-log:entry-end key="2026-09-29-repair-ambiguous-column-support-associations" -->

<!-- codex-archive-log:entry-start key="2026-09-29-surface-provisional-double-support-candidates" -->
### 2026-09-29｜`surface-provisional-double-support-candidates`

- Archive：[openspec/changes/archive/2026-09-29-surface-provisional-double-support-candidates](../openspec/changes/archive/2026-09-29-surface-provisional-double-support-candidates)
- 完成內容：只以可靠、source-supported 的 WCS Strut axes套用既有雙路幾何門檻建立 geometry-qualified pair，並另外計算其 Waler topology qualification。；為候選提供可觀察狀態與 reason codes，至少區分可確認、Waler 待處理，以及已明確不相容。；在雙路支撐設定介面顯示 geometry-qualified 暫定候選、警告原因與幾何量測，並禁止暫定候選被接受。
- Capabilities：`dxf-double-support-recognition`
- 驗證：27/27 tasks complete; focused affected tests pass; full suite has 2 unrelated source-exclusion identity failures and 1 skip
- Specs：Delta synced to openspec/specs/dxf-double-support-recognition/spec.md; openspec validate --specs --strict passed
<!-- codex-archive-log:entry-end key="2026-09-29-surface-provisional-double-support-candidates" -->

<!-- codex-archive-log:entry-start key="2026-09-29-strengthen-brace-body-recognition" -->
### 2026-09-29｜`strengthen-brace-body-recognition`

- Archive：[openspec/changes/archive/2026-09-29-strengthen-brace-body-recognition](../openspec/changes/archive/2026-09-29-strengthen-brace-body-recognition)
- 完成內容：新增 Brace 實體寬度 Engineering Hard Constraint：所有可由自動來源幾何量得 body width 的 Brace 候選，寬度 MUST 嚴格 `> 250.0 mm`；`= 250.0 mm` 與 `< 250.0 mm` 均拒絕。；明定 component-like body evidence：同一 Brace-role root `INSERT` 的 whole-source geometry 必須足以支持實體 body／外包絡、主要 longitudinal corridor 與可靠 terminal extent；局部 pair、detail、branch、內部線、孔洞邊或零散 fragments 不得單獨成立分類。；對 component-like Brace root `INSERT` 建立明確 center-authority 順序：完整且可驗證的外框、合格 whole-root outer-envelope、最後才是 local rail-pair fallback。各 tier 必須先列舉全部候選並逐一完成完整性、whole-source support、可靠 extent、寬度量測與 hard gate，才可成為「合法 authority tier」。
- Capabilities：`bim-block-brace-recognition`
- 驗證：17/17 tasks complete; full test suite 1230 passed, 1 skipped; package layout passed; strict OpenSpec validation passed
- Specs：Synced to openspec/specs/bim-block-brace-recognition/spec.md and openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-09-29-strengthen-brace-body-recognition" -->

<!-- codex-archive-log:entry-start key="2026-09-29-show-brace-width-in-dxf-engineering-data" -->
### 2026-09-29｜`show-brace-width-in-dxf-engineering-data`

- Archive：[openspec/changes/archive/2026-09-29-show-brace-width-in-dxf-engineering-data](../openspec/changes/archive/2026-09-29-show-brace-width-in-dxf-engineering-data)
- 完成內容：正式斜撐與角撐的右側工程資料新增「構件寬度（mm）」列。；可靠正值寬度固定顯示至小數第 3 位；未知、零值或非可靠值顯示「—」。；顯示列使用既有 DXF member 的 `source_width`，不加入新的工程資料欄位或 persistence contract。
- Capabilities：`dxf-review-engineering-data-presentation`
- 驗證：passed
- Specs：synced
<!-- codex-archive-log:entry-end key="2026-09-29-show-brace-width-in-dxf-engineering-data" -->

<!-- codex-archive-log:entry-start key="2026-09-29-recognize-occluded-corner-brace-rails" -->
### 2026-09-29｜`recognize-occluded-corner-brace-rails`

- Archive：[openspec/changes/archive/2026-09-29-recognize-occluded-corner-brace-rails](../openspec/changes/archive/2026-09-29-recognize-occluded-corner-brace-rails)
- 完成內容：將 CornerBrace rail pair 的正交間距定義為本體寬度，並將嚴格 `> 250.0 mm` 確立為正式材料／工程規則；實作完成後同步更新 `docs/DOMAIN.md`。；完整流程必須列舉全部雙 rail／雙端板 hypotheses，完成 hard gates、幾何等價合併及既有可分割性判斷；只要仍有一個或多個可正式建立的完整 CornerBrace，該 group 就不得進入遮蔽 fallback。；完整斜切／梯形 body 以雙 rail、雙端板、四個實際 terminal connections 與唯一 closed traversal 成立；它不因 rail 原始長度不同而進入遮蔽 fallback，且 `source_width` 仍使用 rail separation。
- Capabilities：`dxf-corner-brace-centerline-extension`、`dxf-corner-brace-occluded-rail-recognition`、`dxf-corner-brace-repair-tool`
- 驗證：All 4 planning artifacts complete; all 18/18 implementation tasks complete; strict change validation and full unittest regression passed (1203 tests, 1 skipped).
- Specs：Synced 5 added and 3 modified requirements to main specs; openspec validate --specs --strict passed.
<!-- codex-archive-log:entry-end key="2026-09-29-recognize-occluded-corner-brace-rails" -->

<!-- codex-archive-log:entry-start key="2026-09-29-redesign-corner-brace-repair-preview" -->
### 2026-09-29｜`redesign-corner-brace-repair-preview`

- Archive：[openspec/changes/archive/2026-09-29-redesign-corner-brace-repair-preview](../openspec/changes/archive/2026-09-29-redesign-corner-brace-repair-preview)
- 完成內容：重整角撐修補預覽的資訊層級，為單一候選提供直接的建議方案摘要。；保留多候選選取能力；選取候選後以相同摘要與明細區呈現。；在預覽圖層以灰色顯示所選角撐 exact source geometry 的全部來源線段，並區分建議軸線與定位錨點。
- Capabilities：`dxf-corner-brace-repair-tool`
- 驗證：All artifacts complete; tasks 12/12 complete; strict validation passed
- Specs：Synced dxf-corner-brace-repair-tool delta to main spec; specs validation passed
<!-- codex-archive-log:entry-end key="2026-09-29-redesign-corner-brace-repair-preview" -->

<!-- codex-archive-log:entry-start key="2026-09-28-recognize-joist-terminal-residuals" -->
### 2026-09-28｜`recognize-joist-terminal-residuals`

- Archive：[openspec/changes/archive/2026-09-28-recognize-joist-terminal-residuals](../openspec/changes/archive/2026-09-28-recognize-joist-terminal-residuals)
- 完成內容：為 BIM Joist 定義 Column-qualified terminal residual：必須屬於同一 root、位於已驗證 Column relation 的 terminal side、方向相容，並對齊既有 Joist envelope 的 longitudinal rail band。；新增具名 `700 mm` inclusive Column terminal window；距離從 formal Column center 沿既有 Joist longitudinal axis 朝 terminal outward direction，以 signed projection 量測到殘線最外來源投影。；允許合格殘線跨越中間柱實體寬度或 BIM 投影造成的 interior gap，更新 source-supported terminal extent；不得固定延長 700 mm 或以 Column context 憑空建立幾何。
- Capabilities：`bim-joist-recognition`
- 驗證：4/4 artifacts complete; 20/20 tasks complete; strict change validation and full DXF regression passed
- Specs：Synced to main specs; openspec validate --specs passed
<!-- codex-archive-log:entry-end key="2026-09-28-recognize-joist-terminal-residuals" -->

<!-- codex-archive-log:entry-start key="2026-09-28-localize-corner-brace-repair-ui" -->
### 2026-09-28｜`localize-corner-brace-repair-ui`

- Archive：[openspec/changes/archive/2026-09-28-localize-corner-brace-repair-ui](../openspec/changes/archive/2026-09-28-localize-corner-brace-repair-ui)
- 完成內容：將角撐修補視窗的說明、表格欄位、空白提示、候選明細與操作回饋改為繁體中文。；在既有 Presentation label boundary 集中可重複的角色與角撐修補移植方式術語，至少涵蓋 `corner_brace`、`same_side` 與 `mirrored`，並保留未知值的可診斷 fallback。；讓角撐修補介面使用共用術語來源；完整的視窗說明、操作引導與訊息框句子仍留在各自 UI boundary。
- Capabilities：`dxf-corner-brace-repair-tool`
- 驗證：All 4 planning artifacts complete; all 9 implementation tasks complete.
- Specs：Synced dxf-corner-brace-repair-tool main spec; openspec validate --specs passed.
<!-- codex-archive-log:entry-end key="2026-09-28-localize-corner-brace-repair-ui" -->

<!-- codex-archive-log:entry-start key="2026-09-28-reference-template-corner-brace-repair" -->
### 2026-09-28｜`reference-template-corner-brace-repair`

- Archive：[openspec/changes/archive/2026-09-28-reference-template-corner-brace-repair](../openspec/changes/archive/2026-09-28-reference-template-corner-brace-repair)
- 完成內容：將人工 CornerBrace repair 的 candidate generation 改為 reference-template transfer：先辨識目標有限 Waler／Strut 關係，再從相容的已成功角撐擷取相對於 Waler／Strut 交點的局部配置尺寸，移植或鏡射到目標關係。；定義 reference 相容性與優先順序：同一 Waler／Strut 的另一側優先，其次為相同 endpoint topology、相近 Waler／Strut 局部幾何的鄰近 Strut；空間距離只在通過相容性後排序，不得使 reference 合法。；將 exact target residual 的角色改為必要驗證證據：至少須能支持圍令端連接板位置或角撐軸方向，並驗證 transferred candidate 與殘線 corridor 一致；不得再要求殘線自行提供完整角撐長度或兩端交點。
- Capabilities：`dxf-corner-brace-centerline-extension`、`dxf-corner-brace-repair-tool`
- 驗證：All planning artifacts complete; all 28 of 28 tasks complete.
- Specs：Synced to main specs: 1 added, 9 modified, 1 removed requirement.
<!-- codex-archive-log:entry-end key="2026-09-28-reference-template-corner-brace-repair" -->

<!-- codex-archive-log:entry-start key="2026-09-28-add-archive-development-log" -->
### 2026-09-28｜`add-archive-development-log`

- Archive：[openspec/changes/archive/2026-09-28-add-archive-development-log](../openspec/changes/archive/2026-09-28-add-archive-development-log)
- 完成內容：新增 `docs/DEVELOPMENT_HISTORY.md`，以使用者提供、截止於 2026/09/28 早上的歷史時間線與 AI 協作統計作為不可自動回填的起始內容。；新增可從 archived OpenSpec change 產生固定格式紀錄的更新器，至少包含封存日期、change 名稱、archive 路徑、完成摘要、受影響 capability 與驗證狀態。；擴充 Codex 的 OpenSpec archive workflow：archive 成功後必須呼叫更新器，將新條目加在封存紀錄區塊最上方，並在完成回報中說明開發歷程是否已更新。
- Capabilities：`archive-development-history`
- 驗證：All 4 artifacts and 12/12 tasks complete; focused tests passed; OpenSpec strict validation passed
- Specs：Synced to main specs; archive-development-history strict validation passed
<!-- codex-archive-log:entry-end key="2026-09-28-add-archive-development-log" -->

<!-- codex-archive-log:end -->

## 人工補充紀錄

可在此處補充 GPT、Copilot、LINE、會議或其他來源的開發紀錄。Codex 的自動更新器
不會修改此區塊。

## 起始歷史紀錄（截至 2026/09/28 早上）

| 日期 | 紀錄 |
| --- | --- |
| **2026/05/19** | 副理提供相關檔案及廠商先前製作的支撐配置試作品影片。 |
| **2026/05/29** | 索取 CAD 圖面並開始確認工程規則；確認千斤頂彼此至少 **600 mm（心到心）**。 |
| **2026/06/11** | 已有新的支撐配置成果，約副理討論程式進度。 |
| **2026/07/14** | 開始思考將圍令材料配置與橫向支撐拼接兩個最佳化問題整合，逐漸形成「全域配置＋單支可行拼接」的分層架構。 |
| **2026/07/15　【Git｜v1.0.0】** | **`11ee6e7` — Initial commit**。第一次將專案正式放入 Git 版本控制。這可以視為 Git 上可追溯的起始版本；實際開發則早於此日期。 |
| **2026/07/20–23** | 持續與副理討論新版支撐程式，並交換最新檔案及 Y01 CAD 資料。 |
| **2026/07/21** | 以 W1、總長 95,500 mm 等實際資料測試圍令最佳化，整理庫存、接頭禁區與評分條件。 |
| **2026/07/27　【Git｜v1.0.0】** | **`61b6d67` —「Solver第一版」**。這是第一個很明確的功能里程碑：支撐／圍令最佳化已經形成可以獨立稱為 Solver 的版本；commit 中也已包含材料庫存資料及打包設定。 |
| **2026/07/29　【Git｜v1.0.0】** | **`3b9b53f` — `CAD_builder update`**。CAD 輸入正式成為重大版本功能；同期開發 progeCAD ↔ Python 的資料橋接。Git 版本與對話紀錄時間吻合。 |
| **2026/07/29–30** | 測試 CAD Bridge 及公司電腦執行環境，遇到 Python 在其他電腦無法正常執行的問題。 |
| **2026/08/05–07** | 開始由「人工點 CAD」往「直接讀 DXF」發展；研究 DXF、`ezdxf`、Layer、Entity 與工程模型辨識。 |
| **2026/08/07–10** | 以 Y1A 人工配置與 Solver 比較，持續調查材料比例、候選池、Jack 位置、Phase 1 Cache、TopN 等問題；DXF 辨識亦逐步加入人工確認、候選點等機制。 |
| **2026/08/12　【Git｜v1.0.0】** | **`8dac57c` —「增加DXF匯入功能」**。這是一個很大的產品版本分界：輸入不再主要依靠手動／CAD Bridge，而開始能直接從 DXF 批次建立工程模型。 |
| **2026/08/12–13** | 繼續處理 DXF 專案管理，包括 `dxf_import_state`、DXF 管理副本、重新連結、相對路徑及來源檔驗證。 |
| **2026/08/14　【Git｜v1.0.0】** | **`ce7b2ed` —「新增DXF匯出功能」**。資料流程從「匯入 DXF → Solver」延伸成「匯入 → 最佳化 → 再輸出 DXF」，開始形成完整的工程資料閉環。 |
| **2026/08/13–16** | 持續處理 DXF 匯出相容性、Audit／XRecord、Clean DXF 等問題，同時開始整理打包方式與給同事測試的執行版本。 |
| **2026/08/17　【Git｜v1.0.0】** | **`5851d43` —「介面小調整」**。功能趨於完整後，開始集中整理使用者操作介面。 |
| **2026/08/17　【Git｜v1.0.0】** | **`6dcfc6a` —「第一版介面定稿」**。可視為第一版產品介面的正式基準點。之後即使功能、架構仍持續修改，整體操作形式已大致確立。 |
| **2026/08 下旬** | 開發重心逐漸轉向專案儲存、材料管理、操作體驗、測試與程式架構整理。 |
| **2026/08/28–30 起** | 開始進行較系統性的 Architecture Review 與漸進式重構，包括 Domain、Application、Presentation、ProjectService、Input Builder、DI 等議題。 |
| **2026/09/02** | 將「支撐最佳化」投入資訊部活動／提案。 |
| **2026/09/04** | 副理提出至 680C 進行程式使用說明，開始進入實際發布準備。 |
| **2026/09/08–09** | 處理公司電腦 Defender／ASR 阻擋打包程式問題，經資訊部協助後解決執行限制。 |
| **2026/09/09–10** | 完成舊版操作文件、LSP 實機測試與第一版發布前準備。 |
| **2026/09/10【v1.0.0】** | **680C 第一版（v1.0.0）發布／使用說明。** |
| 2026/09/12【Git｜v1.0.0】 | b98aa33 —「第一版_架構調整版」。第一版發布後開始進行較正式的架構整理，逐步建立 domain / algorithms / application / infrastructure / presentation 等責任邊界。 |
| 2026/09/15【Git｜v1.0.0】 | 56b74cd —「第一版_waler背填、錯誤辨識」。第一版架構調整後繼續補強 Waler 與 DXF 辨識相關功能。 |
| 2026/09/17【Git｜v2.0.0】 | 0cfbb20 —「第二版_DXF介面調整」。DXF Import / Review 已由單純匯入功能逐漸發展成完整子系統，包含辨識、Review、人工修正、Validation、Preview 等流程。 |
| 2026/09/17 | 參與 Vibe Coding / AI Agent 開發工作流相關學習，開始系統性研究 SDD（Spec Driven Development）、AGENTS.md、Agent 工作規範、Skill 與 Context Engineering；開發方式開始由「直接要求 AI 改 Code」轉向「需求 → 分析 → 規格 → 設計 → 計畫 → 實作 → 驗證」。   AI Agent 工作流整理 |
| 2026/09/17–18 | 重新檢視 AGENTS.md 定位，逐條建立 AI 開發規則：修改前先理解現況、先提出方案、重大技術選擇由使用者確認、Clean Code、分層測試、文件修改需確認、Git 由使用者自行操作等。 |
| 2026/09/17–18 | 進行第二輪 Architecture Audit。不以檔案大小判斷技術債，而是重新繪製 System Architecture、Component、Dependency、DXF Data Flow、Solver Flow、Persistence Flow 等 As-Is 圖，辨識出 DXF Review workflow、main.py workflow、UI → Algorithms 等主要責任問題。 |
| 2026/09/18【Git｜v2.0.0】 | 8d1c218 —「第二版_架構調整」。依 Architecture Audit 逐步處理 UI / Application 邊界，重點不是重寫 Solver，而是把 workflow ownership 從 UI 收回適當層級。 |
| 2026/09/18 後 | Phase 1～4 架構整理完成後進行 Final Architecture Audit；結果判定已無 High architecture debt，當時 663 項測試中 662 通過、1 項因缺外部 fixture 跳過，因此停止繼續重構，轉入 SDD 文件建設。   AI Agent 工作流整理 |
| 2026/09 下旬 | 正式建立長期 SDD 文件體系：AGENTS.md 管 AI 工作方式；ARCHITECTURE.md 管責任與依賴；DOMAIN.md 管工程語意；SOLVER.md 管求解器；WORKFLOW.md 管 runtime 流程。DOMAIN.md 也開始明確區分 Engineering Hard Constraint、Solver Preference、Heuristic 與 Implementation Detail。   AI Agent 工作流整理 |
| 2026/09 下旬 | SOLVER.md 正式建立，開始把 Support Phase 1 / Phase 2、Waler Solver、Global Waler、Search Policy、Diagnostics 等由「存在於程式與對話裡的知識」轉為長期文件。   AI Agent 工作流整理 |
| 2026/09 下旬 | WORKFLOW.md 正式建立並精簡至 710 行，整理 Solver Result lifecycle、Manual Editing immediate commit、DXF/CAD/Persistence transaction boundary，以及 Confirmed Product Gaps / Technical Limitations。   AI Agent 工作流整理 |
| 2026/09 下旬 | 第一次正式以 SDD 規格方式處理 Geometry-based Support Adjacency；建立 836 行 Feature Spec，定義 Zoning、幾何相鄰、SharedLayoutGroup、Jack spacing 等工程語意，進一步從「AI 寫功能」轉向「先固定工程契約」。   AI Agent 工作流整理 |
| 2026/09/22 起 | 開始研究並導入 OpenSpec，將既有手工 SDD 流程接到 proposal → spec → design → tasks → apply → verify → archive；長期的 ARCHITECTURE / DOMAIN / SOLVER / WORKFLOW 不搬家，而是作為跨 capability reference documents。   AI Agent 工作流整理 |
| 2026/09/23 | OpenSpec 正式進入實際開發：完成／封存 Geometry-based Support Adjacency、Global Waler Auto Apply、Paused DXF Review Source Relink、Unsaved Changes Save Option 等 change。 |
| 2026/09/24 | OpenSpec 開發快速擴展至 DXF 與可靠性需求，包括 BIM Block Strut Recognition、BIM Strut Outline Topology、RC Waler 不參與最佳化、Solver 執行中禁止關閉、Support Editor no-op、Paused DXF Review recovery、Corner Brace centerline extension。 |
| 2026/09/25 | 延伸 BIM / DXF 辨識能力：BIM Brace Block Recognition、Brace Axis → Waler Extension、HATCH RC Waler Recognition、Waler-constrained BIM Strut Recognition。 |
| 2026/09/26 | 對 Brace → Waler extension 補上更嚴格範圍限制，開始呈現「先做 capability，再用後續 change 修正邊界」的 OpenSpec 演進方式。 |
| 2026/09/27 | 新增 Corner Brace Repair Tool、Contextual BIM Joist Recognition、BIM Strut Center Selection Repair 等 change；DXF 辨識已由一般幾何辨識逐漸延伸到 BIM 匯出圖面的特殊結構辨識。 |
| 2026/09/28【Git｜v2.0.0】 | 4d5e722 —「第二版_Y05匯入修正」。目前 GitHub 最新 commit。相較 9/18「第二版_架構調整」，這次一次整合大量 SDD/OpenSpec 成果、Y05 DXF/BIM 辨識修正、新 Domain/Application 元件與 regression tests；Git 中已可看到 19 個 archived OpenSpec changes。 |
| 2026/09/29 | 集中補強 DXF／BIM 辨識與 Review 操作：納入托梁與斜撐連接、圍令直接連接構件資料、中間柱歧義關聯修補及暫定雙路支撐候選；同時強化斜撐與角撐本體辨識，建立嚴格大於 250 mm 的寬度規則，並改善構件寬度顯示與角撐修補預覽。 |
| 2026/09/30 | 收斂 DXF Review 的幾何判定與人工修補流程：分離圍令側向證據與端點身分、要求斜撐兩端各自唯一連接不同圍令、加入圍令重疊診斷，並重整角撐遮蔽辨識契約；同步改善中間柱修補入口、問題識別文字及 Preview 錯誤構件點選。 |
| 2026/10/01 | 完成一輪核心契約整理：統一自動 Solver 與人工編輯使用的 Waler plan evaluation，集中 Support Shim／接頭驗證；正式移除舊 Strut 欄位正規化並定義 Project schema 相容政策。另新增手動 Project 的 result-only DXF 匯出、將 Material Spec 編輯移入 Application layer、支援斜切斜撐外框辨識，並全面校正 repository 文件。 |
| 2026/10/04 | 強化執行期可靠性與狀態一致性：建立 Project load、結果採用、CAD 與材料異動的 transaction 契約；CAD 更新會取消過期 Solver 並阻止 stale result 採用。Excel／DXF 匯出開始明確標示不合法成果，Solver 對空材料集合與無合法方案的處理亦完成對齊；同時移除確認無使用者的 DXF legacy functions 並修正文檔。 |
| 2026/10/05 | 修正圍令寬度為外側線的正交間距，避免斜端與端點錯位造成錯誤材料匹配；圍令調整時改以剛體平移同步更新斜撐兩端關係。打包方面將正式發行素材與 regression fixtures 分離，只以 allowlist 納入三份使用者 DXF 範例。 |
| 2026/10/06 | 擴充圍令求解與 DXF Review：Waler 支援 100／150／200／300 mm 尾端調整塊，Global Waler 可保留跨 stage 的完整合法候選池；新增 provisional Waler 的專用正式化流程，可由候選點或 CAD 工程線人工採用。另將 Review 診斷改為一致的繁體中文說明，並在不改變工程規則下加速來源排除與角撐修補規劃。 |
| 2026/10/07 | 完成主視窗與發行內容整理：移除頂部 Project toolbar，將專案操作集中至「檔案」選單並補上快捷鍵與儲存前編輯檢查；修正 Project 狀態誤改「檔案」選單的問題，並以藍灰色區分主、次頁籤。新增軟體資訊視窗，將 Y05／Y29 正式案例納入發行包。DXF Review 同步支援批次暫存來源排除，並以穩定來源身分修正 CornerBrace repair reference 對齊。 |

## AI 對話統計（截至 2026/09/28 早上）

1. **916 次 AI 對話回合**
2. 其中約 **656 次**明顯是在提問、請求分析、修改、檢查或實作
3. 約 **402 次**帶有明顯問句性質，例如「為什麼、怎麼、是否、是什麼、哪個、請問」等
4. 約 **118 次**是超過 1,000 字的長 Prompt
