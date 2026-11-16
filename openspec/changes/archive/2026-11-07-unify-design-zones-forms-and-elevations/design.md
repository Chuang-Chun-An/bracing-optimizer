# 統一分區設定的實作設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「權威設定與解析投影」、D2「共用三頁介面」、D5「兩個 owner 的原子提交」。先理解設定怎麼流動，可先跳過 payload 與舊版 adapter。
- **P1 實作前閱讀**：所有模組讀 D4「驗證範圍」；輔助資料讀 D3；Persistence／舊案讀 D6～D7。各 task group 的精確閱讀入口見 [tasks.md](tasks.md)。
- **P2 需要時再讀**：D8「驗證及並行 change」、末尾風險／部署。可先跳過 DXF 幾何辨識演算法及 Solver 搜尋／評分，它們不是本案修改目標。

## 方案摘要

保留 `support_design_settings` 欄位作相容入口，新增 format v2，承載五種類型式、四類構件的分區歸屬及獨立托梁設定。新格式由 Project schema 6 保護。分區／托梁設定是高程真相，原 row／elevation／constraint 欄位只作原子產生的相容投影，所有旁路走共同 resolver。

```text
Main dialog draft  --> Project transaction --> Project settings v2
                                              |
                                              v
                                    resolved engineering facts
                                              |
                              +---------------+---------------+
                              v               v               v
                         validation       builders        result views

Review dialog draft --> Workflow transaction --> Review source-bound settings
                                                   |
                                          one-time import mapping
                                                   |
                                                   v
                                            Project settings v2
```

## 決策對照

| Decision | 對應行為規格 | 實作／驗證任務組 |
|---|---|---|
| D1 權威設定／typed 身分 | [分區與型式](specs/support-design-zone-settings/spec.md)「分區與型式必須有明確關係」、[高程保存](specs/member-elevation-persistence/spec.md)「實際高程須有唯一來源並與批次歷史分開」 | 1、3、6 |
| D2 三頁／引用與材料用途 | [分區與型式](specs/support-design-zone-settings/spec.md)「支撐歸屬必須在同頁左右清單編輯」「型式識別碼必須可由使用者設定並同步引用」 | 1、5 |
| D3 最小輔助身分／關聯 | [輔助構件](specs/auxiliary-design-members/spec.md)全部 requirements | 2、4、5、6 |
| D4 工程 gate／計算準備 | [主驗證](specs/main-project-validation/spec.md)、[連接](specs/member-elevation-connections/spec.md)「設定歸屬不得成為跨區連接障礙」 | 3、4、8 |
| D5 原子提交／pending | [分區與型式](specs/support-design-zone-settings/spec.md)「設定必須以完整草稿一次套用」、[高程操作](specs/member-center-elevations/spec.md)「無變更與失敗不得破壞目前正式狀態」 | 3、4、5 |
| D6 版本及來源往返 | [格式相容](specs/project-schema-compatibility/spec.md)、[高程保存](specs/member-elevation-persistence/spec.md) | 6 |
| D7 舊案明確整理 | [格式相容](specs/project-schema-compatibility/spec.md)「舊設定必須經可取消草稿明確轉入新模式」 | 7 |
| D8 並行變更／驗證矩陣 | proposal「Out of Scope」及各 spec scenarios | 8 |

## 現況與限制（Context）

動機與使用者決策見 [proposal.md](proposal.md)。以下是此次已核對的程式事實，不是預計行為：

