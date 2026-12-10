# Stage A 契約對齊與驗收索引

## 閱讀導航

- **P0 現在必讀**：「本次三項對齊」、「證據狀態與 production 門檻」；先區分已保存的 prospective evidence 與後續實作驗收。
- **P1 實作前閱讀**：「測試與模組責任」、「Requirement mapping」及所做 scenario 的索引；搭配 [Design](../design.md) D1–D5、Stage A 預期差異證據門檻。
- **P2 需要時再讀**：完整 scenario 清單及 [Tasks](../tasks.md) Stage F／G。未變更 Solver／25 mm 演算法可先跳過。

此文件是規劃契約／執行責任索引，不是新實作測試通過報告。本索引的維護只修改 change 文件；後續 production／tests 的實作進度由各 Stage 驗證，不由本頁推定。

## 本次三項對齊

1. **時序**：原 provisional geometry → 目前前段 admission／唯一 finite relationship probe → G1 單位證明與 G2 proposed winner → 同原 root 完整來源 active Ownership → 最終 relationship 重驗／其他 guards → 正式發布及 typed diagnostics。G2 proposed winner 不是正式發布；端板附屬資格排除早於最終發布，不早於 G2 或前段 admission。沒有 G1／G2 證明者保持原路徑順序。
2. **缺證**：缺少新分組證明只使該範圍不採新選擇，原可成立結果不新增 blocker，原已未解者不解除 blocker。新規格 G1 的這項限定同時適用 core／visible delta 的 ambiguity 用語。
3. **核准與證據**：歷史 tolerant-equivalence 核准不重開，使用者已核准本次 B2 政策並授權 apply。Stage A 須先保存本次 prospective physical mapping／diagnostic ordering 並技術核對才接 production；這不是重新要求使用者核准相同政策。不能重現或政策外差異明列待查；Stage F 再比較實作實際值，不可倒稱先前已驗證。

對齊依據為 [G1–G5](../specs/dxf-corner-brace-body-group-selection/spec.md)、[core R7](../specs/dxf-corner-brace-canonical-finite-support-core/spec.md)、[Ownership](../specs/dxf-corner-brace-end-plate-ownership/spec.md)、[visible R7](../specs/dxf-corner-brace-visible-finite-support/spec.md)、[occluded pipeline](../specs/dxf-corner-brace-occluded-rail-recognition/spec.md)。寬度、中心線、25 mm 完整列舉、visible gate、600 mm 外延、Ownership 幾何分解與人工／高程權限政策沒有變更。

## 證據狀態與 production 門檻

| 索引 | 必須落盤的驗收證據 | 目前狀態 |
|---|---|---|
| E0 | 同 snapshot revision／dirty sources／tests／assets／references SHA256；Python／Tk／OS／命令 | **已落盤核對**：[baseline readiness](before/baseline-readiness.md)、[1,830 檔 integrity](before/baseline-integrity-summary.json)、[manifest](before/source-asset-reference-manifest.json)、[正式 GUI 環境](before/formal-gui-environment.md)；capture 前後受保護檔案零變更，Tk 可建立／銷毀 root，尚非完整 suite 結果 |
| E1 | 隔離 counterfactual 的預期新增 16 支逐筆 root／Body／physical supports／有限區間／來源／分數／width／midline／finite identities／Ownership mapping；原及預期 diagnostics、display IDs、admission ordered diff | **已落盤並完成 Stage A prospective 技術核對**：[76 formal 完整 projection](planned/y05-prospective-projection.json)、[支持／分組／Ownership ledger](planned/y05-prospective-unit-ledger.json)、[summary](planned/y05-counterfactual-summary.json)、[核對及限制](stage-a-prospective-review.md)、[原 log](planned-counterfactual-log.txt)；602 Body 完全相同、602 admission 真值不變、原 60 無工程欄位變更、387 停止事實及原 payload 保留；60 顯示 ID 與 590 admission positions 差異另列 |
| E2 | 未接線四樣本 baseline；Y05 602 Body／admission 事實、原 60 formal／connections／contact、H1 8／8；Y29 74／227、Y1A 52／156、Y05 第一層 65／74 | **已落盤核對**：[四樣本 baseline](before/baseline-readiness.md)、[Y05 全欄位／順序 B1 比對](before/y05-third-b1-reference-comparison.json)、[H1 8／8](planned/y05-h1-preservation.json)、[18B0 原 ledger](before/18B0-ledger.json.gz)；四樣本正式／Body 數均符合，未補造 legacy admission |
| E3 | Y29／Y1A 多單位及未歸屬來源；16A269 中間四條保留；原 root／authority／elevation 不變 | Stage B 與 Stage G 待驗證 |
| E4 | gap／單側可見／未歸屬獨立支持／同分／共享端板／真正 shared-support／循環／反向及 nested transform 負例 | Stage B–E focused tests 待實作／執行 |
| E5 | 保存 target、manual／protected／pending／excluded／elevation／Resume／Recovery／rollback；deterministic ordering 與實際 16 支 mapping | Stage F 待驗證；不能用 fresh-import counterfactual 代替 |
| E6 | 正式 Tk GUI suite、失敗分類、完整 wall time／階段成本、strict validation 與 implementation verification | Stage G 待驗證；效能仍 inconclusive |

