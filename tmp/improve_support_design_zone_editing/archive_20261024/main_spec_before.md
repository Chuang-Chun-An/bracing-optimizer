# support-design-zone-settings Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「設定必須以完整草稿一次套用」、「材料變更必須同步既有成果」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義已實作設計分區與型式設定在成果歷史新流程中的交接邊界，保留清冊、輸入模式及材料來源解析，將換料立即重驗、分區拆容器與 legacy 清除改為保留方案和勾選、提示統一結果驗證，避免設定入口繼續執行舊成果政策。

目前本 capability 尚未同步至主規格，故依實際基線使用 ADDED；精確標題及原 scenarios 源自已實作 `add-support-design-zones-and-forms`，不代表本次重做設定管理。已有主規格的其他衝突使用對應 MODIFIED，完整清單見 design D8 R1。

## Requirements

### Requirement: 設定必須以完整草稿一次套用

同一設定視窗兩頁及歸屬 SHALL 使用獨立完整草稿；切頁、箭頭、失焦或 Enter 不提交正式 state。Review 確定 SHALL 重驗版本／來源／資格，只更新 Live Review；Main 確定 SHALL 重驗 Project baseline／正式 StrutIDs，經同一設定交易更新清冊、rows 及有效材料來源。Main 成果 effects SHALL 只交統一保留／pending 流程，不立即重驗材料、不拆容器、不寫 retained source。取消、失敗、過期及 no-op SHALL 保留各自原 state；Project 與 Review 不互相同步。Main 開啟前的整筆草稿三選守衛維持，普通設定提交不再增加成果清除／重驗確認，真正刪除工程構件的確認另依刪除契約。

**Reason**: 已實作設定交易會進入專用成果修改；只接一般工程修改不能阻止這條立即重驗／拆分旁路。

**Migration**: 保留原草稿、資料解析與 commit，將成果 effects 改接統一 pending API，不能保留舊鏈後再補 pending。

#### Scenario: 兩頁修改後取消
- **WHEN** 修改 T01 材料並移動多支支撐後關閉視窗或按取消
- **THEN** SHALL 丟棄草稿，正式設定、歷史、勾選及驗證完全不變

#### Scenario: 先移出再移回而沒有最終差異
- **WHEN** 草稿曾改動但確定時正規化後與原設定相同
- **THEN** SHALL no-op，不改時間／dirty／cache／驗證，不重驗或拆容器

#### Scenario: Main 確定換料及改派
- **WHEN** Main 一次確定新型式材料與支撐分區歸屬
- **THEN** SHALL 原子提交有效設定／row 投影、保留全部方案與勾選並標待驗證，Review 不變，不立即檢核排列或新增容器

### Requirement: 材料變更必須同步既有成果

型式材料、分區型式或支撐歸屬使有效材料改變時，SHALL 同步目前輸入與各畫面／材料摘要使用的材料來源，保留全部自動、人工、隱藏及多次方案的 actual pieces、身分、來源、勾選與原求解時間，把各方案與組合當前驗證標 pending。材料顯示從目前 resolver 投影，不必重寫舊計算 snapshot 以冒充新案。設定修改時 MUST NOT 檢查排列的可用料長、更新材料 issues 或直接恢復合法 verdict；材料料長／雙 Jack 可購買 Steel 分離等問題只有統一結果驗證才按新來源回報。空白材料備援與非空但無料長的 resolver／新搜尋準備 gate 保持，不因此允許搜尋或自動換料。Review 尚未交接時不修改 Project 成果；legacy 逐支改料同樣保留＋pending，但不改其編輯模式。

**Reason**: 原實作會立即重建 `invalid_steel_length`／`invalid_jack_separation` 並刷新合法性，與只提示重新驗證衝突。

**Migration**: 移除設定 mutation 上的換料重驗；當前材料仍一致呈現。既有舊檔的 saved issues 只作舊資料適配，不能在修改時當作目前新判定。

#### Scenario: 全部方案同步規格且排列不變
- **WHEN** T01 由甲改乙，A、B 區引用 T01，S1 有可見自動與隱藏人工方案
- **THEN** 所有投影 SHALL 使用目前乙材料來源，全部方案／勾選／排列保留並標 pending，不立即產生材料合法性判定

#### Scenario: 新規格缺少原方案料長
- **WHEN** 原排列為 3000／6000 mm Steel，而乙只允許 4000／6000 mm
- **THEN** 改料 SHALL 只 pending、不標新料長違規；按結果驗證後才回報 3000 piece 不符，不能改 4000 或清方案

#### Scenario: 新規格可用但原本另有問題
- **WHEN** 新材料含全部料長，但舊布局曾有 Jack／必要接點問題
- **THEN** SHALL 不在換料時清除其他 issues 或恢復綠燈；先 pending，明確結果驗證後按目前條件完整回報

#### Scenario: 再換材料修復料長
- **WHEN** 乙不含 3000，之後換到含 3000 的丙
- **THEN** SHALL 保留方案與選用、只 pending，不立即消除材料問題或發布通過；明確驗證後才更新最新判定

### Requirement: 專案模式必須以設定區塊明確分流

有效 `support_design_settings` v1 才啟用分區選單、型式／材料唯讀及 Main 設定入口，空 v1 仍屬新模式。缺區塊的 legacy SHALL 保留自由 Zoning、逐支材料編輯、Main 管理入口隱藏及原 Review 停用提示；存在但非法／未知版本區塊仍須拒絕，不移除區塊退回 legacy。新專案初始化空 v1、legacy 不自動建立清冊或透過匯入升級的規則維持。**編輯模式可不同，成果政策不得不同**：兩模式材料／分區實質修改均保留全部方案與勾選，只標 pending，不清方案、重驗材料或拆容器。

legacy 首次匯入／paused Review 沿原來源辨識、rows 與清冊缺省規則，不能因本次結果格式升版交接 v1 設定；Project／Review 模式矛盾仍在採用前拒絕。已存在 v1 的清冊、寬度比較、resolver 及附加／取代正式交接保持原契約。

**Reason**: 上游把 legacy 設定 UI 模式與成果清除政策綁在一起，會重新引入本次已取消的清除分流。

**Migration**: 只保留 UI／設定格式分流，所有正式成果 effects 接相同 pending API；不進行 legacy→v1 設定遷移。

#### Scenario: legacy 保留自由分區及逐支材料
- **WHEN** 缺設定區塊的相容舊專案在 Main 修改 Zoning／material_spec
- **THEN** SHALL 保留原自由輸入及隱藏管理入口，但成果保留＋pending，不再執行舊清除

#### Scenario: 空 v1 不被當成 legacy
- **WHEN** 手動新專案 forms／zones 都空
- **THEN** SHALL 保留新模式與 Main 設定入口，保存重開仍為 v1，不影響統一成果政策

#### Scenario: 無區塊往返不升級
- **WHEN** legacy 編輯後 Save／Save As 再 Open
- **THEN** SHALL 繼續缺設定區塊、保留編輯模式與全部歷史／pending，不補空 v1

#### Scenario: legacy 完成首次匯入仍沿原模式
- **WHEN** legacy 首次 DXF 匯入或恢復舊 paused Review 後完成附加／取代
- **THEN** SHALL 保留原材料／rows／無新清冊的交接方式；屬本次統一正式成果處理者不得回走 legacy 換料清除旁路

#### Scenario: legacy 與新 Review 設定模式矛盾
- **WHEN** legacy Project 被提供非缺省的新 Review 設定區塊
- **THEN** SHALL 拒絕並保留原狀，不藉結果格式升版升級設定或丟掉提供的清冊
