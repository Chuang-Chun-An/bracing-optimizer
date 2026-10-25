# 實作任務

## 閱讀導航

- **P0 現在必讀**：proposal「主要流程」「不變事項」與下列「實作前閱讀」。
- **P1 實作前閱讀**：各組所列 design／spec。
- **P2 需要時再讀**：Domain §4.7～4.8／5.1／6.2、Workflow §6～7；DXF 搜尋／匯出可先跳過。

## 實作前閱讀

| 任務組 | Design | Spec |
| --- | --- | --- |
| 1 | D1 | 接受的平面連接必須進入圍令限制 |
| 2 | D2 | 驗證前完成一般編輯 |
| 3 | D3、D4 | 雙路設定／基本資料與求解準備／庫存整數／唯讀 |
| 4 | Architecture Alignment、風險 | 全部 scenarios 與 proposal scope |

## 1. 一致的有限線段投影

- [x] 1.1 新增 Domain 純投影及具名 Main 容許值，讓 validator 與 Waler builder 共用；測試偏離 10／50／超過 50 mm、有限端點、反向線段、零長及不改 XY。
- [x] 1.2 執行 project_validation／solver_input_builder focused tests，確認 exact connection 與既有禁接點輸出不回歸。

## 2. 驗證編輯收尾

- [x] 2.1 在獨立驗證入口沿用一般編輯 preflight；測試採用後才驗證、取消／非法停止、Jack／RequiredJoints 不自動套用，及三求解入口原先順序保持。

## 3. 完整檢查與準備報告

- [x] 3.1 基本 validator 補雙路 JackCount／canonical targets 一致性及整數庫存，測試兩列定位、普通支撐豁免、非整數／bool 拒絕、整數值／零庫存接受、唯讀。
- [x] 3.2 新增唯讀 readiness checker，重用 builders／local region，測試未分區、幾何／方向錯誤、目標區域不存在、named spec 無料長、RC／blank fallback／零庫存豁免及不搜尋。
- [x] 3.3 Main 原訊息框分開呈現基本錯誤／警告／求解準備；測試基本錯誤時略過 readiness、準備提示不改 bool gate、空 Project 無可求解提示。

## 4. 回歸、文件與驗證

- [x] 4.1 執行相關 Main editing／CAD integration／Solver input／boundary／Solver regression，記錄實際命令與結果，失敗須定位而不削弱既有 assertion。
- [x] 4.2 驗證成立後更新 Domain 的 Main 連接／整數庫存與 Workflow 的驗證流程；確認不把未完成高程規則寫成既定行為。
- [x] 4.3 執行 openspec strict validation，對照 spec／tasks／proposal 完成實作 review，回報限制；不自動封存或提交 Git。
