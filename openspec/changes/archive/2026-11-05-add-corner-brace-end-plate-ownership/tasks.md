# 完整端板歸屬實作任務

## 實作前閱讀

| 優先序／任務組 | 現在需要閱讀 | 驗證目的 |
| --- | --- | --- |
| P0 現在必讀 | [proposal](proposal.md)「快速摘要」「範圍與驗收邊界」「名詞與已確認事實」 | 確認只做完整端板歸屬，沒有殘線範本及圍令修正。 |
| P1 任務 1 | [design](design.md) D1；[端板規格](specs/dxf-corner-brace-end-plate-ownership/spec.md)「原始有限線段必須支持完整封閉端板外框」 | 來源圖、端部錨定、數值精度及真正有限 continuation。 |
| P1 任務 2 | design D2；端板規格「端板必須有唯一本體歸屬」「僅排除已證明的端板附屬本體假設」 | 實際 polygon 全段包含、本體支持成員及逐 component 唯一分解。 |
| P1 任務 3 | design D3～D4、Architecture Alignment；[本體列舉 delta](specs/dxf-corner-brace-occluded-rail-recognition/spec.md)；端板規格「既有端板與工程資格保持相容」 | 接入點、證據 authority、舊規則及來源保護。 |
| P1 任務 4～5 | design D5、相容性與保存影響；全部 delta Scenario | 五素材、舊回歸、文件及 OpenSpec 實作驗證。 |
| P2 需要時再讀 | 主規格角撐遮蔽／中心線延伸／repair；`docs/ARCHITECTURE.md` 3.6；`docs/WORKFLOW.md` DXF 章節 | 旁路或邊界有影響時才展開；Solver 與獨立圍令 changes 可先跳過。 |

開始各組前重讀受影響的現行 code／tests，不覆寫工作區其他 changes。完成度以下方核取及 [驗證報告](verification.md) 為準；規劃完成本身不代表實作完成。

上一輪 planning contract 收斂僅修改五份既有 artifact；本輪依使用者指定進行以下 apply 任務，保留既有完整外框、唯一歸屬及工程邊界。

## 1. 原始來源圖、端部錨定外框及數值邊界

- [x] 1.1 在 `tests/test_dxf_corner_brace_end_plate_ownership.py` 程式化建立完整多線／polyline 端板、缺邊、自交、退化、內部線及等價重疊案例；另建立 A 本體閉合輪廓＋真正小端板＋A／板大輪廓＋內部小面，確認未錨定輪廓不製造端板歧義。驗證對應外框 Requirement Scenario，無額外 DXF 副本。
- [x] 1.2 在 `dxf_import/corner_brace_recognition.py` 或小型相鄰 pure helper 加入原始有限段 graph／輪廓證據及具名 `1e-6 mm` 數值精度；以閉合端點差小於、等於、大於邊界及 transitive-chain 反例測試確認不補實際缺口。（design D1）
- [x] 1.3 對全部 body／terminal 建立 `(A, T, P)` 錨定候選，驗證同端雙 rail 原始有限 junction、單端而非中段／包住全體；一般 contours 可快取但未錨定者不進入端板歧義。同 A／T 兩個確實合格的非等價 P 仍未證明，不以面積／邊數／輸入順序選擇。（design D1；外框 Requirement）
- [x] 1.4 加入兩 rail 真正原始板外 continuation 的 provenance 檢查；測正規化、交點切分、overlap 差分及重複浮點尾巴不構成支持，真正短支持僅受 `1e-6 mm` 數值精度而無新增 1／5／25／50 mm 門檻。對外框套用亂序、反向、平移／旋轉及重複線，驗證錨定／支持／原因幾何等價後才進入任務 2。（延伸與可追溯 Scenario）

## 2. 唯一本體歸屬與附屬資格

- [x] 2.1 在 pure helper 以實際閉合 polygon（含邊界）逐一檢查原始 finite fragment 全長；測 A＋B／C 正例、bbox 內但 polygon 外、凹形兩端在內而中段在外及部分板外。AABB／OBB 只能 early reject，不用 hull／投影／擴張／補洞，不裁切片段排除整體。（design D2；包含反例 Scenario）
- [x] 2.2 建立 derived 本體支持成員及反證 provenance：selected tracks 全覆蓋、等價支持、原始直接同 rail continuation、共用非零 rail 支持的競爭獨立分解。測 selected pair 在板內但相關支持在板外須保留；無關外部線／其他真本體不保護 B；共享宿主／端板邊不能自動當 B 獨立反證，成員或解釋未決則保留。（design D2；本體支持 Scenario）
- [x] 2.3 在未裁減全部假設上依 body／terminal／P／共用支持競爭及依賴建立 component，依來源圖 → 錨定外框 → 附屬關係 → 完整分解 → 原選擇的階段處理；測同板多宿主、同端多板、循環、重疊分解、等價表示及真多本體，不能先刪再消歧或用最長／數量／連接成功選解。驗證未決 component 保留全部原假設，同來源另一獨立已證明 component 仍可採用。（design D2；逐群組 Scenario）
- [x] 2.4 驗證不同 root 不跨來源歸屬、單 root 的兩個真實本體及各自端板可同時保留；替換外部 Waler／Strut 狀態、材料／圖塊名稱、顯示 ID 及高程數值時，純端板幾何分類保持相同。亂序、反向及重複覆蓋結果等價。（多本體、外部事實獨立及可追溯 Scenario）

