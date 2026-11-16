# 以完整端板外框排除角撐附屬假候選

## 閱讀導航

| 優先序 | 文件／段落 | 要回答的問題／閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文「快速摘要」至「不變事項」 | 改什麼、哪些端板可以自動判定？ |
| P0 現在必讀 2 | 本文「範圍與驗收邊界」 | 是否承諾全部角撐成功、是否修改圍令？ |
| P0 現在必讀 3 | 本文「名詞與已確認事實」 | 端板線證據、端板外框與 B／C 是什麼？ |
| P1 實作前閱讀 | [設計](design.md) D1～D5；[端板歸屬規格](specs/dxf-corner-brace-end-plate-ownership/spec.md) 全文；[本體列舉 delta](specs/dxf-corner-brace-occluded-rail-recognition/spec.md) | 完整外框、唯一歸屬、候選處理及失敗語意。 |
| P2 需要時再讀 | 本文「本輪規劃審查結果」；主規格 `dxf-corner-brace-occluded-rail-recognition` 的遮蔽及關聯章節、`dxf-corner-brace-centerline-extension`；[任務](tasks.md) | 查 apply 就緒依據、既有門檻、端點 authority 與分步驗證。 |

本次可以先跳過：Solver、圍令散線／接觸面修正、結果歷史、材料統計及 UI 規格。它們不因本案改變。

## 快速摘要

- 問題：一個角撐來源的端板細線可能被配成額外角撐本體；即使主要本體成立，這些假候選仍產生未解錯誤。
- 決定：只對原始有限線段支持、錨定於特定本體單一端部的完整封閉外框，建立唯一端板歸屬；任意閉合區域不先算端板。
- 流程：列舉全部本體假設，證明端板歸屬，排除有證據的附屬假候選，再沿既有流程選擇本體及檢查工程連接。
- 保守邊界：不使用形狀範本或殘線推定，不補缺邊；證據不足就不排除，不承諾五份 DXF 的所有來源都成功。
- 既有端板線辨認、沒有端板的合法角撐、遮蔽辨識、工程門檻與來源保存繼續有效。

## 現況與目標

| 現況 | 目標 |
| --- | --- |
| A 主要本體與 B／C 端板細線可同時成為本體候選 | 已證明為 A 端板附屬幾何的 B／C 不再形成獨立角撐及其衍生未解錯誤 |
| `terminal_plate_evidence` 只保存局部端板線並協助端部缺口檢查 | 保留原用途，另以完整外框證明端板歸屬，不改寫舊欄位的意思 |
| 單純不共用 fragments 的候選可一起保留 | 在集合選擇前辨明附屬端板；真正多本體仍可保留 |
| 同圖層還可能有誤繪或其他用途線 | 不按圖層、圖塊名稱或單純連不上構件而自動略過 |

## 主要流程

1. 沿用來源展開及全部 RailTrack／本體假設列舉。
2. 在每個既有 exact source 內，以原始有限線段建立來源圖；閉合只容許 `<= 1e-6 mm` 數值誤差，不補邊。
3. 對全部本體假設及各端部，檢查「本體 A、端部 T、外框 P」：P 必須完整、非退化、不自交，且在同一端與 A 兩條邊線直接接合，兩邊都有真正原始有限支持延伸到板外。通過後才是端板候選。
4. 以 P 的實際閉合多邊形檢查附屬候選 B 的全部本體支持證據；每段全長均須被板件解釋，相關板外延伸或競爭獨立本體反證不能被忽略。與 B 無關的其他來源線不算 B 的反證。
5. 在同來源內，對互相影響的候選連通群組求完整歸屬分解；只有幾何等價合併後唯一、無循環的群組才排除已證明的附屬假候選。其他獨立群組的歧義不連帶否定此證明。
6. 僅篩除附屬假設的獨立本體資格，再對剩餘本體沿用既有集合選擇、工程關聯與診斷。原始幾何、宿主身分及其他未解錯誤保留。

## 不變事項

