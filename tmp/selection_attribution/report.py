"""Generate disposable read-only attribution notes from retained raw evidence."""
from pathlib import Path
import json
import statistics as st

OUT=Path(__file__).parent
def load(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
x=load('analysis.json')
kinds=('candidate_canvas','candidate_tree','swap','restore','cancel')
names=dict(candidate_canvas='Candidate 畫布來源入口',candidate_tree='Candidate 真實 Treeview 事件',
           candidate_mouse='Candidate 真實 Canvas 點擊 P01→P07',swap='Pending swap',restore='Pending restore',cancel='Pending cancel')
profiles={v:load(v+'-profile-final.json') for v in ('before','after')}
def rows(v,k):return [r for r in profiles[v]['samples'] if r['kind']==k]
def first(v,k):return rows(v,k)[0]
def stage(v,k,label,key='inclusive_ms'):
    return st.median(r['stats'].get(label,{}).get(key,0) for r in rows(v,k))
def f(n):return f'{n:.1f}'
def table(headers,body):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in body])+'\n'
def span(r,label):
    es=[e for e in r['events'] if e['name']==label]
    return '；'.join(f"{e['enter_ms']:.2f}–{e['exit_ms']:.2f}" for e in es) if es else '0／不適用'
def timeline(k):
    b,a=first('before',k),first('after',k)
    handler={'candidate_canvas':'candidate_handler','candidate_tree':'candidate_handler','swap':'swap_handler','restore':'restore_handler','cancel':'cancel_handler'}[k]
    body=[('事件送入','0.00','0.00'),('Dialog handler',span(b,handler),span(a,handler)),
      ('Controller commit：state 已更新',span(b,'controller._commit'),span(a,'controller._commit')),
      ('Dirty request',span(b,'before_request')+'（原 bound request 的 hook）',span(a,'dirty_request')),
      ('Scheduler flush',span(b,'flush'),span(a,'flush')),
      ('Local classification','0／不適用',span(a,'local_kind')),
      ('Base signature／generation 所屬區段','0／不適用',span(a,'base_signature')),
      ('FULL renderer',span(b,'full_renderer'),'0／不適用'),
      ('Candidate layer／hits 重建',span(b,'candidate_layer'),'0（保留 hits identity）'),
      ('Selected／formal／pending markers',span(b,'marker'),span(a,'marker')),
      ('Selection overlay',span(b,'selection_overlay'),span(a,'selection_overlay')),
      ('Association：W3 無關聯線','0（無圖元產出）','0（update_associations=False）'),
      ('Temporary line／端點投影',span(b,'temporary_overlay'),span(a,'temporary_overlay')),
      ('Tree sync',span(b,'tree_sync'),span(a,'tree_sync')),
      ('Candidate rows',span(b,'rows'),span(a,'rows')),
      ('Candidate detail',span(b,'detail'),span(a,'detail')),
      ('Registration／reverse index','FULL 的原登記路徑',span(a,'registration')),
      ('Resource／base／candidate hits qualification','FULL preparation 路徑',span(a,'qualification')),
      ('Live count','FULL 路徑 find_all×2','qualification 內 find_all×1；registration 內×1'),
      ('Guard 產生',span(b,'guard'),span(a,'guard')),
      ('Guard 採用＋完成記錄','FULL 完成時建立 guard',span(a,'stamp')+'（前接 inline guard comparison／採用）'),
      ('Fixed bounds／axis',span(b,'axis'),'0／不適用'),
      ('Tk drain 起訖（包含 flush）',f"{b['handler_ms']:.2f}–{b['total_ms']:.2f}",f"{a['handler_ms']:.2f}–{a['total_ms']:.2f}"),
      ('root.update 返回／frame completion proxy',f(b['total_ms']),f(a['total_ms'])),
      ('NormalReference＋UI＋正式資料檢查，計時外',f(b['validation_ms'])+' ms',f(a['validation_ms'])+' ms')]
    return table(['區段；t=事件送入後 ms','Before 第 1 筆','After 第 1 筆'],body)

