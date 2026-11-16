# dxf-review-preview-local-refresh Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：R2／R3 適用範圍、R4 的 B2 coverage／guard／資源邊界、R5 的畫面與命中等價；R6 量測明細可先跳過。
- **P1 實作前閱讀**：本文件完整 scenarios、[構件選取規格](../dxf-review-member-selection/spec.md) R1，以及 [封存設計](../../changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws/design.md) D1～D6／z-order implementation note。
- **P2 需要時再讀**：[Pan 規格](../dxf-review-preview-pan/spec.md)、[圖層資格](../dxf-review-layer-visibility/spec.md)、[Column lifecycle](../dxf-column-association-repair/spec.md) 及 [封存驗證](../../changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws/verification.md)；Solver／辨識／持久化可先跳過。

## Purpose

定義 DXF Review 預覽在既有候選點選取及待套用端點草稿只改顯示時，如何避免不必要的全場景重建，並安全重用仍有效的基礎 coverage，維持畫面、命中、工具生命週期及下一次平移的一致性；完整互動、正常 immediate Pan 與必要 fallback 的成本都須公開驗收。

## Requirements

### Requirement: 選取既有候選點應只更新必要顯示

R2：在已完成且可顯示的場景中，同一已選構件、同一 canonical candidate data、相同 idle 模式與候選資格、相同 viewport／scale／畫布、相同正式結果與來源／基礎顯示資格，且無 active／待收尾 Pan 或其他完整更新時，選取既有 CandidatePoint SHALL 只更新候選高亮、必要暫時提示、候選列／detail 與同步選取，MUST NOT 完整重建場景、工程構件、候選基礎圖層或全場命中。其快取安全契約 SHALL 遵守 R4。

候選資料重算、替換、移除、座標變動、有效用途資格改變或因選取 hidden candidate 而 recenter SHALL 與純選取區別，沿既有完整更新／失效路徑。進入或退出選新起點／終點的模式會改可顯示候選集合，SHALL 保留完整更新；本輪不以局部化改變該資格政策。無法證明條件成立 SHALL fallback，不得憑候選 ID 存在即認定安全。

本 capability 是 Presentation 效能／一致性規則；快取與計數方式是 Implementation Detail，不改 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: idle 選取既有點與改高亮

- **WHEN** 使用者在 idle 由圖面或清單選取同一構件的既有候選點，點已在視野中且其餘 R2 條件不變
- **THEN** 該操作 FULL 次數 SHALL 為 0，基礎候選圖元 ID、位置與命中 SHALL 保持
- **AND** 高亮、候選列、detail 與必要暫時提示 SHALL 與正常完整重建等價，正式端點不變

#### Scenario: candidate data 本身變動或被移除

- **WHEN** candidate store 重建、替換、移除目前候選點，或點的位置／資格改變，即使 store 物件 identity 未變
- **THEN** 系統 SHALL 使舊顯示證據失效並完成必要完整更新，不能走純選取捷徑
- **AND** 已移除／隱藏／不適用候選點 MUST NOT 保留 stale hit 或高亮；選取失效沿原 state 同步規則處理

#### Scenario: pick 模式轉換與點選完成

- **WHEN** begin pick、cancel pick，或從 pick_start／pick_end 選點後回到 idle
- **THEN** SHALL 按新模式顯示及命中合法候選集合並保留 FULL
- **AND** 原本不適用的候選 MUST NOT 可 hit；不得把這些操作列為零 FULL 達標案例

#### Scenario: 清單候選需要 recenter

- **WHEN** 從候選清單選點且原入口因點在視野外而改 viewport
- **THEN** SHALL 保留原 recenter 與必要 FULL，不使用舊 transform 的局部提示

### Requirement: idle 端點草稿變更應只更新對應提示

R3：已選構件的既有候選資料不變，操作前後皆 idle，且符合 R2 的其餘顯示／正式場景穩定條件時，交換 pending 起終點、恢復推薦至 pending、放棄 pending 修改 SHALL 局部更新必要的端點標記、待套用線及明細，完整重建次數 SHALL 為 0。正式 geometry／端點 SHALL 保持不變，套用仍須原 Workflow 的明確驗證與提交。

關聯提示改變 SHALL 只替換受影響的 selection overlay；一般 hover／temporary line 維持既有顯示規則。本輪 MUST NOT 將 Waler adjustment、Column repair、CornerBrace repair 的工程 planning、apply／withdraw 或模式／顯示資格變動納入零 FULL 承諾。其原有直接局部提示路徑 SHALL 保留。

#### Scenario: swap restore 與 cancel pending

