# Spec Delta

## 閱讀導航

- **P0 必讀**：本文件唯一修改的 Requirement「支撐歸屬必須在同頁左右清單編輯」，尤其是「跨區必須先退出」「其他分區不可直接加入」及「過期選取不得覆寫」三個 Scenario。
- **P1 條件式閱讀**：確認既有雙路行為時讀「只移動雙路其中一支」；Main／Review 交易、成果 pending 與 owner 邊界沒有改變，不要求為本 change 新增交易整合測試。
- **P2 可先跳過**：型式換料、寬度比較、型式改號、首次匯入、保存 schema 與 Solver 規格均未改變。
- **規則分類**：這是可觀察的使用者操作／Workflow contract；不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

## MODIFIED Requirements

### Requirement: 支撐歸屬必須在同頁左右清單編輯

DXF Review 與 Main SHALL 提供同名「設計分區與型式」共用元件，含「設計分區」「構件型式」「托梁」三頁，預設分區。Main SHALL 在工程配置三類構件上下文均可到達此同一入口，不建立獨立托梁／角撐幾何編輯頁；Review SHALL 移除獨立高程按鈕，不保留停用占位。兩 owner 不共用 mutable state 或互相同步。

分區頁 SHALL 提供名稱、中心高程、四類型式槽、對應唯讀材料及構件種類切換；左右清單分別為「未分區」與「已加入本區」，顯示該類構件與目前歸屬。左側 SHALL 只包含尚未歸屬任何分區且具加入資格的構件，不得包含其他分區構件；搜尋 SHALL 只篩選當前可加入集合，不得使其他分區構件重新出現。向右 SHALL 只將搬移當下仍未分區的明確選取者加入目前分區；向左 SHALL 解除目前分區歸屬，使構件在同一完整草稿中成為未分區並讓新模式有效材料／高程待設定，不留下獨立值冒充繼承。構件若已屬其他分區，使用者 SHALL 先在原分區向左退出，再於目標分區向右加入；系統 MUST NOT 由目標分區直接覆寫其原歸屬。雙路 partner 不自動搬移，跨區問題仍由驗證回報。托梁不出現在一般分區搬移清單。

Main／DXF Review 的左右清單、多選批次及搜尋篩選搬移 SHALL 都只修改明確選取者。向右搬移時若選取已過期、偽造，或其草稿歸屬已不再是未分區，系統 SHALL 拒絕該構件的搬移並保留其原歸屬，不得部分覆寫該構件；同批其他仍未分區且具資格的明確選取者 MAY 正常加入。系統 MUST NOT 因 SharedLayoutGroup 阻止單支退出或加入、要求同選兩支、自動搬未選 partner、解除 group、另建 group、改 partner／pair origin、改成普通未配對支撐或另開 pair migration dialog。跨區或任一未分區 SHALL 保留配對身分與歷史成果／選用並沿原 pending 政策，只由共同驗證回報雙路同區資格不成立；修正後依目前 assignment 重驗，不保存額外 pair-zone／失效旗標。

#### Scenario: 圍令改派與支撐保留
- **WHEN** W1 屬 B 區，使用者在 A 區切換圍令種類並查看可加入清單
- **THEN** A 區 SHALL 不列 W1，使用者須先在 B 區將 W1 向左退出，再回 A 區向右加入；整段操作只改 W1，A／B 的支撐歸屬不變，W1 最終由 A 區取得圍令型式及高程

#### Scenario: 單支雙路搬移與未分區
- **WHEN** G1 的 S1／S2 原屬 A 區，使用者只將 S1 向左退出，S2 未選，之後在 B 區將未分區的 S1 向右加入
- **THEN** SHALL 不帶走 S2；中間狀態 S1 待設定且保留幾何／歷史，最終 SHALL 保留 S1→B、S2→A，跨區 pair 不取得計算資格

#### Scenario: 從其他分區批次移入
- **WHEN** S3 屬 B 區、S4 未分區，使用者在 A 區查看左側並搜尋或多選
- **THEN** 左側 SHALL 只列可加入的 S4，不列 S3；向右只可把 S4 加入 A 區，S3 保持 B 區且不得因搜尋、重新整理或多選事件被直接改派

#### Scenario: 先退出再加入另一分區
- **WHEN** 使用者在 B 區將 S3 向左退出，再切到 A 區選取 S3 並按向右
- **THEN** 草稿 SHALL 依序保存 S3→未分區、S3→A 的操作結果；B 區不再含 S3，A 區列出 S3；Review 入口確定前正式 Review 不變，完成匯入前 Current Project 不變；Main 入口確定前 Project 不變，提交後不修改 Review

#### Scenario: 過期或偽造選取不得直接覆寫
- **WHEN** A 區向右搬移事件帶有 S3，但搬移當下草稿顯示 S3 仍屬 B 區
- **THEN** 系統 SHALL 拒絕將 S3 改為 A 區並保留 S3→B；若同批另有仍未分區且具資格的 S4，S4 MAY 正常加入 A 區，且不得以 S3 的失敗回復或覆寫 S4

#### Scenario: 移出及搜尋
- **WHEN** 將 S1 向左移出後搜尋 S2，再清除搜尋
- **THEN** S1 草稿分區 SHALL 留白，搜尋不遺失其他草稿歸屬，不把被篩選列全部加入或移出

#### Scenario: 只移動雙路其中一支
- **WHEN** 使用者只選 G1 的 S1，先由 A 區退出再加入 B 區，S2 留 A 區
- **THEN** 系統 SHALL 保留 S1→B、S2→A，可套用、關閉視窗及保存；不得自動改 S2、阻止單支退出或加入、解除 G1 或改 pair origin，歷史成果／選用沿原 pending 政策保留；共同驗證須定位 G1、S1／S2 及兩區並回報無雙路計算資格

#### Scenario: 匯入後在 Main 更換型式材料
- **WHEN** v2 Project 已完成匯入且有 T01 規格甲的多個保存成果，使用者從 Main 入口把 T01 改乙並確定
- **THEN** SHALL 透過 Project 設定交易更新目前材料投影及統計、保留全部方案與勾選並標待驗證，不立即更新材料合法性問題，沿既有 snapshot／cache 政策，不修改 active／paused／completed Review 設定

#### Scenario: 匯入後在 Main 新增分區並改派
- **WHEN** v2 Project 已完成匯入，使用者在 Main 新增 B 區、選型式，先將 A 區 S1 退出，再將未分區 S1 加入 B 區後確定
- **THEN** SHALL 在同一 Project 交易新增分區及更新最終歸屬，保留全部方案、批次、排列與勾選並標待驗證，不把改派寫回 Review 或要求重開 DXF 匯入

#### Scenario: 無 DXF 手動新專案可建立設定並計算
- **WHEN** 使用者建立無 DXF 的新專案，手動新增正式構件並在 Main 建立分區／型式、明確設定高程
- **THEN** SHALL 使用空 v2 完成設定，未分區正式構件可加入且無來源寬度顯示無法比較；其他工程條件成立即可計算，不要求 DXF 辨識或人工確認
