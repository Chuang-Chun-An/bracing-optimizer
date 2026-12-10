# Gate 2 正式接合與四檔驗證

## 閱讀導航

- **P0 現在必讀**：本頁「結論」、「正式差異與資料保全」、「剩餘工作」；先判斷本階段成果及限制。
- **P1 實作前閱讀**：[design.md](design.md) D1–D7、[tasks.md](tasks.md) 4.3／Stage E；Stage F 尚須後續授權。
- **P2 需要時再讀**：下列完整 evidence ledgers、[gate1-report.md](gate1-report.md) 五值研究；歷史 [implementation-status.md](implementation-status.md) 與原 failure evidence 保留不改，可先跳過。

## 結論

使用者在 Gate 1 交付後以「好，請繼續」及「請繼續」授權 Gate 2 正式接合及 Stage E 驗證。本階段完成 4.3、5.1–5.4，累計 **25／31**；未執行 Stage F、正式 docs、main-spec sync 或 archive。

正式幾何誤差採精確十進位 `Fraction('1e-10') mm`。依當次原始來源及真實 Workflow operation proof 分流，固定 fresh Y05 第三層實測 **143 canonical／6 legacy**：原 82 個 fallback 中 **76 個 Block roots 已正式採用**。當次 R1=76、R2=R3=R4=0；這是本次資料及 context 的結果，沒有 root allowlist，不保證帶入人工／pending／excluded 狀態後仍有相同數量。

6 composites 均整組 legacy、canonical core calls=0。所有 canonical roots 各呼叫核心一次；來源、token 或 proof 不符拒絕，correctness failure 中止 staged adoption，沒有重試 legacy 掩蓋失敗。

| 正式完整 control | canonical／legacy | tolerant roots | 正式角撐 | relationships | structured evidence | diagnostics |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 新版 Y29 第一層 | 40／2 | 0 | 0 | 0 | 227 | 175 |
| Y1A | 26／0 | 0 | 52 | 52 | 52 | 19 |
| Y05 第一層 | 4／93 | 1 | 65 | 74 | 74 | 119 |
| Y05 第三層 | 143／6 | 143 | 60 | 60 | 511 | 290 |

前三檔 Review／Debug 與原控制組逐欄相同；World 只有既有不進 serializer 的 runtime policy guard 更新。Y05 第一層的 `corner_brace:1041` 原已 proved，6 條 raw／6 條 exact supports 變成5條 physical supports；新增一個直接 alias，最大有限差約 `5.14488e-12 mm`，無正 gap／尾端擴張，完整新列舉仍為零 body。這個額外案例使用相同通用規則，沒有 Y05 專用判斷。[完整 pair 與來源審查](../../../tmp/corner_brace_tolerant_gate2_20261124/Y05_1-1041-pair-review.json)

## 實作與 operation 邊界

- 新增 private `_TolerantSupportBundle`，明確區分 candidate proof 與既有 exact `_CornerBraceScopeDecision`；原 evaluator AST、原 decision／partitions／context 不變。
- 重建並核對原 raw、所有 direct measurements、最終既有代表、全 root style 吸收及 scope。未知、protected、pending、excluded、缺 metadata、未吸收 style 或 aggregate 仍整組 legacy。
- 使用既有 activation owner，更新 runtime policy guard；不持有 live Workflow／DXF、不新增 schema、persistent alias 或 cache。正常及例外離開均清空。
- 計算支持只投一票；原來源沿同一 witness 保留各自有限 coverage。Selected pieces、ownership sources、terminal full carriers／cuts 均可回查全部原來源；短來源不取得代表全長權限。
- 既有 finite-junction 算術可能使 binary64 cut 略偏離精確 carrier；依實際 body → cut → carrier ID 鏈查詢原有限範圍，不近似搜尋、不改 cut／terminal predicate。任何新 positive-gap union 仍禁止。
- Target namespace 只投影既有 scalar scope 欄位，沒有 private proof／context record 的字串表示。此項修正後已重跑正式 Y05 第三層及十項接合測試。

主要接點為 `corner_brace_tolerant_support.py`、scope producer、activation、canonical ownership bundle guard 及 recognition provenance views。未修改 terminal／ownership winner、2°／25mm／50mm／width／seed gates、人工／高程／Resume 演算法或 Solver。

## 正式差異與資料保全

