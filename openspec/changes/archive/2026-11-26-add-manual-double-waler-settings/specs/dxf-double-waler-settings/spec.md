# DXF 圍令配對設定

## 閱讀導航

- **P0 現在必讀**：「人工新增須選擇既有圍令並保留工程邊界」「每支圍令只能占用一組設定」「配對衍生權限須綁定完整來源及目前操作」。
- **P1 實作前閱讀**：操作讀「排除與移除」「清單與詳細資訊」「雙頁草稿」；保存／續作讀「保存與恢復」及 design D5。
- **P2 需要時再讀**：planning-review 的現行程式證據；既有對稱辨識、Solver 搜尋與輸出細節可先跳過。

## Purpose

定義 DXF Review 如何由使用者選擇兩支既有圍令保存人工共用配置意圖，區分安全建立、來源占用與目前共同計算資格，並在排除、改配、來源恢復與保存時避免虛構工程權限、部分提交或遺失原始設定資料。

分類：人工意圖及新增 UI gate 為 Product contract；正式計算工程限制沿用既有 Engineering Hard Constraints；來源、保存、原子性為 Data contract，不新增 Solver Preference 或 Heuristic。

## ADDED Requirements

### Requirement: 人工新增須選擇既有圍令並保留工程邊界

圍令頁 SHALL 提供「人工新增」，小視窗有第一／第二圍令可搜尋下拉選單、摘要、預設收合詳細資訊、「加入配對」與「取消」。可選目前已辨識、未排除、role=Waler、來源唯一的 root／child／現存 split 葉節點，包含兩個原未自動配對的獨立來源。任意文字、其他角色、同一實體、非法 reference、隱藏 parent、已排除或非唯一來源 SHALL 拒絕新增（A：來源 Blocking）。同 root 的不同 child subject MUST NOT 視為同一實體。搜尋 SHALL 自然排序，只過濾選項，不改已選對象或自動選首筆。

本 capability SHALL 統一採「允許失效設定」，不採僅材料例外的首次嚴格建立。新增另須無其他組占用、不是已確定雙側均有正式支撐／斜撐／角撐關係，且不依賴非法工程線或錯誤伙伴借權；跨來源兩支必須在撤回舊 pair 權限後各有獨立合法工程線，原同源雙 child 重建須符合本 spec 的完整來源權限要求（B：組合 Blocking）。非有限／退化幾何及缺來源支持不得當作一般待驗證放行。

A／B 成立後，長差 >5 mm、高程不同／未定、平行／方向不合、材料問題及不需借權即可獨立成立工程線的 pending 關係 SHALL 可作目前失效／待驗證（C）保存，加入與套用不得僅因 C 拒絕。不得補零、反轉軸、改材料或刪關係來放行。原同源組若 pending／高程不可靠致衍生權限不能成立且無獨立工程線，仍屬 B，不能利用 C 繞過安全條件。

設定存在 MUST NOT 等同可計算。Main 驗證及計算／新候選採用 SHALL 繼續檢查全部原共同資格：既有平行、同向、有效同高程、原始長差 `<=5.0 mm` 含等號、有效材料及關係等；兩支空材料仍依原 fallback，不一律視為失效。既有 Review 完成匯入的分區／高程、工程線、blocking 問題及確認 gate 不變；不能匯入時仍可 Pause 保存意圖，不能以單支求解代替無效共同組。

人工指定 SHALL 不以自動來源寬度 >=700 mm、同 parent、對稱或 <=50 mm 間隙為門檻，不改自動辨識規則、來源證據或 Solver。配對不保證有解。

#### Scenario: 兩個獨立來源與同 root 子構件均可選

- **WHEN** 兩支不同既有圍令來源完整唯一，分別是不同 root 或同 parent 不同 child，且 A／B 通過
- **THEN** SHALL 可加入人工意圖，不要求原自動 pair，不建立新構件或合併兩 child

#### Scenario: 不合法身分拒絕新增

- **WHEN** 任一欄為任意文字、非 Waler、同一實體、隱藏 parent、排除來源、缺失／歧義來源或非法 reference
- **THEN** SHALL 停用加入並定位原因，不改外層其他草稿或 live result

