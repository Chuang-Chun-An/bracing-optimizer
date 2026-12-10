# Spec Delta

## 閱讀導航

- **P0 現在必讀**：R7 的成功單位與真實未解診斷；搭配[新分組規格](../dxf-corner-brace-body-group-selection/spec.md) G1–G4。
- **P1 實作前閱讀**：[設計](../../design.md) D1–D4；以下各 Requirement 為包含原有 scenarios 的完整修訂。
- **P2 需要時再讀**：主規格未修改的幾何／效能條文可先跳過；legacy 的原資格與阻擋不變。

## MODIFIED Requirements

### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

在具實際完整proof的canonical branch，同scope同physical body的不同raw proofs SHALL不產生額外duplicate component warning；真正不同的工程構件／source identities仍依既有規則診斷。該branch的Diagnostic SHALL依canonical工程subject與問題定owner、保留全部相關handles及coverage證據、採deterministic問題／physical subject順序。MUST NOT用fragment count、first source或事後依code刪警告維持舊數量。

Canonical branch真問題維持、等價proof重複合併、representation-only假警告消失、owner重定位只在有工程證明時成立；不得將這些canonical合併／重定owner政策套到legacy fallback。真正多body／terminal／ownership解 SHALL保持ambiguity／unresolved；表示only split或浮點路徑不能新增工程ambiguity。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 單位，Body 唯一性 SHALL 按完整度選擇結果判斷；其成功 winner 所屬的落選及前段停止解釋 SHALL 依 G4 保存為非阻擋 typed 調查紀錄。單位同分、無 winner、不同 active 單位的真實 terminal／ownership 衝突及人工／高程／authority blocker MUST 保持。缺少新分組證明者 SHALL 維持原路徑及原結果，MUST NOT 僅因缺證新增 blocker，亦不得解除原有 blocker。此變更不將落選判成等價表示或已證明端板，亦不改 admission verdict；不得按 code／root／handles 刪訊息。對舊人工target無唯一映射者 SHALL停止自動採用要求review。Y05新增契約expected MUST逐root／body／warning先核對，不得把277→276、454→455或60支相同當成自動核准。歷史 tolerant-equivalence 核准不因此重開；本 change 的已核准 G1–G5 政策 SHALL 以 Stage A 落盤的 prospective physical mapping／diagnostic ordering 作 production 接線前技術核對，Stage F 再比對實際結果，不另增相同政策的使用者核准步驟。

同一unresolved來源的非等價body interpretations MUST保留各自有限支持與競爭證據，不能僅因midline接近就當成多個已合併正式工程構件，產生DUPLICATED_COMPONENT或丟失body evidence。這不取消真正不同正式構件的既有duplicate診斷；不得事後按code清訊息。

對legacy fallback root，本R7 SHALL僅控制「unresolved candidate consolidation是否產生正式user-facing duplicate warning」。對相同輸入及既有狀態，原legacy geometry、原fragments、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership及relationship結果 MUST全部保持；MUST NOT用canonical physical identity重新合併legacy bodies、改寫其原候選處理、刪除BODY_UNRESOLVED、競爭hypotheses或ownership evidence，亦不得搬移任何warning的root／owner或以canonical subject重排剩餘工程diagnostics。

只有既有structured stage／body resolution／formal membership evidence足以證明某duplicate emission只是非正式unresolved candidate consolidation時，fallback producer才 SHALL不生成該正式duplicate warning，並可保留非正式structured/debug事件；其餘工程diagnostics全文、owner、handles與相對順序 SHALL保持。沒有足夠structured evidence時 SHALL保留原工程證據及原warning，停止該producer驗收並列出證據缺項；MUST NOT使用code／root／handles名單事後刪除、猜測分類，或藉canonical重建／合併fallback geometry補證明。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 實際proved的canonical branch在同physical support新增covered或reverse duplicates且沒有額外工程構件
- **THEN** 系統 MUST NOT僅因此新增DUPLICATED_COMPONENT，SHALL保留所有來源trace

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** 實際proved的canonical branch中，G1／G2 後仍有兩種非等價同分 Body、active Bodies 有真實 ownership 多解，或未取得安全單位證明且原流程本已 unresolved
- **THEN** 任意新增covered endpoint／重複線或改entity order MUST NOT選出唯一答案，SHALL保持unresolved
- **AND** 原流程可成立但未取得新分組證明者 SHALL 保留原結果，不因本 scenario 新增 blocker

#### Scenario: Y05預期差異須先核准
- **WHEN** 歷史 tolerant-equivalence 契約中的 178D／18AF／19D4 body 或 warning owner／數量差異尚未核准，或本次 B2 出現 G1–G5 政策外的新差異
- **THEN** 系統 SHALL 保留逐筆 physical 對應、工程原因與正式 expected 順序供 review；未核准的政策外差異 MUST NOT 進入 production，golden MUST NOT 因本 change 改寫
- **AND** 本次已核准 B2 政策內的預期差異 SHALL 在 Stage A 隔離 counterfactual 落盤並技術核對後才接 production，Stage F 再對照實際結果；不得把未落盤的規劃數字當證明，亦不重新要求使用者核准相同政策

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同source body仍unresolved且沒有正式CornerBrace，通用近軸線dedup只是合併其候選interpretations
- **THEN** 系統 MUST保留多解body evidence與原root unresolved owner，MUST NOT產生「正式工程構件已合併」warning或把該warning移至另一root；完整新D3下的總數未驗證前不得用441／290等條件式數量更新golden

#### Scenario: Fallback只改候選duplicate warning emission
- **WHEN** root為legacy fallback，且既有structured evidence完整證明某duplicate emission只是unresolved candidate consolidation而非正式工程duplicate
- **THEN** producer SHALL只不生成該正式duplicate warning，保留其非正式事件與全部原legacy geometry／fragments／RailTracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships／競爭證據／BODY_UNRESOLVED；MUST NOT改owner或以canonical physical identity合併legacy bodies

#### Scenario: Fallback分類缺乏structured證明
- **WHEN** fallback root無足夠structured evidence區分正式工程duplicate與非正式candidate consolidation
- **THEN** SHALL保留原工程證據、原warning及原owner，停止該producer驗收並列缺項；MUST NOT按code／root／handles刪warning、猜配分類或重建canonical body以改變fallback結果

#### Scenario: 成功單位保留落選停止事實
- **WHEN** G1／G2／G3 及最終關係均成功，且某停止 Body 可唯一歸入該單位
- **THEN** 系統 SHALL 保留其原 verdict、原因、owner／handles／來源及 winner 對應為調查紀錄，不生成另一支角撐的完成阻擋
- **AND** 同 root 未證明部分與其他角色的真實錯誤 SHALL 保持

