# Y29 W3 lifecycle：獨立隔離控制核對

## 閱讀導航

- **P0 現在必讀**：「結論及實測數量」、「範圍限制」。本頁不執行recognition或修改產品。
- **P1 實作驗證前閱讀**：[精確比較JSON](independent-w3-control-review.json)、[B2-off summary](tests/w3-pre-b2-control-summary.json)／[isolation](tests/w3-pre-b2-control-isolation.json)。
- **P2 需要時再讀**：[完整控制lifecycle](tests/w3-pre-b2-control-lifecycle.json.gz)、[原靜態triage](y29-w3-lifecycle-readonly-triage.md)及正式suite原log。

## 結論及實測數量

目前W3 lifecycle失敗可依現場控制歸 **B：非B2新增失敗**，不是只看archive同test ID。正式fullsuite與目前B2-off控制的結果皆failure；完整traceback及完整AssertionError payload**逐字exact**，共同失敗路徑為`test_dxf_source_exclusion.py:2450 → :2540 → corner_brace_diagnostic_comparison.py:179`。完整traceback SHA256為`f8551a6d4f10775c5205ca7c20d554c9cc8fcccc4a82cc023dc6fc785c0f5ab3`，此頁不重貼大型payload。

控制使用相同完整lifecycle testcase／目前helper／asset／正式Tk環境，僅`Operation._body_selection`供應unproved plan、保留原admitted hosts及Ownership處理。來源在執行期間未變，沒有停在archive較早的initial capture。

**隔離JSON實際記錄40個unique roots，各2 calls，共80 calls**，不是39。兩次fresh import的各42roots中40canonical／2legacy；全部40canonical rankings均`usable=false`，均含明確control reason、沒有proposed winners。Exclude及restore的兩個operations均42／42 legacy、body_ranking均None；其中38個protected、2個auto-only但elevation缺證、2個沒有完整context的既有composites。沒有藉scope或metadata讓protected改canonical。

因此同一lifecycle在B2新分組／排序／active選擇不啟用時，仍到達相同後段subject comparison並報完全相同failure payload。原scope／authority與真正關係規則保留；沒有修改test、降低assertion或將失敗標passed。

## 範圍限制

- 正式fullsuite已載入pre-G4 metadata snapshot；control使用最新metadata-only snapshot。Metadata inertness已有獨立focused與latest完整Y05 exact行為對照，兩個snapshot界線保留。
- 正式fullsuite未另保存與control同形的per-operation lifecycle bundle；本審查比較**完整實際失敗payload**並核對control routes／rankings，沒有宣稱兩條lifecycle的所有World欄位或原訊息arrays另經完整對照。
- 本頁只封閉W3這一項歸因；其餘failure／error仍須由完整triage artifact逐項核對。完整suite不是全綠，7.4不因本頁單項核對自動完成；效能仍inconclusive。
