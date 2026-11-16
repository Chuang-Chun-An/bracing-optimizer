# Candidate／Pending read-only 效能歸因

本檔只是 `tmp/` 的一次性分析筆記，不是 implementation report 或 OpenSpec artifact。

判斷：FULL count 減少省掉 Python scene 重建，卻不保證省掉 Tk 畫面重繪。B2 local 的全層 `tag_raise` 仍會帶來顯著的後續 drain 成本；安全驗證也新增直接工作，但不是全部 total 增加的解釋。擴樣未重現「local 穩定較慢」。最明確且可縮小的成本是無結構變更時仍重做全層 z-order restore。Candidate、Pending 均建議 **B**；尚未做產品修正或 archive。

## 1. Measurement comparability

歷史 JSON 的環境、目標點序列與工具程式可以核對，但缺少每筆完整 initial state／rows／detail／generation，不能追溯證明所有初始 UI 完全相同，也沒有 flush 分段，無法精確分配舊的 127 ms 等增加量。

| 檢查項 | 歷史限制與本輪處理 |
| --- | --- |
| Candidate 順序／prior | 舊主樣本 P01→P02→P03；本輪固定 W3，P01／P02 交替，每次記錄 initial／final |
| CandidateTree／detail | 舊 before 沒有完整候選明細讀值；本輪逐筆保存 rows、tree selection、detail 並配對比較 |
| Pending | swap 固定 P01,P02→P02,P01；restore／cancel 從已交換狀態回 P01,P02；推薦／正式來源均為 auto |
| No-op | restore 後的舊 cancel 本來是 no-op；本輪 cancel 先建立實際差異，全部樣本 assert changed |
| Full UI 入口 | 舊 pending 直接呼叫 controller；本輪用真正 Dialog command，包含 status 更新，雙方相同 |
| Tree 事件 | 舊工具 selection_set 後又手動 event_generate；本輪只用 selection_set 自然產生一次 virtual event |
| View／filters | 同一 bounds、scale、transform、1000×600 Canvas、W3；來源／角色全開，高程 all |
| Candidate data | 內容一致且每筆 generation 不變；before 版本沒有 `_generation` 欄位，不能要求跨版本數字相同 |
| Tk／display | Python 3.12.6，Tk 8.6.13，scaling 1.334646962233169；mapped／displayable 相同 |
| Before 來源 | 四份 apply 前 WORKTREE 快照 SHA-256 全符合原 baseline，不是 HEAD |
| After 來源 | 四份來源與既有 after-verified JSON 及目前產品 SHA-256 一致 |
| 暖機／GC／排空 | 每個入口先暖機 2 次；gc.collect 在計時外，保留自動 GC；同樣 root.update＋scheduler pending 排空 |
| 順序／儀器 | 三輪 B→A、A→B、B→A。低干擾僅量 handler／flush／drain；高 instrumentation 分開跑 |

第一輪 setup 分次 drain；後兩輪將 setup 通知合併為一次正常 FULL，降低計時外成本。同輪 before／after 使用相同 setup；因此結果亦分輪呈現。主 timer 與產品路徑不因 setup 改變。所有配對的 state、rows、detail、status、tree selection、viewport 與 displayability 均一致；generation 在各自樣本內穩定。revision 計數與物件 identity 不要求跨程序相同。

