# dxf-source-engineering-line-repair Spec Delta

## 閱讀導航

- **現在必讀**：「三種構件共用同一入口」、「exact source決定建立、更新或拒絕」、「採用後立即建立可繼續修改的Review member」、「採用後完整重算」。
- **條件式閱讀**：修改保存／復原時再讀「來源排除與復原」及`paused-dxf-review-source-relink` delta；修改Brace連接時再讀「Brace人工軸線與formal結果分權」。
- **可以先跳過**：CAD request stale／atomic failure scenarios可在實作transaction時閱讀；Solver、Project conversion與CornerBrace專用修補不在本capability。

## Purpose

讓使用者可對Waler、Strut與Brace的exact DXF來源指定一條CAD工程線，建立或更新一支可在Review繼續修改的member，再以目前工程狀態完整重算連接、關聯與診斷。Member建立、manual line採用、formal connection與import-ready是四個不同結果。

## ADDED Requirements

### Requirement: 三種構件使用同一個來源修補入口

系統 SHALL 對Waler、Strut與Brace提供同一個「從CAD指定工程線」入口。入口 SHALL 綁定目前ReviewItem的role與canonical exact source，且 MUST NOT 要求使用者選擇「更新既有構件」或「由來源建立」。CornerBrace MUST NOT 進入此流程。

來源處於excluded狀態時，系統 MUST 禁止指定並提示使用者先執行「復原」；復原後才可重新啟動同一入口。

#### Scenario: Strut unresolved source使用共用入口
- **WHEN** 使用者選取一個具有exact source的unresolved Strut ReviewItem並啟動CAD指定
- **THEN** 系統 SHALL 建立一個綁定該Strut source的request
- **AND** UI MUST NOT 顯示create／replace選項

#### Scenario: Excluded source必須先復原
- **WHEN** 使用者選取excluded Waler、Strut或Brace來源並嘗試從CAD指定
- **THEN** 系統 MUST 拒絕啟動request
- **AND** SHALL 提示先復原該來源

### Requirement: exact source決定建立、更新或拒絕

系統 SHALL 以role與完整canonical source handle set的集合全等判斷occupancy；handle排序 MUST NOT 影響結果，任一handle相交 MUST NOT 被視為exact match。

- 同role且只有一個exact member owner時 SHALL 更新該member。
- 沒有active member、manual subject、pending decision或exclusion占用時 SHALL 建立一支member。
- 多個owner、跨role owner、部分handle overlap、ambiguous child subject或excluded source MUST 拒絕。

一個successful source-create SHALL 只形成一支構件。既有Double Waler等一來源多child狀態 MUST NOT 被合併、取代或新增第三支構件。

#### Scenario: 零owner建立一支Brace
- **WHEN** 一個Brace exact source沒有active owner且沒有其他occupancy
- **THEN** 採用合法CAD線後系統 SHALL 建立一支Brace
- **AND** MUST NOT 建立第二支相同exact source的Brace

#### Scenario: 唯一owner更新Strut
- **WHEN** 一個Strut exact source只有一支同role member
- **THEN** 系統 SHALL 更新該member
- **AND** MUST NOT 另建source-created Strut

#### Scenario: 部分handle重疊拒絕
- **WHEN** target source handles為`A|B`，而active owner只占用`B|C`
- **THEN** 系統 MUST 以partial occupancy conflict拒絕
- **AND** MUST NOT 更新owner或建立新member

### Requirement: source-create只需要最小來源身分與合法CAD線

Source-create的必要輸入 SHALL 只有合法role、非空canonical exact source、current source fingerprint／Review revision、無衝突occupancy及一條finite、非零長度且符合既有最小長度檢查的WCS CAD線。

系統 MUST NOT 因來源是LINE、INSERT、nested INSERT、MLINE、HATCH、polyline或多handle group而禁止source-create。原始source geometry、source catalogue member、Block transform、world Z、elevation、width、material、terminal evidence、Waler winner、connection或association MUST NOT 成為建立前置條件。

系統 MUST NOT 從source layer、原始幾何、CAD Z、鄰近Waler、catalogue row或display ID推測缺少的工程資料。

