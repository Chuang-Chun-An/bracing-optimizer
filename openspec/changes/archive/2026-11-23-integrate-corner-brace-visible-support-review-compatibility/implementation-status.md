## 閱讀導航

- **現在必讀**：最新狀態與最終報告。
- **驗證時閱讀**：implementation-verification、tasks、07 controls與08 sample index。
- **需要時再讀**：artifacts-and-docs-before與所有歷史Stage E/F／停止證據；原檔保留。

## 最終狀態（2026-11-23）：27/27；accepted with documented runtime cost，未archive

**Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受Y29 median 7.367→8.477秒（約+1.11秒）、Y1A 5.140→7.022秒（約+1.88秒），Y05第一層13.500→13.427及第三層136.193→135.896秒接近持平。這不是普遍加速或performance無退步；舊未通過gate與全部48／32筆樣本原檔保留。未擴大producer→consumer lifecycle重構。

本次新跑final regression為993 pass、0 failure/error（consumer929＋core49＋oracle15）；9 Tcl method skips、1 class setup skip及2個未執行methods分列。四檔新跑legacy/mixed完整World／Review／debug逐欄位exact符合核准reference。實際canonical/fallback為40/2、26/0、4/93、67/82；corecalls40／26／4／67，fallback逐root皆0。Y05第三層正式為60 CornerBrace／277 body evidence／60 assessments／290 diagnostics；隔離full-canonical 513／290／213只作oracle，不套到正式mixed。新版Y29使用固定1298b84c…e63完整新版輸入，Y29_test正式排除。

本輪未改production或tests；只更新三份正式文件及本change收尾artifacts。C1 scope／authority與C2幾何／ownership政策不變，core有先前授權私有reuse實作diff，不能宣稱byte不變。原manual／value、pending/excluded、高程、confirmation、fingerprint及Resume安全通過；無新schema／serializer欄位或persistent alias/cache。完整性與GUI限制另列。已具備進入archive流程的條件，仍停止等待final review，不自動archive／sync main specs或操作真實Project。

單一最新證據入口：[最終報告](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)。Scope、11 requirements／64 scenarios、strict、implementation verification及archive prerequisite均在同目錄；本輪開始前全部artifacts與三份docs原bytes保存在artifacts-and-docs-before。以下舊狀態及planning流程是各日期歷史，不能取代本段最新驗收。

## 完整時間線

- Stage E／F、task5.1–5.4經分階段review完成，20/27。
- Correctness完整接受後22/27，performance先因實測退步停止；舊decision與全部raw保留。
- 五組局部exact reuse／未使用projection校正，993 tests與48正常樣本完成，仍保持22/27等待成本review。
- 2026-11-23使用者明確接受成本；本輪重新完整final regression／四controls、文件、scope／serialization、strict與implementation verification後27/27。
- 未archive；一般archive流程仍須final review與正式spec同步，這不是已封存。
