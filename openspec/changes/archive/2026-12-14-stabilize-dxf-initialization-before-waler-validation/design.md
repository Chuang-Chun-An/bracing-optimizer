# Design

## 閱讀導航

- **P0 現在必讀**：D1 初始兩組、D3 判側與正式關係、D4 指紋的用途與邊界。
- **P1 實作前閱讀**：恢復設定前置修正讀 A0b；本次 Beam 修正只需先讀 A0c、初始設定 delta 同名 Requirement 及 [tasks A0c／A0d](tasks.md)；其餘流程接線讀 D2，保存／還原讀 D5，結果、效能及兩案交接讀 D6／D6.1。
- **P2 需要時再讀／可先跳過**：[歷史成本報告](../../../tmp/y05_slowdown_20261206/report.md)、[初始化控制實驗](../../../tmp/y05_initialization_savings_20261208/report.md)。配對 UI、角撐本體算法及 Solver 搜尋不在本案重設計範圍。

## 方案摘要

沿用目前私有 prepared workflow：可靠來源／本體及早期判側先成立，普通 0／100 mm 設定先交接，再以齊備資料判斷正式關係及雙圍令權限。外層保留完整交易及發布檢查；內部依實際用途使用完整必要證據，不反覆展開同份全案資料。不新增全域 cache、通用 owner 或第二套幾何算法。

## 決策對照

| 決策 | 對應 delta 條款 | 任務 |
|---|---|---|
| A0c Beam 中間候選的來源設定承接 | initial-design「Beam 還原須保留逐步合併的來源設定證據」 | A0c、A0d |
| D1 初始兩組 | initial-design「初始分區與空材料型式必須成為一般設定」；support-adjacency 零高程初始區 | B1、B3 |
| D2 連續交接 | initial-design 連續交接；double-waler 齊備設定 | A2、B2–B4 |
| D3 判側與正式關係分離 | double-waler「可靠判側不得與正式關係或零關係證明混用」 | C1–C2 |
| D4 完整且分用途的目前性 | double-waler「證據重用須保留完整依賴及交易目前性」 | A2、C5（C3／C4 已移出） |
| D5 既有資料與當前還原 | initial-design 保護情境；既有 source exclusion／pair contract | D1–D4 |
| D6 完整結果與效能 | 三份 delta 全部情境 | A1、E1–E4 |

initial-design、double-waler 分別指本案 `dxf-review-initial-design-settings`、`dxf-double-waler-settings` delta。

## 背景與已確認證據

問題與產品決定見 [proposal](proposal.md)。目前來源辨識已有 `build_planar_side_evidence`、`resolve_waler_contact_faces` 與 `resolve_double_waler_contact_permissions`；不是缺一套新的判側算法。後續 lifecycle／projection 同時處理設定、工程線及關係，因此可能把不同階段的狀態混用。

- 原初始化先做 lifecycle，普通設定尚空；`project_pair_design` 清除暫時高程後，初始化又跳過缺高程者，之後補回同批 169 筆，造成三次入口。
- 後續 early-two 控制已提早提供普通設定，但仍有兩次完整 prepare，未證明加速。其已保存 checkpoint 顯示：第一次已有 76 支角撐與 264 筆本體處置，尚有 115 筆 blocking admission；完成既有本體處置後成為 76 個成功 winner／188 個非阻擋 loser，blocking admission 歸零。W8／W9 線先撤回，之後因線不可用再次 prepare 才恢復。不能再把剩餘重跑只歸因於高程。
- 成功本體的處置更新不是新增角撐。本體 finalizer 並非冪等，不能直接「前面再呼叫一次、後面照舊」。事後覆蓋處置的敏感度實驗只定位 gate，並未證明移動實際流程安全。
- 歷史觀察流程 204.331 秒中，70 次簽章共 116.856 秒，包含 22 次完整 World 共 91.056 秒；16 次同值重算 64.142 秒不代表全部能直接省略。各項有包含關係，不能相加。

本對話另做原程式的唯讀、暖機 kernel 微量測，資料為兩個原 assembly／四支雙圍令；沒有修改演算法或省略保護：

