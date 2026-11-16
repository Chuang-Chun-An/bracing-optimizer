# 雙圍令實作任務

## 閱讀導航

- **P0 現在必讀**：proposal「快速摘要」「不變事項」「範圍與相容性」及下列「實作前閱讀」表。
- **P1 實作前閱讀**：依 task group 閱讀指定 design 決策與 Requirements，不要求每次重讀全部 deltas。
- **P2 需要時再讀**：原主規格保留的負向／生命週期 Scenarios；未涉及的 Support 搜尋與 Jack tuning 可先跳過。

## 實作前閱讀

本 change 已完成 apply 與驗證；全部 49 項依實際實作及驗證結果勾選。完整回歸、現行測試契約重跑及三項既有失敗的獨立 baseline 見 [implementation-verification.md](implementation-verification.md)。實作完成後，已於 2026-11-06 依使用者指示同步 11 份主規格並封存；既有工作樹修改與驗證警示均保留。

| 任務組 | Design | 直接相關規格與驗收 |
| --- | --- | --- |
| 1 原組內辨識 | D1 | 辨識「寬度分流」「對稱拆分」「每支來源資格」；散線／拓撲 deltas |
| 2 子構件身分 | D2 | 辨識「子構件身分」「來源生命週期」 |
| 3 工程線與關係 | D3 | 辨識「工程線權限」；接觸面 delta；共用「連接資格」 |
| 4 Project／驗證 | D3～D4 | 辨識「來源方向」；共用「正式分組」「後期驗證」「連接資格」；row delta |
| 5 共同求解 | D5 | 共用「共同排列」「求解候選」；既有 waler-plan-evaluation；修改 Solver 檔前讀 docs/SOLVER.md 及相關測試 |
| 6 成果旁路 | D6 | 共用「成果採用」「材料計數」；Single／Global／Editor deltas |
| 7 雙頁籤 | D7 | 共用「DXF 設定」「解除」；雙路設定 delta |
| 8 格式／恢復 | D8 | Project 格式兩份 deltas；辨識「來源生命週期」 |
| 9 整合驗證 | D1～D8 | 辨識「實圖驗收」、proposal scope、所有 deltas |

## 1. 原來源組內的雙圍令辨識

- [x] 1.1 以現有 source group／policy 定義 immutable 雙圍令輸入與 outcome，建立具名 700／50／250／467 政策並重用完整長線量測；驗證不得讀材料、GUI 或 Project，且原 grouping／用途隔離不變。（D1；辨識「寬度分流」）
- [x] 1.2 實作主要方向／全長支持線的整組正交範圍 W；以 699.999／700／700.001、旋轉、斜端板、短突出線及局部 442／整組 828 案例驗證分流及精度。（D1；辨識「寬度分流」）
- [x] 1.3 實作整組對稱假設、distinct 幾何／重複線正規化與最大匹配 outcome 比較；驗證 source permutation／LINE 反向不變、最高支持多軸／非等價匹配均歧義，不能 first-match。（D1；辨識「對稱拆分」）
- [x] 1.4 實作全長軸上 seam 與無 seam 的對稱內緣，驗證 g=0／50 合格、50.001 不合格、互穿、短軸線、缺共用邊界與單支中心線反例；不得用 1 mm 鏡射誤差作軸上吸附。（D1；辨識「對稱拆分」）
- [x] 1.5 實作兩側各自外緣／250～467 mm／完整縱向資格及先競爭後細部歸屬；驗證兩端等號、略外值、不能跨組軸取 442 mm、來源不得遺失或被雙重歸屬，seam 例外可共用。（D1；辨識「每支來源資格」）
- [x] 1.6 接入 prepared root outcome 與原合法 LINE assemblies，保留可靠單支 HATCH／MLINE／精確 envelope authority；驗證無新跨 root／layer merge、未成功分解不回退任意 pair、原 duplicate-LINE suppression 不因 composite 包圍框擴權。（D1；散線／拓撲 deltas）

## 2. 兩個子構件的身分與投影

- [x] 2.1 新增 exact parent＋geometry component／slot 的 DXF 子構件 keys 及 assembly facts；驗證同 root 兩支 handles 相同仍可區分，W*／組號／順序不成工程 identity。（D2；辨識「子構件身分」）
- [x] 2.2 調整 materialization、catalogue、dedup、candidate points 與 selection/source focus 使用 component-aware identity；驗證兩支可各自選取、定位、編號且來源 trace 完整，不造假 DXF handle。（D2；辨識「子構件身分」）
- [x] 2.3 接入 elevation subjects／bindings、確認及個別材料設定；驗證同 root 不產生假高程碰撞、兩支資料不互覆，既有人工 parent-only 權限不被自動複製。（D2；辨識生命週期）
- [x] 2.4 實作 parent 原子 source exclusion／restore；驗證同次停用／重建兩支、不留下半組，與「解除配對」清組但保留實體的行為不同。（D2；辨識「子構件身分」「來源生命週期」）