#### Scenario: 失敗Block Brace可由CAD線建立
- **WHEN** Brace root INSERT因whole extent、body width或centerline辨識失敗而沒有member
- **AND** ReviewItem仍提供該role與exact root source
- **THEN** 使用者採用合法CAD線後系統 SHALL 建立一支Brace
- **AND** MUST NOT 要求先產生source catalogue member、可靠width或elevation owner

#### Scenario: 多handle來源不拆分
- **WHEN** unresolved Strut ReviewItem的exact source包含多個handles
- **THEN** 一條合法CAD線 SHALL 對完整handle set建立一支Strut
- **AND** 系統 MUST NOT 對每個handle各建一支member

### Requirement: 各角色沿用既有工程線語意

Waler的CAD線 SHALL 解讀為manual contact face；Strut與Brace的CAD線 SHALL 解讀為manual center axis。Source-created member SHALL 保留role、exact source與可取得的layer／entity-type provenance，但 MUST NOT 沿用失敗recognition的axis、width、terminal或connection verdict。

Strut沒有獨立可靠材料證據時material SHALL 保持unspecified；Waler／Strut／Brace沒有可靠width evidence時width SHALL 保持unknown。Unknown或unspecified是current member state，不得以0值假裝已知工程資料。

#### Scenario: Source-created Strut不預填terminal結果
- **WHEN** 使用者對零owner Strut source採用CAD中心軸
- **THEN** staged Strut SHALL 使用該CAD線作manual axis
- **AND** MUST NOT 預填FromWaler、ToWaler、terminal winner或association

#### Scenario: Source-created Brace不預填formal pair
- **WHEN** 使用者對零owner Brace source採用CAD中心軸
- **THEN** staged Brace SHALL 保留manual axis
- **AND** MUST NOT 在完整重算前預填Waler pair或formal verdict

### Requirement: 採用後必須完整重算目前工程狀態

系統 SHALL 在staged member建立／更新後，使用全部active sources與members依既有工程規則重新計算：terminal evidence、Waler contact face、Strut／Brace connection verdict、Candidate Points、double-support、Column／Beam association、CornerBrace attachment、duplicate、diagnostics、ReviewItems、confirmations與`can_import`。

重算 SHALL 能發現新鄰接關係，MUST NOT 只刷新repair前已存在的connection或affected-member清單。Existing member CAD edit與source repair MUST 使用同一個full-rebuild behavior；角色差異只能決定CAD線語意與重算輸入。

#### Scenario: Strut修補後發現新的Waler連接
- **WHEN** Strut的manual CAD軸線接近不同於repair前的Waler endpoints
- **THEN** 系統 SHALL 依current全部Waler重新求得FromWaler／ToWaler
- **AND** SHALL 重新計算association、double-support與CornerBrace attachment

#### Scenario: Blocking connection error仍可完成採用
- **WHEN** staged Strut或Brace的CAD線合法，但完整重算後無法得到完整formal connection
- **THEN** 系統 SHALL 提交manual axis與Review member
- **AND** SHALL 保留current blocking diagnostics並使`can_import == false`

### Requirement: 人工線取代舊幾何辨識錯誤但不隱藏新工程錯誤

成功採用CAD線後，系統 SHALL 只移除structured diagnostic identity可證明為同role、同exact source，且由被人工線取代的幾何recognition producer產生的舊issues，包括適用的centerline、outline、whole-extent、body-width、loose-source與provisional geometry failures。

系統 MUST NOT 以diagnostic message、文字關鍵字、code前綴、display ID、任一handle相交或source-wide filter刪除diagnostics。若現有diagnostic無法以producer、role、exact source與issue category可靠歸因，系統 MUST NOT 將它納入replacement scope。Elevation、material、connection、duplicate、association、CornerBrace attachment及其他未被CAD線取代的current工程問題 SHALL 由完整重算保留或重新產生。

#### Scenario: Failed Block舊辨識錯誤消失
- **WHEN** 使用者對因Block extent、width與centerline辨識失敗的Brace source採用CAD線
- **THEN** 對應的舊幾何recognition errors SHALL 從current Review移除
- **AND** current connection或elevation errors SHALL 依重算結果顯示

#### Scenario: 不相關來源診斷不受影響
- **WHEN** 修補一個Strut exact source
- **THEN** 其他source的recognition與engineering diagnostics MUST 保留
- **AND** 系統 MUST NOT 依共用handle以外的廣泛條件清除issues

