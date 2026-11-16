# 分區高程來源與輔助設定保存

## 閱讀導航

- **P0 現在必讀（2 項）**：「實際高程須有唯一來源並與批次歷史分開」「完成匯入與 Project 保存須保留所有適用值」。
- **P1 實作前閱讀**：「選用高程資料須完整驗證並保留舊檔缺值」「構件生命週期須避免遺失或錯誤繼承」；來源恢復沿原 capability 其餘 requirements。
- **P2 需要時再讀**：[格式相容](../project-schema-compatibility/spec.md)、原 source replay／碰撞規格；可先跳過匯出及 Solver 搜尋。
- **分類**：真相來源／身分／原子保存為資料契約，不改幾何容差或 Solver policy。

## MODIFIED Requirements

### Requirement: 實際高程須有唯一來源並與批次歷史分開

v2 一般構件的權威高程 SHALL 是其唯一分區值，托梁的權威高程 SHALL 是其獨立設定值；未指派或來源未設定即未設定，不讀歷史批次值或殘留個別值 fallback。既有三類 Project 高程 map、Review elevation context 及限制來源內高程 SHALL 僅作同次交易產生且可驗證的解析投影，不接受獨立寫入。所有 consumers SHALL 使用共同有效解析語意，保存時須驗證投影一致性，不以舊 snapshot 覆寫。

Live Review 設定由 Review 擁有；完成匯入後 Project SHALL 擁有全部正式設定，含輔助構件身分及型式／高程，不以 completed DXF state 作目前真相。legacy／v1 未轉換前仍以原個別實際值為準，組歷史只回填舊介面，不自動繼承。舊值不得因新程式載入被零或歷史組值覆蓋。

#### Scenario: Main 高程不被歷史蓋回
- **WHEN** Main 已將 A 區或 Beam1 改高程並保存重開，completed Review 仍有舊值
- **THEN** SHALL 使用 Project 現設定，衍生投影與之相符，不搬回舊值

#### Scenario: 同一構件兩份值衝突
- **WHEN** v2 A 區高程 -3500 mm，但保存的 S1 投影或來源高程 -3700 mm
- **THEN** SHALL 在採用／保存前整筆拒絕漂移，不任選某份資料或靜默丟投影

#### Scenario: 個別修改與批次歷史不同
- **WHEN** 尚未轉換的舊模式已保存組歷史 -3.500 m、個別支撐 -3.700 m
- **THEN** SHALL 恢復個別 -3.700，組歷史保持 -3.500，不因開啟／續作蓋回；v2 明確轉換後改由分區來源解析

#### Scenario: 完成後修改不被舊快照蓋回
- **WHEN** Main 透過 v2 分區或舊模式個別入口修改 Waler 高程，保存再開啟
- **THEN** SHALL 取得 Project 當前模式的正式值，不由 completed DXF 歷史覆蓋

### Requirement: 完成匯入與 Project 保存須保留所有適用值

v2 正式匯入 SHALL 使用同一次構件 ID／來源身分 mapping 轉移四類分區歸屬、托梁獨立設定、輔助清冊及各必要衍生高程；不得用顯示 ID、座標、名稱或順序重猜。附加保留既有值並重映新增身分；取代只淘汰被取代的正式設定及投影。Review 暫停、Save／Save As／Load SHALL 保存未完成設定及可靠來源歸屬，無 replay key 或碰撞資料沿原不保存保護；不因新設定清冊豁免。

托梁／角撐完成後 SHALL 由 Project 最小設定清冊承接，既有 DXF snapshot 留作歷史，Main 可改設定但不回開 completed Review。單一 Project 只完成一次 DXF 匯入，不新增第二次匯入或跨批歷史。舊模式原實際高程與本次 DXF state 保存能力維持，不自動轉換。