- `domain/support_design.py` 的 `SupportForm` 只有 `id/name/material_spec`，`DesignZone` 只有一個 `form_id`；`resolve_design()` 以 Strut row 的 Zoning 名稱查支撐設定。
- `ProjectDataModel` 正式 geometry tables 只有 walers／struts／braces；Waler 有材料欄，Brace 沒有材料或分區欄。`Zoning` 只在 Strut row，不能只把相同 UI 套到其他類型。
- `dxf_import/design_zones.py` 的來源指派目前只接受 `strut:`，且加入資格排除所有 error／critical。`set_support_design_settings()` 只更新清冊／revision，獨立高程 `_commit_elevations()` 才重建辨識／關係／確認，兩者必須合成一次交易。
- 托梁／角撐在 Project 主要成為支撐的 station／四個角撐長度。`engineering_constraints.py` 已有 `AuxiliarySourceFact`（來源 key、角色、幾何、高程、paired／host 資訊）與 contribution；`engineering_constraint_projection.py` 重建可追溯條件。這是擴充設定身分的既有邊界。
- `ProjectService.stage_dxf_review()` 已取得正式 role mapping，設計交接目前只用 strut mapping；完成後不回開 Review。Project serializer 目前 schema 5，結果歷史 format 1，Review format 2。
- 材料定義及庫存 UI 目前用途選單只有「支撐／圍令」。新三種類型式要有可選的材料定義，但本案沒有這三類的材料搜尋／採購規則。
- 既有 `tests/test_support_design_*.py`、`test_dxf_review_design_zones.py`、高程／輔助來源／schema3 測試提供可延伸 fixture。原同向／排序／全案缺高程 gate 已有規則，本案不得改數值。

## 設計目標與邊界（Goals / Non-Goals）

目標是讓單一有效設定解析服務供既有工程邏輯使用，並最小擴充 Project 設定身分，沒有把 Domain 或 Algorithms 接到 DXF／GUI。仍沿既有交易及 mapping，不建立通用構件編輯器、第二套 association engine 或新求解資料格式。

本案必須處理新增三種類型式與舊模式讀寫，但不建立新 Solver／材料用量／輸出 schema，也不以整理架構為由重寫所有歷史 adapter。

## 決策（Decisions）

### D1. 權威設定與解析投影

在現有 Domain 設定邊界擴充不可變 v2 模型；名稱可沿用內部 `SupportDesignSettings` 以減少無關重命名，但對外文案統一「設計分區與型式」。持久化形狀如下（列出邏輯欄位，Python 公開 API 須有 type hints）：

```text
support_design_settings:
  format_version: 2
  forms: [{id, role, material_spec}]
  zones: [{id, name, elevation_mm, form_ids}]
  assignments: [{role, member_id, zone_id}]
  beam_settings: [{member_id, form_id, elevation_mm}]

role = waler | strut | brace | corner_brace | beam
zone.form_ids = {waler, strut, brace, corner_brace}
```

`elevation_mm` 是 `int | None`，bool 不當 int；各槽／托梁型式可為 None。全清冊型式 id trim 後精確唯一，區名 trim／casefold 唯一，延續既有碰撞契約。型式 v2 不保存額外名稱；v1 相容名稱只留在舊 adapter，轉換時不以名稱合併。`(role, member_id)` 作 typed reference，避免 W1／B1／Beam ID 字串碰撞；每個一般構件最多一份 assignment，托梁不出現在 assignments。

v2 assignments 是歸屬唯一真相；Strut `Zoning` 只投影區名，Waler／Strut `material_spec` 及 `member_elevations` 是有驗證的相容投影。Brace／CornerBrace／Beam 材料從 resolver 查，不新增 geometry table 欄。實作所有 mutation 要先算完整解析值，再產生投影；載入／保存對照 canonical 設定檢查已提供投影，不 silent repair。無 assignment／未填區高程即未設定，不從投影讀回，無需增加逐支 override 字段。

新增小型 Domain 解析輸出如 `ResolvedMemberDesign`（role、member_id、zone_id／name、form_id、material_spec、elevation、readiness）；Application 提供與 Project rows／來源的 adapter。不要讓 Domain 查 DXF state 或檔案。不同 role 的 geometry facts 仍沿原 contract，不改 Algorithms 的 SupportConfig／Waler input。

**選擇理由／替代方案**：只把高程複製到 rows 會留下多份可編輯真相；在全部 row 加 Zoning／材料／型式會破壞舊 shape。獨立新 top-level `design_settings` 又與現有欄位成兩套清冊，因此選現有欄位 format v2，舊模式明確分流。

### D2. 共用三頁介面與材料引用

擴充現有中立 Dialog 的 immutable context／callback，不讓元件讀 `main.py` 或 importer。頁面與操作：

