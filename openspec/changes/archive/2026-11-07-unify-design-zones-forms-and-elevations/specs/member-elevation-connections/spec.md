# 分區高程與跨區工程連接

## 閱讀導航

- **P0 現在必讀（2 項）**：「分區不新增同高程限制」（本案修改其適用模式）與「設定歸屬不得成為跨區連接障礙」。
- **P1 實作前閱讀**：「來源整合須保留高程隔離並取消來源拆分入口」與 [高程操作](../member-center-elevations/spec.md) 交易條款。
- **P2 需要時再讀**：原 capability 的同高程、全案 gate、人工指定及結果 pending requirements 繼續適用；可先跳過搜尋與評分細節。
- **分類**：同區高程來源為明確修改的 Product／工程資料契約；既有同高程完全相等、方向／幾何資格保持 Engineering Hard Constraint。

## MODIFIED Requirements

### Requirement: 分區不新增同高程限制

此舊條款 SHALL 僅適用尚未明確轉換的 legacy／設定 v1：原 Zoning 可含不同高程 Strut，只要各自連接與分區幾何 gate 通過，不自動拆區／改名或跳過 Jack 協調。新設定 v2 SHALL 明確取代其混高程操作語意：同區四類一般構件高程必須從同一分區值解析，不接受逐支例外。不同方向支撐仍分區；同區 physical Struts 的原 `<= 5°`、From→To 同向、排序投影及全部 Jack 規則維持，不藉同高程放寬。

SharedLayoutGroup 兩支正式 Strut SHALL 屬於同一有效設計分區，才可繼續驗證既有雙路高程、pair membership、canonical orientation／axis、Support Zoning 方向、排列、Jack／Shim／必要接點及兩 lane 等資格；任一未分區或分屬不同區 SHALL 無正式雙路計算資格，即使型式及高程完全相同也不例外，不合併分區或跨區協調 Jack。同區只是計算資格的必要條件，不代表其他工程資格自動成立。

單支明確改派造成的暫時跨區 SHALL 可提交／保存，保留 SharedLayoutGroup、partner、pair origin 與歷史成果／選用，沿原 pending 政策，不自動搬 partner、解散配對或改成普通支撐。同區檢查 SHALL 由現有共同驗證依 Strut assignment、DesignZone 與 SharedLayoutGroup 推導，MUST NOT 新增 group 分區／材料／高程 authority 或持久 cross-zone invalid 旗標。改回同區 SHALL 按目前正式資料重驗，其他條件均成立即恢復資格，不要求重新配對、建立 group、匯入或 restore command。舊模式轉換遇到原同區混高程 SHALL 顯示衝突，使用者明確拆區或統一，不選第一支高程、不自動丟值。

#### Scenario: v2 區內無個別高程
- **WHEN** A 區支撐與圍令分別有已保存的舊個別值，而 v2 區高程 -3.500
- **THEN** v2 SHALL 全部以區值解析；不採彼此衝突的舊個別投影，保存時依結構驗證拒絕漂移

#### Scenario: 舊案混高程仍可開啟
- **WHEN** 有效設定 v1 的 A 區含不同高程，尚未啟用 v2
- **THEN** SHALL 原樣可讀並保留原模式；轉換草稿列出衝突，由使用者處理，不自動重分區

#### Scenario: 兩個平面同區
- **WHEN** 尚未轉換的 legacy／v1 S1、S2 高程不同，各自必要連接及原分區幾何 gates 合法
- **THEN** SHALL 保留原同區計算能力，不自動重組；v2 不接受此逐支異高程表達，轉換須明確拆區或統一

#### Scenario: 雙路兩支同區
- **WHEN** G1 由正式 S1、S2 組成，兩支都歸屬有效 A 區，且其他既有雙路資格全部成立
- **THEN** 同區條件 SHALL 通過，G1 繼續按既有雙路規則取得計算資格；同區本身不豁免其他資格

#### Scenario: 只搬一支造成跨區
- **WHEN** G1 原 S1、S2 均在 A 區，使用者只明確將 S1 改派 B 區
- **THEN** SHALL 保留可提交／保存的 S1→B、S2→A 與 G1／partner／pair origin，不自動搬 S2、不解除配對；共同驗證回報可定位的跨區 error，G1 無雙路計算資格，歷史成果／選用依既有 pending 政策保留

#### Scenario: 同高程不同區仍不合格
- **WHEN** G1 的 S1 屬 A 區、S2 屬 B 區，A、B 中心高程恰好都為 -3500 mm
- **THEN** G1 SHALL 仍因不同設計分區無雙路計算資格，不因同高程合併分區、跨區協調 Jack、自動搬 partner 或新增 group 高程同步

#### Scenario: 修正成同區恢復資格
- **WHEN** 跨區 G1 的 S2 後續也由使用者明確改派至 S1 所在的 B 區
- **THEN** SHALL 依目前正式資料重新驗證，其他既有雙路條件均成立即恢復計算資格，不要求重新配對／建立 SharedLayoutGroup／匯入或 restore command，不另保存恢復狀態或自動將歷史 pending 判定改為通過

### Requirement: 來源整合須保留高程隔離並取消來源拆分入口

