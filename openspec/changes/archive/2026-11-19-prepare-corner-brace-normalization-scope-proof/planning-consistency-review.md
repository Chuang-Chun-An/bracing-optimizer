## 閱讀導航

- **P0 現在必讀**：結論、需求對照、Apply建議與邊界。
- **P1 實作前閱讀**：design D1–D5、spec R1–R6及tasks的S/R gates。
- **P2 需要時再讀**：planning-evidence的AST／bytes／CLI raw；父canonical及B1/B2完整證據可先跳過。

## 結論

Change 1只規劃scope metadata producer→carrier→eligibility proof，**所有正式recognition仍強制legacy**。Proposal、design、單一新capability delta與tasks一致；不包含canonical union／D2-D3／terminal／ownership／physical identity／diagnostic變更。B1/B2維持已解除，沒有新產品問題或需schema migration的證據。

完整safe proof只是可追溯metadata，沒有啟用權；unknown/protected／missing／conflict／非唯一partition不能成proved。Records只存在當次私有資料，不進result、messages、EntityDebugInfo、to_debug_dict或Project／Review，因此本change的observable contract是既有輸出完全不變。

## 需求／設計／tasks對照

| 要求 | Decision／delta | Tasks／未來驗證 |
|---|---|---|
| 最小不可變records、每項proof來源 | D1；R1 | 1.1–1.2，scope tests／無context unknown／operation不共用 |
| Effective child layer、usage-role及BYLAYER/BYBLOCK／visibility | D2；R2 | 2.1，nested explicit／inherited／unknown style矩陣 |
| Leaf instance、transform／有效Z但不改原geometry | D2；R3 | 2.2–2.3，OCS/WCS、reflection／rotation、raw binary64及helper故障 |
| 高程owner/status與active/excluded/manual authority | D3；R4 | 3.1–3.3，既有唯一convert接點、不改高程resolver或replay |
| Private primitive/group carrier、metadata遺失不升級 | D1/D2；R1/R5/R6 | 4.1–4.2，constructor／compare/repr／copy／來源不變 |
| 保守root/partition proof、具名reason及entity-order穩定 | D4；R5 | 5.1–5.3，所有missing/conflicting／protected／unknown負例及完整proved正例 |
| Safe亦全legacy、沒有新的持久或user-visible輸出 | D4/D5；R6 | 6.1–6.2、7.1–7.3，canonical calls=0／原diagnostics／state／payload全等 |
| 每步stop／rollback、scope／serialization／implementation verification | D5；R6 | 每task S/R、8.1–8.3；只撤回metadata接線，不清state／改golden |

## 範圍與consumer核對

實際production預計只動Importer三方法、recognition兩private dataclasses、Workflow的現有convert接點及小型private scope module。`_new_source_values`目前不是直接convert caller，不因父plan曾列為間接資料來源就要求修改它。ElevationContext、MemberElevations、SourceProtection、formal models／serializers、recognizers與manual consumers保持原政策／實作，僅相鄰測試觀察其non-interference。

Metadata與原state owner分開：Workflow擁有人工／高程，Importer擁有原source／展開，evaluator不能反向寫入或以new automatic result授予authority。需要完整authority時讀目前manual/pending/excluded、saved/cached references及confirmations；未知引用繼續保護，沒有「parse失敗＝auto-only」。Drawing Z不是高程owner，placeholder不是resolved style，某partition proof不是全root proof。

三類private records、可選keyword與compare/repr排除都是現有邊界內的最小接合，不建立framework／cache／UI／schema。若實作確實需要改這些邊界或拿不到authority，遵Stop gate停，不用fallback掩蓋scope擴張。原unsupported metadata正常fallback，原geometry exceptions仍按原流程，不能被scope helper吞掉。

Diagnostic/debug payload零變化比父Stage A允許的runtime debug更嚴格：本changereason只供私有evaluator檢查，不新增既有EntityDebugInfo或debug JSON項目。Cached Resume維持原快速路徑、不新增canonical policy marker；沒有canonical結果需要恢復或cache invalidation。主change未來Stage E/F相容／診斷工作仍獨立，不提前帶進Change 1。

## 驗收規劃核對

Tasks共21項，全未勾選，每項列修改位置、相鄰tests、S停止條件與R回復。順序為records→Importer metadata→Workflow context→carrier→eligibility→強制legacy→focused／完整輸出不變→scope/diff/serialization及implementation verification。Tests只規劃，本輪不執行recognize或tests。

未來驗相同來源及環境的change-before legacy reference，含typed binary64 source／catalogue、tracks/body／正式CornerBrace／relationships／ownership、原diagnostics全文與ordering、人工record／高程／pending/excluded／confirmation／completion，以及全部原payload；不只counts、不使用父canonical的513/290替代、不修改golden。149-root eligibility census不設safe數KPI，每個root正式流程始終legacy。

## 本輪檢查與Apply建議

CLI已建立本唯一新change的四artifacts；planning結構、task S/R、spec scenarios與scope byte guard／strict validation結果保存新tmp，見planning-evidence。沒有修改父change、main spec、production／tests／golden／docs／DXF、Project／Review或舊raw。沒有建立Change 2／3、Apply、adopt／commit或archive。

**規劃層面建議可在本輪review接受並取得明確授權後進Change 1 Apply；目前不執行。** 無新增使用者產品決策事項，strict通過只代表結構正確，不能宣稱實作完成或focused驗收已通過。完成planning後停止等待review。
