# Proposal：在已證明的角撐分組內選擇最完整本體

## 閱讀導航

- **P0 現在必讀**：本頁「快速摘要」、「現況與目標」、「不變事項」；這三處就是本次產品決策入口。
- **P1 實作前閱讀**：[設計](design.md) D1–D5；[分組與選擇規格](specs/dxf-corner-brace-body-group-selection/spec.md) G1–G5；[任務](tasks.md) 各 Stage 的閱讀指引。
- **P2 需要時再讀**：[設計](design.md)「驗收基線」及各既有 capability 的 delta scenarios。25 mm 列舉、寬度量測與 tolerant 幾何契約沒有改變，可先跳過相關主規格的演算法細節。

## 快速摘要

- 一個來源內可列舉許多本體假設；目前以可相容本體集合為中心的選擇，會讓同一角撐的短線組合參與競爭。
- 先證明來源內有哪些獨立角撐辨識單位，再於每單位選「兩側實際可見支持總長最大」的本體；同分再比較兩側共同覆蓋，仍同分就未解。
- INSERT 仍須檢查內部分組，可有多支角撐。無法分配的來源線留在原來源，繼續供端部與其他構件使用。
- 所有組的選中本體一起接受完整原來源的 Ownership（端板及本體支持歸屬）檢查。落選只代表未採用，不代表已證明是端板。
- 保留全部合法候選、admission 與原始資料；不改寬度、25 mm、可見長度、600 mm 外延、人工／高程政策，也不承諾加速。

## 現況與目標

| 項目 | Before | After |
|---|---|---|
| 分組 | 原 root 中的多種 Body 解釋共同參與集合選擇 | root 保持來源／權限容器；先建立有證據的一支角撐辨識單位 |
| 候選選擇 | 可相容 Body 集合的數量導向選擇及其歧義 | 每單位依實際支持完整度選至多一個 active Body |
| 同來源多支 | 多本體與替代解釋混在同一競爭集合 | 可證明獨立者各自選擇，再共同檢查跨組 Ownership |
| 落選診斷 | 停止或未選假設可能仍形成來源完成阻擋 | 成功單位內的落選事實保留為非阻擋調查紀錄；真正未解仍阻擋 |

## 主要流程

1. 保留原 root、來源、authority 與 elevation 邊界，提出內部分組並驗證。
2. 完整列舉既有 supports、RailTracks、pairs、Bodies，完成現行有限關係及可見長度准入。
3. 在已證明單位內比較完整度；未證明者保留原路徑與原結果，零解或同分者保留既有阻擋。缺少新分組證明本身不新增 blocker。
4. 將同 root 所有 active 本體一起送入完整來源的 Terminal／Ownership。
5. 重驗既有有限關係並建立正式結果；由同一份 typed evidence 產生正式診斷與落選調查紀錄。

分組可先提出幾何子區，再用完整候選證據驗證；本次不主張只看原始接觸就能事先切出所有角撐。

## 不變事項

全部合法 25 mm windows／pairs／Body geometry 與前段准入事實保留；不以分組偷減候選。寬度 `(250,600] mm`、seed `>=100 mm`、方向 `<=2°`、normal spread `<=25 mm`、既有 `1e-10 mm` 嚴格近似完整覆蓋、唯一 finite Waler／Strut 關係、`D/width>=3`、各端外延 `<=600 mm`、任一側實際可見聯集 `>0.5*(D-600 mm)` 全部不變。缺口不填、不計長度；端部實際支持仍計入。

不同來源 INSERT、INSERT 與外部散線不得因靠近而合併。人工、protected／pending／excluded、高程、authority 及真正跨組衝突仍阻擋；不以顯示 ID 或最近幾何猜配 target。

## Why

Y05 第三層同一主體的替代線段組合可造成多 Body 及衍生端板競爭，掩蓋最完整本體。前輪隔離驗證支持以「先證明分組、再選最完整本體」取代數量導向選擇，並保持全部幾何證據可查。

