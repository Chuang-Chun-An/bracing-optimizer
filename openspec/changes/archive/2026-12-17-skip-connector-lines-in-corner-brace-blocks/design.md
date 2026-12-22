# 設計：角撐圖塊內的連接材線不再擋匯入

## 閱讀導航

- **現在必須理解**：D1／D1a（判定放在哪裡、為何要延後發布）、D2（判定條件）、D3（提醒訊息）。
- **遇到特定模組再讀**：D4（其他讀取 blocking 的地方）只在改 `corner_brace_blocking_admissions` 或雙圍令測試失敗時讀。

## 方案摘要

```text
convert（辨識）
  └─ 角撐 admission route：停止的可能本體 → disposition（status=original_path, blocking=True）
     停止訊息先放在 route.pending_stop_messages（尚未發布）
revalidate_elevation_relations
finalize_result_body_dispositions（既有，正式連接已建立後執行）
  ├─ 既有：unit 成功 → successful_unit_loser（不擋）
  ├─ 新增：original_path 且符合 D2 → block_non_corner_lines（不擋）
  ├─ 既有：只對仍 blocking 的 admission 發布 pending 停止訊息
  └─ 新增：每個適用 root 發布一則 CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED（warning）
```

名詞對照：
- proposal 的「可能本體」＝ `_CornerBraceBodyAdmissionEvidence` 與其 `_CornerBraceBodyDisposition`。
- 「圖塊」＝ admission route 的 root（y29 為 `corner_brace:16A269` 這類單一 INSERT root）。
- 「用到的線」＝ disposition 的 `selected_source_ids`（root 內 raw 來源 fragment id）。

## 決策對照

| Decision | 影響的 Requirement／scenario | 對應 task |
|---|---|---|
| D1／D1a 延後發布並在 `finalize_result_body_dispositions` 判定 | G4 新段落「MUST 在訊息產生前由 typed disposition 決定」 | 1.1、2.1 |
| D2 條件 | 連接材線；圖塊內角撐失敗；停止原因不只找不到關係；共用來源線；散線 | 2.1、2.2 |
| D3 提醒訊息 | 連接材線 scenario 的 warning | 2.3 |
| D4 blocking 讀取端 | G4「不阻擋完成」 | 2.4 |

## D1：判定放在既有的 finalize 步驟

`corner_brace_activation.finalize_result_body_dispositions`（`corner_brace_activation.py:740`）已是「正式連接建立後，決定停止紀錄是否阻擋、再發布 pending 停止訊息」的唯一位置。importer（`importer.py:513`）與 Review workflow（`review_workflow.py:1607`）都經過它，不需要第二套邏輯。

它目前對 `original_path` 直接保留（`blocking=True`）。本案在同一迴圈中，對符合 D2 的 `original_path` disposition 改為 `status='block_non_corner_lines'`、`blocking=False`。停止訊息因此不在 `blocking_admissions` 中，自然不發布；符合「不事後按 code／handles 刪訊息」。

**已確認的現況（規劃時實測，`tmp/y29-corner-admission-stopped_20261216/probe_emission_path.py`）**：y29 的 152 則停止訊息**不是**經 `pending_stop_messages` 發布。它們在 `_activate_deferred_root`（`corner_brace_activation.py:1298` 產生、`1343-1344` 發布）中，因為該 root 的排名不可用（`selected_unit_view` 為 False，disposition 為 `original_path`），在辨識當下就直接加入 `result_messages`。

因此本案需要一個前置調整（D1a）：

**D1a：候選 root 的停止訊息改為延後發布。** 在 `_activate_deferred_root` 中，當 `not root_unresolved and not selected_unit_view`，且該 root 是 D2 條件 2 的單一 INSERT root、至少有一個停止本體的 rejection reasons 正好是 `('zero_finite_relationships',)` 時，不立即 `extend(stop_messages)`，改為與 `selected_unit_view` 相同，記入 `with_candidate_views(..., tuple(zip(stopped_candidates, stop_messages)))`，交給 finalize 依 disposition 決定發布。其他 root 維持立即發布，不改變行為。

- finalize 既有邏輯只發布 `blocking_admissions` 內的 pending 訊息；不符合 D2 的停止本體維持 `blocking=True`，訊息照常發布，內容不變。
- 已知差異：延後發布的訊息在 `result.messages` 中的位置會移到 finalize 時附加的位置（在其他辨識訊息之後）。G4 只要求「其他角色」的相對 ordering 保持；角撐自身訊息的位置變動須在 y29 比較中列出。若有測試依賴角撐停止訊息的位置，屬 assertion 修改，依 AGENTS §7.2 Level 2 處理。
- 適用範圍：目前範例圖中只有 y29 的 38 個 root 符合延後條件（其他範例圖停止訊息為 0）。

