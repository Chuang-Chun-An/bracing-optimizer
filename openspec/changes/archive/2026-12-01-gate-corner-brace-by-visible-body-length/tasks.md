# Tasks

## 實作前閱讀

本 change 採分階段導入。開始任何 task 前，先閱讀該組所列文件；未列為必讀的文件可先跳過。

| Task group | 現在必讀（P0） | 實作前閱讀（P1） | 需要時再讀（P2） |
|---|---|---|---|
| 1. 純計算與資料契約 | `proposal.md` 的「目標流程、不可改變的邊界」；`design.md` 的 D2、D3、D6 | `dxf-corner-brace-occluded-rail-recognition/spec.md`；`dxf-corner-brace-visible-finite-support/spec.md` | 既有 recognition 單元測試 |
| 2. 兩階段辨識骨架 | `design.md` 的 D1、D2 | 上述兩份 delta spec；現行 CornerBrace root orchestration | `docs/ARCHITECTURE.md` 的 DXF import 責任邊界 |
| 3. Ownership 前准入 | `design.md` 的 D3、D4 | `dxf-corner-brace-end-plate-ownership/spec.md` | 現行 terminal／contour／ownership 測試 |
| 4. Formal 與 relationship | `design.md` 的 D2、D5 | occluded-rail 與 visible-finite-support delta spec | importer／relationship regression tests |
| 5. Repair 與 Review 呈現 | `design.md` 的 D6、D7 | repair-tool 與 engineering-data-presentation delta spec | 既有 repair、review、serialization 測試 |
| 6. 正確性回歸 | `proposal.md` 的「驗收邊界」；五份 delta spec | `design.md` 的 D8 | Y05／Y29 frozen fixture 與既有核准 reference |
| 7. 效能、文件與完成驗證 | `design.md` 的 D8；本檔前六組完成證據 | `docs/DOMAIN.md`、`docs/ARCHITECTURE.md`、`docs/WORKFLOW.md` 中受影響段落 | `docs/DEVELOPMENT_HISTORY.md` |

## 1. Stage A — 建立可獨立驗證的准入計算

- [x] 1.1 在現行 CornerBrace 辨識模組中盤點並記錄 Body、physical support、finite relationship、Terminal、Ownership 的實際資料流與呼叫順序；以現有 focused tests 固定修改前基線，確認本 task 不改行為。
- [x] 1.2 為「每端最多 600 mm 的連接外延」與「門檻公式扣除 600 mm」建立意義分離的具名常數或設定，避免兩者因數值相同而共用錯誤語意；新增常數值與呼叫位置測試。
- [x] 1.3 實作不依賴 Terminal／Contour／Ownership 的 finite Waler／Strut relationship 探測器，輸出零組、恰好一組或多組的結構化結果；測試正反方向、端點外延邊界、超過 600 mm、順序穩定性及來源 identity。
- [x] 1.4 實作左右 physical support 在唯一 Waler–Strut 有限跨距內的可見區間 union：重疊只算一次、正 gap 不補長度但兩側區間可相加、端部線段照實計入；測試 overlap、adjacent、gap、反向線及退化區間。
- [x] 1.5 實作 Body 准入純函式，依序檢查唯一 finite relationship、`D / width >= 3`、`max(L_left, L_right) > 0.5 * (D - 600 mm)`；涵蓋小於、等於、大於門檻、任一側達標、兩側失敗與無法量測情況。
- [x] 1.6 建立 immutable、operation-local 的准入／停止證據物件，保存 Body、relationship identities、D、width、左右可見長度、門檻、停止原因與來源索引；驗證物件不進入既有 persistent schema、cache 或 saved corpus。

## 2. Stage B — 建立兩階段 root 辨識骨架

- [x] 2.1 將 root 內 Body 幾何候選建立整理為可延後執行的 operation-local bundle，第一階段只建立 physical supports、tracks、pairs、raw／structured Bodies 與來源索引；以逐欄比較證明尚未套用新 gate 時輸出等同現行流程。
- [x] 2.2 在 Waler／Strut 候選已可用後加入第二階段准入計算，但先以 shadow mode 執行，現行正式 route 仍決定結果；逐 Body 保存新舊差異，不改正式 CornerBrace、relationship 或 diagnostics。
- [x] 2.3 驗證 deferred bundle 不跨 operation、root、role、elevation 或 authority 共用，例外、中止與重跑後不殘留狀態；加入 operation-local lifecycle 測試。
- [x] 2.4 以代表性 Y05 roots（包含正式、multiple、zero relationship）及 Y29 roots 比較 shadow 計算，確認量測值、停止原因、來源 handles 與排序可重現；不修改 DXF、golden 或 saved corpus。

## 3. Stage C — 在 Terminal／Ownership 前啟用准入

- [x] 3.1 將第二階段通過 gate 的 Bodies 作為 Terminal／Contour／Ownership 的唯一 Body 輸入；零組或多組 finite relationship，以及可見長度或細長比失敗者，在此階段停止。
- [x] 3.2 分離「Body 工程角色」與「raw source line」：停止的 Body 不得再充當 host、representative、competitor 或 anchor，但其原始線仍留在同 root 的 source graph，供其他已准入 Body 的 contour／terminal 判斷使用。
- [x] 3.3 新增 ownership focused tests，覆蓋失敗 Body 的 raw lines 仍形成輪廓證據、失敗 Body 不參與 winner 競爭、不同 root／authority／elevation 不洩漏，以及既有 terminal／ownership winner 規則不變。
- [x] 3.4 以 shadow 與啟用 route 逐 root 比較通過 Bodies 的 Terminal、Contour、Outline、Anchoring、Ownership 與 provenance；只在差異皆符合 delta specs 後移除該段 shadow fallback。

