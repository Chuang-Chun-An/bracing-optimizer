import json
import shutil
import subprocess
from pathlib import Path

root = Path.cwd()
folder = Path(__file__).resolve().parent
snapshot = folder / 'source-snapshot'
paths = [
    'dxf_import/dialog.py', 'dxf_import/review_workflow.py',
    'dxf_import/member_elevations.py', 'tests/test_dxf_elevation_sources.py',
    'bracing_optimizer/domain/member_elevation.py',
    'openspec/specs/member-elevation-connections/spec.md',
    'openspec/specs/member-center-elevations/spec.md',
]
for name in paths:
    target = snapshot / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, target)

def git(*args):
    return subprocess.check_output(['git', '-C', str(snapshot), *args], text=True).strip()

git('init', '--quiet')
git('add', '--', *paths)
git('-c', 'user.name=Archify local evidence', '-c', 'user.email=archify@localhost',
    '-c', 'commit.gpgsign=false', 'commit', '--quiet', '-m', 'Freeze current source bytes for diagram evidence')
revision = git('rev-parse', 'HEAD')
origin = 'https://github.com/Chuang-Chun-An/bracing-optimizer.git'
git('remote', 'add', 'origin', origin)
provenance = {
    'description': 'Local evidence snapshot of current uncommitted feature files; no commit was made in the project repository.',
    'project_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
    'snapshot_revision': revision, 'paths': paths,
    'working_tree_status': subprocess.check_output(['git', 'status', '--short', '--', *paths], text=True),
}
(folder / 'source-provenance.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding='utf-8')

def ref(path, line, end):
    return {'path': path, 'line': line, 'end_line': end}

spec = 'openspec/specs/member-elevation-connections/spec.md'
dialog = 'dxf_import/dialog.py'
workflow = 'dxf_import/review_workflow.py'
elevations = 'dxf_import/member_elevations.py'
nodes = [
    {'id': 'raw', 'lane': 'before', 'col': 0, 'type': 'database', 'label': '① DXF 原始來源', 'sublabel': '例：A、B 平面重疊', 'sources': [ref(spec, 40, 53)]},
    {'id': 'merge', 'lane': 'before', 'col': 1, 'type': 'backend', 'label': '② 初次辨識整合', 'sublabel': '若同高程且符合整合規則', 'sources': [ref(spec, 40, 53)]},
    {'id': 'kept', 'lane': 'before', 'col': 2, 'type': 'database', 'label': '③ 來源仍可選取', 'sublabel': '畫面構件可能已整合成一支', 'sources': [ref(dialog, 970, 986), ref(spec, 44, 53)]},
    {'id': 'pick', 'lane': 'action', 'col': 2, 'type': 'frontend', 'label': '④ 選來源 B', 'sublabel': '高程視窗的下拉選單', 'sources': [ref(dialog, 975, 990)]},
    {'id': 'enter', 'lane': 'action', 'col': 1, 'type': 'frontend', 'label': '⑤ 輸入 −2.000 m', 'sublabel': '例：A 原本是 0.000 m', 'sources': [ref(dialog, 979, 1001)]},
    {'id': 'apply', 'lane': 'action', 'col': 0, 'type': 'frontend', 'label': '⑥ 套用此來源', 'sublabel': '有效且有變更才提交', 'sources': [ref(dialog, 991, 1013), ref(elevations, 331, 384)]},
    {'id': 'rebuild', 'lane': 'after', 'col': 0, 'type': 'backend', 'label': '⑦ 自動重新辨識', 'sublabel': '按新高程重新處理整合', 'sources': [ref(workflow, 495, 521)]},
    {'id': 'split', 'lane': 'after', 'col': 1, 'type': 'database', 'label': '⑧ 保留兩高程構件', 'sublabel': 'A＝0.000；B＝−2.000 m', 'sources': [ref(spec, 40, 53), ref(elevations, 346, 372)]},
    {'id': 'review', 'lane': 'after', 'col': 2, 'type': 'security', 'label': '⑨ 檢查重建結果', 'sublabel': '連接、問題與確認會重驗', 'sources': [ref(workflow, 505, 521), ref(spec, 16, 18)]},
]
for node in nodes:
    node.update(width=224, height=80)
order = [node['id'] for node in nodes]
candidate = {
    'schema_version': 2, 'diagram_type': 'workflow',
    'meta': {
        'title': '整合前來源的個別高程：從來源到重新辨識',
        'output': folder.relative_to(root).as_posix() + '/source-elevation.html',
        'quality_profile': 'showcase',
        'repository': {'url': origin, 'revision': revision, 'link_mode': 'local-only'},
        'legend': {'mode': 'hidden'},
    },
    'lanes': [
        {'id': 'before', 'label': '辨識前後 →'},
        {'id': 'action', 'label': '你的操作 ←'},
        {'id': 'after', 'label': '系統重建 →'},
    ],
    'mainPath': order,
    'nodes': nodes,
    'edges': [{'id': f'step-{i+1}', 'from': a, 'to': b} for i, (a,b) in enumerate(zip(order, order[1:]))],
    'cards': [
        {'dot': 'cyan', 'title': '先分清楚兩個名詞', 'items': [
            '來源：DXF 中可獨立辨識的原始內容；構件：整合後供檢查與匯入使用的結果。',
            '本圖 A、B 與高程是假設例子，並非判定你的 CF85A 就有重疊。']},
        {'dot': 'amber', 'title': '這個選單何時有用', 'items': [
            '已整合的來源實際位於不同高程，需要從整合結果中分開時使用。',
            '只選下拉項目會帶出目前值；空白或原本有效的同值提交不會分離。']},
        {'dot': 'rose', 'title': '操作後要留意', 'items': [
            '平面 XY 沒有搬動；不同高程的構件仍可能在俯視圖上重疊。',
            '同高程只是連接的必要條件；重新辨識後仍須檢查幾何與工程問題。',
            '上方組別的批次套用會覆蓋組內個別高程；通常先整組、再處理例外。']},
    ],
}
(folder / 'candidate.json').write_text(json.dumps(candidate, ensure_ascii=False, indent=2), encoding='utf-8')
print(folder)
print(revision)
