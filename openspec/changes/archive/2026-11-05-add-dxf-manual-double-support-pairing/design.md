# 正式雙路設定管理與人工配對設計

## 閱讀導航

- **P0 現在必讀**：「方案摘要」「決策對照」及 D1～D3，掌握設定定義、兩層占用及整批草稿。
- **P1 實作前閱讀**：重建讀 D4、保存讀 D5、介面讀 D6、舊 auto 操作與可逆重建讀 D7；對應規格見下表及 [tasks.md](tasks.md)。
- **P2 需要時再讀**：「白箱依據」「風險與取捨」「相容與導入計畫」及[高程 delta](specs/member-elevation-connections/spec.md)。可先跳過 Solver 搜尋與其他辨識修補。

## 方案摘要

Workflow 分別擁有人工 pair 定義集合及既有 auto compatibility decisions；純 operations 建立完整 automatic candidate graph，派生唯一 auto settings，再與經 assessment 的人工定義形成正式設定投影。UI 僅管理這個集合，沒有 candidate acceptance。

人工定義存在即 configured；current valid／invalid 是重驗 outcome。清單列包括有效自動／人工設定及保留的失效人工定義；只有有效正式集合供下游共享。占用則額外保留可識別的失效人工來源，防止 partner 被自動替換。

## 決策對照

