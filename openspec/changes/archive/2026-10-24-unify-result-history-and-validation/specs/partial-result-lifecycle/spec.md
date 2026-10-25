# 成果目前狀態與執行生命週期

## 閱讀導航

- **P0 現在必讀**：「單支布局與整體判定分開」「缺失支撐不使其餘布局消失」「所有畫面及輸出使用同一成果狀態」。
- **P1 實作前閱讀**：兩類 runtime Requirements 與時間規則；design D2、D4、D6，tasks 第 2～4 組。
- **P2 需要時再讀**：保留主規格的逐支來源與模態序列化；可先跳過舊的清除布局與歷史 verdict 展示語意。

## MODIFIED Requirements

### Requirement: 單支布局與整體判定分開

系統 SHALL 分開表達每個保存方案的目前單支合法性、目前勾選範圍完整性、組合工程檢核與搜尋來源。輸入實質修改後各方案與組合待驗證；只改勾選後組合待驗證，單支目前判定不因此變動。只保留最新驗證與原因，不建立可回看的歷次 verdict；原搜尋分數／批次不得當成目前合法性或目前最優的證明。純改名只轉移引用不重驗。

#### Scenario: 改目標區域
- **WHEN** 只修改 TargetJackRegions
- **THEN** SHALL 保留排列並標待驗證，下一次工程驗證不把 target mismatch 升級成人工 hard constraint

#### Scenario: 工程與搜尋效果不同
- **WHEN** 只改 TargetJackRegions，完整布局仍存在且局部工程與跨支撐比較輸入均未變
- **THEN** SHALL 保留所有排列，輸入變更先待驗證；再次工程檢查不將搜尋 targets 當人工硬限制，不沿用舊搜尋結論。

#### Scenario: 全部布局仍在但幾何比較改變
- **WHEN** 支撐平移／轉動沒有改變局部工程輸入，但改變分區比較 frame 或投影位置
- **THEN** SHALL 保留布局與勾選、標待驗證，不顯示舊跨構件距離或用零距離代替未知。

### Requirement: 缺失支撐不使其餘布局消失

沒有勾選方案的正式成員 SHALL 顯示未完成；其餘歷史、選用、材料及輸出保留。按完整 Project 幾何建立鄰接，不跨過仍存在但未完成的 B 比較 A／C。分區變動 SHALL 以目前 membership 顯示方案，保留批次原來源與排列，但整份驗證標待更新。未分區的單支仍可保留，整區判定顯示無法完成。刪除構件後移除其歷史；其餘成員以新的正式成員集合於下一次驗證建立鄰接，不把已刪構件永遠當缺口。

#### Scenario: B 仍存在但未勾
- **WHEN** A／B／C 同區且 B 未勾
- **THEN** SHALL 標 B 未完成、A–B／B–C 未完成，不檢查 A–C

#### Scenario: B 真正刪除
- **WHEN** B 已從工程資料與歷史刪除
- **THEN** SHALL 標待驗證；下次按目前正式幾何重建鄰接，不留下 B 的幽靈方案或缺失引用

#### Scenario: S2 清除後保留 S1 與 S3
- **WHEN** S1／S2／S3 同區，S2 仍存在但沒有勾選方案
- **THEN** SHALL 標 S2 未完成及兩側 boundary 未完成，保留 S1／S3 方案與選用，不 bridge S1–S3。

#### Scenario: 只改 Zoning
- **WHEN** S1 從 Z1 改 Z2 或改為未分區，其局部工程及共同布局契約未變
- **THEN** SHALL 保留方案、人工來源與勾選，顯示於目前分區，整份驗證待更新，不自動補新區其餘布局。

#### Scenario: S1 改派至已有完整結果的 Z2
- **WHEN** S1 由 Z1 改派至已有完整結果的 Z2，S1 局部布局輸入未變
- **THEN** SHALL 保留 S1 與兩區其他歷史／選用、整份驗證待更新，不沿 Z2 原完整通過。

### Requirement: 所有畫面及輸出使用同一成果狀態

雙頁籤、詳細資訊、材料摘要、主／獨立預覽、Editor 及所有輸出 SHALL 讀取唯一方案／選用來源與同一份目前驗證。待驗證不得以舊 valid bool 顯示通過；單支不合法、組合違規、缺失與無法驗證分別呈現。可解析結果的匯出不得因這些狀態增加門檻或自動重驗。勾選及一般工程修改不顯示歷史 verdict。

**Reason**: 已實作換料會更新 saved 材料問題／verdict 並立即投影，與本次只顯示目前新鮮判定衝突。

**Migration**: 改料後各投影使用目前有效材料與 pending，不重新套舊 valid／reason；材料問題只由統一結果驗證產生。