| 頁面 | 主要內容 | 提交方式 |
|---|---|---|
| 設計分區 | 區名、高程、四種類型式槽與材料摘要；種類切換；原左右清單及搜尋箭頭 | 整窗確定 |
| 構件型式 | 種類篩選、識別碼、種類、材料、引用位置；新增／刪除／改號 | 同一草稿 |
| 托梁 | 單一托梁列、型式／高程；實際關聯支撐／斜撐、分區、高程及問題 | 同一草稿 |

一般構件不在型式頁加入／移除；型式沒有構件集合。四槽最多各一型式，空類型不要求建立。從 Main 圍令／支撐／斜撐上下文均進同一 dialog；不在主 workspace 加新幾何頁。Review 移除高程按鈕、四組視窗及對應正常使用命令；不要留停用按鈕或空白占位。Main／Review v2 個別高程／材料改為唯讀，顯示來源分區；Main 既有單筆分區下拉改接同一交易。舊模式的既有個別高程相容入口保留到明確轉換，不把移除四組按鈕理解成抹除舊值。

保留使用者識別碼改號、同窗錯誤保留、箭頭操作後來源焦點／可見順序接續及支撐寬差行為。只有支撐沿既有 1 mm 黃警告，不因其他型式新增新的幾何容差或寬度門檻。純改號且有效工程事實等價沿既有 proof 轉接；不能把真換料／高程變更判作改號。

材料定義 `Usage` 選單擴充五種，role→用途是具名對照；引用鍵維持 `(Usage, Spec)`，相同字串不同用途不混用。`MaterialSpecEditing.ReferenceSummary`／rename／delete 擴充所有型式及托梁引用；仍被引用用途不得改成不相符類型，刪除不得留下 dangling reference。庫存表與兩個既有 Solver 仍只有原採購用途，不自動為新三類加 Qty／可購買長度或預設庫存。支撐／圍令選了空材料型式仍走原 fallback；沒有選型式是 readiness 不足。新三類空材料只顯示未指定，不變成新 Solver gate 或猜料。

**選擇理由／替代方案**：獨立高程視窗容易再次形成覆寫旁路；把托梁複製到多區會形成多份材料／高程。三頁仍使用一份草稿，對應使用者已確認的設定關係。

### D3. 最小輔助設定身分及單一關聯真相

新增 Project 選用 `auxiliary_design_members` format 1，條目只有穩定 id、role、display_id 與 `source_key`。角色限 beam／corner_brace；設定存 D1，不在此重複存高程／材料。幾何、paired Beam／host／target 及原來源證據沿 `EngineeringConstraintSources` 邊界承接，不在清冊建立第二份可修改幾何。

為支援「沒有有效 contribution 仍要列出托梁」及空高程，schema 6 的來源資料擴為 `engineering_constraint_sources` format 2：保留完整可靠的 source facts（包括目前不作用的正式 Beam／CornerBrace），增加其 Project 輔助 member 引用；`elevation_mm` 允許有效未設定並作 resolver 衍生投影。geometry／kind／width／原證據保持固定來源事實；sources 的高程不是獨立設定。v1 reader 原資料保持不變；v2 的 source key、輔助 id 及角色一對一驗證，nullable 高程不能傳給原限定有效高程的 predicate 當成零，而是明確無效／未作用。

`dxf_import/constraint_sources.py` 與正式 Project port 擴充輸出完整可靠輔助來源清冊，不再只保存目前貢獻到 station／角撐欄的那部分。只為已存在實體建立映射；來源 identity 碰撞仍拒絕，無 key session 值遵守原保存保護。不能用 raw handles 識別已成立的獨立子構件；沿既有身分 helper，若另一 change 合入子段則以子段 identity。

Main 用現在 Project Waler／Strut／Brace rows、設定高程及固定來源 geometry 呼叫既有純幾何 predicates 重建自動 contribution。托梁關聯頁從同一份有效 contact／contribution 投影出支撐／斜撐與區，不存 `served_zones`；既有人工引用或失效 contribution 另標待處理，保留足夠資訊定位失配。Brace-only contact 依原 `BeamBraceContact`，不生成支撐 station。需要帶入 Main 的 Brace-only 接觸來源可沿同一來源 port 保存其固定有限 path／角色引用，不能從 station 臆造。

