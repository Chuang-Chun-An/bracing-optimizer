# Planning consistency review

## 閱讀導航

- **P0 現在必讀**：本頁「Review 結論」及「需求覆蓋」；這是 planning review，沒有實作驗收或啟用授權。
- **P1 實作前閱讀**：[proposal.md](proposal.md)、[design.md](design.md) D1–D8／Stop Gate、[tasks.md](tasks.md) A–F 及四份 delta specs。
- **P2 需要時再讀**：[planning-evidence.md](planning-evidence.md) E1–E8 與 [evidence/source-index.json](evidence/source-index.json)；raw snapshots及舊performance attempts可先跳過。

## Review 結論

本 planning 採用已核准的「極小誤差內完整重合支持可只計一次」方向，候選仍為 `1e-10 mm`；明列五候選全檔負例及consumer驗收，沒有把候選寫成已實作常數。任何正gap禁止，容許ε內端部偏差，原finite authority不擴張。沒有新增輔助虛線角色、Y05／linetype／root特判或第二個change。

76 Blocks是待驗證對象；目前研究76全T2、安全採用0，未來R1數量未定。只有完整R1可新增canonical；R2–R4及6composites整root legacy，fallback core calls=0，canonical correctness failure停止staged adoption。沒有承諾143／6或性能收益。Apply需使用者另行授權；本輪strict通過後停止待planning review。

## 需求覆蓋

| 使用者附件段落 | 規劃落點 | 一致性判定 |
| --- | --- | --- |
| 一 產品目標／候選值 | proposal快速摘要；design D1；visible R1／R2 | 僅狹義同scope近似完整覆蓋；ε待驗，不用一般工程precision |
| 二 基線及76／6 | proposal現況表；evidence E1／E4／E5；tasks2.1／4.2 | 固定149／67／82、60／60／442／277／290／1411，非after expected |
| 三 16項必要條件 | design D1–D3；visible R2／R5；core R1／R2／R5 | 同root/role/usage/elevation/authority/activity/operation、direct代表、不傳遞、deterministic及raw全留 |
| 四 計算語意 | design D3；visible R5；occluded完整列舉；tasks1.3／2.6 | 只一份支持／票數；source carrier／catalogue consumers也須可追溯 |
| 五 接受與禁止差異 | design D4；visible R9；tasks2.3–2.6／5.3 | 候選減少可接受但逐筆唯一counterpart；真反證／target／owner不得誤失 |
| 六 14筆候選 | evidence E3及14筆JSON／42筆CSV；tasks2.4 | 18B0×6／1941×6／19D3×2全部待重驗；沒有預先接受消失 |
| 七 R1–R4分流 | design D5；scope R5／R6；tasks4.1–4.4 | 不以單pair放行整root，不全域移除style guard |
| 八 6composites | design D7；evidence E5；scope R5；task5.1 | G4×2／G5×4，只讀，無joined owner／leaf／partial實作 |
| 九 五誤差全檔驗證 | visible R8；design D1／D2；task2.2 | 1e-11／5e-11／1e-10／5e-10／1e-9全部列；pair口徑已更正，不編造未跑值 |
| 十 A–F | design D1–D8；tasks1–6 | 依序correctness／人工／scope／controls後才量performance |
| 十一 成功條件 | visible R8／R9；tasks5.4／6.1–6.3 | median>=10s或10%，至少4/6組after快；不增fallback換速度／不混seed reuse |
| 十二 Stop Gate | design Stop Gate；tasks各gate | 產品邊界／真獨立證據／人工／schema風險即停；一般工具問題可最小修正 |
| 十三 Out of Scope | proposal Out of Scope；design Non-Goals | seed reuse、cache、metadata generalization、composite大改／approx body-terminal-ownership等排除 |
| 十四 Planning交付 | proposal/design/4 deltas/tasks/evidence/本頁；strict log | 所有implementation tasks未勾選；不Apply／archive／改主規格 |

## 與既有契約的衝突處理

現行main specs及DOMAIN §4.9的exact-only文字是明確待改行為，不以新增Requirement暗中覆蓋。四份capability沿原path建立delta；兩個R2標題明列RENAMED並在MODIFIED保留完整新內容。被修改Requirement保留原scenarios，只調整必要近似例外的前提，沒有刪原邊界測例。原terminal／ownership／relationship gates及人工R6保護仍成立。

core R9的「正式輸出不變」收斂為原branch契約與新增逐subject差異政策；core／scope guards只開放明列狹義style吸收，不授權一般近似。不因規劃與舊exact-only不同而改寫已封存Change1～3。

## 已釐清的文字與統計

1. 使用者已確認端部偏差<=ε可接受、任何正gap仍禁止；附件條件11／12按此澄清落規格。
2. 21,767是潛在合格raw pairs，21,755是其中實際同代表的直接合格pairs；扣152後額外數分別21,615／21,603。968是兩候選的潛在pair差，不是所有shared-representative memberships的差。
3. 14個早期style拆分消失候選在新normalizer研究都有支持對應，其中7筆signature保持且selected aliases=0；不宣稱14筆都已被近似合併刪除。全部尚未接受消失，完整relationship／target／carrier證據須重驗。
4. 6composites前四組有既有intrinsic constructor事實，但未因此取得CornerBrace aggregate authority；whole保有前兩組1／2 bodies不等於分區／owner安全。
5. Stage F明確採6組ABBA／BAAB、每組A/B各兩次（至少24樣本），以組內median判較快組數、全部原樣本算整體median；這是滿足「至少6組paired runs」的可重現排程，非本輪執行benchmark。

## 驗證證據與限制

最終結果保存於 [planning-checks.json](evidence/planning-checks.json)、[strict-validation.json](evidence/strict-validation.json)、[OpenSpec status](evidence/openspec-status.json)。檢查包括相對檔案links、原scenarios／rename完整性、未勾選tasks、36份研究來源SHA256、所有1,672個既有受保護檔案及範圍外檔案新增／刪改偵測。

本輪不跑production regression／新counterfactual／效能runs；沒有production或test行為變更。Strict及文件checks只證明planning一致與範圍守恆，不證明ε安全、R1數量、人工runtime或性能成功。後續有具體真工程誤合併或超scope需求才需新的政策review；目前沒有額外必要產品選項待使用者決定。
