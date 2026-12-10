# Stage A：B2 預期差異的落盤核對

## 閱讀導航

- **P0 現在必讀**：本頁「核對結果」與「證據限制」。
- **P1 實作前閱讀**：[預期完整 projection](planned/y05-prospective-projection.json)、[逐 root 支持及 Ownership ledger](planned/y05-prospective-unit-ledger.json)。
- **P2 需要時再讀**：[原始執行 log](planned-counterfactual-log.txt)、[隔離 probe](capture_planned_counterfactual.py)；非正式效能數值可先跳過。

## 核對結果

本次在未改 production／tests 的目前 workspace 重跑前輪隔離 counterfactual，取得 76 支 formal；與 archived B1 的 60 支逐工程身分比較，沒有原正式結果遺失或工程欄位改變。顯示 CB 編號 60 筆重排另列，不能作人工 target mapping。

完整 602 筆 Body evidence 與 B1 reference 完全相同，602 筆 admission 事實沒有修改；590 個 admission array positions 改變。所有新增正式結果、原 connections、selected supports、finite relationships、分組／選擇理由與原停止訊息已落盤，詳見 JSON；規劃表中的 16 支不再只有文件近似 width。

隔離版本保留 387 筆 stopped admission 及原 error payload，投影為調查紀錄後 CornerBrace user-facing errors 為 0、76 recognized。仍有原其他角色錯誤，沒有宣稱全圖可完成匯入或整體 suite 全綠。

執行前後受保護 506 檔 hash 相同。正式 GUI 環境與更廣的目前 source／asset／reference manifest 另由 before/ 基線 capture 保存。

## 證據限制

這是 prospective expectation，不是新實作驗收。Probe 的完整／active Ownership 雙算只為對照，不得照搬 production。實作必須仍逐候選保留有限來源及 unit membership，並等後段 winner 關係重驗成功才完成非阻擋處置；不能直接用 root 有 winner 代替這兩項證明。

Y1A 的 104 筆跨區替代 Body 另有 [來源成員核對](planned/candidate-source-membership-audit.json)：每筆是已證明兩個來源單位各供一條 rail 的 cross-unit pair。應保存其兩個來源單位及排除 active 的理由，不強塞入某一單位或聲稱為已證明端板。

本次 344.64 秒含隔離雙算、完整觀察與並行基線負載，不能作加速或退化比較。效能結論保持 inconclusive。