#### Scenario: 輔助設定往返
- **WHEN** Beam1 關聯兩區、CornerBrace1 歸屬 A，完成匯入後保存並重開
- **THEN** SHALL 恢復唯一身分及設定，Main 可編輯，關聯清單由當前工程事實重建而非手動分區副本

#### Scenario: 附加重新編號與取代
- **WHEN** 新 Review ID 與 Project 撞號，或執行首次取代
- **THEN** SHALL 依同次 mapping 保留／淘汰正確資料，不將新值覆蓋同名舊構件，不再啟動第二次 DXF 匯入

#### Scenario: Append 重新編號
- **WHEN** 既有 Project 已使用 `W1`，新增 Review 的 `W1` 被映射成另一正式 ID
- **THEN** 舊 `W1` 高程 SHALL 保留，新高程 SHALL 對應新 ID，不覆蓋舊 member

#### Scenario: Replace 與另存
- **WHEN** 使用者以另一份 Review Replace，再另存 Project 並重新開啟
- **THEN** 正式高程 SHALL 對應新工程構件，已取代的正式 ID 不殘留舊值，本次角撐／托梁資料 SHALL 保留

#### Scenario: 完成後不再啟動另一份匯入
- **WHEN** Project 已完成 DXF 匯入，使用者嘗試再次匯入或續作
- **THEN** 系統 SHALL 沿用既有 COMPLETED 限制拒絕操作，既有構件及高程不變

#### Scenario: 本次 auxiliary 保存
- **WHEN** v2 完成唯一一次 DXF 匯入並保存重開，含可靠托梁／角撐來源
- **THEN** SHALL 由 Project 輔助身分與新設定恢復並在同窗可維護，DXF state 留作歷史；未轉換舊模式仍保留原 DXF state 資料與入口範圍

### Requirement: 選用高程資料須完整驗證並保留舊檔缺值

舊格式或未轉換模式缺少高程資料 SHALL 仍可在其餘結構驗證通過後開啟，保持未設定、不補零、不猜值、不因顯示 dirty。已存在高程區塊的格式版本、值與引用 SHALL 完整驗證，非法型別／未知版本／無效 ID 整筆拒絕，不能丟區塊後繼續。

v2 SHALL 容許合法未設定的分區／托梁高程並允許保存，但不容許錯誤引用／角色／投影；三類 row shape 不因高程新增必要欄位。新格式設定與輔助資料的版本需求依相容規格。Open／Save 不執行工程驗證或搜尋，不能把舊成果標成已依新高程驗證。

#### Scenario: 未完成 v2 與損壞不同
- **WHEN** v2 分區高程為合法未設定值，另一檔案卻有 float／bool 高程或未知 member reference
- **THEN** 前者 SHALL 可保存／載入並待設定，後者整筆拒絕，兩者都不補零或重算

#### Scenario: 沒有高程的合法 Project
- **WHEN** Project 沒有高程區塊，但其餘內容通過現行驗證
- **THEN** 系統 SHALL 成功開啟並顯示未設定，原 rows／results SHALL 不被補建或重算

#### Scenario: 損壞區塊不是未設定
- **WHEN** 已提供區塊含未知版本、bool／float／非有限值或不存在的正式 member ID
- **THEN** 系統 SHALL 拒絕整筆載入，保留目前 Project、results、DXF state、path 與 dirty

### Requirement: 構件生命週期須避免遺失或錯誤繼承

新 Project SHALL 清除原設定／高程，v2 manual／CAD／全新 DXF 新建一般構件 SHALL 未分區且高程未設定，明確取代新模式的新建預設零；舊模式仍維持原新建零與舊載入／續作不補零的區別。幾何更新 SHALL 保留同身分歸屬／高程，row move 依 ID 同步，不依 row index 或相似幾何繼承。整表／單筆替換、property setters、New／Load、DXF Replace／Append 及 staged transaction SHALL 同步可證明的 member mapping，不能藉替換自動清洗引用。

