## 閱讀導航

- **必讀**：R6 的 Scenario「Fallback沒有core呼叫」（舊算法已自程式移除，原本「設為呼叫即失敗」的故障注入改為「名稱不存在」）。
- **可先跳過**：R6 其餘文字與原規格相同，只為符合 MODIFIED 格式而完整複製。

## MODIFIED Requirements

### Requirement: R6 正式角撐入口必須統一並保留持久邊界

所有正式 CornerBrace 辨識入口 SHALL 使用同一有限支持核心；首次辨識、Review 重建、cached／disk Resume、排除／還原、direct Importer 與 repair 的來源查核 MUST NOT 再按 auto-only／protected／pending／unknown 或保存歷史選擇舊算法。幾何計算成功不授權正式採用；權限、高程、關係與完成 gate 仍分別驗證。Excluded 不產生 active formal。

所有原來源類別完成轉接、工程對照與生命週期 gates 前，MUST NOT 宣告 B 完成；正式切換後舊幾何 recognizer 與救援分支 MUST 不可由產品入口到達。舊保存格式的解碼／唯一 target 相容性 reader 可保留，但不得重新執行舊本體、近端板或舊 axis refinement 來生成另一份工程 truth。

Core correctness、coverage／selected ID、finite Terminal／Ownership、foreign operation 或其他非預期錯誤 SHALL 停止整次 staged 採用，保護 live World、Project、revision、人工／設定／確認，不以另一條算法成功掩蓋。模板正常 miss 與適用後當地失敗維持 T5 語意，不重搜換 winner。

原 DXF、raw source catalogue、人工／高程數值及 record、schema／payload 結構 MUST 保持。Private bundle／proof／view／operation token／guard MUST NOT 被持久化，不加 persistent alias／cache／UI 開關。Derived cache 缺少或不符目前 policy／context 時 SHALL 隔離重建並保留 saved intent；Completed Project Open／Save 不自動重辨識。

歷史全 legacy、67／82 或其他 mixed-route gate SHALL 僅作原階段證據，不再授權當前雙軌。工程派生差異須依 core R9／R10 逐項驗收，不能用數量、舊 oracle 或 scope 旗標替代證明。

#### Scenario: 整合完成後按實際proof分流
- **WHEN** 同一來源、有效設定及人工決策經初辨、恢復或還原
- **THEN** SHALL 使用同一工程判定規則，不因保護紀錄多寡改本體／Terminal／Ownership 答案

#### Scenario: Fallback沒有core呼叫
- **WHEN** 檢查正式程式碼並執行所有正式入口回歸
- **THEN** 舊 recognizer／近端板／legacy refinement SHALL 已不存在於正式程式碼、也不被任何模組匯出；正常、protected、composite 及 direct Importer 回歸 SHALL 仍通過；不得靠重新命名或私下複製算法規避

#### Scenario: Canonical正確性失敗不偽裝fallback
- **WHEN** 統一核心或必要證據發生非預期錯誤
- **THEN** SHALL 丟棄 staged 結果並保留完整 live state，不以舊路徑、部分 root 發布或清空人工資料成功返回

#### Scenario: 新政策不繞runtime及持久boundary
- **WHEN** Pause／Resume 遇到無 guard 或舊 policy 的 derived cache
- **THEN** SHALL 拒絕該 cache、依同一核心重建，保留原人工／高程／設定，無新增 schema 或跨 operation 成功權限

#### Scenario: 完整safe proof仍走legacy
- **WHEN** 檢查歷史以完整 proof 仍走 legacy 的階段限制，並執行本案統一正式切換
- **THEN** 歷史標題 SHALL 僅保留為追溯；當前可靠輸入 MUST 依共同核心，不再因該歷史 gate 保留正式舊算法。

#### Scenario: Fallback不變成新工程問題
- **WHEN** 只有普通保存／protected 標籤或模板最佳化缺證，但沒有新增工程錯誤
- **THEN** SHALL 保留真實保護及具體證據，不將該標籤／模板 miss 冒稱幾何失敗；實際來源缺項依 R5 未解，不用舊算法救援。

#### Scenario: 序列化完全不變
- **WHEN** Project／Review／debug serializer 或 Pause／Resume 執行
- **THEN** SHALL 保持 payload schema／欄位結構與原人工／高程 record／數值，不序列化私有 proof／tokens；合法派生內容依 core R9／R10 逐項驗收。

#### Scenario: 政策或schema必須改動時停止
- **WHEN** 統一既有來源需要新增工程政策、改 schema／通用框架、偽造 owner 或降低人工權限
- **THEN** SHALL 停止受影響 gate，提供具體矛盾供 review，不以本案 B 範圍為由任意擴張工程政策。

#### Scenario: Gate 1只產生候選proof
- **WHEN** 只有歷史 Gate 1 分類、舊 snapshot 或尚未通過本案來源／人工／生命周期 gates
- **THEN** SHALL 不將歷史分類當成目前採用授權；正式切換按本案驗收進行，不能藉舊 67／82 保留 runtime 雙軌。

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。
