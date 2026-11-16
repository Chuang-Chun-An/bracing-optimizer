# DXF Review 圍令切割與逐次取消

## 閱讀導航

- **P0 現在必讀（3 項）**：本頁「快速摘要」「現況與目標」「In Scope／Out of Scope」。先確認一個距離欄位、300 mm 避讓及雙路保護，不必先讀來源資料結構。
- **P1 實作前閱讀**：[design.md](design.md) D1～D4；[切割規格](specs/dxf-waler-splitting/spec.md)「Parent 必須先通過目標局部合法性檢查」「切點必須通過長度與禁止點檢查」「切割前保護事實與切割後工程事實必須分離」「切割與取消必須原子提交」；[tasks.md](tasks.md) 對應任務組。
- **P2 需要時再讀**：再次切割／取消讀 design D5；保存／恢復讀 D6 及[來源恢復 delta](specs/paused-dxf-review-source-relink/spec.md)；來源排除讀 D7 及[排除 delta](specs/dxf-source-exclusion-workflow/spec.md)；雙路讀[雙路 delta](specs/dxf-double-support-recognition/spec.md)。可先跳過 Solver 搜尋／評分、材料採購、雙圍令共享配置及一般 DXF 辨識演算法。

## 快速摘要

- 已辨識圍令可能跨越使用者想分開配置的範圍。於 DXF Review「修改工具」新增「切割圍令」，小視窗只有「距起點距離（mm）」與「切割／取消」。
- 在選取圍令的正式接觸線上切一點，產生兩支共用切點、各自計算的圍令；原整支退出正式集合，原 DXF 不變。兩段可再次切割，也可按操作相反順序逐次「取消切割」。
- 先確認選取圍令及必要關係目前合法，再用**切割前已提交的禁止點**檢查距離 **>= 300 mm** 與兩段最小長度；通過後才建立子段並完整重驗。任一原有效關係無法安全保留或自動／人工雙路會失效時，整次拒絕。
- 支撐設計分區保留，第一／第二層只切選取的一支；先正式化再切割，兩段初始繼承材料、高程、寬度及背填設定。不增加圖上選點、拖曳、預覽步驟或同步切割。
- 原始來源與子圍令分開識別，切割／取消紀錄隨 Review 保存與續作；Project rows、Solver 搜尋及成果格式維持既有契約。

術語：**原來源**是原 DXF 的完整角色／handles 與幾何證據；**Parent／父段**是本次選取的現存圍令，也可能是先前切出的子段；**子圍令**是本次人工切割產生的正式計算構件；**禁止點**是既有工程關係產生的圍令禁接位置，包含適用的角撐衍生點；**雙路支撐**是兩支共享排列的 Strut，不是第一／第二層圍令。Station 是相對某支圍令起點的沿線距離，必須連同該圍令身分解讀。

## 現況與目標

| 情況 | Before：現況 | After：目標 |
|---|---|---|
| 辨識得到很長的一支圍令 | 可修改線／正式化，沒有切割命令 | 輸入距目前起點的距離，得到兩支獨立圍令 |
| Parent 本身或必要關係尚不合法 | 有顯示線不代表必要關係已成立 | Gate 0 先拒絕並提示修復；無關來源的問題不阻擋合法目標 |
| 同一 DXF 來源產生多段 | 多個流程以角色＋handles 辨識圍令，不能直接複製 | 原來源不變，各子圍令有可持久化的獨立身分 |
| 支撐／斜撐與角撐衍生禁止點 | 材料接頭使用既有 300 mm 避讓 | 人工切口也使用相同禁止點語意與 300 mm 邊界 |
| 切在一組雙路支撐的兩接點之間 | 尚無此操作 | 若使原有效配對失效，拒絕且完整保留原狀 |
| 要分三段或切錯 | 尚無此操作 | 對任一現存段再次切割；最後一次先取消 |
| 暫停／續作與完成匯入 | 保存單一來源人工修改 | 同來源重建後還原切割鏈，只交接最終現存段 |

## 主要流程

1. 在 DXF Review 選取圍令；**Gate 0：Parent Eligibility**，先確認目標身分、正式線／authority、用途／適用高程及必要 Strut／Brace／CornerBrace 關係完整合法，禁止點及雙路保護基準可建立。這是目標局部檢查，不要求全 Review `can_import == true`；目標原有問題須先修復。
2. 開啟「切割圍令」，輸入距該支目前起點的距離（mm）。按「切割」就是提交意圖，不另加採用確認或預覽頁。
3. **Gate 1：Pre-Split Safety**，凍結 mutation 前 committed Parent 的正式線、具來源與所屬圍令身分的禁止點 station、有效雙路及必要關係基準；檢查輸入、兩段長度及 `abs(d-p) >= 300 mm`。失敗不建立子段。**Gate 2：Post-Split Staged Consistency**，前兩關通過才建立子段、重建子段局部 station／所有必要工程關係，逐筆證明原有效關係及雙路安全保留，兩段均合法才一次提交。後建關係不得回頭補前兩關資格。
4. 兩段可分別選取、確認及作為下一次切割目標。支撐原分區不變，另一層圍令不跟著切。
5. 「取消切割」先擷取 committed children 的當前有效關係、禁止點／限制影響及雙路基準，再撤回最後一次切割並驗證恢復父段。不得藉子段關係消失誤判安全，也不回復整個 Review 或撤銷其他來源後來的修改；已失效紀錄仍可在保留當前有效關係的前提下撤回。
6. 暫停、保存與同內容續作保留順序與身分；完成匯入只產生目前現存段及正確連接。不同內容來源的舊切割不自動套用。

