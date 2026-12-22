# Stage D：正式接線與 staged fallback

## 閱讀導航

- **P0／現在必讀**：結果與未完成驗收；此文件不宣稱 performance acceptance。
- **P1／實作前閱讀**：[design D1–D5](../design.md)、[T2／T4–T6](../specs/dxf-corner-brace-block-body-template/spec.md)。
- **P2／需要時再讀**：`tmp/block_body_templates/runtime/`、各 focused test logs、T7 逐支 ledger。

## 正式路徑

Importer 保留原來源遍歷次序，提供實際 INSERT。可用的 LINE 圖塊先保存每 root 自己的 audited bundle，把 core 留到當地 Waler／Strut 有限資料就緒。第一個完整單位／唯一 winner 通過原 Ownership、有限關係及目前高程檢查後發布局部模板；其餘只綁定自己的 sources／兩個 windows／一個 Body，不列舉完整 core，也不建立假排名。

模板 geometry 是獨立型別。Root-local holder 只接受目前 operation registry 與 route 實際持有的 geometry 引用；foreign／replace／關閉 owner 不能授權。原始 finite pieces、source IDs、Body membership、registered cuts 及 witness 檢查繼續執行；模板無法單憑幾何通過原完整 core 的 validator。

預期 mapping／admission／Ownership／finite gate 失敗會丟掉該 root 暫存模板資料，使用其原 audited bundle 完整辨識一次。晚期 finite／正式 connection 失敗則撤銷未提交 pass；原型失敗同時撤銷其 dependents，停用該 generation。原始 core 以實際 bundle 引用及相同 tolerances 綁定、在同 operation 重試沿用；只從未做完整搜尋的 roots 需補 core。各 root 的原 rows／binary64／scope 會重新核對，owner 及 context 必須保持，否則 abort。重試必須新增 forced-full root，不能無限循環，也不試下一個 loser。

未知 exception 繼續原 staged failure／live state 保護。所有 registry、template registration、full-core 暫存與 raw references 在 close／abort 釋放。Runtime policy guard 增加本版本，未改 persistence schema 或保存資料。

## 第一輪全檔結果

Y05 第三層正式流程：76 formal、76 relationships／contacts、0 corner diagnostics。8 prototypes、67 template hits、18AE 一個 current-window fallback。實際 structured Bodies／admissions 各 264，沒有捏造原 602 筆。76 次 producer、76 次獨立 audit、9 次完整 core／grouping／ranking、76 次當地 Ownership。當地全 source graph／contour 數與 Ownership component 的 status／reasons、retained／suppressed 決定保持。

76 支逐支 raw bits／lineage、formal ID、Waler／Strut 身分與量測預算通過。最大 width 差 0.250682 mm、軸橫向差 0.124121 mm、正式 D 差 0.248242 mm、同角色接點差 0.175534 mm；有限 Body span 差約 1.55e-11 mm。9 個非 template roots 的 formal 全欄位不變。

73 支 Terminal cuts 完全相同。18AF、18B1、19D2 因模板選用支持中未包含舊量測的短端部支持，cuts 分別 13→4、8→3、10→5，沒有新增 cuts；完整當地 sources 與 contours 仍相同，三者都保持原 singleton `unproved / ambiguous_terminal_contours`，未變 Ownership winner／blocker。逐筆舊新 cuts 及完整 Ownership 已保存於 `t7-ledger.json.gz`，不得描述成 Terminal 全欄位相同。

三個來源的自動衍生 Body elevation subject 身分跟著當次 physical Body signature 改變；其 source owner、value／status／reason／group 及所有原 source elevation bindings 不變，不做人工 alias。57 筆衍生 material facts 的當次 width／Body subject 跟著核准量測變化；原材料資料、人工資料不變。完整差異見 `derived-subject-differences.json`。

Y29 第一層、Y1A、Y05 第一層均無 template hit，分別保持 74／52／65 formal；World 除私有 policy guard 外逐欄相同、Review 全欄位相同。Y05 第三層 Review problem records 與 completion status 相同，review items 反映當次核准幾何／Body。

## 測試與限制

`stage-d-late-fallback.txt` 等新增測試證明真實 Workflow 的晚期 finite／正式 connection 失敗能以同 owner、兩次 root producer 而非重建投影完成完整 fallback，且只採用一次；corrupt exception 不轉成功 fallback。新增 source 型別檢查已放回 Importer，沒有放寬 module boundary assertion。

第一次擴大 383 tests 有 7 項舊 602-row oracle 不符新 T6/T7，另 1 項新 helper 的 DXF dependency boundary 失敗。後者已修正並通過對應 boundary tests；前者保留原 602 reference 與全部 assertions，改為隔離驗證原完整路徑，另加實際模板路徑逐支 T7 對照測試。這些失敗記錄保留，不稱為既存非本 change failure。

單次 selective observer wall 88.56 秒，包含重綁及 live checks；僅為開發資料，不能作正式加速結論。Stage E 全 suite／保護與恢復測試、Stage F 五組交錯完整量測／文件／verification 尚未完成，不 sync／archive。
