# Tasks

## 實作前閱讀

- **Group 1**：讀 [proposal.md](proposal.md)「不變事項／Out of Scope」、[design.md](design.md) D4、D6，以及spec「Scope不相容」「同source的不同子構件」。先確認consumer與persistence邊界，不能先改production route。
- **Group 2**：讀design D1及spec「同位置重疊有限線共同作證」「反向與不同端點」「只在無限延長線上重合」。
- **Group 3**：讀design D2及spec「雙圍令只採最近位置」「不同位置並列最近」「關係零組／多組」。
- **Group 4**：讀design D3及spec「原接觸位置由另一條重疊線繼續證明」「原接觸位置失效不得改配」。
- **Group 5**：讀design D4–D6及spec的diagnostics、scope與manual／persistence不變事項。
- **Group 6–7**：讀design D7、D8、proposal驗收範圍及spec「Current facts完整後才發布Ownership結果」與其餘scenarios；H350、RailTrack與Body selection保持Out of Scope。

## 1. 建立consumer ledger與安全基線

- [x] 1.1 逐一記錄`_CornerBraceFiniteMember`、`_CornerBraceFiniteRelationship`、`CornerBraceBodyRelationshipAssessment.waler_source_handles／waler_subject`在`corner_brace_activation.py`、`recognition.py`、`corner_brace_repair.py`、`corner_brace_diagnostics.py`、`waler_split.py`及`waler_split_relations.py`的讀寫語意，確認哪些需要exact Waler target、哪些只需contact position；將結果寫入change內的implementation evidence，驗證沒有遺漏`rg`搜尋到的production consumer。
- [x] 1.2 核對`DXFImportResult.to_dict()`、Review Save／Resume及Project persistence是否保存relationship assessments；以focused serializer／workflow測試證明新增runtime contact evidence不進Project／Review持久資料。若任何正式consumer只能接受永久單一Waler ID且無法安全區分位置群，停止Apply並回報，不新增schema或任選contributor。
- [x] 1.3 固定目前focused baseline：執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_visible_body_admission tests.test_corner_brace_canonical_diagnostics tests.test_dxf_waler_split_corner_relations tests.test_corner_brace_review_compatibility -v`，保存通過結果及Y05 H300目前formal／unresolved基線；不得修改DXF、golden或saved corpus。

## 2. 實作有限接觸位置群

- [x] 2.1 在`dxf_import/corner_brace_recognition.py`加入private immutable Waler contact contributor／position evidence，並讓`_CornerBraceFiniteMember`接收normalized handles、optional durable subject及既有active scope discriminator；驗證Strut既有identity與Body geometry欄位完全不變。
- [x] 2.2 實作只使用既有finite intersection／direction／scope容差的deterministic grouping，採complete-span或all-members判定避免tolerance chain merge；在`tests/test_corner_brace_visible_body_admission.py`覆蓋單線、反向、`[0,5000]`／`[2000,7000]` partial overlap、同點不同方向、有限範圍未覆蓋、不同／缺失scope、A≈B≈C chain及輸入permutation。
- [x] 2.3 驗證group保存全部subjects、source handles、原finite lines及固定ordering，同位置contributors只形成一個position；執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_visible_body_admission -v`並確認沒有以root／handles建立全域Waler合併。

## 3. 實作唯一最近Waler位置選擇

- [x] 3.1 在pure relationship probe依Waler／Strut stations判定Waler側selected-support有限端部，計算實際軸向距離，先完成同位置分組再保留唯一最近position；不得使用slot、member ID、expected span、visible length、Ownership或輸入順序排名。
- [x] 3.2 加入雙圍令近／遠、Body及line反向、不同旋轉方向、same-source different-subject、different-source same-position與不同Strut identities測試；驗證近側唯一時只留一組、同位置contributors不增量、不同Struts仍維持多解。
- [x] 3.3 加入小於、等於及大於既有tie tolerance，以及每端`600.0 mm`外延邊界測試；等距不同positions必須保留多解，`>600.0 mm`仍失敗，執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_visible_body_admission -v`。

## 4. 統一Admission與Formalization resolver

- [x] 4.1 在`dxf_import/corner_brace_activation.py`把current active Waler的finite line、`split_subject`／durable identity及既有scope context傳入pure probe，不在coordinator複製grouping或nearest規則；focused測試驗證近／遠double-Waler children共享handles仍保持兩個positions。
- [x] 4.2 擴充operation-local admission relationship保存selected contact position、全部contributors、Strut identity及原量測，並在`dxf_import/recognition.py`移除以`waler_source_handles`回查唯一Waler的Formalization路徑，改用同一pure resolver驗證saved position。
- [x] 4.3 新增Admission→Formalization tests：原contributor不變、同位置A→B替換可通過；位置消失、scope／elevation／authority改變、新並列位置、另一位置變近及Strut不唯一都產生`current_active_relationship_changed`且不得改配。
- [x] 4.4 比較每個focused案例的Body signature、selected rails、centerline、width、visible intervals／lengths、Terminal input、Ownership input與winner；除relationship position外必須逐欄不變，執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_visible_body_admission tests.test_dxf_corner_brace_end_plate_ownership -v`。

