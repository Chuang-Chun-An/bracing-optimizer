# 來源高程入口移除實作任務

## 實作前閱讀

| 優先級／任務群組 | 現在要讀的文件與段落 | 驗證目的 |
| --- | --- | --- |
| P0 現在必讀：全部群組 | [proposal.md](proposal.md)「快速摘要」「Out of Scope」；[design.md](design.md)「方案摘要」「決策對照」 | 只移除來源操作；保留圍令兩組及既有工程規則 |
| P1 實作前閱讀：群組 1 | design D2、D3；[操作 delta](specs/member-center-elevations/spec.md)「個別修改」；[連接 delta](specs/member-elevation-connections/spec.md)「舊來源高程及已分離構件可續作」 | 限制使用者命令，不破壞目前構件、session-only 或來源恢復 |
| P1 實作前閱讀：群組 2 | design D1；操作 delta「四組高程視窗」「個別修改」 | 移除兩處來源 UI，保留四組及構件欄位 |
| P1 實作前閱讀：群組 3 | design D3、D4；連接 delta 全部 Scenario | 檢查磁碟續作、圍令跨組與 Y1A 整合 |
| P1 實作前閱讀：群組 4 | proposal「Impact」；design「Architecture Alignment」；本文件「驗證命令與完成紀錄」 | 文件與實作一致、OpenSpec implementation verification |
| P2 需要時再讀 | 主保存規格「實際高程須有唯一來源」「相同來源重建須恢復個別高程」；圍令主規格分類與跨組不合併段落 | 只在對應恢復或分組失敗時追查；Solver／材料／Main 成果政策可先跳過 |

## 1. 限制個別命令並保留來源恢復

- [x] 1.1 在 `dxf_import/review_workflow.py::set_member_elevation` 的同一 staged state 中驗證目標唯一且非 catalogue-only，再解析數值；針對來源目標提交新值、同值、空白及查無目標加入測試，確認拒絕且 revision／序列化值／綁定／確認不變，未呼叫重辨識。（D2；操作「來源識別碼不能繞過構件編輯邊界」）
- [x] 1.2 在 `tests/test_dxf_member_elevations.py`／`tests/test_dxf_session_only_import.py` 驗證目前五類適用構件仍可編輯、Column 拒絕、無 replay key 的目前構件仍可當次設定，以及原 stale／fingerprint／空白／同值行為保持；先跑這些 focused tests 再進下一步。（D2；操作「個別修改」「無 replay key」「重新選取與無效草稿」）
- [x] 1.3 將 `tests/test_dxf_elevation_sources.py` 內原先以來源使用者命令建立已分離前置資料的工程測試，改用舊版 serialized fixture 或低階測試資料；保留不同高程、HATCH、LINE merge、canonical 共值、碰撞解碼、失敗不提交及已獨立來源不重併的斷言，將取消的來源操作斷言改為拒絕；整份測試通過，不刪除工程保護來配合 API 變動。（D3；連接「同組來源在不同高程完全重疊」「舊來源高程及已分離構件可續作」）

## 2. 移除兩處來源 UI

- [x] 2.1 在 `dxf_import/dialog.py::_open_elevation_settings` 移除來源區塊、callbacks 及占位布局；加入實際 widget 或既有 UI 測試基礎的驗證，確認有來源清冊時仍只有四組批次欄位、套用／取消與原錯誤提示，開啟／取消不變更資料，勾選批次仍完整覆蓋個別例外。（D1；操作「四組高程視窗」）
- [x] 2.2 在 `_update_engineering_data_panel` 移除來源 picker 與 context 切換 callback，將高程 context 固定為目前 member；移除已無 production 呼叫的 `elevation_source_options` helper。驗證切換構件後提交目標正確、舊來源 context 被命令拒絕、個別欄位仍可提交及顯示錯誤，並跑 `test_dxf_review_settings`／`test_dxf_review_layout` 及相關工程資料面板測試。（D1、D2；操作「個別欄位固定修改整合後構件」）

## 3. 保存與實檔整合回歸

