# 最終相關回歸與既存失敗分類

## 閱讀導航

- **P0 現在必讀**：統計與結論、未通過／跳過分類。
- **P1 實作前閱讀**：[design E3／E4／D5](../design.md)及[verification報告](../verification-report.md)。
- **P2 需要時再讀**：`tmp/simplify_corner_brace_activation_lifecycle/regression-accounting.json`、`remaining-failures-triage.csv`、`regression-resume/`各模組原始輸出與`failure-controls/`。

## 統計與結論

48個相關模組全部結束：43個`test_corner_brace*`模組、4個DXF角撐／GUI整合模組（repair、occluded recognition、end-plate ownership、recognition progress GUI）及DXF boundary。

| 項目 | 實際數量 |
|---|---:|
| 執行test cases | 755 |
| Passed | 731 |
| Failed cases | 5 |
| Error cases | 7 |
| Skipped | 12 |
| 未分類的失敗／error | 0 |

5個failed cases產生6個failure blocks：一個tolerant atomicity case的subtest與其後續assertion各有一份failure block。Error blocks為7，與7個error cases對應。不能把13個blocks當作13個獨立執行case；755 = 731 + 5 + 7 + 12。

Passed依`TextTestResult.addSuccess()`實際回報計算，不用總數減error blocks猜算。最早一份tolerant控制的算術passed欄位未處理重複subtest blocks，因此原樣保留但不作最終統計；重新以實際success追蹤的`tolerant-original-verified/`為控制依據。中斷批次、baseline及隔離控制均不混入本次755筆；多模組核心批次只計一次，GUI先完成的summary由controller讀取，沒有重算為第二筆通過。

**沒有觀察到本案新增regression；suite仍有既存失敗及未執行的歷史案例，不能稱全綠或全repository通過。**

## 未通過分類：全部有精確before控制

| 群組 | 未通過cases | 原始現象 | 整理前證據 |
|---|---:|---|---|
| GUI timer | 1 failure | `00:02`狀態字串未命中，test line100 | `gui-timer-original/`同case、同test frame、同exception；真正recognition尚未開始 |
| Normalization scope workflow comparison | 1 failure | line342原payload與比較流程payload不相同 | `failure-controls/scope-ownership/`同assertion與diff摘要重現 |
| Physical ownership comparison | 1 failure＋3 errors | 比較helper無唯一match，或既有Body ledger有多筆而測試要求單筆unpack | `failure-controls/scope-ownership/`四筆逐case同點重現 |
| 舊tolerant activation驗收 | 2 failed cases＋4 errors | 第一階段期待candidates／views，或舊hook未觸發後仍期待abort | `tolerant-original-verified/`六case同點重現；其中一case有兩個failure blocks |

控制以保存的精確原始activation來源（SHA-256 `8cf32ded586cd0192c5a86f703a02408f1ed3162e3f603c2f78285952a7f4a18`）在獨立process、測試載入前執行於實際module namespace。其他產品檔與相應測試除本案已核准的restoration觀察遷移外保持；scope／diagnostics的docstrings差異不改runtime AST。逐筆CSV保存實際case、failure/error、before控制位置、第一test frame及exception，完整traceback／diff保留於各summary與原始log。

以上分類只證明它們不是本次整理新增，不宣稱已解決其原始一致性問題，也不因此調整工程規則、比較helper、GUI時序或測試assertions。唯一測試修改仍是E4明定的restoration觀察遷移；完整20筆restoration tests通過，新觀測在原始before程式也通過。

## 跳過：全部保留為未驗證

- 5筆既有歷史149-root diagnostic oracle案例已由原測試decorator標為superseded；本案未新增skip。可執行的canonical diagnostics另13筆通過，149-root finite-terminal／Ownership oracle模組9筆實際執行並通過。
- 7筆舊Y29 duplicate-Waler regression因`assets/sample_dxf/Y29_test.dxf`已缺少而依原decorator跳過。該檔在本案before清冊即不存在，對應test檔hash保持；沒有建立替代DXF、改用其他圖面冒充或移除測試。這7個歷史案例維持未驗證。現行正式Y29第一層另已完成完整前後World／Review逐欄對帳，不能用它宣稱上述7種歷史情境已通過。

## 直接相關保護

- 接線退役後近端109／109通過；狀態轉換後的template／body-selection／support-audit／boundary64／64通過。
- 最終批次route activation17、visible-body admission34、restoration20、review compatibility11、replay trace40、template replay13、manual repair64及end-plate integration47均通過。
- 完整template-vs-full Y05控制3筆通過；canonical diagnostics13通過／5跳過；canonical finite-terminal／Ownership9筆通過。
- Actual Tk建立／update／destroy成功，GUI正式Y1A背景／同步結果、錯誤交易、銷毀及thread-start失敗處理通過；GUI計時case保留失敗分類。

## 驗證範圍與完整性

所有正式批次前後source inventory均未漂移。最終725檔清冊相對before只變更本案三產品檔＋一測試檔，並與開始正式驗證時的after清冊逐檔相同；before／after source hashes與四個目標檔的原始副本均保存。

本案沒有修改其他模組／公開API／Solver／資料／schema，DXF boundary與全部角撐相關模組已執行，且四份完整World／Review精確相同；未出現要求擴至其他功能的新regression證據。因此依D5不另重跑全repository suite，也不拿歷史全庫結果當本次passed。沒有修改測試來消除上述12個既存案例，沒有用skip取得通過。