| Decision | 影響 Requirement | 任務組 |
|---|---|---|
| D1 分開自動圖、人工定義與正式投影 | [候選分層與正式清單](specs/dxf-double-support-recognition/spec.md)、保存 | 1、2 |
| D2 正式 occupation 與人工 partner-selection authority | [一支最多一組](specs/dxf-double-support-recognition/spec.md#requirement-每支支撐最多只能有一組已設定雙路關係)、人工 assessment；[高程 delta](specs/member-elevation-connections/spec.md) | 1、2 |
| D3 add／remove／exclude 的整批設定草稿 | [草稿原子套用](specs/dxf-double-support-recognition/spec.md#requirement-雙路設定草稿必須整批原子套用) | 3 |
| D4 自動撤回、人工失效保留與原 pair 恢復 | [canonical 安全重建](specs/dxf-double-support-recognition/spec.md#requirement-候選必須隨-canonical-review-state-安全重建)、正式效果 | 2 |
| D5 v1 只保存人工定義及來源 | [人工來源保存](specs/dxf-double-support-recognition/spec.md#requirement-人工配對必須依來源身分保存與安全恢復) | 4 |
| D6 四欄正式管理與兩個搜尋下拉選單 | [Review 呈現](specs/dxf-double-support-recognition/spec.md#requirement-review-必須呈現狀態原因與操作限制)、人工新增 | 5 |
| D7 普通 auto rejection 與已確認的人工重建入口 | [移除與可逆重建](specs/dxf-double-support-recognition/spec.md#requirement-移除設定與重新建立必須可逆) | 3、4、5 |

## 白箱依據與產品變更

動機見 [proposal.md](proposal.md)「Why」。本輪只修 planning，不更動以下程式。

- `support_pairing.detect_double_support_candidates()` 已保留完整幾何圖、三種 topology outcome 及 one-to-many ambiguity；當前 candidate 的 accepted 只是既有內部 contract，不能直接作新設定 UI。
- `dialog.py` 的 `_open_double_support_settings()`、`_toggle_double_support_settings_candidate()` 及 `tests/test_dxf_review_settings.py` 已明確表達使用者可拒絕自動 pair；不是從新清單自行推導 auto 可刪。
- `review_workflow.commit_double_support_candidates()` 與 `double_support_decisions` 支援 source pair → bool 的接受／拒絕與 revision guard。目前恢復拒絕 pair 的產品入口只有同一候選清單切換，未找到獨立恢復操作。
- `support_pairing.revalidate_explicit_double_support_targets()` 目前把一些非 Waler 失效包成 pending_waler 並可能移除競爭候選。新分層不得沿用這種混合語意：高程失效是人工設定 outcome，自動圖仍完整。只修本案必要接點。
- `DoubleSupportCandidate.is_formally_accepted`、association、Project rows 與 initial grouping 已有共用效果 boundary，保留下游規則，改由有效正式關係餵入。
- 既有 Domain axis validation 已有 5°／5 mm，中心高程要求有效整數 mm 完全相等；本案只重用。Project 轉換亦有既有共同方向處理，不改 Solver 或 station 規則。
- 本 change 尚未實作；前版 manual v1 中的接受欄只是未部署草稿，不存在需要遷移的 production manual format。真正需兼容的是現存 auto decisions。

## 目標與非目標

將「哪些候選可能成立」「誰已設定與誰配對」「目前效果是否有效」三件事分離。人工新增可解 partner selection，但不能以其來源優先覆蓋另一正式 pair。UI 不持有第二份正式 state，不評估工程幾何。

不建立候選審核頁、不變更辨識／Solver 門檻、不新增幾何編輯或資料遷移，不處理其他 changes 的重構。

## D1：人工定義為 authoritative set，自動圖與正式投影分離

### 權威資料與派生資料

| 資料 | Owner／語意 | 保存政策 |
|---|---|---|
| 人工定義集合 | Workflow；unordered normalized source pair 存在即 configured，來源 manual | 只保存 pair 定義 |
| 舊 auto decisions | Workflow；原 source pair → bool 的 internal compatibility／普通拒絕 | 維持原區塊，不轉成人工 |
| automatic candidate graph | recognition／純 operations；全部 eligible、pending、incompatible、competing edges | 重新辨識的派生事實 |
| uniquely resolved auto settings | 從完整圖、目前必要事實與舊普通拒絕派生 | 不新增第二份可寫 auto registry |
| manual current outcomes | 從定義及當前工程 facts 重驗 | valid／invalid、量測與原因不作權威保存 |
| formal setting rows | 唯一 auto 設定 + 人工定義 outcome（含失效／orphan） | immutable UI projection |
| active formal pairs | 有效 auto／manual 的共同下游集合 | 只派生，不讀 UI acceptance |

來源 pair key 是兩支完整 normalized handles 的排序 tuple，不用顯示 ID 或 subset 猜配。人工與 auto=false 相同 key 可以同時存在：前者表示人工已設定，後者表示不由自動規則正式化，兩者是不同 authoritative facts，不是兩份可變 acceptance。普通 auto=false 不能把 manual 定義變成無效。

先以完整圖判斷 auto 唯一性，不能先挑 winner／刪 pending 邊來假造唯一。正式投影只收唯一、有效、未被普通拒絕排除且成員未由既有設定保留者。已有人工定義同 key 只有一列人工來源；這是同一 pair 的定義歸屬，不是用 manual 優先去替換另一既有 auto 設定。

現有 candidate 類型可繼續作 recognition DTO；新增 formal-setting DTO／純投影，不能把整個候選集合直接 expose 為設定列。現有 accepted 欄與 predicate 名稱若為相容需保留，只能封裝於 legacy adapter／下游有效關係 boundary，不成為新產品命令或人工保存欄位。未唯一 auto 的舊 true 仍保存，但不授予新 formal setting；其來源與需處理原因走 diagnostics。

### 未採方案

- 把 pending 候選留在清單等使用者接受：違反已設定清單語意。
- 以一張含接受旗標的統一 registry 表示所有資料：會重新混淆人工定義存在、auto compatibility 與 current validity。
- 將人工資料只 append 到 candidate DTO：重建會遺失且不能保留 orphan 設定。

## D2：Formal occupation 與 partner-selection authority

### 兩層唯一性

Automatic ambiguity 由完整 graph 決定，只限制自動能否產生設定；未正式 edge 不占用任何 Strut。

設定 occupation 由有效正式 pair，加上尚未移除 committed manual 對可識別來源的 reservation 組成。每支目前 Strut 最多一組設定，不論來源。一組失效 manual 只保留來源意圖，不產生第二個有效 SharedLayoutGroup。Orphan 缺失來源不建虛構 current member；已唯一識別的真實來源仍可被原人工定義保留，其餘不猜配。矛盾保存資料不以順序選 winner，保留 raw 問題而非建立重複正式列。

新增 assessment 使用**當前草稿**的 occupation，既有 S1/S2 未明確移除／排除前，新增 S1/S3 必須回報原組合。不能因新 pair 是 manual 就解除 auto 或其他 manual；先移除再新增可在同次交易完成。

### 工程 assessment

純 assessment 重用完整來源／role／現存 Strut、可靠非退化軸線、有效同高程及同次 terminal facts。以既有 canonical direction normalization 比較 exact Waler pair：W10→W20 與 W20→W10 等價；W10/W20 與 W10/W21 不因 chain／type 等價。

Axis facts 呼叫既有 `validate_support_axes(..., length_tolerance_mm=LENGTH_TOLERANCE_MM)`，使用現行 5°／5 mm 與比較政策；高程透過既有 readings／same-elevation predicate 完全相等，缺 context 不得豁免。自動 1,000 ± 150 mm／預設 2°／90%／250 mm 另作 reminders，實際設定不是 UI hardcode。

若 S1 有 S1/S2、S1/S3 未正式 edges，合法人工指定 S1/S2 是 partner-selection 的明確裁決，不受這些 edges 阻擋。它不能解來源、Waler、高程、幾何或 occupation blocker。問題投影可保留未選 edge 為背景／已人工解決 provenance，但該已解 partner 問題不再阻擋正式效果或完成；其他工程 blocker 原樣保留。

## D3：正式設定集合的 add／remove／exclude 草稿

開窗取得 revision baseline、人工定義、唯一 auto 設定及舊 compatibility snapshot。UI 保存同一份 typed draft，命令為新增人工定義、移除人工定義、排除正式自動 pair，不提供接受切換。

小視窗加入只改外層草稿。草稿新增來源人工、狀態待套用；其候選前史不影響已完成 assessment。外層取消／X 丟棄整批，小視窗取消只丟自身輸入。選取／搜尋不改 canonical state。

套用時：

1. 檢查 revision／待提交來源排除，重解完整 source keys，不信任 UI 的 ID／通過旗標。
2. 比較完整集合與 baseline；新加再刪、刪後同定義加回而最終語意等同為 no-op，不製造普通拒絕。
3. 對所有保留設定重算 outcome，所有新增均須正式合法；baseline 已保存失效人工可留待修復或移除。重驗整份最終 occupation，每支最多一組。
4. 在隔離 state 形成 manual definitions、普通 auto rejection delta、自動圖及 formal projection。已存在 auto 不能被新 manual 搶走；只有草稿明確排除後才釋出。
5. 重建 association、有效 SharedLayoutGroup、initial grouping 所用關係、diagnostics 與 confirmation signatures，全部成功才一次換入 live state 並增一次 revision。
6. 實際 initial Zoning 執行保留既有完成交接時機。成功後使用原刷新；失敗保持 live state 及草稿，stale 要求重開。

移除 baseline manual 留普通 auto=false；移除新加未提交 pair 只撤新增。排除 baseline auto 使用相同普通拒絕 adapter。沒有「保留人工但不接受」模式，也不保存一份可任意切換的 UI 有效旗標。

## D4：來源 lifecycle 與共同正式效果

Canonical endpoint、Waler contact、geometry、高程、排除／復原及重新辨識後：

- 自動：重建完整圖及唯一投影，不再唯一即撤回自動正式列與效果，問題回 diagnostics；不保留待接受列。
- 人工：依原 source pair 重驗，合法維持；失效則保留清單定義及原因、暫停全部正式效果，依既有 unresolved contract 令 can_import=false。來源仍可識別時保留設定 occupation，不自動換另一個 partner。
- 同原 source pair 修復後重驗恢復，不需重新選兩支，不以舊量測當事實。
- 來源全缺失保留可移除 orphan record；不建立不存在的 Strut 或猜測 occupancy，沿既有未解決保存／復原 contract 處理。
- 未正式的 graph edges 可以持續診斷，但不能封鎖已通過 assessment 的 manual partner selection。

整合接點包含 Workflow result adoption／rebuild、`elevation_relations.py`、`candidate_points.py`、`waler_contact_adjustment.py`、`waler_engineering_line_repair.py` 與 source exclusion／restore。純函式接收 immutable 定義 context，不依賴 Workflow 或 Dialog，也不能自行改另一份 registry。

Active formal pairs 是 association、`DXFImportResult.to_project_rows()`、summary／diagnostic projection 及 initial grouping 的單一有效關係入口；現有 `is_formally_accepted` 若保留只是此邊界 adapter。Column 各 lane station、Beam 自己的 crossing、canonical direction 與材料兩份等原契約不變；不可把人工定義自身當成有效效果。

## D5：人工 v1 只保存定義，兼容舊 auto decisions

新可選區塊：

```json
{
  "manual_double_support_pairs": {
    "format_version": 1,
    "pairs": [
      {
        "first_source_handles": ["HS19"],
        "second_source_handles": ["HS36"]
      }
    ]
  }
}
```

區塊語意固定 origin=manual，pair 存在即 configured。兩支完整 normalized identities 作 unordered key，確定性排序保存。人工 v1 沒有接受值，也不保存 current validity、狀態、原因、量測或 candidate ID 作權威；來源與定義是唯一事實。

本 change 尚未實作，前版 planning 的接受欄不是已部署格式，不虛構 migration。Project schema 5／Review version 2／row shape 不變。舊檔缺人工區塊即空集合；既有 `double_support_decisions` 的 auto bool 讀取、序列化及相容問題保留，不能將歷史人點接受的 auto 誤轉 manual，也不能讓舊 true 繞過新自動唯一性。

相同 fingerprint 續作依當前來源、軸線、高程及 terminal facts 重驗，不因顯示 ID 重編而失配；失效人工仍保存定義，修復即可恢復。普通 auto=false 可與同 key 的新 manual 定義共存，不能把這種合法分工誤判資料衝突。

格式未知、來源不完整、自我 pair、來源碰撞或重複 occupation 保留為不可安全恢復診斷，不任選 winner或讓覆存靜默遺失；raw 衝突紀錄不是兩組合法 formal settings。Completed Project Open／Save 只往返資料，不重算 rows／station／成果。

Changed fingerprint compatible recovery：舊 manual 只保留供檢視的 requires_review entries，不能搬入當前設定集合／occupation／效果，即使 handles 看似相同；使用者在新內容明確人工重建。既有 auto compatibility recovery 與摘要互斥分類沿原契約，最終 formal projection 仍要求目前自動唯一性。此政策不改 critical-member matching 或高程恢復規則。

## D6：四欄正式設定 UI，舊圖片只留佈局參考

`ui-mockup.png` 本輪不改，是舊五欄草圖；其接受欄、未接受列、相關統計及文案已失效。以下文字是本案 UI contract：

| 第一支撐 | 第二支撐 | 來源 | 狀態 |
|---|---|---|---|
| S01 | S02 | 自動 | 有效 |
| S19 | S36 | 人工 | 有效 |
| S11 | S12 | 人工 | 失效：高程不同 |
| S21 | S22 | 人工 | 待套用 |

前三列示意 committed 設定投影，末列示意新增草稿；圖片的範例 ID 不具權威。一般操作為人工新增、移除人工配對、取消、套用。依 D7 白箱，選自動列時同一來源對應操作位置改顯示排除自動配對；不是額外候選審核功能。列表選取不改設定，Space 不切換任何接受旗標。有效／失效統計分開，不提供未接受狀態。

詳細資訊預設收合；選取列可看量測、Waler、高程、來源及 reminders。人工失效原因直接可見；自動 pending／incompatible／ambiguous 統一由現有 Review 問題資訊追查。舊 auto explicit 指定若已失效，其原「取消原指定」解除能力保留為明確的問題處理命令，不讓 pending 重新出現在正式清單，也不提供恢復／接受命令。

新增小視窗維持第一／第二支撐搜尋式 combobox、摘要、詳細資訊、取消／加入。選項只提供可安全解析的既有 Strut，已占用項不列為可用；若搜尋命中已占用 ID，直接顯示已與誰設定及先移除提示，不讓任意文字變成可選資料。每次加入／套用仍從來源與草稿重驗，不能只信任選項過濾。

加入即建立設定草稿，不另勾一次；只有外層套用才生效。外層只開一個小視窗，重開 focus；小視窗 X／取消只丟自身，外層 X／取消關閉子窗並丟整批。失敗不關閉草稿，stale 提示重開。沿既有 ttk／Windows 字型縮放，不新增預覽／定位或圖面選取，不由 UI 重新計算工程資格。

## D7：普通拒絕 adapter 與可逆重建，產品決策已確認

### 拒絕能力的依據

主規格「Review 必須呈現狀態、原因與操作限制」、目前 Dialog 的接受／不接受命令、Workflow bool decisions 以及 Review settings 測試明確支持使用者拒絕 auto pair。因此將正式 auto 列的現有拒絕能力改成排除自動配對，是已授權的等價 command；不自行推論可以刪所有來源資料或改工程關係。

### 移除與重新建立

- 移除 committed manual：刪定義、寫同 key 既有普通 auto=false；圖仍保留，但同 pair 不立即回正式清單。
- 排除 formal auto：寫同一 adapter 的普通 false，草稿提交後移除 auto 列／效果。
- 移除新加尚未提交的 manual：只取消新增，不寫 false。
- **使用者本輪已確認**：恢復同組一律用人工新增，來源人工；只要無 occupation 且 assessment 合法就可建立。普通 auto=false 不是工程 blocker 或 occupation。
- 不另設恢復自動配對頁、不保留隱藏 true 切換。重建後可保留原普通 false；它仍只抑制自動路徑，不抑制該 manual 定義。
- 重新移除這組 manual 時仍回到同一普通 false；沒有第二種 tombstone、啟用旗標或恢復規則。

### 未採方案

自動刪除原組合以容納新 partner 會違反 occupation；移除後靠 auto default 立即放回會讓操作無效；繼續保留 checkbox 會恢復候選審核語意；新增隱藏恢復操作不符合使用者已確認的人工重建方式。

## Architecture Alignment

沿用既有 Architecture，沒有新 dependency direction。Presentation → Review Workflow → 純 DXF operations／Domain；Recognition 不依賴 Workflow／Dialog，Application 不 import pairing 私有 helper。

| Owner | 責任 |
|---|---|
| Dialog | 四欄 projection、兩視窗、typed 設定草稿、搜尋與明確 commands |
| Workflow | manual authoritative definitions、舊 auto compatibility、交易／確認與持久化協調 |
| 純 pairing／models | 完整圖、唯一 auto 投影、manual assessment、occupation 與 immutable DTO |
| Domain | 重用高程／正式 axis predicates，無新增規則 |
| Application／既有 consumer | 同一 active formal pairs 的 association／SharedLayoutGroup／initial grouping 交接 |

Manual definitions 與 auto compatibility 分別描述不同事實；current validity／UI rows／有效集合是派生 projection。不能把三者各保存一份可寫值而產生 drift。

## 風險與取捨

- [候選圖冒充設定集合] → 各層 DTO 分離，未確定 auto 僅問題投影。
- [其他重建入口遺失人工定義] → D4 所有接點攜帶 immutable context，變更後重驗。
- [partner 歧義被誤當 occupation] → candidate edges 永不占用；manual 僅裁決 partner，工程 blocker 獨立。
- [失效人工來源自動換 partner] → 定義／可識別來源保留，修復或明確移除才改關係。
- [manual 移除永遠無法重建] → D7 已確認人工新增同組，普通 false 不阻擋；清單不放拒絕列。
- [舊 true 讓 ambiguous auto 偷渡] → 舊檔讀取保留但新 formal projection 強制目前唯一性；必要問題仍可解除／處理。
- [圖片誤導實作] → 五份文件都以四欄文字為準，圖片明確標記過期而不改圖。
- [使用者誤以為配對等於有解] → 不宣稱 Solver 有解，後續 Main／Solver gates 維持。

## 相容與導入計畫

先建立 formal 定義／assessment／occupation，再接完整圖及唯一投影、canonical rebuild、集合交易與保存，最後接四欄 UI。後續實作階段才執行 focused／boundary／整合測試及 Windows 縮放驗收，本輪不執行。

新程式讀舊 auto-only 檔；不承諾舊執行檔可完整重存新 optional 區塊。無 Project schema migration、無正式 asset 變更；不能以舊程式重存或刪人工區塊當回滾。未來確實改變的 Workflow／owner 文件在實作驗證後才按 tasks 更新，本輪不修改長期 docs。

## 待決事項

無待使用者確認或待決工程問題。唯一曾需確認的「普通 auto=false 之後如何恢復」已由使用者選定人工新增、來源人工；確切函式命名與視窗尺寸僅為實作選擇。
