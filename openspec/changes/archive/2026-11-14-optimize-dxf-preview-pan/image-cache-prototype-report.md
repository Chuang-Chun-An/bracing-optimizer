# 影像快取隔離原型：暫不採用

## 閱讀導航

- **P0 現在必讀**：「結論」「Gate 結果」。本次可行性驗證已有否決結論，不是產品實作或效能達標證明。
- **P1 後續調查閱讀**：[黑圖根因續查](capture-diagnosis-report.md)「結論與下一步」「已證實與尚未證實」；本文件保留第 11 組的歷史證據。
- **P1 實作前閱讀**：「取圖限制與失敗」「隔離及退回方式」；[design](design.md) D8、[tasks](tasks.md) 第 11 組。
- **P2 需要時再讀**：「早期版本的效能對照」「資源與證據」「重現」。可先跳過完整原始資料、Main、Solver 與工程規則。

## 結論

**目前不採用這個 PrintWindow／Tk 影像快取方案。** 早期原型證明：當內容集合不變時，搬影像有速度潛力；但後續品質檢查在正常工具／角色情境取得黑圖，固定資訊正常、世界內容卻消失。該影像若採用，命中資料仍存在，不能視為合法畫面。

實際產品維持 M2＋8ms；本次未修改 `dxf_import`、Main、工程資料、依賴或 backend。使用者授權的隔離可行性驗證至此取得結論，沒有授權或實施產品採用。整個 change 的原始效能、歷史 ready 歸因與最終驗收缺口繼續保留。

後續若重開此方向，應先證明可靠的離屏取圖與未完成影像的安全拒絕，再研究只在內容集合穩定時準備快取。不能以增加任意等待、忽略黑圖案例、縮減篩選矩陣或只引用最快數字導入。

其後使用者同意追查黑圖，第 12 組已完成：同一 DIB 的 GDI 同步不能修好已觀察的黑／舊圖；正式 baseline 在 role-hidden release 取圖階段再次全黑，離屏更新 240 次仍是舊 frame。維持不採用；詳見 [續查報告](capture-diagnosis-report.md)。沒有覆寫本文件原始失敗或舊 raw。

## Gate 結果

| Gate | 結果及範圍 |
| --- | --- |
| 自建已知圖案取圖 | 已完成調查。full-content child／wrapper 在已初始化的 420×280 surface 通過；client-only 回報成功但內容錯誤，hidden 不能取有效圖。這不證明任意新 Canvas 都可靠 |
| 正常 full 參考 | 同一個 HWND 上先保存候選畫面，再用獨立 viewport／scene／renderer／hits 執行正常 full，原生基準零像素差異。跨視窗參考曾受視窗形式影響，已排除，不能拿那些差異否決影像畫質 |
| 早期像素／命中／fallback | 初版 Y1A 連續 92 motions 的 102 次 ready／motion／release 比較、13 組工具／篩選的 208 次比較曾通過。三類非空 hits、整數反向、0.5px 退回、mask 改變及大跳都有紀錄；這些通過不能覆蓋後續修訂的失敗 |
| 最後工具版本品質 | **失敗。** 提早釋放取圖 Canvas 的版本，恢復原取圖順序後，仍在 `role-hidden` 的 `fractional-ready` 得到黑圖：329,482 個像素不同，hits 仍為 (0, 2, 0)。此時尚未送出分數位移，不能歸因於分數平移 |
| 效能 | 初版完成三對獨立程序比較；全圖持續段約 66→21～22ms，但跨區／大跳／收尾較差。最後失敗版本未進入效能比較，不沿用初版數字代表它 |
| 資源與生命週期 | 初版的重複手勢／釋放／故障退回有證據；全部 surface 的上限仍有計數缺口。提早釋放版先在品質 gate 失敗，後續完整資源／效能 gate 未通過，不宣稱符合兩張 surface 上限 |
| 產品採用 | **否決目前候選；沒有導入。** 11.1 與 11.4 完成，11.2／11.3 保持未勾選，原因是失敗及後續 gate 未完成，非待使用者目視補驗 |

## 取圖限制與失敗

1. 本機實測，直接建立在畫面外的新 Canvas 會得到黑圖；先在自建遮擋視窗後初始化，才有成功取圖的例子。`winfo_viewable()` 與 PrintWindow 成功回傳都不足以證明完整最新畫面。
2. 初次初始化若只有部分 surface 位於螢幕內，Y1A 曾出現黑帶；改為完整位於螢幕範圍初始化後，該輪比對通過。這使方法依賴可用螢幕尺寸與初始化程序，不是一般可靠離屏 renderer。
3. 工具修訂 v2 同時提早釋放取圖 Canvas、移除移出畫面後的 drain；Y1A 通過，但 `idle-all` release 黑圖。v3 恢復移出畫面與 drain，只保留提早釋放，仍在第 11 組角色情境失敗。**不能把一次通過或兩次 drain 當成完成繪製的保證；根因尚未證實。**
4. Pillow window 路徑曾取到正確圖，但暖機後 30 次重複，USER handle 41→42；依保守 gate 排除。這只是該次測試增長，不是已證實的無限洩漏或通用 Pillow 缺陷。