sections=['''# Candidate／Pending read-only 效能歸因

本檔只是 `tmp/` 的一次性分析筆記，不是 implementation report 或 OpenSpec artifact。

判斷：FULL count 減少省掉 Python scene 重建，卻不保證省掉 Tk 畫面重繪。B2 local 的全層 `tag_raise` 仍會帶來顯著的後續 drain 成本；安全驗證也新增直接工作，但不是全部 total 增加的解釋。擴樣未重現「local 穩定較慢」。最明確且可縮小的成本是無結構變更時仍重做全層 z-order restore。Candidate、Pending 均建議 **B**；尚未做產品修正或 archive。

## 1. Measurement comparability

歷史 JSON 的環境、目標點序列與工具程式可以核對，但缺少每筆完整 initial state／rows／detail／generation，不能追溯證明所有初始 UI 完全相同，也沒有 flush 分段，無法精確分配舊的 127 ms 等增加量。

| 檢查項 | 歷史限制與本輪處理 |
| --- | --- |
| Candidate 順序／prior | 舊主樣本 P01→P02→P03；本輪固定 W3，P01／P02 交替，每次記錄 initial／final |
| CandidateTree／detail | 舊 before 沒有完整候選明細讀值；本輪逐筆保存 rows、tree selection、detail 並配對比較 |
| Pending | swap 固定 P01,P02→P02,P01；restore／cancel 從已交換狀態回 P01,P02；推薦／正式來源均為 auto |
| No-op | restore 後的舊 cancel 本來是 no-op；本輪 cancel 先建立實際差異，全部樣本 assert changed |
| Full UI 入口 | 舊 pending 直接呼叫 controller；本輪用真正 Dialog command，包含 status 更新，雙方相同 |
| Tree 事件 | 舊工具 selection_set 後又手動 event_generate；本輪只用 selection_set 自然產生一次 virtual event |
| View／filters | 同一 bounds、scale、transform、1000×600 Canvas、W3；來源／角色全開，高程 all |
| Candidate data | 內容一致且每筆 generation 不變；before 版本沒有 `_generation` 欄位，不能要求跨版本數字相同 |
| Tk／display | Python 3.12.6，Tk 8.6.13，scaling 1.334646962233169；mapped／displayable 相同 |
| Before 來源 | 四份 apply 前 WORKTREE 快照 SHA-256 全符合原 baseline，不是 HEAD |
| After 來源 | 四份來源與既有 after-verified JSON 及目前產品 SHA-256 一致 |
| 暖機／GC／排空 | 每個入口先暖機 2 次；gc.collect 在計時外，保留自動 GC；同樣 root.update＋scheduler pending 排空 |
| 順序／儀器 | 三輪 B→A、A→B、B→A。低干擾僅量 handler／flush／drain；高 instrumentation 分開跑 |

第一輪 setup 分次 drain；後兩輪將 setup 通知合併為一次正常 FULL，降低計時外成本。同輪 before／after 使用相同 setup；因此結果亦分輪呈現。主 timer 與產品路徑不因 setup 改變。所有配對的 state、rows、detail、status、tree selection、viewport 與 displayability 均一致；generation 在各自樣本內穩定。revision 計數與物件 identity 不要求跨程序相同。

recognition 結果以同一個 `recognized-input.pickle` 在程序間傳遞，僅用於未計時的初始化；沒有修改 DXF／測試 fixture，也不是產品 cache。各程序保存相同 input SHA。DXF SHA：`c3352e9e830d49c699ad17c8faaca7b8b3f95e098b2850f8e2804e458e35e315`。

P01／P02 在畫布是 pending 端點，實際點擊會先進入 pick，故不冒充為 idle candidate mouse event。P01／P02 主樣本量 `_select_candidate_point(source="canvas")`；另外用同一 W3／視野的唯一非端點 P07 做真正 `<Button-1>`，三輪各 3 筆。它與 Treeview、入口樣本分開，因成本只做 N=9／版本的補測。

視窗 mapped／displayable 不等於 DWM 已呈現，也未鎖定桌面遮擋／系統負載。配對是相同輸入與序號，不是逐筆隨機交錯；輪次只能降低順序偏差，不能消除環境漂移。

## 2. Candidate timeline

以下為正式 profile 的第 1 筆 P01→P02，全部使用 `perf_counter_ns`；不是將不同樣本中位數相減。區段有巢狀重疊，不能相加。Before controller 保留原 bound scheduler request，因此 dirty request 以其 before-request hook 與 commit 區間定位；不把缺少 wrapper label 誤記成 0。
''',timeline('candidate_canvas'),'''Candidate generation 只讀代次與 tuple identity，沒有重算 candidate data；其 inline 比較包含在 local gate／base signature 內，沒有假造一個獨立 getter 耗時。After 每筆 qualification 重新投影 7 個 candidate hits 做一致性檢查，沒有替換 hits list。

Treeview 的完整事件時序另列如下；handler 前的排隊也包含於 total。
''',timeline('candidate_tree'),'''## 3. Pending timeline

三者 selected candidate 均固定 P01，正式端點／正式序列化不變。swap 的暫時線可見；restore／cancel 隱藏暫時線。實際 command 的 status 更新包括在 handler 內。各自的第一筆時序如下。

### Swap：P01,P02 → P02,P01
''',timeline('swap'),'''### Restore：P02,P01 → P01,P02（推薦，auto）
''',timeline('restore'),'''### Cancel：P02,P01 → P01,P02（正式，auto；確有差異）
''',timeline('cancel'),'''## 4. Cost decomposition

類別不是可以任意相加的 inclusive method times：例如 B 的 qualification 包含 D 的 Tcl 查詢，C 的 FULL renderer 包含原有 A 與 D。下表提供語意分解；callback／native 的 exclusive 觀測值另列，避免重算。

| 類別 | 實際觀察 |
| --- | --- |
| A 原有業務／UI | Controller state／revision／status，7 candidate rows、detail、tree、marker、temporary line、action controls；沒有新增第二輪 rows／detail／overlay |
| B 新增安全驗證 | 2 次 local gate、4 次 base signature、8 次 guard、1 次 registration／qualification／stamp；逐項覆核 base tag/state，而非只有 N 的算術 |
| C 舊 FULL 路徑 | Before 每筆重建完整 scene、candidate layer、member／error hits、axis；After 這些重建均為 0 |
| D Tk native／event | 保留圖元仍須 itemconfigure／coords／raise；全層 raise 可使後續 native redraw 很重。`residual = total - flush` 還含 handler、queue、未被包裝 callback、OS 排程，不能全部命名為純 Tk raster time |
| E 工具 | SHA、序列化、initial/final UI 讀值、NormalReference、logging、JSON 輸出都在主計時外；產品本來的 safety checks 留在計時內 |

正式 profile 第 1 筆 Candidate 的 exclusive 分類（ms，含 profiler 干擾；只作觀測，不代替低干擾主樣本）：
''']
safety={'local_kind','base_signature','qualification','registration','guard','guard_inputs','stamp'}
full={'full_renderer','candidate_layer','member_hits','error_hits','bounds','axis'}
body=[]
for v in ('before','after'):
    r=first(v,'candidate_canvas'); cats=dict(A=0.,B=0.,C=0.,D=0.)
    for key,s in r['stats'].items():
        c='D' if key.startswith('native.') else ('B' if v=='after' else 'C') if key in safety else 'C' if key in full else 'A'
        cats[c]+=s['exclusive_ms']
    body.append([v]+[f(cats[c]) for c in 'ABCD']+[f(r['total_ms']-sum(cats.values())),f(r['total_ms'])])
