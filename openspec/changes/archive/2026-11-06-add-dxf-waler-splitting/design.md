# 圍令切割設計

## 閱讀導航

- **P0 現在必讀（3 項）**：本頁「方案摘要」、D2「三道 Gate 與切割前禁止點保護」、D4「一次 staged transaction」。先理解合法 Parent、mutation 前證據與 mutation 後結果的分界，不必先讀全部資料結構。
- **P1 實作前閱讀**：幾何／限制讀 D2～D3；再次切割／取消讀 D5；對照 [proposal.md](proposal.md) 的流程與 [切割 spec](specs/dxf-waler-splitting/spec.md) 對應 Requirements。
- **P2 需要時再讀**：保存／恢復讀 D6；來源排除讀 D7；Project／高程／限制來源交接讀 D8；畫面讀 D9。可先跳過原始 envelope 辨識細節、Solver 搜尋及另一個雙圍令共享配置 change。

## 方案摘要

以一份 Review-owned 有序切割紀錄，將目前已合法的正式 Parent 分成兩支仍合法的子段。先評估 target-local eligibility（Gate 0），再凍結 mutation 前 committed facts，完成長度及 300 mm 檢查（Gate 1），通過才建立／重建 staged children 並逐筆保留必要關係及雙路（Gate 2），最後一次提交。切割不是修補 Parent 既有 ambiguity 的工具。

每段有穩定工程身分，原 DXF handles 僅用於追溯及整組來源排除。「取消切割」也先保護當前有效 child dependencies，才撤回最後一筆及其子段自有資料；無關來源問題不作全案 gate，已失效切割仍可安全撤回。

```text
committed Parent --> Gate 0: target-local eligibility
  --> immutable pre-split facts --> Gate 1: length / 300 mm / freshness
  --> Gate 2: create children / rebuild / preserve committed dependencies
  --> one commit --> existing list and preview refresh

latest split record --> immutable committed child protection facts
  --> restore parent inputs / rebuild --> dependency guards --> one commit
```

此設計涉及多個 identity／persistence consumers，符合需要 design artifact 的跨模組條件；不導入新套件或泛用事件框架。

## 決策對照

| 決策 | 對應行為／規格 | 任務組 |
|---|---|---|
| D1 來源／子構件身分 | 切割 spec「原來源與子圍令必須可分別追蹤」；雙路 delta「雙路圍令資格必須區分同源的不同子圍令」 | 1、3 |
| D2 Gate 0／Gate 1、immutable facts 與 station 基準 | 切割 spec「Parent 必須先通過目標局部合法性檢查」「切點必須通過長度與禁止點檢查」「切割前保護事實與切割後工程事實必須分離」「Station 必須綁定量測所屬的圍令」 | 2 |
| D3 Gate 2、設定與下游 | 切割 spec「設定繼承與連接重建必須一致」「切割前保護事實與切割後工程事實必須分離」；雙路 delta「圍令切割與取消不得使有效雙路支撐失效」 | 3 |
| D4 交易 | 切割 spec「切割與取消必須原子提交」 | 4 |
| D5 再切及取消 | 切割 spec「再次切割與取消必須遵守後做先取消」 | 5 |
| D6 保存與恢復 | 切割 spec「切割紀錄必須可安全保存與重建」；來源恢復 delta 全部 | 6 |
| D7 原來源整組排除 | 來源排除 delta 唯一 Requirement | 6 |
| D8 Project 交接 | 切割 spec「完成匯入只交接目前現存段」 | 7 |
| D9 單欄 UI | 切割 spec「單一距離輸入切割正式圍令」 | 8 |

## 背景與現有證據（Context）

動機與範圍見 proposal，不在此重述。已檢查的現有 seams：