E0、E1、E2 已依上列實際執行證據完成 Stage A 技術核對，可以進入已授權實作；這不代表 Stage B–G 或 implementation verification 已通過。本文件不修改 task checkbox。Stage F／G 仍須重現實際結果、晚期 winner 失敗時保留 blocker，並驗證 stateful 人工／Resume 安全；不得直接把 prospective root 有 winner 當成每個候選的成功處置證明。效能仍 inconclusive。

[逐候選來源 audit](planned/candidate-source-membership-audit.json) 已保存 Y05 全部 602 Bodies 的各側 support、raw indices 及 component 對應。Y1A 的 156 Bodies 中，52 筆在單一已證明來源單位內，104 筆各由兩個已證明單位分別提供一條 selected rail，且原 admission 均為 true。這 104 筆是已知 cross-unit pairs，不是 membership 未知，也不是某一單位的落選端板；需保留原 geometry／admission、兩個單位 identities 與不進任何單位內排序的理由。單位證明不足、單一 Track 跨區或未知有限依賴仍維持原路徑，不可套此標籤消除阻擋。此說明僅落實「每個已證明單位是一支角撐」的既有政策，不增加新工程 gate。

## 測試與模組責任

下表的「需補」是本 change 尚未執行的驗證工作；引用現有測試模組不表示其中已有新政策 assertion，也不表示本輪已重跑。

| 測試索引 | Production 責任邊界 | Focused tests／需補行為 |
|---|---|---|
| T-GROUP | 建議 pure helper `dxf_import/corner_brace_body_selection.py`（尚待實作）；`corner_brace_activation.py` 持有原 root／scope | 新分組測例需補；沿用 `tests.test_corner_brace_canonical_core`、`tests.test_corner_brace_review_compatibility` 的有限支持／身分對照；驗證缺證原路徑、INSERT 內多支、跨區否決、單側與 gap |
| T-RANK | 同 pure helper 的 interval union／兩層最大分數；activation 只用同一份結果 | 新排序測例需補：18B0 N05／N15／N20、上下及等於 1e-6、近似鏈、雙同分、permutation、不同單位不比較；不複用舊最多 Body 數量 oracle |
| T-GEOM | `corner_brace_recognition.py`、`corner_brace_visible_support.py`、`corner_brace_tolerant_support.py` 與既有 physical geometry | `tests.test_corner_brace_recognition_evidence`、`test_corner_brace_canonical_core`、`test_corner_brace_visible_support_geometry`、`test_corner_brace_tolerant_support`；B1 exhaustive oracle、25 mm exact／1 ULP、binary64 supports／Body ledger 不變 |
| T-ADMIT | `corner_brace_recognition.py` finite probe／admission；`recognition.py` 最終關係重驗 | `tests.test_corner_brace_visible_body_admission`、`test_dxf_corner_brace_occluded_recognition`；需補 admission→G2→Ownership 的呼叫／資料序及 winner 被擋不改次名；既有零／多 relationship、600、slenderness、strict visible gate 不變 |
| T-OWN | `corner_brace_activation.py` 聯合接線；`corner_brace_end_plate_ownership.py` 保留原幾何規則 | `tests.test_dxf_corner_brace_end_plate_ownership`；需補同 root active winners＋完整原來源、共享有限板真多宿主、落選 raw 線仍可支援 outline；18B0 winner cuts／outlines、singleton unproved 原值 |
| T-DIAG | `corner_brace_activation.py` typed disposition；`recognition.py`、`validation.py`、canonical diagnostic projection 共用處置 | `tests.test_corner_brace_canonical_diagnostics`、`test_corner_brace_visible_body_admission`；需補成功落選／同碼真未解並存、387 停止事實可查、非事後刪訊息、其他角色原文 owner／handles／相對順序不變 |
| T-STATE | `importer.py`、`review_workflow.py`、既有 physical target／repair／Resume 邊界 | `tests.test_corner_brace_review_compatibility`、`test_dxf_corner_brace_end_plate_ownership.OwnershipWorkflowTests`；需補當次政策 guard、保存人工 target 無唯一映射、完整 Resume／Recovery／rollback；`tests.test_dxf_module_boundaries` 驗證依賴方向 |

