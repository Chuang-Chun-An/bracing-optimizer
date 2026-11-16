# schema 3 Project fixtures

## 閱讀導航

- **P0 現在必讀**：下列來源及案例用途。
- **P1 實作前閱讀**：`manifest.json` 的固定 commit、原路徑及 SHA-256；同目錄 `generate_fixtures.py` 的原 serializer 抽取方式。重產需在 repository 根目錄執行該 script。
- **P2 需要時再讀**：[封存設計](../../../openspec/changes/archive/2026-10-25-support-schema3-project-loading/design.md) D3／D7；可跳過 Solver 搜尋。

來源固定為 `c95d333dd3d7de2121f9b6cf10f4813c0c4fe5f4`。

- `y05.json.gz`、`y29.json.gz`：以 gzip 無損保存 Git 中兩份正式 Project 的原始 JSON 位元內容，沒有成果；manifest 的 SHA-256 以解壓後原內容計算，避免重複存放約 38 MB 的原始文字。路徑及 DXF 指紋刻意不更新，測試不應接觸原使用者資料夾。
- `results.json`：測試模型依原 `TABLE_SPECS` 建立輸入，實際執行該 commit 的 `serialize_support_plan`、`serialize_result_item`、`to_payload`，以及原 scalar 幾何函式生成。透過 AST 只載入這些原始函式，避免新程式 defaults 或 Solver 參與。這是按舊版 contract 建立的測試案例，不是使用者實案。
- `conflicts.json`：以上成果保持相同，只讓第二個舊圍令候選也 visible，以驗證現有 legacy selection conflict 政策。

成果案例含普通 S1、雙路 G1 的 S2／S3（S3 隱藏）、零 Jack 的 S0、多 Jack／700 mm Jack 的 SM，原 pile／beam snapshot、原 Zoning／輔助長度，以及 W1 五個候選、唯一人工勾選和尾端 Shim。原整案時間為 `2026-09-28T09:00:00`。

fixture 更新須有原版 serializer 證據；不得因目前實作輸出不同而重產或改雜湊。
