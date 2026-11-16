# 互動刷新修正 tasks

## 閱讀導航

- P0 現在必讀：實作前閱讀及目前 task group。
- P1 實作前閱讀：proposal「In Scope／Out of Scope」，design D1～D3 與對應 delta requirement。
- P2 需要時再讀：舊 audit 量測、主規格背景定位／採用撤銷；其他效能研究可先跳過。

## 實作前閱讀

| Task group | Proposal | Design | Spec |
| --- | --- | --- | --- |
| §1 | 快速摘要、不變事項、範圍 | 白箱確認、驗證策略 | R1～R3 |
| §2 | cursor 目標 | D1 | dxf-review-preview-cursor R1 |
| §3 | selection 目標 | D2、全部 caller 表 | dxf-review-member-selection R2 |
| §4 | overlay 目標 | D3、Column owner | dxf-column-association-repair R3 |
| §5 | 範圍與不變事項 | Architecture Alignment、風險 | 三份 delta 全部 scenarios |

## 1. Planning 與基準

- [x] 1.1 完成三項白箱與 caller／owner 表、四類 artifacts，執行 openspec validate fix-dxf-preview-interaction-refresh --strict，確認無產品 Blocking 後才 apply。（R1～R3）
- [x] 1.2 保留 current production 快照，使用 audit 相同 Y1A hash、1000×600、bounds／filters 量測 before hover handler／Tk drain／native cursor counts、selection total／detail count／FULL_SCENE count，保存 JSON。（R1、R2）

## 2. Cursor ownership

- [x] 2.1 僅修改 dialog hover／_set_preview_cursor 使用既有 owner，補 native Tk tests 驗 blank、member、candidate、endpoint、error、pan press/release、leave、tool、replacement／reopen 與 no-op native counts；執行該 focused tests。（R1）

## 3. Selection 明細

- [x] 3.1 加入單輪同步完成標記及 mutation invalidation，保留無標記 flush refresh 與 candidate rows/detail；測 mouse／list／programmatic、same-member、rapid、hidden／not-created、真實 mutation 與合併工具／candidate，驗 count 及最終內容並跑 focused tests。（R2）

## 4. Column overlay

- [x] 4.1 dialog 持有同一 choice StringVar，clear 同步 native／scene／references；在 FULL_SCENE／replacement／reopen 依 current draft 恢復，hide/destroy/close 清理；測改選後重建、repeated clear、其他工具保留、apply／withdraw／cancel、正式 geometry／dirty／selection／plan 不變並跑 focused tests。（R3）

## 5. 驗證與交付

- [x] 5.1 執行相鄰 DXF regression 與 boundary tests，確認原 Pan／focus／candidate／repair 行為，記錄測試結果及任何已知失敗，不更動無關程式。（R1～R3）
- [x] 5.2 以相同 probe 與 Y1A 條件執行 after，對照 hover／selection 數字、明細內容與 FULL_SCENE count；保存結果，不擴大到 Pan benchmark。（R1、R2）
- [x] 5.3 對照每份 delta、proposal scope、design 與實作執行 OpenSpec implementation verification、strict validation、差異檢查，確認長期 truth 無變更或必要時更新相關文件；交付 verification.md 與所有要求的回報，不 archive。（R1～R3）