## Requirement mapping

| 索引 | Delta requirement | 設計／Stage | 模組與 focused test 索引 | 驗收 evidence |
|---|---|---|---|---|
| R01 | [dxf-corner-brace-body-group-selection](../specs/dxf-corner-brace-body-group-selection/spec.md) — G1 分組必須保留來源權限並證明獨立本體邊界 | D1／B | T-GROUP／T-GEOM | E1／E3／E4 |
| R02 | [dxf-corner-brace-body-group-selection](../specs/dxf-corner-brace-body-group-selection/spec.md) — G2 每單位依實際可見支持完整度選擇至多一本體 | D2／C | T-RANK／T-ADMIT | E1／E2／E4 |
| R03 | [dxf-corner-brace-body-group-selection](../specs/dxf-corner-brace-body-group-selection/spec.md) — G3 Active 本體必須共同接受完整來源的歸屬檢查 | D3／D | T-OWN／T-ADMIT | E1／E2／E4 |
| R04 | [dxf-corner-brace-body-group-selection](../specs/dxf-corner-brace-body-group-selection/spec.md) — G4 落選事實保留但成功單位不再衍生假阻擋 | D4／E | T-DIAG／T-STATE | E1／E2／E4 |
| R05 | [dxf-corner-brace-body-group-selection](../specs/dxf-corner-brace-body-group-selection/spec.md) — G5 正式結果與人工來源必須以工程身分逐筆驗收 | D5／A、F、G | T-STATE／T-GEOM | E0–E6 |
| R06 | [dxf-corner-brace-canonical-finite-support-core](../specs/dxf-corner-brace-canonical-finite-support-core/spec.md) — R7 Ownership與body衝突須使用一致有限支持而不改政策 | D1–D4／B–E | T-OWN／T-GEOM | E1／E2／E4 |
| R07 | [dxf-corner-brace-end-plate-ownership](../specs/dxf-corner-brace-end-plate-ownership/spec.md) — 原始有限線段必須支持完整封閉端板外框 | D3／D | T-OWN／T-ADMIT | E1／E2／E4 |
| R08 | [dxf-corner-brace-end-plate-ownership](../specs/dxf-corner-brace-end-plate-ownership/spec.md) — 端板必須有唯一本體歸屬 | D3／D | T-OWN／T-ADMIT | E1／E2／E4 |
| R09 | [dxf-corner-brace-end-plate-ownership](../specs/dxf-corner-brace-end-plate-ownership/spec.md) — 僅排除已證明的端板附屬本體假設 | D3／D | T-OWN／T-ADMIT | E1／E2／E4 |
| R10 | [dxf-corner-brace-end-plate-ownership](../specs/dxf-corner-brace-end-plate-ownership/spec.md) — 既有端板與工程資格保持相容 | D3／D | T-OWN／T-ADMIT | E1／E2／E4 |
| R11 | [dxf-corner-brace-occluded-rail-recognition](../specs/dxf-corner-brace-occluded-rail-recognition/spec.md) — 完整候選必須全部列舉並優先於遮蔽 fallback | D1–D4／B–E | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| R12 | [dxf-corner-brace-occluded-rail-recognition](../specs/dxf-corner-brace-occluded-rail-recognition/spec.md) — 無唯一合法解必須阻止 DXF Review 完成 | D1–D4／B–E | T-ADMIT／T-DIAG／T-STATE | E1／E2／E4 |
| R13 | [dxf-corner-brace-visible-finite-support](../specs/dxf-corner-brace-visible-finite-support/spec.md) — R7 Diagnostics與ambiguity必須反映canonical工程問題 | D4／A、E | T-DIAG／T-STATE | E1／E2／E5 |

## Scenario mapping

每個 scenario 以下列索引繼承上表同一 requirement 的有限幾何／原來源／不變邊界；額外測試索引指出此情境最直接的責任。所有列均為**待實作驗證**，不得把 mapping 存在解讀為 tests passed。新政策只在 G1／G2 已證明範圍適用，原 legacy／缺證路徑不被重新解釋為新 blocker。