- 統一使用「端板」；端板線證據與端板外框是同一端板的不同幾何資訊。
- 端板不是角撐成立的必要條件；本體可無端板、可依既有證據處理遮蔽。
- 不修改 `_terminal_plates`、端板線角度／距離條件、`_occluders_for_gap` 或原 50／25 mm 判定用途。
- 不修改 rail separation、長寬比、coverage、兩端 extension、有限交點、高程與 source identity 規則。
- 不修改 DXF、不新增 Project／Review 保存格式、不改 Solver、UI 或人工修補 authority。

## Why

目前程式把本體與端板細節一起列成角撐候選，缺乏可追溯的附屬幾何歸屬。使用者已選擇完整封閉外框的保守策略，並明確排除形狀／殘線範本比對，應將這項例外寫成可驗證的候選處理契約。

## What Changes

- 新增完整端板外框及唯一本體歸屬的純幾何判定，分類為 DXF recognition policy／Implementation Detail，不新增工程設計限制。
- 在本體集合選擇前排除已證明的端板附屬假候選，保留原始線、來源、被排除的 body signature 與理由。
- 明確維持證據不足、真本體競爭及未連接角撐的原失敗處理，補上五份既有 DXF 與程式化反例回歸。

## Capabilities

### New Capabilities

- `dxf-corner-brace-end-plate-ownership`：完整端板外框、唯一歸屬、附屬假候選排除及既有規則相容性。

### Modified Capabilities

- `dxf-corner-brace-occluded-rail-recognition`：在完整列舉之後、本體集合選擇之前加入有證據的端板附屬分類；保留所有其他本體／遮蔽／關聯條件。

## 範圍與驗收邊界

**In Scope**：同來源完整封閉端板外框、保守歸屬、附屬候選及其衍生診斷處理、既有流程回歸。

**Out of Scope**：端板形狀範本、殘線拼補／虛擬 closure、放寬角度／尺寸／連接門檻、依名稱忽略誤繪、圍令辨識／正式化修正、全案 diagnostic cleanup，以及保證所有角撐自動成功。

Y05 第三層中央來源 `1635`／`16C5` 可作 A 加 B／C 的主要驗收案例；須逐項提供來源片段、A／端部、完整外框支持、雙 rail junction、真正板外延伸、B／C 全部本體支持包含、無獨立反證及群組唯一分解的證據鏈，才預期消除附屬候選。宿主 signature／rails／width／midline 不變，其自身 blocker 仍須保留。任一層不合格就保留 B／C 並回報原因。

60 個來源及另外 16 個複雜來源均須分類為已證明附屬、無端部錨定外框、外框不完整、宿主歧義、獨立本體反證或真正多本體；不以先前的 60／120 計數作無條件通過目標。完整工程匯入成功還依賴當前圍令接觸面；測試以受控正確 finite faces 隔離本案效果，不在 production 偷換圍令線。

## 名詞與已確認事實

- **本體候選**：兩條 selected RailTracks 支持的可能角撐幾何；尚不代表已通過工程連接。
- **端板線證據**：現有 `terminal_plate_evidence` 的有限線段，沒有完整端板物件的意思。
- **端板外框**：通過特定本體、特定端部錨定條件的完整封閉板件輪廓。來源圖可以預先列舉一般閉合輪廓，但尚未錨定者不進入端板歧義判定。
- **本體支持證據**：支持某個 B 本體解釋的原始有限線，包括 selected tracks、可追溯的同 rail 延伸及直接競爭分解；不是同來源所有線。精確成員及反證關聯見 design D2。
- **歸屬**：證明 B 的完整本體解釋可由 A 某端的端板解釋；以實際多邊形全段包含及群組唯一分解為準，不把「較短／較近／連不上」視為證明。
- B／C 為討論案例代稱，不是穩定 runtime ID；實作必須使用 exact source、fragment 與 body signatures。
- 五份素材已有唯讀展開與幾何檢視；Y1A／Y29 第一層包含同來源多本體，Y29_test 有純四邊外框，Y05 第一層含殘缺端部。這些是相容性案例，不是已通過新判定的證據。
- `20DF` 已由使用者確認為誤繪；先前依圖塊名稱推定實際用途的結論撤回，不以它或其他名稱預設工程用途。

