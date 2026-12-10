# Tasks

## 實作前閱讀

- **Group 1 共用target／occupancy**：讀[proposal](proposal.md)「不變事項」、[design](design.md) D1／D2，以及新spec「exact source決定建立、更新或拒絕」。
- **Group 2 Canonical intent model**：讀design D6與`paused-dxf-review-source-relink`的canonical intent、strict hydrate與版本Requirements。
- **Group 3 Staged member policy**：讀design D3／D5，以及新spec「source-create只需要最小來源身分與合法CAD線」、「採用後立即建立可繼續修改的Review member」。
- **Group 4 Stop Gate A**：讀design「Stop Gate A」全文；Gate未通過前可以先跳過full rebuild、persistence與UI實作。
- **Group 5 Full rebuild／diagnostic ownership／transaction**：讀design D4／D5、新spec「採用後必須完整重算」、「人工線取代舊幾何辨識錯誤」及「提交必須具原子性」。
- **Group 6 Stop Gate B**：讀design「Stop Gate B」全文及新spec的缺高程、Project／Solver邊界Scenarios。
- **Group 7 Capture／replay／recovery**：讀design D6／D7與`paused-dxf-review-source-relink`全部Requirements。
- **Group 8 Stop Gate C**：讀design「Stop Gate C」全文；Gate未通過前可以先跳過CAD bridge與Dialog。
- **Group 9 CAD bridge／Dialog**：讀design D8及新spec「三種構件使用同一個來源修補入口」。
- **Group 10 文件／整體驗證**：回讀proposal、兩份spec、design Risks／Migration Plan；確認未修改Solver、Project conversion、CornerBrace專用repair或automatic recognition規則。

## 1. 共用 target 與 exact-source occupancy

- [x] 1.1 在修改前以`.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_source_repair tests.test_dxf_waler_source_repair_ui tests.test_cad_repair_envelope -v`固定既有Waler source repair、request handshake、staged commit與replay基線；失敗即停止Apply，不另建Waler平行路徑。
- [x] 1.2 在`dxf_import`新增無Dialog依賴的共用source repair target與canonical exact-source helpers，保存role、完整normalized handles、fingerprint、base revision與occupancy signature；以參數化tests驗證handle排序無關、多handle不拆分、unknown role與空source拒絕。
- [x] 1.3 實作三態occupancy resolver，掃描Waler／Strut／Brace members、split／Double Waler child、manual subjects、pending decisions與excluded sources；以tests驗證zero owner=`create`、唯一同role exact owner=`update`，multi-owner、cross-role、partial overlap、excluded與ambiguous child subject=`reject`。
- [x] 1.4 將既有Waler target／occupancy遷移至共用contract，保留role-specific contact policy；執行既有Waler source repair與split／Double Waler tests，確認existing child update可用且source-create不新增第三支Waler。
- [x] 1.5 固定source catalogue與SourceGeometry只作provenance而非occupancy／factory authority；以tests建立同source多筆catalogue、缺catalogue及不同geometry rows案例，確認不選winner且合法exact source仍可進source-create。

## 2. Canonical adoption intent model 與嚴格hydrate

- [x] 2.1 在`dxf_import/models.py`的`SourceManualOverride`加入單一optional canonical source-engineering-line adopted intent，保留type hints與既有欄位；以model tests驗證Waler／Strut／Brace合法row及exact source normalization。
- [x] 2.2 在`dxf_import/source_exclusion.py`實作strict row parser：canonical欄位只接受boolean，true必須有合法role、source、selection source與WCS endpoints；以tests驗證錯誤型別、missing endpoints、unknown role及非Waler legacy flag不產生authority。
- [x] 2.3 在hydrate邊界將合法legacy Waler `waler_engineering_line_formalized == true`正規化為canonical intent；以tests驗證canonical／legacy同值去重、衝突row拒絕、legacy資料只replay一次且不建立第二支Waler。
- [x] 2.4 保持沒有canonical intent的既有generic manual geometry只作existing-member replay；以舊fixture與unit tests確認不會因WCS endpoints存在而自動升級為source-create。

