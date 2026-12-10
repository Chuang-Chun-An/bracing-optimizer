## 閱讀導航

- **P0 現在必讀**：結案語意、5項限定、原tasks與archive bytes的比較基準。
- **P1 驗證時閱讀**：tasks.md最後獨立disposition表、closure.json、closure/requirement-scenario-correspondence.json及archive manifest。
- **P2 需要時再讀**：原planning-evidence及三子案raw索引；舊停止點與舊delta保留為歷史，不重跑。

# Planning parent administrative closure

Implemented and verified through archived child changes; parent tasks were not directly executed.

母案為規劃與產品契約來源，實作及驗收已由三份封存子案分階段承接完成；母案原tasks未直接執行，因此保留原checkbox作歷史紀錄。

不得將本案描述為abandoned、cancelled或未完成產品工作。

## 三份承接子案

- C1：[2026-11-19-prepare-corner-brace-normalization-scope-proof](../2026-11-19-prepare-corner-brace-normalization-scope-proof/implementation-verification.md)，21/21 tasks；tree SHA256：11858b4040d1605cd3fb84a054e75d7aa97ca5540bd51510e4856f2166ce967e。
- C2：[2026-11-19-build-corner-brace-canonical-finite-support-core](../2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)，26/26 tasks；tree SHA256：74c3b0eebc9207a1e6791d7a3b65f6e90d367df1691f36774aa59b3dbc395e46。
- C3：[2026-11-23-integrate-corner-brace-visible-support-review-compatibility](../2026-11-23-integrate-corner-brace-visible-support-review-compatibility/implementation-verification.md)，27/27 tasks；tree SHA256：6eccd3e64f6dc2ed633cf7d9c02224371c839c171a24237fae736c4a7f179903。

## Main specs及舊delta

Main-spec synchronization already completed through archived child changes; parent delta synchronization intentionally skipped.

目前main已包含9項母案requirements及44個原scenario名稱；7項requirement全文相同，R6/R7為後續核准細化，另增9個scenarios。Occluded-rail完整候選requirement全文相同。逐requirement／scenario source→main原文及hash見[correspondence](closure/requirement-scenario-correspondence.json)。舊delta保留為historical planning intent，不刪改ADDED、不偽造MODIFIED、不覆寫main。

## 38項tasks及5項核准限定

原checkbox保持0/38；tasks.md末尾獨立closure/disposition表38/38皆無剩餘產品缺口，33項承接完成、5項依核准限定承接完成。

1. **6.3**：52筆Y1A operation-local runtime transition＋52筆歷史Y29 saved-state compatibility；不宣稱104筆全runtime。原record/value/status/legacy trace保留，缺當次trace要求review。
2. **6.6**：10＋7 fixtures、104 records、11 templates均有承接證據；保留9 Tcl method skips、1 class setup skip及2個未執行methods，不宣稱GUI全驗。
3. **7.1**：Canonical保留全部非等價hypotheses；legacy fallback只在structured證明下不生成candidate-consolidation user warning，原geometry/RailTracks/body pool/width/selection/terminal/ownership/relationship/BODY_UNRESOLVED保持，不作canonical body合併。
4. **8.1**：正式controls只有新版Y29第一層、Y1A簡化、Y05第一層與第三層。新版Y29 SHA256為1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63。Y29_test正式排除，不恢復／替代／測試，不列missing或skip。
5. **8.3**：Performance measurement and review completed; accepted with documented runtime cost. Y29約+1.11s、Y1A約+1.88s、兩份Y05接近持平；不宣稱普遍加速，不以segments減量推wall-time。使用者明確接受成本以維持exact geometry、完整provenance與人工資料安全。

## Bytes比較基準

1. T0：本次結案前review通過的完整tasks.md；[原始snapshot](closure/original-tasks.md)保持SHA256：4c24a7aadefdbd81a2a37eb3bf601d5c9896d1bc984eced3f7592cddf2d1679f。
2. T1：T0原bytes為完整prefix，只追加本次獨立closure表。原38項文字及checkbox不變；整檔hash因明確授權追加而不同，不聲稱T0與T1整檔相同。
3. T2：archive中的tasks.md必須與T1整檔byte-exact，原snapshot同時與T0 byte-exact。原delta及其餘原artifacts從T0至T2全部不變。

## 使用既有CLI

OpenSpec1.13.1支援：openspec archive normalize-corner-brace-visible-finite-support --skip-specs --yes --json。未在root/change help發現專用parent-disposition子命令；另附最小文件metadata，使用正式skip-specs archive，不自行重寫archive工具，validation保持開啟。對0/38的CLI警示保留，由使用者明確核准38項承接例外解釋，不改checker或task。

通用validate --archived只理解checkbox，不能把本例外解讀為38項未完成產品工作，也不能宣稱它已理解child completion。此母案以明確closure disposition、source→main及hash gates驗收。

## 驗證與歷史閱讀

Main specs前後全檔hash及77/77 strict、三子案tree、38項disposition、44原scenarios、外部dirty隔離與archive integrity見[本次驗收目錄](../../../../tmp/corner_brace_parent_closure_20261123/)。不新跑產品tests／recognize／performance；原993 pass及GUI限制仍依原證據。

原proposal/design/planning-evidence/review與tasks前半部的待review／未archive文字保留為當日歷史；本report與closure metadata記錄本次核准處置。[closure/cross-reference-index.json](closure/cross-reference-index.json)提供按原active位置解析後的現有目標，避免改寫歷史artifacts。沒有新change、Apply、真實Project adopt或commit。
