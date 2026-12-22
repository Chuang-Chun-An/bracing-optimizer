# Current official DXF baseline review

## 閱讀導航

- **現在必讀（P0）**：讀「核准基線」、「共同 76 roots 對照」及「目前阻擋」；它們說明哪些 drift 已閉環、哪些仍不能接受。
- **實作前閱讀（P1）**：若要處理阻擋，讀 `gate-corner-brace-by-visible-body-length` design 的 D1、D4，以及本 change `tasks.md` 的 6.2、6.3。
- **需要時再讀（P2）**：60 支 H300 的逐筆位置證據見 `y05-contact-position-verification.json`；舊 H350 根因資料只作歷史比較，不是新版正式 oracle。

## 核准基線

使用者已明確核准把目前新版 Y05／Y29 DXF 視為正式資料。Apply 沒有改寫 DXF；本輪只依現行檔案重建測試基線與修正預設 mapping。

| Source | SHA-256 | 正式 mapping／用途 |
|---|---|---|
| Y05 第三層 | `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec` | `角撐 → corner_brace`；`S-BEAM → continuous_wall` |
| Y29 第一層 | `1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63` | `ES-圍令H400x400`、`ES-圍令H350x350 → 圍令（第一層）` |

Y05 新 exact projection 位於 `tests/fixtures/corner_brace_current_y05/third-floor-baseline.json.gz`，fixture SHA-256 為 `337891be7a8b6d190e18a59d3eaa952fcffee827b8bc3cbec4d5308279bdcf82`。它固定完整 roots、Bodies、admissions、formal members、relationships、contact positions、CornerBrace diagnostics 與 Ownership debug，不只固定總數。

目前正式 Y05 結果為：76 roots、509 structured Bodies、509 admissions、60 formal H300、60 relationship assessments、60 contact positions、136 CornerBrace diagnostics及76筆 Ownership debug；diagnostics 是120筆 `CORNER_BRACE_ADMISSION_STOPPED` 與16筆 `CORNER_BRACE_BODY_UNRESOLVED`。

舊 `FullCanonicalDiagnosticOracleTests` 的149-root前提依賴把 `S-BEAM` 當角撐，已明確標示為歷史 oracle；舊 core／terminal fixtures仍由各自測試保留。正式資料改由上述76-root整體 projection 驗證，沒有降低逐欄 assertion。

## Focused tests

- Task 1.3 指定命令：62 tests，`OK (skipped=5)`；5筆 skip 都是上述歷史149-root oracle。
- Task 5.2 diagnostics命令：通過；current-source exact diagnostics、position contributors、owner、handles與ordering均由76-root projection覆蓋。
- `tests.test_dxf_input`：78 tests通過、2筆既有 skip；Y05／Y29現行預設 mapping均可匯入。
- Current Y05／Y29 focused Ownership與diagnostics組：29 tests通過、5筆歷史 skip。

## 共同 76 roots 對照

2026-11-27舊 trace與目前 trace使用相同 Y05 SHA，但 layer mapping不同：

| | 舊 trace | 目前正式 trace |
|---|---:|---:|
| Routes | 151（144 canonical＋7 legacy） | 76 canonical |
| `S-BEAM` | corner brace | continuous wall |
| 共同直接 roots | 76 | 76 |
| 舊 trace額外 routes | 75 | 0 |

對共同76 roots，以下內容76/76逐欄相同：raw fragment count、physical support count及supports、RailTrack count、pair count及reasons、raw Body count與完整Body geometry。這證明 contact-position change及新版 mapping沒有改寫這76個直接 roots 的physical-support／track／pair／Body core。

Admission的每個Body之 relationship count、admitted verdict及 rejection reasons亦保持相同；差異集中在本 change新增的contact-position evidence，以及後段何時把admitted Bodies交給Ownership。

舊 trace的22支 H350 formal不能作新版正式oracle：其中21支寬度約329–386 mm，正是既有outer-Body選錯問題；僅`19D3`一支約350.494 mm。移除`S-BEAM`角撐角色後，這些舊結果同時失去原先跨來源 downstream scope，因此不能把22→0歸因為contact-position resolver，也不能宣稱本 change修復H350。