- **WHEN** 已有合法 pending 點對，操作前後皆 idle，分別交換、恢復推薦或放棄未套用修改
- **THEN** 僅必要提示、明細及端點互動 SHALL 更新，FULL 次數 SHALL 為 0
- **AND** 正式 Review／Project／dirty 及既有正式端點 SHALL 不變；無內容變化時沿原 no-op

#### Scenario: 改選構件帶來關聯提示更換

- **WHEN** R1 的合法局部選取由 A 切換 B，兩者有不同的柱／托梁／支撐關聯
- **THEN** A 的關聯提示 SHALL 清除，B 所需提示 SHALL 依現有資格顯示
- **AND** MUST NOT 為關聯 overlay 重建基礎 member／source hits 或產生正式幾何

#### Scenario: 套用仍為正式工程操作

- **WHEN** 使用者明確套用端點草稿或任一修補／調整結果
- **THEN** SHALL 經既有 Workflow 驗證、原子提交及必要完整更新
- **AND** MUST NOT 因先前顯示可局部刷新而跳過正式重算、revision 或確認失效規則

### Requirement: 局部刷新後的下一次拖曳必須只重用仍有效的基礎 coverage

R4：合法 R1～R3 local update 若只改 selection／candidate／association／temporary overlays，base world／culling invariants 仍有效、目前 overlay／hits／registration 已成功更新、資源資格成立且 guard 已按下列 local 契約採用，系統 SHALL 保留既有 base PreparedPanScene coverage。下一次 Pan 的目標仍在有效 coverage 時 SHALL 直接重用基礎場景，MUST NOT 僅因 overlay inventory 與 FULL 準備當時不同而先做 FULL。

**Base coverage authority** SHALL 限於仍有效的 prepared facts、source／auxiliary／engineering culled groups、目前 flags、prepared member hits、原 base viewport／scale、prepared error-hit qualification 及 base states。對應正式資料、geometry、visibility eligibility、已採用 viewport／transform／scale 未因 local 改變才可保留；新 Pan 目標 SHALL 仍按原 coverage predicate 驗證，不得因原 viewport 有效就省略目標檢查。

**Overlay inventory** 包含 candidate／candidate highlight／selection／association／temporary 及 coordinate-axis／fixed presentation items。它們在 local 後可與準備時的 item_ids／states／applied_states 不同，該差異本身 MUST NOT 使 base coverage 自動失效；目前圖元 SHALL 由既有 PreviewScene／runtime owners 正確登記，維持 layer／tags、命中與既有 world-tag move。系統 MUST NOT 為此新增第二套 overlay model、語意 mappings、完整 inventory 同步、scene graph 或 renderer execution mode。

**Guard 採用** SHALL 在成功 local 完成後重新確認 base invariants，且 overlay／hits／registration 一致、必要資源資格成立時，才採用本 change 已證明安全的 member／candidate／pending UI 差異。selection／mode guard MUST 保留；MUST NOT 在 press 無條件改為最新 state，也不得讓 candidate data 更新、mode transition、focus／visibility／formal mutation 或其他未知變動藉 guard refresh 穿過邊界。

**Resource qualification**：local 可能增加 native items 時，reuse 前 SHALL 用目前 live Canvas／現有 base group facts 做最小必要檢查，不得用舊 prepared inventory 作完整資源證明。prepared native budget SHALL 維持 5000、adoption ratio SHALL 維持 4x，計數 SHALL 沿原採用時正常 viewport predicate 與 unculled items 口徑；native count `<= 5000` 且 `<= 4 * max(normal_count, 1)` 才成立，等號允許。超界、未知資格或 registration 不完整 SHALL 沿原安全 FULL／fallback，不新增逐 overlay mapping 或改數值。

下一次 press SHALL 先完成 pending 工作及必要驗證，成功後以同次按下開始原手勢，不需重按；合法 B2 不新增準備 FULL。沒有實際位移時 MUST NOT 僅因本次 local 而新增 press／release FULL；有位移的 release SHALL 保留既有一次 final FULL。普通 hover 亦不得因本功能新增準備成本。

base invariant mismatch、focus／visibility／candidate data／mode／world geometry／viewport／scale 改變、resource qualification 失敗、stale registration、coverage 不足或 local partial/failure 時，SHALL 沿原正常 FULL／guarded fallback，不能採用未證明或半完成狀態。Candidate／selection／temporary 等 overlays 不屬 base CULLED_LAYERS，MUST NOT 用 stale overlay inventory 影響 base mask；若發現 local overlay 實際進入 culled groups，該操作 MUST 停止直接 B2 放行並停止或 fallback。

