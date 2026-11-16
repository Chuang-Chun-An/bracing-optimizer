# 支撐設定修改的成果保留例外

## 閱讀導航

- **P0 現在必讀（1 項）**：「依修改前後的有效相依輸入決定影響」新增的設計設定例外。
- **P1 實作前閱讀**：同 change 的 support-design-zone-settings「材料變更必須同步既有成果」及 ../../design.md D4～D6。
- **P2 需要時再讀**：主規格其餘交易、確認、雙路閉包；可先跳過 Waler 搜尋及舊檔轉換。

## MODIFIED Requirements

### Requirement: 依修改前後的有效相依輸入決定影響

系統 SHALL 同時使用舊與新資料追查構件關係，再比較實際工程布局、顯示定位、評估與搜尋所需輸入。只有布局工程輸入或共同布局必要契約變動的方案 SHALL 被清除；明確改名依 A＋A1 轉移同構件成果與引用，MUST NOT 視為 layout facts 或連接對象改變，也 MUST NOT 單獨使整體 applicability 失效；搜尋偏好與整體評估效果 SHALL 與單支工程有效性分開。MUST NOT 預設「只清同 ID」、整個分區全刪或全域圍令全部清除。除下述支撐設計設定例外外，受影響方案 SHALL 直接清除，MUST NOT 為保留它而自動重新檢核、重新搜尋、轉向、縮放或修改人工布局。

圍令 SHALL 使用自身長度／材料／可用料長與採購評估輸入，以及支撐／斜撐在該圍令上有效投影後的去重禁接點。支撐 SHALL 使用自身有效長度、有效柱／梁 stations、端部 RC／Steel 類型、材料、JackCount、必要接點與共同布局條件。世界幾何影響定位與分區比較，但沒有改變局部布局工程輸入時 SHALL 保留原布局並使相依整體評估失效。純備註或目前沒有工程用途的關聯識別資料 SHALL 不清除成果。

支撐設計設定例外只適用具有有效 support_design_settings v1 的 Project：僅因設計分區／型式設定及材料重指定造成的材料標籤或可用料長變動，SHALL 同步全部受影響成果新材料、保留排列並更新材料問題，不清布局或自動搜尋。Main 管理入口 SHALL 經 support_design_editing 的 Project 交易，沿原成果確認及 snapshot／cache 政策，不更新 Review。缺區塊 legacy 的逐支材料編輯 SHALL 繼續依原相依清除 policy，不套保留例外；存在但非法的新區塊不得 fallback legacy。

v1 設計分區改派 SHALL 保留並轉移原布局，標記受影響整區判定不適用；純分區／型式改名保留原判定。暫時雙路跨區只提示並阻擋計算，不隱含改 partner 或清布局修復。若同交易另含長度、柱位、端型、SharedLayoutGroup 等工程變更，該部分仍沿原相依／雙路閉包清除，不以材料例外掩蓋。此例外不改 Waler、工程限制或評分；Review 子視窗確定本身不執行 Project 成果 effects。

#### Scenario: 改變連接對象
- **WHEN** S1 或 B1 的 FromWaler 由 W1 改 W2
- **THEN** SHALL 同時比較 W1 與 W2 修改前後的有效禁接點；只清除有效圍令布局輸入變動者的全部既有方案
- **AND** S1 自身是否清除 SHALL 另依端型與 shared 等實際契約判斷，不因文字 ID 不同一律清除

#### Scenario: 幾何修改未改有效禁接點
- **WHEN** 斜撐端點修改後，某相關圍令的有效投影去重禁接點集合及其餘輸入仍相同
- **THEN** SHALL 保留該圍令方案，不因「有連接」就清除

#### Scenario: RC 類型變更
- **WHEN** W1 從 Steel 改為 RC，導致相連支撐的端型工程輸入變更
- **THEN** SHALL 清除 W1 鋼圍令成果及那些支撐的受影響布局，並向共同布局相依者擴展；無關支撐與圍令 SHALL 保留

#### Scenario: 備註及關聯來源文字
- **WHEN** 只改圍令 Remark，或只改未被工程／Solver 使用的 AssociatedColumnIDs／AssociatedBeamIDs
- **THEN** SHALL 保留成果、cache 及 Solver operation 資格；正常保存資料、標記 dirty 並更新必要顯示

#### Scenario: 只修改目標 Jack 區域
- **WHEN** JackCount、有效柱位及其餘工程輸入未變，只有 TargetJackRegions 改變
- **THEN** SHALL 保留現有自動與人工布局的工程 verdict，標示相依候選搜尋結論不再適用；有既有成果狀態失效 effects 且接受時 SHALL 全取消 Solver／清兩類 cache，沒有成果 effects 則不動 runtime；MUST NOT 把 target mismatch 當成人工 hard constraint

#### Scenario: 型式材料更換保留人工布局
- **WHEN** T01 由甲改乙使 S1 的某保存 Steel 料長不再可用，其餘布局輸入未改
- **THEN** SHALL 同步乙規格、保留原人工排列／來源並標材料問題，不清 S1 或其雙路 partner 的布局，不搜尋新排列

#### Scenario: 同次另改長度不能套用材料例外
- **WHEN** 有效工程修改同時變更 S1 材料及長度，長度造成原布局工程輸入失效
- **THEN** SHALL 依既有長度及共同布局相依規則處理成果，不因材料重指定而保留已不適用的幾何布局

#### Scenario: legacy 逐支換料仍按原政策清除
- **WHEN** 無 support_design_settings 的 legacy Project 以原 Main 材料欄位修改 S1，原 planner 判定其布局輸入受影響
- **THEN** SHALL 沿原確認、相依清除及 snapshot／cache policy 處理，不改成 v1 的同步材料保留排列，也不新增空設定區塊
