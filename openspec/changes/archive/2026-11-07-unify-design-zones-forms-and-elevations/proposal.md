# 統一設計分區、各類型式與高程設定

## 閱讀導航

- **P0 現在必讀（3 項）**：本頁「快速摘要」「現況與目標」「In Scope／Out of Scope」。可先跳過資料格式及舊檔 adapter。
- **P1 實作前閱讀**：[design.md](design.md) D1～D5；[分區與型式規格](specs/support-design-zone-settings/spec.md)「分區與型式必須有明確關係」「只有正式且無阻擋錯誤的支撐能加入分區」；[高程操作](specs/member-center-elevations/spec.md)「完成匯入須填妥高程但暫停保存不受阻擋」。
- **P2 需要時再讀**：托梁／角撐讀 [輔助構件](specs/auxiliary-design-members/spec.md)及 design D3；舊案與保存讀 [格式相容](specs/project-schema-compatibility/spec.md)及 D6～D7；成果／跨區讀 [連接規格](specs/member-elevation-connections/spec.md)及 D4～D5。Solver 搜尋、雙圍令共享配置及人工切割演算法可先跳過。

## 快速摘要

- 保留「構件加入分區」；每區對圍令、支撐、斜撐、角撐各選至多一個型式，並設定一個共同中心高程。型式只保存種類與材料，可供多區共用，不收納構件。
- 移除 DXF Review 獨立「高程」按鈕與四組覆蓋操作；從「設計分區與型式」完成設定。新模式一般構件的材料／高程為唯讀投影，不逐支覆寫。分區沒有某類構件時可不選該類型式。
- 托梁不強制歸區，在同一視窗獨立選型式及高程。單一托梁可關聯多區，顯示實際關聯支撐及其分區，不複製構件、不手動維護第二份關聯。
- 一般構件只有一個設定歸屬，但可跨區連接；共用圍令由唯一歸屬區決定材料／高程。跨區仍須同高程及原有幾何資格；不同方向支撐仍分區，不放寬 Solver 規則。SharedLayoutGroup 兩支 Strut 則須屬同一有效分區才有雙路計算資格，即使兩區同高程也不例外；只搬一支仍可套用／保存，不自動搬 partner 或解除 group，修正同區後按目前資料重驗恢復資格。
- 第三版舊案未含高程：開啟時保留資料與成果、不補零；進入新設定時提供可取消的整理草稿。使用者確認後才轉入新模式，混料／混高程不自動拆區或換料。

## 現況與目標

「分區」是構件的**設定歸屬**；其中的支撐子集合仍是原 `Zoning` 計算群。「型式」是某一構件種類的材料設定，可重複引用。「關聯」是既有幾何及明確人工引用形成的工程連接，與歸屬分開。「輔助構件」指目前在 Project 主要以支撐 station／角撐長度保存的托梁與角撐；本案為其補上可持久化的設定身分，不新增 Solver。

| 項目 | Before：目前程式 | After：本提案 |
|---|---|---|
| 分區／型式 | 僅支撐；一區一型式 | 四類構件可加入；每類至多一型式 |
| 高程 | Review 四組批次＋個別值，Main 三類個別值 | 分區共同值；托梁獨立值；新模式未分區者待設定 |
| 跨區 | 支撐 Zoning 與其他構件設定分離 | 設定唯一歸屬，工程連接可跨區，仍須同高程 |
| 托梁／角撐完成匯入後 | DXF 歷史／限制來源承接，無集中設定入口 | Project 保存設定身分；同一視窗可維護，不回開 completed Review |
| 舊案 | 缺清冊走 legacy，管理入口隱藏 | 保留原模式；管理入口可開轉換草稿，確認才啟用新設定 |

## 主要流程

1. 在 Main 或 DXF Review 開「設計分區與型式」，分別編輯 Project 或 Live Review，不雙向同步。
2. 在「構件型式」建立圍令／支撐／斜撐／角撐／托梁型式並選材料；在「設計分區」建立分區、選各類型式及高程，用種類切換與左右清單加入構件。
3. 在「托梁」頁獨立指定型式與高程，查看實際關聯支撐及分區。無托梁時不要求建立。
4. 確定一次提交完整草稿。允許保存未完成設定；Review 完成匯入前須讓目前未排除適用構件取得明確有效高程，一般構件因此須有分區，托梁獨立設定。型式未選可帶入 Project 待補，但不取得相關計算資格。
5. Main 設定變更保留成果排列與選用，標待驗證；沿既有全案工程 gate 及各操作準備檢查計算。跨區連接失配須定位，不自動拖動別區高程或改指定對象。
6. 舊案首次使用新設定時先整理原分區／材料；未能表達的差異明列待處理，使用者完成並確認後才原子轉換。單純 Open／Save 不自動轉入新模式。

## 不變事項

