# Planning consistency review

## 閱讀導航

- **P0 現在必讀（3 項）**：「審查結論」「一致性對照」「本輪授權邊界」。
- **P1 實作前閱讀**：[proposal](proposal.md)「決策狀態」、[design](design.md) D1～D6、[delta spec](specs/dxf-review-layer-visibility/spec.md) F1～F7、[tasks](tasks.md) Phase 1～6。
- **P2 需要時再讀**：[白箱證據](evidence/analysis.md) 兩份矩陣／時序／量測、原始 JSON／測試日誌及 [scope integrity](evidence/integrity.json)。歷史 Pan／Selection 設計與非 scope specs 可先跳過。

## 審查結論

Planning PASS。四份標準 artifacts 完整，唯一 delta 對應 proposal 的 `dxf-review-layer-visibility`，含7個新增 requirements／18個 scenarios；20個 implementation tasks 全部未勾選。`openspec validate optimize-dxf-preview-visibility-refresh --strict` 通過。此結果是規劃完整與一致，**不是 proposed Strategy A 已實作或效能達標**。

Role 與 Elevation 各自採 Strategy A，限原本已確定 FULL 的路徑；既有 non-prepared partial-layer 路徑保留。兩個新增 visibility-local gates 各自關閉。無待決產品問題或產品 Blocking；實作 gate、failure／race 行為與節省延遲仍需按 tasks 驗證。

## 一致性對照

| 主題 | Proposal 決定 | Design／Evidence | Delta | Tasks | 結果 |
| --- | --- | --- | --- | --- | --- |
| Role 結果／兩組 Waler | 正常 FULL 等價、truth 不變 | D1 Role、D4；Role matrix | F1 | 1.1、2.4、3.1 | PASS |
| Elevation／source ownership | 整數讀值與最小例外保留 | D1 Elevation、D4；Elevation matrix | F2 | 1.1、2.4、4.1 | PASS |
| FULL 前去重 | 只省將刪除項目的無貢獻工作 | D2；1,115 pre-FULL writes／後續 clear | F3 | 2.3 | PASS |
| 等待期間互動 | 不用 stale hits，不重算全部集合 | D3；member gap／lazy error 風險 | F4 | 1.2、2.1、2.2 | PASS |
| 一般場景不加 FULL | 保留原 partial layer | D2 真正有效 dirty 分流 | F5 一般場景 scenario | 2.3、3.1、4.1 | PASS |
| V1／V2／V3 | 不因 native 存在放行 local | D1／D5；states／flags／membership 反例 | F5 | Phase 3／4 | PASS |
| Focus／selection／tools | 最小既有例外，不新增身分 | D4；30次 synthetic reference | F1／F2／F4 | 1.1、2.1、5.2 | PASS |
| Pan／prepared mask | 原中斷／target／參數及 B2 不變 | D5；outside-mask 與 guard ownership | F6 | 5.1、5.2、5.4 | PASS |
| Hidden／failure／replacement | 原延後／清理，不搶焦點 | D3／D5 | F4／F6 | 5.3 | PASS |
| Outline／exclusion | 範圍外，只保護共用 helper | D2／D4；來源顯示測試 | F3 | 2.5 | PASS |
| 效能 | 不承諾 <50ms／0 FULL | D6；當前與歷史分開，inclusive 不相加 | F7 | 1.3、6.1 | PASS |
| 架構／資料隔離 | Presentation、小範圍 dialog 協調 | Architecture Alignment；原 truth 不複製 | F1～F7 | 6.2、6.3、6.4 | PASS |

### 審查中已處理的歧義

1. Strategy A 不能解讀為所有一般場景強制 FULL。proposal、D2、F5 與 Phase 2／3／4 已一致要求按既有排程結果分流。
2. Phase 3／4 不得成為尚無證據的 local implementation tasks；已改為「各自 gate 關閉的驗證與記錄」，要 B／C 必須先更新 planning／review。
3. Class V1～V3 與 requirements 引用代號分開：需求用 F1～F7，避免把「V1 內容」誤解為規格章節。
4. 測試不存在的模組名稱已更正，保留原失敗日誌及更正後結果，不把載入失敗寫為產品 failure，也不把它隱藏為成功。
5. 四份 artifact 的完成狀態只代表 planning 文件存在，tasks 的20個實作 checkbox 仍全未勾。

## Read-only 基線驗證