#### Scenario: 同樣工程問題在首次與後續採相同意圖契約

- **WHEN** A／B 通過但首次建立即有長差、高程、平行／方向或材料 C 問題，或提交後才出現相同問題
- **THEN** SHALL 保留／允許建立完整意圖，標示目前待驗證，不自動同步輸入；完整共同計算 gate SHALL 阻擋未通過資格者

#### Scenario: 長差邊界只影響共同資格

- **WHEN** A／B 通過而原始長差為 5.0 mm 或 5.001 mm
- **THEN** 兩者 SHALL 均可保存意圖，前者通過長差單項、後者須報共同資格問題，不先取整

#### Scenario: 雙側正式關係或非法借權不能建立

- **WHEN** 兩支已確定均有正式關係，或跨來源一支只能沿用先前伙伴的 paired_face／paired_axis
- **THEN** SHALL 作 B 拒絕新增，不以舊線可排料為由宣稱獨立工程線，不刪既有連接

#### Scenario: pending 的安全邊界

- **WHEN** 兩支獨立來源各有合法工程線但某關係 pending，或原同源重建必須借權而 pending 使權限無法重驗
- **THEN** 前者 SHALL 可保存 C 意圖且不可共同計算，後者 SHALL 拒絕新增；兩者均不得將 pending 當零連接來授權

### Requirement: 每支圍令只能占用一組設定

系統 SHALL 從目前來源與完整設定衍生單一 occupancy projection，供列表、assessment、Workflow 最終草稿共用；UI 或 serializer MUST NOT 各自以 ID／handles 猜占用。serializer 只保留意圖／raw，parse 後重新 bind SHALL 使用同一 projection，不持久化 current occupancy 或 validity。

| projection 狀態 | 占用語意 |
| --- | --- |
| active | 兩支來源完整唯一且目前資格成立，占用兩支 |
| invalid_but_bound | 兩支來源仍完整唯一，但材料、高程、方向、長差、工程線或其他目前資格失效，仍占用兩支 |
| unresolved_reference | 任一端不能唯一解析，整組不占用任何目前實體，即使另一端仍唯一 |
| changed_content_requires_review | 保存舊意圖待重新建立，不占用 |
| excluded_auto | 只有普通自動排除意圖，不占用且不壓過 manual |
| draft_added | 僅在最終草稿占用兩支，不改 live |
| draft_removed | 僅在最終草稿釋放，不改 live |
| quarantined_conflict | 衝突、未知或損壞區塊不占用，不產生半組／自動 fallback 效果 |

各支最多一組。invalid_but_bound 的 A/B SHALL 阻止新增 A/C；先在草稿移除 A/B 後可依最終集合評估 A/C。A/B 與 B/A SHALL 相同，不重複或改來源類別。unresolved 記錄 SHALL 可按保存 pair key 顯示原來源及移除，不虛構 member；來源恢復後若衝突須 quarantine，不任選 winner。這是圍令契約，MUST NOT 改動既有支撐單端占用政策。

#### Scenario: 失效但完整綁定仍占用

- **WHEN** 已提交 A/B 兩來源仍唯一，但共同資格失效，使用者新增 A/C
- **THEN** SHALL 顯示 A 已與 B 設定且目前失效，拒絕新增；明確移除前不能靜默改配

#### Scenario: 草稿先移除失效組再改配

- **WHEN** 草稿移除 invalid_but_bound A/B，再新增 A/C 且新組 A／B 層成立
- **THEN** SHALL 在草稿允許，套用前重新 bind／重驗完整集合；live 至成功前不變

#### Scenario: 僅一端可解析也不猜占

- **WHEN** 保存 A/B 只有 A 可唯一識別，或兩端皆不能解析
- **THEN** SHALL 保留 unresolved_reference 紀錄但不占用任何目前 Waler，可依保存 key 移除

#### Scenario: unresolved 來源恢復產生衝突