同高程仍為整數 mm 完全相等，m 輸入精度 0.001；Column 不設定高程。同區支撐軸差 `<= 5°`、From→To 同向、橫向投影差 `<= 1 mm` 拒絕、相鄰 physical Jack 間距 `>= 500 mm`、雙路／Shim／必要接點等規則不變。相同型式或高程不合併分區、不跨區協調 Jack。辨識寬度不回寫、支撐寬差 `> 1 mm` 只警告；RC 圍令不參與鋼圍令最佳化。單次 DXF 匯入、既有人工確認、來源追溯、結果歷史及統一驗證政策維持。

## Why

目前支撐型式與獨立高程操作分離，無法表達「同一區各類構件採不同材料、共用高程」。將設定集中在分區並保留跨區工程關聯，可減少重複輸入，同時支援實際跨區的托梁與共用圍令。

## What Changes

### In Scope

- **BREAKING（新設定模式）**：多種類型式、一般構件唯一分區歸屬、分區高程、唯讀材料／高程及新建待設定；不再允許新模式同區異高程或逐支材料／高程覆寫。
- Main／Review 共用三頁設定元件、完整草稿與資格／來源重驗；移除獨立高程按鈕／四組命令；缺設定造成的問題不能反向阻擋修正設定。
- 托梁／角撐的最小 Project 設定清冊、來源映射與既有衍生限制連接；五類材料定義／型式引用管理，不新增斜撐／角撐／托梁配置搜尋或採購政策。
- 新設定保存與 schema 升版、來源身分往返、舊版可讀及明確啟用新模式的整理流程。第三版是產品發布範圍，實際檔案仍依明確 schema 與原驗證辨認，不把軟體版號當 schema。
- 將型式／分區／高程變更接入統一 pending、cache／worker barrier、Main 工程草稿守衛及失敗保護；現有輸出使用共同解析值，不新增輸出欄位。

### Out of Scope

- 不同方向支撐放同區、同一一般構件多區共同決定設定、分區自動偵測／自動拆分、三維斜跨不同高程托梁或個別覆寫例外。
- 托梁／角撐的完整手動建模／幾何編輯頁、新 Solver、新成果種類、新 Excel／DXF 欄位或材料採購演算法。
- 修改 DXF 辨識幾何門檻、來源層別、工程連接容差、Solver scoring／權重／候選數／beam width／seed／搜尋階段。
- `add-double-waler-shared-layout` 與 `add-dxf-waler-splitting` 的功能及 artifacts。若先合入切割，僅對接其已成立子構件身分與設定繼承，不在本案實作切割。

## Capabilities

### New Capabilities

- `auxiliary-design-members`：托梁／角撐最小設定身分、Project 保存、托梁獨立型式／高程及跨區關聯投影。

### Modified Capabilities

- `support-design-zone-settings`：沿既有 capability 擴充多類型式、分區高程、三頁設定、資格修正、引用與原子交接，不建立重複分區規格。
- `member-center-elevations`：移除四組操作；新模式改由分區／托梁指定高程與完成條件。
- `member-elevation-persistence`：高程真相來源改為分區／托梁，Project 承接輔助構件設定，保留來源重建保護。
- `member-elevation-connections`：新模式分區同高程、跨區連接、設定變更重驗與舊模式相容。
- `project-schema-compatibility`：schema 6／設定 v2 往返、舊格式保留及明確轉換，不將未知／毀損資料降級。
- `main-project-validation`：新設定缺漏與各計算範圍的報告、共同 resolver 及托梁跨區失配定位。

## Impact

沿用既有分層與交易 ownership；擴充 Domain 設定語意及 Application 的 Project 正式設定 ownership。主要影響 `domain/support_design.py`、`application/project_data.py`、`support_design_editing.py`、`support_design_import.py`、`member_elevations.py`、`engineering_constraints.py`／`engineering_constraint_projection.py`、`material_spec_editing.py`、`project_service.py`、`infrastructure/project_persistence.py`、共用 Dialog、`main.py`，以及 `dxf_import/design_zones.py`／`review_workflow.py`／`dialog.py`／來源映射與 builder。Algorithms 仍接既有求解輸入，不負責解析分區清冊。

會改變 Domain、Workflow 及設定 state ownership 的長期描述；Solver 文件僅更新輸入來源／同區高程說明，不改搜尋規則。長期文件只在實作驗證完成後更新，本次只產出本 change artifacts。

## 已確認決策與重新評估條件

前四項分區原則與托梁關聯顯示已確認；一般構件唯一歸屬、共用圍令可跨區連接是使用者「先接受」的暫定產品決策，本提案按此規劃，不宣稱已由實案驗證。Review 完成門檻、schema 6／設定 v2、三頁介面及舊模式整理草稿是將已確認方向具體化的方案，詳見 design。若後續實案需要同一圍令由多區分別配料、每類多型式、托梁跨高程或重新定義計算群，須先修訂提案，不能在實作時擴張。
