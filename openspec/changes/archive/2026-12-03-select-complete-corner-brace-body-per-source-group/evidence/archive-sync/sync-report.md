# Main specs 同步紀錄

## 閱讀導航

- **P0 現在必讀**：「同步結果」及「保留限制」。
- **P1 驗證時閱讀**：[逐項同步核對](sync-verification.json)、[main specs validation](main-specs-validation.txt)。
- **P2 需要時再讀**：`before-specs/` 原 main snapshots、[同步摘要](sync-summary.json)、[實作驗證報告](../verification-report.md)；本輪沒有重跑辨識或 repository suite。

## 同步結果

2026-12-03，依使用者「先同步再封存」指示，將 `select-complete-corner-brace-body-per-source-group` 的五份 delta 同步至 main specs。

| Capability | 操作 | Requirements | Delta scenarios |
|---|---|---:|---:|
| dxf-corner-brace-body-group-selection | 新 main spec | 5 added | 18 |
| dxf-corner-brace-canonical-finite-support-core | 更新 | 1 modified | 4 |
| dxf-corner-brace-end-plate-ownership | 更新 | 4 modified | 36 |
| dxf-corner-brace-occluded-rail-recognition | 更新 | 2 modified | 49 |
| dxf-corner-brace-visible-finite-support | 更新 | 1 modified | 7 |

共新增 5、修訂 8 requirements，13 個 delta 區塊包含 114 scenarios。全部區塊與 main 逐字一致；27 個未涉及的既有 requirements、所有原 scenarios 及各既有 Purpose 均保留。新 capability Purpose 複製自 delta，沒有 TBD placeholder。主規格閱讀導航使用可持續引用的 sibling main-spec links，不引用待移動的 active change。

`openspec validate --specs --strict`：80 passed、0 failed；`openspec validate select-complete-corner-brace-body-per-source-group --strict`：passed。四項 planning artifacts 完成，tasks 30／30；沒有跳過同步或未完成任務例外。

Architecture、Domain、Workflow 的本次長期規則在 implementation 階段已更新，本輪僅核對，不改 Solver truth。沒有修改 production、tests、DXF、golden、saved corpus 或核准 reference。

## 保留限制

本輪同步與封存不將原測試改記為通過，不重寫歷史驗證結果。Verification 結論仍為 **verified with warnings**：

- 完整 GUI suite 原結果 4302 tests：4217 passed、24 failure methods、10 error methods、51 skipped。41 failure/error blocks 分為 A0／B38／C2／D1，沒有已確認 B2 新增回歸；既存問題、環境問題與核准 oracle delta 的原始分類和控制證據完整保留。
- 完整 suite／四檔驗收與最後來源摘要增量之 snapshot 界線保留；最新增量有 focused、boundary、Replay 及完整 Y05 補驗，不宣稱最後 exact snapshot 重跑全部 suite。
- 完整 wall time **inconclusive**。保留 normal 179.595022s、candidate control 120.203882s 的單次方向性觀測及非嚴格歷史等價 control 限制；不宣稱加速或確定退化。
- Protected disk Resume 無唯一 physical mapping 時維持 requires-review，不猜配 target 或提升 authority；歷史 12 skipped cases 不計為 passed。
- 本次 B2 選擇與分組政策沒有改動 25 mm 全列舉、寬度／中心線、visible-length、600 mm 外延及 Terminal／Ownership 幾何政策。Y05 76 formal 不代表其他角色 blockers 已全部解決。

完整工程驗收與各項限制以 [Verification Report](../verification-report.md) 及原始 logs 為準；本輪只新增同步／封存紀錄。