局部 request 與 active／待收尾 Pan、真實完整更新或 lifecycle 變動合併時，SHALL 依既有中斷規則保留最新合法 target。hide／destroy 清除過期工作，reopen 只重建最新狀態；若正常 renderer 可恢復 SHALL 完成必要 FULL，否則安全停止或依原生命週期延後，不認證 partial coverage、不留下可用的 stale hits、不無限重試。等待正常替換期間 SHALL 維持已採用畫面的 base mask，不能暴露預載內容。

#### Scenario: member candidate 或 pending local 完成後 immediate Pan

- **WHEN** R1 member、R2 candidate 或 R3 pending local 成功完成，base／guard／資源資格成立，使用者立即拖曳且目標 coverage 充分
- **THEN** SHALL 直接重用 base coverage，selection 當下與 press 前 preparation FULL 均為 0，圖面／hits／選取與草稿正確
- **AND** 有位移 release 保留一次 final FULL；整個正常 local→Pan→release 的 FULL count SHALL 為 1

#### Scenario: local 未 flush 前開始 Pan

- **WHEN** 合法 selection／candidate／pending local 工作仍在排程，使用者先按中鍵
- **THEN** SHALL 先完成最新 overlay／hits／registration、base／資源檢查與 guard 採用，再啟動同次手勢；符合 B2 時 MUST NOT 因 pending local 額外 FULL
- **AND** 不得讓晚到局部工作使第一步停止、回跳或要求重新按下

#### Scenario: overlay inventory 改變仍保留 base authority

- **WHEN** 合法 local 更換候選／關聯／必要 axis IDs 或 marker state，但 prepared base facts／groups／flags／member hits／base／scale／error qualification 未變且其他 B2 條件成立
- **THEN** SHALL 保留 base coverage，local 新建 world overlays 跟隨目前圖面平移，fixed 資訊按原規則更新
- **AND** MUST NOT 要求完整同步準備時的 overlay IDs／states 才允許重用

#### Scenario: 保留的 base mask 不暴露預載內容

- **WHEN** 已有視野外預載圖元，合法 local 後直接來源 state 投影，或後續 Pan 改變目前可見 groups
- **THEN** SHALL 沿原 base mask／coverage 同步顯示及合法 member／error hits，受裁切隱藏內容不得外露或可 hit
- **AND** stale overlay inventory MUST NOT 被拿來改寫 base mask，也不得誤裁切合法 local overlay

#### Scenario: local overlay 意外進入 base culled groups

- **WHEN** 對某操作的實作或驗證發現其 local overlay 被加入 base culled groups
- **THEN** 系統 MUST NOT 直接採用 B2 證據，SHALL 停止該操作或沿原 FULL／fallback
- **AND** MUST NOT 藉新增 prepared overlay model 擴張本 change

#### Scenario: guard 只採用已成功的合法 UI 差異

- **WHEN** local 待完成或已完成期間又出現 candidate data 重算、mode／focus／visibility 變更、formal mutation 或未知 guard 差異
- **THEN** MUST NOT 將其作為允許的 selection 差異認證，SHALL 保留必要 FULL／guarded fallback
- **AND** selection／mode guard 仍存在，press 不得無條件刷新 guard；partial local 不得採用新 guard

#### Scenario: live 資源資格的等號邊界

- **WHEN** local 增加 items 後 live native count 為 5000 且不超過 `4 * max(normal_count, 1)`，或剛好等於 ratio 邊界且不超過 5000，其餘 B2 條件皆成立
- **THEN** 資源資格 SHALL 成立，不得僅因達到等號而 fallback
- **AND** SHALL 使用目前 Canvas 及 base groups 的原計數口徑，不以舊 item_ids 或只計可見項目取代

#### Scenario: live 資源超界或資格無法證明

- **WHEN** 新構件候選較多使 live count `> 5000`、`> 4 * max(normal_count, 1)`，或 live count／登記／base group 資格無法證明
- **THEN** SHALL 拒絕 B2 reuse 並沿原安全 FULL／一般場景 fallback，不把低估的舊 inventory 認為有效資格
- **AND** budget／ratio／timer 不變，不新增完整 overlay inventory 同步

#### Scenario: coverage 不足或 prepared scene 原本不可用

- **WHEN** 新 Pan 目標不在可證明的 coverage，或原本沒有可重用 prepared scene
- **THEN** SHALL 沿原 coverage／正常 FULL／安全一般場景 fallback，不偽造可用 prepared authority
- **AND** 不可等 release 才補圖，也不得為維持零 FULL 放寬資格

#### Scenario: active Pan guard mismatch 與收尾合併