## Impact

- 預期修改 `dxf_import/corner_brace_recognition.py` 與 `recognition.py` 的純幾何列舉／選擇邊界；必要時新增小型 pure helper，Importer 只接入結果。
- 與既有架構及 dependency direction 一致，無新外部依賴。端板外框／歸屬證據由辨識階段單一產生，不讓 UI／repair 重算第二份。
- 相鄰 active changes `revise-waler-loose-line-recognition`、`fix-waler-formalization-stale-member-diagnostics` 保持獨立；共享 Importer 修改採最小整合，不變更其需求。
- 實作驗證後才更新 `docs/WORKFLOW.md` 的辨識流程說明；本提案不提前改寫長期文件或 main specs。

## 尚未決定與重新評估條件

需求範圍已明確。圖遍歷、資料型別命名及快取屬實作選擇。若實作證據顯示必須補邊、使用 25／50 mm 對縫、依圍令反選本體，或擴充殘缺端板資格才能排除目標候選，須回報並重新討論，不得自行放寬本案。

## 本輪規劃審查範圍

本輪僅收斂本 change 的 proposal、design、tasks 與兩份 delta spec。是否可 apply 依五份契約一致性、原有 Requirement／Scenario 保留及 `openspec validate add-corner-brace-end-plate-ownership --strict` 結果判斷。規劃就緒不代表辨識已實作或 Y05 已通過；tasks 的程式、測試、長期文件更新及 implementation verification 均留在後續 apply 階段。

## 本輪規劃審查結果

2026-11-05：**READY FOR APPLY**（planning only）。五份 artifact 已同步；沒有待決的 Blocking／工程規則問題。實際 DXF 是否逐層合格仍須由 apply 任務驗證，不預先視為成功。

| 檢查項目 | 收斂結果／查閱位置 |
| --- | --- |
| 端板候選與雙 rail junction | 一般 bounded contour 不等於端板；全部 A／T 同等驗證原始有限直接接合，僅合格 tuple 進歸屬圖。見 design D1。 |
| 真正板外支持及數值精度 | 逐 rail 追溯原始覆蓋，排除切分／差分／浮點 sliver；維持 `<= 1e-6 mm` 數值精度，不引入工程容差。見 design D1。 |
| 包含與完整本體支持 | 實際閉合 polygon 的全段包含；追蹤 selected tracks、等價／同 rail continuation 及直接競爭分解，無關 source 細節不算反證。見 design D2。 |
| 完整歸屬分解 | 每個互相影響 component 同時處理多宿主、多板、循環、重疊分解與真多本體；不先選宿主，不讓無關歧義阻擋獨立證明。見 design D2。 |
| 排除與失敗處理 | 僅取消已證明 body hypothesis 的獨立資格；在選擇／assessment／診斷之前過濾。原線、舊端板線、occluder、宿主及其他未解假設照舊。見 design D3～D4。 |
| Scenario 與任務 | 新端板 capability 共 31 個 Scenario，包含本輪新增的 11 個反例／證據鏈情境；既有 capability 的 14 個原 Scenario 全文保留，末尾兩個端板 Scenario 同步修訂。21 項 apply 任務均未勾選。 |
| Y05 驗收 | `1635`／`16C5` 須交完整來源至唯一分解、B／C eligibility、A 幾何及 blocker 的證據鏈；任一層失敗保留候選。其餘素材按六類原因記錄。見 design D5、Tasks 4。 |
| 規劃驗證 | `openspec validate add-corner-brace-end-plate-ownership --strict` 通過；apply instructions 回報 `state: ready`。閱讀導航、連結、數值／失敗語意及任務對應已檢查。 |

本輪修改範圍僅本 change 的 `proposal.md`、`design.md`、`tasks.md` 及兩份 delta spec。沒有修改 production code、tests、主規格、其他 active changes、archive、保存 schema、DXF assets、Domain、Solver 或 Waler 規則；未執行 apply、production tests、implementation verification、主規格 sync 或 archive。