舊無來源 scalar 不進清冊、不加 unknown source blocker；有可靠來源但缺新身分時只在 D7 整理草稿按既有 key 建候選，不重辨識 completed DXF、不依畫面同名關係猜配。手動／CAD 專案仍可設定三類正式 rows；本案不新增 Beam／CornerBrace 手動幾何建立用例。

**選擇理由／替代方案**：直接把 immutable DXF objects 放進 Application 會反轉依賴；新開完整 beams／corner_braces row 編輯與 CRUD 過大。重用來源 facts 加最小身分可支援本次設定與重驗，又保留原 scalar 特例。

### D4. 驗證範圍、未完成狀態與跨區關係

分三層處理，不把工程 gate 用在設定草稿：

1. **設定結構驗證**：型別／版本／唯一 id／typed 引用／材料用途／角色／一構件一區，以及投影一致性。失敗不能 commit／Save。合法空型式／未分區／None 高程可保存。
2. **既有基本工程 gate**：正式 Waler／Strut／Brace 缺有效高程、指定關係失配、shared 不一致等仍全案阻擋新計算／人工重算／採用與 cache。Column 豁免；來源輔助資格保持既有 scope；結果驗證沿原受影響範圍完成，不把未知資訊當有效。
3. **操作 readiness**：本次參與支撐／圍令需要相符型式與原可採購材料條件，分區方向仍只阻擋相關支撐求解。Support 端型依賴的 Waler 也須能解析其相符型式，不能把「尚未選 Waler 型式」當空材料 fallback 推定 Steel／RC；沒有被本次求解依賴的型式缺漏不擴大成全案新材料 gate。新三類沒有 Solver，空型式只提示未完成，實際關聯高程仍須正確。

新建 v2 一般構件不補零，解除歸屬移除有效投影；這會自然觸發原缺高程 gate。Main Save 仍可存。Review 完成需要全部目前未排除一般構件有有效分區高程、托梁有獨立高程，不要求先填完型式才能完成；這是集中高程來源後的明確產品行為變更，proposal 與 delta 已寫明，不沿原「未分區但可單獨填高程」旁路。

Review 加入資格以 source identity／正式幾何區分可修正設定診斷：缺分區／高程／型式與因目前高程造成的失配可開設定、指派或改高程，不先要求 `review_item_can_be_confirmed` 全通過；幾何歧義、未正式化、來源碰撞／排除仍拒絕。使用診斷 code／結構化原因，不以文字或 severity 一概放行；重建後仍有 blockers 就不能完成。維持原 warning、未人工確認可加入及失效指派待處理。

分區是設定歸屬，工程關係不加同區條件。共用 Waler 只有 owner 區給材料／高程；B 區 Strut 仍可接 A 區 Waler。托梁不隨任一服務區調高程，改 A 不拖動 B。Main 保留指定 IDs；Review 自動／人工重配權限沿原契約，回報失配但不改人工決策。

SharedLayoutGroup 的兩支 Strut 是同一 Support Zoning 共同計算單元，同區資格由既有 `main-project-validation`「分區與托梁設定須由共同解析值驗證」契約檢查：對非空 group 解析兩個正式 members 與目前 assignment；任一未分區或不是同一有效 DesignZone 即無雙路計算資格，即使兩區高程完全相同。只有同區條件通過後才繼續既有 pair membership、高程、方向／axis、排列、Jack／Shim／必要接點等資格，不在 generic connection validation 增加同區條件；沿原基本工程 gate／operation readiness 分層拒絕需要該 group 的計算／採用，不另擴大無相依操作的阻擋。

Main／Review 的單選、多選批次及搜尋篩選搬移都只改明確選取成員，不綁定 partner、不阻止單支搬移、不要求兩支同選或另開 pair migration dialog。暫時跨區可提交／保存，保留原 group、partner、pair origin 及歷史成果／選用，成果沿原 pending 政策。區一致性只由 Strut assignment＋DesignZone＋SharedLayoutGroup 推導 current validation outcome，不新增 PairZone、group owner、group 層材料／高程／分區欄位或持久失效旗標。使用者後續把另一支改到同區時，依目前正式資料重驗；其他資格均通過即可恢復雙路計算資格，不需重配對、重建 group、重匯入或 restore command，亦不因此自動將既有 pending 成果標為通過。

