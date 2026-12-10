# 本體模板與來源證據重用任務

## 閱讀導航

- **P0 現在必讀**：[proposal 快速摘要／不變事項](proposal.md)、本頁實作前閱讀與各 Stage gate、[模板 T3／T5／T7](specs/dxf-corner-brace-block-body-template/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：依下表只讀當前 Stage 的設計與 spec；每 task 的規則引用即驗收對應。
- **P2 需要時再讀／可先跳過**：歷史效能模型與未受影響的 Solver／完整 Ownership 演算法；本案沒有重構任務。

## 實作前閱讀

| Stage | 開始前閱讀 | 開始條件 |
|---|---|---|
| A／1.x | proposal 全頁；design D1／D3／D4／D6；T1–T7 | 僅保存當前原始 reference 與隔離證據，不接正式流程 |
| B／2.x | proposal 來源一次檢核；design D3；T3、scope R1、core R1／R5 delta | A 的來源／audit 證據可重現 |
| C／3.x | proposal 模板流程；design D2／D4；T1／T2／T4、core R4、visible R3 delta | A 通過；B 契約已確立，模板 helper 先保持未接線 |
| D／4.x | proposal fallback；design D1／D5；T2–T6、body G1–G4 delta | B／C focused tests 與 A 的誤差／來源 gate 通過 |
| E／5.x | proposal 驗收；design D5／D6；T5–T7、body G5、visible R7／R9 delta | D staged 接線通過 |
| F／6.x | proposal 效能限制；design D6／Migration；T6／T7 | E 無新增正確性回歸；否則不宣稱效能完成 |

規則：所有 checkbox 初始未完成；本頁不是 implementation verified。Stage A 若無法重現來源映射、獨立 audit 或隔離差異，停止接線並指出具體契約矛盾；不能自行放寬 gate 或改 reference。Stages B 與 C 的功能收益最後分開量測，不互相重複歸因。

## 1. Stage A：固定基線與前置契約證據

- [x] 1.1 在 change evidence／tmp 保存目前 revision、dirty-workspace 檔案 hashes、DXF／assets／Python／OS／Tk、完整 World／Review／projection 及 root ledger；核對 Y05 76 formal／602 Body 基線與其他核准樣本實際結果，原 DXF／golden／saved corpus／核准 reference 不改。（D6；T6/T7；證據：`tmp/block_body_templates/before/capture-summary.json`、`source-snapshot.zip`、各樣本 root ledger）
- [x] 1.2 保存可重跑的八個定義／第一個合格實例選擇與後續68個 targets隔離 ledger：實際 leaf／有限區間→root supports／pieces 的唯一對應、局部模板、當地 visible/admission／Terminal／Ownership／關係及0.5／12mm前後差異；保存未命中原因，不拿 console probe 當正式證據。驗明可重綁與失敗處置才通過 gate。（D1/D4/D6；T1/T2/T4/T5/T7）
- [x] 1.3 針對 `corner_brace_tolerant_support.py`／`recognition.py` 列出獨立 structural audit 與各 consumer live／Body 檢查矩陣，保存 forged bits／atoms／aliases／rank／style／scope／cut 等負例及大平移吞掉1 ULP正gap的反例；驗明一次 audit 不靠重跑 producer、foreign／closed owner 不可授權。（D3；T3）
- [x] 1.4 保存 Stage A 完整性與 delta mapping：核准幾何、實際候選 ledger 例外、未受影響／fallback 精確不變、private guard 變化及真正 blocker 對照；確認現有完整 B1/B2 oracle 保留、未修改資料且所有前置結果可重現，才允許後續 production 接線。（D6；T6/T7、各 delta）

## 2. Stage B：每 root 來源一次建立與檢核

- [x] 2.1 在現有 CornerBrace operation 內建立 root-local immutable evidence holder，綁定 actual bundle／raw／context／依賴與 owner，close／abort 清空；以同root／foreign root、相同ID不同物件、mutable／unknown、reference lifetime測試證明不跨root或operation授權。（D3；T3、scope R1／core R1 delta）
- [x] 2.2 實作獨立完整 structural audit，覆核 raw membership、exact finite union／任意正gap、direct representative／deterministic rank、全部 atoms／relations／style／bits／lineage；與原 full validator 對照及逐欄 tamper 負例通過，不能簡化成 producer自報或固定true。（D3；T3）
- [x] 2.3 接回 tolerant bundle 與 root provenance consumers，重用已通過的同一份 root 結構事實，保留每次 live owner／fingerprint／scope／authority／elevation／activity／依賴與逐Body selected IDs／finite coverage／cuts檢查；以多consumer計數及錯誤owner／stale context／偽造cut測試證明後續無完整producer重建且無權限漏驗。（D3；T3、core R5 delta）
- [x] 2.4 完成失效、依賴 monkeypatch／漂移、producer或audit exception、Abort／第二operation與legacy入口測試；驗明 corruption 沿原 staged failure 保護live state，預期unsupported仍原路徑，不用成功fallback掩蓋錯誤。（D3/D5；T3/T5）
- [x] 2.5 跑 tolerant、canonical core、visible support、operation provenance、review compatibility與diagnostic focused tests；以 root ledger 分列producer／audit／consumer counts及輸出逐欄比較，證明只啟用 evidence reuse 時目前76formal／602Bodies／World／Review語意不變。（D3/D6；T3/T7）

## 3. Stage C：未接線的局部本體模板與來源綁定

- [x] 3.1 在 DXF 私有 helper／operation 加入圖塊內容 snapshot與資格判斷，涵蓋actual definition／leaf／resolved style／visibility／base point／政策依賴與受支援剛體變換；同名異內容、變更內容、未知樣式、clipping／nested／array／scale／reflection／多unit與protected負例通過，全部保留原流程。（D2；T1）
- [x] 3.2 由原完整流程唯一選中且通過當地資格的本體建立局部模板；測試原型失敗不發布、下一個合格者建立、原WCS bits未被inverse改寫、原遍歷順序與generation來源可追溯，並保存prototype-order差異。（D1/D2；T2/T7）
- [x] 3.3 實作局部本體到目前實例的變換與實際來源重綁；用相同定義但28–32個supports、反向側別、不同finite pieces／positive gap測例，驗明原始handles／bits／lineage完整、Body IDs屬目前root，不借用first-root proof／GEOMETRY IDs、不作nearest或ordinal猜配。（D4；T4、core R4/R5 delta）
- [x] 3.4 讓模板量測view與actual selected source witnesses分開，使用目前finite pieces及當地span重新算visible union／admission／接點／D／extension；對不同Waler／Strut、0／1／many關係及visible／600mm／width／slenderness邊界測試通過，證明不複製第一支的准入或人工target。（D4；T4/T5）
- [x] 3.5 在未正式接線狀態重跑 Stage A 全部targets與負例，輸出含每側區間、角度、axis橫移、width、body範圍、formal contacts／D的逐筆ledger；驗明來源完整及 `<=0.5 mm`／`<=12.0 mm` 界限與上下1 ULP測例，不把微小量測差當support容差。（D4/D6；T4/T7）

## 4. Stage D：Deferred 接線與單次 fallback

- [x] 4.1 調整 `corner_brace_activation.py` 的pending／deferred順序，Waler／Strut可用後按原root序位處理同定義實例；原型完整列舉，後續真正模板命中不提前建立整套core／ranking。以call counts及完整路徑oracle測試證明未把省略工作移到命中前偷偷執行。（D1；T1/T2/T4）
- [x] 4.2 接入原型完整來源Ownership及pure finite relationship revalidation後的發布點、當地模板Body註冊與逐Body provenance；測試singleton ambiguous contours沿原資格、真實反證阻擋、第一支late failure的generation及依賴結果撤銷，無提前World提交。（D1/D4/D5；T2/T4/T5）
- [x] 4.3 接入root-local預期template miss／admission／Ownership／formal gate失敗的單次完整fallback與staged清理；測試不輪試下一名、不重建同份有效supports、不重複發表診斷，完整流程失敗保留原unresolved，correctness exception仍abort。（D5；T3/T5、body G3 delta）
- [x] 4.4 對每實例在自身完整source graph執行Terminal／contour／Ownership與最終關係／高程／人工重驗；以共用端板、未選線反證、current member改變與ownership失敗測例，證明未重用first graph／winner／關係且source index仍可產生正確診斷owner／handles。（D4/D5；T4/T5）
- [x] 4.5 接入當次模板ledger／diagnostics／Review consumers與原serializer，更新私有cached-result政策guard；測試成功模板只記實際計算證據，完整fallback有完整ledger，未計算Body不假稱落選，舊cache隔離重建且schema／manual／source資料不變。（D5/D6；T6、visible R7/R9、body G4/G5 delta）

## 5. Stage E：工程、GUI 與相容性回歸

- [x] 5.1 依Stage A身分映射核對實作Y05全部76formal及Waler／Strut、幾何誤差、visible／Terminal／Ownership／真正blockers、原始bits與排序；交付所有root的模板建立／命中／fallback／candidate delta ledger，超界或工程結果遺失即阻止驗收，不預填8／68命中或保留602筆。（D6；T5–T7）
- [x] 5.2 驗證目前核准Y29／Y1A／Y05第一層與全部legacy／散線／composite／多unit／未支援變換；未受影響及fallback逐欄符合原baseline，若其他樣本命中模板也逐筆符合T7差異界限、相同formal數與關係，不因Y05通過而豁免。（D6；T1/T7）
- [x] 5.3 跑manual／protected／pending／excluded／elevation／confirmation／repair／selection／cached與disk Resume／Recovery／atomicity測試，保留saved corpus及原核准reference；驗明foreign target、無唯一mapping、同名不同內容、changed fingerprint與關閉operation全部fail closed，未新增schema／persistent alias。（D5；T3/T6）
- [x] 5.4 在可建立銷毀Tk root的正式GUI環境跑完整 `.venv\Scripts\python.exe -m unittest discover -s tests -v`，保存環境與總數／passed／failed／errors／skipped及完整log；任何失敗逐項提供舊路徑可重現證據分類，不skip／mock GUI或修改資料以過關，新增regression阻止完成。（D6；T7）
- [x] 5.5 跑最接近變更的canonical／visible／admission／tolerant／body-group／ranking／selection-activation／disposition／review compatibility／occluded／end-plate／diagnostics及module boundary tests；保留完整25mm exhaustive oracle與exact／上下1 ULP、100mm seed、positive gap／signed zero／reverse／permutation等原測試，新增模板fallback邊界通過。（D3–D6；T1–T7）

## 6. Stage F：完整效能、文件與 Implementation Verification

- [x] 6.1 按D6保存同環境／code／assets的真實Before及After，兩模式各warm-up、至少五組fresh-process交錯完整read-to-Review量測；正常wall與分段observer分開，列inclusive／self／calls／root／模板與fallback／producer及audit次數、當次來源重綁與live guard成本，禁止免費oracle或額外廢計算充當有效對照。（D6；T7）
- [x] 6.2 對同root evidence reuse與template額外收益分開歸因，核對每次全部formal／relationships／Body與admission實際ledger／diagnostics／World／Review符合T6/T7的允許差異；若完整wall改善不穩定保持inconclusive及效能gate未完成，不相加47／30／15秒或宣稱固定70秒。（D6；T6/T7）
- [x] 6.3 實作與驗收確定後更新 `docs/ARCHITECTURE.md`／`docs/DOMAIN.md`／`docs/WORKFLOW.md`，如實描述純幾何跨實例例外、root證據生命週期、模板量測與candidate契約／fallback，保留效能限制；驗明未修改Solver、DXF、golden、saved corpus、reference或無關模組。（Architecture Alignment；T1–T7）
- [x] 6.4 執行本change的OpenSpec strict validation，逐項對照proposal scope、全部delta Requirement／Scenario與任務證據；核對main specs尚未sync、資料hash不變、沒有模板／owner進serializer與未列出的產品政策改動，保存完整性紀錄。（T6/T7；證據：`tmp/block_body_templates/openspec-strict-validation.txt`、`final-integrity.json`、`requirement-scenario-mapping.json`。）
- [x] 6.5 完成正式Implementation Verification Report，列Requirement／Scenario／task mapping、每stage結果、幾何／候選／來源／人工／GUI／性能結論及剩餘限制；只有所有gate有證據才標完成。若需調規則或仍有新增regression，列具體阻擋；本任務不自動sync／archive，等使用者指示。（Migration Plan；T1–T7；證據：[正式驗證報告](evidence/implementation-verification.md)，保留完整 suite 非全綠及既存 failures／環境問題，不改寫歷史效能限制。）
