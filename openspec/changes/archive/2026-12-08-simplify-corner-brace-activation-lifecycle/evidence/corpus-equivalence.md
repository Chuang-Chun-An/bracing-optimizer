# 正式語料整理前後完全等價

## 閱讀導航

- 現在必讀：對帳結論與數量表。
- 實作前閱讀：[design E1–E3](../design.md)；本頁只記驗收證據。
- 需要時再讀：`tmp/simplify_corner_brace_activation_lifecycle/corpus-comparison.json`、`before/`、`after-resume/` 及各份完整差異檔。

## 對帳結論與數量表

四份核准語料都完成真實 DXF read → Workflow recognition → World／Review／completion 的整理前後配對。每份均逐欄比較六份投影：完整 World、Review、World debug、Review 保存資料、逐 root 證據 ledger、實際函式呼叫 ledger；全部零差異，六份各自的 SHA-256 亦相同。

| 語料 | 來源roots | Formal | Bodies | Admissions | Relationship assessments | Contacts |
|---|---:|---:|---:|---:|---:|---:|
| Y05第三層 | 76 | 76 | 264 | 264 | 76 | 76 |
| Y29第一層 | 42 | 74 | 227 | 225 | 76 | 73 |
| Y1A | 26 | 52 | 156 | 156 | 52 | 52 |
| Y05第一層 | 97 | 65 | 74 | 0 | 74 | 0 |

各欄是不同既有 evidence 集合的實際數量，不把 relationship／admission 數強制等同 formal 數。全角色 diagnostics、ownership、geometry、來源與 ordering 均包含在完整投影內，沒有只比角撐數量。

Y05第三層仍為18個完整Ownership後段、58個明確省略重型後段。另一個 template-mode 維度仍為8 prototype／67 template／1 fallback，不能將67稱為T8省略數。逐 root 的 raw bits／leaf／order、tracks／pairs／bodies、admissions、unit plan／ranking、來源、cuts、ownership與理由均相同。

Y05實際觀察的函式總呼叫次數前後完全相同：

| 函式／工作 | 前 | 後 |
|---|---:|---:|
| 完整canonical geometry builder | 9 | 9 |
| 獨立tolerant支持audit | 76 | 76 |
| 完整canonical finite Ownership | 18 | 18 |
| Exact visible-support producer入口 | 76 | 76 |
| Tolerant bundle producer入口 | 76 | 76 |
| 每root admission measure入口 | 76 | 76 |

root無法直接歸屬的builder呼叫保留為shared觀察，不任意分配；逐root的`canonical_calls`、route／mode與真正Ownership執行狀態另由完整ledger逐筆核對，亦零差異。

## 比較方法與完整性

使用同一workspace、revision＋dirty source／assets、Python3.12.6／Windows11／Tcl/Tk8.6.13及相同正式圖層／support-design-v2設定。Tk實際建立、update、destroy；每次capture前後的來源清冊皆未漂移。

完整 dataclass 欄位不因`compare=False`／private／debug而刪除；浮點以`float.hex()`保存binary64值（含signed zero），Fraction保留精確分子分母。序列原順序保留，不排序diagnostics或候選陣列；只有原本無順序的set以固定形式投影。所有正式保存payload亦獨立比較。沒有使用0.5／12mm預算接受本次新差異，也沒有修改DXF、golden、saved corpus或核准reference。

中斷的`after/`及`stage-c/`沒有完成summary，保留原日誌但不計為通過；正式整理後證據採完整結束的`after-resume/`。本次capture有觀察器，且部分correctness工作並行，秒數僅供執行追溯，**不是正常benchmark或加速／退化證據**。歷史完整wall-time結論保持inconclusive。