**選擇理由／替代方案**：強制整窗只可提交全案可計算會阻止逐步整理；將缺高程改成局部 warning 會放寬原工程 gate。選擇保留全案安全門檻、只在設定入口解除可修正問題的循環。

### D5. 兩個 owner 的原子提交及結果 effects

**Main** 擴充 `SupportDesignEditRequest` 的完整設定／typed assignments／beam settings baseline。沿原 `SupportDesignEditing.prepare()` 對 Project、results 及輔助來源做隔離 staging；先驗結構與歸屬，再產生 canonical projections，重建可追溯來源 effects。有效工程事實改變交 `history_input_changes.py` 保留全部 plan records／批次／選用／原時間並 pending，material summary／現有 export 取同一目前 resolver；不在 mutation 跑 evaluator 或寫 retained source。提交沿原 snapshot barrier／合作取消／兩類 cache／projection guard。純清冊未引用新增／同值 no-op／純改號沿既有語意比較，避免不必要地清 cache 或補 proof。

Main 整筆工程編輯一般幾何＋分區下拉要使用同次 staged outcome，不先提交一半 row 再提交設定。v2 材料／個別高程 API 拒絕直接覆寫；CAD 更新／刪除／改號同步 typed references，沿既有 ACK 交易，不能新增第二次提交或改 ACK 後回滾語意。

**Review** 不能先呼叫現行 `set_support_design_settings()` 再 `set_elevation_groups()`。新增合成的設定 stage 路徑，從 revision／fingerprint baseline 產生完整清冊與 elevation context，再沿 `_commit_elevations()` 的隔離辨識／人工 replay／derived-state rebuild／confirmations 路徑準備完整 candidate。rebuild 後重新確認 typed source assignments 是否仍可唯一對應，失去資格者保留待處理，不按舊顯示碼轉交。全部成功才一次替換 workflow state／revision，失敗維持原 state，projection 失敗沿現有 guard。

初始識別不因空 v2 新建為零：需要在來源整合前提供未設定／可靠既有高程 context。保留同來源等價 evidence 的既有合法整合，不能改成跨未知獨立來源合併。重建若受來源高程影響，走既有 replay key／來源匹配保護，不改幾何 tolerances。

實作上區分來源圖元去重與工程同高程資格：v2 來源準備可在既有完整幾何去重條件成立後，建立尚無高程紀錄／獨立身分的圖元之共同 subject，或重建完整 handle 集合完全相同的既有 subject；不向 `reading()` 提供臨時零值，`compatible()` 仍拒絕未知高程。已有高程紀錄、獨立來源、碰撞／不可用來源或部分重疊既有 owner 時，不走未設定來源去重分支。保存時來源 alias 不升格為獨立構件；完整正式 owner 及其 handles 仍保留來源保護，未設定狀態亦能 Pause／Resume。此分離修正初始化接入既有辨識的回歸，不修改線段／path 的幾何判定與容差。

**選擇理由／替代方案**：兩次提交會讓中間資料出現新分區舊高程、部分確認失效或結果漂移；禁止分開呼叫再以 UI 順序補救。共用語意解析但 owner／提交 adapter 仍分開，不同步 Main 與 completed Review。

### D6. Persistence 與 schema 6

沿 `ProjectService` hydration／payload 與 `ProjectSerializer` 原子檔案交易新增明確 codec，不在 GUI 寫 JSON。schema 6 才可承載 settings v2、auxiliary registry v1 與 constraint sources v2；result format 1、Review 外層 version 2、既有 input row shape 不變。Review 內設定 v2 使用來源綁定 refs，不把 Project 正式 ID 直接塞回 Review；pause state 的來源層版本與 codec 必須可明確識別，非法版本拒絕。

`support_design_settings` 缺省／v1 及 constraint sources v1 都保留舊 codec，與 v2 分流。schema 6 可以是未轉換舊模式，這只代表目前可讀檔案上限，不代表使用者已啟用新設定。Open 不轉換模式、不 dirty；Save 統一寫 6，但清冊仍可保持原缺省／v1。版本 3／4／5 adapter 原已支援讀取能力保持，不對軟體「第三版」另作猜測。

