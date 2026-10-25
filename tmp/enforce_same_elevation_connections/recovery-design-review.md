# 高程失效與 changed-fingerprint 復原配對的決策

## 現在必讀

使用者於 2026-10-19 選 A，已更新同一 change artifacts 並完成實作及驗證。以下保留問題來源與選項，其他同高程、Column、材料及 Solver 搜尋政策均不在本問題內。

## 已觀察事實

- `tests/test_dxf_waler_level_groups.py:test_changed_fingerprint_recovery_preserves_second_group_in_isolated_stage` 僅新增 UNUSED 圖層後，候選復原 plan 為 None。
- `dxf_import/review_recovery_planner.py:ReviewRecoveryPlanner.plan` 在隔離 workflow 辨識後呼叫 `review_recovery.match_critical_members`，再 replay 並進行第二次配對。
- 舊高程在 changed fingerprint 下不可直接生效。沒有已重設高程時，HATCH 圍令的正式接觸面不能沿用原工程資格，候選使用暫定來源中心線。
- 本案例原正式接觸線與暫定中心線相差 175 mm；現有 1 mm 配對容差因此不通過。不能把配對容差改為高程容差，也不能用預設零恢復舊關係。

## A（建議）

允許以可追溯的原始構件幾何證據證明來源配對。須維持原角色、來源用途／組別、唯一性及既有幾何容差；不得靠相同 handles、顯示 ID、集合包含關係或歷史高程猜配。配對只證明復原來源身分，不恢復工程資格。舊高程、人工指定及其正式連接效果仍依各自安全規則待確認。

若選 A，先更新 design／相關 delta／tasks，再實作限定來源證據的 matcher。測試須包含：只增無關圖層可準備復原、幾何實際位移拒絕、歧義拒絕、角色／組別移動不借值、舊高程與人工關係效果不復活，以及失敗不改 live state。

## B

維持原正式接觸線配對。即使原始來源實際未變，只要停用高程後無法證明相同正式工程線，就拒絕相容復原。需在 artifacts 說明這項行為，並將原無關圖層可復原的預期改為拒絕；不能只改測試遮蔽差異。

## 狀態

使用者明確回覆 A；原始來源幾何備援已實作，來源配對與高程／工程效果分開，focused 與完整回歸完成。
