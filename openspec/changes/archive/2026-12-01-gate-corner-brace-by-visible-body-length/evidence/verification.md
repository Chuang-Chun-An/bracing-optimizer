# Verification report: gate-corner-brace-by-visible-body-length

## 閱讀導航

| 優先序 | 現在要讀什麼 | 何時閱讀 |
|---|---|---|
| P0 現在必讀 | Summary與Issues | 判斷是否可完成apply |
| P1 實作前閱讀 | Requirement mapping與Validation | 審查實作／測試對應 |
| P2 需要時再讀 | [report.md](report.md)、proposal、design與delta specs | 重跑效能或追查個別scenario；可先跳過其他change |

## Summary

| Dimension | Status |
|---|---|
| Completeness | 35/35 tasks；10/10 delta requirements有實作與測試證據 |
| Correctness | 99 scenarios由focused、frozen oracle、Y29與broad regression suites覆蓋；無已知contract divergence |
| Coherence | 遵循D1–D8；operation-local immutable evidence、single Body truth、pre-Ownership gate與保守legacy相容均成立 |

## Requirement mapping

| Area | Implementation evidence | Test evidence |
|---|---|---|
| Physical support、width、visible union | `dxf_import/corner_brace_recognition.py` physical endpoint projection、interval union、named 600 mm allowance | `test_corner_brace_visible_body_admission.py`、`test_corner_brace_visible_support_geometry.py`、`test_corner_brace_canonical_core.py` |
| Pre-Ownership admission與formal relationship | `dxf_import/corner_brace_activation.py` deferred root bundle、admission filtering與stopped evidence | `test_corner_brace_route_activation.py`、`test_corner_brace_canonical_terminal.py`、full Y05 oracle |
| Ownership/raw-line separation | admitted Bodies作Ownership輸入，完整sources仍建立finite source graph | `test_dxf_corner_brace_end_plate_ownership.py`、route/ownership comparison suites |
| Runtime evidence與presentation | private `DXFImportResult._corner_brace_admission_evidence`、typed formatter、validation與repair consumers | visible-body admission、Review、repair及serialization regressions |
| Repair/replay/authority | current admission控制repair eligibility；既有payload保守decode；scope/elevation/source boundaries維持 | repair、review compatibility、elevation transition/restore、source exclusion suites |

## Design adherence

- D1/D2：geometry-first bundle與pure admission probe已分離；正式結果重用同一relationship evidence。
- D3/D4：只有admitted Bodies進Ownership；raw finite sources保留，stopped Body不作host、representative或competitor。
- D5：formalization不再以old complete／occluded classification作新route eligibility。
- D6/D7：typed runtime projection不進persistent schema；legacy saved payload仍可讀，replay需current facts重新合格。
- D8：先完成Y05／Y29 correctness，再做同process ABBA與stage attribution；未用候選減幅推算秒數。

## Validation

- Full Y05 physical-subject oracle：60 formal、513 structured，通過。
- Y29/elevation：28 tests，通過。
- Broad affected regression：332 tests通過，1個不相關缺asset skip。
- Paired performance：Y05與Y29每次before/after physical digest一致；詳細數字見`report.md`。
- Architecture boundary：包含於332-test suite，通過。
- DXF/golden/saved corpus：本change未寫入；工作樹既有sample DXF差異不屬於本change。
- `openspec validate gate-corner-brace-by-visible-body-length --strict`：通過；OpenSpec progress為35/35、state為`all_done`。

## 封存前複驗（2026-12-01）

- 使用目前workspace與正式Tcl/Tk環境重跑visible-body、visible-support、route activation、canonical terminal、repair、review compatibility、elevation transition／restore、end-plate ownership及occluded recognition共257項測試；249項通過、1項失敗、7項跳過，wall time為`8261.883 s`。
- 唯一失敗為`test_restoration_uses_new_tokens_and_remains_protected_with_zero_core_calls`。此相同test identity已收錄於`preserve-valid-corner-brace-railtrack-subwindows`正式GUI full-suite triage，並以pre-B1 builder同樣重現，分類為既存／獨立非B1失敗；本change原focused與broad regression曾通過該範圍，因此不構成本visible-body gate新增回歸。
- 7項skip全屬已移除的舊`assets/sample_dxf/Y29_test.dxf` fixture；目前核准的Y29第一層／Y1A正式案例在同一輪已進入辨識主體並通過。新版Y05在B1正式GUI驗收仍維持60支H300 formal CornerBrace，且本輪current Y05 ownership／occluded regression皆通過。
- 五份delta specs已語意同步至main specs；同步保留後續tolerant R2近似重畫代表契約，並移除舊逐缺口／雙軌50% automatic eligibility。`openspec validate --specs`為79/79通過。
- 舊paired performance的Y05 `-36.0%`只適用於報告記錄的fixture hash與當時counterfactual。新版正式DXF及B1候選增量下沒有可比before／after量測；本輪`8261.883 s`是混合regression suite，不能解讀為gate效能，因此現行完整wall-time效能結論為inconclusive。

## Issues

### CRITICAL

無。

### WARNING

現行repository仍有上述既存elevation-restore失敗，且舊Y29 duplicate-Waler fixture已移除；兩者均非本change新增回歸，也不改變本change的implementation verification。現行完整wall-time效能保持inconclusive。

### SUGGESTION

無。Y29的paired時間沒有收益，因其156個Bodies全部admitted；這是fixture特性，不是未完成項目。

## Final assessment

本change的implementation、focused／frozen regression、現行直接回歸及main-spec同步均已完成；沒有本change新增回歸，具備archive條件。封存時必須保留既存非本change失敗、舊Y29 fixture skip及現行效能inconclusive限制。
