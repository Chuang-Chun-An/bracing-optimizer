import json
from pathlib import Path
p=Path(__file__).resolve().parent/'source-recovery.candidate.json'
d=json.loads(p.read_text(encoding='utf-8'))
ns={n['id']:n for n in d['nodes']}
candidate=ns['candidate-check']
candidate.update(label='來源恢復子流程',sublabel='選檔／驗證／確認／採用',tag='Exact 直接；不同需相容＋同意')
candidate['sources']=[{'path':'main.py','line':3283,'end_line':3399,'label':'選檔至採用或退出'}, {'path':'bracing_optimizer/application/project_service.py','line':626,'end_line':719,'label':'Exact／隔離 recovery'}, {'path':'bracing_optimizer/application/project_service.py','line':827,'end_line':874,'label':'提交前再驗證'}]
preserve=ns['preserve'];preserve['col']=0
back=ns['revalidate'];back.update(id='adopted',label='恢復已採用',sublabel='接回來源與 cache 檢查',tag='仍為 REVIEW；未改 Project')
d['nodes']=[ns[x] for x in ['continue-review','source-check','restore-review','live-review']]+[preserve,candidate,back]
def e(id,f,t,label=None,role='main',variant='default'):
    a={'id':id,'from':f,'to':t,'role':role,'variant':variant}
    if label:a['label']=label
    return a
d['edges']=[e('continue-source','continue-review','source-check'),e('source-ok','source-check','restore-review','相符'),e('open-review','restore-review','live-review'),e('source-invalid','source-check','candidate-check','不可用','branch','security'),e('candidate-accepted','candidate-check','adopted','已採用',variant='emphasis'),e('candidate-rejected','candidate-check','preserve','未採用','error','security'),e('recovery-return','adopted','source-check','接回續作','return','dashed')]
d['cards'][0]['items'].append('來源恢復子流程已包含重試／取消提示、候選選取、Exact 或 compatible evaluation、必要接受與 commit-time revalidation；失敗與拒絕均走未採用，成功才接回續作。')
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
