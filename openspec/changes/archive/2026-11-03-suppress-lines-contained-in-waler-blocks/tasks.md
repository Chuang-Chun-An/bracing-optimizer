# 圖塊重複 LINE 略過實作任務

## 閱讀導航

- **P0 現在必讀（2 項）**：[proposal.md](proposal.md)「快速摘要」、「主要流程」、「已確認決策與保守邊界」；下方「實作前閱讀」中目前群組對應列。
- **P1 實作前閱讀**：依群組讀 design Decision 與 spec Requirement；每項附驗證條件。
- **P2 需要時再讀**：主規格 `member-elevation-connections`、`member-elevation-persistence` 及既有來源排除／Review 保存契約。Solver、材料配置與其他構件辨識可先跳過。

## 實作前閱讀

本檔追蹤本 change 的實作與驗證。規劃修訂階段已結束；使用者明確啟動 apply 後，依序實作並以 checkbox 記錄已驗證完成的任務。apply 不自動執行主規格 sync 或 archive。

固定流程：頂層 LINE → existing independent／manual／persisted facts 有則 PROTECTED、原 validation 繼續 → 相同合法 usage／group → 可靠 root finite envelope → 100% containment → 與實際有限 boundary／envelope segment geometry equivalence → 全部成立才 AUTO_SUPPRESS；否則保留原流程。高程、材料、contact face 及 root active／excluded 不作 eligibility；LINE 既有高程紀錄僅以存在作 protection。

新增責任僅為 A：raw-source duplicate suppression。已獨立 source／member 的 consolidation、HATCH claim、candidate dedup、duplicate／overlap／competition、connection 及高程語意全部引用現行正式主規格，見 [設計](design.md)「來源分類與既有工程流程的責任邊界」。本清單不要求新增／刪除其 elevation gate、重排 validation 或重定義 missing／collision／requires_review。既有工程測試只在受影響範圍作回歸，不成為新增政策的驗收。

| 群組 | Proposal | Design | 新規格 Requirement／模組 |
| --- | --- | --- | --- |
| 1. 純幾何與驗收基準 | 現況與目標、不變事項 | D1、D2、D6 | 「圖塊必須先以自身來源完成一次辨識」、「散線必須整條位於實際有限範圍內」、「散線還必須與圖塊實際有限邊界等價」；DXF 純幾何與相鄰測試 |
| 2. 保護投影與分流 | 主要流程、已確認決策 | D1～D4、Architecture Alignment | 「只有相同圍令用途的原始頂層 LINE 才適用」、「已有獨立資料的來源必須保留」、「略過只改散線分流且不可回流」、「略過須可追溯但不新增人工排除操作」與組別 delta；importer／Workflow／source identity |
| 3. Review 生命週期 | 已確認決策與保守邊界 | D3、D5 | 「已有獨立資料的來源必須保留」、「分流須可穩定重建且不改保存格式」及 eligibility 不使用高程；排除／replay／保存續作 |
| 4. 整合驗證與文件 | 不變事項、Impact | 責任邊界、D6、風險與取捨 | raw-source 新情境、Y05 驗收與有限組別例外；受影響既有測試只作回歸，不新增工程高程驗收；未來實作完成後的長期文件 |

連結：[新規格](specs/dxf-waler-block-line-suppression/spec.md)、[組別 delta](specs/dxf-waler-level-groups/spec.md)、[設計](design.md)。

## 1. 純幾何與驗收基準

- [x] 1.1 在第三層素材測試建立 source-faithful 基準：記錄 DAF 自身外緣、有限 segment 引用、端部、來源軸及約 358 mm 寬度，比較五條 LINE 的有限端點／覆蓋；驗證三條實際重複邊、另兩條外側 28 mm，不用 W* 或僅 containment 作基準。
- [x] 1.2 在 DXF 純幾何層實作由第一輪來源 facts 建有限區域及提取實際可匹配 segments 的 helper；以旋轉／非矩形、開放長邊、單線未知寬度、退化／自交／端部不唯一測試，驗證不補外框，虛擬端部／topology closure 不是 equivalence 證據，原 envelope 演算法不變。
- [x] 1.3 實作 boundary-inclusive 整條 containment predicate；測邊界、內部、部分越端、旋轉 AABB 空白、凹區中段越界與 1e-6 mm 兩側，驗證不切線、不用 5／25／50 mm 外擴，且 containment true 不直接等於 suppression。
- [x] 1.4 實作實際有限 segment 的 geometry-equivalence predicate；測完整重合、endpoint reversed、<=1e-6 mm 尾差、>1e-6 mm offset、短子段、部分 overlap 加延伸、內部斜穿、內部另一位置平行線、另一實際邊界、旋轉及大 WCS 局部計算，驗證有限端點與雙向覆蓋皆等價才 true，不最近搜尋、不拼接／補線。

## 2. 保護投影與來源分流