sections.append(table(['版本','A exclusive','B exclusive','C exclusive','D 同步 native','其餘未包裝時間','total'],body))
sections.append('此表餘數為 total 減去全部已觀測 exclusive 時間，已扣除 handler；與第 7 節 total−flush 的 residual 定義不同，不能混用。')
lowrows=[r for p in OUT.glob('*-low-*.json') for r in load(p.name)['samples']]
sections.append(f'''工具的完整 Review 序列化，在有獨立分項計時的 {sum('serialization_before_ms' in r for r in lowrows)} 筆低干擾樣本中，before-check 中位為 {st.median(r['serialization_before_ms'] for r in lowrows if 'serialization_before_ms' in r):.0f} ms、after-check {st.median(r['serialization_after_ms'] for r in lowrows if 'serialization_after_ms' in r):.0f} ms，另有計時外 NormalReference。這些解釋 probe 為何花很久，不是產品 total 的直接成本。Profile／ablation 每次完成後與固定正式 baseline 序列化比較，減少冗餘的前置序列化，並未略過最終檢查。

空函式 profile wrapper 校準約 {load('observer-calibration.json')['median_extra_ns_per_call']/1000:.1f} μs／call。數千次包裝會干擾 qualification；不能把 profile 的 42～53 ms 當成無觀察者成本，也不能按此常數直接扣掉 Tcl 計時。主樣本不包裝逐項 Canvas calls。

## 5. Safety overhead

下表為 after 正式 profile 各 3 筆的中位。括號為每操作 calls；guard／registration 為巢狀成本，不與 qualification 直接相加。
''')
body=[]
for label,title in [('local_kind','Local gate'),('base_signature','Base signature'),('qualification','Resource/base qualification（含 registration）'),('registration','Registration／reverse index'),('guard','全部 guard 產生'),('stamp','Guard 完成記錄／stamp'),('z_order','Z-order helper')]:
    body.append([title]+[f"{stage('after',k,label):.2f} ({stage('after',k,label,'count'):.0f})" for k in kinds])