| 範圍 | 中位秒數 | 解讀 |
|---|---:|---|
| 已分組來源的雙圍令準備 | 1.372 | 不含 DXF read／來源分組 |
| 原自動 contact refresh | 0.033 | 不是完整 scoped prepare 的可替換等價結果 |
| 目前 pair relationship 讀取 | 0.053 | 不代表其完整授權成本 |
| 單次 scoped prepare，含入口 World baseline | 35.322 | 三次各 22 個簽章、6 個完整 World 簽章 |
| 上列其中全部簽章 | 33.578 | 與 prepare 有包含關係 |

三次 prepared 完整結果簽章均符合對應 checkpoint；輸入未變。這是函式成本歸因，不是改版成效或完整流程正常驗收。歷史正常中位 82.407／173.227 秒屬不同程式版本；近期控制也有不同整體耗時，不混用相減或承諾回到 82 秒。實作時仍須建立當時版本的正常前測。

## 目標與技術邊界

這是既有流程與證據交接的局部修正，不新增工程政策。可靠構件資格、接觸側、正式關係、衍生權限與完成／共同計算資格各自表達；不得以同一個「有無連接」布林值決定全部狀態。普通 settings 是有效高程唯一真相；當前來源及結構化工程事實是判側／關係的真相，指紋只證明其適用性。

已核准的 A0 前置修正只恢復既有 `dxf-corner-brace-body-group-selection` G3：一般 canonical 流程的目前 source scope、unit plan、唯一 winner 及實際 Body 映射可提供來源多模型證據，不強制具有模板 collection。保留 operation／context／bundle 目前性、原來源／Body 完整對應、同單位不得重複及真正 Ownership 阻擋；模板路徑沿用原 collection 檢查，不以 recognition_method 白名單放行。Y1A 全部 26 個誤報來源均已觀察到兩個不同且唯一的可信單位，52 支角撐／連接已成立。此為 consumer 接線修復，不重開一般分組完整性缺口或更改工程政策。

## 設計決策

### A0b：已核准的恢復身分／普通設定交接

當次 `_produce_corner_brace_elevation_bindings` 已以完整 raw／leaf／有限 Body／relationship 證明舊、新 owner 一對一，普通設定 consumer 才可依 `DXFImportResult.source_elevation_bindings` 查回原 assignment key。沿用原 zones／forms／assignments 與有效高程 resolver，不改正式 Body／legacy 幾何、不回寫新的對應資料或改 authority。缺少當次 binding、跨角色、多個 assignment keys 或非一對一者不猜配；保留原資料並要求 review。高程投影、設計待選、顯示與正式交接共用此最小 key lookup，不能只有高程單一讀取點恢復。

確認仍由原完整當前工程簽章決定。本次追查發現 Y1A 的 protected legacy 重建雖可唯一對回 physical rails，代表案例的端板有限支持由一端變成兩端，與 canonical 保存內容並不相同；本前置修正不複製舊 Body／確認、不正規化掉這個差異。若原完整測試仍要求此時全部確認保留，停止並回報規格／測試與工程投影差異，不能降低斷言換通過。來源 DXF、golden 與 saved corpus 不改。

### A0c：Beam 逐筆合併保留來源設定證據，不替部分候選授權

這是保存設定承接的前置修正，不是初始化補值。Y05 第三層既有快照中，`204B／209F／20C9` 與 `2060／208A／20B4／20DE` 各為一支 Beam，原完整 owner 與各單一來源的高程綁定仍在。唯讀實際來源重現確認：A＋B 合併後，新的中間 key 查不到原設定，下一次合併被擋；fresh 共 62 支 Beam，記憶體 Resume 變 64 支。相同快照的 pair relationship proof 仍完整，但 `pair_engineering_data` 在 Resume 因 BM29 缺有效來源高程失敗，導致 W8／W9 原組衍生線撤回。這些證據不代表已找出全部差異或已證明修後效能。

保留 `_deduplicate_candidates` 的逐筆流程、既有 axis／path 幾何門檻與來源衝突保護。中間候選沿累積的原始來源證據核對唯一保存 owner，不能只以合併後臨時 key 判定高程遺失；也不能只靠 `assembly_owner` 的 handles 包含關係或相同數值授權繼承。沿用當次可信來源／recovery 證據，核對各 constituent 的來源對應、角色、目前有效性、不可用／排除狀態、唯一 owner 及有效高程；必要證據不足即不授權此次續接。