#### Scenario: 同handles但不同role的diagnostic不被刪除
- **WHEN** 一筆diagnostic與target有相同handles但role不同
- **THEN** 該diagnostic MUST 保留
- **AND** source repair MUST NOT 將handle equality單獨視為producer ownership

#### Scenario: Current elevation與connection結果不在replacement scope
- **WHEN** manual line採用後current facts仍有elevation blocker，或full rebuild產生新的connection blocker
- **THEN** 這些current engineering diagnostics SHALL 保留或重產
- **AND** MUST NOT 因role與exact source相同而被recognition replacement刪除

#### Scenario: 已取代的recognition producer不得復活
- **WHEN** manual line已取代某source的geometry recognition authority，且後續再次執行full rebuild
- **THEN** 同一舊recognition producer MUST NOT 再次產生已被取代的centerline／extent／width issue
- **AND** current validation仍 SHALL 產生目前成立的工程問題

#### Scenario: 缺少可靠producer identity時停止replacement
- **WHEN** 一筆候選舊issue無法由structured fields與唯一producer family證明屬於本次被取代的geometry recognition
- **THEN** 系統 MUST 保留該issue並拒絕宣告replacement完成
- **AND** MUST NOT 以message或source-wide filter推定ownership

### Requirement: 採用後立即建立可繼續修改的Review member

成功commit後，source-created或updated member SHALL 立即存在於目前Review的Waler、Strut或Brace collection，即使仍缺elevation、width、material、connection或association。使用者 SHALL 能在Review中看見、選取、再次指定CAD線或修正其他資料。這只表示Review member已建立及manual engineering line已採用，不表示formal connection已成立或member已import-ready。

Blocking errors SHALL 只阻止完成匯入，不得撤銷成功的member、manual axis/contact face或canonical adoption decision。Member display ID MUST NOT 作為durable source identity；rebuild或resume可重新配置display ID。

#### Scenario: 缺高程的source-created Brace仍保留
- **WHEN** Brace CAD線採用成功但current source沒有elevation assignment
- **THEN** Brace Review member SHALL 留在Review且顯示既有高程requires-review blocking error
- **AND** `can_import` SHALL 為false
- **AND** connection狀態 MUST NOT 誤報成已證明零連接
- **AND** 使用者 SHALL 能設定高程後重新計算

#### Scenario: 高程完成後重新判定connection
- **WHEN** 使用者為先前缺高程的Strut或Brace完成有效高程設定
- **THEN** full rebuild SHALL 重新評估terminal與connection
- **AND** 只有此時才可依current facts產生missing、ambiguous或formal connection結果

#### Scenario: 再次指定同一Review member
- **WHEN** source-created Strut仍有connection error
- **THEN** 使用者 SHALL 能從同一入口再次指定CAD線
- **AND** 成功採用 SHALL 更新同一exact-source owner而非另建member

#### Scenario: 不完整Review member不得進Project或Solver
- **WHEN** source-created member仍有blocking error且`can_import == false`
- **THEN** Review completion與Project row conversion MUST 被拒絕
- **AND** 該member MUST NOT 進入Project或Solver input

### Requirement: Brace人工軸線與formal connection必須分權

Brace的manual CAD axis adoption SHALL 獨立於live `selection_source`、terminal verdict與formal Waler pair。完整重算只有在兩端唯一連到不同Waler並通過既有direct／extension／contact規則時，才可建立formal connection。

任一端missing／ambiguous、兩端同一Waler、超過既有extension限制或contact face未完成時，Brace SHALL 保留manual axis與Review member並維持unresolved；blocking diagnostics MUST 顯示current原因，且 MUST NOT 猜測Waler winner。

#### Scenario: 一端ambiguous仍保留人工Brace
- **WHEN** Brace CAD軸線一端唯一連到W16，另一端同時可能連到W18或W19
- **THEN** 系統 SHALL 保留人工軸線與Brace Review member
- **AND** MUST NOT建立formal Waler pair或猜測第二端winner
- **AND** SHALL 顯示blocking ambiguity

#### Scenario: 後續修正使Brace formal
- **WHEN** 使用者修正Waler或再次指定Brace軸線，使兩端唯一連到不同Waler
- **THEN** 完整重算 SHALL 將同一exact-source Brace轉為formal connection
- **AND** MUST NOT 要求重新建立source decision