最後失敗證據：[v3 fixtures.json](../../../../tmp/dxf_preview_pan_investigation/image-cache-v3-fixtures/fixtures.json)、[實際黑圖](../../../../tmp/dxf_preview_pan_investigation/image-cache-v3-fixtures/role-hidden/fractional-ready-actual.png)、[獨立正常 full](../../../../tmp/dxf_preview_pan_investigation/image-cache-v3-fixtures/role-hidden/fractional-0-normal.png)、[測得的完整工具原始碼](../../../../tmp/dxf_preview_pan_investigation/image-cache-v3-fixtures/experiment-source.py)。目前 `tools/dxf_preview_image_cache_experiment.py` 的 SHA 與該失敗報告一致。工具 v1／v2／v3 指本次原型修訂，不是產品第三版。

## 隔離及退回方式

僅 tools／tmp 啟用，產品不 import 原型。只對本程序已知 HWND 取圖，不抓桌面、不讀其他應用。沿原 Tk renderer 的可見世界圖元子序列，複製至每側 10% surface；固定座標資訊及過期 hover／tooltip 分開。只有 guard、內容 culling flags、整數位移及範圍都成立才搬圖，其他情況先移除影像、恢復向量，交回既有 M2；三類 hits 仍由原產品流程更新。

工具用外層事件迴圈協調器，在 Tk drain **返回後**準備 cache；不在 press 建 cache，不在產品 callback 內巢狀 update。這不是可直接併入產品的 idle integration。正常準備、取圖與上傳都計入 ready／recenter／release，沒有藏到使用者按下滑鼠時。

現有不足是：API 成功但內容黑圖尚無可靠的安裝前驗證，品質 gate 已實際抓到，因此即使幾何 guard 成立也不能採用。最新量測入口要求同一 prototype SHA 的 pixel 與 fixture 通過報告，會拒絕目前失敗／舊版本報告。

## 早期版本的效能對照

以下僅是**保留取圖 Canvas 的初版隔離工具**，對照當時同一份 M2＋8ms 產品；不是產品已取得的改善，也不是最後失敗版本的數字。順序 V1、I1、I2、V2、V3、I3，三對獨立程序，Y1A／1000×600／Tk 8.6.13／scaling 1.334646962233169／工具與產品 SHA 均核對。每程序五組共 72 motions。

| 路徑 | 向量 median，三輪範圍 ms | 影像 median，三輪範圍 ms | 主要代價 |
| --- | ---: | ---: | --- |
| 全圖持續 21 步 | 65.707～66.918 | 21.001～22.188 | 持續段改善 66.57～68.04%；p95 由 69.162～71.356 降至 22.034～24.402 |
| 放大一般跨區 3 步 | 29.728～31.763 | 30.556～34.811 | 沒有穩定改善；第一步約 27～31→40～45 |
| 密集跨界 3 步 | 20.613～21.219 | 27.358～29.854 | 較慢；max 約 48～53→140～157 |
| 大跳 3 步 | 16.463～17.695 | 21.294～23.676 | 第一／最慢步約 98～103→188～206；median 不能掩蓋 full 成本 |
| 放大往返 42 步 | 28.847～30.354 | 30.936～34.053 | p95 約 73→219～224，max 約 76～79→224～257 |

兩者 motion full 都是 0／0／1／1／7，release 都一次 full。原型每程序只有全圖 21 次 motion 使用 image fast path；其他路徑因 culling 集合改變而退回 M2，部分 full 後重新準備的 cache 馬上又失效。

全圖固定視野 ready 約 **143～147→497～542ms**；release 約 **139～165→590～606ms**。初次全圖 cache 準備本身約 358～397ms。這不是單純把允許的收尾暫停保留，而是增加可觀成本；不能把使用者接受短暫停頓擴大解讀成已接受這些數字。

每程序 19 次準備，以下是各程序內分段 median 的範圍，混合五種密度，**不可加總不同階段 median 作端到端值**：

| 階段 | ms |
| --- | ---: |
| 複製原生圖元／選項 | 48.916～51.469 |
| 初次 mapping／Tk paint drain | 30.458～32.975 |
| 移出畫面與 drain | 3.651～4.564 |
| PrintWindow 與 RGB 取回 | 21.604～23.454 |
| PhotoImage upload | 5.069～5.556 |
| 隱藏向量與安裝影像 | 11.411～12.063 |
| 安裝後 Tk drain | 14.029～14.481 |
| 準備整段 median | 138.289～143.327 |