- `models.Waler` 為 immutable，含真實 `source_handles`、正式線 authority 及材料／寬度；`GeometryTolerances.minimum_component_length_mm` 預設 100 mm。最短材料 1000 mm 不是同一概念。
- `source_exclusion.canonical_source_identity()` 是 role＋normalized handles。`_unique_member_for_override()` 要求 exact source 唯一；直接複製 Waler 會讓 replay 失配。`capture_manual_overrides()` 也會保存碰撞，不能藉改 display ID 解決。
- `review_confirmation_identity()`、Workflow 的 ReviewItem lookup，以及 `member_elevations.elevation_identity()` 大多沿用 source key。它們必須能辨識子段；raw handle 追溯不能兼任工程唯一性。
- `waler_contact_face` 的 canonical contact lines、terminal evidence 及 `models.StrutTerminalTopology` 目前以 Waler handles 表示關係；`support_pairing._qualify_waler_topology()` 比較完整 canonical Waler pair。只改 `from_waler`／`to_waler` 顯示 ID 會留下舊 source evidence，造成假合法。
- `WalerInputBuilder._build_prepared()` 從有效 Strut／Brace 關係投影禁止點，含 `position - before`／`position + after` 角撐偏移。`domain.waler_connection_station()` 保留現行有限投影及整數 station；既有禁接點偏移後的小數不能再取整。`wales.Config.joint_clearance_to_support` 預設 300，evaluator 使用嚴格 `<`。
- `plan_waler_engineering_line_repair()` 已提供 revision／fingerprint 綁定、world／local projection、problem／confirmation staging 模式。新功能沿用該交易風格，不另建全案 session owner。
- `_recognize_staged()` 現有流程為 recognition、manual replay、double-support／elevation revalidation；切割須插入明確且統一的 replay 階段，不能由 Dialog 修補清單。
- `DXFImportResult.to_project_rows()` 與 `ProjectService.stage_dxf_apply()` 以同次 ID mapping 交接 rows、高程及限制來源；Waler XY 會正規化到整數 mm。Project provenance 不應侵入 Solver rows。
- 測試已有 `test_waler_forbidden_points.py`、`test_dxf_waler_engineering_line_repair.py`、`test_dxf_review_confirmation.py`、`test_dxf_member_elevations.py`、`test_dxf_manual_double_support.py`、`test_dxf_review_recovery.py` 及 DXF／Application boundary tests，可接上實際生命週期驗證。

工作區已有未提交修改，實作須以目前檔案為基準；不能 reset、覆寫其他 changes 或順便同步 main specs。本次只新增本 change artifacts。

## 設計目標與邊界（Goals / Non-Goals）

- 以少量 typed data 與 pure operations 表達來源／子段及可逆切割，維持原 handles 真實性。
- 新切割／取消不呼叫 Solver、不要求全案 Project 計算準備完成；只要求目標必要工程事實完整。
- 延續既有純辨識、Workflow、Presentation 依賴方向；不把人工 lineage 判斷塞入自動 envelope 辨識。
- 不建立通用 undo／command bus，不把整個 Review snapshot 持久化作取消工具，不調整其他角色的身份策略。

## 設計決策（Decisions）

### D1：真實來源與工程構件分開識別

新增只針對 Waler 的 typed subject helper（建議 `dxf_import/waler_identity.py`），與小型切割資料型別；自動辨識／純幾何層僅依賴 data，不依賴 Workflow。

- **RootSourceKey**：沿用既有 `waler:<normalized handles>`；用途為原始來源追溯、保護、排除及 root recovery。綁定原來源 role／usage／fingerprint，不以材料或 display ID 推定。
- **WalerSubjectKey**：未切割者仍回傳舊 source key；子段使用 `root key + persisted node id` 的 typed key。Node ID 只在 Gate 0／Gate 1 通過、Gate 2 建立 children 時配置 opaque UUID，成功時保存；不能用目前序號、線段長度、座標 hash 或 display ID 生成。重播使用已保存 ID；撤回後重新切割配置新 ID，避免舊確認重用。
- `Waler`、`ReviewItem` 及必要的 canonical terminal facts 增加 optional child-subject metadata，未切割預設缺省。`source_handles` 保留真正 handles；不要把 subject key 塞進 handle tuple。
- Child key 的 canonical string 可用 `json.dumps([root_source_key, "split", node_id], separators=(",", ":"))`；完整形狀由 typed parser 驗證。字串只是 wire key，不以字串前綴猜合法 lineage。
- `canonical_source_identity()` 繼續表示原來源，不在全 repository 偷換語意。新增 `waler_subject_identity()` 供需要區分工程構件的 consumers 使用。

必須逐一接上：confirmation lookup／signature、ReviewItem selection、問題歸屬、Waler material／geometry override、contact review、Strut terminal topology、Brace terminal relation／baseline、CornerBrace target reference、elevation subject 與 Project→DXF binding。Source exclusion、source protection 與原 DXF preview 仍用 RootSourceKey。Source-only 訊息可以標示涉及整組；不能只憑 handle intersection 將其中一段的問題宣稱為另一段已解決。

Terminal DTO 增加 optional subject reference 並保留原 provenance handles；未切割 pure recognition adapter 供應舊 key，人工子段 adapter 供應 child key。所有 topology 比較走 typed effective Waler subject，非空 child key 若不能解析須拒絕，不 fallback 回 shared handles。

**不採用**：複製原 Waler 只改 ID（來源碰撞）；按 DXF 圖元分配 handles（切口可能穿越同一 LINE／INSERT／HATCH）；合成 fake handles（破壞追溯）；全角色 identity 重構（超出範圍）。