## 3. 最小建立基線與三角色 staged member policy

- [x] 3.1 建立共用最小baseline，只要求role、exact source、current fingerprint／revision、無衝突occupancy與合法非零WCS線；以tests驗證LINE、INSERT、nested INSERT、MLINE、HATCH、polyline與多handle source都不因entity type被拒絕。
- [x] 3.2 泛化Waler source factory，使CAD線直接提供manual contact face、width unknown且material可空，不再要求top-level LINE source geometry；固定既有可修補Waler的contact-face、正式化、save／replay與error replacement結果，並新增非LINE source-create測試，確認automatic Waler recognition eligibility沒有改變。
- [x] 3.3 實作無workflow state的Strut staged factory／policy，以CAD線建立manual center axis，保留source provenance且不預填terminal、Waler winner、association、width或material；以tests驗證missing catalogue／elevation／width／material仍能建立一支Strut Review member。
- [x] 3.4 實作無workflow state的Brace staged factory／policy，以CAD線建立manual center axis，保留source provenance且不預填Waler pair或formal verdict；以tests驗證failed Block、missing catalogue／elevation／width仍能建立一支Brace Review member。
- [x] 3.5 讓三角色factory經同一role-policy dispatch被共用transaction呼叫，CornerBrace與unknown role明確拒絕；以參數化tests確認沒有`create_strut`／`create_brace`角色專用workflow入口。
- [x] 3.6 在staged result內依既有W／S／B規則配置不衝突display ID，commit前不消耗live ID且不把ID設為durable authority；以resume／rebuild tests驗證相同exact source可重新編號而relations仍正確。

## 4. Stop Gate A：Target、occupancy與Review member建立

- [x] 4.1 執行無Dialog Gate A matrix，證明三角色stable target、handle排序無關、多handle不拆分、create／update／reject三態及LINE／INSERT／nested INSERT／MLINE／HATCH／polyline／多handle eligibility；任一失敗即停止，不進Group 5或Group 9。
- [x] 4.2 驗證missing elevation／width／material不阻止Review member建立，且factory不從source geometry、layer、CAD Z、鄰近Waler或catalogue row補猜；以field-level assertions確認unknown／unspecified保持明確。
- [x] 4.3 驗證staged ID不污染live allocator、Double Waler不建立第三支、CornerBrace不進共用入口；以transaction前後snapshot確認failure零副作用。
- [x] 4.4 驗證帶blocking error的Review member可存在於Review collection，但`can_import == false`且`DXFImportResult.to_project_rows()`拒絕；以application／boundary test確認不會進Project conversion或Solver input，完成後記錄Gate A通過證據。

## 5. 共用完整重算、diagnostic ownership 與 transaction