## 16個 H350 roots

舊根因資料與目前正式資料的raw Body集合及admission verdict逐 root相同：

| Root | Raw Bodies | Admitted | 既有H350根因分類 |
|---|---:|---:|---|
| 181D | 19 | 6 | H1：expected 350 Body未形成 |
| 18AD | 17 | 4 | H1 |
| 15A5 | 19 | 6 | H1 |
| 178D | 25 | 9 | H3：expected 350 Body retained但未選 |
| 1941 | 25 | 12 | H3 |
| 19D1 | 11 | 2 | H1 |
| 19D2 | 25 | 9 | H3 |
| 19D3 | 25 | 6 | H5：expected 350 Body曾formal |
| 18B0 | 31 | 11 | H3 |
| 18B1 | 11 | 2 | H1 |
| 18AE | 25 | 12 | H3 |
| 18AF | 11 | 2 | H1 |
| 19D4 | 25 | 12 | H3 |
| 19D5 | 13 | 2 | H1 |
| 19D6 | 25 | 9 | H3 |
| 19D7 | 22 | 3 | H1 |

因此本 change沒有新增H350 RailTrack或Body-selection規則，也沒有使用handle特例。16 roots目前全部保持formal為0、completion-blocking unresolved。

## 目前阻擋

目前正式 runtime trace暴露一個不屬於contact-position規則、但會阻擋Tasks 6.2／6.3的既有phase-order問題：CornerBrace groups在Waler／Strut current facts尚未完成時先建立Ownership computation；`shadow_admissions()`之後只補admission evidence，沒有用admitted Body集合重建Ownership。例：

| Root | Provisional Bodies | Admitted Bodies | 目前Ownership computation Bodies |
|---|---:|---:|---:|
| 15A5 | 19 | 6 | 19 |
| 16C5 | 3 | 1 | 3 |
| 19D3 | 25 | 6 | 25 |

這與已成立的`gate-corner-brace-by-visible-body-length`契約衝突：stopped Body不得作host、subsidiary或competitor進入Terminal／Contour／Ownership。三個最小 synthetic tests一致重現：

- `test_closed_polyline_plate_uses_same_conservative_ownership`：4個不應進Ownership的Body被列為suppressed。
- `test_debug_projection_and_disk_pause_resume_use_current_geometry`：同樣出現4個suppressed Bodies。
- `test_exclusion_restore_and_elevation_preserve_original_subject`：restore後應有5筆structured evidence，實際只剩1筆。

這3筆在1.191秒的最小重跑中穩定失敗；沒有修改assertion。完整Task 6.3命令共158 tests、耗時359.895秒，結果為3 failures、12 skipped，其餘143 tests全部通過；12筆skip為5筆歷史149-root oracle及7筆已刪除`Y29_test.dxf`案例。

曾隔離嘗試在Importer的早期CornerBrace call直接傳入當下Waler／Strut roles：兩個suppression案例立即通過，但角撐設定高程後，早期scope facts尚未完整，formal CornerBrace被提前清空，原subject無法進入排除／還原流程。該一行實驗已撤回。這證明安全修正必須把晚期current facts、admission、filtered Ownership、candidate projection及formalization整段重接，而不是提早套用不完整member facts。這是phase orchestration改動，超出本change目前「只改Waler contact-position identity／selection」的核准設計，不能靜默吸收。

## 結論

- Tasks 1.3與5.2已閉環。
- Task 6.2尚不能完成：supports／tracks／pairs／raw Bodies已證明不變，但downstream Ownership輸入違反既有契約，不能把差異接受為contact-position差異。
- Task 6.3尚不能完成：正式資料與mapping drift已處理，剩下就是上述3筆phase-order regression。
- Task 7.1後置條件尚未成立；Architecture文字已存在，但須等6.2／6.3完成才能勾選。