- **WHEN** unresolved A/B 不占用期間已建立 A/C，之後 B 恢復而兩組都完整綁定
- **THEN** SHALL 保留兩份意圖並報衝突，不按來源、順序或曾經有效來選一組取得效果

#### Scenario: 序列化與顯示不另算占用

- **WHEN** 相同意圖 encode／parse 後以相同 source snapshot 重建
- **THEN** SHALL 產生相同 occupancy／partner，列表、Workflow 與新增 assessment 一致，serializer 不新增衍生占用欄位

### Requirement: 配對衍生權限須綁定完整來源及目前操作

原同源雙 child 的 paired_face／paired_axis SHALL 僅在目前 configured pair 與原證據的兩 subjects 完全一致、證據仍適用時授予。證明至少綁定原 auto assembly、真實 parent／usage、A／B subjects、evidence type、原 own face／axis、目前 terminal／side 或零關係證明、configured pair、manual／auto exclusion 狀態簽章、source fingerprint、current result／revision／operation context，以及相關辨識政策與容差。MUST NOT 只依同 root／handle、曾配過、metadata、W ID、鄰近或舊 authority 授權。

assessment SHALL 在 operation-local private projection 先撤回舊 pair 權限，再從目前來源與工程事實重驗；不修改 live result 或來源證據。設定意圖、G 號及 C 可保存 MUST NOT 自動產生權限。材料 C 若不破壞原證據可保留安全 own line，但仍不能共同計算。原權限不適用時 SHALL 撤銷借用，保留獨立真實權限／連接並明示問題，不把暫定來源軸當獨立正式線。

prepared-copy 提交 SHALL 在 publish 前重新核對 context，替換完整 result，不將舊 grant cache 帶到新伙伴。任何 failure／rollback SHALL 保持原 live 幾何、權限、引用、確認、revision 及 cache 不變。若資料不足需要新 Domain 權限、假 contact、工程容差或 joined owner 才能完成，SHALL 停止回報，不繞過。

#### Scenario: 同組排除與人工恢復

- **WHEN** 原 W1/W2 auto 被排除，之後人工重建同組且目前完整來源 proof 成立
- **THEN** 排除時 SHALL 撤回原 pair grant；重建時只恢復原證據允許的各自 own face／axis，不復活 auto、不複製真實連接

#### Scenario: 改配第三支不得殘留舊權限

- **WHEN** W1/W2 人工重建後再移除，接著新增 W1/W3
- **THEN** SHALL 先撤回 W2 相關 grant；W1／W3 只能依各自獨立工程線通過 B，若仍需 W2 權限則拒絕，不用 W2 的 face／axis／關係

#### Scenario: 再回原組也不能重用舊 token

- **WHEN** 其他占用已移除，再次人工選 W1/W2，但 source fingerprint、result、revision 或原 evidence 任一改變
- **THEN** SHALL 完整重驗；舊 token 或相同 handles 不足以重新授權

#### Scenario: assessment 與晚期失敗保持 live

- **WHEN** 只查看 assessment，或 private refresh 後／publish 前發生錯誤
- **THEN** SHALL 不修改原 live result、mutable owner 或 importer cache，不留下新 grant 或部分連接

### Requirement: 排除與移除須能以人工新增復原

自動列 SHALL 提供「排除自動配對」，人工列 SHALL 提供「移除人工配對」。解除僅移除共用意圖及其適用衍生權限，不刪兩支實體、材料、真實來源、獨立連接或成果。自動排除 SHALL 保存普通 source-pair 拒絕意圖，recognize／Pause／Resume／來源排除還原不自動配回。

移除 committed manual SHALL 留相同 pair 的普通 auto exclusion；尚未提交新增再移除 SHALL 只撤銷新增，保留 baseline 原拒絕，不新增 tombstone。復原 SHALL 透過人工新增同組；auto exclusion 不算占用、不擋 manual，不提供隱藏 accepted 或恢復自動來源捷徑。適用權限依本 spec 完整重驗。來源缺失人工記錄仍可按保存 key 移除。

#### Scenario: 排除後以人工新增同組

