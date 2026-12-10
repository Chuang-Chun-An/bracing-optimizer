# 四檔逐欄驗收

## 閱讀導航

- **P0 現在必讀**：本頁「正式驗收結果」與「限制」。
- **P1 實作驗證前閱讀**：[完整逐欄與逐候選 JSON ledger](implementation-acceptance.json)，含支持、有效區間、分數、關係與來源對照。
- **P2 需要時再讀**：[比較器](compare_implementation.py)、`before/`、`after-final/` 與 `planned/` 原始 capture；不修改 reference。

## 正式驗收結果

證據階段：`final`；After 來源：`after-final/`。

逐欄比較固定 Before、目前 After、B1 602 筆 reference 與事前隔離計畫。

| 圖檔 | 正式 Before→After | Body Before→After | Admissions | 檢查通過 |
|---|---:|---:|---:|---|
| y1a | 52→52 | 156→156 | 156 | 是（19 項） |
| y29-first | 74→74 | 227→227 | 225 | 是（18 項） |
| y05-third | 60→76 | 602→602 | 602 | 是（105 項） |
| y05-first | 65→65 | 74→74 | 0 | 是（18 項） |

## Y05 第三層

- 602 筆完整 Body tuple 與 602 筆 admission facts 均逐欄符合 Before 及核准 B1；原 route、scope、provenance 保持。
- 原 60 支的工程幾何、所有 relationship／connection／contact position 保持；顯示 ID 重編與 admission 排序 590 個位置另列，不當作工程身分。
- 新增 16 支的 physical identity、寬度、中心線、支持、完整性分數、Ownership、關係與 contact 均符合事前隔離計畫；76 支均有唯一真實 connection。
- 602 筆 dispositions 為 76 筆成功 winner 與 526 筆成功 loser。387 筆原 stopped facts 的原診斷 payload 完整保留；逐筆核對唯一單位與成功正式關係，才投影為 nonblocking。
- B1 H1 8／8 outer Tracks／Body evidence 保留；18B0 保留 140 原始片段、32 physical supports、376 contours、winner 19 cuts／26 outlines。
- 所有其他角色的訊息全文、owner、handles、相對順序與 Review／Debug 事實保持。76 筆角撐 Review item 均 recognized，無角撐 completion error。

| 新增 root | Formal ID | Width (mm) | Winner score（總支持／共同支持 mm） |
|---|---|---:|---:|
| `corner_brace:15A5` | CB1 | 350.230946882 | 2586／1287 |
| `corner_brace:178D` | CB60 | 350.459779834 | 2598／1299 |
| `corner_brace:181D` | CB61 | 350.245800901 | 2405／1196.5 |
| `corner_brace:18AD` | CB62 | 350.494042523 | 2417／1208.5 |
| `corner_brace:18AE` | CB63 | 350 | 2598／1287 |
| `corner_brace:18AF` | CB64 | 350.461893764 | 2598／1299 |
| `corner_brace:18B0` | CB65 | 350.491601803 | 2417／1208.5 |
| `corner_brace:18B1` | CB66 | 350.496483244 | 2417／1208.5 |
| `corner_brace:1941` | CB67 | 350.46993519 | 2541.6／1270.8 |
| `corner_brace:19D1` | CB68 | 350.46993519 | 2541.6／1270.8 |
| `corner_brace:19D2` | CB69 | 350.494042523 | 2417／1208.5 |
| `corner_brace:19D3` | CB70 | 350.494042523 | 2417／1208.5 |
| `corner_brace:19D4` | CB71 | 350.472143532 | 2541.6／1270.8 |
| `corner_brace:19D5` | CB72 | 350.467726848 | 2541.6／1270.8 |
| `corner_brace:19D6` | CB73 | 350.494042523 | 2417／1208.5 |
| `corner_brace:19D7` | CB74 | 350.245800901 | 2405／1196.5 |

## 既有流程的派生差異

16 支新增正式本體各新增一筆高程事實及材料事實；原 153 筆高程與 153 筆材料事實逐欄保留。新事實的 subject 均對應同一組新增 physical identity。

下列 16 個 Strut 欄位均由 0.0 變為 1544 mm；依既有 `_corner_field_updates` 的 Waler 軸向投影公式獨立重算，其他 Strut 欄位保持。

| Strut／來源 | 欄位 | 新增角撐來源 |
|---|---|---|
| S1／CDF | `to_brace_to_waler_start_len` | `corner_brace:15A5` |
| S1／CDF | `from_brace_to_waler_end_len` | `corner_brace:18AF` |
| S1／CDF | `to_brace_to_waler_end_len` | `corner_brace:178D` |
| S1／CDF | `from_brace_to_waler_start_len` | `corner_brace:18AE` |
| S2／D05 | `to_brace_to_waler_start_len` | `corner_brace:181D` |
| S2／D05 | `from_brace_to_waler_end_len` | `corner_brace:18B1` |
| S2／D05 | `to_brace_to_waler_end_len` | `corner_brace:18AD` |
| S2／D05 | `from_brace_to_waler_start_len` | `corner_brace:18B0` |
| S4／FEB | `to_brace_to_waler_start_len` | `corner_brace:19D4` |
| S4／FEB | `from_brace_to_waler_end_len` | `corner_brace:19D1` |
| S4／FEB | `to_brace_to_waler_end_len` | `corner_brace:19D5` |
| S4／FEB | `from_brace_to_waler_start_len` | `corner_brace:1941` |
| S5／1011 | `to_brace_to_waler_start_len` | `corner_brace:19D2` |
| S5／1011 | `from_brace_to_waler_end_len` | `corner_brace:19D7` |
| S5／1011 | `to_brace_to_waler_end_len` | `corner_brace:19D3` |
| S5／1011 | `from_brace_to_waler_start_len` | `corner_brace:19D6` |

## 有限幾何與限制

| 圖檔 | Canonical RailTracks 檢查數 | 最大 endpoint spread (mm) |
|---|---:|---:|
| y1a | 364 | 2.2805730792461 |
| y29-first | 671 | 2.28057307936251 |
| y05-third | 1257 | 25 |
| y05-first | 4 | 12.0000000000055 |

沒有超過 25.0 mm 的 Canonical RailTrack。沒有改動 25 mm 規則、admission、Terminal／Ownership winner 或 Solver 規則。

效能維持 **inconclusive**。Capture wall time 在其他 capture／完整 suite 並行負載下觀察，不能解讀為加速或退化。

本報告僅驗證上述 capture 事實；不宣稱整份 DXF 無其他錯誤、完整 GUI suite 全綠或已可 archive。完整 suite 與 OpenSpec verification 另有報告。

Y05 第三層仍有 39 筆非角撐 blocking errors；未將其他角色既有問題當作本 change 已解決。
