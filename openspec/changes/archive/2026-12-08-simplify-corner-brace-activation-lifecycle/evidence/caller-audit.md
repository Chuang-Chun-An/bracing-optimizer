# 舊入口退役盤點

## 閱讀導航

- 現在必讀：結論與盤點範圍。
- 實作前閱讀：proposal 範圍與 design D1；原始 AST 清單位於下列 tmp。
- 需要時再讀：Importer 與 recognition 接線。

## 結論與盤點範圍

Apply 前以 AST 盤點 `dxf_import`、`tests`、`tools`、`bracing_optimizer` 的全部 Python calls／keywords／attributes，並以文字搜尋補查 `main.py`、動態字串、patch 及 kwargs。完整清單：`tmp/simplify_corner_brace_activation_lifecycle/caller-audit.json`。

- `_roles` 沒有傳入 operation.candidates 的 caller。測試內同名 `_roles()` 是建立角色資料的獨立 helper，與待退役參數無關。
- Importer 的間接 callable 只傳 `external_occluding_lines`、`_legacy`、`_block_source`；AST call 名稱不一定是 `.candidates`，因此另讀實際 kwargs 接線。
- `shadow_admissions` 只有定義，無 caller／patch／動態名稱引用。
- `legacy_bodies` 只有 route 欄位與兩次 keyword 賦值，沒有 reader。
- protected legacy deferred 仍由正式 Importer 建立，晚期 recognition 仍呼叫 `activate_deferred_roots()`；這條路徑保留。

最接近的整理前測試 109 筆：108 passed、1 failure、0 error、0 skipped。唯一 failure 是 restoration 對 `legacy-admission` 舊標籤的期待；完整原 assertion／traceback 已保存，不能把它當作測試已通過。

原始程式副本、來源／資產雜湊、正式 Python／真 Tk 環境與完整測試輸出均位於 `tmp/simplify_corner_brace_activation_lifecycle/`。此時尚未修改產品程式。