- **WHEN** 原 auto 已排除，人工選回相同 source pair 且 A／B 通過
- **THEN** SHALL 可建立 manual，C 問題明示待驗證，auto exclusion 保留且不覆蓋 manual

#### Scenario: committed manual 移除不自動復活

- **WHEN** 移除 committed manual 並套用，相同 auto pair 仍能被辨識
- **THEN** SHALL 保留普通 auto exclusion，UI 顯示「自動配對目前已排除，可人工新增同組重建」

#### Scenario: 草稿新增移除回到 baseline

- **WHEN** 草稿新增 pair 再移除，最終意圖與 baseline 完全相同
- **THEN** SHALL no-op，不增 revision、不新增排除、不改任何正式設定

### Requirement: 清單與詳細資訊須區別設定存在與共同配置資格

清單 SHALL 快速投影第一／第二圍令、origin、occupancy、status 與 partner，保留四欄使用者清單（來源欄區分自動／人工），不因列表 render 做全案重建。草稿標待套用，失效／unresolved／changed-content／quarantine 保留可定位摘要，不將 excluded auto 算成已設定。

狀態文字 SHALL 至少區分「已設定」「已設定但共同配置待驗證」「目前失效」「來源待確認」「未配對」「自動已排除」；不得用單一失效混淆無設定與不可算。移除 manual 後剩 auto exclusion SHALL 明示可人工重建。無選取時停用移除並提示。

詳細資訊 SHALL 預設收合，按需呈現 source subjects、長度／長差、高程、有效材料與設計解析、工程線 authority／原證據伙伴、三類真實連接及 pending、占用與各層原因。未知值明示未知，不當零／無連接。assessment 若快取 SHALL 綁 draft revision、source baseline、result revision／snapshot 及意圖簽章；套用 MUST 重算，不信任 UI 快取。

搜尋、選列、展開與收合 SHALL 唯讀，不改 live result、確認、選取、revision 或 dirty，不觸發 Solver。100／125／150% scaling 下按鈕、捲軸及 footer SHALL 可到達。

#### Scenario: 新增安全但目前不可算

- **WHEN** A／B 通過、僅有 C 的新設定在草稿或已套用
- **THEN** SHALL 顯示設定存在及共同配置待驗證、明確原因，不標可共同求解

#### Scenario: 部分來源或 changed-content

- **WHEN** 任一端 unresolved 或紀錄屬 changed-content requires_review
- **THEN** SHALL 顯示來源待確認、保存 pair key 與無占用狀態，不虛構伙伴 ID

#### Scenario: stale 詳細資訊不能授權套用

- **WHEN** 詳細資訊已快取後 result／source／revision 改變
- **THEN** SHALL 使 assessment cache 失效，套用重驗後才接受或拒絕，不採舊 UI 判定

### Requirement: 雙頁草稿須一次套用且失敗不改任一頁

支撐與圍令 SHALL 共用 revision、fingerprint、source／settings baseline 的完整 draft。小視窗加入只改外層，取消／X／Escape 不改外層其他草稿；外層取消丟棄兩頁，切頁不提交。套用 SHALL 從目前來源重算最終占用、A／B 及 D2 權限；C 可提交，保留既有失效設定不作新工程授權。

source stale、baseline／revision 改變、A／B 不成立或任一重建失敗 SHALL 兩頁皆不提交，保留 live、確認、Project、成果、dirty 與草稿；成功只 publish 一次。所有 mutable staged 資料須隔離，不能把 shallow copy 當完整隔離證明。最終 no-op 不增 revision。

#### Scenario: 兩頁變更但任一頁失敗

- **WHEN** 支撐有變更而圍令 source stale，或新權限重建後發生 late failure
- **THEN** SHALL 兩頁都不改 live，錯誤可見、草稿保留，不留下新權限或引用

#### Scenario: 只有 C 的圍令設定可提交

- **WHEN** 兩頁最終來源與安全條件成立，圍令仍有長差／高程／方向 C 問題
- **THEN** SHALL 原子提交意圖並顯示待驗證，不強制修正或禁止保存，不放寬原 import／計算 gates