吸收／刪除／替代／合併來源的辨識步驟 SHALL 繼續在作用前以有效高程隔離，包括 LINE merge、HATCH suppression、outline／rail／centerline consolidation、候選去重及工程重複檢查。不同高程獨立來源保留各自 identity，即使 XY 完全重合；未知高程不得猜成相同後合併。Waler 跨第一／第二層不合併及既有 source／root／layer scope 保護維持；同高程不授權跨來源組合。合法同高程同來源的等價 evidence 仍依原規則整合，不製造額外構件。

SHALL 不提供整合前來源個別高程／來源拆分命令，不從 CAD 圖層名稱自動推定高程或增加 DXF 用途層別。v2 新增設計分區指派 SHALL 只作用於目前可安全識別的正式構件，並非新的辨識來源分組；不可只因不同設定分區就拆開尚未辨識的原始圖元，也不可為設定高程假造工程構件。既有獨立歷史構件及來源保護保持。

#### Scenario: 分區不是來源拆分工具
- **WHEN** 同一來源的外框與中心線已合法整合成一支 Waler，使用者建立兩區
- **THEN** SHALL 不將原圖元拆成兩支或接受原始來源 ID 作為兩個構件；需先有合法獨立正式身分才能分別設定

#### Scenario: 不同高程來源與同高程跨組
- **WHEN** 已有可證明的不同高程獨立來源，或第一／第二層圍令同高程
- **THEN** SHALL 分別維持高程隔離及跨組保護，不因設定清冊重建就合併

#### Scenario: 同組來源在不同高程完全重疊
- **WHEN** 同一角色／組別的兩個獨立可辨識來源已有可恢復的不同有效高程，重跑辨識
- **THEN** SHALL 保留兩支來源及各自高程，不因最後去重、早期 LINE 合併或 HATCH suppression 遺失其一

#### Scenario: 初次整合只對整合後構件設定高程
- **WHEN** 新辨識同一斜撐外框與中心線具相同可靠有效高程且原等價整合合法
- **THEN** SHALL 保留單一構件及兩者來源追溯；v2 只指派此構件分區，舊模式只對整合後構件個別設定，均不提供來源拆分

#### Scenario: 圍令跨組在相同高程仍分開
- **WHEN** 兩個獨立圍令來源分別分類為第一層與第二層，XY 重合且高程相同
- **THEN** SHALL 沿原規格分別保留，不跨組合併；仍適用的同高程重複／競爭問題 SHALL 照常回報，組別不豁免工程檢查

#### Scenario: 其他構件不新增圖層隔離保證
- **WHEN** 使用者將兩個不同 CAD 圖層都分類為斜撐
- **THEN** SHALL 沿現有斜撐辨識及去重規則處理，不新增斜撐第一／第二層選項，也不以本次 UI 移除改變原整合範圍

#### Scenario: 舊來源高程及已分離構件可續作
- **WHEN** 舊 paused Review 保存可唯一恢復且不同高程的獨立來源，或保存同一構件的外框／中心線 owner 綁定，使用者開啟、保存及續作
- **THEN** SHALL 按原規則恢復其值、綁定及構件身分，不要求已取消的來源設定操作，不因入口移除產生新構件或重新合併已分離構件
- **AND** 原有失配、碰撞及 requires_review SHALL 依既有契約處理，不以此相容性要求繞過

## ADDED Requirements

### Requirement: 設定歸屬不得成為跨區連接障礙

Waler／Strut／Brace／CornerBrace／Beam 的工程連接 SHALL 使用當前有效高程及既有幾何／明確引用規則，不要求設定歸屬相同。一般構件仍只有一個分區決定材料／高程；被其他區支撐服務或連接不增加第二個設定歸屬。托梁獨立設定不從任一關聯區自動取值。相同高程只是必要條件，不自動建立關係，不跨區新增 Jack 比較。

前述一般 connection 的跨區允許 MUST NOT 解讀為允許 SharedLayoutGroup partner 跨區取得共同計算資格；只有同一 Support Zoning 計算單元的兩支 Strut 套前述同區檢查，generic connection 不增加 zone 相等條件。Beam 跨區服務及共用 Waler 由唯一 owner 區設定的行為 SHALL 保持。

跨區其中一側高程變更 SHALL 重建相依關係／來源限制與確認。Main 明確連接 IDs 保留並回報失配，不換最近對象；Review 自動關係沿原資格可重配，人工關係保留但失效待確認。成果仍保留＋pending，原全案新計算 gate 及範圍式結果驗證政策不變。不得為消除失配而同步改其他區、複製共用圍令／托梁或鬆綁原同高程相等規則。

#### Scenario: 共用圍令服務另一區
- **WHEN** A 區 W1 與 B 區 S1 同高程且原有限幾何／指定關係合法
- **THEN** SHALL 接受工程連接，W1 材料只由 A 區取得，B 區圍令型式不得覆寫 W1

#### Scenario: 只改 A 區
- **WHEN** A 區改高程使 W1 與 B 區 S1 失配
- **THEN** SHALL 保留 W1／S1 IDs 與 B 區值，定位兩區及高程，保留歷史待驗證；新計算沿既有全案 gate 停止
