# dxf-waler-splitting Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「Parent 必須先通過目標局部合法性檢查」「切點必須通過長度與禁止點檢查」「切割前保護事實與切割後工程事實必須分離」。
- **P1 實作前閱讀**：操作讀「單一距離輸入切割正式圍令」；工程整合讀「Station 必須綁定量測所屬的圍令」「設定繼承與連接重建必須一致」；再切／取消讀「再次切割與取消必須遵守後做先取消」與「切割與取消必須原子提交」。
- **P2 需要時再讀**：保存／交接讀最後兩項 Requirements；另參照[雙路支撐](../dxf-double-support-recognition/spec.md)、[來源排除](../dxf-source-exclusion-workflow/spec.md)、[來源恢復](../paused-dxf-review-source-relink/spec.md)。可先跳過 Solver 搜尋／評分及雙圍令共享配置。

