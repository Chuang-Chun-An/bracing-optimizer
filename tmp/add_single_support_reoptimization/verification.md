# add-single-support-reoptimization 驗證紀錄

功能、指定回歸與實際視窗操作已完成，24／24 任務完成；全 repository 回歸仍有獨立重現的 DXF 失敗。本 change 未封存，亦未同步主規格。

| 維度 | 結果 |
| --- | --- |
| 完整性 | 24／24 tasks；13 條需求、46 個情境均有實作／驗收對照 |
| 正確性 | 本次相關檢查通過；完整 repository 的 10 項 DXF 問題另列 |
| 一致性 | D1～D6 與既有 transaction、cache、lifecycle、layer owner 一致 |

## 規格與設計

已對照兩份 delta 的 13 條需求、46 個 scenarios；逐項實作與測試位置見 `verification.json`。D1～D6 均沿既有 owner：完整幾何排序、certified projected spacing、原 Phase 1/cache、目前 state staging、lifecycle、transaction adopter 及 projection guard。沒有新增局部保存契約、scoped registry、schema、匯出欄位或 rename migration。

## 已完成的驗證

- `required-regression-final.log`：323 項，322 通過、1 項受限環境 Tk skip；包含 tasks 7.2 全部列名 suites、新增 use case/adoption 測試與 Application boundary tests。
- `gui-final.log`：一般 Windows/Tk 環境 12 項全部通過，沒有忽略的 Tcl 回收例外。故意注入的 projection 失敗有明確 traceback，驗證保留新 state 並啟用 guard，屬預期測試輸出。
- 收尾新增的「-方案」容器識別案例亦通過，因此本次共 13 個不同實際視窗驗收案例。工程可讀格式及群組識別調整後，最接近的單支／雙路與套用測試各補跑 2 項，均通過。
- 隱藏容器補回缺少目標時，只勾選新目標、保留其他支撐隱藏；鄰支布局／Jack facts 不變而衍生分數或來源更新時，保留目前新 metadata。相鄰相關 input/adoption/result suites 補跑 37 項及語意 baseline 補跑 12 項，全通過；這些是必要修正後的 focused follow-up，未降低工程斷言。
- 真實操作鏈涵蓋既有支撐配置按鈕求解、工程修改確認、保留部分成果、全量撤銷 snapshot/清空兩類 cache、單支按鈕、候選切換、明確 Apply、Project JSON 保存重開、既有 Excel 與 DXF 匯出。讀取及匯出期間將求解與 pair evaluator 替換為會拋錯的 spy，確認未重算。
- `openspec validate add-single-support-reoptimization --strict` 通過。
- 原 local pool/cache key/signature/score 的基線及 RequiredJoints、shared、完整 adjacency 回歸保留。

## 人工鄰支驗收

以 repository 的 Y1A 幾何 fixture 與 `tmp_compare_manual_h1.py` 中的人工排列重建記憶體樣本；不是使用者另行提供的 Project 檔。來源與 SHA 記錄在下列 JSON，來源檔未修改。

| 樣本 | 目標 | 保留 | spacing 淘汰 | 唯一合法 | 輸出 | 套用後完整最小間距 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Y1A/DXF | S7 | 100 | 0 | 100 | 5 | 500 mm |
| H1 | S8 | 100 | 10 | 90 | 5 | 500 mm |

兩案完整 verdict 均仍為 invalid，逐支既有工程違規未被局部通過掩蓋；其他人工布局與 manual 來源均保留，只有實際變更目標標為 automatic。前五名完整 ordered pieces、score、Gap、局部配對、完整分區 boundary/verdict 見 `y1a_acceptance.json`、`y1a_h1_acceptance.json`。這些是驗收交付檔，沒有寫入 Project。

## Repository 其他失敗的界線

前置 GUI 測試 `EngineeringEditGuiTests.test_standalone_validation_cancel_keeps_real_detail_and_results` 在目前工作樹失敗；載入 apply 前 Main 備份亦失敗，測試預期與目前既有流程有差異，本功能未改它。

初次完整回歸共 2,304 項，2,274 通過、8 failures、4 errors、18 skips，耗時 2,967.564 秒。此 run 在實作期間啟動，載入的是當時測試定義；最新修正以指定 suites 與 focused follow-up 驗證，沒有重跑整個 50 分鐘的 DXF suite。原始 CP950 日誌另存 `full-regression.cp950.log`，可讀 UTF-8 版為 `full-regression.log`，逐項錯誤見 `full-regression-summary.json`。

其中兩項本次驗收問題已修正並重跑通過：新建驗收 helper 的 UTF-8 BOM 造成 AST 掃描 error，移除 BOM 後原 boundary 測試通過（1 項、140.073 秒）；保存測試原用字串 substring 誤命中既有 `not_evaluable_checks`，改為實際 dict keys 的遞迴檢查後通過，也包含在後續 323 項 required regression。沒有刪除測試或排除檔案。

其餘 10 項均為 DXF 問題（7 failures、3 errors），使用 apply 前 Main 全數重現：前 4 項見 `unrelated-dxf-preapply-main.log`，後 6 項見 `unrelated-dxf-preapply-main-extra.log`。兩個重現程序均未載入本次四個 single-support modules；這是「替換 Main、保留其餘目前工作樹」的獨立性檢查，並非宣稱回復了整個 repository 的歷史狀態。本次沒有修改 DXF recognition／workflow。包含前置已知的 `mappingproxy` deepcopy error，其餘為 hatch／source exclusion／replay／level-group recovery 斷言或 StopIteration。

本 change 沒有未解的 requirement／coverage／coherence 問題；完整 repository 並非全綠。10 項 DXF 問題與額外前置 GUI 問題作為 WARNING 記錄，不擴張本次 scope 修復。沒有 archive、同步主規格或 Git 狀態操作。
