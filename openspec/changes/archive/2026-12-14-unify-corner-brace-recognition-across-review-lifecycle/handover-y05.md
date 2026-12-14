# 交還 Y05 效能案（stabilize-dxf-initialization-before-waler-validation）

## 閱讀導航

- **P0 現在必讀**：「版本基準」與「Y05 案恢復時要做的事」。
- **實作前閱讀**：「可引用與不可引用的證據」。
- **需要時再讀**：本案 [verification.md](verification.md) 與 [apply-log.md](apply-log.md) 2026-12-13／14 段落。

本檔只提供證據；本案不勾選、不修改 Y05 案的 tasks 或狀態（tasks 6.6）。

## 版本基準

- 程式：`3a4174698e1c15f002bbd8c0f34084a1e7ae4aa9`（F 6.1–6.4 後；本檔與 verification 所在 commit 只加文件）。角撐正式入口已切到統一核心，舊 recognizer 正式零呼叫。
- 素材 SHA-256（未修改）：

| 素材 | SHA-256 |
|---|---|
| `Y1A擋土支撐簡化版.dxf` | `c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315` |
| `670-CO-Y05-FW-…第一層支撐平面圖.dxf` | `64ca4245c45cba4a86116cd50a7c83ca04ae80f5d55ea9d064b9e2cf78ca94c5` |
| `Y05第三層支撐平面圖.dxf` | `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec` |
| `y29第一層.dxf` | `1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63` |

## A0／A0b／A0d 在此版本的狀態

- **A0（原 Y1A 完整保存恢復／確認測試）**：`test_dxf_initial_design_settings.InitialDesignWorkflowTests.test_y1a_has_four_walers_fifteen_struts_and_one_normal_support_zone` 於產品入口通過（6.1 後；之前只在 staged 入口通過）。Y05 案 1.0 是否據此勾選由該案自行核對。
- **A0b**：Y05 案已完成；本版本 `test_corner_brace_elevation_restore`、`test_corner_brace_design_owner` 等仍通過，未退化。
- **A0d**：Y05 第三層 `D8E／DA9`、`106A／1085` 六筆 Waler error／兩列 Review 的 fresh 與 Resume 差異，使用者 2026-12-11 決定接受為已知差異。6.1 後產品 dispatch 矩陣與 5.5 staged 結果逐欄相同，故此差異在產品入口同樣存在、未擴大。
- **W3 公開 fixture**：`test_dxf_source_exclusion.Y29FirstFloorRecoveredSourceLifecycleTests.test_w3_exclusion_and_restore_recompute_recovery_from_active_source` 於產品入口通過。

## 可引用與不可引用的證據

- **可引用**：本版本的產品入口矩陣（`tmp/unify_corner_brace_review_lifecycle_20261210/stage-f61-product-matrix/`）、5.5 同版本四素材 fresh／cached／disk 快照、6.3 最終回歸結果。
- **不可引用**：6.1 前的任何前測時間（舊版本產品入口多數 Y05_1 root 走舊算法，正式角撐 65 支，與現在 74 支不同）；過去 255／209 秒或 82／173 秒的歷史量測；6.3 的 3 輪交錯時間只供揭露 regression，不是 Y05 案要求的五次基線。

## Y05 案恢復時要做的事

1. 在上列版本（或其後若有初始化／pair 變動則用新版本）重跑 A0 原完整測試，核對 A0b。
2. 依 Y05 案 A1 建立同版本 fresh-process 五次正常完整基線（Y05_1 現為 74 支正式角撐，Y05_1 的角撐 kernel calls 已由 4 增為 119 加 48 次模板套用，基線不能沿用舊值）。
3. 之後才做 Y05 案 B–E；本案未做 Y05 指紋加速，也不宣稱效能改善。若初始化或 pair 再變動，需重跑，不共用過期結果。
4. 已知會出現在回歸中的非本案失敗清單見 [verification.md](verification.md)「未決／限制」。