### D2：三道 Gate 與切割前禁止點保護

新增 `dxf_import/waler_split.py` 純 assessment／planner，不讀 Tk／檔案／Importer。Workflow 提供 mutation 前 committed snapshot，pure operations 回傳資格及保護證據；不得先作 parent replacement 或呼叫 terminal rebuild 來決定切前合法性。Runtime 順序固定如下，與程式函式的開發順序無關。

#### Gate 0：Parent Eligibility

`ParentEligibilityAssessment` 依 committed facts 證明：目前 Parent subject 唯一、active 且 lineage／真實來源可保存；可靠有限 contact line 與 automatic／manual authority 已成立；用途／層別及適用高程合法，沒有目標 unresolved／ambiguous 或 integrity problem；必要 Strut／Brace／CornerBrace 的 terminal identity、finite intersection 及 formal contact relationship 完整，禁止點與相關有效雙路 baseline 可完整取得。

必要範圍從 committed structured terminal／constraint references 與 competitors 建立，包含明確涉及目標的未解決 evidence，不只遍歷合法 edge。不能以未解析 edge 被過濾後空集合代表合法，也不以最近幾何、shared handles 或同 root sibling 擴張相依；無法唯一歸屬的必要 evidence 是可定位的局部 integrity failure。

不讀全案 `can_import` 授予／拒絕資格；其他 root 的 blockers、無關角撐 error、材料未確認或本來無關失效 manual pair 不妨礙合法目標。這不是材料搜尋／採購 gate，也不要求先人工確認或把合法空白材料備援判非法；但目前契約要求的高程／正式關係缺失須先修復。Formal 旗標及顯示線都不能獨自代表 Gate 0 通過。

#### 兩份 typed facts 及其 authority

| 暫時資料 | 必要內容 | 權限與用途 |
|---|---|---|
| `PreSplitProtectionFacts` | Parent subject／root lineage、committed formal line／起點／方向／length、eligibility evidence、每個禁止點的 parent-station reference 及 source member／relationship identity、必要有效關係、有效雙路 baseline、revision／fingerprint／Parent input／forbidden evidence／history signatures | authority 僅來自 mutation 前 committed Review；immutable，供 Gate 0／Gate 1 與 Gate 2 對照；stage 不能回寫 |
| `PostSplitStagedFacts` | 兩個 child subjects／lines、具 child reference 的 local stations／relations／forbidden points、重建 terminal／雙路／association／constraints、設定／高程、problems／ReviewItems／confirmation projection | 只能在 Gate 2 建立，用於 staged consistency 及提交結果；不能補足 Gate 0／Gate 1 |

這兩份資料都是本次 plan 的 runtime proof，不加入 `waler_splits` wire shape、不提升版本，也不把保存的舊 assessment 當當前權威。對應簽章要包含實際必要 facts／subject refs，不能只 hash diagnostic code、display ID 或裸 station。

#### Gate 1：Pre-Split Safety

Gate 0 成功後凍結前述 snapshot，先檢查距離／兩段長度、committed forbidden points、有效雙路保護集合及 plan freshness；本階段不得建立 child subject、替換父段、重派 terminal、移除 old relation、重建 relationships 或清除 candidates。

令 A、B 為 frozen committed Parent WCS 正式線、`L = hypot(B-A)`。Gate 1 驗 finite／非 bool／`0<d<L` 與兩段 `>= minimum_component_length_mm`，不先 round d；`abs(d-p) >= 300` 只比較同 Parent reference 的 d 與 p。通過後才在 Gate 2 用 `P = A + (d/L)*(B-A)` 建兩段，共用同一 P 值、保持 A→P、P→B 方向。Local projection 最後套用，不反算來源。

以一個小型 Domain 純 helper（建議 `domain/waler_constraints.py`）共用已資格化接點的 station＋角撐偏移組合及 `abs(d-p) >= clearance`。Application builder 與 DXF adapter 各自負責原有高程／formal relation 資格；helper 不懂 Review 或 Project rows。`waler_connection_station()` 的現有有限投影與 rounding 不變，既存 `position +/- offset` 之後的 float 不再 round，包含原契約允許的線段外衍生點。

300 mm 使用單一具名預設常數 `WALER_JOINT_CLEARANCE_MM`；`wales.Config` 預設引用該常數，evaluator 及切割使用相同 Domain 純 clearance predicate。Evaluator 只作等價委派，仍傳入 cfg 值，保留 cfg 自有參數能力、問題次數與所有 scoring 行為。此為局部共用硬規則，不改 Solver policy；需跑現有 Waler evaluator／forbidden-point regressions。DXF 不直接 import Algorithms，也不以 `WalerInputBuilder.build_all()` 的全案 gate 作切割入口。

