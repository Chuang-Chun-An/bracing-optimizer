# 設計：斜撐取得初始分區高程，並說明高程造成的未連接

## 閱讀導航

- **現在必須理解**：D1（初始化資格）、D2（高程加註的判斷方式）。
- **遇到特定模組再讀**：D3（兩條路徑不一致）只在處理 y29 26／25 差異時讀。

## 方案摘要

```text
D1 initialize_design_settings：selection_source ∈ {auto, unresolved} 才可由初始化指派
D2 斜撐連接（辨識路徑與 connect_components_to_walers 共用一個判斷函式）
   同高程篩選 → 原規則 → 未相接端點
     → 不分高程再判一次（同幾何規則）→ 唯一且被高程篩掉 → 加註
D3 比對 y29 辨識與重新連接結果，找出 1 支差異的原因
```

名詞對照：proposal 的「未解斜撐」＝ `selection_source == "unresolved"`（`candidate_points.py:670`，非 formal brace 時設定）；「加註」＝ 在既有訊息文字後附加的說明，代碼不變。

## 決策對照

| Decision | Requirement／scenario | task |
|---|---|---|
| D1 | 連接失敗的可靠斜撐仍須加入初始分區（全部 scenario） | 1.1、1.2 |
| D2 | 斜撐端點只因高程不能相接（兩端、一端、不分高程仍無法唯一、改高程後相接） | 2.1–2.3 |
| D3 | 辨識與重新連接一致 | 3.1 |

## D1：初始化資格

`dxf_import/initial_design_settings.py:initialize_design_settings` 目前 `if getattr(member, 'selection_source', 'auto') != 'auto': continue`。改為不在 `{'auto', 'unresolved'}` 才跳過。專案其他地方已把這兩個值視為「非人工」（`candidate_points.py:2148`、`dialog.py:5347`）。

規劃時以 monkeypatch 實測 y29（`tmp/brace-elevation_20261217/probe_fixA.py`）：斜撐 32 支加入 0 mm 區，`ELEVATION_MISSING_ROOT_CAUSE` 消失，錯誤 188 → 187。`waler_engineering_line_repair.py:657` 也會產生 `unresolved` 圍令，但那是人工修補流程中的暫態，全新初始化時不存在；實作時以範例圖前後比較確認沒有圍令被新指派。

## D2：高程加註

- 斜撐連接判斷有兩處：辨識路徑（`recognition.py` 約 2420–2440 的 terminal verdict 訊息，`eligible_relation` 依高程篩）與 `candidate_points.connect_components_to_walers` 斜撐分支（`eligible_walers` 依高程篩，約 895 行）。
- 新增一個共用小函式：給定 Brace、全部 Waler、高程 context、容差，回傳每個未相接端點「不分高程時唯一接到、且因高程被篩除」的 Waler 與雙方高程。內部呼叫既有 `resolve_brace_waler_connection(member, walers, tolerances)`，不另寫幾何規則。
- 訊息文字：在原訊息句尾（缺高程加註之前）附加「（起點碰到 W3、終點碰到 W5，但高程不同：斜撐 0.000 m、圍令 0.100 m）」。缺值寫「未設定」。代碼、severity、source_handles、member_ids 不變。
- `_retain_specific_connection_reasons` 保留辨識當下訊息時，加註隨原訊息一起保留，不另生成。

**實作調整（2026-12-17）**：辨識路徑的訊息在 `recognition.py` 產生時還沒有圍令顯示 ID（只有來源 handle），無法寫出「W3」。而使用者看到的斜撐連接訊息，辨識後一律再經過 `revalidate_elevation_relations`（未重新連接時走 committed 分支並保留辨識理由）。因此加註統一放在：
- `brace_waler_connection.elevation_blocked_brace_endpoints`：純判斷，對全部圍令以同一 `resolve_brace_waler_connection` 與容差重跑，只回報「在同高程圍令中未相接、不分高程時唯一相接、且該圍令高程不相容」的端點；
- `candidate_points.annotate_brace_elevation_blocks`：在 `connect_components_to_walers`（committed、atomic、一般三個分支）結尾，對該斜撐自己的 `BRACE_NOT_CONNECTED`／`BRACE_ONE_END_NOT_CONNECTED` 附加加註；
- `elevation_relations.revalidate_elevation_relations`：保留辨識理由後再套一次同一函式（已有加註則不重複）。
辨識與重新連接因此使用同一函式、同一幾何規則產生加註；`recognition.py` 不修改。

為什麼不改成「不分高程判斷再套高程」：主規格要求先篩高程再判唯一性，避免上下層重疊圍令互相競爭（y29 第一、二層圍令在平面上重疊）。加註只是事後說明，不回饋到判斷。

## D3：兩條路徑不一致

y29 在 D1 修正後，辨識 26 支「一端」／6 支「兩端皆未」，正式重新連接為 25／7。實作時先找出該支斜撐，比對兩條路徑的端點判斷（辨識路徑用 waler contact face terminal evidence；重新連接用 `resolve_brace_waler_connection`）。

- 若差異來自兩者對同一幾何的判斷規則不同，且可在斜撐連接內統一：依 spec「辨識與重新連接一致」修正，以辨識路徑（正式 terminal evidence）為準。
- 若差異來自其他流程（雙圍令、圍令包絡、DUPLICATED_COMPONENT 合併），暫停回報（proposal「尚未決定」）。

**實測結果與決定（2026-12-17）**：差異只有 y29 B21（handle 16A016）。斜撐終點在辨識前後座標不變；兩層圍令在平面上重疊（W6 第一層 0 m、W13 第二層 0.1 m，中心線相差 100 mm，寬 400 mm）。
- 辨識：排除不同高程的 W13 後，沿軸線在終點往回 257 mm 處穿過 W6 外側面 → 終點接 W6 → `BRACE_ONE_END_NOT_CONNECTED`。
- 重新連接：`_direct_resolution` 只看終點到中心線距離（320 mm > `connection_tolerance_mm` 250），延伸只往外不往回 → `BRACE_NOT_CONNECTED`。
- 屬「兩者對同一幾何的判斷規則不同」，但統一需要修改斜撐連接判斷本身，可能影響其他圖面連接結果。使用者決定：本案不改，另開新案「統一斜撐重新連接規則」，並表示兩邊規則應該一樣（工程上正確流程：斜撐 0 m 時終點接 W6；改到與 W13 同高程後接 W13）。
- 本案保證兩條路徑的高程加註相同（y29 32 支逐支比對相同）。

## Architecture Alignment

- 沿用既有 Architecture；改動限 `dxf_import`。不動 domain、algorithms、presentation。
- Single source of truth：連接結果仍由既有判斷決定；加註只讀判斷結果與高程 context，不另存。
- 依賴方向不變。

## Backward compatibility 與 persistence

- 保存格式不變。已存專案的分區設定不被初始化改寫（初始化只對全新來源）。
- 已存的 Review 訊息不改寫；重開重新辨識後依新規則。

## Rejected alternatives

- **不分高程判斷連接、只在最後套高程**：違反主規格篩選順序，會讓上下層重疊圍令產生假競爭。拒絕。
- **初始化依幾何推測斜撐屬第二層**：屬自動判層，超出範圍且無規格依據。拒絕。
- **新增訊息代碼**：會改變分類與阻擋統計；加註已足以說明。拒絕。