### Requirement: 保存與恢復須綁定兩支來源且不保存有效判定

意圖 SHALL 保存兩支完整 source references，不保存 G、W ID、current occupancy／validity 或衍生 grant。Review v2 SHALL 以具名 owner 明確 parse／serialize 新 `double_waler_settings` 區塊（format_version 1、manual_pairs、excluded_auto_pairs），覆蓋有 result／無 result、其他 Review 修改、Pause／Complete outcome 及 recovery 路徑。缺區塊 SHALL 為空新設定，舊 suppression 繼續生效。Project schema 6、成果格式 1 維持；不得以 optional 推定泛用 unknown passthrough。

unknown version、corrupt entry 或完整綁定 A/B、A/C conflict SHALL 保留整個原 block 的 JSON 結構和值及明確診斷，不承諾 bytes／空白／鍵順序。不選 winner、不產生半組、不以 auto fallback 代替未知人工意圖；相關 block 的 pair grant／G 暫停。該 block 的所有圍令修改 SHALL 拒絕，其他 Review／僅支撐變更可在原 raw／baseline 完全保留時提交及 Save；MUST NOT 部分重寫 raw 或 Complete 時靜默丟失。序列化不得以格式清洗刪 raw entries；明確修復後才解除鎖寫。

same-fingerprint SHALL 重解兩端唯一來源，不依 W ID／近鄰猜配；unresolved 整組不占用，可按保存 key 移除。changed-content manual SHALL 只進 requires_review、無占用或工程效果；人工重建必須選目前兩支重過 A／B，同次明確處理舊待確認意圖。原 auto assembly recovery 仍沿既有兩 child 一對一證明，不改辨識政策。

Completed Project Open／Save SHALL 保留正式 rows、metadata 與歷史，不 recognition、pair refresh 或重建 G；外層 atomic save 失敗 SHALL 保留原檔。相容承諾 SHALL 明示「新 reader 可讀舊檔且新區塊可結構往返」，不保證舊程式進 Review 再存時保留新區塊。v2 安全性 SHALL 由 Task 5／Stop Gate B 的新 owner 測試證明；若無法證明，停止提出安全替代，不以 strict validation 當實作驗收。

#### Scenario: 有 result 及其他 Review 修改後仍保存新區塊

- **WHEN** 新 reader 載入合法新設定，辨識建立 result，再修改無關 Review 欄位並保存／續作
- **THEN** SHALL 完整保留意圖，新 owner 明確寫回，不因 debug-result 重建丟失

#### Scenario: unknown 或 corrupt 原樣保存且禁止部分覆寫

- **WHEN** 新設定為未知 format_version，或格式 1 的 entries 含損壞資料
- **THEN** SHALL 保留完整 JSON block、無 occupancy／pair effects，拒絕圍令修改及靜默完成；其他 Review 操作與原樣 Save 不得丟 raw

#### Scenario: 衝突資料沒有 winner

- **WHEN** A/B 與 A/C 都完整綁定而衝突
- **THEN** SHALL 保留全部原意圖與衝突原因，quarantine 整個 block，不產生任何半組或靠順序接受一組

#### Scenario: 舊資料與同來源 child

- **WHEN** 舊檔無新區塊，或新意圖含同 handles 不同 child 並重新編號後 same-fingerprint 續作
- **THEN** 前者 SHALL 不憑空建立 manual 且保留舊 suppression，後者 SHALL 仍綁原 subjects，不合併或依 W ID 搬移

#### Scenario: changed-content 不生效且不丟失

- **WHEN** compatible recovery 改 fingerprint 而帶有 manual 意圖
- **THEN** SHALL 保留 requires_review 紀錄，不取得 occupancy／G／grant；明確重新建立前不能宣稱仍有效

#### Scenario: Completed 保存與 atomic failure

- **WHEN** 只開啟／保存 Completed Project，或外層存檔在替換前後發生可回滾失敗
- **THEN** SHALL 不重辨識、不刷新 pair／G、不修改正式 rows 或歷史，metadata 結構保留；失敗依原交易保留舊正式檔
