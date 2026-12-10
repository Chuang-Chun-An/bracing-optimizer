# dxf-corner-brace-body-group-selection 變更規格

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的模板例外；完整行為先讀[模板規格 T1–T7](../dxf-corner-brace-block-body-template/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：原 Requirement 全文與 Scenarios，配合[設計 D1–D6](../../design.md)。
- **P2 需要時再讀／可先跳過**：本檔未修改的原規格 Requirements；原完整演算法保持。

## MODIFIED Requirements

### Requirement: G1 分組必須保留來源權限並證明獨立本體邊界

本 Requirement 下文的完整分組證明 SHALL 適用所有完整辨識及模板建立者。dxf-corner-brace-block-body-template T1–T7 的第一版只對已由第一支完整證明單一來源單位、且目前完整圖塊內容／leaf 索引／來源範圍可唯一重綁者省略當地本體分組重算；原 root／owner 不變，未知、獨立單位或未歸屬反證不得被模板掩蓋。多單位 INSERT、散線與 composites SHALL 回原完整路徑，不因本模板能力被強制視為一支。

本規則屬 DXF recognition policy／Implementation Detail，不是 Solver Preference。系統 SHALL 僅在現行完整 canonical scope proof 的 automatic root 內建立當次 operation 的辨識單位；原 root MUST 仍是來源、authority、activity 與 elevation 容器。不同頂層 INSERT、INSERT 與外部散線 MUST NOT 因接觸或靠近而合併；同一 INSERT 內 MUST 仍檢查獨立本體分組，不能直接假定整個 INSERT 只有一支。散線的單一 handle、50 mm endpoint-nearness、raw finite-contact component 或中心軸接近均 MUST NOT 單獨授權分組。

每個已證明單位 SHALL 表示一支主體及其替代幾何解釋。系統 MUST 保存有限支持／來源對應、候選歸屬、跨區 Body／RailTrack 檢查及未歸屬來源；不能把另一個獨立本體當成同組落選者。可證明的多支本體 SHALL 分為多個單位；端板／ownership 是否跨組仍須依 G3 聯合檢查。正 gap MUST NOT 被補合、擴大容差或單獨成為切組理由。無法證明分組、候選無法唯一歸類或未歸屬部分仍有未解獨立本體證據時 MUST 保留原處理與阻擋；不得以 root 名稱、linetype 或預期結果補足證明。

上述「候選無法唯一歸類」指來源／單位關係未證明的未知情況，不包括已證明兩條 selected RailTracks 分別完整屬於兩個不同獨立單位的跨單位組合。後者 SHALL 記為 cross-unit pair，保留兩個單位 identities、各側有限支持、原 geometry／admission 真值及不屬任一單位的理由，MUST NOT 強塞進任一單位、稱作端板或作單位內 winner。只有兩單位本身及此跨來源對應均已證明時才可使用此處置；單一 Track 跨區、未知有限連續依賴或未證明獨立本體仍 SHALL 保留原路徑及原 blocker，不能用 cross-unit 標籤補證明。

未歸屬線 SHALL 保持原來源、原幾何與完整可追溯性，可供原 root Terminal／Ownership 及其他構件使用；未歸屬不表示無用或端板。合法的一側 visible-length 合格 Body MUST NOT 僅因缺少雙側完整證據而失去原有資格；無法用本 change 的保守分組證明涵蓋它時，SHALL 保留原辨識路徑與證據。缺少 G1 證明本身 MUST NOT 新增原流程不存在的 blocker，也不授權解除原 blocker。Legacy root MUST 不因本 change 改 route 或重建其原幾何／選擇。

#### Scenario: 一個 INSERT 有兩支角撐及中間來源
- **WHEN** 同一 INSERT 的兩套本體有限支持可獨立證明，中間另有不屬於兩套本體的來源
- **THEN** 系統 SHALL 建立兩個辨識單位並保存中間來源，不強制歸入任一單位
- **AND** MUST 在原 root 的完整來源上繼續檢查端部與跨組問題

#### Scenario: 原始線不接觸但同屬一支角撐
- **WHEN** 同一合法本體的有限支持有 gap，單獨 raw contact components 無法重建原完整 Body
- **THEN** 系統 MUST 保留該完整本體與原來源分組，不按接觸拆開、不填 gap

#### Scenario: 未歸屬部分有獨立候選
- **WHEN** 未歸屬部分存在另一個 admitted Body，或不能排除獨立本體／跨區支持依賴
- **THEN** 系統 MUST 保留原候選與阻擋，不得僅因其他單位已有 winner 而將它設為非阻擋落選

#### Scenario: 不同權限與高程
- **WHEN** 支持屬不同 root、role／usage、elevation、authority 或 activity boundary
- **THEN** 系統 MUST 不跨界建立單位、合併或選出共同 winner

#### Scenario: 單側可見本體
- **WHEN** 一側通過既有可見長度門檻、另一側不足，且沒有本 change 所需的分組證明
- **THEN** 系統 SHALL 保留其既有 admission 與原路徑，不得新增「兩側都達標」的 hard gate

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: G2 每單位依實際可見支持完整度選擇至多一本體

本 Requirement 下文的完整列舉、admission 後完整度排名及同分語意 SHALL 適用模板建立者、未命中與完整 fallback。僅 dxf-corner-brace-block-body-template T1–T7 的合格後續實例 SHALL 直接使用第一支唯一選中本體的局部幾何，不重新列舉全部 hypotheses／重排，也不捏造舊落選集合；當地 admission 與有限來源仍須通過。這項模板政策明確容許 T7 的量測差異，MUST 不改完整辨識的分數、1e-6 mm 精度、25 mm 或幾何量測。

本規則為已核准的 DXF recognition 選擇政策，不是 Engineering Hard Constraint 或 Solver scoring。全部合法 supports、RailTrack windows、pairs 及非等價 Body hypotheses MUST 仍完整列舉並保存；分組與排序 MUST NOT 取代 25 mm 完整列舉或改變 Body 寬度／中心線量測。只有通過既有 width、唯一 finite Waler／Strut relationship、slenderness、extension 及 visible-length admission 的 Bodies SHALL 參與單位排序。不得從零組或多組 relationship 中排名選一組。

對每個參與 Body，系統 SHALL 在其當次唯一 Waler–Strut 有限 span D 內，以 selected physical supports 在 Body 的共同縱向 frame 計算左右實際 visible interval unions。第一分數 SHALL 為兩側 union 長度之和；第二分數 SHALL 為左右 unions 的共同縱向覆蓋長度。重疊只計一次、任何 gap 不計長度、terminal portions 照實計入，不另剪中央區間。Fragment 數量、來源票數、Body 數量、最長單線、端板面積及 relationship 分數 MUST NOT 代替這兩項排序。

系統 MUST 先取距全單位第一分數最大值差 <=1e-6 mm 的集合，再於該集合取距第二分數最大值差 <=1e-6 mm 的集合；唯一剩餘 Body 才 SHALL 成為 active winner。兩分數仍有非等價同分 Body 時 MUST 保留 unresolved，不使用 ID、handle、順序或逐對傳遞近似打破同分。此數值精度 MUST 只用於分數比較，不得成為幾何合併、補 gap 或 target mapping tolerance。等價表示仍沿既有 physical identity 處理，不新增幾何合併規則。

已證明單位內的其他解釋 SHALL 保存為落選 evidence，退出獨立 host／competitor 集合；MUST NOT 要求先將它們逐一證明為幾何不可能或端板。單位無 admitted Body、同分或分組未證明時 SHALL 保留既有未解處理；不同單位 MUST NOT 合併成一個 root-wide 最長 winner。

#### Scenario: 相同總長由共同覆蓋區分
- **WHEN** 同單位兩個 admitted Bodies 的總可見長度均為 2417 mm，共同覆蓋分別為 1208.5 與 1196.5 mm
- **THEN** 系統 SHALL 選共同覆蓋 1208.5 mm 的 Body，不改其既有中心線或 width

#### Scenario: 分數精度邊界
- **WHEN** 第一分數距全單位最大值分別為小於、等於及大於 1e-6 mm
- **THEN** 前兩者 SHALL 進入第二分數比較，後者 MUST 落選
- **AND** 第二分數 SHALL 以相同包含等號的邊界決定同分集合

#### Scenario: 雙重同分
- **WHEN** 兩個非等價 Bodies 在兩層比較後均留下
- **THEN** 系統 MUST 保留 Body unresolved，輸入反向／排序不選出不同 winner

#### Scenario: 一支完整本體勝過多支短組合
- **WHEN** 同一已證明單位內可相容的短 Body 集合數量較多，但另一 Body 的第一或第二分數唯一最佳
- **THEN** 系統 SHALL 選唯一最佳 Body，不以可相容 Body 數量取代完整度

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: G3 Active 本體必須共同接受完整來源的歸屬檢查

模板本體 SHALL 依 dxf-corner-brace-block-body-template T3–T5 在目前 root 自己的完整有限來源圖接受原 Terminal／Ownership，不共用第一支 graph／outline／winner。若模板本體不通過當地 gate，SHALL 清除暫存模板輸出並完整辨識該 root 一次，仍使用有效的本 root 來源證據。這項 fallback 不把原 winner 排除後試下一名；原完整辨識選中 winner 失敗後，下文禁止改試下一名的規則仍 MUST 保持。

本規則屬 DXF recognition policy／Implementation Detail；既有 finite junction、terminal cuts、contour、polygon、板外 continuation 與端板唯一無循環分解規則 MUST 保持。系統 SHALL 將同原 root 所有單位的 active winners 一起置入原 root 的完整有限來源圖進行 Terminal／Ownership，不得逐單位截斷來源圖後各自宣告成功。未歸屬線與落選 Body 所用 raw lines MUST 保留為原始來源，可依法支持 contour、continuation 或真實反證。

落選解釋本身 MUST 不再作獨立 host／subsidiary Body／competitor；其落選 MUST 不代表「已證明附屬端板」，不得捏造 containment 或將 Ownership 狀態改成 proved。不同 active 本體共用端板、互斥支持、循環或其他既有真正 blocker MUST 維持阻擋。只有 singleton 的 ambiguous terminal contours 而無既有獨立 blocker 時 SHALL 保持既有可成立語意，不把端板完整／唯一升格為全體角撐 hard gate。

選中 Body 若後續被既有 Ownership／relationship hard gates 阻擋，系統 MUST 保留未解，不得再試下一名以消除問題。G2 proposed winner MUST 在前段 admission 後、完整來源 active Ownership 前選出；附屬資格排除 SHALL 早於最終關係重驗及正式發布，而非早於 G2 排序或前段 finite relationship probe。沒有安全分組／選擇證明的範圍 MUST 使用原有路徑、選擇順序、Ownership 及既有阻擋語意，MUST NOT 僅因缺少新證明新增 blocker。

#### Scenario: 同 root 的兩個角撐共用端板
- **WHEN** 兩個獨立單位各有 winner，但完整來源 Ownership 發現同一有限端板有多個有效宿主
- **THEN** 系統 MUST 保留 same_plate_multiple_hosts 的未解效果，不因分組成功而解除

#### Scenario: 落選線仍形成勝出本體端部
- **WHEN** 落選 Body B 的 raw line 是 active Body A 的合法 contour 邊
- **THEN** 系統 SHALL 保留該線評估 A，且 MUST 不把 B 本身恢復為 competitor

#### Scenario: 端板不唯一不代表單一主體無法成立
- **WHEN** 唯一 active Body 的 Ownership 為 unproved／ambiguous_terminal_contours，但沒有既有 multi-body 或其他完成阻擋
- **THEN** 系統 SHALL 保留該狀態並依既有資格處理本體，MUST NOT 偽造 proved

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: G4 落選事實保留但成功單位不再衍生假阻擋

本 Requirement 的完整候選保存 SHALL 適用模板建立者及完整辨識／fallback。合格模板套用者 SHALL 依 dxf-corner-brace-block-body-template T6 保存當次實際 Body、准入／歸屬／關係及來源，不捏造未列舉候選為落選／不可能／端板。模板失敗後由完整 fallback 產生的真實 blocker 及其他角色／legacy 診斷 SHALL 保持原語意。

本規則屬 typed diagnostics／Review 的 Implementation Detail。系統 MUST 保存每個 Body 的原幾何、admission verdict、stop reasons、分組證明、完整度分數、winner／落選原因及原始來源索引；不改 false admission 為 true。只有候選可唯一歸入已證明且最終成功的單位時，其落選或前段停止事實 SHALL 投影為非阻擋調查／debug 紀錄，而非獨立未解角撐。這項投影 MUST 由 structured candidate disposition 產生，不得事後依 code、root、handles 名單或格式化文字刪訊息。

無 winner、雙重同分、未歸屬的獨立本體問題、active winner 的零／多 relationship、真實跨組 terminal／ownership、高程／authority 或人工問題 MUST 保持完成阻擋。未證明分組的範圍 SHALL 保持原處理與原有 blocker，不得因缺少新證明額外拒絕原可成立結果。其他角色及 legacy 診斷全文、owner、handles 與相對 ordering MUST 保持。相同當次事實的正式與 debug 投影 SHALL 共享同一證據，不建立第二套 winner。

#### Scenario: 成功單位的停止假設
- **WHEN** 某 Body 在前段停止，但可唯一歸屬同一已證明單位，且另一 admitted winner 最終通過所有 gate
- **THEN** 系統 SHALL 保留停止原因及 provenance，僅不將該落選解釋當成另一支獨立未解構件

#### Scenario: 單位最終失敗
- **WHEN** 單位 winner 後續 Ownership 或目前關係重驗失敗
- **THEN** 系統 MUST 保留該未解及完整調查證據，不因暫時排名第一而清除完成阻擋

#### Scenario: 同代碼但不同工程問題
- **WHEN** 同一次 operation 有成功單位的落選停止紀錄，另有未證明單位的同類停止錯誤
- **THEN** 系統 SHALL 僅對成功單位使用非阻擋處置，保留後者的原 owner、handles 及阻擋

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: G5 正式結果與人工來源必須以工程身分逐筆驗收

本 Requirement 下文「全部 602 Bodies 保留、formal 幾何完全不變」等 B2 驗收契約 SHALL 適用原完整辨識；不能不加區分套到新模板 branch。dxf-corner-brace-block-body-template T1–T7 成功套用者 SHALL 保持核准樣本 formal 數、逐筆 Waler／Strut identities、原始／manual／elevation 資料及真正 blocker，容許 T7 的工程幾何 `<=0.5 mm`／本體有限範圍長度差 `<=12.0 mm` 與 T6 的候選 ledger 差異。新 Stage A SHALL 先保存目前 76 formal／602 Bodies 的完整基線及模板隔離對照，Stage F 才驗實作；不改 DXF／golden／saved corpus／核准 reference，未命中與 fallback 仍逐欄遵守原契約。

本規則屬相容性與驗收 Implementation Detail。系統 MUST 保留全部合法 Body geometry、admission 事實、來源覆蓋與 binary64 provenance；選擇只改 active membership 及其正式／調查投影。既有 formal 的中心線、width、finite relationship identities、Waler contact positions、高程及 authority MUST 不變；新增 formal 必須逐支可追溯至同一份選中 geometry 及目前唯一有限關係。

新 formal 可造成全新 import 顯示 CB 編號及 formal-first admission 收集順序變動；系統 SHALL 保持 deterministic ordering 並逐筆記錄此差異，不得用 ordinal、最近點或顯示 ID 猜配保存 target。人工／protected／pending／excluded／template／高程與 Resume／Recovery SHALL 保留既有資料與權限；無唯一原來源及工程身分映射時 MUST requires-review 並禁止自動覆蓋。Operation-local 分組與選擇 MUST 不新增 persistence schema、跨 operation cache 或持久 alias。

驗收 MUST 使用目前 B1 的 602 Bodies 基線而非舊 509 Bodies projection，並保存前後逐筆 ledger；原 reference、DXF、golden 與 saved corpus MUST 不變。新實作、正式 GUI suite 與嚴格規格驗證尚未執行前 MUST NOT 把 planning counterfactual 宣稱為 implementation verified。完整 wall time 若沒有可比較正式證據 SHALL 保持 inconclusive，不得由 active 候選減少量推估全檔加速。

Production 接線前，Stage A MUST 先在目前 snapshot 保存並技術核對隔離 counterfactual 的預期新增正式本體 physical mapping、診斷處置及 deterministic ordering 差異；規劃數量表或未落盤的舊 probe MUST NOT 代替該證據。Stage F SHALL 對照實際實作結果，MUST NOT 把事後對照冒充已先完成的前置核對。此核對 SHALL 依本 change 已核准 G1–G5 政策執行，不要求使用者重新核准相同工程政策；無法重現或政策外差異 MUST 明確保留待查，不得默改預期。

#### Scenario: 舊正式結果與新增正式結果
- **WHEN** 對核准目前 Y05 第三層資料執行本 change
- **THEN** 系統 SHALL 保留原 60 支全部工程幾何／關係／contact，重現規劃 ledger 的 16 支新增正式結果，並保留全部 602 Body 及 admission 事實
- **AND** 顯示 ID 與 admission ordering 差異 SHALL 分開列出，不混作工程幾何變更

#### Scenario: 無唯一人工 mapping
- **WHEN** 新選擇或顯示排序使保存 target 無法依原來源及有限支持唯一對應
- **THEN** 系統 MUST 保留原人工資料並 requires-review，不得把 protected／pending／excluded 改為 auto-only

#### Scenario: 其他範例與 legacy
- **WHEN** 對目前 Y29、Y1A 與 Y05 第一層資料執行本 change
- **THEN** 系統 SHALL 分別保留 74、52、65 支 formal 及既有工程關係；227、156、74 筆 Body evidence 保留，legacy route 不變

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