中間候選僅是同次來源準備中的合併證據，不是獨立已接受 member。只有當前幾何仍成立且完整精確來源組可重新成立時，才由原 owner 讀取原普通設定。部分來源缺少、變更後未重新證明、綁定衝突、不同 owner／高程、人工清空或 requires_review 都不得藉此取得設定；保留原資料與原 recovery／Review 行為，不猜零、不將完整 owner 設定複製給部分候選。證據不寫回永久 alias／cache，無 schema migration。

先用三／四來源 focused tests 證明逐步承接及拒絕反例，再跑 Y05 fresh／記憶體 Resume／磁碟 Resume，完整比較 World、Review、設定、確認與 completion。檢查兩組 Beam 是否維持原完整身分及 W8／W9 是否自然一致，不複製舊 grant／工程線。沿用完整 pair 檢核，不同步重設計 `pair_engineering_data` 的全案高程驗證。若仍有差異或必須放寬來源、幾何、權限門檻，停止回報；不得宣稱本案效能已完成。

拒絕改成依歷史分組直接還原：仍需驗當前來源及幾何，且本次已知缺口是逐步合併的證據交接，無需更換整體流程或擴至其他角色。

2026-12-10 規劃對齊補充：A0c 已完成；上述拆組與 W8／W9 撤權是修正前定位。較新的 [A0d 三相報告](../../../tmp/beam_elevation_reassembly_20261209/report.md) 中，正式集合、設定與關係相同，仍有六筆 Waler error／兩列來源 Review 差異，A0d 未通過。由角撐案 E 5.5 單一追蹤此生命週期差異，本案引用完整證據，不追加另一套 Waler 還原或診斷修法；四條失敗 LINE 無可靠候選及保存 owner，不能套用 Beam 的有效設定承接。

### D1：以來源用途建立兩組，沿用普通 settings 模型

`initial_source_values` 的明確 0／100 mm 政策保持。同一 0 mm 區包含第一層 Waler、Strut、Brace、CornerBrace；100 mm 區只含第二層 Waler。各角色引用自己的空材料 `MemberForm`，沿用 `ZoneForms`；Beam 獨立 0 mm，Column 無高程。

只初始化已具唯一來源及可靠本體／軸線的確定新構件，不以正式連接成功作必要條件；`selection_source` 不能單獨取代資格證據。不擴大角色辨識或 pending 分類。

同次晚揭露的新 subject 只補入本次配置的區／型式。私有 workflow 可暫存本次配置 IDs，僅供本次新增集合、不保存、不依名稱或同高程合併其他區。空組不建區；Y05 只有一般來源，故只建一個 0 mm 區。「兩區」是兩組政策，不要求建立空的 100 mm 區。

新初始化不再以 `initial_support_groups` 決定 membership；仍有 consumer 的 helper 保留，不重構 Domain adjacency。舊專用 failure injection 移至實際交接點，保留同等 rollback 斷言。

拒絕等待正式 topology 才分組，或先幾何分組再合併：均不符合已確認的簡單起始設定目的。

### D2：先交接普通設定，不用暫時缺值推動重算

在 `recognize` 的 private prepared 新來源路徑，可靠身分形成後、第一次設定相依的 `project_waler_lifecycle` 前，建立普通設定；後續 resolver 可取得原同值高程，再清除暫時值。

此步限定確定新來源及本次初始化，不讓其他 staged recognition／exclusion planning caller 修改 live settings。保留現有公開回傳 contract 及原子 publish guard。

後續初始化只是有界、單調補齊與一致性檢查。真正新增 subject 或工程輸入改變時仍重建必要關係／association／Review／confirmation；設定不變即停止。不能把相同 169 筆補回當新增，也不能為減少入口數整段刪除 rebuild。

對本體處置與 pair 評估的順序，使用現有一次有效 finalization／關係準備邊界，避免 D3 的未完成狀態驅動撤權。不得重複執行非冪等 finalizer，亦不得先硬套事後成功狀態；C2 須以真實流程測試證明接線。