DXF adapter 必須先從 committed canonical Strut／formal Brace／CornerBrace constraints 及有效高程取得完整 Parent stations，包含每點來源關係 identity、既有其他有效衍生點及線段外合法偏移。這一份是 pre-split protection facts；不從建立 children 後的 result 重新決定哪些切前點應存在。必要事實無法資格化時，Gate 0 回報「請先處理連接／禁止點問題」，不能吞錯回空清單。

反例：p=10000、d=10100，Gate 1 必須以 100 mm 拒絕，完全不進 child creation。即使假設 stage 會讓該 Strut 丟 target，該假設也不能刪 p。若 Gate 1 已通過而 Gate 2 才發現舊有效 edge 消失／改指其他 Waler，須以原 snapshot 比對而拒絕，不將新 relation 反向補成 Parent 合法。Pre facts 只能在 committed state／target／相依 signatures 已改變而 stale 時整批失效，不能局部更新成新 stage 值。

#### Parent／root 與 child-local station

引入功能等價於 `WalerStationRef(subject_key, formal_line_signature, station_mm)` 的 typed reference；禁止點另帶 source member／relationship identity。相同 root handles 不等於相同 station basis。本次 Parent 可能是先前 child：Gate 1 只使用該支當前起點／方向，root station 若要參照必須帶原 root reference，不能覆蓋 Parent reference。

例如 root／Parent 長 20000、cut=8000、p=12000：Gate 1 在同 Parent basis 比較 8000 與 12000；Gate 2 將該有效 relation 對應至後段並建立 child reference 的 4000。再切該 child 的 d=4100，必須和其 committed 4000 比較，不能和祖先 12000 比較。同向且線未另改時可用 p-d 解釋；實際重建仍依正式有限線投影與證據轉接，不用裸數字相減猜 subject。

數值接受條件：6000 對 5700.4 為 299.6，拒絕；6000 對 5700／6300 恰 300，通過。插值數值精度不能轉成工程放寬。Project 正規化前再作現存切口與禁止點 proof 的一致性檢查；若整數 XY 投影會造成新的不合法距離，交接拒絕並定位原因，不 clip 或 round 禁止點讓它通過。

### D3：只在正式線分段，完整重建實際子段關係

本節是 Gate 2（Post-Split Staged Consistency），只有 Gate 0／Gate 1 全通過才執行。接受已通過目標局部合法性的 automatic formal 及 `manual_repair` formal；不是先切出線再證明 Parent 合法。切割不建立新的 contact-face authority，也不重新選外緣。原正式化規格的「正式化本身不拆來源」維持，只有新切割命令建立 lineage。

初始 child input 複製 Gate 0 合法父段 material selection／source、width facts、採用背填／寬度、contact authority 及有效實際高程；目前必要高程缺省不允許新切割，既有失效／缺值紀錄仍可安全保存與取消。人工採用線按目前已調整的正式線切開。把「已調整正式線」與「調整前 baseline＋輸入」清楚區分：由現有 contact baseline 的同一參數區間取得各段 baseline，不將位移後線當成下一次位移前線。不得在 Resume 再套一次背填。

對需要重建的關係使用現有 pure canonical-line terminal core，adapter 提供目前有限 child lines 及 D1 subject；不回自動 outer-face selection。重新建立：

1. Strut／Brace 的唯一 child target 及帶 D2 station reference 的 structured terminal facts；新切割不改原 member 實體 geometry。逐筆將 pre-split 必要有效 relation 對應到正確 child，不以 stage 剩下的 edges 決定保護範圍。任何必要連接消失／歧義、改指其他 Waler 或 finite intersection 不成立即拒絕。
2. Formal Brace baseline 的 Waler subject references，幾何基準保持同一物理線；後續尺寸編輯仍走既有剛體規則。
3. CornerBrace 的 actual Waler target、有限站位與既有工程限制；既有人工 reference 有可證明唯一 child 時才轉接，無法證明則拒絕新切割，不猜另一支。
4. Column／Beam association 及角撐 contribution 使用同次當前 result；未受影響來源仍保留自己的 facts。
5. Pre-split snapshot 保存操作前完整 valid auto／manual source-pair 集合、origin、有效 topology 的 exact Waler subjects 及 SharedLayoutGroup／正式共享效果。Gate 2 以有證據的 Parent→child 對應證明兩 lane 都轉到正確 child，再比較 source pair／partner／origin／共享語意；不能只比 candidate／display ID 或因 source pair 字串一樣就忽略錯誤 child。任一丟失、換 partner／來源、錯 child 或共享效果消失即拒絕。兩 lane 都安全轉到同一 child、數值表示／runtime group ID 變更但正式共享語意保持時可通過。既有失效 manual 留原問題，不當作全案切割 gate。
6. ReviewItems／diagnostics／confirmation signatures；新 children 初始未確認。其他仍具相同有效簽章者保留。恢復父段也不從 snapshot 恢復舊確認。

