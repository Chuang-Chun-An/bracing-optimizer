# Verification

## 閱讀導航

- **現在必讀**：「結果摘要」。
- **需要時再讀**：「測試紀錄」「全套測試的模組逾時」。

## 結果摘要

- 圍令外框分析產生的 4 處說明，已改成「圍令來源 <handles> <白話原因>」。加上上一案 W15 那種，共 4 種原因：

  | 情況 | 原因 |
  |---|---|
  | 可拆出多支 | 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。 |
  | 補外框小缺口後有多種外框 | 補上外框小缺口後有多種完整外框，無法確定要採用哪一種；請檢查來源圖元。 |
  | 互相重疊的外框 | 可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。 |
  | 組不出完整外框（2 處共用） | 無法組出唯一完整的圍令外框；請檢查來源圖元。 |

- 審查視窗顯示時，沿用既有規則把來源 handle 換成 `W15（16A349）`。
- 錯誤代碼、嚴重度、role、source handles、是否阻擋都不變。
- 規格 4 個 Scenario 都有測試，見 `tests/test_waler_envelope_ambiguous_message.py`：
  - 3 種新原因：外框分析一層、辨識加上來源一層；
  - y29 W15；
  - 沒有正式圍令時保留 handle。

## 測試紀錄

| 項目 | 結果 |
|---|---|
| 新測試模組 | 5 tests OK |
| focused（新模組、`test_dxf_waler_contact_face_recognition`、`test_dxf_waler_block_line_suppression`、`test_dxf_waler_topology_recovery`、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_input`、`test_dxf_waler_engineering_line_repair`、`test_dxf_source_exclusion`） | exit 0；passed 416、skipped 24 |
| boundary | exit 0；27 tests |
| 4 張範例圖快照（與 explain-provisional-waler-brace-endpoints 的 snap_after2 比較） | Y05 第一層、Y05 第三層、Y1A 完全相同。y29 只有 W15 那一則文字不同，是上一案的改動。範例圖都不會出現本案新改的 3 種原因 |
| full --clean（HEAD 60a52d16） | exit 1：4783 tests，passed 4726、skipped 54；新失敗 0；新跳過 0；偶發重跑通過 3；模組錯誤 1（見下） |

## 全套測試的模組逾時

- `test_corner_brace_canonical_terminal` 超過單一模組時限 3600 秒，被終止。
- 這一輪全套耗時 4 小時 12 分，平常是 45 分～2 小時 20 分，機器負載明顯偏高。
- 該模組以往紀錄約 1370 秒。本案結束後單獨重跑：9 tests 全部通過，耗時 537 秒。
- 該模組測的是角撐端點辨識，不經過本案修改的說明文字。
- 判定：負載造成的逾時，與本案無關。此判定未經另一輪全套確認。

## 已知限制

- 存檔的審查狀態若保存舊文字，要重新辨識後才會換成新文字。

## 跨模型審查

未進行：只改訊息文字，加上一個新測試模組，不涉及 AGENTS §7.2 Level 2 的情形。

## 暫存資料

`tmp/name-waler-envelope-sources/` 只保留 `full_1.md`；其餘 665 個檔案（快照、測試輸出、logs、results）壓縮到 `C:\archive\2026-12-19-name-waler-envelope-sources_tmp.zip`，已驗證完整。