新模式保存驗證涵蓋 canonical settings、三類投影、輔助 registry↔source facts、材料引用、全部 typed refs；拒絕矛盾，不自動 prune／repair。未設定 None 是合法資料；有 map entry 時必須為有效 int，不為了表達未設定硬填 0。未完成設定及 invalid／pending results 可保存，不能在 Save 做工程重驗。schema 3 原成果／scalar Jack／多選衝突 adapter 保持原契約。

首次 DXF 附加／取代擴充同次 role mapping port：附加型式碼全清冊精確碰撞及區名 casefold 碰撞維持拒絕；內部分區／輔助 ID 可重配但先保留未撞 ID，對所有引用同次轉換。取代淘汰舊設定／投影，保留材料／庫存與既有首次匯入成果政策。模式矛盾不透過匯入自行轉換；Project completed 不新增匯入／resume。

**選擇理由／替代方案**：僅升設定 format 而不升 Project schema 會讓舊 reader 可能忽略新輔助清冊。schema 升版是保護設定的必要變更，不涉及新成果格式或通用遷移工具。

### D7. 舊案明確整理與採用

整理在管理 dialog 的隔離草稿發生，不在 Open。對第三版缺高程舊案：保留原 Strut Zoning 名稱作候選分區，原可確定材料帶入相符種類候選型式，沒有高程就 None；Waler／Brace 的 owner 不從連接推定，讓使用者明確指定。legacy／v1 不因開窗就被改成 v2。具名差異表列出每個原材料／高程與候選新值，使用者在草稿明確改派／拆區／統一後，再由確定摘要表達採用意圖。

一區原混料或支援的未發布 v1 混高程不能自動選代表值。原非空材料或有效高程的差異必須處理後才能完成轉換；這是保護原資料的轉換門檻，不是要求全部新設定可計算。例如第三版全部原材料已保留，但高程原本都沒有，允許確認轉換並保存待設定；有材料的 Waler 沒有 owner 而新模式會丟材料，則需要明確指派或明確接受新材料，不能用留白隱含丟棄。

可靠既有 auxiliary source facts 可建立候選身分；沒有可靠來源的 scalar 保持原值，不從 station／顯示碼造 geometry。已有 v1 全部未使用型式／空區也帶入候選，不按用途猜成其他種類；原支撐型式映成 strut role。存在不能保留的非空資料要在差異表處理，不默默省略。已有 paused Review 的轉換由同一外層 Project transaction 同時 stage mode marker 與該 Review 的整理設定；只保持 owner 各自內容，不拿 Project 代替 Review。若當次無法安全建立一致新模式，保留原模式並指出具體待處理，不產生 v2／legacy 混搭後才在匯入失敗。

確認時沿 D5 一次採用 v2＋projections＋results pending，dirty；仍保留歷史計算時間、人工／隱藏方案與選用，不搜尋／evaluator。取消或任何失敗保留原完整 state。Save 才寫入 6；部署不批次改寫使用者檔案。舊專案可繼續只讀／匯出舊成果，重新計算仍要原高程／工程資格，不因「已轉換」就標通過。

**選擇理由／替代方案**：自動按材料拆區可能改變 Jack 協調範圍；把所有舊案設零會改工程含義。明確差異草稿可保留資料並允許使用者決定分區。

### D8. 驗證矩陣與其他進行中 change

基於現有測試增加 spec 對應案例，先測純設定／resolver，再測交易、Review 來源、GUI、往返／轉換，最後工程回歸與 boundaries。具體模組見 tasks，不留泛用「先研究程式」工作。主要矩陣：

- 四類同區同高程、五種類型式、空種類／空材料 fallback、跨區共用型式不同高程、錯 role／多區／壞引用；純改號／移回 no-op。
- 相同高程跨區 Waler／Beam 正常、只改一區失配、不拖動對區、同高程不同向仍分區、shared partner 不自動移、RC／方向／500 mm 邊界不變。
- Review 缺高程可進設定、幾何／來源歧義仍拒絕、來源同名不繼承、重辨識／pause／resume／completed 一次性正式 mapping、無有效 contribution 的輔助資料仍保存。
- 舊 schema 3 fixtures 含普通／雙路／零 Jack／多 Jack／人工 Waler／無來源 scalar；只開／只存不轉換、混料／混高程差異、取消／stale／失敗不破壞、確認後 pending／schema6 往返。
- 單支／分區支撐、單支／全圍令、cache／人工 editor／結果驗證／現有匯出使用相同有效設定；mutation 不呼叫 evaluator、source rebuild 不刪人工 scalar。