兩個 children 的正式線、設定／高程及必要關係都要合法，不能只保留成功的一段或用「Parent 原本合法／300 mm 已通過」跳過 Gate 2。新建立 current relation 可供 Gate 2 檢查，但不能反向補缺失的 Gate 0／Gate 1 證據；一個舊依賴消失後新增其他 edge 不代表保留成功。這一規則不要求全面禁止所有新 current relations，只禁止把新關係當切割前合法性的證明。Gate 2 對 post-split forbidden points 另檢查實際新切口在各 child 上的端點 reference 是否保持 300 mm，包括新增 current 限制；不把其他原有外端點當切口。此後置檢查不能替換／縮小 pre-split 檢查，兩者都要通過。

支撐 design assignments 綁 Strut source，原值保留；不從新 Waler identities 重新分區。第一／第二層屬來源用途，沿 root 繼承，無 sibling 跨層同步。

既有逐段材料、高程、正式線及尺寸修改必須接上 child key；不新增編輯 UI。每次工程修改後重驗全部受影響的現存 cut boundary：既有命令若允許提交完整但有工程 blocker 的 state，保留修改及切割意圖並阻止 Complete；若屬 mutation integrity failure，依原契約整筆拒絕。不得把每次人工正式化當成重新切割，也不得以舊 root geometry 覆蓋現存 child。

### D4：一次 staged transaction，UI 不承擔驗證

Workflow 增加 `plan_waler_split()`／`commit_waler_split()` 及對應 cancel-last commands；這是內部 planning，使用者仍只有按一次「切割」。新切割 plan 帶 `ParentEligibilityAssessment`、immutable `PreSplitProtectionFacts`、`PostSplitStagedFacts`、Parent input／forbidden-point evidence／有效雙路 baseline signatures、revision／fingerprint／target subject／history signature 與一次性 token。Cancel plan 帶 D5 的 pre-cancel facts 及 restored-parent consistency，不能重用 split snapshot 當取消前事實。

先依 committed snapshot 完成 Gate 0／Gate 1，之後才在 Workflow 隔離副本執行 Gate 2／D3，建立 world_result、local result、MemberElevations 副本、problems、ReviewItems、valid confirmations、CandidatePointStore、切割 state 及 UI-neutral mutation effects。所有可能失敗的建立均在 live swap 前完成。Commit 重驗全部 pre baseline／實際必要相依簽章及單次 token；stale 就整批重新規劃，不從 stage 回寫 snapshot 或重新挑選部分保護點。成功只 plain reference／scalar swap、一次 revision increment；同 callback 重送不重複 commit。例外按既有交易模式 rollback 完整 state。

沿用 `require_no_pending_source_exclusions()`。開窗 selection 可變但 target 綁死；revision 改變要求重開。取消／數字錯誤只保留輸入視窗及錯誤原因，不先移除父段。UI projection 成功後選中新增前段／恢復父段，保留 viewport，既有 renderer 顯示所有現存段；UI 不能更改 lineage、工程規則或只刪 Treeview 充當 commit。

### D5：有序切割資料與局部 LIFO 還原

新增 typed `WalerSplitState`，由 Workflow 單一擁有。資料包括：

| 資料 | 意義與限制 |
|---|---|
| operations | 全 Review 成功切割的有序 tuple；operation ID、來源 fingerprint、root key、target subject、兩個 child node IDs、距離、parent input reference |
| root evidence | 同 root 原始辨識幾何／用途及原 SourceGeometry 證據引用，供 recovery 比對；不是可編輯工程線 |
| node inputs | 該節點自有人工線／材料／接觸尺寸等輸入及其版本；在節點被切割時凍結其切前狀態，葉節點可由既有命令更新 |
| parent elevation reference | 指向 MemberElevations 保存的切前父段紀錄；不在 split block 另存第二份當前高程 |

存活工程段由 operations 的 parent→children 替換及目前 leaf inputs 派生，lineage 不按畫面排序建立。再切任何葉節點均追加一筆，不能再切隱藏父節點。Replay 每筆前先恢復該次 target 的已保存自有輸入，再切割，避免先前 child 材料／線修改在後續切割前消失；最後套用目前葉節點的最新自有輸入。

