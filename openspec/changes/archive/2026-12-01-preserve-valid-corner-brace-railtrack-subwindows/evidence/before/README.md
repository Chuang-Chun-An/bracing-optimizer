# B1 實作前 Y05 H1 基線

- 正式資料：`assets/sample_dxf/Y05第三層支撐平面圖.dxf`
- SHA-256：`92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`
- Fresh trace SHA-256：`e569bdd003bbe62a5f1262d25db1b3c22487f282a09a9d72531fa61989069aba`
- H350 roots：16；原 RailTracks：341；原 pairs：3,476。
- H1 roots：181D、18AD、15A5、19D1、18B1、18AF、19D5、19D7。

2026-11-28 以現行 production `build_corner_brace_rail_tracks()` 重新執行
`tmp/y05-corner-brace-root-cause-20261127/diagnose_h1_windows.py`，結果為：

- 8/8 roots 的兩條 outer sources 都存在於原始 geometry。
- 8/8 roots 恰有一側 outer source 沒有出現在任何 RailTrack。
- 8/8 roots 中，包含 missing outer source 的 first-endpoint maximal window 都在完整有限端點驗證時失敗。
- 第一類完整 spread 為 `25.000000000003638` 至 `25.000000000010914 mm`；第二類因約 `1.77864366231°`、長約 `664.256 mm` 的斜線擴為約 `45.6173157302 mm`。
- 合法 singleton／較小子視窗在完整驗證前已被 invalid superset 的 maximality 刪除。

證據檔：

- `y05-h350-h1-window-diagnostics.json`：每個root的missing source、first-point span、full-endpoint span、representative、members及原Track命中。
- `y05-h350-expected-pair-summary.csv`：outer sources、outer Track counts、outer cross-pair及直接原因。
- `y05-h350-position-ledger.csv`：原raw fragments、physical supports、Tracks、pairs、Bodies、formal及第一失敗階段。
- `y05-root-cause-integrity.json`：正式資料／trace hashes及全體分類完整性。

本基線只複製既有read-only investigation輸出；未修改DXF、fixture、golden、production或tests。
