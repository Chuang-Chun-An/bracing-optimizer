"""Split primary user workflow and nested source recovery into linked diagrams."""
import copy
import json
from pathlib import Path

base=Path(__file__).resolve().parent
candidate=json.loads((base/'candidate.json').read_text(encoding='utf-8'))
(base/'candidate-expanded.json').write_text(json.dumps(candidate,ensure_ascii=False,indent=2),encoding='utf-8')
nodes={n['id']:n for n in candidate['nodes']}
original=json.loads((base/'abstraction-map.json').read_text(encoding='utf-8'))
sources={e['id']:e for e in original['original_relationships']}

def edge(id,f,t,label='',role='main',variant='default',**extra):
    e=dict(id=id,**{'from':f,'to':t},role=role,variant=variant,**extra)
    if label:e['label']=label
    return e

main=copy.deepcopy(candidate)
main['lanes']=[dict(id='main',label='匯入與 Review 主線'),dict(id='exceptions',label='暫停／失敗／返回',variant='exception')]
main['nodes']=[copy.deepcopy(nodes[x]) for x in ['intake','recognize','review','gate','apply','done','pause','stop','rollback']]
for n in main['nodes']:
    if n['id'] in ['pause','stop','rollback']:n['lane']='exceptions'
    if n['id']=='pause':n['col']=2;n['tag']='無待排除才可暫停';n['sublabel']='保存 Review；工程資料未套用'
    if n['id']=='rollback':
        n.update(label='保留或回復既有資料',sublabel='來源／staging／adopt 失敗',tag='remember 成功才留 REVIEW')
    if n['id']=='intake':n['tag']='NONE 新建；REVIEW 見續作圖'
main['edges']=[
    edge('recognition','intake','recognize'),edge('present-review','recognize','review'),
    edge('change-layers','review','intake','改圖層重辨識','return','dashed',route='up-channel',fromSide='top',toSide='top'),
    edge('request-complete','review','gate'),
    edge('not-ready','gate','review','未通過／不同意','return','security',route='bottom-channel',fromSide='bottom',toSide='bottom'),
    edge('complete-outcome','gate','apply','通過並確認',variant='emphasis'),
    edge('commit-success','apply','done',variant='emphasis'),
    edge('read-abort','intake','stop','取消／失敗／COMPLETED','error','security'),
    edge('apply-failed','apply','rollback','失敗','error','security'),
    edge('pause-review','review','pause','暫停／關閉','branch','dashed'),
]
main['semanticChecks']=dict(allowedRoots=['intake'],allowedTerminals=['done','stop','pause','rollback'])
main['cards'][0]['items'].append('暫停後按「繼續匯入」，請接著看同資料夾 source-recovery.html；該圖展開來源驗證、快取與 Exact／compatible recovery。')
main['cards'][0]['items'].append('來源檢查失敗時 preserve；staging 失敗尚未改 Project；adopt 例外恢復 Project／results／caches。只有先 remember 成功的 complete outcome 才已保存為 REVIEW。')
(base/'candidate.json').write_text(json.dumps(main,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

detail=copy.deepcopy(candidate)
detail['meta']['title']='DXF Review｜繼續、快取與來源恢復'
detail['meta']['output']=str(base.relative_to(base.parents[1])).replace('\\','/')+'/source-recovery.html'
detail['lanes']=[dict(id='continue',label='繼續 Review'),dict(id='recover',label='來源恢復與確認',variant='exception')]
def node(id,lane,col,label,sub,refs,type='backend',tag=None):
    r=dict(id=id,lane=lane,col=col,type=type,label=label,sublabel=sub,width=180,height=76,sources=refs)
    if tag:r['tag']=tag
    return r
def s(p,a,b,t):return dict(path=p,line=a,end_line=b,label=t)
detail['nodes']=[
    node('continue-review','continue',0,'點繼續匯入','只允許 REVIEW', [s('main.py',7649,7658,'繼續入口')],'frontend'),
    node('source-check','continue',1,'來源存在且相符？','managed／saved source · SHA-256',[s('main.py',7622,7647,'來源與 fingerprint')],'security'),
    node('restore-review','continue',2,'恢復快取或重辨識','cache 須同 fingerprint＋layers',[s('main.py',7658,7683,'cache gate'),s('dxf_import/dialog.py',767,771,'快取或辨識'),s('dxf_import/review_workflow.py',635,666,'重辨識與安全 replay')],tag='無快取則重辨識＋replay'),
    node('live-review','continue',3,'重新進入人工 Review','仍須完成檢核才能套用 Project',[s('main.py',7677,7683,'回到 Review Dialog'),s('dxf_import/dialog.py',2404,2414,'還原檢核畫面')],'frontend'),
    node('candidate-check','recover',1,'選取候選並驗證','Exact：直接；不同：隔離恢復',[s('main.py',3283,3309,'選候選與 evaluation'),s('bracing_optimizer/application/project_service.py',626,719,'Exact／changed-content evaluation')],'security',tag='不同內容須相容＋明確接受'),
    node('revalidate','recover',2,'重新驗證並採用','候選內容與 saved state 都不可 stale',[s('main.py',3325,3399,'確認與原子採用'),s('bracing_optimizer/application/project_service.py',827,874,'commit-time guard')],'backend',tag='成功接回來源檢查'),
    node('preserve','recover',3,'保留原暫停狀態','取消／拒絕／驗證失敗',[s('main.py',3294,3343,'取消／拒絕／失敗'),s('main.py',3354,3368,'stale plan 不採用')],'external',tag='可重試；不改 Project／結果'),
]
detail['edges']=[
    edge('continue-source','continue-review','source-check'),
    edge('source-ok','source-check','restore-review','可用且相符',variant='emphasis'),
    edge('open-review','restore-review','live-review'),
    edge('source-invalid','source-check','candidate-check','不可用且選重試','branch','security'),
    edge('candidate-accepted','candidate-check','revalidate','Exact 或相容且接受',variant='emphasis'),
    edge('recovery-return','revalidate','source-check','採用成功','return','dashed',route='bottom-channel',fromSide='bottom',toSide='bottom'),
    edge('commit-rejected','revalidate','preserve','未採用','error','security'),
    edge('candidate-rejected','candidate-check','preserve','取消／拒絕／不相容','error','security',route='up-channel',fromSide='top',toSide='top'),
    edge('cancel-source-recovery','source-check','preserve','取消恢復','branch','dashed',route='outside-right',fromSide='top',toSide='right'),
]
detail['mainPath']=['continue-review','source-check','restore-review','live-review']
detail['semanticChecks']=dict(allowedRoots=['continue-review'],allowedTerminals=['live-review','preserve'])
detail['cards'][0]['items']=['此圖接在主圖的暫停後，或主畫面目前為 REVIEW 並點繼續匯入時。','來源有效時，若 same-session cache 的 fingerprint 與 layers 皆相符，直接恢復；否則重新辨識並安全 replay。','恢復只回到 Review，不等於完成匯入；回主圖通過完成 gate 後才能改 Project。','主圖位於同資料夾 dxf-review.html。']
(base/'source-recovery.candidate.json').write_text(json.dumps(detail,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Primary:',len(main['nodes']),len(main['edges']),'Recovery:',len(detail['nodes']),len(detail['edges']))