- [x] 3.1 以保存過外框／中心線 owner 綁定及已分離不同高程構件的 paused Review fixture，驗證磁碟保存、全新 workflow 續作、再辨識及以目前構件 ID 編輯；值、綁定及原有效身分不因入口移除遺失，開啟／取消不新增 dirty，失配／碰撞仍按原契約拒絕或待確認。（D3；連接「舊來源高程及已分離構件可續作」）
- [x] 3.2 執行 `tests/test_dxf_waler_level_groups.py` 的辨識回歸，確認第一／第二層圍令在 XY 重疊且同高程時仍分開、原同高程問題未被豁免；其他構件沿原圖層用途及去重，無新增分類值或不同 CAD 圖層必定隔離的行為。（D4；連接「圍令跨組在相同高程仍分開」「其他構件不新增圖層隔離保證」）
- [x] 3.3 對 `assets/sample_dxf/Y1A擋土支撐簡化版.dxf` 使用內建分類做驗收：16 支斜撐對應 32 筆內部來源，每支共用 LINE／LWPOLYLINE 綁定；兩處 UI 都沒有來源選單；編輯 B5 時 `CF856`／`CF85A` 共用新值，斜撐仍 16 支，其他構件高程與歷史組值不串改。記錄來源檔與分類條件，測試不依賴 tmp 報告。（D1、D3、D4；操作「個別欄位固定修改整合後構件」、連接「初次整合只對整合後構件設定高程」）
- [x] 3.4 執行下列 final regression，確認高程關係重驗、Preview 高程顯示、來源恢復與模組邊界通過；先修正本案回歸，遇到既有失敗以證據區分並記錄，不降低 assertion 或忽略失敗。（D1～D4；兩份 delta 及既有不變事項）

## 4. 文件與完成驗證

- [x] 4.1 實作驗證通過後，更新 `docs/ARCHITECTURE.md` 的來源改值／綁定責任敘述及 `docs/WORKFLOW.md` 的高程操作說明，明確記錄只對目前構件編輯、圍令沿用兩組、舊來源資料保留；對照實作確認，維持 Domain／Solver 規則與封存歷史。（proposal「Impact」；design「Architecture Alignment」）
- [x] 4.2 對照 proposal、design、兩份 delta 與全部 tasks 執行 OpenSpec implementation verification；執行 `openspec validate remove-dxf-source-elevation-editing --strict`，確認本案沒有主規格提前同步、schema 變動或無關修改，回報測試結果與已知限制。只有實作及驗收完成後才勾選此項。（全部驗收條件）

## 驗證命令與完成紀錄

先在各 task 執行最接近的測試；final regression 合併執行：

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'tests')
$pythonBase = & .\.venv\Scripts\python.exe -c "import sys; print(sys.base_prefix)"
$env:TCL_LIBRARY = Join-Path $pythonBase 'tcl/tcl8.6'
$env:TK_LIBRARY = Join-Path $pythonBase 'tcl/tk8.6'
.\.venv\Scripts\python.exe -m unittest tests.test_dxf_member_elevations tests.test_dxf_elevation_sources tests.test_dxf_session_only_import tests.test_dxf_review_settings tests.test_dxf_review_layout tests.test_dxf_waler_level_groups tests.test_dxf_elevation_context tests.test_dxf_elevation_relations tests.test_dxf_preview_elevation_filter tests.test_dxf_preview_elevation_gui tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_member_elevation_workflows tests.test_dxf_elevation_editing_gui tests.test_dxf_elevation_review_refresh -v
openspec validate remove-dxf-source-elevation-editing --strict
```

實作已完成；執行結果、Y1A widget 驗收、舊資料 round-trip 及 14 個 Scenario 對照見 [verification.md](verification.md)。最終涵蓋 232 項回歸及 16 項實際 Tk 測試，共 248 個不同案例均已通過；來源舊命令的測試前置資料已改為 legacy 恢復，相關模組補測通過。OpenSpec 嚴格驗證通過。兩個 UI change 共用 `dialog.py`，已保留另一 change 的清單修改；本案尚未同步主規格或封存。