#### Scenario: 未驗證結果匯出
- **WHEN** 改勾方案後尚未按驗證便匯出
- **THEN** 輸出 SHALL 標待驗證並保持與畫面相同的選用範圍，不讀舊容器的全區通過

#### Scenario: 保留的人工布局可輸出
- **WHEN** 分區只剩未受影響的可見人工布局
- **THEN** SHALL 按目前勾選輸出可解析人工排列並附當前狀態；缺失不把其他單支改判 invalid。

#### Scenario: 舊 diagnostics 與距離
- **WHEN** 原完整分區評估不再適用
- **THEN** SHALL 只展示最新狀態與原因，不把舊最小距離、完整 score／搜尋穩定作目前判定，不增加歷次 verdict 頁。

#### Scenario: 新材料不符同步所有現有投影
- **WHEN** 甲改乙後 S1 原排列含乙不可用料長
- **THEN** 全部投影 SHALL 使用目前乙來源並標待驗證，不在設定提交時產生新合法性；明確驗證後才一致呈現該材料問題

### Requirement: 有成果 effects 才使全部 Solver snapshot 失效

有效工程輸入修改造成保存成果驗證失效、真正刪除歷史或其他既有正式成果 effects 時，SHALL 沿保守全量策略使全部 open／running Solver snapshots stale 並合作式取消 running executions；不因改為保留排列而允許舊 worker 提交。通知須在完整 staging 及正式資格屏障後發出，listener 失敗不造成部分提交。無成果 effects 的純改名／備註／no-op／取消維持既有模態序列化與 CAD 獨立取消政策，不藉本次引入 scoped cancellation。單純查看、改勾選與結果驗證不當作工程修改而重跑／取消搜尋；相依 candidate Apply 仍須通過其選用 baseline。

#### Scenario: 改長度但不刪方案
- **WHEN** 工程修改使目前驗證待更新，即使所有方案保留
- **THEN** 舊 Solver 快照 SHALL 全量作廢，晚到 completion 不得新增方案／批次、回寫 cache 或復活舊驗證

#### Scenario: 修改 W1 有成果 effects 時全部 Solver 失效
- **WHEN** 使用者接受 W1 修改，實際清除其成果或撤銷某整體判定，而 Z2 Support 也正在執行
- **THEN** SHALL 保留全部歷史，但讓所有 open snapshots stale 並合作取消全部 running，不以未刪布局豁免。

#### Scenario: 全取消後成功 callback 晚到
- **WHEN** snapshot 已失效，worker 之後回傳 valid 結果、diagnostics 或 cache updates
- **THEN** SHALL 丟棄全部正式副作用，不回填方案、批次、cache、時間或驗證。

#### Scenario: 取消通知的 listener 失敗
- **WHEN** 有成果 effects 的交易完成資格屏障及正式提交，某個 listener 在取消通知期間拋出例外
- **THEN** SHALL 保留一致的新 input／pending、繼續其餘通知並啟用 projection guard，不部分回滾。

#### Scenario: 純改名或 Remark
- **WHEN** 純改名只轉移同構件引用，或只改 Remark，沒有方案清除／applicability 失效
- **THEN** SHALL 保持 Solver 資格、cache 及驗證適用性，改名只同步已確認引用，不彈清除確認。

#### Scenario: 取消或無變更
- **WHEN** 修改取消、無效、no-op 或 staging 失敗
- **THEN** SHALL 保留正式 state、operation 資格與 cache，不設定取消 token。

### Requirement: 兩類 runtime 快取只在接受成果 effects 後清空

已接受工程修改使保存驗證過時或真正刪除歷史時，SHALL 同時清空 Support candidate cache 與 Waler memory，沿舊 worker 回寫守衛阻止補回。純查看、改勾選、驗證、匯出、取消、no-op、備註與純改名不清 cache；無既有成果 effects 時沿原序列化及快取 key 政策。不新增通用 cache 框架或改搜尋 key／評分。結果驗證不得把本次評估當成候選 cache。

#### Scenario: 驗證而非搜尋
- **WHEN** 使用者按結果驗證
- **THEN** 兩類搜尋 cache SHALL 保持原值；驗證只更新當前判定

#### Scenario: 有成果 effects 清空兩類快取
- **WHEN** 修改已接受且會移除 S1 方案或使 Z1／全域圍令整體判定失效
- **THEN** SHALL 工程修改使保存驗證過時或真正刪歷史時同時清兩類 runtime cache，布局保留。

#### Scenario: 無成果 effects 快取完全保留
- **WHEN** 純改名、Remark、no-op、取消或沒有 committed 成果 effects 的修改發生
- **THEN** SHALL 保留原 cache key／value，不以改名或沒有既有成果為由清空、rekey 或建立 alias。