拒絕所有缺值 fallback 0、永久 bootstrap authority 或「無人工 settings 即早退」；後者已造成 contact-review 及設定差異，不是安全修正。

### D3：可靠判側先成立，正式關係與權限後判斷

早期 side evidence 使用當前可靠 Strut／Brace 軸線與有限本體，指向原 assembly 的哪個 child／own face；不要求角撐全部形成正式關係，也不要求先有分區。不能因尚未定案的候選處置抹除這個已可靠的幾何事實。若當前幾何真的矛盾或來源改變，仍需重算／報錯，不承諾兩側出現構件一定合法。

「Strut／Brace 指向 W7」不等於「已證明 W8 無任何角撐」。早期側別不得產生正式 From／To、CornerBrace attachment、Candidate Point adoption、forbidden point、Project row 或 Solver input，也不是可保存／移轉的 grant。正式衍生線與權限仍遵循主規格完整原組及目前 relationship proof。

`double_waler_contact_refresh` 現有流程同時更新 Waler face 及 Strut／Brace 端點與 From／To，不能直接命名為 pure side-only 後整段提前。最小拆分沿用既有 lower geometry helpers，讓側別事實與正式採用各自有明確輸入／效果；人工修補及診斷旁路共用原工程語意，不複製算法。

角撐 winner／loser 的有效處置齊備後，正式關係及 pair qualification 使用完整當前證據。成功 loser 保留調查紀錄但不復活為 blocker；有效未解、root-only、未知 target、伙伴可能涉入者仍須納入。直接／伙伴 blocker 不互相冒充；只有已證明的原組線可保留，真正 blocker 仍阻止匯入／共同計算。

拒絕把側別當零關係 proof、忽略所有角撐待處理資料、或靠改顏色取消工程問題。D3 只分工，不放寬正式硬條件。

> **實作與範圍決定（2026-12-14）**：C2 將唯一一次 `finalize_result_body_dispositions` 移到第一次 `project_waler_lifecycle` 之前；pair 準備不改寫 finalizer 讀取的處置、角撐連接身分、本體證據／hard_valid 與 Waler／Strut 身分，`_recognize_staged` 以這組輸入前後相等作守門，不等即整筆拒絕發布。正常 Y05 因此不再進入 scoped 準備。使用者決定不新增缺高程時的判側放寬（維持 Domain「缺高程不授權關係」，既有判側行為不變），也不拆 `double_waler_contact_refresh`；初始化流程的判側由 D2 提早交接的高程支持，C1 只以測試確認。缺高程判側另案。

### D4：按用途保留完整必要證據，減少 operation 內整份 World 重簽

> **範圍決定（2026-12-14，使用者）**：D2／D3 實作後正常 Y05 初始化完整 prepare 3→0，本節的內部證據重用（原 C3／C4）移至後續 change。本案不替換任何 signature／require_current 檢查；下列表格與限制保留為後續 change 的設計輸入及本案「不得削弱」的邊界。

採其他既有辨識同樣的保護原則：實際內容及依賴目前性、明確 owner／scope、原子交易；不要求每個 helper 都建立全案指紋。參考現有 corner-brace source audit／template scope 的局部內容驗證，不把它們擴成全系統框架。

| 邊界／用途 | 必須保留的證據 | 減重方式與限制 |
|---|---|---|
| operation 入口與 publish | 完整 live workflow／來源、設定、revision、確認及必要 owner/cache baseline | 保留既有外層完整保護，不能以 Waler 子集代替 |
| 原 assembly／判側 | 真實 parent／usage、兩 child subjects、原 own axes／faces、完整相關來源幾何、政策／容差、實際 terminal／side 依賴 | 在同次 private operation 建立隔離且固定的 typed 內容證據，供內部 helper 共用 |
| 正式關係／授權 | configured pair、manual／auto exclusion、高程、完整 active relationship／admission／disposition、直接／伙伴 blocker 及 authority | 依實際讀取依賴驗證；root-only／未知 target／可能伙伴不能被 reference-only 或鄰近過濾漏掉 |
| 內部 scope 交接 | 來源內容、所屬 operation、完整依賴與上述固定證據 | 已證明不變才重用；不能僅以 token／ID／revision／物件 identity 代替內容 |
| prepared result 採用 | 完整 prepared 結果、settings／projection／permissions／relationships 及目前 live baseline | 保留完整 integrity／freshness；不得刪掉晚期變更偵測換速度 |