取消 pop 最後一筆，移除其兩個孩子及它們的專屬最新輸入、啟用已凍結父段 input／elevation，保留所有其他來源及其他現存段的最新編輯。全域順序保證欲取消的兩個孩子沒有尚未撤回的後代。只有該功能的成功 split 加入 operations；selection、其他編輯與失敗嘗試不入 stack。取消完成後不保留 redo 分支。

Pop 前建立 immutable `PreCancelProtectionFacts`：committed child subjects／formal lines／station refs、當前有效 child relations、完整 valid double-support 集合及 origin／共享語意、constraint／forbidden implications 與 other-source dependencies、revision／fingerprint／history／input／evidence signatures。先保護，再建立 restored-parent stage。逐筆以有效 child reference 證明可安全轉接 frozen Parent；Parent 的舊 proof 不能取代當前 child evidence，也不能先丟 children 及其 edges 再宣稱沒有需要保護的依賴。

取消後以目前其他來源重建有限關係／station／限制並完整比對有效雙路；任何當前有效必要 dependency 消失、改指錯 subject 或無唯一合法 Parent target 即整筆拒絕。允許丟棄的是被撤回 child 的自有人工輸入，不是其他來源當前合法工程權益。取消移除的是切口，故不對已移除位置重新施加 300 mm；其餘現存切口仍重驗。取消也不要求 children 先通過「新切割 Parent Gate 0」，否則原切割後來變失效就無法修復；只保護目前真正有效關係，原失效資料不能被自動當有效復活。

已排除 root 的取消只修改 dormant 意圖；不解除 exclusion。被 changed-content 隔離的紀錄也可依同一最後順序取消，不啟用舊 child。若沒有紀錄，command no-op／停用。

**不採用**：保存整個 Review 快照回復（會丟其他修改）；任選兩段合併（要另外解決設定衝突、連接與工程規則）；每個 root 獨立任意 undo（不符合已選擇的全 Review 後做先取消）。

### D6：Review 選用 v1 資料與單一路徑 replay

在 Review 2 增加選用 `waler_splits`、自身 `format_version: 1`，保存 D5 的最小意圖／自有輸入，Project schema 5、row shape 不變。沒有區塊＝空 state，舊 serializer／舊確認 key／其他角色預設不變。版本為 bool、未知版本、非有限值、重複 ID、未知父引用、循環、錯誤 fingerprint／source 使用、操作次序或不可能的血緣在寫入前驗證；提供但非法不能 drop 成缺省。Completed Open／Save 僅結構檢查，不重播。

`capture_manual_overrides()` 不再把切割 children 捕捉為多筆 root override；它們由 split node inputs 保存。Root 的既有 source-bound override 在切割期間仍保存於 root input 歷史，以供取消／重建。材料／geometry／contact 的目前人工值只有一份 authoritative node input；`world_result` 是其工程投影，不成為第二套可任意保存的 truth。

高程仍由 `MemberElevations` 擁有並放既有 `center_elevations`；child identity 用 D1 key，`source_identity` 保持 root key，parent record 切割期間 dormant。新切割從 Gate 0 合法父 record 建兩筆 children；必要實際值缺失時先拒絕，不用 group history 補值。既有缺值／失效記錄不丟棄，保留阻擋及可安全取消途徑。切割紀錄只保存 parent record reference，不能保存另一份 current child 值。`elevation_subjects()`／`ElevationContext`／binding resolver 不得將兩筆合法 child records 判成 root collision 或同一 owner。無有效 lineage 的重複來源仍依原安全規則拒絕。

統一 cache／disk／exclusion restore 的重播次序：

1. 驗證 fingerprint 與記錄結構；由原 SourceGeometry／用途及 root 高程資格辨識一次 automatic baseline。
2. Replay root 材料、人工正式線及 baseline-WCS／接觸尺寸，建立與保存時同一 root baseline。
3. 依 operations 重播每次 target 的保存 input 與切割。每筆以已驗證的 replay-prefix state 作該步 pre-mutation baseline，依 Gate 0→Gate 1→Gate 2 先保護再建立 children，使用原 persisted keys；它不是沿用保存的 proof，也不能用後面 children／後置 repair 回補此前欠缺的資格。恢復 child 高程及葉節點最新人工輸入，逐步重建相關有限工程關係；依賴 child 的其他人工決策只可在 child 已建立後重播。Live 新切割的 authority 仍只能來自命令前 committed Review。
4. 延續既有 CornerBrace dependency pass、雙路／高程與所有衍生關係重驗，再建立問題、確認、候選及 local projection。