## 5. 完成runtime projection、diagnostics與旁路安全

- [x] 5.1 依Group 1 ledger建立最小runtime typed contact projection：single-contributor時才填exact singular Waler target；multi-contributor時保存完整position evidence且不得填假target或合成不存在的source identity，並以tests證明runtime projection不進Project／Review persistence。
- [x] 5.2 更新CornerBrace structured diagnostics只格式化position evidence：同位置contributors顯示為一組、真正不同positions／Struts完整列出、owner／handles／ordering deterministic；執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_canonical_diagnostics tests.test_corner_brace_diagnostic_producer -v`。
- [x] 5.3 驗證`corner_brace_repair.py`、manual replay、source exclusion／restore不把automatic位置群當exact manual target；multi-contributor位置若consumer需要單一target必須保守要求review，執行`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_template_replay tests.test_corner_brace_replay_trace tests.test_corner_brace_review_compatibility -v`。
- [x] 5.4 驗證`waler_split.py`／`waler_split_relations.py`對single contributor維持既有逐筆轉接；multi-contributor且無single target時保守阻擋mutation，不以第一筆轉接，執行`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_split_corner_relations tests.test_dxf_waler_split -v`。

## 6. Y05與範圍回歸

- [x] 6.1 以目前Y05第三層source及fresh recognition重跑60支H300，逐筆驗證既有admitted Body、rails、centerline、width、visible lengths、Terminal、Ownership及Strut identity不變，Waler接觸位置為唯一近側且60支都形成formal relationship；保存root／CornerBrace／Waler position／contributors／diagnostics ledger，不修改fixture或golden。
- [x] 6.2 在`corner_brace_activation.py`與`recognition.py`固定late-phase失敗基線，證明early all-body Ownership讓stopped Bodies參與競爭，並以既有三個workflow／ownership測試驗證問題；不得以root handle、H300或測試專用分支修正。
- [x] 6.3 讓deferred root在current Waler／Strut facts完整後依序執行admission、admitted-only Terminal／Ownership、candidate projection與Formalization；保留全部raw geometry、stopped evidence、subject／elevation及provenance，focused tests須證明stopped Body不進Ownership。
- [x] 6.4 新增／補強source exclusion／restore、member elevation、debug projection及disk pause／resume回歸，逐欄驗證late activation不遺失原subject、diagnostic owner、handles或ordering，並確認人工target與persistence contract不變。
- [x] 6.5 對同檔其餘CornerBrace roots比較supports、tracks、pairs、raw／structured Bodies、Terminal、Ownership、formal／unresolved及diagnostics全文／owner／handles／ordering；只接受spec明定的contact-position與admitted-only Ownership差異，H350 RailTrack／Body-selection已知問題不得被本change宣稱修復或用handle特例繞過。
- [x] 6.6 執行CornerBrace與double-Waler相關回歸：`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_visible_body_admission tests.test_corner_brace_canonical_diagnostics tests.test_corner_brace_review_compatibility tests.test_dxf_corner_brace_occluded_recognition tests.test_dxf_corner_brace_end_plate_ownership tests.test_dxf_waler_split_corner_relations tests.test_double_waler_recognition -v`；所有非預期差異須先定位，不能降低assertion。
- [x] 6.7 重新量測contact grouping／nearest selection、late admitted-only Ownership與完整recognition wall time及各階段body counts，證明每root只計算一次正式Ownership且未新增全圖overlap scan、persistent cache或cross-operation state；只回報本change實測成本，不外推全檔固定加速。

## 7. 長期文件與最終驗證

- [x] 7.1 在所有implementation與regression通過後更新`docs/ARCHITECTURE.md`的CornerBrace兩階段流程，記錄finite contact-position grouping、唯一最近Waler位置及same-position revalidation；確認`docs/DOMAIN.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md`無本change新增truth而不修改。
- [x] 7.2 執行`openspec validate preserve-corner-brace-waler-contact-position --type change --strict`，逐項對照proposal In／Out of Scope、design D1–D8與spec全部scenarios，確認tasks evidence齊全且沒有Project／Review schema、manual authority、H350或Solver變更。
- [x] 7.3 使用`$openspec-verify-change`完成implementation verification，確認所有tasks、focused tests、Y05 ledger、diagnostics／provenance與Architecture更新一致；任何未解consumer、非預期formal／unresolved差異或持久化影響都必須保持change未完成，不得直接archive。
