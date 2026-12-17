# Tasks：人工修補後的角撐保留設計分區

## 實作前閱讀

- 第 1 組前：proposal「現況與目標」；design D3；spec scenario「改指派」「新角撐」「其他角色不接受」。
- 第 2 組前：design D1、D2、D4；spec scenario「留在原分區」「對應衝突時不猜」「舊高程模式結果不變」。
- 第 3 組前：design D5；spec scenario「存檔重開後結果不變」；`tmp/design-v2-corner-repair_20261216/probe_y05_e2e.py`。

## 1. 分區設定接受角撐修補身分

- [x] 1.1 修改 `dxf_import/design_zones.py:_validate_source_role`：角撐角色接受 `["corner_brace", {非空 dict}]` 格式，其他角色與其他格式照舊。驗證：新增測試，角撐修補 key 可建立 `ReviewDesignState`；`strut` 等角色用同格式仍拋「來源身分與構件種類不符」。
- [x] 1.2 執行 focused：`python -m tools.verify --tier focused --change bind-design-zones-through-corner-brace-repair --workers 6 test_dxf_review_design_zones test_dxf_member_design`，結束碼 0。

## 2. 修補指令產生身分對應

- [x] 2.1 修改 `dxf_import/corner_brace_repair.py:apply_corner_brace_repair`：已辨識目標時依 design D1 條件加入 `(old_key, new_key)` 到 `source_elevation_bindings`；辨識失敗來源不加。驗證：測試修補後 result 含唯一一筆對應；辨識失敗來源修補後不含。
- [x] 2.2 新增衝突測試：預先放入指向其他身分的對應，修補後不新增、不改寫既有對應，角撐維持需處理顯示。
- [x] 2.3 新增第二版整合測試（沿用 `CornerBraceRepairWorkflowTests` 的修補資料，加 v2 分區 Z = -3500）：修補後 Review 高程 -3500、屬 Z、設計清單無「來源失效」項目、設定中的 key 仍是修補前身分；改指派到 Z2 後高程照 Z2。
- [x] 2.4 舊高程模式回歸：執行 `test_dxf_member_elevations`（含 `ElevationReplayTests`）與 `test_dxf_corner_brace_repair`，結束碼 0；若任何 assertion 需修改，停止並依 AGENTS §7.2 Level 2 處理。

## 3. 存檔重開端到端

- [x] 3.1 把 Y05 第一層「修補 → 存檔 → 重開」流程寫成測試（可標為慢速測試，依 repo 慣例）：重開後 CB1 屬 DZ1、高程 0、已連接，無 `CORNER_BRACE_CONNECTION_INVALID`、`ELEVATION_RELATION_REQUIRES_REVIEW`，`pending_manual_overrides` 不含 CB1。
- [x] 3.2 由辨識失敗來源建立新角撐 → 指派分區 → 存檔重開，仍屬該分區（可用小型資料）。

## 4. 驗證與文件

- [x] 4.1 `python -m tools.verify --tier boundary --change bind-design-zones-through-corner-brace-repair`，結束碼 0。
- [ ] 4.2 `python -m tools.verify --tier full --clean --change bind-design-zones-through-corner-brace-repair --workers 6`，結束碼 0（已知失敗依 `docs/KNOWN_FAILING_TESTS.md`）。
- [x] 4.3 跨模型審查（Codex，read-only），紀錄 `tmp/bind-design-zones-through-corner-brace-repair/review_N.md`，逐條判定。
- [x] 4.3a 依 review_1 修正：再次修補時別名改指向新身分，不形成鏈結（含 importer 別名）；spec／design 改正「對應沿用既有高程來源綁定保存」；補測試（存檔別名與載入驗證、再次修補、Y05 重開後再修補 → 改指派同高程分區 → 存檔重開）。
- [ ] 4.4 撰寫 `verification.md`：各 scenario 對應測試、範例圖比較、相容性說明、已知限制。
- [ ] 4.5 若長期文件描述了修補後分區行為，更新 `docs/WORKFLOW.md` 或 `docs/DOMAIN.md` 對應段落；沒有則在 verification.md 註明不需更新。
- [ ] 4.6 OpenSpec 實作驗證（openspec-verify-change），無 CRITICAL。
