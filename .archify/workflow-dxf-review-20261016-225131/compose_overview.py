"""Compose workflow by user operations, preserving inspected behavioral evidence."""
import json
from pathlib import Path

base = Path(__file__).resolve().parent
p = base / 'candidate.json'
d = json.loads(p.read_text(encoding='utf-8'))
original = json.loads((base / 'evidence.json').read_text(encoding='utf-8'))
by_id = {n['id']: n for n in d['nodes']}
mapping = dict(entry='intake', read='intake', settings='intake', recognize='recognize',
               review='review', gate='gate', record='apply', apply='apply', done='done',
               rollback='rollback', pause='pause', resume='resume', restore='resume',
               recovery='recovery', **{'keep-paused':'keep-paused', 'stop':'stop'})
(base / 'abstraction-map.json').write_text(json.dumps(dict(
    reason='Group internal entry/setup, completion recording, and cache restoration under the user operations that own them.',
    nodes=mapping, original_relationships=original['relationships']),ensure_ascii=False,indent=2),encoding='utf-8')

for n in d['nodes']:
    for key in ['yOffset']:n.pop(key,None)
    n['width']=158
    n['height']=70

intake = by_id['read']
intake.update(id='intake',lane='main',col=0,label='匯入入口與圖層設定',sublabel='選檔／讀圖／指定角色',tag='NONE 新建；REVIEW 走續作')
intake['sources']=[dict(path='main.py',line=7440,end_line=7472,label='入口與狀態分流'),
                   dict(path='dxf_import/dialog.py',line=1039,end_line=1061,label='圖層設定與辨識'),
                   dict(path='dxf_import/importer.py',line=247,end_line=257,label='ezdxf 與 fingerprint')]
by_id['recognize'].update(lane='main',col=1,sublabel='WCS／關聯／診斷／replay')
by_id['review'].update(lane='main',col=2,sublabel='修正、確認、設定座標')
by_id['gate'].update(lane='main',col=3,sublabel='無待排除／無錯誤／座標有效',tag='有草稿或提醒須確認')
by_id['apply'].update(lane='main',col=4,label='記住並套用 Project',sublabel='驗證來源 → stage → adopt',tag='replace／append')
by_id['apply']['sources']=[dict(path='main.py',line=7518,end_line=7563,label='先驗證並 remember'),
                          dict(path='bracing_optimizer/application/project_service.py',line=281,end_line=349,label='初始 Zoning 與 staging'),
                          dict(path='main.py',line=7565,end_line=7611,label='採用／回復／COMPLETED')]
by_id['done'].update(lane='main',col=5,sublabel='清結果／cache；dirty',tag='COMPLETED')
by_id['pause'].update(lane='continuation',col=1,sublabel='序列化與 cache；dirty',tag='未更新 Project rows')
by_id['resume'].update(lane='continuation',col=2,label='繼續並恢復 Review',sublabel='查來源；cache 或重辨識',tag='僅 REVIEW')
by_id['resume']['sources']=[dict(path='main.py',line=7622,end_line=7698,label='來源檢查與 cache gate'),
                           dict(path='dxf_import/dialog.py',line=767,end_line=771,label='cache／重辨識二選一'),
                           dict(path='dxf_import/review_workflow.py',line=635,end_line=666,label='replay 人工決策')]
by_id['recovery'].update(lane='continuation',col=3,sublabel='Exact 或相容＋明確同意',tag='提交前再驗證')
by_id['keep-paused'].update(lane='continuation',col=4,sublabel='取消／拒絕／恢復失敗',tag='原工程／結果不變')
by_id['stop'].update(lane='failure',col=0,sublabel='取消、失敗或已完成',tag='保留既有工程資料')
by_id['rollback'].update(lane='failure',col=4,sublabel='staging 不改；adopt 回復',tag='保留 REVIEW 可續作')
d['nodes']=[intake]+[by_id[x] for x in ['recognize','review','gate','apply','done','pause','resume','recovery','keep-paused','stop','rollback']]
d['lanes']=[dict(id='main',label='匯入主線｜從 DXF 到 Current Project'),
            dict(id='continuation',label='暫停與來源恢復｜尚未套用工程資料',variant='exception'),
            dict(id='failure',label='失敗與返回｜保留既有狀態',variant='exception')]
d['mainPath']=['intake','recognize','review','gate','apply','done']
evidence={x['id']:x for x in original['relationships']}
selected=[
    ('recognition','intake','recognize','NONE：完成圖層設定'),
    ('present-review','recognize','review','結果／診斷'),
    ('change-layers','review','intake','改圖層重辨識'),
    ('request-complete','review','gate','點完成'),
    ('not-ready','gate','review','未通過／不同意'),
    ('complete-outcome','gate','apply','檢核及必要確認通過'),
    ('commit-success','apply','done','採用與更新成功'),
    ('read-abort','intake','stop','取消／讀取失敗／COMPLETED'),
    ('fingerprint-rejected','apply','stop','來源驗證失敗'),
    ('apply-failed','apply','rollback','staging／採用例外'),
    ('pause-review','review','pause','無待排除時暫停／關閉'),
    ('continue-paused','pause','resume','點繼續匯入'),
    ('restore-live','resume','review','來源相符並恢復'),
    ('need-recovery','resume','recovery','來源不可用且選重試'),
    ('recovery-ok','recovery','resume','驗證並採用成功'),
    ('recovery-not-applied','recovery','keep-paused','取消／拒絕／失敗'),
    ('resume-cancel','resume','keep-paused','取消恢復'),
    ('retry-after-apply','rollback','resume','稍後繼續'),
]
old_edges={e['id']:e for e in d['edges']}
d['edges']=[]
for id,f,t,label in selected:
    edge=dict(id=id,**{'from':f,'to':t},label=label,
              role=old_edges[id]['role'],variant=old_edges[id]['variant'])
    if id=='change-layers':edge.update(route='up-channel',fromSide='top',toSide='top')
    d['edges'].append(edge)
d['semanticChecks']=dict(allowedRoots=['intake'],allowedTerminals=['done','stop','keep-paused'],
                         requiredPaths=[dict(**{'from':'intake','to':'done'}),dict(**{'from':'pause','to':'review'})])
# Explicitly preserve grouped internal behavior, along with original edge evidence.
d['cards'][0]['items'][0]='主線：NONE → 選檔、讀圖與圖層設定 → 辨識 → 人工 Review → 完成檢核 → 驗證來源、記住 Review、staged Project 採用 → COMPLETED。'
d['cards'][0]['items'].append('入口為 REVIEW 時直接改走「繼續並恢復 Review」；圖層未變且已有結果時可略過重新辨識。Main 的記住 Review 與 Workflow 的 cache 還原已收進所屬操作節點。')
d['cards'][0]['items'].append('本圖採使用者操作層次；內部呼叫的來源映射保存在 abstraction-map.json，不代表每個方塊只有一個函式。')
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
out=[]
for id,f,t,label in selected:
    item=dict(evidence[id]);item.update(source=f,target=t,label=label);out.append(item)
(base/'evidence.json').write_text(json.dumps(dict(nodes=d['nodes'],relationships=out,
    internal_relationships_preserved=original['relationships']),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Overview:',len(d['nodes']),'nodes,',len(d['edges']),'relationships')