## 3. Canonical 工程線與真實連接

- [x] 3.1 在原 terminal qualification 後，加入同一已證明雙圍令內的唯一先接觸實體 face 判定；驗證靠近支撐者連接、不改已定 identity／其他 Waler competition、相等／不合格仍 unresolved。（D3；辨識「工程線權限」）
- [x] 3.2 新增 paired_face 權限，根據單側真實接觸 normal 選伙伴自身同側外緣；驗證線位於伙伴外緣、沒有複製 WCS 線、member reference、forbidden points 或來源資料。（D3；接觸面 delta）
- [x] 3.3 新增 paired_axis 與 contact-not-applicable 語意，區分可用排料線及 formal contact 查詢；驗證兩支都無關係可進 Project／排料，但 CandidatePoint／terminal／接觸調整不能把內部軸當實體 face。（D3；辨識「工程線權限」）
- [x] 3.4 為新增／移除連接、source exclusion、manual repair 與配對解除重建權限；驗證 paired_axis→真實 face 的轉換、舊借用權限失效及 pending 關係不被當成零連接。（D3；接觸面生命週期）
- [x] 3.5 建立 Application 當前 WalerConnectionFacts 投影，涵蓋正式 Strut／Brace references 與角撐 provenance／contribution；驗證空 forbidden_points 不能代替無關係，無 DXF 手動 Project 也可驗證，來源失配明示 pending。（D3；共用「連接資格」）
- [x] 3.6 執行最接近的接觸面、BIM Strut、角撐、工程線 repair 測試；驗證新 exception 只限已驗證雙圍令，原 extension／coverage／unique-first／人工正式化守衛未放寬。（D3；既有規格與接觸面 delta）

## 4. 正式分組欄位與後期資料驗證

- [x] 4.1 在 Waler TABLE_SPECS／defaults、Domain entity、mapper、Main 欄位及新建資料加入 SharedLayoutGroup；驗證空白預設、兩角色同號互不影響、來源用途第一／第二層不投影到工程組。（D4；row delta、共用「正式分組」）
- [x] 4.2 接入辨識建立工程線時的來源組方向正規化及 Project 有向端點交接，建立 pure 雙圍令 group contract 供 Main report／builder／求解／採用共用；驗證任一來源 LINE 反向及 source／member 順序改變仍輸出同向 rows、正式混向提示修正並拒絕共同求解、整組同向反轉不算歧義，兩支均無連接仍可用各自 local origin；另驗證恰兩支、對應端、同高程、原 L_geom 長差 5 合格／5.001 拒絕，不新增方向／起點錯開門檻。（D3～D4；辨識「來源方向」、共用「後期驗證」）
- [x] 4.3 加入最終有效規格相同比較，不以型式名稱或來源 width 取代；驗證 DXF pair 前期不同規格可保留、Main／計算才報錯，兩支同為空白沿原 fallback，RC／空料長原政策保持。（D4；共用「後期驗證」）
- [x] 4.4 加入三種允許／雙側禁止的關係 gate；驗證（有，無）、（無，有）、（無，無）通過，（有，有）即使混合支撐／斜撐／角撐也報錯且保留所有原資料。（D4；共用「連接資格」）
- [x] 4.5 接入原逐筆工程草稿與 input-change lifecycle；驗證單筆暫成 singleton／不同規格可套用及保存、不改另一支，組合驗證／計算拒絕，ID 改名／刪除／清組／重組保留歷史並使舊 operation／cache stale；Main 人工改反一支同樣保留歷史及選用、標 pending，不鏡射 stations／results 或靜默改回正式方向。（D4；共用「正式分組」「成果採用」）

## 5. 共同候選、Single 與 Global 求解