Y05 第三層從新 physical supports 完整重算。各 canonical root 的 geometry／全部 pairs／bodies／terminal／ownership 計算與 Gate 1 已審查的新完整集合相同；原 raw digest 包含 binary64 bits、方向、順序、linetype／layer、leaf／Block lineage 與 transform，逐 root 相同。六個 fallback 的實際 legacy tracks／raw bodies／ownership 完整 tables 與原實測控制相同。

| Y05 第三層 | Before | Gate 2 actual |
| --- | ---: | ---: |
| RailTracks，全檔 | 1,411 | 1,405 |
| raw bodies，全檔 | 442 | 512 |
| structured evidence | 277 | 511 |
| 正式角撐／relationships | 60／60 | 60／60 |
| diagnostics | 290 | 290 |
| 正式工程線選項 | 2,220 | 1,487 |
| 正式工程點選項 | 1,920 | 1,920 |
| source catalogue 角撐工程線選項 | 18,662 | 15,037 |

Body／選項的增減屬新完整集合及原 branch 的實際派生結果，沒有補舊較窄 windows、限制舊 candidate 集合或刪新反證。Catalogue 有511個角撐來源項目；其點選項仍由既有 lazy 流程提供，當下為0，正式60個角撐則完整提供1,920個點。未被人工引用的舊 automatic 工程線選項不要求保留；原始 source geometry／text／fingerprint、所有其他 roles 及既有 serializer 結構完整保留。

60 個正式角撐的 ID、實際 root／Waler／Strut relationship identities、classification、hard-valid 與 rejection reasons 相同。最大 world endpoint 差 `2.9103830456733704e-11 mm`，最大 width 差 `1.4551915228366852e-11 mm`。31筆 connection 的數值派生內容有極小差異，連接 identities 不變；完整 before／after 已保存，不以總數代替驗證。

134則 diagnostic 文字改變，包含新 body count／subject 與 physical namespace；所有 code、severity、role、owner／handles、member IDs 及順序相同。未在出口按 code／root 刪除診斷。87則 BODY_UNRESOLVED、122則 RELATIONSHIP_UNRESOLVED 仍存在；R1 代表能安全計算，不代表工程問題已解決。

Fresh control 輸入沒有人工 records／confirmations；自動產生的153筆 elevation records 保留 source owner、group、value、status、reason，僅角撐 derived target identity 重算。91筆 design assignments 的 forms／zones／數值及非角撐 identities 保留；automatic independent subjects由167變151，未引用舊 automatic subject 可依新集合重組。人工保護另以真實 saved corpus、repair／selection／template、1375mm 高程、confirmation、cached／disk Resume、recovery 及 failure fixtures 驗證；無唯一 trace 仍保留原 payload／geometry／value／status 並 requires-review，不猜配。

原16筆178D／18AF／18B1／19D1及14筆18B0／1941／19D3的 Gate 1逐筆舊 selected supports／原始保全／新完整列舉審查，已接到當次正式 producer 的完整 computation；19D4另作控制。沒有建立一對一 automatic counterpart 或人工 alias。178D 真正獨立 supports35／36仍分開，未修改25mm windows。

完整 ledgers：

- [四檔結果與逐 root 審查目錄](../../../tmp/corner_brace_tolerant_gate2_20261124/)，各檔 `*-summary.json`、`*-routes.json`、`*-root-audit.json`、原 World／Review／Debug 及 native computation。
- [76 roots R1分類](../../../tmp/corner_brace_tolerant_gate2_20261124/06-76-root-classification.json)、[正式／catalogue 工程線點及 producer bridge](../../../tmp/corner_brace_tolerant_gate2_20261124/06-new-catalogue-formal-choice-ledger.json.gz)。
- [60個正式角撐完整差異](../../../tmp/corner_brace_tolerant_gate2_20261124/06-formal-before-after.json.gz)、[134則完整診斷差異](../../../tmp/corner_brace_tolerant_gate2_20261124/03-Y05_3-diagnostic-deltas.json.gz)。
- [16及14筆歷史案例接當次 subjects](../../../tmp/corner_brace_tolerant_gate2_20261124/06-historical-16-and-14-current-subjects.json.gz)、[派生欄位保全](../../../tmp/corner_brace_tolerant_gate2_20261124/03-Y05_3-derived-fields.json)、[Review欄位／高程／設計值保全](../../../tmp/corner_brace_tolerant_gate2_20261124/03-Y05_3-review-fields.json)。