### Requirement: 提交必須具原子性並接受current blockers

Repair plan SHALL 在不修改live Review的狀態下準備完整結果。Commit MUST 重驗Review revision、source fingerprint、role、exact source、occupancy、request adoption identity與staged projection。

Stale、取消、occupancy改變、invalid CAD線或任何pre-adoption failure MUST 拒絕且保持live Review零副作用。完整重算產生的current engineering blocker不是transaction failure；若plan integrity有效，系統 SHALL 原子提交member與blocking diagnostics。

#### Scenario: Stale plan零副作用
- **WHEN** plan建立後Review revision或exact source occupancy改變
- **THEN** commit MUST 拒絕
- **AND** live members、relations、diagnostics、confirmations、CandidatePointStore與revision MUST 保持不變

#### Scenario: Current blocker隨成功commit採用
- **WHEN** CAD線合法且transaction guards有效，但staged rebuild產生missing elevation或connection blocker
- **THEN** commit SHALL 原子採用member與該blocker
- **AND** `can_import` SHALL 為false直到錯誤修正

### Requirement: 來源排除與復原必須撤銷並重播同一decision

排除已修補source時，系統 SHALL 在staged rebuild中移除該source的active canonical decision、member及所有downstream effects；MUST NOT 保留hidden member影響occupancy、connections或diagnostics。Runtime request／draft MUST 被撤銷且不得持久化。

復原source後，系統 SHALL 使用保存的canonical decision重新解析current exact source，staged建立／更新一支member並走同一full rebuild。Restore MUST NOT 恢復old member ID、old connection、old diagnostics或舊factory snapshot。

#### Scenario: 排除source-created Strut
- **WHEN** 使用者排除一個source-created Strut來源
- **THEN** active Strut與其connections、associations、double-support及CornerBrace attachments SHALL 從current Review移除
- **AND** 其他來源 SHALL 以剩餘active state重算

#### Scenario: 復原後以current state重建
- **WHEN** 使用者復原具有保存decision的Brace source
- **THEN** 系統 SHALL replay相同WCS manual axis並以current Walers重算
- **AND** MUST NOT直接恢復先前的Waler IDs或formal verdict

### Requirement: 既有CAD修改與Waler來源修補不得退化

既有Waler、Strut與Brace member CAD edit SHALL 保持目前工程結果，並與source repair使用相同full-rebuild behavior。既有已可修補Waler的source-bound request、contact-face正式化、atomic commit、save／replay與error replacement SHALL 保持observable behavior；共用化 MUST NOT 留下第二套Waler主要流程。

本change SHALL 擴充人工Waler source-repair的source-create eligibility：具明確Waler role、完整exact source且occupancy無衝突的非LINE來源，在使用者明確採用CAD contact face後可建立Review member。這個擴充 MUST NOT 改變automatic Waler recognition的entity-type eligibility。

#### Scenario: Existing Strut update與source-created Strut等價
- **WHEN** existing Strut update與source-created Strut具有相同exact source、CAD axis及current surrounding members
- **THEN** 兩者的connections、associations與diagnostics SHALL 等價
- **AND** 差異只可來自update前已存在且未被manual axis取代的合法source inputs

#### Scenario: Existing Waler source repair仍通過原流程
- **WHEN** 使用者對既有可修補Waler source採用CAD contact face
- **THEN** contact finalization、current diagnostics、save／replay與atomic behavior SHALL 與共用化前一致
- **AND** 系統 MUST NOT 建立平行Waler transaction

#### Scenario: 非LINE Waler來源只在人工修補中擴充
- **WHEN** INSERT、nested INSERT、MLINE、HATCH、polyline或多handle Waler source具明確role、完整exact source且occupancy無衝突
- **THEN** 使用者明確採用CAD contact face後系統 SHALL 建立一支Waler Review member
- **AND** automatic Waler recognition MUST NOT 因此開始接受所有entity types

#### Scenario: Double Waler來源不得建立第三支
- **WHEN** exact source已被兩支合法Double Waler child占用
- **THEN** source-create MUST 拒絕建立第三支Waler
- **AND** 既有可唯一定位的child update行為 SHALL 維持
