# 設計分區與型式：同步及封存檢查

## 閱讀導航

- **P0 現在必讀（2 項）**：本頁「同步結果」「後續決策的優先順序」。原 proposal／delta 保存當時決策，現行行為請讀主規格。
- **P1 實作前閱讀**：「逐條需求對照」及對應 `openspec/specs/<capability>/spec.md` Requirement；修改前以主規格現行內容為準。
- **P2 需要時再讀**：[proposal.md](proposal.md) 的 scope、[design.md](design.md) D1～D9、[tasks.md](tasks.md) 與本頁「驗證與限制」。不修改功能時可先跳過原實作細節。

## 同步結果

2026-11-07 依使用者「先同步再封存」指示，對本 change 的五份 delta 做語意合併。完整對照 **22 條需求／81 個情境**，以後續已確認且已實作的規格處理取代關係，不將較早的 delta 整份覆寫主規格。

本次實際修改：

| 主規格 | 補齊內容 | 需求／情境 |
|---|---|---:|
| `main-project-validation` | 設定準備範圍、材料空白與寬差、雙路跨區唯讀診斷；與現行 v2 高程及操作範圍分層一致 | 新增 2／8 |
| `project-schema-compatibility` | 已確定 Review 設定、來源恢復、待處理指派、Project／Review 隔離與保存往返 | 新增 1／6 |
| `engineering-input-change-impact` | 已由成果歷史規格取代承接，保留現行全部歷史＋待驗證政策 | 無新增修改 |
| `partial-result-lifecycle` | 已由成果歷史規格取代承接，保留現行方案／批次及明確驗證政策 | 無新增修改 |
| `support-design-zone-settings` | 已由設定管理及 v2 規格承接，保留三頁、識別碼與匯入政策 | 無新增修改 |

兩份變更主規格的 P1 閱讀導航已補上對應區段。同步前這五份主規格的 **65 條既有需求及其情境原文完整保留**；三條新增需求共含 14 個情境。原五份 delta 的檔案內容未修改。

## 後續決策的優先順序

下列已封存決策是現行規格的來源，亦是本次語意合併的邊界：

1. [成果歷史與驗證](../2026-10-24-unify-result-history-and-validation/proposal.md)「相依與既有規格取代」及其 design D8：有效工程／材料修改保留全部歷史及勾選並標待驗證，設定修改不立即重驗材料、不拆成果容器。legacy 也不回復清除政策；舊 retained source 僅留於相容讀取。
2. [設定操作改善](../2026-10-24-improve-support-design-zone-editing/proposal.md)「快速摘要／What Changes」：型式以使用者識別碼引用；附加遇型式碼碰撞整筆拒絕，不能自動改號。內部分區 ID 碰撞仍依明確 mapping。
3. [統一分區、型式與高程](../2026-11-07-unify-design-zones-forms-and-elevations/proposal.md)「快速摘要／主要流程」：新專案空 v2、三頁設定、分區共同高程、多種類型式及可取消的舊案整理草稿。完成 v2 Review 須有有效高程，Pause／Save 可保留未完成設定；不能把原 v1 的未分區匯入條款當成豁免。

既有 `5°`、橫向排序 `1 mm`、Jack 實際投影間距 `500 mm` 等工程邊界，以及獨立的寬差 `> 1 mm` 非阻擋顯示規則均保持。新補條款不修改 Solver、評分、方向、高程或配對規則。

## 逐條需求對照

下表的主規格路徑均為 `openspec/specs/<capability>/spec.md`；除另註 scenario 名稱對照外，原需求標題及情境名稱均可在相應主規格找到。