- **WHEN** local request 與尚未完成 Pan 合併，或已採用 local 後又發生真正 guard mismatch
- **THEN** SHALL 沿原中斷／完整更新規則，保留最新合法 target，不重用失效 base
- **AND** 舊 timer／重複 release 不得覆寫最新 viewport 或遺失其他 dirty 工作

#### Scenario: local partial 或失敗不認證完成

- **WHEN** local overlay／hits／registration 或必要資源檢查未完整成功
- **THEN** MUST NOT 採用新 guard 或 partial coverage，SHALL 正常 FULL 恢復，或在不可顯示／已銷毀時安全延後／停止
- **AND** 不使用部分 stale hits、不無限重試、不修改正式工程資料

#### Scenario: local 後 zoom 或正式更新由原 FULL 接手

- **WHEN** local 後發生一次既有 zoom 或一次正式 mutation 的必要完整更新，沒有其他獨立完整更新或 fallback
- **THEN** SHALL 只由該原 FULL 採用最新狀態，不另新增 local-recovery FULL
- **AND** 不復用舊 IDs／guard／mask，也不重播過期 local 工作

#### Scenario: resize full replacement 與生命週期

- **WHEN** local 後發生 resize、明確 full、Canvas replacement、hide／reopen 或 destroy
- **THEN** SHALL 沿各操作原視野與草稿規則重建或清理，舊 IDs／遮罩／callbacks 不得在新 Canvas 使用
- **AND** 不自行開啟、提升或搶焦點，已關閉工具不復活，不額外排入已無必要的 recovery FULL

#### Scenario: local 後 press 無位移及普通 hover

- **WHEN** 合法 local 後中鍵按下但沒有任何有效位移就放開，或僅普通 hover 後按下中鍵
- **THEN** 本功能 MUST NOT 因這些操作新增 press 前準備 FULL；無位移亦不新增 release FULL
- **AND** 普通 hover 的 coverage 及原工具草稿契約維持

### Requirement: 命中與局部圖層必須保持完整重建的可見結果

R5：R1～R3 後的圖面、疊放順序、命中、明細與工具提示 SHALL 與相同正式資料及 viewport 的正常完整 renderer 等價。member／error-source hits 在 geometry、transform、資格皆未變時 SHALL 保持，不得因任意 overlay 變動重建全場。切換 selected member 的候選集合 SHALL 僅更新相應 candidate hits；同構件純候選高亮 SHALL 保留 candidate hits。pending endpoint 互動 SHALL 使用目前有效候選及最新 pending 點，移除／隱藏／不適用 target MUST NOT 留 stale hit。

後續 Pan SHALL 沿既有 delta 更新目前實際 hit collections；base mask 改變時按既有規則更新相應 member／error hit 集合。MUST NOT 僅因 prepared overlay inventory stale 就全場 rebuild hits。

局部新增／替換／刪除圖元 SHALL 同步目前 Canvas 與 scene 登記／reverse indexes，保留既有 layer／tag 及 z-order；clear／replacement SHALL 可重複執行且不刪無關工具提示。暫時／關聯線 MUST NOT 增加正式 member 或 error-source hit 身分。不得新增通用 scene graph 或另一套 renderer 顯示資格。

Column repair SHALL 保留 current choice 作顯示依據、FULL 後重建、clear 同步索引、hide／reopen、Canvas replacement、apply／cancel／withdraw／destroy 及 no formal mutation 契約。Waler／CornerBrace 既有直接局部提示亦 SHALL 保持正確，不因本 change 的選取更新被誤刪。

#### Scenario: 分集合更新命中

- **WHEN** 依序執行 R1 改選構件、R2 同構件候選高亮與 R3 idle pending 變動
- **THEN** member／error-source hits 的位置及身分 SHALL 保持，僅 R1 更換 candidate hits；pending endpoint 互動 SHALL 對應最新點
- **AND** 舊構件候選與已隱藏目標不可 hit，temporary／association overlays 不新增正式命中

#### Scenario: 局部插入後仍有相同疊放順序

- **WHEN** 候選層或關聯線在既有圖面上增刪，或有其他工具 overlay 同時存在
- **THEN** layer／tag、有效登記、reverse indexes 及視覺遮擋順序 SHALL 與正常 full 一致
- **AND** 再次 clear 不得留下死 ID、誤刪其他工具或產生項目無限制累積

#### Scenario: Column current choice 不被局部選取或重建覆蓋

