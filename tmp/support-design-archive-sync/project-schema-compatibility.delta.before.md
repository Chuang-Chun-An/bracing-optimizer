# 設計設定及保留成果保存

## 閱讀導航

- **P0 現在必讀（3 項）**：「設計設定必須完整往返且不得推測舊分組」「缺設定區塊的專案必須保留 legacy 編輯模式」「材料問題與分區保留狀態不得被當成檔案毀損」。
- **P1 實作前閱讀**：下方完整 shared 驗證修改及 ../../design.md D5、D7、D9；Review 暫停恢復讀「Review 分區設定與來源綁定必須往返」，首次匯入另讀設定 spec「首次匯入必須依附加或取代交接清冊」，沿用主規格版本上限、來源及 geometry projection 驗證。
- **P2 需要時再讀**：舊專案遷移明確另案，本次可先跳過；DXF source 保存與新輸出格式不在 scope。

## ADDED Requirements

### Requirement: 設計設定必須完整往返且不得推測舊分組

所有新專案包括無 DXF 的手動建立 SHALL 初始化並於 Save／Save As 保存 support_design_settings 空 v1，空清冊不得省略；Open 後仍維持新模式與 Main 入口。v1 的穩定識別、名稱、引用、材料及歸屬 SHALL 完整往返。提供區塊時 SHALL 驗證結構、版本、識別／分區唯一性、引用及 rows 材料投影，矛盾在採用前整筆拒絕，不補值或退回 legacy。未選型式可明確保存未完成。

缺區塊的檔案 SHALL 保留 legacy 模式及原逐支資料，不推導型式、猜分區、覆寫材料或加入遷移。只有有效 v1 才套新編輯與材料保留例外；legacy 導入仍另案。現行 Project 版本上限及 input row contract 不因選用區塊任意變更。

#### Scenario: 新設定保存重開
- **WHEN** A、B 區共用同名型式之一 T01，另一 T02 同名，且 T01 材料空白，Save／Open
- **THEN** SHALL 保留 T01／T02 身分及引用、空白材料、兩區名稱與支撐歸屬，不依名稱合併

#### Scenario: 提供區塊但引用不一致
- **WHEN** 新設定區塊引用不存在的型式，或某支撐的材料投影與其分區型式矛盾
- **THEN** SHALL 整筆拒絕載入並指出位置，不在 hydration 補值或刪除問題列

#### Scenario: 缺少新設定不自動建型式
- **WHEN** 符合既有結構的檔案沒有新設定區塊
- **THEN** SHALL 不根據其 Zoning、材料或幾何生成新型式，不改寫檔案；原載入判定維持

#### Scenario: 手動新專案保存空 v1
- **WHEN** 無 DXF 的新專案尚未建立分區／型式，使用者 Save 再 Open
- **THEN** SHALL 保存並恢復空 v1，Main 仍可開設定視窗，不因清冊空白誤降為 legacy

### Requirement: 缺設定區塊的專案必須保留 legacy 編輯模式

沒有 support_design_settings 區塊的相容 Project SHALL 在載入、clone、一般編輯、Save／Save As 及重開後繼續缺省；不得自動補空 v1。Main SHALL 隱藏新管理入口，保留 Zoning 自由輸入、material_spec 逐支編輯及原材料修改的相依清除／確認／snapshot／cache policy。不得套用新分區選單、型式必填、唯讀材料或 v1 材料保留例外。這是模式保留，不是 legacy→v1 轉換；本 change 不新增導入入口或藉一般 Review 交接自動升級 legacy Project。

legacy 首次匯入／恢復原 paused Review SHALL 沿原辨識、材料、構件轉換及成果政策，不初始化或保存新 Review 清冊、不交接 v1 設定，完成附加／取代後 Project 區塊繼續缺省。Review 新入口 SHALL 依設定 spec 停用但不阻擋原流程；若提供與 legacy 模式矛盾的非缺省新 Review 設定區塊，SHALL 在採用前拒絕，不靜默丟棄或升級。

存在但為 null、未知版本或結構非法的區塊 SHALL 是格式錯誤並在採用前拒絕，不得當成缺省 legacy。資料是否有 DXF、是否有成果、清冊是否空白 SHALL 不影響以上模式判定。

#### Scenario: legacy 編輯並保存重開
- **WHEN** 舊專案缺設定區塊，使用者自由修改分區與逐支材料後 Save／Save As 再 Open
- **THEN** SHALL 保留缺區塊、原欄位編輯方式與依原政策處理的成果，不新增型式、清冊或新材料保留行為