| Capability | 原 delta Requirement | 同步後處理 |
|---|---|---|
| engineering-input-change-impact | 依修改前後的有效相依輸入決定影響 | 沿用現行需求及 8 個原命名情境；清除／即時重驗語意已被成果歷史政策取代 |
| main-project-validation | 設計設定未完成必須依操作範圍提示 | 本次補入 6 個情境；明定 v1 相容、v2 原全案高程 gate 及操作準備範圍，不重啟舊政策 |
| main-project-validation | 雙路跨設計分區必須只提示不修正 | 本次補入 2 個情境；維持現行雙路同有效非空分區、可保存及唯讀診斷契約 |
| partial-result-lifecycle | 所有畫面及輸出使用同一成果狀態 | 沿用現行需求及 3 個原命名情境；一致投影目前材料與待驗證，不立即發布新材料 verdict |
| partial-result-lifecycle | 設計分區變更必須保留每個方案的身分與布局 | 沿用現行需求及 3 個情境；保留 plan／batch／選用，不拆容器或建立新 retained source |
| partial-result-lifecycle | 材料同步不得偽造重新計算結論 | 沿用現行需求及 2 個情境；只標待驗證，不藉換料更新工程判定或時間 |
| project-schema-compatibility | 設計設定必須完整往返且不得推測舊分組 | 沿用現行需求及 4 個原命名情境；新建空 v2、舊 v1 原值相容與明確轉換分開 |
| project-schema-compatibility | 缺設定區塊的專案必須保留 legacy 編輯模式 | 沿用現行需求及 3 個原命名情境；一般開存不轉換，管理入口可開整理草稿，成果保留＋待驗證 |
| project-schema-compatibility | 材料問題與分區保留狀態不得被當成檔案毀損 | 沿用現行需求及 2 個原命名情境；合法舊來源適配為歷史，不恢復舊 verdict 或新寫 retained source |
| project-schema-compatibility | Review 分區設定與來源綁定必須往返 | 本次補入 6 個情境；保存獨立 owner、唯一來源及待處理指派；舊映射可讀不等於新附加允許撞型式碼 |
| project-schema-compatibility | 部分成果仍須通過來源與完整 shared 結構驗證 | 沿用現行需求及 4 個原命名情境；schema 4 原結構檢查與現行歷史／工程驗證分開 |
| support-design-zone-settings | 分區與型式必須有明確關係 | 沿用現行 v2 多種類型式／分區契約；原 3 個情境有 1 個更名對照，見下表 |
| support-design-zone-settings | 支撐歸屬必須在同頁左右清單編輯 | 沿用現行需求及 6 個原命名情境；多種類及 v2 高程語意取代原兩頁支撐專用描述 |
| support-design-zone-settings | 主畫面與其他輸入入口必須使用相同材料來源 | 沿用現行需求及 2 個原命名情境；同一 resolver、owner 隔離與現行 pending 政策 |
| support-design-zone-settings | 設定引用與刪除必須保持一致 | 沿用現行需求及 2 個情境；識別碼引用與相容舊名稱分開，不復原型式名稱必填 |
| support-design-zone-settings | 設定必須以完整草稿一次套用 | 沿用現行需求及 2 個原命名情境；三頁完整交易，不重新引入清成果確認或即時重驗 |
| support-design-zone-settings | 材料變更必須同步既有成果 | 沿用現行需求及 3 個原命名情境；同步目前材料來源，全部歷史／選用保留，工程判定待驗證 |
| support-design-zone-settings | 只有正式且無阻擋錯誤的支撐能加入分區 | 沿用現行需求及 3 個原命名情境；v2 可透過設定修正缺高程／連接失配，幾何與來源阻擋不豁免 |
| support-design-zone-settings | 辨識寬度與設計寬度必須分開呈現 | 沿用現行需求及 4 個原命名情境；可靠來源、未取整比較、缺值不猜及黃色 warning 保持 |
| support-design-zone-settings | 專案模式必須以設定區塊明確分流 | 沿用現行需求及 5 個原命名情境；空 v2 新建、v1 相容、legacy 明確轉換取代原永久隱藏入口 |
| support-design-zone-settings | Review 設定必須隨正式匯入交接 | 沿用現行需求及 3 個原命名情境；一次 mapping／隔離保持，v2 完成匯入依有效高程 gate |
| support-design-zone-settings | 首次匯入必須依附加或取代交接清冊 | 沿用現行需求及 5 個對應情境；型式碼撞號改為拒絕、內部分區 ID 仍映射，見下表 |

三個 scenario 名稱對照：

| 原 scenario | 現行 scenario | 行為關係 |
|---|---|---|
| 同名同規格型式仍可區別 | 不同編號同規格型式仍可區別 | 保留不同身分；舊相容名稱不作 UI 或合併鍵 |
| 附加保留人工設定並映射同 ID 不同材料 | 附加遇到相同型式識別碼停止 | 原自動型式改號已被明確取代；現行整筆拒絕，保留既有 Project 並回 Review 改碼 |
| 分區 ID 撞號仍正確交接且型式可同名 | 分區 ID 撞號仍正確交接 | 保留內部分區 ID mapping；型式識別碼先符合現行唯一性規則，不依歷史名稱／材料合併 |

## 驗證與限制

- 封存前 artifact graph：`spec-driven`，proposal／design／specs／tasks 全部 done；任務 44/44 完成。
- 逐條重新比對五份 delta：22 條需求均在主規格中有對應，81 個 scenario 均有相同名稱或上表明確對照；已逐項判斷既有與後續取代的行為。沒有未處理的新增、修改、刪除或改名操作。
- 同步前後比較：65 條原主規格需求及其情境原文不變，五份原 delta 檔案內容不變。實際新增 3 條需求、14 個情境；不改程式或其他 change。
- `openspec validate --specs --strict --json`：70/70 主規格通過，0 failed；`git diff --check` 對兩份修改主規格通過。
- 本次執行 `python -m unittest tests.test_support_design_roundtrip tests.test_member_design_readiness tests.test_dxf_review_design_zones -v`：20/20 通過。驗證保存／恢復、歷史映射與 owner 隔離、雙路／操作準備及 Review 資格。
- 原實作驗證紀錄位於 repository 的 `tmp/add_support_design_zones_and_forms/verification.md`：功能集中驗收 139 項通過，記錄當時五份 delta 的 22 條需求／81 個情境有證據，沒有本 change 未解決功能缺口。當時全量仍有 14 errors／2 failures 與 apply 前方法 snapshot 同樣重現；另有缺 fixture 跳過，不將其描述為全案通過。後續 change 已改變多條行為，該舊紀錄僅作歷史證據。
- 本次未重跑完整 production suite，不宣稱全案全綠。同步稽核與本次原始驗證輸出位於 `tmp/support-design-archive-sync/`。
- 原 change 的 strict delta 檢查會因後續主規格多出的 scenarios 與 ADDED 已存在而失敗。這是較早 delta 與現行基線的差異，已在本頁逐條處理；不修改歷史 delta 來偽造原規劃，也不直接用原生 archive 的整塊覆寫重播舊政策。先完成本次主規格合併及重新比對，再依 archive workflow 移動原 change。