- **WHEN** 柱工具選項由初值改為 second／both，接著局部選取、full、Pan、hide／reopen 或 Canvas replacement
- **THEN** 顯示 SHALL 保持目前選項及原 subject，登記 SHALL 對應目前 Canvas；不可顯示時不建立 overlay
- **AND** 取消／成功採用／撤銷／destroy 後 SHALL 清理且不復活，只有原明確工程命令可修改正式狀態

#### Scenario: 正式資料隔離

- **WHEN** 完成局部刷新、後續 B2 Pan 重用或必要 fallback，沒有獨立工程命令
- **THEN** Review／Project 正式序列化、正式端點、確認／排除／修補決定、Solver input 及 dirty SHALL 不變
- **AND** 不執行辨識／Solver、不恢復 DesignZone annotation，工具草稿僅按使用者原操作改變

### Requirement: 效能驗收必須揭露完整互動與下一次拖曳成本

R6：驗收 SHALL 對 R1 member、R2 candidate 與 R3 實際納入的 idle pending 操作分別記錄同條件 before／after 的 total、FULL 次數、native Canvas create／delete、受影響 overlay 更新、member／candidate／error-source hits rebuild 次數及最終畫面／detail 正確性。SHALL 記錄 live native count、resource qualification 結果與 fallback 原因；total SHALL 包含真實 handler、同步明細／tree、render 與相關 Tk 工作排空，不能只量排程或停用 UI 工作。

符合局部條件、有實際顯示變更、guard／resource qualification 成立且沒有其他合併 FULL 的操作，在目前 M2 成功準備而原本每次 FULL=1 的基線下，FULL 次數 SHALL 降至每次 0，來源與工程基礎圖元 create／delete SHALL 為 0；原本已 local 的一般場景及 same-member no-op SHALL 維持零 FULL，不能算成 1→0 的改善。不對總延遲設定小於 50 ms 的保證。一般清單 refit、pick mode 或工程更新 SHALL 單列為保留 FULL 的控制案例。

SHALL 同時驗收 local-only A→B→C 與 local→immediate Pan→release，member 與 candidate 均須涵蓋，idle pending 依實際納入工具同樣核對。正常 immediate-Pan 案例在 base／guard／資源資格及目標 coverage 成立時，selection FULL=0、press 前 preparation FULL=0、coverage 充分的 sustained Pan 沿既有 M2 且 FULL=0、release FULL=1，整體 FULL=1。SHALL 分列各階段 total／count，不得只量 selection 當下，也不得取消 release 來達標。

coverage、resource、guard 或 partial local 的 fallback 案例 SHALL 保留在報告，列其次數／頻率、原因、耗時及圖元／hit 更新，不得排除或混入正常樣本掩蓋停頓；原本一般場景／fallback 的 count 按實際基線報告，不套用成功 M2 正常路徑的零 FULL 宣稱。

#### Scenario: 同條件配對量測

- **WHEN** 在同一 Y1A fixture／版本、畫布尺寸、bounds、scale、filters 及選取條件進行前後比較
- **THEN** SHALL 保存樣本、次數與時間分布並逐類核對零 FULL 及畫面／命中／detail／正式資料等價
- **AND** 缺少 native UI 驗證或 fixture 時 SHALL 明確標示限制，不能宣稱已達實機驗收

#### Scenario: 連續 local-only 選取不重建全場

- **WHEN** 分別完成合法 member A→B→C 或同構件 candidate P1→P2→P3，guard／資源資格成立且沒有其他完整更新
- **THEN** 整段 selection FULL SHALL 為 0，SHALL 核對 final screen／hits／detail 及 base native IDs 保留
- **AND** SHALL 記錄完整 UI total、live item count／資源資格及必要局部更新成本

#### Scenario: immediate Pan 首步與 release 分列驗收

- **WHEN** 分別完成合法 member 或 candidate local 後立即 Pan→release，目標 coverage／resource／guard 均成立
- **THEN** SHALL 分列 selection、press／first frame、sustained、release 的 total／count，核對 preparation FULL=0、release FULL=1、整段 FULL=1
- **AND** 一般 hover 後 Pan 不新增準備 FULL，所有案例均不得取消既有 release final FULL 美化數字

#### Scenario: fallback 與既有完整更新成本不能被排除

- **WHEN** 量測 coverage 不足、live budget／ratio 超界、unknown registration、guard mismatch 或 local partial/failure，並測 local→zoom／formal mutation 控制案例
- **THEN** SHALL 如實保留 fallback 樣本、次數與時間；zoom／formal mutation 在沒有其他獨立更新時各只由原 FULL 接手，不加 recovery FULL
- **AND** MUST NOT 把 fallback 從報告移除，或只用最快正常樣本宣稱整體改善
