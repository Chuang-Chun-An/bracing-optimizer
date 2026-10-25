# 成果生命週期 metadata 相容性

## 閱讀導航

- **P0 現在必讀**：「選用成果狀態可保存且不重驗載入」。
- **P1 實作前閱讀**：「部分成果仍須通過來源與完整 shared 結構驗證」「選用逐支支撐來源須往返且不補造歷史」「全域來源 version 1 須完整往返與驗證」；搭配 ../../design.md D4、D7。ID／高程同步另見 ../engineering-input-change-impact/spec.md，不改既有高程格式。
- **P2 需要時再讀**：原 schema_version 格式、未來版本拒絕與 row contract 維持；可先跳過 DXF provenance／relink。

## ADDED Requirements

### Requirement: 選用成果狀態可保存且不重驗載入

schema 4 SHALL 允許新版本寫入選用且有明確格式版本的成果生命週期 metadata，用以保存部分涵蓋、原評估範圍、整體檢核及搜尋結論失效原因與全域選擇來源。存在時 SHALL 完整檢查型別、支援版本、引用及狀態一致性；格式錯誤或不支援的 metadata 版本 SHALL 在採用前整筆拒絕。缺少 metadata 的既有相容 Project SHALL 原樣載入並沿原 saved verdict／比較來源呈現，不推定已按目前輸入重驗，不補造新狀態。MUST NOT 改變 input row contract、提升 Project schema、加入舊資料 migration 或在 Save／Open 執行 Solver／工程評估。

#### Scenario: 部分成果往返
- **WHEN** 工程修改後只剩有效單支布局，使用者 Save／Save As 並 Open
- **THEN** SHALL 恢復相同布局、人工識別、visibility、缺失／失效狀態與原計算時間；被清除成果不再出現

#### Scenario: 舊相容檔沒有 lifecycle metadata
- **WHEN** Project 符合既有現行結構但缺少新選用 metadata
- **THEN** SHALL 保留原 saved 工程 verdict、分數與 diagnostics，沿既有歷史來源說明顯示，不重新判定或自動升級 marker

#### Scenario: 新狀態矛盾
- **WHEN** metadata 聲稱完整目前分區涵蓋，但缺少所列必要 member 或包含未知成果引用
- **THEN** SHALL 整筆拒絕 Open，保留目前 Project、成果、cache、path 與 dirty，不丟棄單筆後繼續載入

### Requirement: 部分成果仍須通過來源與完整 shared 結構驗證

允許普通支撐部分成果 SHALL 不放寬既有逐支 pieces、Jack placements、完整 issues、有效 piles、source identity 及 shared 完整性驗證。任何已保留 shared 單位 SHALL 與目前 input 的完整群組 members 一致，不可保存半組。整體狀態 metadata SHALL 不成為接受 stale 單支 snapshot、未知 source、錯誤 placement 或任意工程 verdict 重算的豁免。原數值 aggregate 可作明確標識的歷史資料保存，但 MUST NOT 被新狀態投影為目前完整分區結論。

#### Scenario: 部分普通分區含完整 shared 單位
- **WHEN** Z1 缺普通 S3，但 G1 的兩支成果均存在且結構、有效 piles 及 source 相符
- **THEN** SHALL 可保存及載入部分 Z1，保留兩 lane 材料分別計量

#### Scenario: 半組或 stale piles
- **WHEN** 檔案只存 shared 的一個 lane，或 retained plan 的 piles 與目前來源不一致
- **THEN** SHALL 整筆拒絕載入，不因標記 partial 就接受

### Requirement: 選用逐支支撐來源須往返且不補造歷史

schema 4 的選用成果 lifecycle metadata SHALL 支援逐支 Support 來源；存在時 SHALL 保存每個 retained physical plan 的自動／人工／未知狀態，來源引用集合 SHALL 恰與該成果實際保留的 plans 一致，型別及合法值 SHALL 完整驗證。來源紀錄缺漏、額外引用、非法值或錯誤型別 SHALL 使整筆 Open 在採用前失敗，保留目前 state。整個來源欄位或 lifecycle 缺少時 SHALL 沿既有相容政策載入，唯讀呈現未知，不要求 loader 補欄位，也不推測過去人工紀錄。Save／Save As SHALL 保留已存在紀錄與原缺省狀態，不補造歷史、不重跑 Solver 或 evaluator。

