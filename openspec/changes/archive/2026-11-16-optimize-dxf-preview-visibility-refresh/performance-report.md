# Strategy A 效能與正常畫面驗收

## 閱讀導航

- **P0 現在必讀（3項）**：「結論」「配對時間」「工作量與正確性」。
- **P1 實作前閱讀**：[design](design.md) D2／D3／D6、[delta](specs/dxf-review-layer-visibility/spec.md) F3／F4／F7、下列 Pan 分階段驗收。
- **P2 需要時再讀**：evidence/apply 的原始 JSON、腳本及 [performance-summary.json](evidence/apply/performance-summary.json)。歷史 audit 及非 scope Solver／renderer 實驗可先跳過。

## 結論

Role／Elevation 都採 Strategy A：FULL 路徑的舊 source visibility 整批 `itemconfigure` 從每次1,115～1,118降為0；source visibility 從兩次降為最終場景一次。每次切換仍完成一次必要 FULL，member／error／candidate 的正常最終重建及原 native 資源量保留。

同條件單批量測中，Role total median 從198.98降為139.57 ms（觀察下降29.9%）；Elevation 從211.11降為156.53 ms（觀察下降25.9%）。這些 total 包含原 probe 的 gap observation／Tk drain，非螢幕呈現時間或固定機器效能保證。FULL renderer 自身 median 沒有降低；本次改善的是 FULL 前的無貢獻舊畫面更新及相應 Tk 工作，未引入 local B／C。

## 配對方法

使用 Planning 的 Y1A recognized-input／source、Python 3.12.6、Tk 8.6.13、Canvas 1000×600、相同 bounds／filters。source hash、seed hash、尺寸、選定 S1、有效高程0與來源982 geometry／68 text完全一致。

修改前版本由 `evidence/apply/before/dxf_import/dialog.py` 在獨立 process 載入；修改後使用正式目前 dialog。兩者都不修改其他 production 或 cached input，偏好路徑隔離，不提交／保存正式資料。每個版本均跑 Role on→off→on、Elevation all→0→all；no focus、focus source、selected member、pending pick_start 四種 context，各一組低干擾時間及一組診斷，共32操作／版本。

每次在計時結束、診斷 patch 移除後，以獨立 unmapped Canvas 的正常 FULL renderer 比較 visible native 類型、座標、style、order及member／error／candidate hits。兩版本各32／32等價；正式 serialization、selection、focus、viewport相同，callback errors=0。

原始資料：[before-paired](evidence/apply/before-paired/current-baseline.json)、[after-paired](evidence/apply/after-paired/current-baseline.json)。`evidence/apply/before/current-baseline.json` 是最早的實作前觀測，沒有本次逐操作 reference hook，因此不混入以下配對統計。重現腳本為 [measure.py](evidence/apply/measure.py)，`before-paired`／`after-paired` 參數；它只切換讀取 snapshot，未對產品加入 feature flag。

## 配對時間

每類低干擾 n=8，涵蓋兩方向及四種 context；中位數單位ms，診斷 samples 不混入 latency 統計。

| 操作 | handler 前→後 | Tk drain 前→後 | raw total median 前→後 | total 範圍 前→後 |
| --- | --- | --- | --- | --- |
| Role | 13.22→0.42 | 181.87→135.75 | 198.98→139.57 | 196.6～337.8→132.1～181.6 |
| Elevation | 15.41→0.45 | 190.47→152.29 | 211.11→156.53 | 201.7～225.3→141.5～180.8 |

這三種 median 不可相加；total 另含 gap observation。診斷 inclusive FULL renderer median：Role 105.38→108.36 ms、Elevation 110.39→111.47 ms；inclusive 子函式時間也不可相加成 total。可觀察到 handler 與 Tk 排空減少，推測避免中間舊畫面的重繪也降低了排空成本，但本次未做 compositor／Tk paint 細部歸因，不把全部下降都歸因為 Python helper 自耗時。

單批 before→after 的順序、桌面遮擋與其他系統負載未做隨機化控制，每個方向／context僅一次低干擾樣本；不估 p95、不宣稱穩定 FPS或固定百分比。完整32份原始資料包含診斷 outliers，未刪除較慢的 context。

## 工作量與正確性

