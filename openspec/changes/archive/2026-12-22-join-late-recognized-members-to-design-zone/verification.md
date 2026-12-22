# 驗收紀錄：後來才辨識出的構件自動加入同類分區

## 閱讀導航

- **現在必讀**：「結論」與「驗證結果」表。
- **實作前閱讀**：不適用（已完成）。
- **需要時再讀**：「跨模型審查」「已知限制」；詳細規則見 `specs/dxf-review-initial-design-settings/spec.md`。

## 結論

規格與 tasks 全部完成，沒有超出 proposal 範圍的修改。提交點：實作 b5197537、規劃 33ecc183。

## 驗證結果

| 項目 | 結果 |
|---|---|
| 1.1 四張範例圖快照（設計模式：Y29 一樓、Y1A、Y05 L1、Y05 L3） | 修改前後逐位元相同 |
| 1.2–2.4 新測試 `tests/test_late_member_zone_join.py` | 16/16 通過 |
| Y29 測試 `tests/test_late_member_zone_join_y29.py` | 3/3 通過 |
| Y29 排除 10 個來源 | 角撐 52 → 82 支，全部在 DZ1；預覽與套用相同；沒有「尚未指定設計分區」；暫停重開沿用暫存成果，與重新辨識結果相同 |
| Y29 排除秒數 | 約 14 秒 → 29 秒（多一次再辨識，屬設計預期）；第一次辨識不變（約 25 秒） |
| focused（47 模組，低負載） | 結束碼 0；773 通過、1 跳過；1 個已列偶發的進度視窗測試重跑通過 |
| boundary | 結束碼 0；30/30 |
| full `--clean`（HEAD b5197537，低負載，14:40–16:02） | 結束碼 0；4780 通過、1 跳過；新失敗 0、新跳過 0、模組錯誤 0；偶發重跑通過 2（進度視窗 `test_worker_queue_stage_elapsed_and_action_guards`、`test_withdrawn_preview_matrix`） |
| `openspec validate --strict` | 通過 |

## 跨模型審查

Codex（gpt-5.6-sol，只讀）提出 4 點，全部成立並已修正：收斂上限改為每輪重算；修復提交後記憶包含目前結果；測試加上再辨識次數與 Y29 構件／連接比對；回復測試同時改動設定與記憶。紀錄見 `tmp/join-late-recognized-members-to-design-zone/review_1.md`。

## 已知限制

- Y29 排除來源的等待時間約增加一倍（多一次再辨識）。
- 同類構件分屬兩個以上分區、或分區沒有該類形式時，不自動加入，仍由使用者指定。
- 「是否曾正式出現」的記憶不寫入存檔；暫停重開後以重開時的結果為起點（與第一次辨識的初始化一致）。

## 暫存資料

調查與量測原始檔壓縮於 `C:\archive\2026-12-22-join-late-recognized-members-to-design-zone_tmp.zip`。
