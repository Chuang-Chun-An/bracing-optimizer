"""Build a learning-oriented architecture artifact without editing project code."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit, urlunsplit

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SNAPSHOT = OUT / 'source-snapshot'


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd).decode('utf-8').strip()


def src(path, line, end_line, label):
    return dict(path=path, line=line, end_line=end_line, label=label)


def node(id, kind, label, sublabel, tag, x, y, sources):
    return dict(id=id, type=kind, label=label, sublabel=sublabel, tag=tag,
                pos=[x, y], size=[250, 100], sources=sources)


MAIN='main.py'
APP='bracing_optimizer/application/'
INFRA='bracing_optimizer/infrastructure/'
DOM='bracing_optimizer/domain/'
ALG='bracing_optimizer/algorithms/'
DXF='dxf_import/'
nodes=[
    node('main-ui','frontend','桌面入口與畫面協調','main.py / SupportInputApp','互動、預覽、啟動與採用',430,100,[
        src(MAIN,11299,11312,'Tkinter 主入口'),src(MAIN,645,665,'注入服務與 adapters'),src(MAIN,751,757,'建立 Project models')]),
    node('project-service','backend','ProjectService','application/project_service.py','Project 生命週期與 DXF 採用',430,350,[
        src(APP+'project_service.py',242,261,'Project service'),src(APP+'project_service.py',283,315,'DXF apply boundary'),src(APP+'project_service.py',533,556,'保存協調')]),
    node('project-state','backend','Project 輸入與成果','ProjectDataModel / ProjectResultModel','正式輸入、結果歷史與材料投影',430,550,[
        src(APP+'project_data.py',290,310,'可變輸入 owner'),src(APP+'project_results.py',122,145,'結果 owner 與歷史投影'),src(APP+'project_data.py',497,503,'經 Mapper 轉 Domain')]),
    node('optimization','backend','最佳化 Use Cases','OptimizeSupportZone / InputBuilder','準備輸入、驗證與協調求解',430,750,[
        src(APP+'solver_input_builder.py',330,348,'輸入轉換與工程檢核'),src(APP+'optimize_support_zone.py',1,22,'GUI-independent use case'),src(MAIN,11202,11229,'Main 建立輸入並啟動 Dialog')]),
    node('algorithms','backend','Support / Waler Solver','support.py / wales.py / waler_global.py','候選、搜尋、評分與合法性',430,1000,[
        src(ALG+'support.py',1,23,'Support 與 Domain 政策'),src(APP+'optimize_waler.py',216,225,'Waler 搜尋呼叫'),src(APP+'optimize_waler_global.py',220,228,'Global Waler 呼叫')]),
    node('domain','backend','工程模型與共用政策','project_domain.py / material_rules.py','工程語意、幾何與材料規則',850,1000,[
        src(DOM+'project_domain.py',1,32,'Domain 模型邊界'),src(DOM+'material_rules.py',1,38,'共用材料政策'),src(ALG+'support.py',4,23,'共用工程政策的使用')]),
    node('adapters','backend','DxfAssetManager / Exporters','project_persistence / *_result_export','Project 檔案、CAD 與外部資料',40,350,[
        src(INFRA+'project_persistence.py',861,890,'實際 JSON／DXF 檔案寫入'),src(INFRA+'excel_result_export.py',500,519,'XLSX 檔案寫入'),src(INFRA+'cad_builder.py',1,25,'CAD event adapter')]),
    node('dxf-ui','frontend','DXFImportDialog','dialog.py / preview.py / controllers.py','Review 畫面、選取與使用者操作',850,100,[
        src(DXF+'dialog.py',293,307,'Dialog'),src(DXF+'dialog.py',495,510,'Importer 與 Workflow 的建立')]),
    node('dxf-workflow','backend','DXFReviewWorkflow','review_workflow.py','Review state 與人工操作協調',850,350,[
        src(DXF+'review_workflow.py',243,263,'Workflow session'),src(DXF+'review_workflow.py',786,800,'呼叫 Importer 與純操作')]),
    node('dxf-core','backend','DXFImporter / 純運算','importer / recognition / validation','讀圖、辨識、關聯與工程檢核',850,550,[
        src(DXF+'importer.py',32,60,'幾何與模型依賴'),src(DXF+'importer.py',73,100,'辨識及驗證依賴'),src(DXF+'recognition.py',29,60,'純運算使用 models／geometry')]),
    node('dxf-models','backend','DXF models / geometry','models.py / geometry.py','匯入模型、WCS 幾何與數學操作',850,750,[
        src(DXF+'models.py',1,15,'DXF 模型與共用政策'),src(DXF+'geometry.py',1,24,'低階幾何操作')]),
]

edges=[]
evidence=[]


def edge(id, f, t, label, refs, meaning, variant='default'):
    edges.append(dict(id=id, **{'from':f,'to':t}, label=label, variant=variant))
    evidence.append(dict(id=id, source=f, target=t, meaning=meaning, sources=refs))


edge('ui-project-service','main-ui','project-service','專案操作',[
    src(MAIN,4008,4021,'Main 保存 Project'),src(MAIN,8385,8399,'Main 採用 reviewed DXF')],
    'Main 呼叫 Application ProjectService，取得 staged outcome 後採用正式狀態。')
edge('ui-project-state','main-ui','project-state','採用／顯示',[
    src(MAIN,751,757,'Main 持有 models'),src(MAIN,8396,8405,'採用 staged data／results')],
    'Main 持有並採用 Application 的輸入與成果模型；它們不是 UI widget state。')
edge('ui-use-cases','main-ui','optimization','啟動求解',[
    src(MAIN,11202,11229,'Main 建 input 與 Dialog'),src('bracing_optimizer/presentation/dialogs/support_solver_dialog.py',443,455,'Dialog worker execute')],
    'Presentation 建立 Solver input，再由 Solver Dialog worker 執行 Optimize use case。')
edge('service-models','project-service','project-state','組裝狀態',[
    src(APP+'project_service.py',19,20,'Application models imports'),src(APP+'project_service.py',337,353,'建立 staged model')],
    'ProjectService 為 Project／DXF 流程組裝 Application model；Main 決定實際採用。')
edge('builder-project','optimization','project-state','讀取輸入',[
    src(APP+'solver_input_builder.py',330,348,'Builder 讀 ProjectDataModel')],
    'InputBuilder 讀取 ProjectDataModel 並準備 typed input；Builder 不主動啟動搜尋。')
edge('application-domain','project-state','domain','轉工程模型',[
    src(APP+'project_data.py',497,503,'ProjectRowMapper 邊界'),src(APP+'solver_input_builder.py',14,31,'Builder 使用 Domain')],
    'Application 透過 ProjectRowMapper 將可編輯資料列轉為 Domain，Builder 也直接使用 Domain 檢核。')
edge('application-algorithms','optimization','algorithms','呼叫演算法',[
    src(APP+'optimize_support_zone.py',436,449,'Support 搜尋呼叫'),src(APP+'optimize_waler.py',216,225,'Waler 搜尋呼叫'),src(APP+'optimize_waler_global.py',220,228,'全域選擇呼叫')],
    'Optimize use cases 協調 Algorithms；此圖不展開各 Solver 或搜尋階段。','emphasis')
edge('algorithms-domain','algorithms','domain','使用工程政策',[
    src(ALG+'support.py',4,23,'Support Domain imports'),src(ALG+'wales.py',9,16,'Waler Domain imports')],
    'Algorithms 使用 Domain 的材料、Jack、幾何投影等共用工程政策。')
edge('service-infrastructure','project-service','adapters','保存／載入',[
    src(APP+'project_service.py',26,37,'直接依賴 persistence'),src(APP+'project_service.py',533,556,'委派 DxfAssetManager')],
    'ProjectService 直接使用現有 persistence implementation；不是假設存在尚未實作的 Repository interface。')
edge('main-infrastructure','main-ui','adapters','匯出／CAD',[
    src(MAIN,645,665,'CAD／Excel adapters 注入'),src(MAIN,4606,4614,'Excel export 呼叫'),src(MAIN,4748,4762,'DXF export 呼叫')],
    'Main 直接呼叫 terminal export adapters，並持有 CAD event adapters；並非所有 I/O 都由 ProjectService 發起。')
edge('main-dxf','main-ui','dxf-ui','開啟 Review',[
    src(MAIN,8285,8302,'Main 呼叫 DXFImportDialog.show'),src(MAIN,8385,8399,'Review outcome 交 Application 採用')],
    'Main 開啟 DXF Dialog 並取得 outcome；完成後將 reviewed result 交 ProjectService staging，再採用 Project。','emphasis')
edge('dxf-ui-workflow','dxf-ui','dxf-workflow','操作／投影',[
    src(DXF+'dialog.py',499,510,'建立 DXFReviewWorkflow')],
    'DXFImportDialog 建立並使用 Review Workflow；UI 管選取與顯示，Workflow 管正式 Review state。')
edge('dxf-workflow-core','dxf-workflow','dxf-core','協調辨識／修正',[
    src(DXF+'review_workflow.py',786,800,'convert 與 replay')],
    'Workflow 呼叫 DXFImporter 與 pure review operations；不展開內部 recognition stages。')
edge('dxf-core-models','dxf-core','dxf-models','使用模型／幾何',[
    src(DXF+'importer.py',32,60,'Importer imports'),src(DXF+'recognition.py',29,60,'Recognition imports')],
    'Importer、辨識與驗證使用 DXF models 及 geometry，組成子系統的基礎層。')
edge('dxf-shared-domain','dxf-models','domain','共用工程政策',[
    src(DXF+'models.py',10,12,'共用 Domain policies')],
    'DXF models 重用 Domain 的 auxiliary geometry 與 duplicate policies；DXF 與主應用不是完全隔離的兩套工程規則。','dashed')

origin=git('remote','get-url','origin')
u=urlsplit(origin)
if u.scheme in ('http','https'):
    origin=urlunsplit((u.scheme,u.netloc.rsplit('@',1)[-1],u.path,u.query,u.fragment))
original_head=git('rev-parse','HEAD')
paths=sorted({s['path'] for n in nodes for s in n['sources']} | {s['path'] for e in evidence for s in e['sources']}
             | {'bootstrap.py','AGENTS.md','README.md','docs/ARCHITECTURE.md'})
files=[]
for path in paths:
    source=ROOT/path
    target=SNAPSHOT/path
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,target)
    files.append(dict(path=path,sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
git('init','--quiet',cwd=SNAPSHOT)
git('config','core.autocrlf','false',cwd=SNAPSHOT)
git('add','--',*paths,cwd=SNAPSHOT)
git('-c','user.name=Archify Evidence','-c','user.email=archify-evidence@localhost','-c','commit.gpgsign=false','commit','--quiet','-m','Freeze architecture evidence from current working tree',cwd=SNAPSHOT)
git('remote','add','origin',origin,cwd=SNAPSHOT)
revision=git('rev-parse','HEAD',cwd=SNAPSHOT)

candidate=dict(schema_version=1,diagram_type='architecture',
    meta=dict(title='bracing-optimizer｜系統整體 Architecture',locale='en',quality_profile='showcase',
        output=OUT.relative_to(ROOT).as_posix()+'/bracing-optimizer-architecture.html',
        repository=dict(url=origin,revision=revision,link_mode='local-only')),
    components=nodes,connections=edges,
    boundaries=[
        dict(kind='region',label='Presentation / Main',wraps=['main-ui'],pad=28),
        dict(kind='region',label='Application',wraps=['project-service','project-state','optimization'],pad=28),
        dict(kind='region',label='Infrastructure',wraps=['adapters'],pad=28),
        dict(kind='region',label='Algorithms',wraps=['algorithms'],pad=28),
        dict(kind='region',label='Domain',wraps=['domain'],pad=28),
        dict(kind='region',label='DXF Import & Review subsystem',wraps=['dxf-ui','dxf-workflow','dxf-core','dxf-models'],pad=28)],
    cards=[
        dict(dot='cyan',title='如何閱讀這張圖',items=[
            '先看六個區域，再看方塊中的實際 module／class。箭頭表示主要程式依賴或呼叫，不表示時間順序，也不是完整 call graph。',
            'Main 啟動與採用；Application 協調工作；Domain 提供工程語意；Algorithms 計算方案；Infrastructure 整合檔案與外部資料。',
            'DXF 是包含自己 UI、Workflow、純運算與模型的垂直子系統。虛線特別標示 DXF 基礎模型重用主 Domain 政策。',
            '主圖不展開 Support 階段、Waler 搜尋、DXF 辨識 stages 或每個 function。固定 Viewer 工具列為英文，說明以繁體中文為主。']),
        dict(dot='emerald',title='Application 的三個重點',items=[
            'ProjectService：Project 保存、載入、來源 relink 與 DXF apply 的 use-case 協調。',
            'ProjectDataModel 管正式輸入；ProjectResultModel 管結果歷史、選用及材料投影。這兩種模型都位於 Application，不是 UI widget 或 Domain entity。',
            'InputBuilder 準備輸入；OptimizeSupportZone 等 use cases 協調計算。Solver Dialog 負責 worker 與 UI callback，Algorithms 不直接管理 Tkinter。',
            '人工編輯、全案檢查、成果採用等 Application 模組存在，但為了入門概覽未各自畫成節點。']),
        dict(dot='amber',title='現況中的重要跨層關係',items=[
            'ProjectService 直接依賴 DxfAssetManager 等 persistence implementation；Main 直接呼叫 Excel／DXF terminal exporters。圖中保留這些已接受的實作關係。',
            'Infrastructure 的部分 adapter 也使用 Application DTO／mapper；少數 Solver 專用 Dialog／formatter 讀取 Algorithms 顯示 helpers。這些次要依賴未全部展開。',
            'Main 先取得 DXF Review outcome，再交 ProjectService staging，最後採用正式 Project；DXFReviewWorkflow 本身不持有 ProjectDataModel。',
            'bootstrap.py 建立並注入協作者，屬啟動組裝；沒有畫成第七個區域。依據：bootstrap.py:50–110；ARCHITECTURE.md 的 Accepted Dependency Exceptions。']),
        dict(dot='violet',title='節點與箭頭的程式碼依據',items=[
            '每個節點的 SRC 提供確切檔案與行號。evidence.json 保存所有箭頭的來源、目的、意義及精確行號，避免把單純資料流誤畫成主動呼叫。',
            'Main → Application／Infrastructure／DXF：main.py:645–665、751–757、4606–4614、4748–4762、8285–8302、11202–11229。',
            'Application → Domain／Algorithms：project_data.py:497–503；solver_input_builder.py:14–31；optimize_support_zone.py:436–449。',
            'DXF 內部分層：dialog.py:499–510；review_workflow.py:786–800；recognition.py:29–60。']),
        dict(dot='slate',title='分析版本與範圍',items=[
            '依 2026-10-25 的目前 working tree 分析；原 repository HEAD：'+original_head[:12]+'。原目錄已有大量未提交變更。',
            'source-snapshot 只複製本次證據檔，不修改原程式碼；圖內 revision 是該獨立快照 commit，不是 GitHub 已發布 commit。完整版本與 SHA-256 見 snapshot-manifest.json。',
            '來源快照：'+revision[:12]+'。本次核對文件、實際 imports、主要入口與呼叫點；沒有啟動工程 GUI 或驗證個別 DXF／Solver 計算品質。'])])

# Permit long code references to wrap in explanatory cards without changing SRC paths.
for card in candidate['cards']:
    card['items']=[re.sub(r'[A-Za-z0-9_./:–-]{25,}',lambda m:'\u200b'.join(m[0][i:i+18] for i in range(0,len(m[0]),18)),t) for t in card['items']]
manifest=dict(captured_at=datetime.now().astimezone().isoformat(),original_head=original_head,origin=origin,
    snapshot_revision=revision,files=files,
    working_tree_status=git('-c','core.quotepath=false','status','--short','--untracked-files=no').splitlines())
for name,data in [('candidate.json',candidate),('evidence.json',dict(components=nodes,relationships=evidence)),('snapshot-manifest.json',manifest)]:
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(folder=str(OUT),regions=6,components=len(nodes),relationships=len(edges),snapshot=revision),ensure_ascii=False))