- [x] 5.1 建立由已通過 D4 的目前正式 rows 衍生的 immutable pair input／optimization unit 與 Application pair orchestrator，帶各支對應起終端及 own local inputs；驗證有連接者作候選基準、雙側無連接選可重現幾何基準但不藉此重選方向，不新增 frame／station persistence 或 row 欄位，Algorithms 不讀 DXF／UI、單支 evaluator 不處理 pair 正規化、未分組輸入走原路徑。（D5；共用「求解候選」「共同排列」）
- [x] 5.2 以原 final-population profile 生成保留候選，逐一經兩支既有 evaluate_waler_plan；驗證從各自對應起端套用相同 Steel 順序／local joints／canonical tail，即使起點縱向錯開也不移動 geometry 或要求世界接頭切面重合；兩支 own forbidden points 分別評估、不複製／union／反寫，含 5700.4 與 6000 接頭不足 300 mm 的反例；Gap 各自合法、單支 Top5 截斷不能先排除共同候選，未找到不宣稱無解。（D5；共用「共同排列」「求解候選」）
- [x] 5.3 加入尾端反例測試：5 mm 長差可由 Gap 承接；來源反向正規化後 tail adjustment／Gap 均在兩支對應尾側，不得一支反排；跨 resolver 邊界需不同 adjustment 的同 Steel sequence 必須拒絕；驗證不改 300 mm joint clearance、可購買料長、Gap 上限或 adjustment canonical 規則。（D5；既有 evaluator、共用「共同排列」）
- [x] 5.4 接入 Single 兩支資訊／共同候選及完整 group cache key；驗證由任一成員開啟 context 相同、最多五個已通過共同評估候選，小數禁接點、伙伴規格／長度／關係及 Main 正式方向／對應端變更均使舊 cache／採用失效，不新增 persisted pair-frame version。（D5；Single delta）
- [x] 5.5 接入 Global 的不可拆 pair options，先共同排列再 material-signature merge；用小型窮舉 oracle 驗證同原 lexicographic objective、兩份實體 counts／regret／changed count、不能逐支混搭及不能重複乘二。（D5；共用「求解候選」、Global delta）
- [x] 5.6 執行 Waler evaluator／guard／Single／Global focused tests，驗證未分組基準、RC 排除、score 公式與權重、stages／seed／budget／retention profile 原數值不變；新增 shared orchestration 不修改 Support Solver。（D5；proposal 不變事項）

## 6. 成果採用、歷史、人工編輯與輸出

- [x] 6.1 定義 versioned pair-candidate／兩 plan 對應 metadata，納入原 history validator／persistence；驗證 link 可追同次共同候選、不另存可變 group truth，舊無 link 歷史保留而不猜配。（D6；共用「成果採用」）
- [x] 6.2 修改 Single 採用與 Global staging／commit，以兩支同次原子新增／選用；驗證一次批次兩份 plans、另一支 staging／stale／ACK guard 失敗整體零提交，重複 event 不新增歷史。（D6；Single／Global deltas）
- [x] 6.3 加入歷史共同選用及組合結果驗證；驗證不能只換半組、伙伴 plan 缺失不猜配、原本兩支不同的舊成果只報 mismatch／pending，不自動改案或清歷史。（D6；共用「成果採用」）
- [x] 6.4 修改 Waler Editor 的 draft／stale／Confirm scope 為兩支；驗證排序／料長變動從各自對應起端共同重算、own forbidden points 分開評估、tail 同側及 Gap 各自保留、確認覆寫兩支原方案不增批次、invalid 可保留的舊政策不變；Main 正式反向令舊 baseline stale，不能藉 invalid 保存繞過方向 gate，取消／no-op／伙伴 stale 不提交。（D6；Editor delta）
- [x] 6.5 將 group／伙伴幾何、目前正式方向與起終端對應、規格、真實關係及配對權限納入 validation freshness／operation snapshot；驗證 Main 反向保留歷史及選用並標 pending、拒絕舊候選／Editor 且不鏡射結果，fresh recognition 僅改來源 LINE 表示仍有相同幾何及方向 outcome，無關 visibility／time 不造成假 stale。（D6；成果旁路契約）
- [x] 6.6 接入材料摘要、預覽、Excel／DXF／圖像輸出，驗證兩支各三段計六段且位置／Gap 各自正確；非法／pending 成果依原可匯出狀態呈現，不新增全案庫存 hard constraint。（D6；共用「材料計數」）

## 7. DXF 共用視窗與解除配對

