# Implementation 獨立安全檢查

## 閱讀導航

- **P0 現在必讀**：下方「結論與範圍」及「已核對邊界」。
- **P1 實作／驗收前閱讀**：[逐欄驗收比較器](compare_implementation.py)、[Active view focused log](stage-d-active-body-view-focused.txt)。
- **P2 需要時再讀**：四檔 before／after-final ledgers、原始分組調查及新增測試；未變更的 Solver 可跳過。

## 結論與範圍

以目前 source-unit proof、ranking、active Ownership adapter、typed disposition 與最新 post-replay connection finalizer 為範圍，未發現需要新增工程政策或放寬 hard gate 的問題。這是原始碼審查；完整正式 suite、最新四檔 After captures 及 OpenSpec implementation verification 的結果需分開核對，不能由本文件代替。

Repository 開始時已存在未提交變更，因此未將相對 Git HEAD 的全部 diff 認定為本 change 修改。本檢查以 Stage A 已讀的既有函式、目前 change 的新增模組與實際資料對照為界。

## 已核對邊界

1. `corner_brace_body_selection.py` 只產生 operation-local 分組事實。Exact input 必須具有 proved 原 scope 且重算相符；tolerant input 仍使用既有 typed bundle 驗證。Unit key 帶原 root；未建立新 owner、joined root 或持久 target。
2. 缺少新分組證明時，ranking 不 usable，caller 使用原 Ownership、原 Body-count outcome 與原 blockers。未新增「雙側均達標」的普遍 admission gate；雙側 witness 僅用於保守證明一個來源單位。
3. 分數使用原 admission 的唯一有限 span 與實際 interval unions；兩層最大值集合分別套用既有 1e-6 mm 比較精度。Gap 不計長度，未改寬度、中心線、25 mm 列舉或 1e-10 mm 支持等價。
4. `_canonical_finite_ownership` 先用全部 admitted Bodies 建立 pieces、來源、adapted Bodies 與 terminal cuts，再只將 active hosts 一起送入一次全 root Ownership。Loser 原線仍在 source graph；既有 Ownership 幾何規則及 status 不變。
5. 已選 active view 的 candidate producer 不再執行第二次 Body-count vote。Winner 若遇真實跨組 Ownership 反證或關係失敗，不以第二名補位；singleton 的既有 ambiguous terminal 狀態亦未被偽造為 proved。
6. Typed disposition 與完整 admission 是不同記錄。前段 finite success 仍 blocking；最新 Workflow hook 在 replay、高程重驗及 Waler lifecycle 之後，要求同 Body 仍有唯一正式 CornerBrace、hard-valid relationship、唯一真實 connection、相符 Strut 與 Waler source／subject，才投影成功單位的落選停止事實。
7. 原 stop payload 保存在 disposition，失敗單位由 typed producer 產生原訊息，沒有按 code／root／handles 白名單事後刪除訊息。未歸屬、多單位或矛盾 disposition 不能僅靠 root 成功解除 stopped admission。
8. Runtime disposition 沒有進入 Project／Review persistence；原 physical target、來源指紋及權限仍是人工／保存映射依據。Recognition policy 參與既有 runtime review guard，沒有 persistent 或跨 operation unit cache。

## 實際證據與限制

- 四檔 live source／scope producer 分組核對：Y05 第三層 76 單位；Y29 35 個雙本體 INSERT 形成 70 單位；Y1A 26 個雙本體 INSERT 形成 52 單位，104 個跨單位候選保留 evidence；Y05 第一層及未證明範圍保留原流程。
- 11 個新增 Active view 測試及 25 個既有 Ownership／Terminal 測試通過。真正 ±45° 雙角撐共享一塊有限端板時，兩者各自通過 admission，但仍得到 `unproved/same_plate_multiple_hosts`。
- 最新 `after-final/` 四檔 capture 的 160 項逐欄檢查全部通過，完整事實記於 [正式驗收 ledger](implementation-acceptance.json)。Y05 602 筆 Body／admission 保留，新 16 支逐筆符合事前隔離結果；387 筆 stopped facts 僅在唯一單位有真實 connection 後成為 nonblocking。
- 新增正式本體自然進入既有材料、高程與 Strut 角撐長度投影；比較器要求原事實保留，新增 16 筆可追到原 physical identity，16 個派生長度按原公式重算，不視為可忽略的欄位。
- 不以來源數、Body 數下降推估效能。隔離 grouping helper 時間含嚴格 proof 重算；完整 wall time 必須另量測，結論維持 **inconclusive**。
- 本次安全審查沒有宣稱整份 DXF 無其他問題、全部 H350 一律可成立、完整 suite 全綠或已可 archive。