## 六個 composites

| 組別 | 分類 | 原跨來源 bodies | 實際原因 |
| --- | --- | ---: | --- |
| 65 sources（CA6系） | G4 | 1 | body跨constituents；拆leaf遺失本體，較大body-support／ownership分區雖保留body數仍遺失contours；沒有共同owner |
| 59 sources（2249系） | G4 | 2 | 同上；exact finite-junction分區也會改contour集合，不能按body數判等 |
| 8 sources（14CB系） | G5 | 0 | 不同source owners；aggregate缺當次lineage／elevation／authority證據，零body不構成scope證明 |
| 20 sources（1F54系） | G5 | 0 | 同上，仍須保存原unresolved／source evidence |
| FC2＋FC5 | G5 | 0 | 兩個不同source owners，沒有既存aggregate owner |
| FC3＋FC4 | G5 | 0 | 同上 |

前四組 constructor 具有 intrinsic `parallel_edges_midline` 事實，不只因50mm endpoint-nearness合併；它仍不是 CornerBrace共同owner proof。完整aggregate／constituent identities、來源及Block paths、scope／owners、exact supports／junctions／components、跨來源tracks／bodies、terminal／ownership／relationships／targets及各分區實驗見[六組完整表](../../../tmp/corner_brace_tolerant_gate2_20261124/05-composites.json.gz)及[摘要／原證據 hashes](../../../tmp/corner_brace_tolerant_gate2_20261124/05-composites-summary.json)。歷史分區實驗在原始來源／constituents與當次完全一致後重用，未冒稱重新執行全部隔離實驗；正式legacy及共同evidence為本次真實執行，已逐表核對。

## 驗證及完整性

- 245項相關 regression：0 failures／errors／skips。[命令、模組及結果](../../../tmp/corner_brace_tolerant_gate2_20261124/02-regression.json)
- 81項 focused／DXF boundary：全過，含149-root完整physical ownership proof。這是歷史 exact oracle，不授予149個正式roots資格。[完整原log](../../../tmp/corner_brace_tolerant_gate2_20261124/04-final-focused.log)
- 最後10項 tolerant activation tests：全過，含actual Workflow各stage失敗atomicity、token／fingerprint、零body provenance、finite gap與registered cut、serializer私有record不外流。[原log](../../../tmp/corner_brace_tolerant_gate2_20261124/04-final-tolerant-tests.log)
- 上述集合有重疊，不相加。81項命令開始後曾修正純namespace表示；該修正以最後10項及完整正式Y05重跑驗證。PowerShell將unittest的stderr包成NativeCommandError文字；81項程序exit=0、unittest結果OK，原log保留。
- 原 `_assess_corner_brace_scope` AST不變。DXF／golden／saved corpus、正式docs／main specs／archives及36個原研究來源hash均守恆；既有dirty工作保留，沒有Git state-changing操作。[完整性報告](../../../tmp/corner_brace_tolerant_gate2_20261124/10-integrity.json)
- 本階段 OpenSpec strict validation及25／31狀態另存同目錄；沒有宣告整個change完成。

## 剩餘工作

**效能收益尚未量測，不能宣稱加速。** 本次是帶完整observer的correctness controls，不能拿wall time作正常recognition benchmark，也不能從root／support／candidate減幅推秒數。raw／structured body增加尤其需要獨立實測完整downstream。

Stage F仍須另獲授權：至少6組fresh-process ABBA／BAAB、至少24筆完整recognition樣本，timer含proof／normalization／provenance／core／downstream；全體median改善至少10秒或10%，且至少4／6組after較快。性能未達停止review，不加seed reuse／cache補KPI。

RailTrack seed reuse仍暫停且未建立。本方案正式處理原76個Block fallback，並正規化原67個canonical roots；seed reuse的12–17秒只是舊76個legacy roots研究模型，不是新實測。兩方案對這76個roots的收益可能重疊，不能相加；目前未混入seed reuse實作。

沒有新增產品政策待決；未來manual／pending／excluded或context改變仍逐root重驗。後續剩6.1–6.3及7.1–7.3：性能驗收、通過後必要長期文件、最終全change驗證與review交付。仍不自動sync或archive。