| 指標 | 修改前 | 修改後 | 判定 |
| --- | --- | --- | --- |
| pre-FULL itemconfigure | 1,115（無focus）／1,118（該focus） | 0（全部context） | 確定的整批舊 visibility 寫入消失 |
| source visibility calls | 2 | 1 | 保留最終正常 FULL 投影 |
| FULL count／純切換 | 1 | 1 | 未以零 FULL 改變策略 |
| member／error／candidate rebuilds | Y1A各1／1／1 | 各1／1／1 | 原新場景工作保留；Y1A error集合為空 |
| Role error invalidations | 各3 | 各3 | 保留request／正常新場景安全失效 |
| Elevation error invalidations | 各4 | 各3 | setter重複失效合併，沒有省略最終索引 |
| member／candidate／error最終命中 | 正常FULL reference | 正常FULL reference | 64／64 comparisons等價 |
| 最終native count | 各context／方向基線 | 對應樣本完全相同 | 不取消裁切或增加圖元來換速度 |

no-focus native create／delete 對照（每項前後完全相同）：

| 類別 | Role off 建立／刪除 | Role on 建立／刪除 | Elevation兩方向 建立／刪除 |
| --- | --- | --- | --- |
| source geometry lines | 1029／1029 | 1029／1029 | 各1029／1029 |
| auxiliary geometry lines | 18／18 | 18／18 | 各18／18 |
| source text（auxiliary layer） | 68／68 | 68／68 | 各68／68 |
| engineering lines＋labels | 290／320 | 320／290 | 各320／320 |

沒有刪除正常 FULL 的 source geometry／text、engineering、selection／focus／tool、layer order、prepared finish／mask。candidate hits 在request時不清空／重建，pending IDs不改；non-FULL partial控制保留candidate hit物件且FULL仍0，只有受影響error index在partial完成後建立新證據。

Y1A沒有unresolved error／critical，也沒有多個有效高程。新增native tests及既有elevation／prepared／interaction fixtures補查多高程、shared source／qualified candidate、非空error、selected／focus、Column／Waler／CornerBrace工具與生命週期，不能將空集合Y1A結果當作這些產品情境已涵蓋。

## Filter 後 immediate Pan 分階段

[pan-after 原始資料](evidence/apply/pan-after/current-baseline.json) 另跑 no-focus／pending-tool × Role／Elevation，共4個Y1A序列。intent後尚未idle flush就以同次Pan press採用filter FULL，再first／sustained／release；正常FULL reference在持續段及release後比較，正式serialization及selection不變。

以下total包含該階段handler與Tk排空，單位ms：

| context／操作 | intent | press採用filter FULL | first Pan | sustained | release | FULL序列 |
| --- | --- | --- | --- | --- | --- | --- |
| no-focus Role | 0.4 | 139.2 | 70.8 | 89.6 | 143.7 | 0／1／0／0／1 |
| no-focus Elevation | 0.7 | 212.5 | 80.6 | 79.5 | 195.7 | 0／1／0／0／1 |
| pending-tool Role | 0.5 | 193.7 | 78.2 | 84.7 | 176.1 | 0／1／0／0／1 |
| pending-tool Elevation | 0.5 | 208.1 | 89.6 | 73.9 | 180.6 | 0／1／0／0／1 |

每個序列整體FULL=2：filter採用1次、既有有位移release 1次；**沒有額外preparation FULL**。重複release為0 FULL、約0.2ms。這不是既有selection B2序列：後者仍維持selection／press／sustained=0，release=1，由原回歸驗證。

Pan計時揭露了首步／持續段仍有70～90ms量級Tk排空，以及release停頓；本change不優化Pan、不宣稱<50ms或流暢目標已達。沒有調整8ms timer、margin／budget／ratio、release policy或coverage guard。

## 失敗與回歸證據

render failure／drawing／closed／hidden／無效尺寸／destroy時，gate不使用stale hits、不修改selection／draft；failure不認證完成，不自動循環重試。明確正常重畫可恢復。快速request及舊generation不能清除新pending。

最終測試結果與逐scenario對照見 [verification.md](verification.md)；不把mock／fixture修正或初次red測試當產品成功，也不刪除失敗日誌。Source Outline只作正確性控制，沒有納入本performance target。
