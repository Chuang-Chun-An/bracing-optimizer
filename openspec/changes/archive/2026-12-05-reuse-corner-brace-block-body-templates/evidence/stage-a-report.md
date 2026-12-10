# Stage A：實作前基線與模板反事實

## 閱讀導航

- **P0 現在必讀**：結果、限制及下階段。完整 gate 由 `tmp/block_body_templates/stage-a-summary.json` 重新計算。
- **P1 實作前閱讀**：[檢核矩陣](stage-a-audit-matrix.md)、[D3/D4/D6](../design.md)、[T1–T7](../specs/dxf-corner-brace-block-body-template/spec.md)。
- **P2 需要時再讀**：`tmp/block_body_templates/` 的 Python harness、逐 root gzip ledger、各樣本 World／Review／projection 與實作前 source snapshot。

## 結果

實作前 revision 為 `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`；dirty workspace 的實際內容以 `before/manifest.json` 的 692 個 hashes 與 `source-snapshot.zip` 固定，不能只憑 Git revision 重建。DXF、assets、原測試、main specs、golden、saved corpus 及核准 reference 未修改。正式 Windows GUI 環境使用專案 `.venv`、Tcl/Tk 8.6.13、win32 desktop，可建立及銷毀 Tk root；正確的 Tcl 路徑僅設於測試程序環境。

| 核准樣本 | Formal | Structured Body | 基線證據 |
|---|---:|---:|---|
| Y05 第三層 | 76 | 602 | `before/y05-third/` |
| Y29 第一層 | 74 | 227 | `before/y29-first/` |
| Y1A | 52 | 156 | `before/y1a/` |
| Y05 第一層 | 65 | 74 | `before/y05-first/` |

Y05 新保存的完整 World、Review、projection 與前次 `tmp/corner_brace_e2e_20261204/normal-01/` 逐欄相同，包括私有 guard。每份樣本都有完整 root 分組／排名／Ownership ledger 及原始 replay inputs。單次保存時間不是五組正式效能驗收，也不代表新版加速。

隔離輸入的 76 個頂層實例實際共用 8 個定義，均為完整 140 個 LINE leaves、單位正縮放、標準 extrusion；逐 leaf／path 與目前定義矩陣計算出的 WCS bits 全部相同。8 個原型均由原順序的首個合格、單一已證明單位及唯一 active winner 建立，非按 handle 排序挑選。

| 原型 root | 定義尾碼 | 本次後續實例 |
|---|---|---:|
| 15A5 | 1889148 | 1 |
| 1635 | 892940 | 29 |
| 16C5 | 892991 | 29 |
| 178D | 1889149 | 1 |
| 181D | 892920 | 3 |
| 18AD | 892995 | 3 |
| 1941 | 1886570 | 1 |
| 19D1 | 1886569 | 1 |

以上是實際此次原型與命中候選數，不能當成未來任何 operation 的資格名單。完整逐支來源索引、實際 supports／pieces、當地 admission、Terminal、Ownership、candidate、關係及原始對照保存在 `counterfactual/ledger.json.gz` 與各 root 檔案。

68 個後續實例的 selected leaf 均可唯一對回當前來源，各原 finite carrier 的每一個 atom 均有實際 selected leaf 覆蓋。各支仍用自己的全來源圖；68／68 當地 admission／最終有限工程 gate 通過，Waler／Strut 身分相同。Ownership component status／reasons、retained winner 數量及 suppression 狀態沒有變化；完整 outlines／Terminal 差異另保存在逐支 ledger，不宣稱全部內部表示相同。

最大差異如下，未對 gate 加 epsilon：

| 量測 | 最大絕對差（mm） | 核准上限（mm） |
|---|---:|---:|
| Width | 0.4597798341710586 | 0.5 |
| 中心軸橫向偏移 | 0.22988991707495643 | 0.5 |
| 角色配對接點位移 | 0.3251134385818659 | 0.5 |
| 正式 Waler–Strut span | 0.45977983414923074 | 0.5 |
| 本體有限範圍長度差 | 11.999999999991587 | 12.0 |

另以全部 76 個原選中 Body 重放原工程 helpers，76／76 formal gate 通過、admission 逐欄相同、完整 Ownership assessment 逐欄相同，證明隔離 harness 可重現舊路徑。

## 結構檢核與負例

`audit_probe.py` 對 supplied certificate 獨立驗證 raw／exact union／atoms／endpoint trace／relations／rank／direct aliases／所有 alternatives／raw projections／style／scope。76 個真實 root 加 7 個 corruption 及 1 個正 gap 捨入反例，共 84 項通過。Audit 期間把 projection producer 換成拋錯函式，確定未重新呼叫 producer；不是使用生產 safe flag 或略過結構檢查。

`live_negative_controls.py` 另外以實際 live owner、當前 bundle 與完整原 core 驗證 foreign owner／token、不同 fingerprint、pending context、未註冊 cut、偽造 computation cut 及 closed owner，共 8 項。現有 tolerant-support／operation-provenance 47 tests 全過。這些不取代 Stage B 尚未實作的 holder／依賴漂移／close／abort 測試。

## 已固定的既存測試問題

在 production／tests 尚未修改前，額外跑 tolerant-activation＋provenance-reuse 共 19 tests，原 log 為 `original-activation-controls.txt`：3 failures、4 errors。四個 errors 在 deferred activation 前直接讀取空的 `route.views`；另有 terminal fault injection／atomicity 及 zero-body timing assertions 失敗。保留原輸出及 return code，不把它們算通過，也不把這些既存結果歸因本 change。

現有 `candidates(..., _roles=None)` 只保存 deferred state，與這些舊測試預期的立即 Ownership/view 時點不符。已另用目前合法的 low-level 完整有限計算與 live owner/cut 負例驗證實際檢查，不藉刪測試或修改 product timing 繞過。實作後必須逐筆再分類，不能用「既存」二字豁免新的變化；若 focused gate 無法滿足，仍須回報阻擋，不能聲稱完整驗證完成。

## Delta mapping 與下階段

| 規格 | 本次前置證據 |
|---|---|
| T1/T2、body G1/G2 | 實際定義／140 leaves／原順序／單一單位與 winner；metadata ledger |
| T3、scope R1、core R1/R5 | 獨立 audit 原型、corruption／正 gap 反例、live negative controls、原 bits 與 692-file manifest |
| T4/T5、core R4、visible R3 | 當前 source binding／完整 finite coverage、68 組當地工程與完整 graph Ownership、76 組原路徑 control |
| T6、body G4/G5、visible R7/R9 | 原完整 602 Body ledger 保留為 Before；新模板只記實際 Body，不捏造未列舉候選；原人工／高程／來源資料固定 |
| T7 | 每個幾何差異與角色身分逐筆比較；效能尚未實作及驗收 |

下一階段只先完成 root-local evidence holder 與獨立 audit 接線，仍不開啟模板路由。Stage B 須證明只重用結構事實時完整 76 formal／602 Body／World／Review 語意不變，再進行 C/D。此報告不是 implementation verification，沒有 Apply 完成、sync 或 archive。