ID 修改後的中心高程 SHALL 沿既有選用高程資料格式保存與驗證，不複製到成果來源欄位；成功 A＋A1 重新命名後 Save／Open SHALL 維持新 ID 對應原成果、input 連接、visibility、support_plan_origins、selection provenance、lifecycle current／retained／evaluated IDs 與高程，已確認正式引用不殘留舊 ID；布局、來源值及 engineering／optimization applicability不變。取消、stale 或失敗 SHALL 保持全部舊 ID 及引用。歷史診斷／原始來源文字 SHALL 原樣往返，容許舊 ID，不作目前正式引用；已確認不含 member 引用的擴充亦原值保留。未知 JSON／binding 若不能排除承載正式引用 SHALL 依 impact 規格在改名 staging 拒絕整次修改，不產生部分轉移 payload；signature SHALL 使用 design D4 version 1 明確格式，不以猜測替換補完。此為改名的 staging 規則，MUST NOT 僅因歷史文字／未知擴充存在而新增一般 Open 的拒絕條件。MUST NOT 為上述 metadata 新增 Project schema migration、改 row contract 或啟用同高程連接。

#### Scenario: 逐支來源混合往返
- **WHEN** 同一部分分區保留自動、人工及未知來源的布局，保存並重開
- **THEN** SHALL 逐支恢復相同來源、布局、visibility 與 verdict，不把全區統一成一種來源

#### Scenario: 舊來源缺省不回填
- **WHEN** 舊相容成果沒有逐支來源欄位，使用者 Open 後未實際修改而 Save／Save As
- **THEN** SHALL 保留缺省，來源仍唯讀顯示未知，不寫入猜測的自動／人工標記或新計算時間

#### Scenario: 來源引用或值錯誤
- **WHEN** 已存在的來源 map 缺少某 retained plan、包含不存在的 plan，或含不支援值／錯誤型別
- **THEN** SHALL 整筆拒絕 Open，保留目前 Project、成果、cache、path 及 dirty，不丟來源後繼續載入

#### Scenario: A＋A1 重新命名後成果及引用保存重開
- **WHEN** S1→S1A 或 W1→W1A 等明確改名成功並 Save／Open
- **THEN** SHALL 以新 ID 恢復原成果、visibility、人工／自動／未知來源值、selection provenance、lifecycle current／retained／evaluated IDs 及高程；Waler 改名後的 Strut／Brace FromWaler／ToWaler SHALL 引用新 ID，所有已確認正式 member 引用不殘留舊 ID，原布局及整體 applicability不變，未設定高程仍未設定

#### Scenario: 目標成果引用衝突不覆寫
- **WHEN** 改名會占用已存在的成果 key、高程或同 namespace 目標引用
- **THEN** SHALL 在提交及保存前拒絕整次修改，保留原資料及引用，不產生部分改名 payload

#### Scenario: 改名後歷史文字原樣往返
- **WHEN** 改名成功的 Project 保存並重開，歷史診斷或 DXF 原始來源文字仍含舊 ID
- **THEN** SHALL 恢復新 ID 的正式成果與引用，原樣保留歷史文字；不因文字中的舊 ID 拒絕 Open、不改寫來源，也不將其解析為目前正式引用

### Requirement: 全域來源 version 1 須完整往返與驗證

選用 `lifecycle.global_selection_provenance` 存在時 SHALL 按 design D4 version 1 保存與驗證：selection_id 為 UUID 字串，participant_ids 為唯一 WalerID 有序清單，input_signature 為 version 1 object，其 waler_facts key 集合恰等於 participant_ids；global_ratio_targets、search_policy 與逐支 facts 型別完整、數值有限。相同 selection_id 的 retained copies SHALL 一致。未知版本、型別／集合矛盾或副本不一致 SHALL 在採用前整筆拒絕 Open，原 state 保留。已失效 selection 的歷史參與 ID 不必仍存在目前 input，但 MUST NOT 冒充目前涵蓋。缺省 provenance SHALL 維持缺省；Save／Open MUST NOT 呼叫 Solver／evaluator 或建立新 selection_id。

#### Scenario: 改名後全域來源往返
- **WHEN** W1→W1A 並保存重開，原 selection 存在 version 1 provenance
- **THEN** SHALL 恢復相同 selection_id／參與順序／有效 facts／applicability，全體副本的正式 participant_ids 及 waler_facts key 都對應 W1A，沒有舊正式引用

#### Scenario: 全域來源格式或副本錯誤
- **WHEN** provenance 的 participant_ids 與 waler_facts 不符、版本不支援或同 selection_id 的副本不一致
- **THEN** SHALL 拒絕整筆 Open，原 Project、成果、cache、path 與 dirty 保持不變