sections.append(table(['ms（calls）']+[names[k] for k in kinds],body))
sections.append('''每筆：find_all×2（registration 1＋最終 count 1），合計約 0.65～0.97 ms；find_withtag×14（registration 8＋base identity 3＋stamp 3）；gettags×1435、itemcget(state)×1435。後兩者各約 8～12 ms/profile，還有 Python set／group／state 比較。Registration 並非最大宗；單純 N 計數更不是主因。

live N=1456、G=1435、V=1435、normal_count=1456。member／error hits 以 identity 保留；candidate hits 有 7 點投影＋值比較，不是重建。generation getter／tuple `is` 檢查屬 inline 小工作；guard construction 會多次取得並排序既有 review／visibility signature。

這些是目前正常 production path 的完成證據，沒有 debug toggle。全量 base tag/state 覆核比 N≤5000／4x 算術更重，但本輪沒有證明可以安全刪掉。沒有可直接採用的 O(1) live native counter：diagnostics count 是快照；Prepared item_ids 可保留舊 overlay inventory；Scene indexes 不能發現未登記 native item。純分析不新增 cache，也不把「helper 返回成功」逕自視為全部 ownership／culling 證據。

## 6. UI duplicate work

正式 profile call counts 證明 controller 只改 state／dirty；沒有先同步畫一次 overlay、flush 又畫一次的新增重複。Rows、detail、temporary 每個操作均一次。Pending 與 Candidate 的 UI 工作數量一致，只有 candidate 要 tree sync。
''')
body=[]
for label,title in [('rows','Rows 函式'),('row_value','逐列內容'),('detail','Detail'),('tree_sync','Tree sync'),('tree_rebuild','Tree rebuild'),('selection_overlay','Selection overlay'),('temporary_overlay','Temporary line'),('endpoint_hits','Pending hit test（命令入口不需）')]:
    body.append([title]+[f"{stage('before',k,label,'count'):.0f}→{stage('after',k,label,'count'):.0f}" for k in kinds])
sections.append(table(['Calls before→after']+[names[k] for k in kinds],body))
sections.append('''After selection_overlay 每筆 `update_associations=False`；沒有無差異 association 線 delete/create。Overlay 沒有 native create/delete，但會再次對未改變的 selected component／formal markers 設 coords/state。每次仍更新全部 7 rows；這是原有 A 工作，不是 B2 新增的雙重刷新。

After native 次數／操作：
''')
body=[]
for label,title in [('native.create_line','create_line'),('native.create_oval','create_oval'),('native.create_text','create_text'),('native.delete','delete commands'),('native.itemconfigure','itemconfigure'),('native.coords','coords'),('native.tag_raise','tag_raise')]:
    body.append([title]+[f"{stage('after',k,label,'count'):.0f}／{stage('after',k,label):.2f}" for k in kinds])
sections.append(table(['次數／profile ms']+[names[k] for k in kinds],body))
sections.append('''swap 的 temporary line 可見，會再 restore 一次全部 8 layers，因此 16 次 raise；其餘是 selection helper 的 8 次。Before FULL 是 1456 native creates，tag_raise 9 次（swap 10），delete command 3 次；command 數不等於刪除圖元數。FULL count 下降不等於 Tk 不需要 redraw。

## 7. Tk variance

低干擾的 flush 明顯縮短，但 Candidate 的 residual 常增加；它包括 native paint／geometry／queue／OS scheduling，沒有量到 DWM／GPU 的個別成本。不能將 residual 全部歸於 validation。after 清單保留一筆 total=2287.7 ms、flush=229.0 ms、residual=2058.7 ms、GC=[2,0,0]；沒有刪除該樣本。

z-order ablation 的 15／15 個 total 配對差均下降，而同步 raise 合計通常不到 1 ms；差異主要落在 flush 之外。這強力支持「全層 raise 讓既有場景仍需大量 Tk 後續重繪」的歸因；沒有直接追蹤 Tk C renderer／DWM，所以不能宣稱取得每個 raster 子階段的精確成本。安全檢查不是 total 波動的完整解釋。

舊資料只分 handler／drain，drain 本來包含 deferred flush；無法把舊 +127.2／+38.3 ms 精確追溯到上述某一段。新樣本推翻的是「local 必然穩定較慢」的推論，不是抹除舊數值。

## 8. Expanded samples

每個數字是 observed distribution；p95 為 nearest rank，非 FPS／延遲保證。N 為每個版本；全部有效樣本保留，暖機預先排除，沒有事後去掉慢點。paired faster 按同輪同 index 相比，只是描述性指標。
''')
body=[]
for k in kinds+('candidate_mouse',):
    d=x['low'][k]; b=d['before']['total_ms'];a=d['after']['total_ms']; ps=d['comparability']
    body.append([names[k],b['n'],f(b['median'])+'→'+f(a['median']),f(b['p95'])+'→'+f(a['p95']),
                 f(b['min'])+'–'+f(b['max']),f(a['min'])+'–'+f(a['max']),f"{round(d['after_faster_fraction']*len(ps))}/{len(ps)}"])
