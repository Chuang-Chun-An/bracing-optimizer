# Verification Report：simplify-corner-brace-activation-lifecycle

## 閱讀導航

- **P0 現在必讀**：「目前結論」「驗證摘要」「驗證議題」；既存失敗與未驗證項目須連同結論閱讀。
- **P1 實作前閱讀**：[proposal](proposal.md)、[design D1–D5／E1–E4](design.md)、[tasks](tasks.md)及下方既有契約對照。
- **P2 需要時再讀**：[逐欄語料對帳](evidence/corpus-equivalence.md)、[狀態發布審查](evidence/implementation-audit.md)、[restoration遷移依據](evidence/restoration-observation.md)、[GUI失敗分類](evidence/gui-timer-triage.md)及tmp完整原始紀錄。

## 目前結論

2026-12-08：產品整理、四份正式語料完整前後等價、48個相關模組回歸及最後strict／完整性檢查均完成，13／13任務完成。全部12個未通過案例都有精確before控制的同點重現證據，無未分類案例；沒有觀察到本案新增regression。Suite並非全綠，沒有新增工程政策決策。本案具備連同下列限制進行封存審查的條件，本輪未封存。

## 驗證摘要

| 面向 | 已取得證據 | 狀態 |
|---|---|---|
| Completeness | A–D及完整性／strict完成，13／13 | 完成 |
| Correctness E1／E2 | Y05第三層、Y29第一層、Y1A、Y05第一層，六種完整投影均零差異；逐root路徑與呼叫ledger一致 | 已通過 |
| Correctness E3 | 核心64／64；完整48相關模組755 cases，731 passed、12既存未通過、12 skipped；每個失敗均有before證據 | 無新增regression，保留限制 |
| Correctness E4 | 109／109近端測試通過；restoration實際證據與新token／protected／零core要求保留，新觀測在整理前來源亦通過 | 已通過 |
| Coherence | D1–D3範圍、原route實際型別、identity／註冊順序與單一owner保持；其他兩模組executable AST相同 | 已通過 |

本案`skip_specs: true`，依純重構流程沒有delta specs，未新增／修改Requirements。不是以零delta代替工程驗收；仍對照現行契約如下。

## 既有契約與實際驗證對照

| 現行契約 | 本次保護 | 實際程式／測試及證據 |
|---|---|---|
| Scope R5／R6 | protected／unknown／excluded不升canonical；舊入口無consumer才退役 | caller AST／kwargs盤點；route／visible-admission回歸；restoration與body-selection protection負例 |
| 模板T3 | 每root獨立audit、實際bundle與live owner／context／fingerprint | support-audit的audit-once、foreign／copied／dependency-drift／close測試；Y05 audit76→76 |
| 模板T4 | 原子來源重綁與實際route／geometry identity | independent-template雙本體集合、第二root失敗及copied／forged反例；`record`仍先於registry |
| 模板T5 | 新資格miss保留body-only；T8當地失敗不重找；舊body-only單次fallback／late retry | block／independent-template實際正常miss、admission false、late formal failure及single-adoption測試 |
| 模板T6 | manual／elevation／Resume、停止證據及serializer不改 | restoration已保留完整payload與same-operation admissions／stops；body-selection Resume、serializer測試；manual repair另64／64通過 |
| 模板T8 | 計算後先發布再註冊finite evidence，然後才建立views；未執行重型後段仍如實表示 | target-calls-no-complete-backend、registered-finite-forgery／abort測試；Y05仍58省略／18完整 |
| G4／G5及visible R7 | disposition、diagnostics、正式結果及排序不變 | 四語料完整World／Review／debug／保存投影與root ledger exact；diagnostics除docstrings外AST相同 |

## 具體結果

Y05第三層保持76支formal／76個relationships／76個contacts、264 Bodies／264 admissions，8 prototype／67 template／1 fallback。完整builder9、支持audit76、admission76、完整Ownership18次前後相同。原始bits、source handles／lineage、terminal cuts、ranking、ownership、diagnostics全文／owner／ordering與private guard均納入完整比較，未使用歷史0.5／12mm預算接受本次差異。

