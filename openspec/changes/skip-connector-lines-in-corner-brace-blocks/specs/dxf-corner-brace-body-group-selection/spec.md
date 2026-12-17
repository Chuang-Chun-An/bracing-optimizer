## 閱讀導航

- **必讀**：MODIFIED「G4 落選事實保留但成功單位不再衍生假阻擋」的第二段新增句與新增的三個 scenario（「已辨識角撐圖塊內的連接材線」「圖塊內角撐失敗時照舊阻擋」「非圖塊散線照舊阻擋」）。
- **條件式閱讀**：其餘 G4 文字與 scenario 與主規格相同，只在比對差異時讀。
- **可先跳過**：G1、G2、G3、G5 均不變。
- **分類**：本規則屬 typed diagnostics／Review Implementation Detail 與 DXF recognition policy；不是 Engineering Hard Constraint，也不影響 Solver。

## MODIFIED Requirements

### Requirement: G4 落選事實保留但成功單位不再衍生假阻擋

本規則屬 typed diagnostics／Review Implementation Detail。完整辨識 SHALL 保存每個Body的geometry、admission真值／stop、分組／獨立性、分數、winner／落選理由及raw來源。只有候選唯一歸屬已證明且最終成功單位，其替代解釋的落選／停止事實才可投影成非阻擋調查紀錄，不能事後按code／root／handles刪訊息。

T8集合 SHALL 按組保存當次本體、來源重綁、cuts、當地admission／relationship及明確重型分析未執行狀態，不捏造舊未列舉候選或Ownership。可靠本體但零／多關係或其他當地gate失敗者保留blocking unresolved，不稱落選、不因另一組成功清除。未證明獨立本體、未知未歸屬來源、真跨組terminal／Ownership、人工／高程／authority問題維持阻擋；證明不足本身不新增原流程不存在的工程錯誤。

上述「未知未歸屬來源維持阻擋」有一個狹義例外（使用者 2026-12-17 決定）：同一頂層 INSERT root 內，未通過准入的可能本體在下列條件**全部**成立時，SHALL 處置為「已辨識角撐圖塊內的非角撐線」，不阻擋完成，也 MUST NOT 產生 `CORNER_BRACE_ADMISSION_STOPPED`：
- 該可能本體的 rejection reasons 正好只有 `zero_finite_relationships`；
- 同一 root 至少有一支正式角撐，且該 root 每個 admitted 本體都已成為正式角撐、具 hard-valid relationship 並有唯一正式連接；
- 該 root 沒有其他仍阻擋的 disposition、Ownership 阻擋或未解角撐訊息；
- 該可能本體使用的 raw 來源線，與該 root 所有 admitted 本體使用的 raw 來源線完全不重疊。

符合例外的 root SHALL 產生一則 warning（不阻擋）提醒，說明圖塊內有幾條不重複 raw 來源線未辨識為角撐並已略過；每個 root 至多一則。可能本體的 geometry、admission、stop 理由、raw 來源與 trace MUST 照舊保存。不符合任一條件時 SHALL 維持原阻擋與原訊息。此例外 MUST 在訊息產生前由 typed disposition 決定，MUST NOT 事後按 code／root／handles／文字刪訊息。

其他角色的diagnostics全文／severity／owner／handles／相對ordering保持；角撐所有正式入口依同一structured事實及visible R7投影，不保留legacy專屬幾何／處置，舊差異依core R9逐項驗收，不能建立第二個winner。

模板證明不足的正常miss SHALL 保持目前完整路徑的geometry／admission／排名／Ownership／disposition與diagnostics；私有資格miss記錄不構成新增user-facing warning，也不作一般分組缺口的修補入口。

#### Scenario: 成功單位的停止假設
- **WHEN** 某 Body 在前段停止，但可唯一歸屬同一已證明單位，且另一 admitted winner 最終通過所有 gate
- **THEN** 系統 SHALL 保留停止原因及 provenance，僅不將該落選解釋當成另一支獨立未解構件

#### Scenario: 單位最終失敗
- **WHEN** 單位 winner 後續 Ownership 或目前關係重驗失敗
- **THEN** 系統 MUST 保留該未解及完整調查證據，不因暫時排名第一而清除完成阻擋

#### Scenario: 同代碼但不同工程問題
- **WHEN** 同一次 operation 有成功單位的落選停止紀錄，另有未證明單位的同類停止錯誤
- **THEN** 系統 SHALL 僅對成功單位使用非阻擋處置，保留後者的原 owner、handles 及阻擋

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例符合 dxf-corner-brace-block-body-template T8，或其模板資格／來源對應不符，或已適用本體遇到當地連接失敗
- **THEN** 系統 SHALL 分別省略端部重辨識、於資格不適用時完整辨識一次，或保留本體與當地 unresolved；原來源／權限／有限覆蓋與真正 blocker MUST 保持

#### Scenario: 已辨識角撐圖塊內的連接材線
- **WHEN** y29第一層 `JIB40-2` 圖塊的兩支角撐都成為正式角撐並唯一連接，中央 4 條 600 mm 水平線配出的 4 個可能本體都只因 `zero_finite_relationships` 停止，且不與兩支角撐共用 raw 來源線
- **THEN** 系統 MUST NOT 對這 4 個可能本體產生 `CORNER_BRACE_ADMISSION_STOPPED`，也 MUST NOT 因它們阻擋完成
- **AND** 系統 SHALL 為該圖塊產生一則 warning 提醒，說明 4 條線未辨識為角撐並已略過
- **AND** 兩支角撐的位置、長度、連接，以及 4 個可能本體的 admission 理由與 trace MUST 與修正前相同

#### Scenario: 圖塊內角撐失敗時照舊阻擋
- **WHEN** 同一圖塊的某個 admitted 本體未成為正式角撐、relationship 非 hard-valid、沒有唯一正式連接，或該 root 另有阻擋中的 disposition
- **THEN** 該 root 所有停止的可能本體 SHALL 維持原阻擋與原 `CORNER_BRACE_ADMISSION_STOPPED`，不產生略過提醒

#### Scenario: 停止原因不只是找不到關係
- **WHEN** 圖塊內的可能本體停止原因為 `multiple_finite_relationships`、長細比、延伸或可見長度不足
- **THEN** 系統 SHALL 維持原阻擋與原訊息

#### Scenario: 與角撐共用來源線
- **WHEN** 停止的可能本體使用的任一 raw 來源線也被同 root 的 admitted 本體使用
- **THEN** 系統 SHALL 維持原阻擋與原訊息

#### Scenario: 非圖塊散線照舊阻擋
- **WHEN** 角撐圖層上的散線（不屬頂層 INSERT）配出的可能本體因 `zero_finite_relationships` 停止
- **THEN** 系統 SHALL 維持原阻擋與原訊息，即使附近有其他正式角撐
