# 圖塊角撐先證明模板安全資格，合格後沿用本體並檢查當地連接

## 閱讀導航

- **封存狀態入口**：[封存紀錄與保留限制](archive-summary.md)；下文「未sync、未archive」為Apply完成時的歷史狀態。

- **P0 現在必讀**：本頁「快速摘要」「現況與目標」「不變事項」，其餘技術細節可先跳過。
- **P0 現在必讀**：[模板規格 T1／T2／T8](specs/dxf-corner-brace-block-body-template/spec.md)：圖塊內全部本體、獨立性及可重用資格。
- **P0 現在必讀**：[模板規格 T5／T7](specs/dxf-corner-brace-block-body-template/spec.md)：連接失敗不重找及誤差界限。
- **P1 實作前閱讀**：[設計 D1–D7](design.md)、[任務 Stages A–G](tasks.md)；依修改模組閱讀分組 G1–G5、core R5–R9、scope R5／R6、visible R4／R7／R9。
- **P2 需要時再讀／現在可先跳過**：未修改的 RailTrack 列舉、端板多邊形 resolver、歷史數量表及 Solver；人工／Resume 實作時才追入其既有規格。

## 快速摘要

- 本次專注模板安全資格與重用，不修補一般分組流程。一個 INSERT 可以有多支角撐；模板須另以完整幾何清冊證明並保存全部可靠組、來源及獨立性，後續整份對回，不只保存當地成功的一組，也不重搜已證明本體。
- 保留當地有限來源、獨立 audit 及便宜的 Terminal cuts；省略合格後續實例的重型 graph／contour／outline anchoring／Ownership，不假稱已重新計算或 proved。
- 維持既有 0.5 mm 工程幾何及 12.0 mm 本體範圍長度差界限。無法事先提出足夠保守依據的圖塊不發布模板；不得逐次完整重算後才量誤差。
- 每組重驗目前 Waler／Strut、可見長度、外延、高程與權限。模板完整適用後的當地失敗保留本體及阻擋，不換候選；資格不符走原完整流程。
- 18B0 這類無法證明可重用的來源，維持目前完整辨識與既有結果；缺少加速證明本身不新增工程阻擋。端板線組合與真正第二支角撐的區分，留待後續獨立 change。

## 現況與目標

「本體組」指一支角撐及同一本體的替代幾何解釋；「獨立性」指不同組沒有會影響本體資格的有限支持、端板或 Ownership 依賴，不是只給不同組名。「模板」只保存本體與來源證據，不保存第一處的連接答案或權限。

| 項目 | 現況 | 目標 |
|---|---|---|
| 同 INSERT 多支本體 | 完整路徑部分可分組，模板只允許一組 | 首次列齊所有組，合格時整份保存、整份重綁 |
| 分組依據 | 一般 principal 證明仍可能依賴當地 admission | 一般分組保持；模板另查完整幾何清冊，不以關係失敗排除另一支，無法證明則不採用新加速 |
| 後續端部工作 | 模板命中仍完整建圖及分解 | 獨立性已證明者不重做重型分析，保留 cuts／來源檢核 |
| 連接失敗 | 可能清模板並完整重找 | 本體適用後只留下該組當地問題；其他組仍存在 |
| 幾何誤差 | 語料驗收界限不能保證未知輸入 | 建立及套用前具有可檢查的保守資格，未知者不採模板 |

## 主要流程

1. 沿原 root scope 取得完整 raw、physical supports 及一次獨立 audit。
2. 保持目前首次完整辨識，額外以完整幾何清冊檢查模板所需各組與未歸屬來源；保留未 admitted 候選，不按成功支數決定可重用集合。
3. 證明各組本體可靠、各組互不影響及既有誤差界限；必要的首次端部調查仍完整執行。無法證明者維持原完整路徑。
4. 後續相同內容、樣式與受支援變換的 INSERT，完整重綁所有組與來源；一組不能綁回時，整個模板不採用，完整處理 root 一次。
5. 資格成立後保留各組 cuts、逐組檢查當地連接；成功者正式化，失敗者保留本體、來源及 blocking unresolved，不回頭搜尋。

