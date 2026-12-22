# 正式 GUI 完整 suite 失敗分類

## 閱讀導航

- P0／現在必讀：本頁結果與證據邊界。
- P1／實作前閱讀：`remaining-failures-triage.csv` 的逐 block 原因與證據。
- P2／需要時再讀：原始 `full-suite-formal.txt`、B2-off logs、`../independent-triage-review.md`。

正式 Tcl/Tk 8.6.13／win32 root 已建立、update、destroy。完整 suite 實際執行4302筆：4217 passed、24 failed methods、10 error methods、51 skipped，耗時4046.723秒。子測試使原始輸出包含31個 failure blocks及10個 error blocks，共41 blocks／34 methods。Skipped沒有計入passed；原始完整 suite仍非全綠。

| 分類 | Blocks | Methods | 結論 |
|---|---:|---:|---|
| A：B2新增回歸 | 0 | 0 | 沒有未封閉的B2新增失敗。 |
| B：既存非B2 | 38 | 31 | 依相同歷史首錯／完整exception或實際B2-off隔離證據分類。 |
| C：既存環境／asset狀態 | 2 | 2 | Sample allowlist實體集合與測試期待不同；第四檔DXF角色映射含不存在的ES-DW。 |
| D：核准契約oracle差異 | 1 | 1 | 原泛稱disposition欄禁止與核准G4 runtime Body ledger衝突；精確oracle補正後17/17通過。 |

沒有依同一test ID就認定既存。初步嚴格比對只接受相同test/subtest、project file／line／function與完整exception tail；其餘以實際控制或具體來源證據補足。獨立review逐一核對全部41 blocks，未分類0。

14個待核對methods在B2-off正式GUI環境逐項重跑，14個均進入實際assertion／error point（15 failure blocks＋6 errors）。21 blocks中的19個完整traceback與原正式suite逐byte相同。兩個非exact差異保留：

- Asset allowlist：只因fresh process的set repr／hash-seed順序不同；5個期待名稱與7個實體檔案不符。實體檔案集合及SHA256與Before相同，Body-selection呼叫0。
- GUI narrow detail：原正式suite及archive原始log同在L154，`509 <= 458`不成立；本次控制到L166發現widget未mapped。沒有宣稱控制完整payload相同。該fixture只建立Tk與記憶體project/results，不讀DXF；相關GUI與fixture檔SHA256在Before／current相同、Body-selection呼叫0，分類為既存GUI版面／時序問題。

Y29 W3另做單獨B2-off控制，實際走過restore後，整份traceback與正式suite完全相同。ledger保存原scope、authority、protected refs、route、producer、owner、handles與完整payload：removed2／added40筆BODY_UNRESOLVED，其中38筆是額外protected roots。Archive只到較早assertion，因此本案使用這次精確控制，而非只援引舊test ID。

Replay的1個D類failure仍保留在原完整suite統計。後續17/17正式重跑是分開證據；精確限制仍禁止ReplayDisposition或原輸入trace留在輸出，實際debug及Review serializer也驗證不洩漏私有Body／Replay／source-audit欄位。

7.2指定10 modules在同一次完整suite中共233筆：221 passed、12既有skipped、0 failure/error；新增5 modules為64/64 passed。後續G4的6筆metadata cases加上原focused共70/70是分開的窄delta驗證，沒有宣稱重新執行整套repository suite。

本次完整suite／四asset after-final屬G4共享來源audit metadata補充前的source快照；後補G4與Replay oracle的focused證據另列。最終目前Y05正式pipeline的11個projection fields、原World工程欄位及Review相同，只有明確核准的runtime來源摘要欄位新增，見`../performance/metadata-delta-behavior-comparison.json`。完整wall time仍inconclusive。

逐筆證據：`remaining-failures-triage.csv`、`remaining-failures-triage-summary.json`、`final-failure-control-comparison.json`、`w3-pre-b2-control-comparison.json`、`required-focused-final-projection.json`、`../independent-triage-review.md`及`../replay-oracle-contract-review.md`。沒有修改DXF、golden、saved corpus或核准reference，也沒有archive／sync。
