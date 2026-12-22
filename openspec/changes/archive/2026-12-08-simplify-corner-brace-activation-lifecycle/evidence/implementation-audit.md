# 整理範圍與狀態發布審查

## 閱讀導航

- 現在必讀：改動與保持事項。
- 實作前閱讀：[design D1–D3](../design.md)；本頁不增加規則。
- 需要時再讀：`tmp/simplify_corner_brace_activation_lifecycle/implementation.diff` 與 `final-integrity.json`。

## 改動與保持事項

產品邏輯只改 `corner_brace_activation.py`：退役已盤點無 caller 的 `_roles` 提前分支、`shadow_admissions()` 及只寫不讀的 `legacy_bodies`。Protected legacy deferred、晚期 admission、完整辨識與兩種模板路徑仍保留。

在原 frozen route 內集中五項既有多欄位更新：`pending_block()`、`complete_geometry()`、`bound_template()`、`with_computation()`、`with_candidate_views()`。沒有新增 owner、索引、路由框架、服務層或 cache；helper 只產生相同實際 route 型別，不執行幾何或權限規則。

- 模板採用仍先 `record(route)` 才 `register_template(geometry, self)`。
- 模板有限證據仍先發布 computation／admissions，才 `register_template_finite()`，再建立及發布 views／停止證據。
- 完整後段仍在同一原位置發布最終結果，沒有把各 root 的發布延到全迴圈末尾。
- Deferred geometry、bundle、computation 及 provenance 仍使用原實際物件，沒有複製幾何取代 identity。
- 正常 miss、body-only 單次回退／late retry、T8 當地失敗不重找、corrupt abort、generation 及 close／abort 邊界未移動。

狀態轉換後的 block／independent-template／body-selection／support-audit 與 DXF boundary 共 64／64 筆測試通過、0 failure／error／skip；包含真實 fallback、late retry、copied／foreign／mutation／第二 root 失敗及釋放引用。沿用這些實際路徑測試，沒有新增照抄 setter 的鏡像測試。

`corner_brace_scope.py` 與 `corner_brace_diagnostics.py` 僅修正過期 docstrings；移除 docstrings 後 executable AST 與整理前完全相同。`recognition.py` 無需改動。唯一測試改動是已核准的 restoration 觀察遷移，保留且加強真實 admission／權限／停止證據檢查。

相對本次固定的 725 檔來源清冊，變更恰為上述三個產品檔及一個測試檔；24 個 assets 與83份 main specs 雜湊保持。辨識政策常數不變，沒有改 Architecture／Domain／Workflow truth、保存格式、DXF、golden、saved corpus、reference 或其他 change。最終驗證再核對此完整性紀錄。

主控制模組由1520行降至1389行；這只描述整理結果，不作效能或品質的數值門檻。完整輸出等價與回歸狀態另見本案 verification，不以本頁靜態審查代替 runtime 驗收。