- [x] 7.1 在既有設定入口加入「雙路支撐／雙圍令」及「支撐」「圍令」兩頁籤；驗證支撐原四欄、人工新增／移除／占用／失效恢復完整保留，圍令頁不出現本輪未授權的人工新增工具。（D7；雙路 delta）
- [x] 7.2 新增圍令四欄設定投影及可讀狀態／詳細原因；驗證幾何配對與可求解狀態分開、不在 DXF 強制改相同材料、未唯一來源不混入確定設定。（D7；共用「DXF 設定」）
- [x] 7.3 實作 Workflow combined-settings draft 與整體 transaction；驗證兩頁切換保留草稿不提交、套用重驗共同 baseline、任一頁失敗兩頁皆不提交、取消／X／Escape 不改 live state。（D7；共用「DXF 設定」）
- [x] 7.4 實作圍令頁解除與 exact-source suppression decision；驗證兩支 models／材料／歷史保留、兩組號同時清除、borrowed authority 重驗，重辨識不立即自動配回。（D7；共用「解除」）
- [x] 7.5 新增真實 ttk 生命週期／DPI 測試並執行既有雙路 UI 測試；驗證切頁、搜尋子視窗、套用／取消及小視窗操作可達，原支撐新增與錯誤顯示未回歸。（D7；tests/test_dxf_manual_double_support_ui.py）

## 8. Project schema 6 與來源恢復

- [x] 8.1 提升 Project writer／上限至 6，新增 known schema 3／4／5 空 Waler 分組 adapter，放在原 schema 3 轉換後、現行 row／result hydration 前；驗證舊 fixtures 全成果保留、current 缺欄／非字串／其他壞欄／future／bool／偽降版均安全拒絕。（D8；格式 deltas）
- [x] 8.2 完成 schema 6／result format 1 與無 DXF 手動專案 round-trip；驗證組號、兩支各自成果／Gap／link、設計及高程保留，Open 不 dirty／搜尋／重辨識，成功 Save 才升版，失敗 rollback 不改來源位元。（D8；project-schema-compatibility delta）
- [x] 8.3 新增 Review 巢狀 double_waler_state v1／子構件／解除定義序列化與 policy cache eligibility，頂層版維持；驗證 memory／disk Resume 等價、舊 automatic cache 不直接沿用、未解或碰撞不猜配。（D8；辨識生命週期）
- [x] 8.4 接入 source restore 與 changed-content recovery 的 parent／兩 child 一對一 matcher；驗證來源失配標 requires-review、解除保留、原 parent-only 人工資料不複製、confirmations 依新 signature 失效而非誤恢復。（D8；辨識生命週期）

## 9. 實圖、回歸與完成驗證

- [x] 9.1 對 Y05 第三層 exact root 1272 建立 immutable-source acceptance：驗證 X=-39000～39000、組 W=828、組軸 Y=8386、兩支各 414、g=0、單側真實連接與伙伴 face 正確；另列仍未解角撐，不宣稱全圖問題已消失。（D1～D3；辨識「實圖驗收」）
- [x] 9.2 重跑 tests/sample_dxf_assets.py 五份圖的 exact-source characterization，逐項分類來源分解／子構件編號／下游關係差異；驗證其他單支／HATCH／MLINE／POLYLINE／suppression／人工來源維持，非相關變化停止修正，不整份重錄基準。（D1／D8；拓撲 delta、proposal scope）
- [x] 9.3 執行最接近的新增純辨識、分組驗證、共同求解／history／schema／ttk focused suites，再執行既有 test_dxf_input、test_dxf_waler_contact_face_recognition、test_dxf_waler_loose_line_recognition、test_dxf_waler_topology_recovery、test_dxf_manual_double_support、test_project_persistence 與 Waler Solver regression；記錄各 suite 結果，不能刪測試或降低 assertions。（全部規格）
- [x] 9.4 執行 DXF／Application／Domain architecture boundary tests，驗證 Domain／Algorithms 不依賴 DXF／GUI，Presentation 不複製新門檻、分組驗證或 Solver；除必要接點不做大型重構。（Architecture Alignment）
- [x] 9.5 實作驗證通過後更新 docs/DOMAIN.md 的雙圍令正式合約、docs/SOLVER.md 的 group orchestration（保留原 tuning）、docs/ARCHITECTURE.md 的 owner／模組及 docs/WORKFLOW.md 的雙頁籤／解除／格式流程；驗證與已實作結果一致，不提前寫成長期真相。（Definition of Done）
- [x] 9.6 執行 `.venv\Scripts\python.exe -m unittest discover -s tests -v` 作 final regression；驗證無新增 failures，既有環境／工作樹問題須有獨立 baseline 證據及限制說明，不忽略失敗宣稱成功。（全部影響範圍）
- [x] 9.7 執行 `openspec validate add-double-waler-shared-layout --strict` 及 OpenSpec implementation verification，逐 Requirement／Scenario／task 核對功能、相容性、scope 與無不相關修改；全部完成後再由使用者決定 archive，本 task 不自動歸檔。（全部 artifacts）