`add-dxf-waler-splitting` 目前是未完成提案，含「子段繼承高程／材料、不增加圍令分區」舊邊界；本案明確改成 v2 owner 分區，但不改其 artifacts 或實作切割。若切割合入，新增 child 初始繼承父 owner／型式解析值，不能僅憑 shared handles 合併設定；取消時依其既定原子交易同步受撤回子身分，需增加相容回歸。`add-double-waler-shared-layout` 目前只有 scaffold，沒有可套用工程契約，不推定共享規則；若它後續引入新 constraints，先重對齊本案設定引用及測試，不自行發明。

## Architecture Alignment

沿用 Presentation → Application → Domain，Application → Algorithms；Infrastructure 實作既有保存／來源 port，DXF 維持自身 models／geometry／recognition／validation／workflow／dialog 責任。變更的是設定資料模型及 Project 對已匯入輔助設定的 ownership，不改依賴方向。

- **Domain**：不可變 typed 設定、唯一性／引用／數值規則、純 resolver、既有純幾何 predicate；不讀來源檔、Tkinter 或 Project workflow。
- **Application**：Project 解析 adapter、來源清冊 port、完整 staging／baseline／pending／validation／匯入 mapping；不帶 GUI 控制項。
- **Infrastructure**：版本 codec、原子保存與資產管理，不定義工程連接規則。
- **Presentation**：三頁完整草稿、唯讀來源／關聯投影、舊案差異摘要，不計算相鄰／station 或複製工程 gates。
- **DXF subsystem**：source-bound 設定、來源身分／辨識重建／Review 資格／確認與 Project port，不直接寫目前 Project。
- **Algorithms**：既有 Support／Waler 輸入／搜尋／評分保持，不解析新清冊或新增輔助構件 Solver。

## 風險與取捨（Risks / Trade-offs）

- **歸屬與連接容易混淆** → 顯示來源區及實際連接區，跨區不改 owner；暫定的共用圍令單一歸屬以實案驗證。
- **新建不補零及完成需分區增加設定步驟** → 明確待設定提示、可暫存、缺高程不阻擋進設定；不以猜高程換操作便利。
- **有來源事實但無有效 station 的托梁可能遺失** → 匯入保存完整可靠輔助 facts，清冊不依目前 contribution／成果存在。
- **清空高程與原個別空白 no-op 不同** → v2 欄位明示「留白＝未設定」，舊模式保持原語意，整窗確認摘要顯示變化。
- **新三類材料用途與既有採購用途不同** → 定義引用擴充、採購不擴充，沒有來源／規格時不猜值。
- **舊模式與新模式分流維護成本** → 僅沿既有 codec 加明確轉換，不提供逆向降版、泛用遷移或第二套工程 evaluator。
- **來源重建改身分可能產生新設定失配** → stage 後重新綁定與檢查，來源證明／collision／requires_review 保護不放寬。

## 遷移與交付（Migration Plan）

先完成 Domain／來源 port 與驗證，再接兩個 owner 交易及 UI，最後保存及明確舊案整理。實作完成前不更新長期文件為新行為；驗證後局部更新 README、DOMAIN、ARCHITECTURE、WORKFLOW，SOLVER 只改輸入與分區高程說明。

部署不掃描改寫舊檔，第一次明確 Save 才寫 schema 6。回退程式時使用仍未被覆寫的原案／原保存備份，不能讓舊程式讀 schema 6 後忽略設定；本案不承諾自動降版。測試失敗或 spec／實作衝突先修正本 change，不能修改 Domain 硬限制迎合現有程式。

## 未決事項（Open Questions）

沒有阻擋實作的產品未決問題。確切控制項寬度、欄位排序及內部類別命名可在不改本規格的範圍內調整；一般構件多區共同設定、每類多型式及跨高程托梁均不屬可自行決定的實作細節。