- [x] 2.1 在 Workflow／既有來源工具投影全部 independent／manual／persisted source facts：member identity、binding、任何值／狀態的 elevation record、manual geometry／material、confirmation、exclusion、saved identity、composite membership；以有效及 invalid／mismatched／colliding／requires_review 資料測試，驗證存在即保護、完整成分不拆、無法安全解析沿原驗證拒絕／待確認，不把失敗投影當空集合。
- [x] 2.2 在 importer 準備全部同用途 layers 的 root 第一輪來源結果、實際 segments 與不可變區域，正式路徑重用；以 layer 順序反轉、失敗 root、接觸側未定與窄呼叫計數測試，驗證一次來源辨識、原順序／訊息／HATCH claim 不變，來源幾何不以高程／材料／contact face gating。
- [x] 2.3 在 LINE merge、catalogue／candidate／ReviewItem 建立前，按 protection → same legal usage → reliable envelope → containment → equivalence 接入分流；測同用途跨 CAD layer、跨用途拒絕、其他型別／角色／子圖元不適用及內部非等價線保留，驗證不建立高程 subject、binding、owner 或增加 block handles。
- [x] 2.4 處理多 root 匹配；交換輸入順序，驗證只略過一次、成功 root／boundary matches 穩定，僅 containment 而不等價的 root 不列成功，不合併 roots 或選 owner，原一般去重／工程競爭照舊。
- [x] 2.5 用既有 evidence／debug 提供 LINE handle／layer／usage、matched root／實際 boundary fact identity、reason、root_excluded 及 containment／equivalence outcome；測 active／excluded root 追溯完整，沒有新 blocking ProblemRecord、人工 excluded_sources／restore，原 SourceGeometry／DXF bytes／raw counts 保留，candidate／member counts 才反映分流。
- [x] 2.6 對下游沿原契約產生的 root 工程失敗加入本能力整合測試；只驗證重複 LINE 不回流、不建自己的 W*／候選點／連接，root 首次來源 identity／axis／width／end facts 不變，未覆寫原診斷，沒有第二次 convert 或 root 重辨識；不實作或重新定義下游高程／材料／接觸側 gate。

## 3. Review 保護、排除與保存續作

- [x] 3.1 在 Review 恢復／replay 測試涵蓋舊無高程 member identity、獨立 elevation record 各值／狀態含 missing／requires_review／collision、binding 及人工 geometry／material／confirmation／exclusion、五線複合來源；驗證原資料先受保護、整體保留，原 validation 不被 suppression 隱藏，不按 W* 或幾何猜配。
- [x] 3.2 以原始 root geometry 驗證 active → excluded → restore；相同 duplicate LINE 全程 suppression，root excluded 時不恢復正式 member／material／connection／contact-face 效果，diagnostic 顯示 excluded；excluded root 幾何不可靠時保留 LINE，不建立任何高程資格／啟用路徑。
- [x] 3.3 在 LINE 無保護且幾何／用途固定的情境中改 root 高程為有值、缺值、requires_review／collision，及改正式 material／contact face；只驗證 raw-source suppression eligibility／集合不變，未覆寫既有處置。另驗證 LINE 只要有自己的 elevation record 即受保護，不讀值／狀態來比較或篩選保護；此項不新增任何獨立構件高程整合／blocker／連接驗收。
- [x] 3.4 在 Workflow 改正式工程線／材料，驗證範圍與等價 segment 仍取原始 source facts；改 DXF／source usage／保護事實後沿既有 fingerprint／recovery 安全流程重判，驗證位於內部但已不重合、或移出範圍的線保留，不沿用過時 suppression。
- [x] 3.5 驗證 fresh、同 fingerprint 記憶體續作及保存後清 cache 的磁碟重建分流等價；必要時僅補派生 cache 的幾何／保護輸入失效條件，確認無新 schema／owner／exclusion／略過線高程紀錄，debug 不誤成獨立資料，舊無效／獨立來源重開仍受保護。
- [x] 3.6 執行受影響 staged mutation／manual replay 失敗與 completed Project Open／Save 測試；確認失敗保留 state，完成 Project 不因本能力重辨識／改 rows，投影不形成第二份 truth 或改工程高程 compatibility。

## 4. 整合驗證、文件與完成檢查

- [x] 4.1 正式第三層素材 fresh import 回歸逐條斷言 D8D／DA3／DA8 的 containment = true、geometry equivalence = true 及同一匹配 DAF 實際有限 boundary 引用；D8E／DA9 保留，DAF identity／axis／ends／約 358 mm 寬度不變且不擴成 386 mm；另加 DAF／synthetic 內部完整包含但不等價的 anti-overreach fixture，斷言保留 loose-line recognition，不用 W* 或全圖總數驗收、不降低剩餘兩線失敗 assertion。
- [x] 4.2 對其餘四份素材與本次受影響的 waler contact face／level groups、source exclusion、來源保存／Review、input／assets 執行既有回歸；高程來源測試若受投影變動影響，僅沿原 assertions 執行。驗證本次差異限於無保護重複有限邊界 LINE，不無條件更新基準；不得為此新增 HATCH／一般 consolidation／dedup 高程 filter、same-elevation-first 流程、duplicate／overlap／competition blocker 政策或 Strut／Brace 配對實作與工程驗收。
- [x] 4.3 focused tests 通過後，以專案 unittest 執行 `test_dxf_module_boundaries`、`test_application_domain_boundaries`、`test_presentation_module_boundaries` 與上述選定模組並記錄結果，確認沒有 GUI／Workflow 反向依賴、ownership abstraction、額外高程 eligibility 或 Solver 變更。
- [x] 4.4 僅在未來實作及回歸驗證後，更新 `docs/ARCHITECTURE.md` 有限來源例外／state ownership 及 `docs/WORKFLOW.md` 的 protection → containment → equivalence、不回流與 excluded-root 原始幾何流程；確認未宣稱 containment 即充分、未改 Domain／Solver／schema，且未把規劃寫成已實作事實。
- [x] 4.5 僅在未來 apply 完成後，對照 proposal、design、兩份 delta spec 及此清單做 implementation verification，執行 strict validation 並 review 實作差異；驗收僅涵蓋本案 raw-source 例外的幾何等價／反例／三二分流／保護／excluded-root／續作，附受影響既有回歸證據、列剩餘 blockers；確認未越界修改任何既有高程 eligibility、validation ordering 或工程政策。

完成證據與已知限制：[verification.md](verification.md)。