## 3. 接入本體選擇並保留舊端板規則

- [x] 3.1 在 `recognition.py::_corner_brace_candidates_from_group` 的完整列舉與 `select_corner_brace_body_outcome` 之間接入分類結果，只排除已證明的附屬假候選；以 A＋B／C 受控案例驗證剩餘本體及原 body signatures／rails／width／midline 不被改寫。（design D3；本體列舉 delta）
- [x] 3.2 保留結構化外框／歸屬／suppressed hypothesis 證據並沿既有 debug 欄位輸出追溯摘要；逐筆可對回來源、A／terminal／P、逐邊覆蓋、雙 junction、兩 rail 真 continuation、B 全支持成員／包含、反證及 component 唯一分解。驗證原 source geometry／occluding lines 不減少，source handle／root、已保存 subject、工程關聯及人工決策不被 suppression 刪除，不新增持久化清單，不靠訊息解析重建 authority。（design D3；證據鏈與可追溯 Scenario）
- [x] 3.3 對同一輸入比較接入前後 `_terminal_plates` 證據、`_occluders_for_gap` 及完整／遮蔽 assessments；測試無端板、殘缺端板、舊端部容差與 250／600 mm、50%、長寬比 3 等既有邊界保持相容。（design D4；相容 Requirement）
- [x] 3.4 以受控正確 finite faces 驗證 B／C 的資格在選擇、relationship 及診斷之前篩除，不先產生錯誤再清理；再移除或加入競爭 Waler，驗證 A、同 source 真本體 D／其他未解假設及無關來源 blocker 仍依原規則產生，A signature／rails／width／midline 不變，沒有按 code／handle／source 批次清理。（design D3；宿主失敗與同來源未解 Scenario）
- [x] 3.5 驗證 source exclusion／restore、Pause／Resume、既有人工／高程保護及 reference-template repair；新幾何需重建端板證據，保存 contract 不擴充，既有獨立 subject 不被本案授權消除。（相容性 Scenario）

## 4. 五份 DXF 的來源級回歸

- [x] 4.1 直接由 `tests/sample_dxf_assets.py` 載入 Y05 第三層 `1635`／`16C5`；逐筆交付 design D5 的完整證據鏈，從原始 fragments、A／terminal／P、逐邊支持、雙 junction、真正板外延伸、B／C 全支持／包含、無獨立反證到 component 唯一分解，才鎖定排除資格；核對 A 幾何不變及下游 blocker 保留。任一層失敗就保留 B／C 並回報精確原因，不能只 assertion B／C 錯誤消失或擴張規則。（Y05 證據鏈 Scenario）
- [x] 4.2 產出第三層中央 60 與其餘 16 個來源清冊，按已證明附屬／無端部錨定外框／外框不完整／宿主歧義／獨立本體反證／真正多本體，列出 body signature、相關群組及排除／保留原因與數量；多種情況並存可分筆記錄。不把全部 76 支或原 120 筆錯誤消失設成無條件 assertion；`20DF` 只作誤繪來源不被自動略過的反例。（design D5；驗收邊界及未知用途 Scenario）
- [x] 4.3 在既有角撐 regression tests 加入 Y05 第一層完整／殘缺端部及 `F9E`／`104C` 等既有 characterized outcomes 對照；驗證舊 CB58／遮蔽／未解及工程關聯未回歸。（design D5；舊端板線及無端板 Scenario）
- [x] 4.4 對 Y1A、Y29 第一層及 Y29_test 跑來源級及匯入回歸；確認同圖塊多本體、沒有獨立端板的四邊外框及重合 Waler identity 競爭保持原語意。（多本體及相容 Scenario）

## 5. 整合驗證、文件與 Review

- [x] 5.1 執行新端板測試，再執行 `tests.test_dxf_corner_brace_occluded_recognition`、`tests.test_dxf_input`、`tests.test_dxf_corner_brace_repair`、`tests.test_dxf_review_workflow`、`tests.test_dxf_source_exclusion`、`tests.test_dxf_source_exclusion_fixture_regression` 的相關測試；以結果摘要列出通過、既有基線失敗及未解限制，不刪 assertion 或新增 skip。（final DXF regression）
- [x] 5.2 執行 `tests.test_dxf_module_boundaries`；若觸及跨層 boundary，再執行 `tests.test_application_domain_boundaries` 與 `tests.test_presentation_module_boundaries`；驗證新 helper 沒有 UI／IO／Solver 依賴且符合 Architecture Alignment。（boundary verification）
- [x] 5.3 實作驗證通過後更新 `docs/WORKFLOW.md` 的角撐辨識順序，明確區分既有端板線與新增完整端板歸屬，說明保守殘缺結果；檢查沒有將新功能寫成工程必備條件。只有實際新增長期架構／工程規則時才更新對應文件。（long-term truth）
- [x] 5.4 執行 OpenSpec implementation verification，逐項對照兩份 spec、design、tasks 與 proposal scope；執行 `openspec validate add-corner-brace-end-plate-ownership --strict` 及 `git diff --check`，確認無形狀範本、補邊、圍令／Solver 修改、無未授權 schema 改動，提交可審查的驗證摘要及已知限制。（最終驗收）