#### Scenario: 非法 v1 不可退回舊模式
- **WHEN** 提供 null／不支援版本／矛盾引用的 support_design_settings
- **THEN** SHALL 整筆拒絕並保留目前 Project，不移除區塊後用 legacy 規則載入

#### Scenario: 舊暫停 Review 完成並保存不升級
- **WHEN** 缺設定區塊的 legacy 專案恢復原 paused Review，完成附加／取代後 Save 再 Open
- **THEN** SHALL 保留原模式、原匯入材料與成果政策，Project／Review 都不新增設計清冊，Main 仍使用自由分區／逐支材料編輯

### Requirement: 材料問題與分區保留狀態不得被當成檔案毀損

有效 v1 Project 已接受的新材料料長不符、未完成指派及可追溯暫時雙路跨區 SHALL 以明確狀態保存／載入，不因工程不適用清布局或當成 JSON 毀損。loader 保留 saved 材料、pieces、Jack、來源、可見性、問題、歷史分數與時間，不重算。未知支撐、錯誤 placement／piles 或缺 lane 仍按一致性規則拒絕。legacy 材料變更保留原清除政策，不因本條新增 v1 保留來源或豁免。

#### Scenario: 新規格不符成果往返
- **WHEN** 乙規格下含不可用 3000 mm 的人工成果保存後重開
- **THEN** SHALL 保留乙標籤、原排列與材料問題，不重算、不改回甲、不把不可用料長單獨視為結構損壞

#### Scenario: 暫時跨區仍保留原雙路配對
- **WHEN** 同一次保存方案的 G1 兩 lane 因明確改派而在不同分區，具有完整可追溯關聯，保存重開
- **THEN** SHALL 保留兩支排列、方案身分、目前歸屬與跨區問題，仍阻擋計算，不把不同方案的 lane 拼成一組

### Requirement: Review 分區設定與來源綁定必須往返

v1 模式的 Paused Review 序列化 state SHALL 保存已在子視窗確定的設計分區／型式清冊、材料、每筆明確來源指派及待處理狀態，不把未按確定的 UI 草稿混入正式 resume state。恢復時 SHALL 以正式 source identity 及當前辨識資格重驗綁定，保留但不啟用失去資格／無法唯一對應的指派；不得根據顯示 ID、列順序、寬度或鄰近幾何補綁其他來源。安全且唯一來源恢復後 SHALL 可恢復其指派，不要求先人工確認。legacy 沿前條原流程，不因 Review 恢復而建立 v1。

程式辨識寬度 SHALL 保留其來源事實，設計寬度與黃色差異 SHALL 由當前材料及量測衍生，不新增可獨立覆寫的工程寬度或另存一份比較真相。來源失配、重辨識、排除／復原及既有相容來源恢復流程 SHALL 共用同一重新驗證，不開發另一套舊專案遷移。設定新區塊有值但格式／版本／引用矛盾 SHALL 整筆拒絕，已知失去資格的 source assignment SHALL 以可辨識待處理狀態保存，與毀損引用區分。

v1 完成匯入 SHALL 依設定 spec 的首次附加／取代政策，使用同次構件與清冊 mapping 採用 Project 設定及 row 投影，並保留原 Project schema 與 Review 外層版本政策；不得在 loader 或 Save 時用猜測 mapping 補做交接。採用失敗或取消 SHALL 不改 Current Project、成果、路徑與 dirty。

交接後 Main 的目前設定 SHALL 由 Project 區塊保存，Review 清冊及來源指派仍僅屬該 Review 歷史／resume state。Main 後續改 T01 材料、增區或改派，不得回寫 active／paused／completed Review；Review 後續草稿／確定也不得同步 Project。一般 Save 可同時保存各自 state，但不能用其中一份覆寫另一份。

附加產生的新 Project form／zone ID、其引用及 row 歸屬 SHALL 依交接後正式值保存，原 Review 清冊／source assignment SHALL 保持自己的原 ID；不要求兩份清冊 ID 相同。Save／Open／Save As SHALL 不再次執行碰撞重編、名稱合併或交接，不以同名型式／分區猜測兩份 state 的對應。取代後 SHALL 僅保存本次已採用的 Project 清冊，不恢復被取代的舊分區／型式；材料定義與庫存沿原保存政策。