Y29第一層74、Y1A52、Y05第一層65支formal皆保持；不是只比數量，六份投影逐欄零差異。

主模組1520→1389行；移除私有舊接線／死欄位，五個小型狀態更新方法留在原route。沒有新state框架、registry搬移、政策／數值調整、cache、schema、Body DTO或relationship重用。完整diff及725檔完整性清冊位於tmp；變更恰為三產品檔＋restoration測試，24個assets與83份main specs保持。

## 驗證議題

### CRITICAL

無本案新增critical或未分類失敗。最後`openspec validate simplify-corner-brace-activation-lifecycle --strict`通過，725檔來源與正式驗證起點after清冊一致，artifact links完整且沒有delta specs。Task4.2／4.4已完成；中斷的stage-c／after紀錄不計passed。

### WARNING：既存非本案失敗

- GUI計時case在現行完整模組、單case及精確before來源控制均於同一`00:02`期待失敗。實際Tcl/Tk正常，正式Y1A背景／同步與錯誤交易等4筆通過。保留此failure，不修改UI／timeout／assertion或skip。
- 舊tolerant activation有6個未通過case（3個failure blocks、4個error blocks），精確before來源逐筆重現；相關期待包括第一階段candidates／views或未走到的舊端部hook。保留原失敗，不改工程邏輯或測試門檻。
- Normalization scope有1個payload比較failure；physical ownership comparison有1個failure及3個多Body unpack errors。精確before來源的5筆控制全部於相同test frame與exception重現。這證明它們非本案新增，不宣稱已修復原比較一致性問題。

### WARNING：12筆跳過維持未驗證

5筆歷史diagnostic案例沿用原superseded decorator，7筆舊Y29案例沿用原缺少`Y29_test.dxf`的decorator。測試檔及before資產狀態保持，本案未新增skip、刪測試或建立替代資料。正式Y29第一層完整對帳不能代替這7個歷史情境的實際執行。

完整列表及統計方法見[回歸與分類報告](evidence/regression-results.md)、[逐筆CSV](../../../../tmp/simplify_corner_brace_activation_lifecycle/remaining-failures-triage.csv)及[原始統計](../../../../tmp/simplify_corner_brace_activation_lifecycle/regression-accounting.json)。755 cases按實際結果為731 passed、5 failed cases、7 error cases、12 skipped；因subtest重複failure block，unittest原始blocks為6 failure／7 error，不能多算一筆執行case。Passed由實際`addSuccess()`記錄。

## 執行方式與完整性

使用`.venv\Scripts\python.exe -B`與固定正式Tk環境。`check.py capture before|after-resume <asset>`執行真實完整workflow，`check.py tests <label> <module>`逐模組執行既有unittest；`regression_resume.py`只接續未有完整summary的模組。精確before控制由`control.py`在獨立process、測試載入前代入原activation來源，沒有替換production檔或改assertion。

正式模組含全部43個`test_corner_brace*`、repair／occluded／end-plate／progress GUI四個整合模組及DXF boundary，共48個。核心多模組批次只計一次，48個模組對應44份完成summary；baseline、before controls、中斷批次與GUI單case重跑均不混入755筆總數。

最終來源清冊725檔與正式驗證啟動時的after清冊逐檔相同；相對before只變更3產品檔及1測試檔。24個assets與83份main specs保持，before／after雜湊與4檔原始副本已保存；operation除指定5個方法與shadow退役外，另29個方法的executable AST保持。

## 範圍與限制

本案不主張加速；帶觀察器／並行correctness執行的秒數只作追溯，不是benchmark，歷史完整wall-time結論仍inconclusive。雙圍令簽章成本、一般分組缺口、18B0端板假設分類及其他後續整理維持原範圍。沒有修改長期Architecture／Domain／Workflow truth，因此不為純內部整理改寫長期文件。

沒有執行sync、archive或Git狀態變更。沒有修改公開API／其他產品行為，48個相關模組與4份完整World／Review已驗證，亦無擴及其他功能的新regression證據；依D5未另重跑全repository suite，不沿用歷史全庫結果冒稱本次passed。