以上次序須作成 Workflow 共用 stage adapter，不各自從 Dialog／Resume／排除流程再寫一套。Root 及 hidden parent 不可被一般「從目前 members capture」漏掉。Same-fingerprint 但必要工程事實改變導致切割無法重播時，保留完整意圖及可定位 blocker；不能靜默省略某筆或只恢復部分後允許 Complete。失敗節點不產生正式子段，其後代維持 pending；其他無相依 roots 仍可顯示目前有效結果。

Changed-content recovery 的 critical matching 先把有 lineage 的 saved Waler children 投影成唯一 root evidence，再走原 matching 規則，不令 N 個人工段競爭同一 raw candidate。這只修正匹配單位，不放寬容差、唯一性或候選不重用。不同 fingerprint 一律不自動套舊 split，exact root 可處理者 requires_review，失去 exact root／僅幾何重配者 disabled。舊 node inputs、高程、確認與 child refs 不轉移至 candidate root；舊紀錄保留原 fingerprint，只供檢視／取消。Recovery 接受仍走原摘要及原子採用。

Exact Match Relink 只替換 path；不執行以上重播、不新增確認失效。真正 Resume 時才使用同一 adapter。另存需包含切割 intent 與高程所有者的互相引用驗證，保存失敗不改正式檔、backup、managed DXF 或 dirty。

### D7：來源排除以 root 為原子範圍

有合法 D1 lineage 的 children 才視為一個 source-atomic Waler assembly。標記任一 child 產生一筆 RootSourceKey pending，明示「排除原來源及全部切割段」，所有 siblings 顯示相同 pending style。此為使用者明確選中該來源的整組操作，不自動擴張到其他 roots 或另一層。

共用 handles 的合法 lineage 是 `shared_handle_conflicts()` 的具名例外；不能對一般同 handles Waler 放寬。提交仍恰好一次完整 recognition，D6 於 root 排除期間不啟用 children，但保存 dormant input／elevation／operation 順序；還原走 D6。與 paired Joist 的原子來源規則並存，不更動 Beam confirmation grouping。

Source protection 把 root lineage／saved input 存在事實納入既有保護投影，避免已有人工切割的來源在 loose-LINE／block suppression 階段被消除。證據保護不讀子段材料或高程值去改辨識政策。

### D8：Project 使用既有 rows 與同次 mapping

只將 active leaves 放入 `DXFImportResult.walers` 正式集合，hidden parent 保留於 lineage history／source catalogue，不能被 `to_project_rows()` 重新列入。每個 leaf 有唯一 runtime ID；`to_project_rows_with_mapping()` 提供完整 member→Project ID mapping，來源 subject→runtime ID→正式 ID 的關係由 DXF port 提供，不在 Application 猜 handles。

`project_elevation_values()`、`constraint_sources.project_constraint_sources()` 及 `engineering_dxf_binding.py` 消費同一 mapping；同 root 的 children 必須各自綁定，不能維持 source 唯一的一對一假設。`ProjectService.stage_dxf_apply()` 原子交接 rows、高程、限制與 Review state，不新增 Solver 欄位。Append 既有正式 IDs 撞號仍走原配置規則，所有 child refs 同次改號。

新增切口檢查只使用私有局部工程投影，共用 Domain 禁止點組合；不能為切割而把不完整 Review 塞入公開 full-project validation。正式 Complete 仍通過原全案 gate，且須檢查全部 active cut proof 與整數 XY 正規化的一致性。圍令各段可分別進既有 single／global Waler 流程；RC 沿原排除搜尋政策。Open／Save 及 export 不從 lineage 再生 rows，不重新計算成果。

### D9：維持單欄視窗及既有刷新

Dialog 只收距離字串與發送 Workflow command。建議一個小 Toplevel，沿現有 Tk／ttk 注入模式；若獨立 UI 模組，Tkinter import 仍遵守現有 boundary。readonly 目標／起點座標／長度不是新設定欄位，不加候選清單或操作紀錄視窗。

入口及命令使用 Workflow／pure `ParentEligibilityAssessment` 的可用性與白話原因，不自行用 `can_import`、顏色或 formal 旗標算合法性。Parent 局部不合法提示先處理正式化／terminal ambiguity／必要高程／禁止點來源；無關 blocker 不停用合法目標。開窗後 eligibility 或其必要 evidence 改變須 stale 拒絕，不讓 UI 重抓一批較少的禁止點繼續送舊命令。

「取消切割」位於修改工具，動作對全 Review 最後成功紀錄；可在標籤／tooltip 唯讀指出將恢復的父段，避免目前 selection 被誤當取消目標。不額外選擇合併範圍。取消小視窗等於放棄輸入，與此成功紀錄取消命令分開。