延遲是 handler／scheduler 等待／Tk drain，**不是螢幕 FPS**。長路徑 median／p95 排除第一步，短路徑包含全部三步；短路徑 p95 樣本很少，不作穩定分布推論。raw 的 press-to-first 包含量測器安排的 1/60 秒 producer sleep，不能稱為真實滑鼠端到端延遲。Dialog 初始化到 ready 發生在原型介入前，不能拿該欄宣稱 cache 沒有初次成本。不與最早 211ms、產品第三版或不同批次混算加速比。

## 資源與證據

初版程序 peak working set 向量 221.609～223.176MiB、影像 231.023～231.293MiB；每次準備後實測增量最大 6.570～8.113MiB。這些測量沒有超過 32MiB；不是跨任意 DXF 的硬性記憶體證明，也不包含別的程序／DWM 資源。

初版同時存在來源 Canvas、1,435 個複製世界圖元及 PhotoImage，合計 native items 峰值 2,885。原 raw 的 `max_held_cache_surfaces=2` 只計顯式 CPU image／PhotoImage，**未完整計入取圖視窗的 native surface，不能作全部 surface 上限證明**。後續改為取圖後、upload 前銷毀取圖 Canvas，但先在品質 gate 失敗，沒有繼續宣稱資源／效能驗收完成。

初版資源診斷：5 手勢暖機後再 30 手勢，GDI 33→33、USER 44→44；每次只留一張新增 Tk image，context 結束為零。hide／resize／zoom／Canvas replacement／destroy 釋放舊 PhotoImage 的弱參照及 Tk image；主執行緒 mutation、update depth=1；注入 33MiB 超限或取圖失敗會拒絕並恢復原生畫面及 hits。這是初版的局部資源證據，不取代最後版本的品質與整體資源 gate。

證據入口：

- [取圖基礎 gate](../../../../tmp/dxf_preview_pan_investigation/image-cache-capture-gate-final/capture-gate.json)、[該次工具](../../../../tmp/dxf_preview_pan_investigation/image-cache-capture-gate-final/tool-source.py)。
- [初版低記錄量 Y1A 等價](../../../../tmp/dxf_preview_pan_investigation/image-cache-timing-mode-equality/pixel-gate.json)、[早期 13 組矩陣與 lifecycle](../../../../tmp/dxf_preview_pan_investigation/image-cache-managed-fixtures/fixtures.json)。各自保留工具 SHA，不宣稱都是最後同一版。
- [三對 summary](../../../../tmp/dxf_preview_pan_investigation/image-cache-pairs/summary.json)、[六份 raw／產品／工具 SHA manifest](../../../../tmp/dxf_preview_pan_investigation/image-cache-pairs/runtime-manifest.json)、[完整量測工具副本](../../../../tmp/dxf_preview_pan_investigation/image-cache-pairs/tool-source/benchmark_dxf_preview_image_cache.py)。六程序皆正式 Review serialization 相同、callback errors 為空。
- [初版資源／fault 診斷](../../../../tmp/dxf_preview_pan_investigation/image-cache-resources/resources.json)、[v2 失敗](../../../../tmp/dxf_preview_pan_investigation/image-cache-v2-fixtures/fixtures.json)、[v3 失敗](../../../../tmp/dxf_preview_pan_investigation/image-cache-v3-fixtures/fixtures.json)。失敗未刪除、未改 assertion。

## 重現

在專案根目錄，用現有 `.venv/Scripts/python.exe -B -X utf8`：

```powershell
.venv/Scripts/python.exe -B -X utf8 tools/probe_dxf_preview_image_cache.py --output tmp/image-cache-replay/capture
.venv/Scripts/python.exe -B -X utf8 tools/probe_dxf_preview_image_fixtures.py --output tmp/image-cache-replay/fixtures
```

黑圖屬於本機曾觀察到的時序問題，不保證每次在同一案例出現；一次重跑通過不消除已保存的失敗，也不自動恢復採用資格。要重現初版數字，必須使用其 `image-cache-pairs/tool-source` 原始碼；不得把目前工具或新資料覆寫到舊 raw。初版三對依 [runner](../../../../tmp/dxf_preview_pan_investigation/run-image-cache-pairs.ps1) 的既定順序執行；[summarizer](../../../../tmp/dxf_preview_pan_investigation/summarize-image-cache.py) 會核對完整 provenance。

目前 `benchmark_dxf_preview_image_cache.py --image-cache` 要求 `--gate-report` 與 `--fixture-report` 都是同一 prototype SHA 且已通過。現有報告不符合，入口已實測拒絕，沒有為最後失敗版本繼續收集速度或編造改善。

第 11 組結束時的 [核對紀錄](../../../../tmp/dxf_preview_pan_investigation/image-cache-final-verification.json)：三個產品檔 SHA 維持原值、五個工具語法、文件連結、當時 35/42 tasks、失敗版本 SHA 與拒絕量測入口均已核對；三對 raw／工具副本 SHA 重核通過。當時 OpenSpec strict validate 通過。這是階段快照，現在進度依 tasks／verification report。產品未變，沒有把舊產品 regression 宣稱重新執行，既有產品測試限制仍見 [verification report](verification-report.md)。
