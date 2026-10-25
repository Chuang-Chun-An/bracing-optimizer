# Waler source-topology recovery characterization

## 閱讀導航

- **現在必讀**：「Gate result」與「Changed sources」。
- **實作前閱讀**：「Method」與「Full source matrix」；這是 Task 1.4 的 before／after 證據。
- **需要時再讀**：各 unchanged source 的 method 欄；它們用於追溯 fixture coverage。

## Gate result

- 日期：2026-10-09
- boundary：`waler_topology_recovery_gap_mm = 5.0`
- fixtures：Y05、Y1A、`Y29_test.dxf`、`y29第一層.dxf`
- Waler exact source scopes：67
- changed scopes：4，全部位於 `y29第一層.dxf`
- 初始預期：W3、W7
- Characterization 額外發現：W4、W6
- 使用者決策：明確接受 W4、W6 一併復原，因此最終允許集合為 W3、W4、W6、W7。
- 集合外改變：無
- **結論：Task 1.4 hard gate 通過，可以進入 Task Group 2；後續若出現此集合外差異仍須停止。**

## Method

Characterization 在 pure recovery service 尚未接入 production extractor 時執行。每個一般 Waler recognition group 先以現行 `extract_waler_envelope_facts()` 取得 before，再模擬正式 authority order：qualified exterior／exact contour優先，只有exact unresolved才評估pure topology recovery，not-applicable時才回到既有component fallback。HATCH保持既有高authority。`single_line`在本報告的三態分類中列為`recognized`，並在method欄保留原始狀態。

比對欄位包括classification、authority method、outer faces與exact source grouping。下列四個changed scopes均為`unresolved → topology-recovered`，沒有其他classification、outer-face或grouping變化。

## Changed sources

### W3 — accepted

- fixture：`y29第一層.dxf`
- source handles：`19C7DB`
- before／after：`unresolved → topology-recovered`
- closure：`(1391891.000000000, 320130.000000000) → (1391891.246779215, 320129.980719513)`，`0.247531246839 mm`，low terminal

### W7 — accepted

- fixture：`y29第一層.dxf`
- source handles：`16AA71`, `16AA72`, `16AA73`, `19C33A`
- before／after：`unresolved → topology-recovered`
- closure：`(1353451.999998091, 348779.991047711) → (1353451.999998327, 348780.000000000)`，`0.008952288717 mm`，low terminal
- closure：`(1409951.999998327, 348778.500000000) → (1409951.999998327, 348780.000000000)`，`1.500000000000 mm`，high terminal

### W4 — accepted after characterization

- fixture：`y29第一層.dxf`
- source handles：`16A3E5`, `19C45E`, `19C493`, `19C619`
- before／after：`unresolved → topology-recovered`
- closure：`(1420326.990219967, 331929.980491879) → (1420327.011469903, 331929.980491905)`，`0.021249935962 mm`，low terminal
- closure：`(1420327.000000000, 332330.000000000) → (1420327.021249936, 332330.000000025)`，`0.021249935962 mm`，low terminal

### W6 — accepted after characterization

- fixture：`y29第一層.dxf`
- source handles：`16A3E7`, `16AA74`, `19C33B`, `19C33C`
- before／after：`unresolved → topology-recovered`
- closure：`(1353927.000000000, 348979.980491879) → (1353927.000000000, 348980.000000000)`，`0.019508120720 mm`，high terminal

## Full source matrix

| Fixture | Exact source handles | Before | After | Before method | After method |
| --- | --- | --- | --- | --- | --- |
| Y05 | `163D` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y05 | `1647` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y05 | `1650` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y05 | `964,968,969,AB1,AB8` | unresolved | unresolved | candidate_unresolved | candidate_unresolved |
| Y05 | `965,96A,96B` | unresolved | unresolved | candidate_unresolved | candidate_unresolved |
| Y05 | `971` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `97D` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `989` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `ABE` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y05 | `B12,B16,B17` | unresolved | unresolved | candidate_unresolved | candidate_unresolved |
| Y05 | `B13,B14,B15,C65,C6B` | unresolved | unresolved | candidate_unresolved | candidate_unresolved |
| Y05 | `B1D` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `B29` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `B34` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `C71` | unresolved | unresolved | hatch_exterior | hatch_exterior |
| Y05 | `C72` | recognized | recognized | single_line | single_line |
| Y05 | `C86` | recognized | recognized | connected_contour | connected_contour |
| Y05 | `C90` | recognized | recognized | recognized_component_envelope | recognized_component_envelope |
| Y05 | `C97` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y05 | `CA2` | recognized | recognized | single_line | single_line |
| Y05 | `E65` | recognized | recognized | hatch_exterior | hatch_exterior |
| Y1A | `CE83A` | recognized | recognized | connected_contour | connected_contour |
| Y1A | `CE83B` | recognized | recognized | connected_contour | connected_contour |
| Y1A | `CE83C` | recognized | recognized | connected_contour | connected_contour |
| Y1A | `CE83D` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `193` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `211` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `232` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `25E` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `260` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `284` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `43F` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `4BC` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `4E4` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `4E5` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `58D` | recognized | recognized | recognized | recognized |
| Y29_test | `603` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `63D` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `69C` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `69F` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `720` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `721` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `74` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `76` | recognized | recognized | connected_contour | connected_contour |
| Y29_test | `F4` | recognized | recognized | connected_contour | connected_contour |
| y29第一層 | `16A334` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A336` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A338` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A33A` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A33C` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A33E` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A340` | unresolved | unresolved | hatch_exterior | hatch_exterior |
| y29第一層 | `16A342` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A343` | recognized | recognized | connected_contour | connected_contour |
| y29第一層 | `16A344` | unresolved | unresolved | hatch_exterior | hatch_exterior |
| y29第一層 | `16A346` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A348` | recognized | recognized | hatch_exterior | hatch_exterior |
| y29第一層 | `16A3E5,19C45E,19C493,19C619` | unresolved | recognized | unresolved | topology_recovered |
| y29第一層 | `16A3E6,19C458,19C48D,19C48E` | recognized | recognized | connected_contour | connected_contour |
| y29第一層 | `16A3E7,16AA74,19C33B,19C33C` | unresolved | recognized | unresolved | topology_recovered |
| y29第一層 | `16A3FA` | recognized | recognized | mline_exterior | mline_exterior |
| y29第一層 | `16A3FB` | recognized | recognized | mline_exterior | mline_exterior |
| y29第一層 | `16A40B` | recognized | recognized | mline_exterior | mline_exterior |
| y29第一層 | `16AA6C` | recognized | recognized | mline_exterior | mline_exterior |
| y29第一層 | `16AA71,16AA72,16AA73,19C33A` | unresolved | recognized | unresolved | topology_recovered |
| y29第一層 | `19C7CB` | recognized | recognized | connected_contour | connected_contour |
| y29第一層 | `19C7DB` | unresolved | recognized | unresolved | topology_recovered |