最小實作是現有 pair operation／scope 內的明確依賴資料與檢查結果，不新增共用 cache manager。由 A2 記錄每個既有 signature／require_current caller 的讀取欄位、寫入者、失效條件、所屬階段與驗證責任；C3／C4 只替換已證明重複的內部檢查。typed evidence 可用既有值型別及小型局部結構，保留確切 binary64／容器內容；不新增一個囊括整個 Review 的大型 assessment。

目前 dataclass 的 nested dict／list 可變，且 `_frozen` 讀全部欄位；不能宣稱 frozen 就深層不可變、shallow copy 已隔離或 `==` 可取代完整內容。輸入須真正隔離且遞迴固定；仍對外可變的內容在使用／提交邊界必須重新驗證。若 operation 內某階段更新必要依賴，該證據即失效，重新建立及評估，不能沿用原 digest。

`pair_settings_transaction` 的完整 workflow baseline、mutable live owner 與 prepared-result 檢查不因局部優化縮成 pair-only。現有公開 scope／require_current caller 若仍接受可變 World，必須維持其 stale 拒絕能力，不能僅因內部使用私有證據而一併弱化。

禁止跨 operation／保存 cache、只 hash Waler IDs、直接信任上次 digest、刪必要 provenance／Body evidence。無法證明完整性或隔離時保留原安全路徑，停止該項減重並回報；這不算效能目標已完成。

### D5：保留既有資料；還原構件後使用當前關係

既有精確 split／double child 身分、人工高程／分區、刻意清空、requires_review、Pause／Resume、來源排除及 changed-content recovery 保護保持。不得依 ID／handle 包含關係推測新來源或重套兩組政策。

W3 還原先核對當前 W3 自身來源／幾何能否成立，再依當時仍存在或已修改的角撐及相關構件重算；可連就連，不可連就保留真正問題。不要求歷史角撐集合、target 或端點相同，不復活舊 host／attachment／grant。

不新增鄰域引擎或全系統增量機制。若 focused test 發現獨立既存還原問題，先分類是否阻擋本案，不自動擴成還原重設計。

本案 D1／D3／D4 重用角撐案 D4／E 5.3／5.5 的入口及提交後一致性證據：按唯一 subject 與同一有效 resolver 核對普通設定、高程／bindings、World context、關係及 Review，不將 dormant／runtime records 字面差異當成工程差異。只對相同有效 inputs 要求 cache hit／miss、普通重建及相同狀態還原的答案一致；changed-content recovery 保留原確認邊界，Completed Open／Save 只驗不重辨識。初始化／pair 修改後須重跑受影響入口，不能以已有共用核心或舊測試通過推定安全；不預先抽通用 finalizer 或新增還原引擎。

### D6：完整結果正確，再驗收整體改善

實作前保存當時 source／code hashes、mapping、環境、完整 World／Review／Review-state／completion／confirmation、ordinary settings 及 contact reviews。比較只接受逐路徑明列的起始 membership／型式引用及直接投影；不得整塊略過 Review-state、contact reviews、provenance、問題或 private guard。設定相依 guard 的差異亦須證明來自允許輸入。

中間 staged side／authority 的流程差異須單獨核對 D3 語意，不能當最終正式線變差的豁免。最終正常 Y05 保留 76 formal／connections、264 Body／admission 及目前核准關係；若前測版本已合法改變，記錄依據，不強迫歷史數字。W7-only、伙伴涉入、未知 target、人工改配等反例，分別對照主規格，不以正常案例代替。

Y1A 與第二層 Waler focused case 驗證初始區政策；不得新增跨高程正式連接。完整比較涵蓋工程線、端點／交點、關係、診斷、blocking、確認、Project／Solver 影響，不只驗構件數。

效能前後在同機同環境串行，各做五次 fresh-process、無觀察器完整正常流程，從 DXF read 至 World／Review／completion，列全部樣本及中位；另跑歸因，列 lifecycle／prepare 次數、各 signature caller 次數、總成本及保留重算的真正原因。不得混用暖機微量測、不同版本歷史時間或 observed 秒數。

