# 正式封存紀錄：optimize-dxf-preview-visibility-refresh

## 閱讀導航

- **P0 現在必讀（2 項）**：本文「封存決策與正式 baseline」「回歸狀態」。既有 failure 仍未解決。
- **P1 實作前閱讀**：[main spec](../../../specs/dxf-review-layer-visibility/spec.md) 的 F1～F7；本 change 已停止實作，Role／Elevation local gate 各自保持 closed。
- **P2 需要時再讀**：本文同步對照、[封存後檢查](evidence/archive/post-archive-checks.json)、[效能報告](performance-report.md)、[Apply 驗證](verification.md) 與原始 evidence。可先跳過歷史 probe 與 before snapshots。

## 封存決策與正式 baseline

- 日期：**2026-11-16（Asia/Taipei）**。
- Archive：`openspec/changes/archive/2026-11-16-optimize-dxf-preview-visibility-refresh/`。
- Schema：`spec-driven`；原 `.openspec.yaml` 完整保留，active change 已移除。
- 使用者已明確核准本 change 收尾；20/20 tasks、7/7 requirements、18/18 scenarios 的實作與驗證證據成立，沒有本 change 產品 Blocking，未觀察到本 change 引入的 correctness regression。
- 本封存後版本及同步的 main spec 作為正式 baseline；指紋見 [formal-baseline.json](evidence/archive/formal-baseline.json)。baseline 明確保留既有 diagnostic inventory failure，不能解讀為 repository 全綠。
- Role／Elevation 都採 Strategy A；兩個 local gate 均 closed。本次只做 spec sync、archive 與文件／結構驗證；沒有再改 production／tests、執行產品測試、擴大效能範圍或建立下一個 change。

`verification.md`、`tasks.md` 結尾及 `evidence/apply/verification-checks.json` 保留 Apply 當時尚待使用者 review／archive 決策的歷史狀態，未回寫成當時已核准。本次明確授權解除的是封存決策待定，不是把 W1 修正或接受為正確行為；最新封存狀態以本文及封存後檢查為準。

## Main spec 同步對照

唯一同步 capability：[`dxf-review-layer-visibility`](../../../specs/dxf-review-layer-visibility/spec.md)。

原有 **18 requirements／89 scenarios** 全文保留；新增 **7 requirements／18 scenarios**，同步後共 **25 requirements／107 scenarios**。新增 requirement block 與 delta 全文一致，所有 requirement 名稱及各 requirement 內的 scenario 名稱均無重複。詳見 [spec-sync-check.json](evidence/archive/spec-sync-check.json)，其中逐一保存 18 個 scenario 名稱及對應 F 編號。

| 編號 | 同步的完整契約 | Scenarios |
| --- | --- | --- |
| F1 | Role 切換後圖面、來源／構件／標籤、hits、focus、selection 與工具提示等價於正常 FULL；第一／第二層 Waler 獨立；batch／no-op 不改原契約 | 3/3 |
| F2 | Elevation all／exact／unset、integer mm equality、真實 0 與 unset 區分、shared-source union、qualified source priority、selected／focus minimum exception；association 各自通過 eligibility | 3/3 |
| F3 | 已需 FULL 時不先整批修改即將刪除的舊 scene；保留新 scene 的正常最終投影、必要安全失效及原外框共用入口 | 2/2 |
| F4 | pending 時禁止 stale member／error／candidate／pending evidence；安全時先 flush 最新必要畫面再依原優先序操作，否則當次 no-op；保留 selection／pending／tool draft，不建立巢狀事件迴圈 | 2/2 |
| F5 | Role 與 Elevation 各自證明 native coverage／membership／eligibility／exceptions／hits；缺少 member／label／hit evidence 保留 FULL；local gate 均 closed，一般 non-FULL 原路徑保留 | 3/3 |
| F6 | active／final Pan 原中斷、合併與 latest-target 規則；filter FULL 後 immediate Pan 不多一次 preparation FULL，release final FULL 保留；hidden／replacement／destroy 不認證 stale scene，DesignZone annotation dormant | 3/3 |
| F7 | 分層成本、配對樣本、正常 FULL reference、剩餘延遲及限制完整揭露，不以 FULL=0 或固定低於 50 ms 宣稱成功 | 2/2 |

同步是 archive workflow 內完成的直接合併；確認每條 delta 已存在且全文一致、main specs 驗證通過後，才以 `openspec archive optimize-dxf-preview-visibility-refresh --skip-specs --yes --json` 移動。該命令的 `specsUpdated: false` 表示 CLI 沒有第二次套用已同步的 delta，不代表本次略過同步。

## 效能實作結果及限制

| 指標 | Before → After |
| --- | --- |
| pre-FULL itemconfigure | 約 1,115～1,118 → 0 |
| source visibility calls | 2 → 1 |
| 每次必要 FULL count | 仍為 1 |
| Role total median | 198.98 → 139.57 ms；單批觀察下降約 29.9% |
| Elevation total median | 211.11 → 156.53 ms；單批觀察下降約 25.9% |