重新命名 SHALL 原子同步 typed 歸屬、輔助引用、來源投影及既有結果身分，非法／重複 ID 整次拒絕；刪除沿原明確交易解除設定引用與衍生記錄，不能留下未知引用。重用相同顯示 ID 不繼承舊 metadata，v2 仍未設定，舊模式按原新建預設。單純移出分區不等於刪除構件或來源。仍被引用的分區／型式不可單獨刪除；同次先解除／改派才可刪。空區與未用型式可保留。材料定義、各種 Solver／人工成果採用、Save As／純 refresh 等無關交易 SHALL 保留完整設定與高程，不重建或清空 input metadata。

Review 相同來源 replay、changed-content 恢復、人工排除／還原 SHALL 沿既有身分證明及 requires_review 規則，分區設定不取消恢復確認。新辨識來源不得只因顯示編號相同繼承舊歸屬。若存在正式切割子構件身分，SHALL 使用實際子身分，不把共有 handle 當相同構件；切割／取消設定遷移依該功能自己的既定契約，不在本案新增切割。

#### Scenario: 移出與刪除不同
- **WHEN** W1 移出 A 區，之後使用既有明確操作刪除 W1
- **THEN** 移出 SHALL 保留 W1／來源並待設定；刪除才原子解除正式引用，兩者都不遺留非法高程 map

#### Scenario: 來源同名不繼承
- **WHEN** 不同來源新構件顯示與原構件相同編號
- **THEN** SHALL 不取得原分區或托梁設定，舊來源依原恢復流程待處理

#### Scenario: 改名、排序與無關結果採用
- **WHEN** 已分區構件合法改 ID、移動 row，之後採用自動／人工結果或 Save As
- **THEN** 設定／高程 SHALL 跟隨同身分並保留，非法改號不部分搬移；結果採用不修改輸入高程

#### Scenario: Main 修改正式 ID
- **WHEN** 使用者將一個已設高程的正式 member ID 合法改名，隨後保存重開
- **THEN** 原高程 SHALL 跟隨同一 member 到新 ID，舊 ID map entry SHALL 不殘留
- **AND** 非法或重複 ID rename SHALL 保留原 row／metadata，不部分搬移

#### Scenario: 表格移動與明確替換
- **WHEN** Waler／Strut／Brace rows 移動順序，或由已提供明確身分 mapping 的 replace_table／replace_row 交易更新
- **THEN** 高程 SHALL 依已知 member 身分同步，不依目前列序繼承；無法驗證的引用不得藉替換自動清洗

#### Scenario: CAD 更新與新增
- **WHEN** CAD 更新同一支支撐平面端點，之後新增另一支
- **THEN** 原支撐 SHALL 保留其設定／高程；v2 新支撐未分區且高程未設定，舊模式沿原新建零，不從 CAD Z 或鄰支補值

#### Scenario: 刪除後重用代號
- **WHEN** 已設高程的構件刪除後，新構件使用相同顯示 ID
- **THEN** SHALL 不繼承舊身分／metadata；v2 新構件未分區且高程未設定，舊模式按原新建預設

#### Scenario: 無關 transaction 保留資料
- **WHEN** Material Spec staging、Solver result adoption、Save As 或 UI refresh 成功
- **THEN** 既有高程 SHALL 深度相等，失敗時亦不得留下部分新 metadata

#### Scenario: 各種 Solver 結果採用不改工程高程
- **WHEN** 單一支撐、單一圍令、全域圍令 Solver 結果被採用，或支撐／圍令人工結果方案被採用
- **THEN** 三類 input rows／IDs 及工程高程 SHALL 保留，結果更新不得重建或清空高程 metadata

#### Scenario: 舊缺值與真正新建分開
- **WHEN** 載入舊缺高程 Project 後新增 Strut，或明確轉換 v2 後再新增
- **THEN** 舊缺值 SHALL 不補零；未轉換模式新建沿原預設，v2 新建未分區且未設定，不讓 defaults 填滿舊表
