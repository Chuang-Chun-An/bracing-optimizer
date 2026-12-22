# 正式 suite 剩餘失敗：獨立證據覆核

## 閱讀導航

- **P0 現在必讀**：下方結論與兩個非 exact 控制；本文件只覆核既有證據，沒有重跑測試或修改 production／tests。
- **P1 驗證時閱讀**：[逐 block JSON](independent-triage-review.json)、[正式 suite summary](tests/full-suite-formal-summary.json)、[14 方法 B2-off 控制](tests/remaining-pre-b2-control-summary.json)及 [isolation](tests/remaining-pre-b2-control-isolation.json)。
- **P2 需要時再讀**：[初始嚴格比較](tests/formal-suite-triage/remaining-failures-comparison.csv)、[W3 個別覆核](independent-w3-control-review.md)、[Replay oracle 契約覆核](replay-oracle-contract-review.md)。初始 CSV 是保守篩查，並非最終分類結論。

## 結論

逐項覆核正式 suite 的 41 個 failure／error blocks，沒有仍缺證的 block，也沒有已確認 B2 新增回歸：**A 0、B 38、C 2、D 1**；以不重複方法計為 **B 31、C 2、D 1**。這不表示完整 suite 全綠。原始結果仍是 4302 tests：4217 passed、24 failure methods、10 error methods、51 skipped；原始日誌有 31 failure blocks 及 10 error blocks。

14 個剩餘方法控制共 21 blocks，其中 **19 個完整 traceback 與正式 suite exact**。比較只將 test／完整 subtest identity 的可選 `tests.` 前綴正規化，並將 CSV 的相對 subtest 後綴展開；不修改失敗 payload。既有 ownership 控制再提供 4 個完整 exact blocks，W3 控制提供 1 個，合計 **24 個**有本輪 B2-off 完整 traceback exact 的原始 blocks。其餘歷史匹配逐筆保留原文件、首錯點與完整 exception 證據；不是只憑 test ID 判定。

四個 tolerant activation errors 的 operation `__exit__` 首錯行從 81 移至 86，現場 B2-off 控制保留相同完整 traceback；不以行數差異推論工程行為改變。Normalization、atomic failure 與 Y1A 方法的部分初始差異還包含舊 PowerShell 換行及函式名稱截斷；本輪完整 exact 控制已補足。Y29 W3 已另外驗證完整首錯與 assertion payload exact，且實際控制為 40 個 canonical roots 各 2 calls、合計 80 calls；排除／還原階段仍走原有 legacy 安全路徑。

## 兩個不能聲稱完整控制 payload exact 的案例

1. **Sample asset allowlist（C）**：兩次失敗的集合 repr 順序不同，不能比較截斷 repr 來宣稱 exact。另直接核對 `tests/test_dxf_assets.py:49`～`:57` 的第一 assertion：預期 5 個檔案、實際 7 個；缺 `Y29_test.dxf`，多兩個 `.dxf.bak` 及 `第四層支撐平面圖.dxf`。目前 7 個實體檔案的集合與 SHA256 均符合固定 Before manifest；測試及 allowlist 模組也與 Before hash 完全相同。該 assertion 在讀取 DXF、呼叫 recognizer 之前失敗，B2 selection calls 為 0。這是原有資料環境／allowlist 差異，本輪沒有修改資產。
2. **Narrow detail GUI（B）**：正式 suite 與 archive 都在 `tests/test_support_jack_settings_gui.py:154` 失敗，完整第一 exception 同為 `AssertionError: 509 not less than or equal to 458`。初始 parser 將其後 8 行 solver stdout 併入舊 exception tail，造成保守的不同判定。本輪 isolated B2-off 控制通過這個 assertion，改在 `:166` 的 widget mapping 失敗；因此**不能說隔離控制與正式 suite 完整 payload exact**。但原始首錯及 exception 已有精確歷史證據，測試及 `main.py` 的 SHA256 都與 Before 完全相同，fixture 只載入工程資料並操作 Tk strut detail／Jack summary／scroll widgets，沒有 DXF 載入；B2 selection calls 為 0。這支持既存獨立 GUI layout 問題分類，不把控制中的另一個 assertion 假裝成同一失敗。

另一個 C 類是第四層資產要求不存在的 `ES-DW` 圖層；B2-off 首錯及完整 traceback exact，發生於轉換前的圖層檢查。D 類只有舊 Replay oracle 將所有名稱含 disposition 的 runtime 欄位一概禁止；已用更精確的型別、原 Replay tuple 遞迴隔離及真實 serializer 無洩漏斷言取代，整個 ReplaySubjectIsolationTests 17／17 通過。這不是刪除安全驗證，也沒有為該 oracle 修改產品行為。

## 邊界與閉合意見

目前證據足以支持 Stage G 完整 suite 分類工作閉合，前提是正式 triage 將上述每項證據及兩個 non-exact 控制限制保留。正式 suite 是 G4 metadata 增量前的載入快照；最新 metadata 另由 focused、boundary、Replay 及完整 Y05 exact projection 驗證，不能把兩個快照混稱為同一次全套重跑。這份獨立覆核不代替 performance 結論、最終 strict validation 或 tasks 勾選；沒有據此宣稱 suite 全綠或任何效能提升。
