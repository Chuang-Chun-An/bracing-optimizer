"""Build only the A2 diagram artifacts; never edit application sources."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
APP = 'bracing_optimizer/application/'
PRE = 'bracing_optimizer/presentation/dialogs/'
DOM = 'bracing_optimizer/domain/'
ALG = 'bracing_optimizer/algorithms/'
INF = 'bracing_optimizer/infrastructure/'

def ref(path, line, end, label):
    return dict(path=path, line=line, end_line=end, label=label)

components = []
facts = {}
def node(id, label, sublabel, role, x, y, sources, type='backend'):
    components.append(dict(id=id, type=type, label=label, sublabel=sublabel,
                           tag=role, pos=[x,y], size=[280,110], sources=sources))
    facts[id] = dict(responsibility=role, sources=sources)

node('main', 'SupportInputApp', 'main.py', 'UI 協調、狀態採用；持有正式 model 參考',470,80,
     [ref('main.py',645,665,'注入協作者'),ref('main.py',751,757,'建立正式 model 參考'),ref('main.py',464,485,'一次採用 runtime state')], 'frontend')
node('dialogs', '主要 Solver Dialogs', 'presentation/dialogs/*_solver_dialog.py', '背景工作、進度、guard 與成果 callback',900,80,
     [ref(PRE+'support_solver_dialog.py',443,459,'SupportSolverDialog 呼叫 use case'),ref(PRE+'waler_solver_dialog.py',687,704,'WalerSolverDialog 呼叫 use case'),ref(PRE+'waler_global_solver_dialog.py',324,338,'WalerGlobalSolverDialog 呼叫 use case')], 'frontend')
node('dxf', 'DXF Import & Review', 'dxf_import/ • DXFImportDialog', '收合子系統；Live Review owner = DXFReviewWorkflow',40,80,
     [ref('dxf_import/dialog.py',169,176,'回傳明確 outcome'),ref('dxf_import/dialog.py',293,307,'對外 Dialog'),ref('dxf_import/review_workflow.py',243,260,'Workflow 擁有 live Review state')], 'external')

node('service', 'ProjectService', 'application/project_service.py', 'Project 保存／載入、DXF apply 與 hydration',470,380,
     [ref(APP+'project_service.py',242,255,'Project use-case 協調'),ref(APP+'project_service.py',283,320,'DXF apply boundary'),ref(APP+'project_service.py',587,623,'載入／驗證／hydrate')])
node('data', 'ProjectDataModel', 'application/project_data.py', 'STATE OWNER｜正式工程輸入、庫存與材料定義',900,380,
     [ref(APP+'project_data.py',290,326,'正式輸入 owner'),ref(APP+'project_data.py',497,503,'透過 Mapper 轉 Domain')])
node('material-edit', 'MaterialSpecEditing', 'application/material_spec_editing.py', '材料定義、引用同步與 staged transaction',470,650,
     [ref(APP+'material_spec_editing.py',96,106,'複製暫存，不改正式 models'),ref(APP+'material_spec_editing.py',198,228,'staged models 與 effects')])
node('results', 'ProjectResultModel', 'application/project_results.py', 'STATE OWNER｜ResultHistory、選用與目前驗證',900,650,
     [ref(APP+'project_results.py',122,161,'唯一成果歷史與唯讀投影'),ref(APP+'project_results.py',176,204,'選用／覆寫／驗證狀態')])
node('manual', '人工 Support／Waler 方案編輯', 'application/plan_editing.py', 'SupportPlanEditing / WalerPlanEditing；評估草稿',470,920,
     [ref(APP+'plan_editing.py',162,181,'SupportPlanEditing'),ref(APP+'plan_editing.py',850,857,'WalerPlanEditing'),ref(APP+'manual_result_history.py',1,50,'人工修改的歷史 staging')])
node('builders', 'SupportInputBuilder / WalerInputBuilder', 'application/solver_input_builder.py', '讀取正式輸入，建立 Solver snapshot；不啟動搜尋',900,920,
     [ref(APP+'solver_input_builder.py',322,348,'Support input'),ref(APP+'solver_input_builder.py',670,707,'Waler input')])
node('opt-waler', 'OptimizeWaler', 'application/optimize_waler.py', '單根 Waler 求解協調、候選保留與診斷',470,1190,
     [ref(APP+'optimize_waler.py',82,108,'Use Case 入口'),ref(APP+'optimize_waler.py',210,225,'呼叫 Waler 搜尋')])
node('opt-global', 'OptimizeWalerGlobal', 'application/optimize_waler_global.py', '協調逐根候選，再呼叫全場候選選擇',900,1190,
     [ref(APP+'optimize_waler_global.py',74,94,'Use Case 入口'),ref(APP+'optimize_waler_global.py',132,147,'重用 OptimizeWaler'),ref(APP+'optimize_waler_global.py',216,227,'全場候選選擇')])
node('opt-support', 'OptimizeSupportZone', 'application/optimize_support_zone.py', 'Support 分區求解、候選 cache 與診斷協調',900,1460,
     [ref(APP+'optimize_support_zone.py',51,80,'Use Case 入口'),ref(APP+'optimize_support_zone.py',440,449,'呼叫 Support 全域配置')])

node('persistence', 'Project Persistence', 'infrastructure/project_persistence.py', 'ProjectSerializer / DxfAssetManager；JSON 與 managed DXF',40,380,
     [ref(INF+'project_persistence.py',196,225,'ProjectSerializer 結構驗證'),ref(INF+'project_persistence.py',465,482,'DxfAssetManager'),ref(INF+'project_persistence.py',861,890,'暫存、備份與正式檔替換')])
node('cad', 'CAD Event Adapter', 'infrastructure/cad_builder.py', 'TempEventWatcher / CadEventMapper；不擁有 Project',40,650,
     [ref(INF+'cad_builder.py',387,407,'讀取事件與映射職責'),ref(INF+'cad_builder.py',958,980,'輪詢／acknowledge')])
node('exports', 'Excel / DXF Export', 'infrastructure/*_result_export.py', 'ExcelResultExporter；DXF 匯出 module',40,920,
     [ref(INF+'excel_result_export.py',442,455,'ExcelResultExporter'),ref(INF+'excel_result_export.py',500,518,'工作簿 I/O'),ref(INF+'dxf_result_export.py',1990,2013,'DXF 成果輸出邊界')])

node('alg-global', 'Global Waler Solver', 'algorithms/waler_global.py', '在保留候選集合內做 exact selection',40,1730,
     [ref(ALG+'waler_global.py',1,23,'純候選選擇與材料政策'),ref(ALG+'waler_global.py',329,347,'全場求解入口')])
node('alg-waler', 'Waler Solver', 'algorithms/wales.py', 'Waler 候選搜尋、合法性與評分；含人工 evaluator',470,1730,
     [ref(ALG+'wales.py',1,16,'Domain 材料規則依賴'),ref(APP+'plan_editing.py',1106,1121,'人工與自動共用 evaluator')])
node('alg-support', 'Support Solver', 'algorithms/support.py', '支撐候選、配置與固定排列評估',900,1730,
     [ref(ALG+'support.py',1,23,'工程政策依賴'),ref(ALG+'support.py',29,46,'Solver 自有 SupportConfig')])

node('material-rules', '材料分類與比例政策', 'domain/material_rules.py', 'MaterialLengthRules / MaterialRatioTargets',40,2000,
     [ref(DOM+'material_rules.py',1,48,'跨 Solver 共用材料政策')])
node('domain-model', 'ProjectDomainModel', 'domain/project_domain.py', 'typed Waler／Strut／Brace；非可編輯 Project owner',470,2000,
     [ref(DOM+'project_domain.py',1,19,'工程語意與規則依賴'),ref(DOM+'project_domain.py',93,122,'不可變 aggregate 與工程驗證')])
node('support-rules', 'Support 工程規則', 'domain/support_*.py（選定政策）', '投影間距、Jack 設定與必要接頭；純工程規則',900,2000,
     [ref(DOM+'support_common_regions.py',1,18,'共同投影幾何'),ref(DOM+'support_projection_numeric.py',1,24,'可靠數值 predicate'),ref(DOM+'support_required_joints.py',25,39,'必要接頭 value object')])

connections=[]
edge_facts=[]
def edge(id, start, end, text, refs, flow=False):
    kind='data-flow' if flow else 'dependency'
    connections.append(dict(id=id, **{'from':start,'to':end},label=('F：' if flow else 'D：')+text,
                            variant='dashed' if flow else 'default'))
    edge_facts.append(dict(id=id, **{'from':start,'to':end},kind=kind,meaning=text,sources=refs))

edge('main-service','main','service','Project 操作',[ref('main.py',4008,4021,'保存請求'),ref('main.py',4042,4056,'載入與採用')])
edge('main-dialogs','main','dialogs','傳入 snapshot 並開啟',[ref('main.py',10971,10982,'Single Waler'),ref('main.py',11031,11041,'Global Waler'),ref('main.py',11218,11229,'Support')])
edge('dialog-outcomes','dialogs','main','guard 後成果 callback',[ref(PRE+'support_solver_dialog.py',514,533,'Support callback'),ref(PRE+'waler_solver_dialog.py',933,948,'Single Waler callback'),ref(PRE+'waler_global_solver_dialog.py',464,472,'Global callback')],True)
edge('main-material','main','material-edit','材料 definition 編輯',[ref('main.py',9321,9328,'建立 Editing service'),ref('main.py',9689,9710,'stage 與採用')])
edge('main-manual','main','manual','人工方案編輯',[ref('main.py',4838,4843,'Support service'),ref('main.py',5490,5495,'Waler service')])
edge('main-builders','main','builders','建立 Solver input',[ref('main.py',10950,10959,'Waler builder'),ref('main.py',11202,11207,'Support builder')])
edge('main-cad','main','cad','讀取／映射／ACK',[ref('main.py',8657,8666,'映射與 staging'),ref('main.py',8882,8885,'commit 後 ACK'),ref('main.py',8939,8944,'輪詢事件')])
edge('main-export','main','exports','terminal 匯出',[ref('main.py',4606,4615,'Excel adapter'),ref('main.py',4748,4764,'DXF adapter')])
edge('main-dxf','main','dxf','開啟或繼續 Review',[ref('main.py',8285,8302,'Review 入口與 lifecycle guard')])
edge('dxf-outcome','dxf','main','Review outcome',[ref('dxf_import/dialog.py',169,176,'Outcome contract'),ref('main.py',8385,8399,'Main 交 Service staging 再採用')],True)
edge('adopt-data','main','data','採用 staged input',[ref('main.py',464,472,'commit 正式參考'),ref('main.py',9426,9435,'材料修改 outcome')],True)
edge('adopt-result','main','results','guard 後採用成果',[ref('main.py',11257,11269,'Single Waler result adoption'),ref('main.py',4995,5006,'人工 Support staged adoption')],True)
edge('service-data','service','data','hydrate／建立 payload',[ref(APP+'project_service.py',420,427,'輸入 hydration'),ref(APP+'project_service.py',468,481,'驗證輸入與投影')])
edge('service-results','service','results','hydrate／投影成果',[ref(APP+'project_service.py',431,438,'成果 hydration'),ref(APP+'project_service.py',473,481,'保存使用副本')])
edge('service-persistence','service','persistence','保存／驗證載入',[ref(APP+'project_service.py',546,560,'保存與檢視 asset'),ref(APP+'project_service.py',597,615,'讀取 JSON、驗證及 inspect')])
edge('material-data','material-edit','data','複製與引用驗證',[ref(APP+'material_spec_editing.py',96,106,'deepcopy'),ref(APP+'material_spec_editing.py',230,242,'正式來源讀取')])
edge('material-results','material-edit','results','準備 staged effects',[ref(APP+'material_spec_editing.py',198,228,'staged result history outcome')])
edge('manual-data','manual','data','讀目前工程條件',[ref(APP+'plan_editing.py',165,180,'Support input context'),ref(APP+'plan_editing.py',850,857,'Waler input context')])
edge('manual-support','manual','alg-support','重評人工 Support',[ref(APP+'plan_editing.py',519,539,'僅評估修改草稿')])
edge('manual-waler','manual','alg-waler','重評人工 Waler',[ref(APP+'plan_editing.py',1115,1121,'既有 evaluator')])
edge('builders-data','builders','data','讀取 rows 與 Domain',[ref(APP+'solver_input_builder.py',325,348,'Support'),ref(APP+'solver_input_builder.py',674,707,'Waler')])
edge('data-domain','data','domain-model','經 ProjectRowMapper',[ref(APP+'project_data.py',497,503,'轉 Domain boundary')])
edge('builders-rules','builders','support-rules','幾何投影規則',[ref(APP+'solver_input_builder.py',22,33,'Domain imports'),ref(APP+'solver_input_builder.py',356,375,'幾何驗證與方向')])
edge('dialog-support','dialogs','opt-support','執行 Support',[ref(PRE+'support_solver_dialog.py',448,457,'execute')])
edge('dialog-waler','dialogs','opt-waler','執行單根 Waler',[ref(PRE+'waler_solver_dialog.py',687,701,'execute')])
edge('dialog-global','dialogs','opt-global','執行全場 Waler',[ref(PRE+'waler_global_solver_dialog.py',324,338,'execute')])
edge('uc-support','opt-support','alg-support','分區求解協調',[ref(APP+'optimize_support_zone.py',440,449,'呼叫 Support core')])
edge('uc-waler','opt-waler','alg-waler','候選搜尋',[ref(APP+'optimize_waler.py',210,225,'呼叫 wales.evolve')])
edge('uc-global-local','opt-global','opt-waler','逐根產生候選',[ref(APP+'optimize_waler_global.py',132,147,'注入 factory 的 execute'),ref('bootstrap.py',91,93,'factory 實際綁定')])
edge('uc-global-core','opt-global','alg-global','全場候選選擇',[ref(APP+'optimize_waler_global.py',216,227,'呼叫 Global core')])
edge('support-policy','alg-support','support-rules','工程 predicate',[ref(ALG+'support.py',4,5,'投影 predicate'),ref(ALG+'support.py',19,23,'Jack 與 required joints')])
edge('support-material','alg-support','material-rules','分類／比例',[ref(ALG+'support.py',12,16,'共用材料政策')])
edge('waler-material','alg-waler','material-rules','分類／比例',[ref(ALG+'wales.py',9,14,'共用材料政策')])
edge('global-material','alg-global','material-rules','分類／比例',[ref(ALG+'waler_global.py',17,22,'共用材料政策')])
edge('entity-support-rules','domain-model','support-rules','Jack／接頭設定',[ref(DOM+'project_domain.py',13,19,'Domain value objects')])

def wrap_tokens(text):
    return re.sub(r'[A-Za-z_][A-Za-z0-9_./*-]{21,}',
                  lambda m:'\u200b'.join(m[0][i:i+18] for i in range(0,len(m[0]),18)), text)

cards = [
 dict(dot='cyan',title='讀法：依賴與資料流分開',items=[
  '灰色實線 D＝程式依賴／呼叫：來源會使用目的元件；不是時間順序。紫色虛線 F＝payload／成果或 staged model 的移動，不能據此推斷 import 方向。',
  'Main 協調 UI、建立 input snapshot、開啟 Dialog；Dialog 執行 Optimize Use Case；Use Case 呼叫 Algorithms。Builder 不會主動啟動 Use Case。',
  '三個主要 Dialog 分別是 SupportSolverDialog、WalerSolverDialog、WalerGlobalSolverDialog；位於 presentation/dialogs/ 各自同名的 snake_case module。SingleSupportSolverDialog 存在，本圖為避免枝節未獨立展開。',
  '圖是目前程式碼的主要關係子集，不是完整 import graph。區域代表 module 責任，不是服務部署或程序隔離。固定 Viewer 控制列為英文；教學說明使用繁體中文。']),
 dict(dot='emerald',title='State Ownership：正式資料在哪裡',items=[
  'ProjectDataModel 擁有唯一正式工程輸入：Waler／Strut／Brace rows、庫存、材料定義、高程與設計設定。UI 表格只是投影。',
  'ProjectResultModel 以一份 ResultHistory 擁有方案、批次、每構件唯一選用及目前驗證；result_items 在 history 模式是隔離且唯讀的相容投影。',
  'Main 持有並一次替換正式 model 參考，另外管理 UI state、runtime caches 與 paused DXF session。它不是另一份工程輸入或成果資料庫。',
  'MaterialSpecEditing、人工 Editing 與 Optimize Use Cases 不持有第二份正式 Project。staged 副本只在通過 guard 並由 Main 採用後成為正式資料。Live DXF Review state 仍由收合元件內的 DXFReviewWorkflow 擁有。']),
 dict(dot='amber',title='Project 與編輯元件為何存在',items=[
  'ProjectService 封裝保存、載入、DXF apply／relink 與 hydration。它使用 ProjectDataModel／ProjectResultModel 組裝狀態，不負責 widgets 或刷新畫面。',
  'MaterialSpecEditing 負責材料 definition 改名、Usage／刪除資格、引用同步及 staged result effects；Main 注入 ProjectService.plan_input_change，再一次採用 outcome。',
  'SupportPlanEditing／WalerPlanEditing 位於 application/plan_editing.py，讀取目前工程條件，重用既有 Algorithms evaluator 評估人工草稿。manual_result_history.py 準備歷史修改，Main 最後採用；Editor 不自行提交正式成果。',
  'SupportInputBuilder／WalerInputBuilder 在 solver_input_builder.py：從正式輸入經 Domain 幾何及工程規則準備 Solver snapshot。它們也引用部分 Algorithms input types；本圖不展開 DTO 與純 helper。']),
 dict(dot='violet',title='自動求解：協調者與演算法不同',items=[
  'OptimizeSupportZone 協調一個分區的支撐求解、cache 及診斷；Support core 在 algorithms/support.py。本圖不展開搜尋階段。',
  'OptimizeWaler 協調單根候選；Waler core 實際檔名是 algorithms/wales.py。OptimizeWalerGlobal 先重用 OptimizeWaler，再呼叫 algorithms/waler_global.py。',
  'Global Waler Solver 在已保留候選集合內做 exact selection；它不回頭依賴 Application、Project 或 GUI，也不等於對所有可能布局做完整窮舉。',
  'Dialog 的 callback／採用都受 snapshot、completion 與 Main mutation guards 限制；SolverOperationRegistry 擁有 runtime 求解生命週期，未畫成第二份 Project state。少數 Solver Dialog 直接讀 Algorithms 顯示 constants／helpers，是既有例外，不代表 Main 直接呼叫 Solver core。']),
 dict(dot='slate',title='Domain 與外部 adapter 的界線',items=[
  'ProjectDomainModel 是不可變 typed aggregate：Waler／Strut／Brace 與工程識別／引用規則。ProjectDataModel 經 ProjectRowMapper 轉入它；它不是 Application 的正式可編輯 rows。',
  'material_rules.py 提供共用材料分類與比例。Support 工程規則收合 support_common_regions.py、support_projection_numeric.py、support_jack_configuration.py、support_required_joints.py 等；不是另一個 Solver。',
  'Project Persistence：ProjectSerializer 驗證格式，DxfAssetManager 保存 JSON／managed DXF、暫存與替換。現行 ProjectService.load_project 也直接讀取 JSON；圖中沒有假設所有 I/O 都已經移到 Infrastructure。',
  'CAD adapter 的 TempEventWatcher／CadEventMapper 讀取並映射事件，正式 mutation／ACK transaction 仍由 Main 協調。ExcelResultExporter 與 dxf_result_export.py 是 Main 直接呼叫的 terminal export adapters；匯出不自動重跑工程 evaluator。']),
 dict(dot='orange',title='證據與分析版本',items=[
  '依 2026-10-25 當前 working tree 分析。原目錄已有大量未提交變更，因此將本次引用檔案複製為 source-snapshot，建立獨立的本機 Git 證據快照；不提交或修改原 repository。',
  '每個節點的 SRC 指向實際 module 與行號；evidence.json 保存每條 D／F 箭頭的意義和精確程式碼依據。來源 revision 是本機快照，不是已推送至 GitHub 的原 HEAD。',
  'source-snapshot 的來源、原 HEAD、快照 revision 與檔案 SHA-256 見 snapshot-manifest.json。未啟動工程 GUI，也不以本次圖表驗證來宣稱 Solver 計算品質。'])
]
for card in cards:
    card['items']=[wrap_tokens(s) for s in card['items']]

selected={s['path'] for n in components for s in n['sources']}
selected.update(s['path'] for e in edge_facts for s in e['sources'])
selected.update(['AGENTS.md','README.md','docs/ARCHITECTURE.md','bootstrap.py',DOM+'support_jack_configuration.py'])
snapshot=OUT/'source-snapshot'
snapshot.mkdir(parents=True,exist_ok=False)
manifest=[]
for path in sorted(selected):
    src=ROOT/path
    target=snapshot/path
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,target)
    manifest.append(dict(path=path,sha256=hashlib.sha256(src.read_bytes()).hexdigest()))

def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd,encoding='utf-8').strip()
origin=git('remote','get-url','origin')
origin=re.sub(r'(https?://)[^/@]+@',r'\1',origin)
original_head=git('rev-parse','HEAD')
status=git('-c','core.quotePath=false','status','--short','--untracked-files=normal')
git('init',cwd=snapshot)
git('config','core.autocrlf','false',cwd=snapshot)
git('add','--all',cwd=snapshot)
git('-c','user.name=Archify Evidence','-c','user.email=archify-evidence@local.invalid','commit','-m','A2 current working-tree evidence snapshot',cwd=snapshot)
git('remote','add','origin',origin,cwd=snapshot)
revision=git('rev-parse','HEAD',cwd=snapshot)

candidate=dict(schema_version=1,diagram_type='architecture',meta=dict(
    title='A2 — bracing-optimizer Component Architecture',
    locale='en',output=(OUT/ 'a2-component-architecture.html').relative_to(ROOT).as_posix(),
    quality_profile='showcase',repository=dict(url=origin,revision=revision,link_mode='local-only')),
    components=components,connections=connections,
    boundaries=[dict(kind='region',label=label,wraps=ids,pad=30) for label,ids in [
        ('Presentation / Main',['main','dialogs']),
        ('Application',['service','data','material-edit','results','manual','builders','opt-waler','opt-global','opt-support']),
        ('Infrastructure',['persistence','cad','exports']),
        ('Algorithms',['alg-global','alg-waler','alg-support']),
        ('Domain',['material-rules','domain-model','support-rules'])]],cards=cards)

def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
write('candidate.json',candidate)
write('evidence.json',dict(components=facts,relationships=edge_facts))
write('snapshot-manifest.json',dict(captured_at=datetime.now().astimezone().isoformat(),original_head=original_head,
      origin=origin,snapshot_revision=revision,files=manifest,original_worktree_status=status.splitlines()))
print(json.dumps(dict(folder=str(OUT),components=len(components),relationships=len(connections),sources=len(manifest),revision=revision)))
