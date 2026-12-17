# 設計：人工修補後的角撐保留設計分區

## 閱讀導航

- **現在必須理解**：D1（對應由誰產生、方向）、D2（讀取沿用既有機制）、D3（驗證器放寬範圍）。
- **遇到特定模組再讀**：D4（舊高程模式）只在動到 `member_elevations.py` 或舊模式測試失敗時讀；D5（重播順序）只在 Y05 重開驗收失敗時讀。

## 方案摘要

```text
apply_corner_brace_repair（commit 與 Resume 重播共用）
  └─ 已辨識目標、old_key != new_key、無衝突
       → result.source_elevation_bindings += (old_key → new_key)

讀取（既有，不改）
  review_design_key(settings, 'corner_brace', new_key, bindings)
       → 找到 old_key 的分區歸屬
  review_design_elevations / review_design_materials / member_design_entries
       → 都經 review_design_key，自動一致
```

名詞對照：
- proposal 的「構件身分」＝ `elevation_identity(role, member)`。
- 「修補身分」＝ `json.dumps(["corner_brace", asdict(repair_provenance.subject_key)])`（`member_elevations.py:65`）。
- 「身分對應」＝ `DXFImportResult.source_elevation_bindings` 的一筆 `(source, owner)`：source 是先前持有設定的身分，owner 是目前的正式構件身分。

## 決策對照

| Decision | 影響的 Requirement／scenario | 對應 task |
|---|---|---|
| D1 修補指令產生 result 層對應 | 修補已辨識角撐後留在原分區；存檔重開後結果不變；對應衝突時不猜；辨識失敗來源不產生對應 | 2.1、2.2 |
| D2 讀取沿用 `review_design_key` | 留在原分區；改指派 | 2.3（只驗證） |
| D3 驗證器接受角撐修補身分 | 改指派；新角撐可指派；其他角色不接受 | 1.1、1.2 |
| D4 舊高程模式不受影響 | 舊高程模式結果不變 | 2.4 |
| D5 重播順序 | 存檔重開後結果不變 | 3.1 |

## D1：修補指令產生 result 層身分對應

在 `dxf_import/corner_brace_repair.py:apply_corner_brace_repair` 中，`existing is not None`（已辨識目標）時：

- `old_key = elevation_identity("corner_brace", existing)`，`new_key = elevation_identity("corner_brace", repaired)`。
- 條件全部成立才加入 `(old_key, new_key)` 到 `source_elevation_bindings`：
  - 兩者非 None 且不同；
  - `old_key` 不是現有對應的 source；
  - 沒有現有對應的 owner 是 `new_key`；
  - `canonical_source_identity` 兩者相同（由 `existing.source_handles` 與 `repaired.source_handles` 計算）。
- 不成立就不加，不拋錯（fail-closed：維持現況的「需處理」顯示）。
- `old_key` 已是其他對應的 owner（同一支角撐再次修補；或 importer 別名指向它）時，先把所有 `X→old_key` 改成 `X→new_key`，再加入 `old_key→new_key`。old_key 就是被修補的那支實體構件，它的別名也是同一構件的別名，所以這是確定的搬移，不是猜測；這樣可以保持對應沒有鏈結（`MemberElevations` 載入時禁止鏈結，`review_design_key` 只解析一層）。（review_1 發現 1）

方向說明：`source_elevation_bindings` 是「先前身分 → 目前擁有者」（`review_design_key` 以 `owner == identity and source in assigned` 讀取；`MemberElevations.reconcile` 依同方向搬移角撐記錄）。現有程式在同一函式內另有 `elevation_context.with_bindings(((new_key, owner),))`，那是 elevation context 層「目前 subject → 記錄持有者」的另一種語意，用於修補當下驗證幾何。本案不改那段。

為什麼放在 `apply_corner_brace_repair`：commit（`review_workflow.py:3117`）與 Resume 重播（`source_exclusion.py:1642`）都呼叫它，對應自然在兩條路徑都產生，不需要第二套邏輯，也不需要新的存檔欄位。

**保存（review_1 發現 2 後修正）**：對應進入 `source_elevation_bindings` 後，`MemberElevations.reconcile` 會把它收進 `source_bindings`，`to_data` 存成 `center_elevations.source_bindings`。這與 importer 合併身分的別名是同一個既有機制。第二版載入時，`validate_review_design_projection` 依存檔中的這些別名驗證高程記錄與分區設定是否一致；修補後的記錄 key 是修補身分，沒有別名就無法對到原歸屬，載入會被拒絕。所以對應必須保存。Resume 重播再產生同一筆，兩者一致。