#### Scenario: 保存 Review 不提前寫入工程設定
- **WHEN** 在 Review 子視窗確定 A 區指派後暫停並儲存專案，尚未完成匯入
- **THEN** SHALL 將新設定保存於 resume state，Current Project 已採用清冊／rows 保持原值；恢復後可繼續操作

#### Scenario: 重編號與寬差可正確恢復
- **WHEN** 相同來源恢復時支撐顯示編號改變，原指派具有唯一來源綁定且可用
- **THEN** SHALL 恢復正確來源的歸屬，依原量測及目前材料重建 1 mm 比較，不能套給舊編號的新來源

#### Scenario: 來源失去資格仍可回來修正
- **WHEN** 某已指派支撐在重新辨識後不再具備加入資格，再暫停並恢復
- **THEN** SHALL 保留待處理來源／原指派與問題，允許查看及移出，不假造正式支撐或默默移除紀錄

#### Scenario: Main 改料後保存不覆寫 Review 歷史
- **WHEN** 已匯入 v1 Project 在 Main 把 T01 甲改乙並保存，completed Review 仍記載甲
- **THEN** SHALL 各自保存 Project 的乙與 Review 歷史甲，重開 Main 仍讀 Project 乙，不以舊 Review 覆蓋它

#### Scenario: 附加撞號映射保存後保持獨立
- **WHEN** Project 原 T01 為甲，Review T01 為乙，附加時將後者映射到新 Project ID，再 Save／Save As／Open
- **THEN** SHALL 恢復原 T01 與新 Project ID 的各自材料／分區引用及正確支撐歸屬；Review 仍保存原 T01 與 source assignment，不再次重編或把兩型式合併

#### Scenario: 取代後保存不復活舊清冊
- **WHEN** 首次取代移除舊 Project 分區／型式後 Save 再 Open
- **THEN** SHALL 僅恢復已採用的 Review 清冊作為 Project 設定，不從歷史或同字串 ID 復原舊引用，材料定義／庫存按原保存契約往返

## MODIFIED Requirements

### Requirement: 部分成果仍須通過來源與完整 shared 結構驗證

允許普通支撐部分成果 SHALL 不放寬既有逐支 pieces、Jack placements、完整 issues、有效 piles、source identity 及 shared 完整性驗證。任何已保留 shared 單位 SHALL 與目前 input 的完整群組 members 一致，不可保存半組。整體狀態 metadata SHALL 不成為接受 stale 單支 snapshot、未知 source、錯誤 placement 或任意工程 verdict 重算的豁免。原數值 aggregate 可作明確標識的歷史資料保存，但 MUST NOT 被新狀態投影為目前完整分區結論。

設計分區改派造成同一原保存方案的雙路 lanes 分屬不同成果容器時，SHALL 允許以明確同來源保留關聯，跨這些容器驗證完整兩 lane，而非要求各目前分區各存一套副本。此關聯 SHALL 有可驗證的格式與唯一來源身分，成員引用必須完整、唯一並符合 input 群組及原共用排列；跨區本身 SHALL 保留為工程設定問題、整體判定不適用並阻擋計算。缺少 lane、拼接不同候選來源、錯誤排列或未知引用 SHALL 仍整筆拒絕，不以跨區標記豁免。沒有該明確關聯的成果 SHALL 維持原完整 shared 驗證。

#### Scenario: 部分普通分區含完整 shared 單位
- **WHEN** Z1 缺普通 S3，但 G1 的兩支成果均存在且結構、有效 piles 及 source 相符
- **THEN** SHALL 可保存及載入部分 Z1，保留兩 lane 材料分別計量

#### Scenario: 半組或 stale piles
- **WHEN** 檔案只存 shared 的一個 lane，或 retained plan 的 piles 與目前來源不一致
- **THEN** SHALL 整筆拒絕載入，不因標記 partial 就接受

#### Scenario: 明確改派後仍可驗證完整兩 lane
- **WHEN** G1 兩 lane 在 A、B 區分別保存，具有同一次原方案的保留關聯且全部原子資料一致
- **THEN** SHALL 對該來源集合驗證完整雙路，保存跨區工程問題，不產生 lane 副本或冒稱目前分區合法

#### Scenario: 不同原方案不能拼出完整雙路
- **WHEN** A 區的 G1 lane 與 B 區另一 lane 來自不同保存方案，卻以同一保留關聯申報
- **THEN** SHALL 拒絕不一致引用，不以兩個 IDs 齊全就當成完整共用排列