- [x] 5.1 先在既有Waler／Strut／Brace CAD edit tests加入characterization，固定geometry、terminal/contact、connections、Candidate Points、association、double-support、CornerBrace attachment、duplicates、diagnostics、confirmations、revision與`can_import`，建立抽取前oracle。
- [x] 5.2 建立diagnostic producer／consumer ledger，逐一列出預計替換的centerline、outline、whole-extent、body-width、loose／provisional code family之實際producer、role、exact-source ownership、category與重產consumer；測試證明既有`ValidationMessage`欄位足夠的項目，欄位不足者先補operation-local structured origin，禁止message、文字關鍵字、code前綴、display ID或source-wide filter。
- [x] 5.3 從existing candidate edit與Waler formalization整理一個staged full-rebuild operation，依`manual geometry -> terminal/contact -> connections -> double support -> associations/CornerBrace -> duplicates/diagnostics -> Review projections`執行既有helpers；以5.1 tests逐欄驗證結果等價。
- [x] 5.4 將existing member CAD edit與common source repair接到5.3同一operation，移除source-repair downstream shortcut；以等價輸入比較existing Strut update與source-created Strut的connections、associations及diagnostics。
- [x] 5.5 實作producer-scoped diagnostic replacement；以tests驗證同role＋exact source的已證明舊centerline／extent／width issue移除，同handles不同role、其他source、elevation、material、current connection、duplicate、association與CornerBrace attachment issues不被誤刪，且stale producer在再次重算不會復活。
- [x] 5.6 實作高程dependent connection語意：缺必要高程或高程requires-review時沿用`ELEVATION_RELATION_REQUIRES_REVIEW`作主要blocker，不產生確定的`STRUT_NOT_CONNECTED`／`BRACE_NOT_CONNECTED`零連接結論；以tests驗證設定高程後full rebuild才產生missing、ambiguous或formal connection結果。
- [x] 5.7 驗證Strut 0／1／2端、ambiguous Waler、新鄰居、double-support與CornerBrace attachment重建；執行新增source repair tests、`tests.test_dxf_manual_double_support`及相關CornerBrace attachment tests，確認current blocker可commit且`can_import == false`。
- [x] 5.8 驗證Brace direct、`<= 600 mm` extension、`> 600 mm`、單端、同一Waler、contact incomplete與W18／W19 ambiguity；執行`tests.test_dxf_brace_waler_extension`及新增regression，確認manual axis與Review member保留，只有兩端唯一且不同才有formal connection。
- [x] 5.9 在`dxf_import/review_workflow.py`實作共用plan／commit API：plan完整stage member、full rebuild、problems、ReviewItems、confirmations與CandidatePointStore；commit重驗revision、fingerprint、role、exact source、occupancy、request adoption與projection signature再state swap；以failure-injection、stale、double-commit與late-failure tests驗證rollback及零副作用。
- [x] 5.10 增加Y29 source `642`或等價canonical failed-Block regression：採用CAD線後建立一支Brace Review member，只有ledger證明被取代的舊extent／width／centerline issues消失，current elevation／connection語意符合5.6且可再次指定。

## 6. Stop Gate B：Full rebuild與Review邊界

- [x] 6.1 執行抽取前後characterization及source-create／existing-update等價matrix，證明新鄰居、role policy、CandidatePointStore、associations、double support、CornerBrace attachment、duplicates、diagnostics、ReviewItems與confirmations全部由current state重建；任一不等價即停止，不進Group 7或Group 9。
- [x] 6.2 審核producer ledger與replacement tests，確認每個被移除issue都有structured producer ownership；任何缺證據項目均使Gate B失敗，不得改用文字或source-wide filter，也不得把current validation blocker列入replacement scope。
- [x] 6.3 驗證高程不足的主要blocker、完成高程後connection重判、current blocker成功commit、`can_import == false`阻止Review completion／Project rows，以及existing edit與source repair具同等stale guard、prepared-state comparison與rollback強度；完成後記錄Gate B通過證據。

## 7. Capture、replay、relink 與 exclusion／restore

- [x] 7.1 將capture／serialize切換為canonical intent，從durable decision provenance讀取而非live formal／`selection_source`反推；以round-trip tests驗證formal-connection Brace與unresolved Brace都保存role、exact source與WCS endpoints，Project schema仍為6、Review state version仍為2。
- [x] 7.2 讓same-fingerprint Resume與`EXACT_MATCH` Relink經同一canonical replay解析occupancy、stage update/create並full rebuild，不要求automatic member先存在；以`tests.test_dxf_review_recovery`驗證Waler／Strut／Brace source-created與blocking states。
- [x] 7.3 驗證replay不使用old display ID、Waler pair、terminal verdict、association或diagnostics作authority；以重排member順序案例確認ID可變但exact-source decision與current relations正確。
- [x] 7.4 實作changed-content分類：同role＋exact source且無conflict為`requires_review`，source缺失、role改變、partial overlap、多owner或不可處理為`disabled`，兩者都不自動套用舊線；以recovery tests驗證display ID／geometry相近不轉移authority。
- [x] 7.5 修改source exclusion plan：先capture canonical decision，再從staged active set移除source member與全部downstream effects，最後以剩餘sources重建；以`tests.test_dxf_source_exclusion`驗證無hidden occupancy、stale connection或diagnostic。
- [x] 7.6 Restore只從exclusion record取canonical decision並走7.2同一replay；runtime request／draft／generation不保存，excluded狀態不能直接指定；以exclusion／resume tests驗證先復原、再指定與current blocker重建。
- [x] 7.7 執行legacy Waler、generic manual override、same-fingerprint、EXACT_MATCH、changed-content與exclusion fixture regressions，確認舊資料可讀、新decision只replay一次、canonical／legacy衝突不選winner且failure零副作用。