## D2：判定條件（全部成立）

對 root R 的 disposition d：
1. `d.status == 'original_path'`，`not d.admission.admitted`，`d.admission.rejection_reasons == ('zero_finite_relationships',)`。
2. R 是單一頂層 INSERT root：root 的 source audit 中所有 raw 來源的 `source_handle` 相同，且該 handle 是 INSERT（`instance_path` 長度 > 1）。散線 root 不適用。composite root（`a+b+...`）不適用。
3. R 至少有一個 admitted disposition；R 的每個 admitted disposition 都對應**唯一**一支正式角撐（`body_geometry_evidence.signature` 與 `group_key` 相符）、該角撐 `relationship_assessment.hard_valid`，且在 `result.corner_brace_connections` 有唯一連接。判斷方式沿用同函式內 `finite_unit_winner` 的成功檢查。
4. R 沒有其他 `blocking=True` 且不屬條件 1 的**未准入** disposition（例如 `unresolved`、`pending`），route 不是 Ownership 阻擋，該 INSERT 沒有被 importer 判為 `MULTIPLE_MODELS_FROM_ONE_SOURCE`（importer 產生此訊息時以 `record_source_model_conflict` typed 記錄到 operation；review_1 發現 1），且 d 的停止訊息確實是依 D1a 延後交給 finalize 的（已立即發布的停止不得改判）。admitted disposition 在 y29 也是 `original_path`／`blocking=True`，但 `corner_brace_blocking_admissions` 本來就不把 admitted 事實當阻擋；它們由條件 3 檢查。
5. `set(d.selected_source_ids 攤平)` 與 R 所有 admitted disposition 的 `selected_source_ids` 攤平集合不相交。

任一不成立：d 保持 `original_path`、`blocking=True`，停止訊息照舊發布。實作以 root 為單位全有或全無：只要 R 內任一停止本體不符條件 1 或 5，R 的所有停止都維持原阻擋（符合 spec「該 root 沒有其他仍阻擋的 disposition」）。

## D3：每圖塊一則提醒

- 代碼：`CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED`，severity `warning`，role `corner_brace`，source handles 為該 INSERT handle。
- 原始文字（穩定身分）：`CornerBrace block lines skipped; lines=<N>`，N 為 R 內所有 `block_non_corner_lines` disposition 的 `selected_source_ids` 攤平後不重複數。
- Review 白話描述（`validation.py` 的 formatter）：「角撐圖塊內有 N 條線找不到圍令，未辨識為角撐，已略過，不影響匯入。」
- 歸類：加入 `validation.py` 的格式化與來源類別清單（與 `CORNER_BRACE_ADMISSION_STOPPED` 同一組「角撐辨識問題」）。
- y29 每個 `JIB40-2`／`JIB40-4` 圖塊 N = 4。

## D4：其他讀取 blocking 的地方

`corner_brace_blocking_admissions`（`corner_brace_body_disposition.py:140`）目前只承認 `successful_unit_loser` 為非阻擋。新增 `_block_non_corner_lines_alternative` 判定：`status == 'block_non_corner_lines'`、`not blocking`、`admission` 相同、`root_key == admission.group_key`、`original_diagnostic` 是 `ValidationMessage`。兩種非阻擋任一成立即略過。

讀取端：`validation.py:1047`（白話描述）、`waler_pair_relationships.py:157`（雙圍令）。兩者對新狀態的結果是「不再視為阻擋」，與 G4 一致；雙圍令既有測試應不受影響（y29 這些線不在雙圍令附近）。

## Architecture Alignment

- 沿用既有 Architecture：改動限 `dxf_import` 的角撐 disposition／activation 與 validation 顯示，不動 domain、algorithms、presentation。
- Single source of truth：是否阻擋只由 disposition 決定；訊息由 finalize 依 disposition 發布，不另存。
- 依賴方向不變。

## Backward compatibility 與 persistence

- 保存格式不變；disposition 不序列化進結果檔（`project_corner_brace_body_dispositions` 只是調查匯出，會顯示新 status）。
- 舊存檔重開：重新辨識後依新規則處理。Review 確認簽章若包含訊息集合，y29 重開後需重新確認；此為訊息變更的正常結果。

## Rejected alternatives

- **把所有 `zero_finite_relationships` 降為提醒**：畫壞、沒接到圍令的真角撐也不再擋匯入。拒絕。
- **在 `recognition.py` 產生訊息後再依 code 刪除**：違反 G4「不能事後按 code／root／handles 刪訊息」。拒絕。
- **把連接材辨識成構件**：使用者說明對圖面無幫助。拒絕。
- **要求圖塊定義的預期角撐數**：目前沒有此資料來源。拒絕；以「每個 admitted 本體都成功」與「不共用來源線」代替。