## D2：讀取沿用既有 `review_design_key`

`member_design_projection.review_design_key` 已支援「identity 本身沒有歸屬時，從 owner 為該 identity 的對應找唯一 source 歸屬」。高程（`review_design_elevations`）、材料（`review_design_materials`）、設計清單（`design_zones.member_design_entries`）與 Review 缺值提示都經過它，所以不需要改讀取端。

`probe_binding.py` 已在記憶體中驗證：加入對應後，Review 高程 -3500、屬 Z，與內部一致。

## D3：驗證器只對角撐接受修補身分

`design_zones._validate_source_role` 目前要求 key 的 namespace 以 `role + ":"` 開頭。修補身分的 JSON 第一個元素是 `"corner_brace"`（沒有冒號），第二個元素是 dict。

規則：`role == "corner_brace"`，key 是 JSON list、長度 2、第一個元素正好是 `"corner_brace"`、第二個元素是非空 dict 時接受。其他情況照舊驗證。
不解析 dict 內容作為權威；它只是格式檢查，實際對應仍由 `elevation_identity` 比對。

`recovery_design_source_mapping`（`design_zones.py:169`）對這種 key 取 `json.loads(key)[0] == "corner_brace"`，在 `identity_map` 找不到而跳過；換來源（fingerprint 改變）時修補身分本來就不跨來源沿用，行為與現況一致，不改。

## D4：舊高程模式不受影響

`MemberElevations.reconcile` 會依 `source_elevation_bindings` 把角撐記錄從 source 搬到 owner。舊模式下，`commit_corner_brace_repair` 已呼叫 `reconcile_corner_repair` 先把記錄搬到 `new_key`；此時 `old_key` 不在 `records`，新對應不觸發搬移。Resume 時記錄以 `new_key` 保存並恢復，同樣不觸發。

風險：若某路徑記錄仍在 `old_key`，新對應會讓 `reconcile` 搬移它，結果是「搬到修補後角撐」——與 `reconcile_corner_repair` 的意圖相同，但屬行為變化。以 `tests/test_dxf_member_elevations.py`（含 `ElevationReplayTests`）與角撐修補測試驗證；若結果改變，暫停回報（proposal「尚未決定」第 1 點）。

## D5：重播順序

Resume 時，修補在 `source_exclusion` 重播階段套用，之後才由設計設定投影高程。只要對應在重播時進入 result，後續投影就讀得到。以 Y05 第一層端到端（`tmp/design-v2-corner-repair_20261216/probe_y05_e2e.py` 的流程，轉成測試）驗證。若重開後仍缺高程，先確認 `source_elevation_bindings` 是否被後續步驟（例如 importer 重建 bindings，`importer.py:1312`）覆蓋；修正若需改其他人工修改的重播順序，暫停回報。

## Architecture Alignment

- 沿用既有 Architecture。所有改動在 `dxf_import`（DXF 匯入子系統）的 repair 與 design_zones 模組；不動 domain、algorithms、presentation。
- Single source of truth：分區歸屬只存在 `MemberDesignSettings.assignments`；對應是由修補指令推導的身分別名，沿用既有高程來源綁定保存，Resume 重播時重新推導並與存檔一致。
- 依賴方向不變：`corner_brace_repair` 已依賴 `member_elevations.elevation_identity` 與 `source_exclusion.canonical_source_identity`。

## Backward compatibility 與 persistence

- 存檔欄位不變；不加 schema migration。
- 新存檔可能含 key 為修補身分的角撐歸屬；本案之前的程式重開這張圖的審查會被 `ReviewDesignState` 拒絕（見 proposal「相容性」）。
- 舊存檔（沒有修補身分 key）讀取行為不變；舊存檔中曾修補過的角撐，在新程式重開時會因 D1 重新找回原分區。

## Rejected alternatives

- **B. 修補時把分區歸屬 key 改寫成修補身分**：設定與構件身分會在修補撤銷、重播失敗時不同步；撤銷修補時還要反向改寫設定。拒絕。
- **C. 修補時清除分區**：使用者要重新指派，與使用者決定 1 相反。拒絕。
- **另開新的存檔欄位保存對應**：既有高程來源綁定已能保存別名，載入驗證也依賴它；另開欄位只會多一份要同步的資料。拒絕。（原本寫「不存檔」，review_1 發現 2 證明第二版載入驗證需要它，已修正。）