## 不變事項

- 同 operation、同實際 definition／有效內容／style、頂層 LINE 圖塊與正單位 XY 平移／Z 旋轉仍是必要資格。Nested、reflection、scale、array、clipping、散線與 composite 不擴張。
- 不跨 root、role／usage、elevation、authority 或 activity；每 root 仍建立自己的支持及 audit，不共用別支 scope／coverage／權限。
- 25.0 mm 完整 endpoint spread、近似重線政策、width／midline 公式、G2 完整路徑的兩層完整度排名、唯一關係、可見長度、每端 600 mm 外延及 Ownership resolver 不改。
- 分組成功不自動代表 Ownership 獨立。真共享端板、支持互斥、循環及未決依賴仍完整處理；也不得因同 root 或同 Waler 就要求無依賴的組共同重算。
- 模板資格證明與一般 G1／G2 分組及排名分離；不得把額外模板證明缺失傳回一般辨識，改變原 winner、formal、Ownership 或 diagnostics。已知一般分組缺口保留為後續事項，不宣稱本案已修復。
- 原始 bits／handles／leaf／path／linetype、全部有限 coverage、人工及高程資料保留。不新增 schema、持久 alias、跨操作 cache 或通用框架；不改 Solver、DXF、golden、saved corpus、核准 reference。

## Why

本體模板已省掉部分候選搜尋，但合格實例仍重複做昂貴端部分析。安全調查顯示，先完整分組並保存獨立性可以支持省略；原提案的單組資格、刪除 cuts 及只看當地 winner 則不足以安全採用。

## What Changes

- **2026-12-06 核准範圍修訂**：本 change 僅納入供模板使用的完整清冊／可靠本體／獨立性／誤差資格、多組模板及其必要 consumer 接線；移出一般 principal 分組缺口修補，不改一般分組或本體選擇行為。
- 建立者可以保存已由純本體證據可靠辨認、但當地連接失敗的組；不能從失敗或同分候選猜一支本體。
- 合格後續實例只省略重型端部分析；Terminal cuts、carrier witness、工程線選項／候選點及來源清冊保持。
- 以完整來源與已證明單位區分同 INSERT 的合法多模型，修正必要的來源檢查接線；不全面放行同 handle 多模型或刪除真實衝突。
- 診斷明示模板來源、各組來源重綁、獨立性依據、當地停止原因及重型 Ownership 未執行。此為調查紀錄相容性變更，不是複製首支 Ownership 結論。

### In Scope

模板專用的完整性證明與安全資格、可靠集合、有限來源／cuts／diagnostics 接線、當地及晚期失敗分流、私有 policy guard、人工／Resume 保全、逐筆正確性及正常完整效能驗收。不能取得完整證明者只拒絕新的省略路徑，沿用目前完整辨識，包括其既有可用本體模板能力，不關閉已成立的重用。

### Out of Scope

一般 principal／G1／G2 分組缺口修補、端板線假設與真正第二支角撐的新區分規則、新的工程容差、改 G2 排名公式、改 RailTrack／pair 列舉或 Body 量測、改 Ownership winner、混合部分模板與部分完整辨識的 root、輪廓模板搬移、跨 INSERT 共用 supports／audit、一般化拓樸框架、GUI／進度或雙圍令重構、資料與長期主規格更新。長期文件只列實作後任務。

### 後續獨立工作

- 一般分組缺口：細節線連接 A／B 兩套本體、當地只有 A admitted 時，原 principal 路徑可能將 B 收為落選。此缺口本次僅作「不得發布 A-only 新模板」的負例，未被修復；安全漏斗須拒絕，原完整流程保持。
- 18B0 類別：未來另立 change，研究端板線拼出的假設與真正第二支角撐的可驗證區分，擴大可安全重用的範圍。18B0 是調查案例，不能作產品 handle 白名單，也不因視覺上像端板而直接刪候選。
- 本輪只記錄上述後續方向，不建立新 change，也不將它們列成本案完成條件。