recognition 結果以同一個 `recognized-input.pickle` 在程序間傳遞，僅用於未計時的初始化；沒有修改 DXF／測試 fixture，也不是產品 cache。各程序保存相同 input SHA。DXF SHA：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`。

P01／P02 在畫布是 pending 端點，實際點擊會先進入 pick，故不冒充為 idle candidate mouse event。P01／P02 主樣本量 `_select_candidate_point(source="canvas")`；另外用同一 W3／視野的唯一非端點 P07 做真正 `<Button-1>`，三輪各 3 筆。它與 Treeview、入口樣本分開，因成本只做 N=9／版本的補測。

視窗 mapped／displayable 不等於 DWM 已呈現，也未鎖定桌面遮擋／系統負載。配對是相同輸入與序號，不是逐筆隨機交錯；輪次只能降低順序偏差，不能消除環境漂移。

## 2. Candidate timeline

以下為正式 profile 的第 1 筆 P01→P02，全部使用 `perf_counter_ns`；不是將不同樣本中位數相減。區段有巢狀重疊，不能相加。Before controller 保留原 bound scheduler request，因此 dirty request 以其 before-request hook 與 commit 區間定位；不把缺少 wrapper label 誤記成 0。

| 區段；t=事件送入後 ms | Before 第 1 筆 | After 第 1 筆 |
| --- | --- | --- |
| 事件送入 | 0.00 | 0.00 |
| Dialog handler | 0.01–1.03 | 0.01–4.27 |
| Controller commit：state 已更新 | 0.11–1.01 | 0.09–4.24 |
| Dirty request | 0.12–0.86（原 bound request 的 hook） | 0.10–4.22 |
| Scheduler flush | 1.15–235.13 | 4.58–58.93 |
| Local classification | 0／不適用 | 0.11–4.07；4.60–7.50 |
| Base signature／generation 所屬區段 | 0／不適用 | 0.27–1.41；4.78–6.04；10.93–11.92；56.12–57.28 |
| FULL renderer | 1.17–233.64 | 0／不適用 |
| Candidate layer／hits 重建 | 157.72–158.21 | 0（保留 hits identity） |
| Selected／formal／pending markers | 158.81–158.86；158.87–158.90；158.91–158.95；158.96–158.99；159.00–159.03；159.04–159.05 | 7.89–7.96；7.97–8.03；8.04–8.09；8.10–8.14；8.15–8.24；8.26–8.29 |
| Selection overlay | 158.62–159.19 | 7.54–8.96 |
| Association：W3 無關聯線 | 0（無圖元產出） | 0（update_associations=False） |
| Temporary line／端點投影 | 159.19–159.25 | 8.98–9.11 |
| Tree sync | 233.67–233.79 | 9.14–9.24 |
| Candidate rows | 233.81–234.16 | 9.26–9.61 |
| Candidate detail | 234.17–234.51 | 9.62–10.11 |
| Registration／reverse index | FULL 的原登記路徑 | 12.01–14.02 |
| Resource／base／candidate hits qualification | FULL preparation 路徑 | 12.00–54.60 |
| Live count | FULL 路徑 find_all×2 | qualification 內 find_all×1；registration 內×1 |
| Guard 產生 | 231.75–233.52 | 0.27–1.40；1.59–3.75；4.79–6.03；6.22–7.40；10.93–11.91；54.62–56.05；56.12–57.26；57.29–58.19 |
| Guard 採用＋完成記錄 | FULL 完成時建立 guard | 56.11–58.89（前接 inline guard comparison／採用） |
| Fixed bounds／axis | 159.26–159.57 | 0／不適用 |
| Tk drain 起訖（包含 flush） | 1.04–389.03 | 4.28–190.04 |
| root.update 返回／frame completion proxy | 389.0 | 190.0 |
| NormalReference＋UI＋正式資料檢查，計時外 | 2127.4 ms | 1925.3 ms |

Candidate generation 只讀代次與 tuple identity，沒有重算 candidate data；其 inline 比較包含在 local gate／base signature 內，沒有假造一個獨立 getter 耗時。After 每筆 qualification 重新投影 7 個 candidate hits 做一致性檢查，沒有替換 hits list。

Treeview 的完整事件時序另列如下；handler 前的排隊也包含於 total。

| 區段；t=事件送入後 ms | Before 第 1 筆 | After 第 1 筆 |
| --- | --- | --- |
| 事件送入 | 0.00 | 0.00 |
| Dialog handler | 0.27–1.20 | 0.53–6.11 |
| Controller commit：state 已更新 | 0.34–1.18 | 0.76–6.09 |
| Dirty request | 0.35–1.12（原 bound request 的 hook） | 0.80–6.07 |
| Scheduler flush | 24.55–362.26 | 23.92–74.84 |
| Local classification | 0／不適用 | 0.85–5.96；23.94–25.99 |
| Base signature／generation 所屬區段 | 0／不適用 | 0.95–3.59；24.01–24.83；28.87–29.76；72.32–73.15 |
| FULL renderer | 24.63–359.62 | 0／不適用 |
| Candidate layer／hits 重建 | 243.15–244.57 | 0（保留 hits identity） |
| Selected／formal／pending markers | 245.46–245.52；245.54–245.58；245.59–245.64；245.65–245.69；245.70–245.75；245.77–245.80 | 26.25–26.31；26.33–26.37；26.38–26.42；26.43–26.48；26.50–26.59；26.61–26.65 |
| Selection overlay | 245.20–245.99 | 26.02–27.18 |
| Association：W3 無關聯線 | 0（無圖元產出） | 0（update_associations=False） |
| Temporary line／端點投影 | 246.00–246.09 | 27.20–27.34 |
| Tree sync | 359.64–359.76 | 27.37–27.44 |
| Candidate rows | 359.80–360.82 | 27.46–27.81 |
| Candidate detail | 360.83–361.38 | 27.82–28.13 |
| Registration／reverse index | FULL 的原登記路徑 | 29.85–31.84 |
| Resource／base／candidate hits qualification | FULL preparation 路徑 | 29.85–71.30 |
| Live count | FULL 路徑 find_all×2 | qualification 內 find_all×1；registration 內×1 |
| Guard 產生 | 357.76–359.54 | 0.95–3.57；4.30–5.76；24.01–24.81；25.01–25.92；28.87–29.75；71.32–72.26；72.32–73.14；73.16–73.82 |
| Guard 採用＋完成記錄 | FULL 完成時建立 guard | 72.31–74.77（前接 inline guard comparison／採用） |
| Fixed bounds／axis | 246.11–247.12 | 0／不適用 |
| Tk drain 起訖（包含 flush） | 0.11–575.76 | 0.19–224.95 |
| root.update 返回／frame completion proxy | 575.8 | 224.9 |
| NormalReference＋UI＋正式資料檢查，計時外 | 2617.4 ms | 2267.3 ms |

## 3. Pending timeline

三者 selected candidate 均固定 P01，正式端點／正式序列化不變。swap 的暫時線可見；restore／cancel 隱藏暫時線。實際 command 的 status 更新包括在 handler 內。各自的第一筆時序如下。

### Swap：P01,P02 → P02,P01

| 區段；t=事件送入後 ms | Before 第 1 筆 | After 第 1 筆 |
| --- | --- | --- |
| 事件送入 | 0.00 | 0.00 |
| Dialog handler | 0.00–1.82 | 0.00–3.04 |
| Controller commit：state 已更新 | 0.05–1.39 | 0.04–2.71 |
| Dirty request | 0.06–1.17（原 bound request 的 hook） | 0.05–2.70 |
| Scheduler flush | 1.94–254.78 | 3.14–64.70 |
| Local classification | 0／不適用 | 0.07–2.63；3.15–5.14 |
| Base signature／generation 所屬區段 | 0／不適用 | 0.24–1.36；3.21–4.20；10.24–11.22；62.22–63.32 |
| FULL renderer | 1.97–253.28 | 0／不適用 |
| Candidate layer／hits 重建 | 162.13–162.79 | 0（保留 hits identity） |
| Selected／formal／pending markers | 163.55–163.61；163.62–163.66；163.67–163.71；163.72–163.76；163.78–163.82；163.83–163.85 | 5.56–5.67；5.69–5.77；5.80–5.93；5.95–6.05；6.07–6.14；6.17–6.20 |
| Selection overlay | 163.29–164.07 | 5.18–7.22 |
| Association：W3 無關聯線 | 0（無圖元產出） | 0（update_associations=False） |
| Temporary line／端點投影 | 164.08–164.43 | 7.25–8.31 |
| Tree sync | 0／不適用 | 0／不適用 |
| Candidate rows | 253.31–253.74 | 8.36–8.98 |
| Candidate detail | 253.74–254.12 | 8.99–9.42 |
| Registration／reverse index | FULL 的原登記路徑 | 11.31–14.81 |
| Resource／base／candidate hits qualification | FULL preparation 路徑 | 11.30–61.09 |
| Live count | FULL 路徑 find_all×2 | qualification 內 find_all×1；registration 內×1 |
| Guard 產生 | 251.81–253.20 | 0.25–1.34；1.50–2.57；3.21–4.19；4.32–5.10；10.25–11.21；61.11–62.13；62.22–63.30；63.32–64.03 |
| Guard 採用＋完成記錄 | FULL 完成時建立 guard | 62.21–64.66（前接 inline guard comparison／採用） |
| Fixed bounds／axis | 164.47–165.18 | 0／不適用 |
| Tk drain 起訖（包含 flush） | 1.83–425.59 | 3.05–208.93 |
| root.update 返回／frame completion proxy | 425.6 | 208.9 |
| NormalReference＋UI＋正式資料檢查，計時外 | 2419.2 ms | 2103.0 ms |

### Restore：P02,P01 → P01,P02（推薦，auto）

| 區段；t=事件送入後 ms | Before 第 1 筆 | After 第 1 筆 |
| --- | --- | --- |
| 事件送入 | 0.00 | 0.00 |
| Dialog handler | 0.01–1.93 | 0.00–3.72 |
| Controller commit：state 已更新 | 0.12–1.51 | 0.10–3.28 |
| Dirty request | 0.14–1.30（原 bound request 的 hook） | 0.12–3.27 |
| Scheduler flush | 2.11–229.97 | 3.87–70.99 |
| Local classification | 0／不適用 | 0.14–3.17；3.89–7.15 |
| Base signature／generation 所屬區段 | 0／不適用 | 0.48–1.80；3.97–5.77；10.42–11.44；65.90–67.41 |
| FULL renderer | 2.14–228.90 | 0／不適用 |
| Candidate layer／hits 重建 | 149.50–150.10 | 0（保留 hits identity） |
| Selected／formal／pending markers | 151.00–151.08；151.10–151.19；151.20–151.27；151.29–151.35；151.36–151.39；151.41–151.42 | 7.49–7.56；7.57–7.62；7.63–7.68；7.80–7.92；7.94–7.99；8.00–8.02 |
| Selection overlay | 150.68–151.64 | 7.19–8.57 |
| Association：W3 無關聯線 | 0（無圖元產出） | 0（update_associations=False） |
| Temporary line／端點投影 | 151.64–151.73 | 8.59–8.71 |
| Tree sync | 0／不適用 | 0／不適用 |
| Candidate rows | 228.93–229.20 | 8.74–9.04 |
| Candidate detail | 229.21–229.48 | 9.05–9.36 |
| Registration／reverse index | FULL 的原登記路徑 | 11.52–13.43 |
| Resource／base／candidate hits qualification | FULL preparation 路徑 | 11.51–64.13 |
| Live count | FULL 路徑 find_all×2 | qualification 內 find_all×1；registration 內×1 |
| Guard 產生 | 228.00–228.84 | 0.49–1.79；1.94–3.09；3.97–5.73；5.93–7.07；10.43–11.43；64.15–65.82；65.90–67.38；67.42–69.51 |
| Guard 採用＋完成記錄 | FULL 完成時建立 guard | 65.89–70.87（前接 inline guard comparison／採用） |
| Fixed bounds／axis | 151.75–152.48 | 0／不適用 |
| Tk drain 起訖（包含 flush） | 1.96–345.68 | 3.73–240.09 |
| root.update 返回／frame completion proxy | 345.7 | 240.1 |
| NormalReference＋UI＋正式資料檢查，計時外 | 2621.3 ms | 2330.1 ms |

### Cancel：P02,P01 → P01,P02（正式，auto；確有差異）

| 區段；t=事件送入後 ms | Before 第 1 筆 | After 第 1 筆 |
| --- | --- | --- |
| 事件送入 | 0.00 | 0.00 |
| Dialog handler | 0.00–1.25 | 0.00–3.00 |
| Controller commit：state 已更新 | 0.06–0.93 | 0.08–2.67 |
| Dirty request | 0.07–0.77（原 bound request 的 hook） | 0.10–2.66 |
| Scheduler flush | 1.34–232.63 | 3.11–68.42 |
| Local classification | 0／不適用 | 0.11–2.59；3.11–6.40 |
| Base signature／generation 所屬區段 | 0／不適用 | 0.35–1.47；3.17–4.53；10.77–11.96；63.04–65.32 |
| FULL renderer | 1.36–231.18 | 0／不適用 |
| Candidate layer／hits 重建 | 164.17–164.68 | 0（保留 hits identity） |
| Selected／formal／pending markers | 165.43–165.51；165.52–165.57；165.58–165.63；165.64–165.69；165.70–165.75；165.77–165.79 | 6.84–6.92；6.93–6.99；7.00–7.05；7.07–7.12；7.14–7.20；7.22–7.24 |
| Selection overlay | 165.21–166.02 | 6.45–7.89 |
| Association：W3 無關聯線 | 0（無圖元產出） | 0（update_associations=False） |
| Temporary line／端點投影 | 166.03–166.10 | 7.91–8.17 |
| Tree sync | 0／不適用 | 0／不適用 |
| Candidate rows | 231.20–231.43 | 8.21–8.63 |
| Candidate detail | 231.44–232.00 | 8.64–9.13 |
| Registration／reverse index | FULL 的原登記路徑 | 12.07–16.12 |
| Resource／base／candidate hits qualification | FULL preparation 路徑 | 12.06–61.75 |
| Live count | FULL 路徑 find_all×2 | qualification 內 find_all×1；registration 內×1 |
| Guard 產生 | 229.96–231.12 | 0.36–1.46；1.60–2.53；3.17–4.50；4.83–6.32；10.77–11.94；61.76–62.97；63.04–65.30；65.33–67.33 |
| Guard 採用＋完成記錄 | FULL 完成時建立 guard | 63.03–68.35（前接 inline guard comparison／採用） |
| Fixed bounds／axis | 166.11–166.40 | 0／不適用 |
| Tk drain 起訖（包含 flush） | 1.26–325.89 | 3.01–242.78 |
| root.update 返回／frame completion proxy | 325.9 | 242.8 |
| NormalReference＋UI＋正式資料檢查，計時外 | 1503.9 ms | 2800.0 ms |

## 4. Cost decomposition

類別不是可以任意相加的 inclusive method times：例如 B 的 qualification 包含 D 的 Tcl 查詢，C 的 FULL renderer 包含原有 A 與 D。下表提供語意分解；callback／native 的 exclusive 觀測值另列，避免重算。

| 類別 | 實際觀察 |
| --- | --- |
| A 原有業務／UI | Controller state／revision／status，7 candidate rows、detail、tree、marker、temporary line、action controls；沒有新增第二輪 rows／detail／overlay |
| B 新增安全驗證 | 2 次 local gate、4 次 base signature、8 次 guard、1 次 registration／qualification／stamp；逐項覆核 base tag/state，而非只有 N 的算術 |
| C 舊 FULL 路徑 | Before 每筆重建完整 scene、candidate layer、member／error hits、axis；After 這些重建均為 0 |
| D Tk native／event | 保留圖元仍須 itemconfigure／coords／raise；全層 raise 可使後續 native redraw 很重。`residual = total - flush` 還含 handler、queue、未被包裝 callback、OS 排程，不能全部命名為純 Tk raster time |
| E 工具 | SHA、序列化、initial/final UI 讀值、NormalReference、logging、JSON 輸出都在主計時外；產品本來的 safety checks 留在計時內 |

正式 profile 第 1 筆 Candidate 的 exclusive 分類（ms，含 profiler 干擾；只作觀測，不代替低干擾主樣本）：

| 版本 | A exclusive | B exclusive | C exclusive | D 同步 native | 其餘未包裝時間 | total |
| --- | --- | --- | --- | --- | --- | --- |
| before | 3.0 | 0.0 | 131.1 | 100.9 | 154.0 | 389.0 |
| after | 3.3 | 32.9 | 0.0 | 22.4 | 131.4 | 190.0 |

此表餘數為 total 減去全部已觀測 exclusive 時間，已扣除 handler；與第 7 節 total−flush 的 residual 定義不同，不能混用。
工具的完整 Review 序列化，在有獨立分項計時的 180 筆低干擾樣本中，before-check 中位為 2036 ms、after-check 1987 ms，另有計時外 NormalReference。這些解釋 probe 為何花很久，不是產品 total 的直接成本。Profile／ablation 每次完成後與固定正式 baseline 序列化比較，減少冗餘的前置序列化，並未略過最終檢查。

空函式 profile wrapper 校準約 4.9 μs／call。數千次包裝會干擾 qualification；不能把 profile 的 42～53 ms 當成無觀察者成本，也不能按此常數直接扣掉 Tcl 計時。主樣本不包裝逐項 Canvas calls。

## 5. Safety overhead

下表為 after 正式 profile 各 3 筆的中位。括號為每操作 calls；guard／registration 為巢狀成本，不與 qualification 直接相加。

| ms（calls） | Candidate 畫布來源入口 | Candidate 真實 Treeview 事件 | Pending swap | Pending restore | Pending cancel |
| --- | --- | --- | --- | --- | --- |
| Local gate | 4.10 (2) | 7.16 (2) | 5.16 (2) | 6.49 (2) | 5.65 (2) |
| Base signature | 4.48 (4) | 5.19 (4) | 5.26 (4) | 6.01 (4) | 5.96 (4) |
| Resource/base qualification（含 registration） | 41.55 (1) | 41.45 (1) | 49.78 (1) | 52.62 (1) | 49.69 (1) |
| Registration／reverse index | 2.32 (1) | 1.98 (1) | 2.38 (1) | 2.24 (1) | 3.33 (1) |
| 全部 guard 產生 | 7.89 (8) | 9.08 (8) | 9.88 (8) | 11.57 (8) | 11.47 (8) |
| Guard 完成記錄／stamp | 2.77 (1) | 2.46 (1) | 3.95 (1) | 4.53 (1) | 5.08 (1) |
| Z-order helper | 0.56 (1) | 0.40 (1) | 1.04 (2) | 0.69 (1) | 0.52 (1) |

每筆：find_all×2（registration 1＋最終 count 1），合計約 0.65～0.97 ms；find_withtag×14（registration 8＋base identity 3＋stamp 3）；gettags×1435、itemcget(state)×1435。後兩者各約 8～12 ms/profile，還有 Python set／group／state 比較。Registration 並非最大宗；單純 N 計數更不是主因。

live N=1456、G=1435、V=1435、normal_count=1456。member／error hits 以 identity 保留；candidate hits 有 7 點投影＋值比較，不是重建。generation getter／tuple `is` 檢查屬 inline 小工作；guard construction 會多次取得並排序既有 review／visibility signature。

這些是目前正常 production path 的完成證據，沒有 debug toggle。全量 base tag/state 覆核比 N≤5000／4x 算術更重，但本輪沒有證明可以安全刪掉。沒有可直接採用的 O(1) live native counter：diagnostics count 是快照；Prepared item_ids 可保留舊 overlay inventory；Scene indexes 不能發現未登記 native item。純分析不新增 cache，也不把「helper 返回成功」逕自視為全部 ownership／culling 證據。

## 6. UI duplicate work

正式 profile call counts 證明 controller 只改 state／dirty；沒有先同步畫一次 overlay、flush 又畫一次的新增重複。Rows、detail、temporary 每個操作均一次。Pending 與 Candidate 的 UI 工作數量一致，只有 candidate 要 tree sync。

| Calls before→after | Candidate 畫布來源入口 | Candidate 真實 Treeview 事件 | Pending swap | Pending restore | Pending cancel |
| --- | --- | --- | --- | --- | --- |
| Rows 函式 | 1→1 | 1→1 | 1→1 | 1→1 | 1→1 |
| 逐列內容 | 7→7 | 7→7 | 7→7 | 7→7 | 7→7 |
| Detail | 1→1 | 1→1 | 1→1 | 1→1 | 1→1 |
| Tree sync | 1→1 | 1→1 | 0→0 | 0→0 | 0→0 |
| Tree rebuild | 0→0 | 0→0 | 0→0 | 0→0 | 0→0 |
| Selection overlay | 1→1 | 1→1 | 1→1 | 1→1 | 1→1 |
| Temporary line | 1→1 | 1→1 | 1→1 | 1→1 | 1→1 |
| Pending hit test（命令入口不需） | 0→0 | 0→0 | 0→0 | 0→0 | 0→0 |

After selection_overlay 每筆 `update_associations=False`；沒有無差異 association 線 delete/create。Overlay 沒有 native create/delete，但會再次對未改變的 selected component／formal markers 設 coords/state。每次仍更新全部 7 rows；這是原有 A 工作，不是 B2 新增的雙重刷新。

After native 次數／操作：

| 次數／profile ms | Candidate 畫布來源入口 | Candidate 真實 Treeview 事件 | Pending swap | Pending restore | Pending cancel |
| --- | --- | --- | --- | --- | --- |
| create_line | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 |
| create_oval | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 |
| create_text | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 |
| delete commands | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 | 0／0.00 |
| itemconfigure | 12／0.21 | 12／0.19 | 12／0.25 | 12／0.28 | 12／0.22 |
| coords | 6／0.09 | 6／0.08 | 7／0.12 | 6／0.10 | 6／0.08 |
| tag_raise | 8／0.50 | 8／0.36 | 16／0.90 | 8／0.60 | 8／0.46 |

swap 的 temporary line 可見，會再 restore 一次全部 8 layers，因此 16 次 raise；其餘是 selection helper 的 8 次。Before FULL 是 1456 native creates，tag_raise 9 次（swap 10），delete command 3 次；command 數不等於刪除圖元數。FULL count 下降不等於 Tk 不需要 redraw。

## 7. Tk variance

低干擾的 flush 明顯縮短，但 Candidate 的 residual 常增加；它包括 native paint／geometry／queue／OS scheduling，沒有量到 DWM／GPU 的個別成本。不能將 residual 全部歸於 validation。after 清單保留一筆 total=2287.7 ms、flush=229.0 ms、residual=2058.7 ms、GC=[2,0,0]；沒有刪除該樣本。

z-order ablation 的 15／15 個 total 配對差均下降，而同步 raise 合計通常不到 1 ms；差異主要落在 flush 之外。這強力支持「全層 raise 讓既有場景仍需大量 Tk 後續重繪」的歸因；沒有直接追蹤 Tk C renderer／DWM，所以不能宣稱取得每個 raster 子階段的精確成本。安全檢查不是 total 波動的完整解釋。

舊資料只分 handler／drain，drain 本來包含 deferred flush；無法把舊 +127.2／+38.3 ms 精確追溯到上述某一段。新樣本推翻的是「local 必然穩定較慢」的推論，不是抹除舊數值。

## 8. Expanded samples

每個數字是 observed distribution；p95 為 nearest rank，非 FPS／延遲保證。N 為每個版本；全部有效樣本保留，暖機預先排除，沒有事後去掉慢點。paired faster 按同輪同 index 相比，只是描述性指標。

| 入口 | N／版本 | median ms B→A | p95 ms B→A | before range | after range | after faster |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate 畫布來源入口 | 45 | 427.5→300.0 | 812.1→454.5 | 250.8–1024.7 | 124.0–603.5 | 41/45 |
| Candidate 真實 Treeview 事件 | 45 | 389.4→338.6 | 632.5→488.6 | 250.7–1125.2 | 282.1–2287.7 | 27/45 |
| Pending swap | 30 | 470.5→296.6 | 877.8→633.3 | 277.0–934.7 | 105.6–1183.4 | 22/30 |
| Pending restore | 30 | 621.2→294.7 | 895.3→460.6 | 227.7–1013.1 | 112.1–503.7 | 27/30 |
| Pending cancel | 30 | 371.1→179.8 | 902.9→451.5 | 257.9–958.6 | 109.5–614.3 | 26/30 |
| Candidate 真實 Canvas 點擊 P01→P07 | 9 | 337.1→164.0 | 355.4→266.8 | 230.8–355.4 | 143.5–266.8 | 9/9 |

| 分輪 total median | 1：before→after | 2：after→before | 3：before→after |
| --- | --- | --- | --- |
| Candidate 畫布來源入口 | 650.2→362.5 | 309.0→196.3 | 436.1→301.1 |
| Candidate 真實 Treeview 事件 | 329.1→341.7 | 326.7→327.7 | 487.1→339.2 |
| Pending swap | 611.3→293.4 | 309.0→261.5 | 510.3→347.6 |
| Pending restore | 695.6→270.6 | 509.6→173.7 | 602.4→332.8 |
| Pending cancel | 284.8→154.7 | 607.9→165.6 | 363.0→385.3 |

所有 378 筆低干擾樣本均 changed、正式資料相同、最終 NormalReference／UI 通過，Tk callback errors=0；before FULL=1／次、after FULL=0／次。Profile 30 筆與 ablation 135 筆另外保存，不混入上表。真實 Canvas 只 N=9，p95 即最大值，不能拿它承諾日常尾端延遲。

## 9. Ablation results

每入口／每略過項目 N=3。各 index 用前後完整 local 對照的均值作附近 control，再算該次差；表為這三個配對差的 median [min,max]，負值較快。不是不同組 median 相減，不是可以相加的精確成本。操作順序每輪輪替；control 仍有波動，故小差異不作強因果結論。

resource 略過整個 `_qualify_preview_local_base`（包括 registration），registration 只略過其子函式，兩者不能相加。guard 只略過 post-qualification 的 guard 採用＋stamp，request／flush gate 不動。ui 略過 rows／detail／tree sync；overlay 略過 selection／temporary；zorder 只略過全層 restore。

| 配對 total Δ ms | Candidate 畫布來源入口 | Candidate 真實 Treeview 事件 | Pending swap | Pending restore | Pending cancel |
| --- | --- | --- | --- | --- | --- |
| resource | -16 [-100,40] | -67 [-87,44] | 1 [-22,21] | -8 [-17,11] | -13 [-80,5] |
| registration | 15 [-43,93] | 23 [-99,155] | 18 [-19,29] | 9 [-23,17] | -10 [-14,81] |
| guard | -2 [-74,37] | -86 [-173,33] | 6 [-34,72] | -10 [-40,-2] | -7 [-16,-5] |
| ui | -54 [-89,-45] | -95 [-170,-88] | -33 [-58,-1] | -36 [-74,-8] | -58 [-77,-32] |
| overlay | -130 [-159,-67] | -140 [-257,-132] | -142 [-154,-95] | -106 [-158,-105] | -118 [-127,-107] |
| zorder | -113 [-125,-99] | -125 [-201,-63] | -69 [-82,-58] | -80 [-97,-64] | -69 [-76,-54] |

| 配對 flush Δ median ms | Candidate 畫布來源入口 | Candidate 真實 Treeview 事件 | Pending swap | Pending restore | Pending cancel |
| --- | --- | --- | --- | --- | --- |
| resource | -24.4 | -26.3 | -14.9 | -19.8 | -21.3 |
| registration | -3.6 | 5.5 | -2.3 | -0.7 | -0.5 |
| guard | -3.5 | -12.1 | -0.4 | -6.1 | -4.7 |
| ui | -0.8 | -8.7 | 6.5 | -2.9 | -6.6 |
| overlay | -1.4 | -7.3 | 0.8 | -5.2 | 1.1 |
| zorder | -5.7 | -12.9 | 5.4 | -2.4 | 1.8 |

resource 略過使 flush 少約 15～26 ms，但 total 在部分配對反而增加，證明單用 total 差不能估精確 safety 成本。registration／guard 小成本被事件波動淹沒；不能將 tree guard 組的大幅 total 降低全部當作 guard 成本。

ui 與 overlay 不能當可交付對照：ui 組 native reference 可過，但 rows／detail／tree 尚未完成；overlay 組 15／15 在修復前 native reference 失敗。每次都在計時外用正常 helpers 修復，再通過 NormalReference、完整 UI 與正式 baseline 比較；不得把修復外移視為產品加速。

resource／registration／guard 的參考畫面可過，不代表移除 safety 可交付；guard 組也沒有認證新的 Pan guard。只有本次 zorder 組在未修復狀態即保持畫面／hits／UI 等價，15／15 total 都下降，約 54～201 ms；它是最一致的有限反事實證據。135 筆 ablation 的 FULL 均為 0，最終 reference／formal 全過，callback errors=0。

## 10. Candidate recommendation

**B：保留 B2 contract，先做小型瘦身。** 主樣本 Canvas 入口 41／45、Treeview 27／45 較快，真實 Canvas 9／9 較快，沒有穩定比 FULL 慢的證據，故不選 C。另一方面，全層 z-order 對 unchanged base 的 native 成本有一致配對證據；應優先處理這一個小範圍工作，不放寬 qualification。

## 11. Pending recommendation

**B：swap／restore／cancel 均保留 local，先做相同小型瘦身。** 全層 raise 略過各 3／3 有收益且畫面等價；swap 還會重複兩輪全層 restore。當前多數樣本已較 FULL 快，沒有因必要 safety 成本而需要恢復 FULL 的證據。

## 12. Smallest safe follow-up

只做一項：**對 R2／R3 成功 local、且本次沒有 native 圖元新建／刪除的更新，保留既有 layer order，跳過對全部基礎層的 restore。** 若 helper 補建／刪除任何 overlay，仍沿既有完整 restore，確保 coordinate axis／temporary／selection 順序。用單次 helper 的結構變更結果判斷，不新增持久 cache 或 framework。

本輪 ablation 只證明此 fixture／這些操作可維持順序，不證明全域無條件刪除 helper 安全。未來若獲授權，仍要用既有 focused cases 驗圖層、補建圖元、fallback 及 immediate Pan。Member／工具 lifecycle 以及 guard、registration、5000／4x、coverage、release FULL 全保留；不順便瘦身其他路徑。

## 13. Archive recommendation

**建議極小修正後 archive。** 這是 performance 建議，不是正式決策；本輪沒有 archive、修改 tasks 或開新 change。

## 14. Blocking

沒有觀察到新的 correctness Blocking；B2 correctness 的既有結論不重開。本輪是 performance／archive 時機的決策。故意略過 overlay 的失敗畫面屬分析組的預期結果，不是目前產品 correctness regression。

本輪 protected baseline 1321 個檔案 SHA-256 全相同，protected 路徑沒有新增檔案。沒有修改 planning、production、tests、fixtures、docs、main specs、active change、archive、schema 或 persistence；沒有 apply／archive。未重跑 444 項測試，也未改其 assertions 或 skip；依使用者前提接受既有 correctness 結論，新增檢查只在一次性探針。

暫存資料位置與用途（皆非正式產品檔案）：

| 位置 `tmp/selection_attribution/` 下 | 用途 |
| --- | --- |
| probe.py | native Tk 一次性低干擾／profile／ablation／實際點擊探針 |
| run.py、run_pointer.py | 序列與三輪交替順序 driver |
| before-low-1..3.json、after-low-1..3.json、同名 log | 360 筆低干擾主樣本 |
| before-pointer-1..3.json、after-pointer-1..3.json、同名 log | 18 筆真實 Canvas 點擊補測 |
| before-profile-final.json、after-profile-final.json、log | 30 筆完整時序、call counts、native timings |
| after-ablation-final.json、log | 135 筆對照及逐項略過組，含修復前／後檢查 |
| before-profile-pilot.json | 15 筆早期 profile，全保留，未混入正式結論 |
| recognized-input.pickle | 相同 recognized input 的程序間傳遞，未在 timer 讀取 |
| historical-audit.json | 原始 before-final／after-verified 四個 JSON 的環境、樣本、hash 核對 |
| protected-before.json | 本輪開始時正式檔案 SHA baseline |
| analysis.json、analyze.py | 全樣本分布、配對、時序摘要及 protected scope audit |
| integrity.json、audit.py | 快照／產品來源 provenance、543 筆正式量測檢查、tmp Python AST 與正式檔案範圍核對 |
| observer-calibration.json | 高 instrumentation observer 的空函式成本校準 |
| runs.json、pointer-runs.json | 所有 native 程序 exit=0 與執行順序 |
| report.py、report.md | 本次臨時分析筆記產生器與結果，不改 implementation report |

歷史原始來源保留於 `tmp/reduce_dxf_preview_selection_b2/`：`before-final.json`、`after-verified.json`、`before-final-supplement.json`、`after-verified-supplement.json`、對應 logs、`before/dxf_import/` snapshots 與 `baseline.json`；沒有覆寫。

程式證據：`dxf_import/dialog.py:7332` local gate，`:7364` registration，`:7394` qualification，`:7441` layer restore，`:7622` local flush／guard adoption，`:8688` selection overlay，`:8838` temporary overlay；原始完整 trace 可從各 profile JSON 的 `events`、`stats`、`scope_stats` 檢查。