| Scenario 索引 | Requirement | 原 scenario 名稱 | 最直接 focused test 索引 | 驗收 evidence |
|---|---|---|---|---|
| S001 | R01 | 一個 INSERT 有兩支角撐及中間來源 | T-GROUP | E1／E3／E4 |
| S002 | R01 | 原始線不接觸但同屬一支角撐 | T-GROUP | E1／E3／E4 |
| S003 | R01 | 未歸屬部分有獨立候選 | T-GROUP／T-OWN | E1／E3／E4 |
| S004 | R01 | 不同權限與高程 | T-GROUP | E1／E3／E4 |
| S005 | R01 | 單側可見本體 | T-GROUP | E1／E3／E4 |
| S006 | R02 | 相同總長由共同覆蓋區分 | T-RANK | E1／E2／E4 |
| S007 | R02 | 分數精度邊界 | T-RANK | E1／E2／E4 |
| S008 | R02 | 雙重同分 | T-RANK | E1／E2／E4 |
| S009 | R02 | 一支完整本體勝過多支短組合 | T-RANK | E1／E2／E4 |
| S010 | R03 | 同 root 的兩個角撐共用端板 | T-OWN | E1／E2／E4 |
| S011 | R03 | 落選線仍形成勝出本體端部 | T-OWN／T-ADMIT | E1／E2／E4 |
| S012 | R03 | 端板不唯一不代表單一主體無法成立 | T-OWN | E1／E2／E4 |
| S013 | R04 | 成功單位的停止假設 | T-DIAG | E1／E2／E4 |
| S014 | R04 | 單位最終失敗 | T-DIAG／T-STATE | E1／E2／E4 |
| S015 | R04 | 同代碼但不同工程問題 | T-DIAG／T-STATE | E1／E2／E4 |
| S016 | R05 | 舊正式結果與新增正式結果 | T-STATE | E0–E6 |
| S017 | R05 | 無唯一人工 mapping | T-STATE | E0–E6 |
| S018 | R05 | 其他範例與 legacy | T-STATE | E0–E6 |
| S019 | R06 | 同carrier的分離選段 | T-OWN | E1／E2／E4 |
| S020 | R06 | 不同computed edges仍共用有限支持 | T-OWN | E1／E2／E4 |
| S021 | R06 | 全部支持與continuation查核 | T-OWN／T-GEOM | E1／E2／E4 |
| S022 | R06 | 多host或無唯一分解 | T-OWN／T-GEOM | E1／E2／E4 |
| S023 | R07 | 多條原始線段組成完整輪廓 | T-OWN | E1／E2／E4 |
| S024 | R07 | 數值誤差的等號邊界 | T-OWN／T-ADMIT | E1／E2／E4 |
| S025 | R07 | 端板外框缺一條邊 | T-OWN | E1／E2／E4 |
| S026 | R07 | 輪廓內有重疊線與內部細節 | T-OWN | E1／E2／E4 |
| S027 | R07 | 自交或競爭外輪廓 | T-OWN | E1／E2／E4 |
| S028 | R07 | 本體外框與內部小面不自動形成端板歧義 | T-OWN | E1／E2／E4 |
| S029 | R07 | 浮點尾巴不能當板外本體延伸 | T-OWN | E1／E2／E4 |
| S030 | R07 | 真正短板外延伸不另受工程長度門檻 | T-OWN | E1／E2／E4 |
| S031 | R08 | 本體端部具有唯一完整端板 | T-OWN | E1／E2／E4 |
| S032 | R08 | 板件位於本體中段或只靠近本體 | T-OWN／T-ADMIT | E1／E2／E4 |
| S033 | R08 | 不同來源具有相同或相鄰輪廓 | T-OWN | E1／E2／E4 |
| S034 | R08 | 同一圖塊包含兩個真實本體 | T-OWN／T-ADMIT | E1／E2／E4 |
| S035 | R08 | 同板多宿主或互相歸屬 | T-OWN | E1／E2／E4 |
| S036 | R08 | 圍令尚未完成接觸面 | T-DIAG | E1／E2／E4 |
| S037 | R08 | 同端多板與重疊分解 | T-OWN／T-ADMIT | E1／E2／E4 |
| S038 | R08 | 獨立歧義不阻擋已證明群組 | T-OWN／T-ADMIT | E1／E2／E4 |
| S039 | R09 | A 加上端板細線形成的 B 與 C | T-OWN | E1／E2／E4 |
| S040 | R09 | 本體邊線只有部分落在端板內 | T-OWN | E1／E2／E4 |
| S041 | R09 | 在 bounding box 內但在實際端板外 | T-OWN | E1／E2／E4 |
| S042 | R09 | 凹形端板包含兩端但不包含中段 | T-OWN | E1／E2／E4 |
| S043 | R09 | 選定 pair 在板內但相關本體支持在板外 | T-OWN | E1／E2／E4 |
| S044 | R09 | 無關外部線不保護附屬假候選 | T-OWN | E1／E2／E4 |
| S045 | R09 | 宿主本體本身連接失敗 | T-OWN／T-ADMIT | E1／E2／E4 |
| S046 | R09 | 同來源仍有其他未解假設 | T-OWN／T-ADMIT | E1／E2／E4 |
| S047 | R09 | 外框有缺口或歸屬未決 | T-OWN | E1／E2／E4 |
| S048 | R09 | 可追溯與順序無關 | T-STATE | E1／E2／E4 |
| S049 | R09 | Y05 驗收須提供完整證據鏈 | T-OWN／T-ADMIT | E1／E2／E4 |
| S050 | R10 | 沒有端板但其他條件合格 | T-OWN | E1／E2／E4 |
| S051 | R10 | 失敗Body不參與Ownership但raw line保留 | T-OWN／T-ADMIT | E1／E2／E4 |
| S052 | R10 | 端板不得救回visible-length不足Body | T-OWN | E1／E2／E4 |
| S053 | R10 | 既有端板線不再解釋gap eligibility | T-OWN | E1／E2／E4 |
| S054 | R10 | 原始來源及暫停續作 | T-STATE | E1／E2／E4 |
| S055 | R10 | 誤繪或未知用途來源 | T-OWN／T-ADMIT | E1／E2／E4 |
| S056 | R10 | 既有端板線仍可解釋缺口 | T-OWN | E1／E2／E4 |
| S057 | R10 | 已證明單位的落選不等於端板 | T-OWN | E1／E2／E4 |
| S058 | R10 | 跨組共用端板不可被切開 | T-OWN | E1／E2／E4 |
| S059 | R11 | 零端板、單端板與雙端板使用相同Body類型 | T-OWN | E1／E2／E4 |
| S060 | R11 | 50 mm seam不得增加可見長度 | T-GEOM／T-ADMIT | E1／E2／E4 |
| S061 | R11 | 100 mm direction seed邊界 | T-GEOM | E1／E2／E4 |
| S062 | R11 | Normal offsets 0、20、40 mm | T-GEOM | E1／E2／E4 |
| S063 | R11 | Fragment permutation與line反轉不影響結果 | T-STATE | E1／E2／E4 |
| S064 | R11 | 無法唯一分配fragment | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S065 | R11 | 低投影重疊仍須進入正式准入 | T-ADMIT | E1／E2／E4 |
| S066 | R11 | 關係零組在Ownership前停止 | T-ADMIT／T-DIAG | E1／E2／E4 |
| S067 | R11 | 關係多組在Ownership前停止 | T-ADMIT／T-DIAG | E1／E2／E4 |
| S068 | R11 | 完整端板只排除已准入且唯一歸屬的附屬假Body | T-OWN／T-ADMIT | E1／E2／E4 |
| S069 | R11 | Ownership後多個Body仍保持未解 | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S070 | R11 | Canonical支持不得依raw票數改變本體 | T-GEOM | E1／E2／E4 |
| S071 | R11 | 零端板、單端板與雙端板使用相同 body 類型 | T-OWN | E1／E2／E4 |
| S072 | R11 | 50 mm seam 合併 | T-GEOM | E1／E2／E4 |
| S073 | R11 | 100 mm direction seed 邊界 | T-GEOM | E1／E2／E4 |
| S074 | R11 | Fragment permutation 不影響結果 | T-STATE | E1／E2／E4 |
| S075 | R11 | Line start end 反轉不影響結果 | T-STATE | E1／E2／E4 |
| S076 | R11 | 無法唯一分配 fragment | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S077 | R11 | S7 類低投影重疊仍須評估 | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S078 | R11 | 完整列舉後存在可建立集合 | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S079 | R11 | 完整斜切或梯形 CornerBrace body | T-GEOM | E1／E2／E4 |
| S080 | R11 | 任意封閉梯形不足以成立 | T-GEOM | E1／E2／E4 |
| S081 | R11 | 多個完整候選安全可分割 | T-GROUP | E1／E2／E4 |
| S082 | R11 | 完整候選競爭相同 evidence | T-GEOM／T-ADMIT／T-GROUP／T-RANK／T-OWN | E1／E2／E4 |
| S083 | R11 | 只有窄線完整候選 | T-GEOM | E1／E2／E4 |
| S084 | R11 | 完整端板只排除有唯一歸屬的附屬假候選 | T-OWN | E1／E2／E4 |
| S085 | R11 | 完整外框不足時仍保留原列舉結果 | T-OWN | E1／E2／E4 |
| S086 | R12 | 沒有admitted Body | T-ADMIT | E1／E2／E4 |
| S087 | R12 | 多個admitted Bodies | T-ADMIT | E1／E2／E4 |
| S088 | R12 | Body具有唯一關係且通過所有hard gates | T-ADMIT | E1／E2／E4 |
| S089 | R12 | 幾何重合Waler identities | T-ADMIT／T-DIAG／T-STATE | E1／E2／E4 |
| S090 | R12 | 排除或修補其中一個Waler後重算 | T-STATE | E1／E2／E4 |
| S091 | R12 | 可見長度等於門檻 | T-ADMIT | E1／E2／E4 |
| S092 | R12 | Unresolved不阻止其他來源處理但阻止完成 | T-DIAG | E1／E2／E4 |
| S093 | R12 | 輸入順序不影響ambiguity | T-DIAG／T-STATE | E1／E2／E4 |
| S094 | R12 | Body 零解或多解 | T-DIAG | E1／E2／E4 |
| S095 | R12 | Body 唯一且一組 hard-valid relationship | T-ADMIT | E1／E2／E4 |
| S096 | R12 | Body 唯一且多組 hard-valid relationships | T-ADMIT | E1／E2／E4 |
| S097 | R12 | 幾何重合 Waler identities | T-ADMIT／T-DIAG／T-STATE | E1／E2／E4 |
| S098 | R12 | 排除其中一個 Waler 後重算 | T-STATE | E1／E2／E4 |
| S099 | R12 | Unresolved 不阻止其他來源處理但阻止完成 | T-DIAG | E1／E2／E4 |
| S100 | R12 | 所有候選皆不合法 | T-ADMIT／T-DIAG／T-STATE | E1／E2／E4 |
| S101 | R12 | 多個非等價遮蔽候選 | T-ADMIT／T-DIAG／T-STATE | E1／E2／E4 |
| S102 | R12 | Unresolved CornerBrace 不阻止其他構件繼續處理 | T-DIAG | E1／E2／E4 |
| S103 | R12 | Unresolved CornerBrace blocks Review completion | T-DIAG | E1／E2／E4 |
| S104 | R12 | 重複重合圍令使角撐關聯保持 unresolved | T-ADMIT／T-DIAG | E1／E2／E4 |
| S105 | R12 | 排除重複圍令後重新辨識 | T-STATE | E1／E2／E4 |
| S106 | R12 | 重複圍令輸入順序不影響 ambiguity | T-DIAG／T-STATE | E1／E2／E4 |
| S107 | R12 | 單一圍令關聯可完成 connection | T-ADMIT／T-DIAG | E1／E2／E4 |
| S108 | R13 | Raw overdraw不是重複構件 | T-DIAG／T-STATE | E1／E2／E5 |
| S109 | R13 | 真正多解不靠hidden票數解除 | T-GEOM／T-DIAG | E1／E2／E5 |
| S110 | R13 | Y05預期差異須先核准 | T-DIAG | E1／E2／E5 |
| S111 | R13 | 多解候選不是已合併的正式構件 | T-DIAG | E1／E2／E5 |
| S112 | R13 | Fallback只改候選duplicate warning emission | T-DIAG | E1／E2／E5 |
| S113 | R13 | Fallback分類缺乏structured證明 | T-DIAG／T-STATE | E1／E2／E5 |
| S114 | R13 | 成功單位保留落選停止事實 | T-DIAG | E1／E2／E5 |

索引完整性：依本次五份 delta 現有標題建立 **13 Requirements／114 Scenarios**，不是完整 repository 測試數。未改主 specs，未將歷史 fixture／reference 的數量當成當前 B1 baseline；未同步、封存或聲稱 implementation verified。