## 8. Stop Gate C：Canonical persistence完整往返

- [x] 8.1 執行`create／update -> commit -> capture -> serialize -> hydrate -> replay -> full rebuild -> current diagnostics`矩陣，覆蓋Waler、Strut、formal-connection Brace、unresolved Brace、legacy Waler、same-fingerprint、EXACT_MATCH、changed-content、exclusion／restore、display ID重排與failure零副作用；任一失敗即停止，不進Group 9。
- [x] 8.2 驗證canonical strict parsing、canonical／legacy衝突不選winner、unresolved Brace intent不遺失、generic manual geometry不升格、runtime request／draft／generation不持久化、Project schema 6／Review state version 2不變、新版本可讀舊資料及已接受的舊版本forward-loss限制；完成後記錄Gate C通過證據。

## 9. CAD bridge 與 Dialog共用入口

- [x] 9.1 只有Gate A／B／C全數通過後，才擴充`cad_builder.py`與`cad_builder.lsp`同一source-repair envelope role allowlist至Waler／Strut／Brace，保持同一purpose、session、request ID與generation；以`tests.test_cad_builder_integration`驗證三角色、unknown role、零長線、duplicate與stale event。
- [x] 9.2 在`dxf_import/dialog.py`將Waler request／draft泛化成一份共用state machine，由workflow決定create／update／reject；以UI tests驗證同一入口、無create／replace選項、excluded source提示先復原。
- [x] 9.3 將採用動作接到共用plan／commit，採用前不修改live member，採用後顯示Review member與current blockers並允許再次指定；以UI tests驗證selection、tree、preview與confirmation invalidation。
- [x] 9.4 將取消、重新指定、target rebuild、exclude／restore、role change、workflow close與commit success導向同一revoke function；以UI／integration tests驗證舊generation event與runtime draft不能復活。
- [x] 9.5 執行既有Waler source repair UI、一般member CAD edit與CornerBrace專用入口regression，確認共用化沒有新增角色專用主要路徑、沒有可見退化，且automatic Waler recognition entity eligibility不變。

## 10. 文件、整體驗證與Apply邊界

- [x] 10.1 實作完成後更新`docs/WORKFLOW.md`的CAD來源修補、Review member帶blocker、pause／resume與exclusion／restore章節；確認未把未完成行為寫入`ARCHITECTURE.md`、`DOMAIN.md`或`SOLVER.md`。
- [x] 10.2 執行最接近功能的完整unittest集合，至少涵蓋source repair contract／UI、Waler baseline、CAD envelope、Brace extension、manual double support、source exclusion、review recovery、producer ownership、高程dependent diagnostic及Project／Solver boundary；記錄實際命令、pass／skip／failure且不得刪測試或降低assertion。
- [x] 10.3 依實際影響擴大執行`dxf_import`、presentation、project persistence與boundary regression，確認沒有Solver、Project conversion、CornerBrace repair、schema version、automatic recognition或一般CAD edit regression。
- [x] 10.4 執行`openspec validate extend-cad-source-repair-to-strut-brace --strict`，再依`openspec-verify-change`逐項核對proposal scope、兩份spec、design decisions、Stop Gate A／B／C與tasks；只有所有requirements有tests、所有gates通過、無未完成task且無scope外修改時才宣告Apply完成。
- [x] 10.5 Apply完成後保持change未sync、未archive；不自動執行`openspec sync`或`openspec archive`，等待使用者另行指示。任何未解gate、consumer、persistence或scope差異 SHALL 保持change未完成。