必須有可重現的整體改善且完整輸出通過，才能宣稱解決效能問題。若樣本波動不足以判定、總時間未改善或仍有主要未解簽章成本，明列效能未完成；不能以功能通過、少一次 prepare 或刪安全 gate 結案。不預設固定 signature 次數或承諾 82 秒。

### D6.1：與角撐生命週期案交接（2026-12-10 規劃對齊）

使用者本次只核准兩案 design／tasks 共四文件對齊；不改 Proposal／Specs、既有任務勾選或工程政策。各案 Apply 仍限自身 scope。角撐共同核心、穩定身分、人工意圖續接及受影響生命週期／診斷差異由 [角撐案 D6.1](../unify-corner-brace-recognition-across-review-lifecycle/design.md) 追蹤；本案維持初始兩組、普通設定交接、判側／正式權限時序與 operation-local 指紋減重，不重做角撐或通用還原。

1. 保留已完成 A0b／Beam A0c，先由角撐案完成其 D／E、來源覆蓋及 F 正式統一；其工程／還原驗收不等待本案 B–E 的效能工作。
2. 本案 A0d 引用同版本／素材 manifest 與 fresh／cached／disk 完整快照，核對 A0 原完整測試及 A0b，未解差異保持阻擋。私有 staged 結果不能取代角撐正式接線後的產品入口證據；引用證據不自動取得另一案的完成度。
3. 正確性前置通過後，A1 建立當時版本五次正常完整前測，再開始 B–E；後測使用對應修改版本及相同來源／環境，不能混用歷史樣本。初始化／pair 或其他必要輸入真的改變，即重跑 E1 與受影響 D 測試，不沿用變更前的通過判定。

`D8E／DA9`、`106A／1085` 的六筆訊息／兩列 Review 差異由角撐 E 5.5 單一追蹤，A0d 不另實作。彙整診斷是否形成另一個操作來源仍待確認；若須變更診斷粒度／來源排除語意，先確認並修訂必要 Proposal／Specs，不藉此次規劃對齊刪／補錯誤、保存失敗分組或恢復時補零。W3 當前還原可與角撐 E 5.5 共用一份 public fixture，但本案改變 pair 時序後仍須重驗。

**2026-12-10 決定**：六筆訊息／兩列 Review 差異確認為恢復一致性 bug，恢復後須重現 fresh 的相同診斷與 blocking；由角撐案 E 5.5 修正，本案 A0d 引用其同版本證據，不另修。

## Architecture Alignment

沿用既有 Architecture：DXF workflow 擁有 private staging／publish，initial-design helper 規劃普通設定，來源／geometry／pair helper 提供各自事實與證據。Domain settings／resolver 是型式、分區及有效高程唯一模型；Presentation 只投影，不新增工程算法。依賴仍是 Presentation → workflow／Application contracts → Domain，無新 layer、外部依賴或 Solver 入口。

原 side／relationship helper 仍是算法單一來源；operation-local evidence 只承載其輸入及適用性，不成為第二份保存狀態。診斷、人工修補及 summary 不能另建放寬的判定。

## 風險與取捨

- 初始區含不同方向支撐 → 使用者調整，Solver gate 保持，不新增預設警告。
- 提早初始化或調整處置順序污染 live／重跑 finalizer → private staging、一次有效處置、真實流程與 failure tests。
- 局部依賴漏未知候選或可變 alias → 完整依賴清單、root-only／伙伴及 nested mutation 反例；不能證明即保留安全路徑。
- 減少檢查卻沒改善總時間 → 完整正常五次量測；效能未完成不得冒充成功。

## 相容性與上線

無 schema migration，不保存 bootstrap、側別 grant、operation evidence 或初始化配置對應。更新既有 `INITIAL_DESIGN_POLICY` 執行期版本防舊 cache 冒充新流程；cache miss 只重建派生資料，不重分既有 22 區或人工設定。

回退時資料仍是普通 zones／forms／assignments；不更動 DXF、已保存資料或復活舊 grant。實作及驗收通過後才更新長期文件；目前 Apply 完成度以 tasks 及實際驗證紀錄為準。