sections.append(table(['入口','N／版本','median ms B→A','p95 ms B→A','before range','after range','after faster'],body))
body=[]
for k in kinds:
    d=x['low'][k]
    body.append([names[k]]+[f"{d['before']['rounds']['before-low-'+str(i)]['median']:.1f}→{d['after']['rounds']['after-low-'+str(i)]['median']:.1f}" for i in (1,2,3)])
sections.append(table(['分輪 total median','1：before→after','2：after→before','3：before→after'],body))
sections.append('''所有 378 筆低干擾樣本均 changed、正式資料相同、最終 NormalReference／UI 通過，Tk callback errors=0；before FULL=1／次、after FULL=0／次。Profile 30 筆與 ablation 135 筆另外保存，不混入上表。真實 Canvas 只 N=9，p95 即最大值，不能拿它承諾日常尾端延遲。

## 9. Ablation results

每入口／每略過項目 N=3。各 index 用前後完整 local 對照的均值作附近 control，再算該次差；表為這三個配對差的 median [min,max]，負值較快。不是不同組 median 相減，不是可以相加的精確成本。操作順序每輪輪替；control 仍有波動，故小差異不作強因果結論。

resource 略過整個 `_qualify_preview_local_base`（包括 registration），registration 只略過其子函式，兩者不能相加。guard 只略過 post-qualification 的 guard 採用＋stamp，request／flush gate 不動。ui 略過 rows／detail／tree sync；overlay 略過 selection／temporary；zorder 只略過全層 restore。
''')
body=[]
for name in ('resource','registration','guard','ui','overlay','zorder'):
    body.append([name]+[f"{st.median(r['delta'] for r in x['ablation'][k]['paired'][name]):.0f} [{min(r['delta'] for r in x['ablation'][k]['paired'][name]):.0f},{max(r['delta'] for r in x['ablation'][k]['paired'][name]):.0f}]" for k in kinds])
sections.append(table(['配對 total Δ ms']+[names[k] for k in kinds],body))
body=[]
for name in ('resource','registration','guard','ui','overlay','zorder'):
    body.append([name]+[f"{st.median(r['flush_delta'] for r in x['ablation'][k]['paired'][name]):.1f}" for k in kinds])
