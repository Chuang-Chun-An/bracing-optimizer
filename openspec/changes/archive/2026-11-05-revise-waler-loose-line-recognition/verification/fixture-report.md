# 圍令散線 exact-source 實圖比對

## 閱讀導航

- **P0 現在必讀**：本檔「結果」與「已確認政策差異」。
- **P1 實作前閱讀**：[逐來源證據](exact-source-comparison.json) 的 `waler_changes`、`line_sources`、`downstream_changes`。
- **P2 需要時再讀**：[修改前](before.json)、[修改後](after.json) 原始工程紀錄；完整量測、matching graph 與 normalized ownership 在 LINE debug evidence。

## 結果

| 固定圖面 | Waler 修改前 → 後 | 非 LINE 來源外緣事實不變 | 原 suppression 紀錄 |
| --- | --- | --- | --- |
| Y29_test.dxf | 20 → 20 | 20 組 | 相同 |
| y29第一層.dxf | 10 → 9 | 6 組 | 相同 |
| Y1A擋土支撐簡化版.dxf | 4 → 4 | 4 組 | 相同 |
| 670-CO-Y05-FW-圖紙 - 005 - Y05站 安全支撐系統 第一層支撐平面圖.dxf | 15 → 14 | 8 組 | 相同 |
| Y05第三層支撐平面圖.dxf | 8 → 8 | 8 組 | 相同 |

共 46 組非 LINE source facts 逐 exact handles 相等，包括原始外緣、正交寬度、provenance、virtual closures 與原 envelope 問題；不是只比 member count。五份原有 suppression 的 handle／完整 detail 逐項相等，Y05 第三層 DAF 的實體證據與原問題保留。

## 已確認政策差異

### Y29 LINE 外框

`16A3E5|19C45E|19C493|19C619`、`16A3E6|19C458|19C48D|19C48E`、`16A3E7|16AA74|19C33B|19C33C` 的 exact source 集合、正式接觸面、寬度及材料不變；方法改為 `loose_line_widest`，不補造 virtual caps。

| 完整來源首 handle | 兩條主要 rails | 正交寬度 mm | 起點差 mm | 終點差 mm | 全長間距變化 mm |
| --- | --- | ---: | ---: | ---: | ---: |
| 16A3E5 | 19C45E、19C493 | 400.0097540642573 | 0.009431656435481273 | 0.000348359601048287 | 0.019508120603859425 |
| 16A3E6 | 19C458、19C48D | 400.00975405934656 | 0.00007693668885622174 | 0.00985697346550296 | 0.019508116812062326 |
| 16A3E7 | 16AA74、19C33C | 400.0 | 0.000000000003637978807091713 | 0.009780033029528568 | 0.0 |

每組 maximum matching cardinality=1、axis-line count=0、support_count=2，因此沒有可靠多線對稱，以唯一最寬成立。其餘兩條 source-direct 端部線在競爭解析後歸屬為 detail。完整 supported set、major/detail ownership、remaining principal lines、competition facts 皆記於 JSON；上表僅摘錄 winner，沒有裁切失敗候選。

`16AA71|16AA72|16AA73|19C33A`（舊 W7）則保留為來源錯誤。長 rails `16AA72`／`19C33A` 的正交寬度為 `399.2650320358941 mm`，兩端差約 `0.004501612656895304`／`0.004521523289440665 mm`，但全長間距變化為 `1.4910475919173791 mm > 1 mm`。原 topology recovery 的 1.5 mm closure 合格不代表通過新 LINE spacing gate；禁止退回舊 fallback。

其直接下游 `16C283`、`16C32D` Strut 改用當次可用 Waler 集合完成原流程，端點及 terminal topology 的變化逐欄列於 `downstream_changes`；其餘主要是 W* 重編與候選來源標示，另有 `16C265` 約 `1e-10 mm` 的浮點尾差。未修改 Strut／Brace 辨識或連接規則。

### Y05 單線與保存狀態

新鮮辨識的 C72 原為 `existing_centerline`、寬度 unknown／0，現在沒有第二側合法外緣，僅建立 `WALER_LOOSE_UNPAIRED_SOURCE` 與來源辨識錯誤。原始幾何、handle、debug 仍在，沒有自動 exclusion 或假 Waler。後續 W* 名稱重新配置，實體目標沿 exact handles 重建。

原 Y05 Project 檢核保存了 `W9:C72`、`W10:CA2` 兩個自動單線 subject。保存來源保護仍優先於 block suppression；重新辨識時兩者均依新政策保留來源錯誤，不占 W*。來源 `1647` 的當次名稱由 W13 改為 W11，S14 排除重播測試仍檢查同一 `waler:1647`、原 Strut identities、11 筆人工 CornerBrace repair、原 template references 與原子提交，未按新 W* 猜配來源。

### 完整來源權限

新合格散線與既有完整來源重合時，既有去重資格只能產生散線來源待確認，不能把散線 handles 或 envelope 合進 prepared root／POLYLINE。此保護另以無法滿足精確 block boundary equivalence 的短縮雙 rail fixture 驗證：root 的 handles、外緣及正式接觸面保持，散線仍可定位為來源錯誤。

HATCH 沿用原 claims 與同組跨 layer evidence dedup 契約；不因上述 prepared-root 保護而新增 HATCH 來源集合例外。原對應分組測試與 HATCH suite 已重驗。

## 重現與資料範圍

修改前在接入 Importer 前執行；修改後使用相同五份 `tests/sample_dxf_assets.py` 圖面、同一 layer mapping 與 `DEFAULT_MATERIAL_SPECS`：

```text
.venv/Scripts/python.exe -m tests.waler_loose_line_characterization <before-or-after.json>
.venv/Scripts/python.exe -m tests.waler_loose_line_report
```

`before.json` 並未重跑或改錄預期。`--compact-existing` 只移除 candidate-point／line-candidate UI payload、非 Waler entity debug 與無關 modelspace type 清單；保留捕獲的全部工程 member 欄位、source facts、全部 messages 及 Waler debug。前後都採相同投影。生成 comparison 時，任何非 LINE source facts 或原 suppression detail 不相等都直接 assertion failure。

寬度固定 `[250,467] mm`，門檻固定 5／1／1 mm；這些圖面的材料未用來導出幾何範圍。額外純規則與匯入測試覆蓋空材料、RC-only、370 mm 非標準來源、鏡射多解、旋轉／反向及所有等號邊界。