既有 Preview renderer／list 更新沿 committed snapshot，source outline 保持原圖、工程層顯示現存段。保留 viewport、以目前 generation 重建 hit index；selection 用 child subject，切點附近不得因同 handles 固定選第一段。這只讓正常選取支援新構件，並非新增圖面切點功能。

## Architecture Alignment

沿用既有 Architecture，而非改變 layer 方向：

| 層／owner | 本次責任 | 不承擔 |
|---|---|---|
| Domain | 純禁止點組合／共用 clearance predicate 與具名 300 mm 預設 | DXF lineage、Tk、檔案 |
| DXF models／pure operations | Waler subject、切割與還原候選、有限線關係 adapters | Live state commit、UI、磁碟 |
| DXFReviewWorkflow | 切割 state 單一 owner、stage／commit、replay／guard | Widget／renderer 操作 |
| MemberElevations | 真實高程及 dormant parent／active child assignments | 第二份 split-owned current 高程 |
| Application／DXF port | 正式 mapping、rows／metadata 原子採用 | 根據 raw handles 猜 child、回開 completed Review |
| Infrastructure | 切割 payload 結構驗證及既有原子保存 | 工程 replay／Solver 搜尋 |
| Presentation | 距離輸入、原因顯示、正常 selection／refresh | 300 mm、pair 資格、lineage 判斷 |

依賴維持 Presentation → Workflow → Pure operations／Models／Domain；Application 依 port 交接。Recognizer 不依賴 Workflow，Workflow 不依賴 Dialog／Preview；Domain／Algorithms 不依賴 DXF。`dxf_import.__init__` 不新增 private helpers exports。若僅需共用 Domain 規則，Algorithms 只向 Domain 依賴。

## 風險與取捨（Risks / Trade-offs）

- [來源 key 在多處被當構件 key] → D1 消費者清單逐一整合，加同 handles／不同 child 的真實生命週期測試，不能只測 planner。
- [切後重建讓保護 edge／禁止點消失] → D2 Gate 0／Gate 1 凍結 committed facts 後才 child creation，D3／D5 逐筆對照 before dependencies，post facts 不能覆寫 pre facts。
- [全案 blocker 誤封鎖／局部 ambiguity 漏查] → Gate 0 依 exact target evidence closure 評估，不讀 `can_import`；未解決必要 evidence 不能先過濾掉。
- [Parent／root station 與 child-local station 混用] → D2 typed subject＋line basis，測 12000→4000 及再次切割 4100 對 4000 的 100 mm 拒絕。
- [切割後再編輯／取消會丟錯資料] → D5 僅還原目標父段自有輸入，其他來源保持最新；確認永遠重驗，child 專屬編輯隨取消撤回。
- [角撐禁止點漏算／小數取整] → D2 與 builder 共用純組合，測 299.6／300 等號及 before／after 方向。
- [尺寸 replay 重複位移] → D3、D6 分清 baseline 與 adopted line，測先調尺寸再切、先切再編輯及 disk Resume 等價。
- [原有效雙路變失效但仍提交] → 比較完整有效 source-pair 集合與來源／共享結果，不只看局部候選 ID。
- [子段無材料解] → 只驗既有最小構件長度，材料可行性留既有 Solver；UI 不宣稱切割成功等於可配置。
- [Project 整數 XY 與 WCS 切口有小差異] → D2／D8 完成交接前 proof 一致性檢查，保持既有 rows 精度，出錯清楚拒絕。
- [另一個雙圍令 change 稍後改變規則] → 本案不建立同步切割；實作前僅核對新增的正式配對契約，若需改產品行為回提案，不修改另一 change。

## 相容與交付步驟（Migration Plan）

1. 新版讀舊 Review：缺 `waler_splits` 走原流程，uncut keys 不改；不自動標 dirty、不建立切割意圖。
2. 新版保存：Review 2 內 optional format v1 切割資料及原高程 owner；先完整互相引用驗證，再沿既有 staged save／atomic replace。無 Project schema migration。
3. 新資料的舊版可讀性不作保證，不能為相容舊版而丟棄切割。部署回退需使用保留的切割前專案備份，不能拿不懂欄位的舊版覆存新資料。
4. 實作完成依任務跑 focused → lifecycle → boundaries／Waler regression → final regression，完成 OpenSpec verify 後才更新相應長期 truth 及考慮 archive。

## 尚待實作時確認的細節

沒有尚未關閉的產品問題。型別／helper 檔名及 readonly 文案可在不改行為、資料形狀與驗證條件下微調；若發現所列 key consumers 無法在既有 seam 安全整合，須先更新本 design／spec，不以複製 handles 或放寬工程資格繞過。