## Capabilities

### New Capabilities

無；更新既有六項能力。

### Modified Capabilities

- dxf-corner-brace-block-body-template：T1–T8 的完整多組集合、關係無關本體證明、資格及獨立性、cuts 保留、失敗、誤差與驗收。
- dxf-corner-brace-body-group-selection：G1–G5 的模板專用證明與一般分組分離、獨立性與共同 Ownership 適用分界、各組及診斷保全；不修一般 principal 缺口。
- dxf-corner-brace-end-plate-ownership：前四項要求的首次／完整路徑與合格獨立模板例外；resolver 本身不改。
- dxf-corner-brace-canonical-finite-support-core：R5–R9 的多組有限來源／cuts 與明確未執行重型分析。
- dxf-corner-brace-normalization-scope-proof：R5／R6 保留整 root 權限，區分模板不適用、當地失敗與 correctness failure。
- dxf-corner-brace-visible-finite-support：R4／R7／R9 的完整來源、cuts、真實 diagnostics 與人工保護。

## Impact

影響限 DXF 子系統的模板專用純幾何證明入口、block templates／activation、finite source adapter、Importer 來源檢查與 diagnostics。一般 body selection／ranking 結果保持。既有 DXF 責任與依賴方向不變；本 change 修訂模板 recognition policy 及當次 evidence contract，實作驗證後才更新 Architecture／Domain／Workflow 對應段落。

調查證據入口為 [安全報告](../../../../tmp/t8_safety_20261205/report.md)。後續限定控制已驗得：實際雙本體來源及獨立端板可逐組得到相同證據、共享端板反例沒有獨立分組證明、同組短線替代解釋有約 0.555562 mm 超界反例。Stage A已固定snapshot並保存控制、目前完整baseline及完整builder oracle，見[Stage A證據索引](../../../../tmp/skip_corner_brace_template_outline_reanalysis/stage-a-status.md)；不能冒稱新多組模板與省略路徑已完成整合。

歷史 8 prototype／67 template／1 fallback、76 formal／264 Bodies 與約 25–26 秒重型階段成本都是舊 snapshot 的觀察，不是新資格的承諾數量或節省秒數。提案前曾有整體重跑在並行雙圍令投影遇到BM1來源高程錯誤及程式變動，該次未完成World／Review，不算通過；其後Stage A已有新固定baseline，不在本案繞過或修該獨立工程邏輯。本次planning修訂保持A1–A4完成、整體4／27，未執行後續Apply或新的全檔效能驗收。


## 實作後驗證狀態

上段4／27是planning修訂時點的歷史紀錄。本輪經授權Apply後，已完成27／27與正式GUI回歸、完整資料逐欄核對及兩模式正常效能量測；實際分流58個省略重型後段、18個保留完整後段，18B0保持既有路徑。完整suite仍有具體分類的既存／資料／GUI問題，不能稱全綠。實際秒數、允許差異、證據與限制以[驗證報告](verification-report.md)為準；未sync、未archive，一般分組與18B0新辨別政策仍在本案範圍之外。

## 已確認決策與重新評估條件

既有誤差界限不放寬，不符合可重用資格者維持目前完整辨識；不預填可命中幾組。18B0 無法證明時屬正常模板資格 miss，不是本次必須解決的工程案例，也不妨礙其他合格來源重用。若新的省略路徑漏掉獨立本體／真正 blocker、改變一般分組結果、不能保留正常語料的 76 支正式結果與關係，或需新排名／工程容差／人工猜配，停止相應接線並提出具體差異。尚無待決工程政策；實際證明算法、私有型別與模組切分屬受上述驗收約束的實作選擇。