sections.append(table(['配對 flush Δ median ms']+[names[k] for k in kinds],body))
sections.append('''resource 略過使 flush 少約 15～26 ms，但 total 在部分配對反而增加，證明單用 total 差不能估精確 safety 成本。registration／guard 小成本被事件波動淹沒；不能將 tree guard 組的大幅 total 降低全部當作 guard 成本。

ui 與 overlay 不能當可交付對照：ui 組 native reference 可過，但 rows／detail／tree 尚未完成；overlay 組 15／15 在修復前 native reference 失敗。每次都在計時外用正常 helpers 修復，再通過 NormalReference、完整 UI 與正式 baseline 比較；不得把修復外移視為產品加速。

resource／registration／guard 的參考畫面可過，不代表移除 safety 可交付；guard 組也沒有認證新的 Pan guard。只有本次 zorder 組在未修復狀態即保持畫面／hits／UI 等價，15／15 total 都下降，約 54～201 ms；它是最一致的有限反事實證據。135 筆 ablation 的 FULL 均為 0，最終 reference／formal 全過，callback errors=0。

## 10. Candidate recommendation

**B：保留 B2 contract，先做小型瘦身。** 主樣本 Canvas 入口 41／45、Treeview 27／45 較快，真實 Canvas 9／9 較快，沒有穩定比 FULL 慢的證據，故不選 C。另一方面，全層 z-order 對 unchanged base 的 native 成本有一致配對證據；應優先處理這一個小範圍工作，不放寬 qualification。

## 11. Pending recommendation

**B：swap／restore／cancel 均保留 local，先做相同小型瘦身。** 全層 raise 略過各 3／3 有收益且畫面等價；swap 還會重複兩輪全層 restore。當前多數樣本已較 FULL 快，沒有因必要 safety 成本而需要恢復 FULL 的證據。

## 12. Smallest safe follow-up

只做一項：**對 R2／R3 成功 local、且本次沒有 native 圖元新建／刪除的更新，保留既有 layer order，跳過對全部基礎層的 restore。** 若 helper 補建／刪除任何 overlay，仍沿既有完整 restore，確保 coordinate axis／temporary／selection 順序。用單次 helper 的結構變更結果判斷，不新增持久 cache 或 framework。

本輪 ablation 只證明此 fixture／這些操作可維持順序，不證明全域無條件刪除 helper 安全。未來若獲授權，仍要用既有 focused cases 驗圖層、補建圖元、fallback 及 immediate Pan。Member／工具 lifecycle 以及 guard、registration、5000／4x、coverage、release FULL 全保留；不順便瘦身其他路徑。

## 13. Archive recommendation

**建議極小修正後 archive。** 這是 performance 建議，不是正式決策；本輪沒有 archive、修改 tasks 或開新 change。

## 14. Blocking

沒有觀察到新的 correctness Blocking；B2 correctness 的既有結論不重開。本輪是 performance／archive 時機的決策。故意略過 overlay 的失敗畫面屬分析組的預期結果，不是目前產品 correctness regression。

本輪 protected baseline 1321 個檔案 SHA-256 全相同，protected 路徑沒有新增檔案。沒有修改 planning、production、tests、fixtures、docs、main specs、active change、archive、schema 或 persistence；沒有 apply／archive。未重跑 444 項測試，也未改其 assertions 或 skip；依使用者前提接受既有 correctness 結論，新增檢查只在一次性探針。

暫存資料位置與用途（皆非正式產品檔案）：

| 位置 `tmp/selection_attribution/` 下 | 用途 |
| --- | --- |
| probe.py | native Tk 一次性低干擾／profile／ablation／實際點擊探針 |
| run.py、run_pointer.py | 序列與三輪交替順序 driver |
| before-low-1..3.json、after-low-1..3.json、同名 log | 360 筆低干擾主樣本 |
| before-pointer-1..3.json、after-pointer-1..3.json、同名 log | 18 筆真實 Canvas 點擊補測 |
| before-profile-final.json、after-profile-final.json、log | 30 筆完整時序、call counts、native timings |
| after-ablation-final.json、log | 135 筆對照及逐項略過組，含修復前／後檢查 |
| before-profile-pilot.json | 15 筆早期 profile，全保留，未混入正式結論 |
| recognized-input.pickle | 相同 recognized input 的程序間傳遞，未在 timer 讀取 |
| historical-audit.json | 原始 before-final／after-verified 四個 JSON 的環境、樣本、hash 核對 |
| protected-before.json | 本輪開始時正式檔案 SHA baseline |
| analysis.json、analyze.py | 全樣本分布、配對、時序摘要及 protected scope audit |
| integrity.json、audit.py | 快照／產品來源 provenance、543 筆正式量測檢查、tmp Python AST 與正式檔案範圍核對 |
| observer-calibration.json | 高 instrumentation observer 的空函式成本校準 |
| runs.json、pointer-runs.json | 所有 native 程序 exit=0 與執行順序 |
| report.py、report.md | 本次臨時分析筆記產生器與結果，不改 implementation report |

歷史原始來源保留於 `tmp/reduce_dxf_preview_selection_b2/`：`before-final.json`、`after-verified.json`、`before-final-supplement.json`、`after-verified-supplement.json`、對應 logs、`before/dxf_import/` snapshots 與 `baseline.json`；沒有覆寫。

程式證據：`dxf_import/dialog.py:7332` local gate，`:7364` registration，`:7394` qualification，`:7441` layer restore，`:7622` local flush／guard adoption，`:8688` selection overlay，`:8838` temporary overlay；原始完整 trace 可從各 profile JSON 的 `events`、`stats`、`scope_stats` 檢查。
''')
(OUT/'report.md').write_text('\n'.join(sections),encoding='utf-8')
print('wrote',OUT/'report.md')