## What Changes

- 新增 operation-local 分組、完整度排序及 active／落選處置證據，保留原 root owner。
- **行為相容性變更**：已證明單位內不再要求所有替代幾何都先被證偽；以完整度選唯一最佳本體，並讓其落選假設退出獨立競爭。
- 端板附屬證明仍使用既有幾何規則；另行選擇落選者不會被標為已證明附屬。跨組 active 本體的真實衝突仍阻擋。
- 明確修改現有規格中「所有 admitted Bodies 先做 Ownership」、「保持原 Body-set 目標」及「多個幾何假設一律未解」的適用範圍，避免與新政策並存矛盾。

## Capabilities

### New Capabilities

- `dxf-corner-brace-body-group-selection`：已證明的來源內辨識單位、完整度選擇、active 視圖、落選處置與相容驗收。

### Modified Capabilities

- `dxf-corner-brace-occluded-rail-recognition`：完整列舉後加入單位選擇，調整 Body 唯一性及 Review 阻擋語意。
- `dxf-corner-brace-end-plate-ownership`：在完整來源上共同檢查 active 本體，區分選擇落選與已證明端板附屬。
- `dxf-corner-brace-canonical-finite-support-core`：R7 保留有限支持與真實衝突，明確允許新單位選擇取代舊集合目標。
- `dxf-corner-brace-visible-finite-support`：R7 區分成功單位的落選調查紀錄與真正工程 ambiguity。

## In Scope

限目前已具完整 scope proof 的 canonical automatic roots；證明原子性後可在 INSERT 內拆出多單位，也可保留未歸屬線。未知、未證明及 legacy 維持原 route／原阻擋。以目前四份樣本逐筆驗收幾何、正式結果、連接、診斷、來源及人工安全，並執行正式 GUI 環境 regression。

## Out of Scope

不改 B1 列舉、Body 寬度／中心線、Terminal 幾何或 Ownership 分解規則、relationship 排名、Solver、UI 修補流程、持久 schema、DXF／golden／saved corpus／核准 reference；不新增 joined owner、全域 SourceTable、跨 operation cache、Y05 特例或「輔助虛線」角色。不擴張 legacy 的 canonical 路由資格。

## Impact

主要為 DXF recognition／activation 與 typed diagnostic projection：`corner_brace_activation.py`、`corner_brace_recognition.py`、`recognition.py`、`corner_brace_end_plate_ownership.py`、`validation.py`，以及 `importer.py` 的證據投影／順序核對。Review／repair 共用既有來源身分與證據；不新增依賴。

預期改變 DXF recognition 與 Review truth，沿用現有 Architecture 分層與交易邊界。實作驗證後更新相關 DOMAIN／WORKFLOW／ARCHITECTURE 說明；Solver truth 不變。這輪僅建立 change 文件。

## 驗收預期與重新評估條件

前輪 read-only counterfactual：Y05 第三層 formal `60→76`、全部 `602` Body evidence 保留；Y29 `74→74`、Y1A `52→52`、Y05 第一層 `65→65`。這是待實作重現的驗收預期，不是新實作已通過。完整 ledger、舊 509 reference 的區別、顯示 ID／admission 順序差異及剩餘其他角色錯誤見設計。

產品政策已決定，沒有待使用者決策的工程問題。若泛用分組不能保存獨立本體、全來源 Ownership、人工唯一映射或上述 ledger，應停止對該 scope 採用並回報具體缺證；不得增加名稱特例或放寬 gate。完整效能仍為 inconclusive，不能以候選數減少宣稱加速。

Apply 先完成 Stage A：保存目前基線，並在隔離 counterfactual 中將預期新增 16 支的 physical supports、工程關係及診斷／ordering 差異逐筆落盤；這份預期對照完成技術核對後才接 production。這是已核准政策的證據前置條件，不是另增使用者核准流程；Stage F 再核對實際實作結果，不能以規劃表代替執行證據。