## 4. Stage D — 統一 Formal CornerBrace 與 relationship 決策

- [x] 4.1 讓 downstream relationship assessment 使用准入階段已確認的唯一 finite relationship，禁止再以 Terminal、Ownership、classification 或後段候選回選另一個 Body；新增零組、多組與唯一組測試。
- [x] 4.2 將 formalization 條件改為「唯一准入 Body、該 Body 唯一 relationship、既有 Terminal／Ownership hard gates 全部通過」，並維持多個准入 Bodies 為 unresolved；測試不得因排序選第一筆。
- [x] 4.3 移除正式路徑對舊「雙 rail 各自達 50%」、「gap occluder」與 complete／occluded eligibility 的依賴；保留 legacy payload 解碼能力，並以 targeted tests 證明舊分類不再左右新 formal 結果。
- [x] 4.4 使 diagnostics 使用結構化停止證據產生穩定 owner、handles、ordering 與 provenance；測試相同幾何在來源順序不同時仍得到相同工程判斷及可追溯來源。

## 5. Stage E — Repair、Review 與相容性

- [x] 5.1 將前段停止證據接入現有 runtime Review model，不新增 persistence 欄位；以 serializer round-trip 與 schema snapshot 測試確認既有檔案格式完全不變。
- [x] 5.2 更新 repair planning：零組／多組 finite relationship 或准入失敗可顯示並導向既有 Waler／source repair，修補後完整重算；不得由前段停止直接建立或預選新的 `body_relationship_selection` 候選。
- [x] 5.3 驗證既有 `body_relationship_selection` saved payload 仍可讀；只有現況重算後恰好一組 relationship 且通過新 gate 才可安全 replay，否則維持 review／pending 並顯示原因。
- [x] 5.4 在 Review 工程資料中顯示結構化停止原因、D、門檻、左右可見長度與單位；缺值時顯示可理解的缺失原因，不以解析 diagnostic message 取得數值。
- [x] 5.5 覆蓋所有既有 CornerBrace Review 入口，確認相同 operation evidence 產生一致內容，且 protected／pending／excluded、人工 target 與 authority 狀態不被自動改寫。
- [x] 5.6 驗證 repair 的 revision、stale result、取消、失敗與重跑原子性：任何中斷不得留下部分套用的准入、relationship 或 diagnostics 狀態。

## 6. Stage F — 正確性與工程語意回歸

- [x] 6.1 建立 synthetic boundary suite，涵蓋有限交點零／一／多組、600 mm 外延邊界、`D / width = 3`、可見長度門檻的 `<`／`=`／`>`、單側達標、重疊、adjacent、正 gap、反向 support 與退化資料。
- [x] 6.2 在目前 frozen Y05 第三層 fixture 執行逐 root comparison：確認既有 60 支 formal CornerBrace 的中心線、width、Terminal、Ownership、relationship 與 provenance 不變，並逐筆審查新增 early-stop／multiple-body unresolved；不得只比較總數。
- [x] 6.3 在目前 Y29 fixture 執行逐 root comparison：確認既有 52 支 formal 結果不變，原多重 finite relationship 案例在前段停止並保留可修補證據；逐筆保存差異原因。
- [x] 6.4 回歸人工 target、elevation owner、authority/activity boundary、protected／pending／excluded、raw provenance 與 legacy saved payload，確認沒有跨邊界合併、猜配或自動升格。
- [x] 6.5 依影響範圍執行 CornerBrace recognition、terminal、ownership、relationship、repair、review、importer 與 persistence 測試；若失敗，區分預期產品契約變更與非預期 regression，禁止降低 assertion 使其通過。
- [x] 6.6 檢查 git diff，確認未修改 DXF、golden、saved corpus、既有核准 reference 或無關模組；所有必要 fixture 預期值變更須另有明確產品證據，且不在本 change 內偷渡。

## 7. Stage G — 效能、長期文件與完成驗證

- [x] 7.1 以低干擾 instrumentation 分別量測候選建立、准入探測、Terminal、Contour／Outline、Anchoring、Ownership、relationship／diagnostics 與 provenance materialization；同時記錄各階段 Bodies、comparisons 與 early stops。
- [x] 7.2 對 Y05 與 Y29 各做配對的修改前／修改後量測，報告中位數、離散程度、硬體／版本與正式結果比較；不得以 root 數或候選減少量直接推算秒數，也不得把 planning probe 當驗收值。
- [x] 7.3 依最終實作更新長期 truth：至少檢查 `docs/DOMAIN.md` 與 `docs/ARCHITECTURE.md` 的 CornerBrace 准入、流程順序及 runtime evidence 邊界；若內容已完整適用，留下 review 證據而不做無關改寫。
- [x] 7.4 執行專案規定的完整相關 regression 與 architecture boundary tests，確認 Domain／Algorithms／Application／Infrastructure／Presentation 依賴方向未被破壞，且沒有 persistent 或 cross-operation cache。
- [x] 7.5 逐項對照 `proposal.md`、`design.md`、五份 delta specs 與本 tasks，保存實作證據；執行 `openspec validate gate-corner-brace-by-visible-body-length --strict`，並使用 OpenSpec verify workflow 確認 implementation、tests、文件及 scope 一致後，才可提出 archive。