#### Scenario: 改名後按既有 key 與候選投影求解
- **WHEN** 純改名完成且原 Dialog 已關閉，使用者以目前 ID 重新開啟 Solver
- **THEN** SHALL 使用目前 ID／既有 key 語意，命中時沿 clone／refresh 產生目前引用，不因 raw cache 舊 ID 產生舊正式引用。

### Requirement: 修改與保存不偽造計算時間

工程修改、改勾選、結果驗證、Save／Open 及 refresh SHALL 不變造最後求解時間或批次原時間。每次實際成功計算採用記錄其真實時間；人工 changed confirmation 沿既有修改時間政策但不新增計算批次。舊檔缺時間保持缺值；最後一個有方案批次刪除後 SHALL 清為無求解紀錄。最新驗證可有自己的時間，但不提供歷次 verdict，也不把它當求解時間。

#### Scenario: 修改長度後按驗證保存
- **WHEN** 使用者修改長度、結果驗證並保存
- **THEN** SHALL 保留原批次時間，只保存最新驗證，不能把驗證時間列成新計算紀錄

#### Scenario: 部分失效後保存重開
- **WHEN** 工程修改使目前驗證過時，但全部歷史排列仍保留，使用者保存並重開
- **THEN** SHALL 保留歷史、勾選、待驗證及原計算時間，不把保存／修改時間當新計算時間。

## ADDED Requirements

### Requirement: 設計分區變更必須保留每個方案的身分與布局

有效設計分區改派／移出 SHALL 只更新目前正式歸屬與有效材料來源，保留全部 plan_id、batch_id、actual pieces、來源、勾選與原時間，把當前驗證標 pending。不得為顯示新分區而拆分／搬動成果容器、分配新來源 set_id、寫 `retained_design_source` 或合併不同方案。純穩定 zone ID 改名仍在一次交易轉移正式引用並保留非工程修改適用性。暫時 shared 跨區保留各 lane 與批次，資料／求解 gate 回報跨區，結果驗證按目前關係回報問題，不自動移 partner 或修復排列。無歧義引用／結構衝突仍須在 staging 拒絕，不能用刪方案消除。

**Reason**: 上游以拆容器＋同 set 關聯保留身分，會與本次逐構件方案／批次真相重複。

**Migration**: 舊拆分容器只在 schema 4 讀取時按 set_id 轉批次；新 runtime 不再使用容器拆分／拼回關聯，設定及 resolver 保持。

#### Scenario: 純改名保留多個成果
- **WHEN** A 區改名 A1，成員及有效材料不變，已有多個自動／人工方案
- **THEN** SHALL 同次轉移正式引用及顯示，保留 plan／batch／選用與驗證，不拆容器或重驗

#### Scenario: 移入已有同支成果的容器
- **WHEN** 支撐改派到已有該支其他歷史的分區
- **THEN** SHALL 保留各案原身分、批次與勾選，只更新目前歸屬投影＋pending，不搬入／覆寫／合併任何舊容器

#### Scenario: 已有成果的雙路暫時跨區
- **WHEN** G1 的 S1／S2 原共同排列，使用者只把 S1 從 A 移 B
- **THEN** SHALL 保留兩 lane plan／batch／勾選並 pending，不新寫 retained source、不移 S2、不產生副本；完整結果驗證回報目前共同關係問題

### Requirement: 材料同步不得偽造重新計算結論

材料來源更新 SHALL 保留 actual pieces、人工來源與原計算時間，只使最新驗證 pending，不新增／移除材料 issues、改 saved valid／reason 來代表新判定，不重跑工程檢查或搜尋。換回可用料長材料也不能立即恢復綠燈；只有統一結果驗證按目前 resolver 完整檢查所有工程問題後更新判定。v1 與 legacy 成果政策相同。寬度比較仍只作非阻擋黃色提醒，不修改任何成果；Review／Project owner 與匯入一次性交接保持。已有成果驗證失效後仍沿原全量 snapshot 作廢／cache 政策，防止舊 worker 回寫。

**Reason**: 上游只避免重新搜尋，仍會立即重驗／修復材料 issues；本次只允許兩個完整驗證觸發。

**Migration**: 將設定修改的材料 issue 刷新移交統一結果驗證；目前材料標籤可投影更新，但工程合法性必須 pending。

#### Scenario: 修復料長後不假裝重新最佳化
- **WHEN** 乙不含 3000 而丙包含，使用者把材料改成丙
- **THEN** SHALL 只更新來源並 pending，不立即移除材料違規或變合法；明確驗證後才更新當前問題，不宣稱重新最佳化

#### Scenario: 舊 worker 晚到
- **WHEN** 改料已使 operation stale，舊 worker 回傳甲材料候選
- **THEN** SHALL 拒絕其歷史／來源／時間／cache 回寫，保持目前新設定與 pending