| 檢查 | 結果 | 證據與限制 |
| --- | --- | --- |
| Y1A observational probe | 32 samples，callback errors=0，正式 state／selection／focus／viewport 保留 | [current-baseline.json](evidence/current-baseline.json)；16低干擾＋16診斷，不混估 p95 |
| Synthetic normal FULL reference | 30／30 比對通過，非空 error／跨高程／候選／pending／外部遮罩 | [synthetic-baseline.json](evidence/synthetic-baseline.json)；非大型 DXF 效能保證 |
| 更正後近端 visibility／elevation／GUI／prepared／local／layout 六模組 | 205 tests，unittest OK | [current-focused-corrected.log](evidence/current-focused-corrected.log)；143.543s，PowerShell 把 unittest stderr 包裝成 NativeCommandError，日誌 test runner 結論仍為 OK |
| Interaction 與四項 source-display 既有案例 | 21 tests，OK，process returncode=0 | [current-source-interaction.log](evidence/current-source-interaction.log)、[arguments／returncode](evidence/source-interaction-run.json) |
| Strict validation | PASS | `openspec validate optimize-dxf-preview-visibility-refresh --strict` |
| Artifact dependencies／status | 4／4 planning complete | proposal、specs、design、tasks 皆存在；不是 apply 完成 |
| Scope hash comparison | 1,325／1,325 protected files 相同，新增／遺失／改動皆0 | [integrity.json](evidence/integrity.json)，含 production、tests、docs、main specs、其他 active／archive changes與主要根目錄檔案 |

第一次 test command 的不存在模組載入錯誤另存 [current-focused.log](evidence/current-focused.log)，更正後整組重跑。總計報告更正後205＋補充21＝226個成功執行的測試案例；不把初次重複執行額外算成覆蓋。本輪未跑全 repository regression 或 Solver tests，因未改產品或 Solver；完整 implementation regression 已列 Phase 6。

## 使用者要求的23項回報索引

| 項次 | 回報內容 | 結論／文件 |
| --- | --- | --- |
| 1 | Change ID | `optimize-dxf-preview-visibility-refresh` |
| 2 | Role eligibility matrix | evidence「Role eligibility matrix」，18類完整列出 |
| 3 | Elevation eligibility matrix | evidence「Elevation eligibility matrix」，獨立18類 |
| 4 | Role 完整時序 | evidence「目前時序／Role 完整時序」 |
| 5 | Elevation 完整時序 | evidence「目前時序／Elevation 完整時序」 |
| 6 | pre-FULL duplicate-work | 每次前段1,115 writes，source visibility兩次；FULL後再套1,127，old IDs全刪 |
| 7 | Focus contract | D4／兩份矩陣；focus source、focus member、selected 與 unresolved 分開 |
| 8 | Member hits | handler gap仍舊；filter-hidden member可能缺 native／prepared geometry，FULL恢復 |
| 9 | Error-source hits | filter／focus stamp失效，最終正常rebuild保留；pending中不可lazy認證舊畫面 |
| 10 | Candidate／pending | candidate依store／mode，pending即時計算；base hidden不取消合法工具例外 |
| 11 | Prepared fact validity | facts僅被觀察幾何；states含舊filter，flags只視域，error僅布林證明 |
| 12 | Role Strategy | A，B／C不採用 |
| 13 | Elevation Strategy | A，獨立gate，B／C不採用 |
| 14 | 相同／不同理由 | 均缺整體local證據；Elevation另有source ownership／union／association語意 |
| 15 | 仍需FULL | 原M2／已合併FULL／最新Pan target要求／V3或未知資格；一般partial不加FULL |
| 16 | Requirements | delta F1～F7 |
| 17 | Scenarios | 18項，含等待點擊、missing native、general partial、Pan、hidden／failure邊界 |
| 18 | Tasks phases | 6 phases／20未勾選tasks；3／4為各自關閉gate驗證 |
| 19 | 預期production modules | 主要`dxf_import/dialog.py`；其他preview模組沿用，無本輪修改 |
| 20 | Strict validation | PASS |
| 21 | Planning consistency | 本文件，PASS |
| 22 | 產品Blocking | 無；實作安全與量測仍待驗證，不冒稱已完成 |
| 23 | 無apply／無禁止修改 | 見下節及integrity比較 |

## 本輪授權邊界

只建立此新 change 的 metadata、proposal／design／delta／tasks、read-only probe／reports／logs。未執行 apply、未勾 implementation tasks、未改 production／tests／main specs／長期 docs／其他 active 或 archive changes，未 sync、未 archive、未做 Git state-changing operations，也未改 Domain／Solver／recognition／schema／persistence。

使用者已明確要求「Planning 完成後停止，等 review」；本輪在此停止。實作須等新的明確授權，不能把 CLI 顯示的 apply next-step 當作授權。
