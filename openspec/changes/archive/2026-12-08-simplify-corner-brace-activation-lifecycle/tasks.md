# 實作任務：收斂角撐 activation 控制流程

## 閱讀導航

- **P0 現在必讀**：[proposal 快速摘要／不變事項／範圍](proposal.md)與本頁四個Stages；進度以下方勾選及 verification 證據為準。
- **P1 實作前閱讀**：下方閱讀表及[design D1–D5／E1–E4](design.md)，每批修改後緊接表列驗證。
- **P2 需要時再讀／可先跳過**：未改的數值幾何、端板resolver、歷史T8效能量測與Solver；不要為本次整理重新設計它們。

## 實作前閱讀

| Stage | 本次設計與現行規格 | 直接程式／測試 |
|---|---|---|
| A 固定基線 | proposal範圍；D1／D4；[scope R5／R6](../../../specs/dxf-corner-brace-normalization-scope-proof/spec.md) | activation／Importer caller；`test_corner_brace_elevation_restore`；目前正式workflow |
| B 舊接線退役 | D1／E2–E4；[模板T5](../../../specs/dxf-corner-brace-block-body-template/spec.md) | activation.candidates／shadow_admissions；route／visible-body-admission tests |
| C 狀態與註解 | D2／D3；[模板T3–T6／T8](../../../specs/dxf-corner-brace-block-body-template/spec.md) | exact-route consumers、support audit registration；block／independent-template activation tests |
| D 最終等價驗收 | D4／D5；上述現行規格及[分組G4／G5](../../../specs/dxf-corner-brace-body-group-selection/spec.md) | 正式語料、manual／elevation／replay、diagnostics、GUI、boundary及verification |

本案`skip_specs: true`，沒有delta；表中的Requirements均為保持不變的現行契約。證據存於本change evidence或`tmp/simplify_corner_brace_activation_lifecycle/`，不寫production目錄，不覆寫DXF／golden／saved corpus／核准reference。所有checkbox須在實作及對應驗證後才勾選。

## 1. Stage A：固定本次基線與退役前提

- [x] 1.1 （A1；D1／E2）重新盤點`candidates(_roles=...)`、`shadow_admissions()`、`legacy_bodies`的caller／reader／patch／動態kwargs，記錄production與test／tool範圍；核對Importer仍走原延後activation、protected legacy deferred仍有用途。以實際搜尋／AST清單驗證只有已點名的無consumer接線可退役；若找到真consumer，停止該項，不新增相容wrapper。
- [x] 1.2 （A2；D4 E3／E4；scope R6）先執行route activation、visible-body admission、block／independent-template activation、elevation restore及support audit的最接近baseline，保存命令、完整結果與失敗點；特別重現restoration測試的`legacy-admission`期待。依E4核對是否僅為過期內部觀測並提出同等保護的最小測試遷移依據，無法區分真restore問題時停止受影響步驟；不刪測試、skip或降低工程斷言，直接相關失敗未解決不算本案驗收完成。
- [x] 1.3 （A3；D4 E1／E2）固定目前revision＋dirty source／正式assets hashes、Python／OS／真Tk與設定，保存本次before完整Y05第三層World／Review／保存投影、逐root route／template種別與呼叫ledger，並保存Y29／Y1A／Y05第一層同設定before。技術核對76 formal／關係、264 Bodies／admissions與58省略／18完整後段；保留現況實際差異，不改baseline迎合歷史數字，並行source漂移的run不採用。

## 2. Stage B：退役舊入口與死欄位

- [x] 2.1 （B1；D1）在`corner_brace_activation.py`移除已核對無consumer的私有`_roles`提前admission／Ownership分支、`shadow_admissions()`與`legacy_bodies`欄位／賦值；保留現行legacy deferred、完整canonical來源／geometry建立、公開API及晚期activation。以diff與caller清單確認不連帶刪其他legacy算法、observability或未盤點helper。
- [x] 2.2 （B2；D1／D4 E2–E4／D5；scope R5／R6、模板T5）立即重跑`tests.test_corner_brace_route_activation`、`tests.test_corner_brace_visible_body_admission`及A2受影響案例；確認protected／unknown／excluded仍零canonical升權，正式結果相對baseline不新增差異。若A2已證明只有restoration內部標籤過期，依E4最小遷移該觀測並保留實際admission／停止證據與全部工程／權限負例，原失敗完整留存；不得補造舊route標籤、改winner、刪測試或降低斷言。相關測試須通過，否則停止本批驗收。

