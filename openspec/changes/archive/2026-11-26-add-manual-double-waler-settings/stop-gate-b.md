# Stop Gate B：保存 owner 與來源恢復

## 閱讀導航

- **P0 現在必讀**：「本輪結果」「Gate B 證據」「相容性與未交付範圍」。
- **P1 實作前閱讀**：進 UI 前讀 [design.md](design.md) D4～D6、[tasks.md](tasks.md) 第 6 組；精確行為見[設定 spec](specs/dxf-double-waler-settings/spec.md)「保存與恢復」。
- **P2 需要時再讀**：「保存分支」「測試命令」「Scope」；Solver、辨識演算法及先前 Gate A 細節可先跳過。

## 本輪結果

Task 4 後使用者要求繼續，本輪完成 **5.1～5.6，Stop Gate B 通過**，當時 **18/26**。以下保留 Task 5 當時證據；Task 6 當時 22/26 狀態見 [task-6-review.md](task-6-review.md)，最新驗收見 [verification-report.md](verification-report.md)。新增 17 項新設定專用測試與 227 項相關回歸通過；沒有修改工程政策、Project schema 6、Review 2 或成果格式 1。

## Gate B 證據

| 門檻 | 實際證據 | 結果 |
| --- | --- | --- |
| 有／無 result、其他 Review 修改後仍保留 | 完整 JSON 比較兩分支；改材料／座標後 Pause、同 fingerprint 續作，意圖與 source occupancy 一致 | 通過 |
| unknown／corrupt／conflict 無 winner、fallback，且鎖寫 | 保留完整原 block；無 G／占用，拒絕圍令修改及 Complete；僅支撐與其他 Review 修改仍可提交並保存原 raw | 通過 |
| changed-content 不生效、不占用、不丟失 | actual DXF 加 unrelated point 變更 fingerprint；fresh candidate 及最終 serialize 帶 requires_review，無 G／占用／paired authority；unknown／corrupt 也保留並阻擋完成 | 通過 |
| Completed Open／Save 不重建，atomic failure 保留舊檔 | 合法、unknown、corrupt、conflict fixtures 經 prepare→hydrate→payload→實際 Save/Open；禁止 recognition／refresh／binder／群組呼叫，兩支正式 rows 與兩筆真實成果歷史維持。DXF copy-temp、replace 後 failure 的 JSON／DXF byte comparison 不變 | 通過 |
| v2 具名 owner 讀寫安全及舊 reader 限制 | 下表逐分支對照新 owner／validator／fixtures；實測版本不變；舊 reader 限制明列如下 | 通過 |

## 保存分支

Workflow 的 `waler_pair_settings` 擁有目前意圖，寫入 `double_waler_settings`。changed-content 原紀錄由 `waler_pending_settings` 保存，寫入同 format 1 的 `double_waler_settings_requires_review`。pending 是來源待確認輸入，不保存 occupancy、有效性、G 或 grant；完整狀態仍由唯一 binder 衍生。

| 分支 | 接點與驗證 |
| --- | --- |
| 舊 v2 無 block | 空新 owner，不建立 manual 或新 key；legacy suppression 不變 |
| hydration | 明確 parse 主／pending 區塊；unknown／corrupt 保留整段 immutable raw JSON。pending-only 已知人工紀錄以 inactive owner 載入，可按 key 移除 |
| 有 result serialize | debug result 重建後由 `write_waler_settings()` 明確寫回，不遺失 key |
| 無 result serialize | 從初始資料或空 state 建立後，同樣由 owner 寫回，不依未知欄位 passthrough |
| 其他 Review 修改、Pause／Resume | 保持原意圖；相同來源經同一 binder 重解。serializer 本身不跑 binder |
| Project persistence validator | 延伸 `validate_double_waler_references()` 既有入口，純 parse 新主／pending 區塊；未知格式保留 quarantine JSON，不清洗或辨識 |
| Completed prepare／hydrate／payload／Save／Open | 沿原 deep-copy 與存檔交易保留 JSON，不以 metadata 反寫正式 rows／歷史 |
| recovery planner | fresh candidate 第一次 recognize **之前**帶入原主 block 及 pending 標記；最終 Workflow serialize 明確保存。auto recovery 原 parent／兩 child strict matching 不變 |

合法未修改區塊含 reverse duplicates 仍保留原 JSON 結構和值，不承諾原 bytes／空白／鍵順序。runtime conflict 只由 binder 判定，不持久化成第二份有效性。新 serializer tests patch 禁止 binder／assessment／recognition，沒有以 optional 推定安全。

## 來源與交易

