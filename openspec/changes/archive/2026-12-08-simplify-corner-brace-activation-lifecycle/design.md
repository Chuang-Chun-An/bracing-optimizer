# 技術設計：保留辨識契約，收斂 activation 控制流程

## 閱讀導航

- **P0 現在必讀**：方案摘要、D1退役範圍、D2狀態與註冊順序、D4等價驗收；其餘細節可先跳過。
- **P1 實作前閱讀**：[proposal 的範圍與停止條件](proposal.md)、[tasks Stages A–D](tasks.md)，依修改位置讀D3／D5。模板重試與人工保護須對照[模板 T3–T6／T8](../../../specs/dxf-corner-brace-block-body-template/spec.md)及[scope R5／R6](../../../specs/dxf-corner-brace-normalization-scope-proof/spec.md)。
- **P2 需要時再讀／可先跳過**：[Architecture 的 CornerBrace scope-gated evidence](../../../../docs/ARCHITECTURE.md#cornerbrace-scope-gated-evidence-與-review-ownership)、[Workflow 自動辨識與端板歸屬](../../../../docs/WORKFLOW.md#cornerbrace-自動辨識與端板歸屬)、歷史T8效能報告。數值幾何、Solver與雙圍令算法不在修改範圍。

## 方案摘要

保留現有兩階段流程：先準備每root來源與待處理資料，圍令／支撐工程線就緒後由 `activate_deferred_roots()` 統一處理。本案刪除另一條無caller的提前計算接線，再將多欄位狀態更新集中到現有模組內的少量具名入口；不增加新服務層或另一套驗證器。

`route`指operation內保存一個root目前進度的私有紀錄；`record()`是將該紀錄交回operation的現有入口。`body-only`為舊本體模板＋完整後段，`T8 collection`為完整可靠集合＋合格時省略重型後段，兩者語意保持分開。

## 決策對照

| 決策 | 既有契約／實作約束 | 任務 |
|---|---|---|
| D1 僅退役已核對的舊入口 | scope R5／R6；模板T5；目前Importer的延後activation | A1–A3、B1–B2 |
| D2 集中更新而不改型別／次序 | 模板T3–T5／T8、現有registry identity檢查 | C1–C3 |
| D3 註解與責任如實描述 | visible R7；正式consolidation仍正式執行 | C4 |
| D4 本次前後exact等價 | 模板T6、scope R6、G4／G5、既有人工保存契約 | A2–A3、D1–D3 |
| D5 分批驗證與獨立效能邊界 | 模板T7的既有效能限制不重開；專案回歸／boundary規則 | B2、C3、D1–D4 |

此表引用既有Requirements，沒有新增delta；`.openspec.yaml`以`skip_specs: true`明示純Implementation Detail整理。

## Context

動機見[proposal Why](proposal.md#why)。本次審查的直接依據如下，行號為planning時點，Apply須以實際symbol重核：

| 已觀察事實 | 程式／測試依據 |
|---|---|
| 正式caller未提供私有`_roles` | `importer.py`約982–993；後段`recognition.py`約2710啟動activation |
| 舊即時計算及shadow入口仍在 | `corner_brace_activation.py`約150–428、695–711；production／tests／tools／main的靜態搜尋未找到相應caller |
| `legacy_bodies`只寫不讀 | activation的route欄位及舊分支賦值；相同本體已在deferred資料中 |
| 消費者要求原route實際型別 | `corner_brace_block_body_templates.py`約268、433的exact type檢查 |
| registry依賴先記route再登記geometry | activation約526–529、1061–1064；`corner_brace_support_audit.py`約277–305 |
| 舊標籤仍有測試期待 | `tests/test_corner_brace_elevation_restore.py`的`test_restoration_uses_new_tokens_and_remains_protected_with_zero_core_calls`約85–107 |

本段記錄planning時的caller審查，不等於宣稱全部回歸通過；Apply的runtime baseline與實際結果見[verification報告](verification-report.md)。

## Goals / Non-Goals

**Goals：**讓正式入口與主要狀態轉換更容易沿程式追查，減少無用途分支及多欄位手工更新。輸出、權限與實際計算範圍保持。

**Non-Goals：**不以重構建立新state框架、protocol hierarchy或服務層；不搬registry、不統一Body型別、不重用relationship結果、不合併數值政策，也不修一般分組／18B0／雙圍令問題。

## Decisions

### D1 只移除已點名且證明無consumer的私有接線

Apply A1再查caller、patch／getattr字串、動態kwargs及目前工具用途，確認退役集合為：`candidates()`的`_roles`參數與其即時計算分支、`shadow_admissions()`及`legacy_bodies`欄位／賦值。保留`_roles=None`時真正使用的legacy deferred註冊、完整canonical幾何建立與延後activation，不以刪分支之名刪除legacy算法。

不順手移除其他舊helper、observability欄位或尚未盤點的私有API。若找到真consumer，先停止這項退役並回報，不另加「相容wrapper＋新入口」維持兩套接線。

選擇直接退役而非保留deprecated wrapper，是因目前沒有正式caller；這個前提若不成立，本案範圍須重新評估。

### D2 沿用原route與record，集中必要的多欄位轉換

`_CornerBraceRecognitionOperation._roots`仍是當次進度的唯一owner。保留`_CornerBraceRootRoute`實際型別、現有`record()`入口、`route`／`template_mode`字串與`canonical_calls`觀測語意；只移除D1明列死欄位。不換子類、union、公共enum或持久state。

建議集中以下轉換；實際名稱依程式可讀性決定，不為每個單欄位賦值新增wrapper：

| 轉換 | 必須保留的效果 |
|---|---|
| 建立pending block root | 保存自己的bundle／context／block source，尚未建立geometry，不提前做Ownership |
| 完整幾何建立或fallback reset | 使用原有效bundle與一次完整geometry，清理原本已清理的views／admissions／stopped／ranking等暫存；保留理由及次數 |
| 採用已重綁模板 | 完成原資格檢查後更新deferred geometry；區分T8 binding與舊body-only，不新增資格 |
| 發布activation中間／完成結果 | 使用原computation、admissions與views，於原時點交回operation，保留停止訊息與ordering |

這些入口以現有`replace()`產生相同route；外部計算、source freshness及registry驗證仍在原責任層。更新集中不代表可以延後全部`record()`到迴圈末尾。尤其必須保持：

1. 更新並`record(route)`，才`register_template(geometry, operation)`。
2. finite computation與admissions先`record(route)`，才`register_template_finite()`；之後才產生／記錄views與停止證據。
3. `_roots[root].deferred.geometry`、registry entry與consumer所見實際物件仍須相同；不得用equal-but-copied替代identity。
4. prototype發布／generation失效、舊body-only重試、T8當地失敗、corrupt abort與`__exit__`清理的次序和次數不變。

集中轉換不增加第二份狀態索引，不將正常miss提升為scope失敗，不新增原consumer未要求的拒絕資格。

Rejected：重建通用狀態機、將多種route改為子類，或同時搬audit／registry責任。它們會擴大exact-type／identity相容範圍，超過本次減少舊接線的目標。

### D3 只修正過期註解，不改正式診斷處理

修正scope evaluator「所有caller仍須legacy」與diagnostics「尚無正式caller／unconnected」等過期敘述，說明proof本身不授權啟用，但當前正式caller已依完整gates分流。`_isolate_canonical_corner_candidates()`仍執行其正式canonical consolidation／ordering／來源處理；不能因模組名含diagnostics而移除或降為純observer。

診斷全文與編碼、owner、handles、severity、ordering均不在文字整理範圍。既有註解若記錄歷史原因，可保留並標清適用時點，無須全面改寫各模組文件。

### D4 固定本次基線，完全等價而非重用歷史容差

Apply前保存實際Git revision＋dirty source hashes、正式assets hashes、Python／OS／Tk、當前設定及完整結果；不使用舊source snapshot冒充現在的before。其他對話若同時修改雙圍令或共用Workflow，先固定可比較版本；前後snapshot漂移的run不算驗收，不以還原他人改動解決。

**E1 輸出等價：**本次before／after的formal幾何、Body／admission／disposition、relationships／contact、terminal／Ownership、全部原raw bits與來源、diagnostics全文／owner／handles／相對順序、World／Review、人工／高程與保存投影逐欄一致。runtime政策標識及有效guard語意保持，不能刪private／debug欄位或排序全部輸出掩差異。只不比較本來不屬結果的計時、log路徑、跨process operation-token記憶體地址；token的freshness／失效另以反例驗證。

**E2 分流及工作量：**逐root比較route、template mode、模板適用種類、完整core／支持producer／audit／重型Ownership呼叫數及fallback／retry原因；次數與原有觀察點不因集中轉換改變。正式Y05核對76支formal／關係、264 Bodies／admissions與58省略／18完整後段；8 prototype／67 template／1 fallback是另一個mode維度，分開列報。18B0仍走其原body-only＋完整後段，不作handle特例。

**E3 失敗與保護：**覆蓋protected／pending／excluded／unknown無canonical升權、collection miss保留body-only、無模板時一次完整處理、T8採用後當地失敗不重找、舊body-only單次fallback／late retry、foreign／copied／mutation／corrupt evidence abort、第二root失敗不部分提交、close／abort引用失效，以及人工／高程／Resume不變。

**E4 既存失敗：**優先重跑上述restoration測試。若整理前已因`legacy-admission`標籤期待失敗，保存原assertion與before／after重現，不刪測試、不skip或降低工程斷言，也不改production補造舊標籤。若能以當前main specs及真實晚期activation證明只有內部標籤觀測過期，可做最小測試遷移：保留新token、protected authority、零canonical呼叫、原高程／人工資料，並仍證明同root目前admission／停止證據確實產生；不能僅刪掉對admission的要求。保存原失敗、遷移理由與相同負例，讓測試對準當前契約而非不存在的接線。若涉及真正restore行為、無法證明同等保護，或需改main spec，停止受影響清理並提出具體問題。此測試是直接相關驗收，未解決前本案verification不得完成；不能將它留作既存失敗而勾選全部完成。其他不相關失敗另列before／after證據，不得算passed。

既有T7的0.5／12mm是模板與完整oracle的歷史契約；本次不改幾何，不能使用該預算接受新的before／after差異。602-Body完整oracle仍可作既有測試，不是本次production 264-Body before。

### D5 依影響驗證，沒有加速承諾

先執行route／admission及template相關tests，再執行完整角撐相關回歸、人工／高程／Resume與`tests.test_dxf_module_boundaries`。只補現有測試不足以證明的行為，例如經真正fallback／retry入口確認沒有殘留／重複候選或停止訊息、原bundle保持且core次數不增加；不為setter逐欄照抄實作寫鏡像測試。

正式資料採本次固定before／after完整workflow對帳，至少Y05第三層一次配對，並沿既有fixtures核對Y29、Y1A與Y05第一層。Tk須真正建立／update／destroy；沿現有GUI正常完成／錯誤交易測試核對worker與live state，不mock初始化。環境失敗或skip要明列未驗證。

本案不需要兩模式各五次benchmark，不主張端到端加速；正常驗收wall僅記錄環境與異常，主要保護呼叫次數／計算範圍不變。若出現新呼叫、延遲或輸出差異，再針對新證據補量測。完整repository suite不在每一步重跑；最終是否需擴大一次，依實際受影響邊界及專案標準檢查決定，未改Solver不額外做Solver效能研究。

## Architecture Alignment

沿用[ARCHITECTURE](../../../../docs/ARCHITECTURE.md)的DXF recognition／operation協調責任；Importer仍負責來源轉接，Workflow仍擁有live state與交易，Domain／Solver／UI不新增依賴。本案僅在現有activation owner中集中更新，不改existing helper單向或反向依賴，不為「順便乾淨」拆更多模組。

Source bundle／audit、模板內容／獨立性、admission、disposition與正式輸出保持各自既有truth；轉換入口僅組合已產生資料，不重算規則。Manual、diagnostics與summary繼續讀同份structured evidence。Architecture／Domain／Workflow長期truth預期不變，故不預先改長期文件；若實作需要改truth，先停止並重新界定scope。

## Risks / Trade-offs

- **誤把protected legacy deferred當死分支** → A1精確盤點branch與caller，B2以零canonical呼叫、人工與高程反例驗證。
- **集中record破壞identity／註冊中間態** → 保留D2兩個先後關係及exact type，C3驗forged／copied／abort與晚期重試。
- **既存舊標籤測試被當成新回歸或被偷偷修掉** → A2先記現況，依E4分類並保存原斷言，不擴工程政策。
- **重構變成第二套state框架** → 輔助入口限現有多欄位轉換，不新增路由器、schema、cache或scope判斷；以主流程更短且轉換責任集中審查，無行數KPI。
- **與雙圍令並行修改混淆輸出／時間** → 固定dirty source與assets，記錄實際版本；不可比較的run停止驗收，不據此歸因或修其他change。

## Migration Plan

依tasks A→B→C→D逐批實作／驗證，任一新差異停止下一批，修正或撤回本案該批變更，不回退他人工作。沒有使用者資料migration、schema升版、main spec同步或新權限；既有保存資料與reference原檔保持。完成後以實際證據撰寫verification，OpenSpec strict與implementation verification通過才可提出後續封存審查。

## Open Questions

無待決產品政策。轉換函式實名與精確數量留實作選擇，不影響上述scope／契約。restoration標籤是已具體列出的驗證工作，不以未知答案預填通過。