## 不變事項

- DXF bytes、來源 handles、圖層用途與座標投影規則不改；不偽造 DXF handle。
- 切割只將原本合法的正式 Parent 分成兩支仍合法的圍令，不用分段修復既有 ambiguity、contact face 或必要連接問題；新／舊關係不能互相替代驗證證據。切前保護 station 與切後 child-local station 各自綁定其構件身分。
- 300 mm 的合法等號、禁止點小數精度、既有高程／有限接觸線與雙路工程資格不放寬。切割不保證每段一定有可購買材料方案。
- 第一／第二層仍是獨立來源用途；設計分區仍屬支撐，不增加圍令分區欄位。
- Solver scoring、權重、候選數、beam width、seed、搜尋階段、Jack／Shim 與材料比例政策不變。
- completed Review 不回開；不提供主畫面切割或第二次 DXF 匯入。

## Why

自動辨識保留完整圍令時，使用者仍可能需要依施工考量把它分成獨立配置單位。以單一距離輸入完成人工切割，可省去回 CAD 改圖重匯，同時維持工程連接與來源追蹤。

## What Changes

### In Scope

- DXF Review 距離輸入、再次切割及全 Review 成功切割紀錄的後做先取消。
- Gate 0 目標局部合法性、Gate 1 committed pre-split 禁止點 300 mm 與長度檢查、Gate 2 staged children／原有效關係及雙路保護；具身分的 station、確認重驗及原子提交。Split／cancel 均不能利用自身消除的關係削弱保護證據。
- 真實原來源與獨立子構件身分、設定初始繼承、既有材料／高程等編輯的身分整合。
- 同內容 cache／disk Resume、來源整組排除／還原、Exact Match、changed-content 安全隔離，以及 Project rows／高程／限制來源的一次映射。
- Review 2 內選用、有自身 format version 的切割資料；Project schema 5／正式 row shape 不升版。缺省舊檔維持原行為。

### Out of Scope

- 圖上選點、CAD 點取切點、拖曳、額外預覽／確認頁、批次／同步兩層切割、留空隙、任意合併及 redo。
- 主畫面／completed Project 切割、Solver 材料裁切或改搜尋政策、切割後自動支撐分區。
- `add-double-waler-shared-layout` 的共享配置規則及其 artifacts；相關正式配對契約若有變動，需另對齊，不推定「雙圍令」等同雙路支撐。
- 泛用 undo framework、重構全部構件來源系統、修改原始 DXF 或舊檔遷移工具。

## Capabilities

### New Capabilities

- `dxf-waler-splitting`：單欄輸入、長度／禁止點、子構件身分、設定與連接、再次切割、逐次取消、原子交易及保存交接。

### Modified Capabilities

- `dxf-source-exclusion-workflow`：明定有可驗證切割血緣的子圍令，以原來源為排除原子範圍，仍維持其他 shared-handle 衝突保護。
- `dxf-double-support-recognition`：exact Waler topology 使用實際子構件身分，切割／取消不得使既有有效配對失效。
- `paused-dxf-review-source-relink`：切割原來源的恢復配對及 Exact Match 保留；changed-content 不自動搬移切割意圖。

## Impact

主要影響 `dxf_import/models.py`、`review_workflow.py`、`dialog.py`、`review_confirmation.py`、`source_exclusion.py`、`support_pairing.py`、`member_elevations.py`、`elevation_context.py`、terminal relation／candidate rebuild、`constraint_sources.py`、`review_recovery*.py`，以及 ProjectService／serializer 的既有 DXF port。新增小型純切割服務及 Waler 身分 helper，範圍限此功能必要的 consumers。

沿用既有 Architecture 分層及 Workflow ownership；擴充 Review 人工決策與衍生身分契約。Domain 長期規則增加「人工切口同樣避讓禁止點」的明確說明，Solver 演算法不變。相關長期文件僅在實作驗證完成後局部更新，本次提案不改寫已成立行為。

## 已確認決策與重新評估條件

產品核心問題已關閉。全 Review LIFO、輸入採有限小數 mm、子段原起終點方向不重排、取消只恢復目標父段並丟棄被撤回子段的專屬修改，列為本提案的具體設計選擇。若需要同步雙圍令、跨內容自動搬移人工切割、放寬雙路資格、改 Solver 或一般合併工具，應另行評估 scope，不能在實作時默默加入。