`waler_pair_lifecycle.py` 以當前來源、高程與設計事實先撤回舊配對權限，再使用既有 scoped preparation。Review 重建、same-fingerprint recognize、source 排除／還原、Column association stage 及 split／cancel prepared projection 均接此流程；關聯重建消費已解析 contacts，避免 legacy refresh 再授權已排除組。

actual DXF 測試經 Workflow API 執行 auto 排除 → 保存／重新辨識 → 無 G／paired authority → 人工重建 exact 原 child pair → 保存／重新辨識 → 只恢復原證據允許的 own face，auto exclusion 仍保留。source 排除任一 child 時整組釋放，還原後按 exact subjects 重綁；意圖 JSON 不變。重新編號／排序不搬移 source pair。

另以 owner fixture 驗證：B 缺失時 A/B 不占用，加入 A/C 後恢復 B，兩組完整衝突即無 winner／占用／G，保留全部意圖。部分或全部缺失人工紀錄均可按保存 key 移除。actual split／cancel 測試確認隱藏 parent 不借位給 leaf，取消後才按原來源恢復群組。

`rebuild_double_waler_in_draft(previous, current)` 必須明確選舊紀錄及目前兩支 typed Waler，重過 A／B，成功才在同一次兩頁 publish 消解 pending。一般新增不能默認解除待確認；可以明確重建同組、不同組或按 key 移除。非法雙側正式關係及 late failure 都保留 live owner／raw，舊草稿不可重用。原組缺有效高程時，仍須先以既有操作修正才能重驗借權。

`WALER_PAIR_SETTINGS_QUARANTINED` runtime error 沿原 can_import／completion gate 阻擋 Complete，但允許 Pause／Save 原資料。主區塊或 pending 區塊未知時都鎖住所有圍令修改；僅支撐變更可保持 raw 原子提交。

## 測試命令

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_persistence -q
```

**最終 17 項全部通過，15.394 秒。** 包含兩筆正式成果歷史、完整 JSON、實際檔案與故障回滾。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions tests.test_waler_pair_workflow tests.test_waler_group_projection tests.test_waler_pair_persistence tests.test_double_waler_settings tests.test_double_waler_state tests.test_double_waler_recovery tests.test_dxf_review_recovery tests.test_dxf_waler_split_lifecycle tests.test_project_persistence tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
```

**227 項全部通過，70.407 秒，無 skip。** 該次含新增測試當時的 16 項；補強 pending-only 紀錄與成果 format assertion 後再跑全部 17 項通過。最後 production 只補 type annotation，無行為變更。集合部分重複，不相加為唯一測試數。

## Scope

round-start baseline 在 `tmp/waler_pair_task5_baseline/`；1652 個既有 protected files 雜湊相同，未把原先 dirty workspace 混入本輪 diff。

| 檔案 | 本輪變更 |
| --- | --- |
| `review_workflow.py` | +38／−7：hydration／serialize、lifecycle 與明確 rebuild API |
| `models.py` | +1：draft 明確消解 pending 的 source-pair 欄位 |
| `pair_settings_transaction.py` | +56／−12：pending baseline、明確 rebuild、原子消解與重驗 |
| `double_waler_persistence.py` | +27：主／pending codec 與 validator，無 source bind |
| `review_recovery_planner.py` | +14：fresh candidate 待確認輸入及摘要 |
| 新 production／tests | `waler_pair_lifecycle.py`、`test_waler_pair_persistence.py` |
| Planning | 本 change proposal／design／tasks、Task 4 歷史說明及本報告 |

Project persistence 檔案無直接修改，沿既有 validator 入口擴充；外層 JSON／managed DXF atomic-save 程式不變。Algorithms、Domain、自動辨識政策、schema、其他 change、長期 docs、已完成 Project rows 均未改。本輪 whitespace check 與 OpenSpec strict validation 通過。

## 相容性與未交付範圍

新 reader 可讀舊檔並結構往返新區塊。**不保證舊程式進 Review、重新辨識後再存能保留新區塊**：舊 serializer 從 debug result 重建時未接管 key，可能刪除；Project schema 6 可讀不能當作安全編輯保證。Completed 的原 deep-copy 保存與進 Review 編輯須分開理解；沒有只升版本數字就宣稱舊 reader 已會拒絕。

未實作 Task 6 搜尋／新增／移除 UI、詳細資訊、工程資料面板與縮放驗收，亦未做 Task 7 全套 discover／長期文件更新。不 sync、不 archive。已具進入 Task 6 的條件，沒有新產品／Domain 政策決策需要使用者裁定。