## 3. Stage C：集中既有轉換並修正過期註解

- [x] 3.1 （C1；D2；模板T3–T5）在現有activation模組內集中pending及完整geometry／fallback reset等多欄位轉換；沿用原`_CornerBraceRootRoute`實際型別與`record()`、狀態字串、`canonical_calls`，清理原本需要清理的暫存而保留bundle／audit與原因。以真正正常miss／retry測試核對core／producer／audit次數、bundle identity及候選／停止訊息不殘留或重複；不新增state框架或第二份索引。
- [x] 3.2 （C2；D2；模板T4–T6／T8）集中模板採用及activation中間／完成結果的多欄位更新，保留prototype／generation與body-only／T8兩種語意；維持`record → register_template`及`record finite computation → register_template_finite → views`的原時點與實際物件identity，不改registry／audit責任。以diff及既有registration反例確認未延後、合併或重排中間發布。
- [x] 3.3 （C3；D2／D5 E2／E3）緊接執行`tests.test_corner_brace_block_template_activation`、`tests.test_corner_brace_independent_template_activation`、`tests.test_corner_brace_body_selection_activation`與`tests.test_corner_brace_support_audit`；驗collection miss仍保留body-only完整後段、T8當地失敗不重找、舊body-only單次fallback／late retry、mutation／copied／foreign evidence拒絕、第二root失敗不部分提交與close／abort失效。只補既有測試未涵蓋的行為，不照抄setter欄位寫鏡像測試。
- [x] 3.4 （C4；D3）修正activation、scope、diagnostics與必要recognition接線附近過期的未接線／全legacy註解，明確區分scope proof、正式consolidation與觀察事件；核對diff僅註解／docstring，原診斷文字與producer仍不變，不全面重寫其他模組。

## 4. Stage D：完整輸出、權限與收尾驗證

- [x] 4.1 （D1；D4 E1／E2、D5）用A3同一固定環境執行Y05第三層after完整workflow，逐欄核對formal／Body／admission／disposition／relationships／contact／cuts／來源binary64／diagnostics／World／Review／保存投影exact一致，逐root route與core／Ownership／projection／audit／retry次數保持；驗76／264與58／18，分開列8／67／1的mode維度。不用0.5／12mm、數量相同、輸出排序或刪private／debug欄位接受本次差異；驗收工具及證據放tmp，不改核准fixture。
- [x] 4.2 （D2；D4 E1／E3、D5）核對A3的Y29／Y1A／Y05第一層完整after，執行與修改直接相關的manual／template replay、elevation restore、body disposition、diagnostic producer／review compatibility及DXF boundary回歸；以真Tk建立／update／destroy及既有GUI正常／錯誤交易測試確認live state與worker行為不變。保存passed／failed／errors／skipped，環境失敗不得算通過；新證據若擴及其他模組再決定一次repository suite，不每批重跑全庫。
- [x] 4.3 （D3；D1–D5）審查最終diff及前後symbol／caller／狀態轉換對照，確認舊分支與死欄位已退役、更新集中且沒有新增wrapper層、框架、政策、cache、數值調整或公開API變更；核對production修改限activation，其他三個目標模組僅必要註解，DXF／golden／saved corpus／reference／main specs與其他change未動。若需改長期Architecture／Domain／Workflow truth，停止重新界定scope，不提前改文件。
- [x] 4.4 （D4；D4／D5）執行`openspec validate simplify-corner-brace-activation-lifecycle --strict`並完成OpenSpec implementation verification，交付範圍／現行Requirement對照、E1–E4證據、測試失敗分類及完整性紀錄；直接相關測試全部通過、無新回歸／無不可解釋輸出差異才勾選完成，restoration不得只列既存失敗而跳過。其他有明確非本案證據的既存失敗原樣保留且不稱全庫全綠。本案不主張加速，保留歷史效能inconclusive與雙圍令待修限制；不自動sync或archive。