限制全部保留：**單機 Y1A、Python 3.12.6、Tk 8.6.13、Canvas 1000×600、單批 before→after、未做隨機順序控制、每方向／context 樣本有限**。不估 p95，不宣稱 FPS，不承諾低於 50 ms。**FULL renderer 本身未被優化**。total 包含原 probe 的 gap observation／Tk drain，不是螢幕呈現時間或固定百分比保證。

[performance-report.md](performance-report.md)、配對原始樣本、失敗／fallback 記錄及 Pan 分階段數據皆以原 SHA-256 保留，沒有刪除較慢樣本或限制。

## 回歸狀態

**本 change 未觀察到新增 regression；相關回歸 371 個案例中 370 通過，另有 1 項 Apply 前已存在且與本 change 無關的 diagnostic inventory failure，另行追蹤。**

完整統計：**371 case executions，370 passed、1 failed、0 skipped**。`final-regression-corrected.log` 為 369 案例（368 passed、1 failed）；另有 `coalesced-formal.log` 的 2 個補充案例通過。封存本輪沒有重跑成全綠，也沒有變更既有失敗狀態。

唯一 failure：`ReviewProjectionTests.test_diagnostic_code_inventory_has_one_explicit_description_source`；額外 producer token：`WALER_CONTACT_GEOMETRY_POLICY`。

- [原 Apply-before manifest](evidence/apply/before-manifest.json)、[原 baseline 檢查](evidence/apply/diagnostic-baseline-check.json) 及 [封存後 SHA-256 對照](evidence/archive/diagnostic-sha256-after-archive.json) 完整保留；測試、catalogue 所在 `validation.py` 及所有 producer source 的 Apply 前／封存前／封存後 SHA-256 相同。`dialog.py` 不在該 test 的 producer paths。
- 本輪沒有修改 policy 常數、`waler_contact_face.py`、catalogue、recognition、scanner、assertion 或 ignore list；沒有新增 ignore、登錄該常數為診斷碼、刪除常數、修改掃描規則或 skip／xfail 測試。
- 該 failure **未修正，亦未接受為正確行為**。究竟是非診斷 policy constant 被誤判，還是真正缺少 catalogue 描述的 diagnostic code，仍需另行確認；此處不作判定或建立後續 change。

## 封存前後驗證

| 驗證 | 實際結果／證據 |
| --- | --- |
| 封存前 change strict | `openspec validate optimize-dxf-preview-visibility-refresh --strict` 通過；[log](evidence/archive/change-strict-before-archive.log) |
| 封存前 main specs strict | `openspec validate --specs --strict --json`：74/74 通過；[結果](evidence/archive/main-specs-before-archive.json) |
| 封存後 main specs strict | 同一命令：74/74 通過；[結果](evidence/archive/main-specs-after-archive.json) |
| 封存後 archived tasks | `openspec validate --archived --strict --json`：121/121 通過，包含本 archive；此 CLI 檢查的是 archived tasks 完整性；[結果](evidence/archive/archives-after-archive.json) |
| Requirement／scenario | F1～F7 全文一致、18/18 scenarios 完整，既有 18 requirements／89 scenarios 完整保留，無遺漏或重複 |
| Tasks | 20/20 complete、0 incomplete；未改任何原 checkbox，`tasks.md` SHA-256 保持一致 |
| 封存結構與原件 | 日期路徑、schema metadata、四項 planning artifacts、delta／驗證／效能及 evidence 齊全；active 路徑已移除，原 66 個檔案逐一 SHA-256 相同，包含已 strict-validated 的 delta |
| Production／tests | 201 個 production 檔案、254 個 tests 路徑與本輪封存前雜湊完全一致，無再次修改／遺失／新增 |
| Diff 範圍 | 1,357 個受保護路徑中只有 main spec 與 development history 兩份授權文件修改；另為本 change 移動及新增封存紀錄／證據；無非預期 diff，其他 change 未動 |
| 開發歷程 | 專案 updater 回報 `updated`；只新增一筆 managed entry，其他歷史文字完整保留；[結果](evidence/archive/history-update.json) |

現行 authored Markdown 連結完整。`evidence/apply/before/docs/WORKFLOW.md` 是未附整份 repository 的歷史原件快照，其四個外部相對引用仍保留原內容；沒有為修連結改寫該 evidence。這些引用在封存前的快照中即不存在，與 archive 移動無關。

封存驗證證據與正式指紋位於 `evidence/archive/`。本 change 到此停止；不開 Role／Elevation local gate，不再優化 FULL renderer、Source Outline、source exclusion、Pan、wheel／resize、Resume，不修改 qualification／guard、不重開 D8～D11、不建立 native extension，也不處理 diagnostic inventory 問題。
