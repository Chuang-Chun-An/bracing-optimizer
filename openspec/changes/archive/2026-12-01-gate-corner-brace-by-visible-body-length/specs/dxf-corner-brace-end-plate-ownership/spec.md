# dxf-corner-brace-end-plate-ownership Spec Delta

## 閱讀導航

- **必讀**：「既有端板與工程資格保持相容」；它定義Ownership接收哪些Bodies，以及raw lines為何仍必須保留。
- **條件式閱讀**：修改輪廓、錨定或附屬分解時，仍須閱讀主規格前三個Requirements的完整polygon、junction、continuation與component契約。
- **可先跳過**：finite-junction memo與效能reuse Requirements；本change不擴張cache。

## MODIFIED Requirements

### Requirement: 既有端板與工程資格保持相容

完整外框只 SHALL授權已通過CornerBrace前段admission之Body的附屬假候選排除，不得成為所有角撐成立的必要條件。系統 MUST保持既有端板線擷取、完整finite polygon、雙rail同端直接junction、真正板外continuation、全部Body支持、競爭反證及唯一無循環component分解；不得將完整端板輪廓覆寫為舊端板線證據，或把輪廓內其他線一律升格為端板線。

Ownership輸入的Body集合 MUST只包含已通過`250 mm < separation <=600 mm`、唯一finite Waler／Strut relationship、expected slenderness`>=3`、各端connection extension`<=600 mm`及visible-length admission的Bodies。前段停止Body MUST不作為host、subsidiary Body或competitor；然而同root全部原始finite source lines仍 MUST保留於source graph，並可依既有規則支持admitted Body的contour、terminal或counter-evidence。Ownership MUST NOT自行重算或放寬admission，也不得用端板、outline、component結果使失敗Body重新合格。

端板歸屬 SHALL不改原始DXF、Project rows、保存schema、人工reference-template authority或來源排除／還原邊界；重新辨識 SHALL由current active source geometry重建admission與ownership，不能重播過期的Body eligibility或歸屬證據。

#### Scenario: 沒有端板但其他條件合格
- **WHEN** admitted Body沒有任何可辨端板外框或端板線，但其他工程條件合格
- **THEN** 系統 SHALL依既有流程允許成立，不因缺少外框而拒絕

#### Scenario: 失敗Body不參與Ownership但raw line保留
- **WHEN** provisional Body B前段失敗，而B的raw line可作admitted Body A的合法outline evidence
- **THEN** Ownership SHALL保留該raw line評估A
- **AND** MUST NOT將B納入host、subsidiary或competitor集合

#### Scenario: 端板不得救回visible-length不足Body
- **WHEN** Body左右visible union皆未嚴格超過threshold，但具有完整端板或outline
- **THEN** Ownership MUST不接收該Body，也不得以端板補償visible-length不足

#### Scenario: 既有端板線不再解釋gap eligibility
- **WHEN** admitted Body具有既有端板線或中間gap附近的finite line
- **THEN** 該線 MAY依既有Terminal／Contour用途保留
- **AND** MUST NOT恢復逐gap occluder gate、complete／occluded分類或把gap長度算入visible union

#### Scenario: 原始來源及暫停續作
- **WHEN** Review暫停／續作或排除／還原相關來源後重新辨識
- **THEN** 系統 SHALL保留既有人工／高程／來源契約，從current geometry先重建admission再重建Ownership
- **AND** MUST NOT依失效的outline、host或舊admission略過目前候選

#### Scenario: 誤繪或未知用途來源
- **WHEN** 來源名稱或使用者描述暗示誤繪，但沒有正式前段或Ownership證據授權排除
- **THEN** 系統 MUST NOT依名稱自動忽略它，SHALL沿既有來源處理與unresolved語意
#### Scenario: 既有端板線仍可解釋缺口
- **WHEN** 既有端板線擷取及遮蔽條件成立，但整個端板輪廓不完整
- **THEN** 系統 SHALL 保留原端板線證據與既有缺口判定結果
- **AND** 僅不授權本案附屬排除

