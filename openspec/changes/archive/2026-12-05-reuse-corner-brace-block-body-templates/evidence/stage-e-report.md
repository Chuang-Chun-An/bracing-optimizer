# Stage E：全檔正確性、正式 GUI 與失敗分類

## 閱讀導航

- **P0／現在必讀**：全檔結果及 suite 真實結果；本報告不宣稱 repository 全綠。
- **P1／實作前閱讀**：[Stage D](stage-d-report.md)、[正式 GUI 環境及快照界線](formal-gui-environment.md)、[T6／T7](../specs/dxf-corner-brace-block-body-template/spec.md)。
- **P2／需要時再讀**：`tmp/block_body_templates/remaining-failures-triage.csv`、各 Before controls／完整 log／逐支 ledger。

## 工程結果

Y05 第三層保持 76 formal、76 relationships／contacts、0 corner diagnostics。8 prototypes、67 template hits、18AE 一個完整 fallback；當次實際 Bodies／admissions 各 264。所有原 raw bits／方向／ordering／lineage 保留，全部 76 支依來源配對的 T7 幾何預算通過，9 個非 template roots 的正式資料全欄位相同。

全部當地 Ownership sources、contour 數、coordinate ambiguity、component status／reasons、retained／suppressed 決定不變；73 支 cuts 相同，另 3 支 selected-support／cuts 差異及自動衍生 subject／width 差異詳列 Stage D 與 T7 ledger。這不宣稱全部 Terminal 或 602-row candidate ledger 相同，也沒有把未列舉候選標為 loser。

Y29 第一層／Y1A／Y05 第一層無 template hit，保持 74／52／65 formal；World 除私有 policy guard 外逐欄相同、Review 完全相同。原 DXF、golden、saved corpus、已核准 reference、main specs 未修改。

## 正式 GUI suite

實際標準 discovery：**4,355 tests，4,270 passed、23 failed cases、11 error cases、51 skipped，3,041.135 秒**。原始 unittest 為 30 failure blocks、11 error blocks；同 parent 的 subtests 不重複算 cases。Tcl／Tk 8.6.13、win32，真實 root 建立／更新／銷毀後進入 GUI assertions；沒有 mock initialization 或增加 skips。

完整輸出：`stage-e-full-suite-01/full-suite.txt`；原生 Tcl stderr 另保留 `native-console.txt`，其中有 destroy 後的 ThemeChanged／poll callback 警告，不能誤當 Tk initialization 通過或失敗的替代證據。逐 case／subtest 與完整 traceback 在 `outcomes.json`，正式環境與 source hashes 同目錄。

## 失敗分類與更正

Frozen Before 的 source **及 tests**、相同 Python／Tk／DXF／assets 隔離重跑 34 個問題 cases。除了已校正的 producer 注入 case，33 cases 在 Before 也失敗。第一次 control 缺少自己的 `tmp`／`picture` 資源，另存原錯誤；補上相同資源後對 3 cases 重跑，不把 setup 問題當成相同 assertion 的證據。

最終逐 block 分類 **B=38、C=2、D=1、未封閉 A=0**；逐 case 為 **B=31、C=2、D=1**：

- **B**：既存非本變更問題。除 GUI timing case 外，逐項有 Before 相同 assertion／exception 的比對。Jack layout 的歷史 full-GUI log 已有完全相同 L154／509<=458；Before 與目前隔離執行也出現 L166 unmapped-widget 變體，且可能偶發通過。UI／fixture 檔案 hashes 完全相同；正式 GUI 中實測 CornerBrace calls=0，故是已存在的版面／順序／時序問題。
- **C**：既存 sample asset 清冊／缺檔問題（已不存在的 `Y29_test.dxf`、目前額外第四層 DXF／備份）；保留原資料，不改檔案來讓測試通過。
- **D**：本次明定移除 validator 的完整投影重建，舊 fault injection 因而不再觸及 producer。只把注入點移到真正的 source producer，保留 abort／禁止 fallback／owner expiry，另加 producer 一次呼叫斷言；15 個對應測試全部通過。原 suite 的 error 保留，不改為 passed。

抽取 `_activate_deferred_root` 後，診斷 recorder 的白名單也必須辨識實際 producer 的 `deferred` 引數。只補 recorder，不改 message／owner／比對斷言；10 個 recorder controls 通過。Y29 W3 case 仍失敗，其完整既存 assertion payload 與 Before 相同，僅在**分類證據**中正規化這一個已知 private function rename；沒有用這種正規化讓測試通過，也沒有把 W3 計為 passed。詳見 `stage-e-w3-remaining-comparison.json`。

一個未設正式 Tcl 路徑的 Jack 調查試跑曾 skip，已另存 `stage-e-jack-initial-skipped-not-acceptance.json`，不作任何 passed／零辨識呼叫驗收證據。有效重跑有真實 Tk preflight、0 skips、CornerBrace calls=0，且重現既存 GUI failure。

## Focused 與快照界線

新增 root audit、source metadata／body binding、template activation／fallback、幾何界限、官方 Y05 T7 測試共 47 項在完整 suite 全部通過。原完整路徑的 7 個 602-row／formal 全欄位 assertions 仍保留並通過；新模板路徑的 3 個全檔比對亦通過。直接相關原 canonical／visible／admission／grouping／ranking／disposition／review／occluded／ownership／boundary 測試與既有 oracle 保持。

正式 suite 的 production code 即本次實作；suite 啟動後只更正兩個 test-only 觀測介面（producer 注入 alias 與 recorder whitelist），其重跑另列，不能描述成更正後整份 suite 重新全跑或全綠。沒有降低 assertion、刪測試、改工程政策或資料。

完整 suite 及控制結果支持「沒有未封閉的本次產品 regression」，不是「repository 已全綠」。Stage F 正式五組效能、文件、strict validation 與最終 verification 仍須完成。
