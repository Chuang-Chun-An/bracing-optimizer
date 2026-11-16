from pathlib import Path
import hashlib
import json
import os
import re

root = Path(__file__).resolve().parents[2]
change = root / 'openspec/changes/optimize-dxf-preview-pan'
archive = root / 'openspec/changes/archive/2026-11-14-optimize-dxf-preview-pan'
main = root / 'openspec/specs/dxf-review-preview-pan/spec.md'
assert change.is_dir() and not archive.exists() and not main.exists()
assert change.resolve().is_relative_to(root) and archive.resolve().is_relative_to(root)
delta = change / 'specs/dxf-review-preview-pan/spec.md'
content = delta.read_text(encoding='utf-8')
assert re.findall(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$', content, re.M) == ['ADDED']
purpose = content.split('## Purpose\n', 1)[1].split('\n## ADDED Requirements', 1)[0]
requirements = content.split('## ADDED Requirements\n', 1)[1]
assert len(re.findall(r'^### Requirement:', requirements, re.M)) == 6
assert len(re.findall(r'^#### Scenario:', requirements, re.M)) == 21
tasks = (change / 'tasks.md').read_text(encoding='utf-8')
markers = re.findall(r'^\s*[-*]\s+\[([^\]]*)\]', tasks, re.M)
assert len(markers) == 47 and all(m.strip().lower() == 'x' for m in markers)
verification = json.loads((root / 'tmp/dxf_preview_pan_closure_20261114/implementation-verification.json').read_text(encoding='utf-8-sig'))
assert not verification['critical'] and verification['manual_accepted']

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

# Resolve external links before moving the source directory one level deeper.
link_pattern = re.compile(r'(?P<opening>\]\()(?P<target><[^>]+>|[^)\n]+)(?P<closing>\))')
rewrites = []
for path in sorted(change.rglob('*.md')):
    original = path.read_text(encoding='utf-8')
    records = []
    def relocate(match):
        raw = match['target']
        angle = raw.startswith('<') and raw.endswith('>')
        target = raw[1:-1] if angle else raw
        if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target) or target.startswith(('#', '/', '\\')):
            return match.group(0)
        base, mark, anchor = target.partition('#')
        # Keep optional editor line references while resolving the file itself.
        line = re.search(r':\d+$', base)
        suffix = line.group(0) if line else ''
        file_part = base[:-len(suffix)] if suffix else base
        resolved = (path.parent / file_part).resolve()
        if resolved.is_relative_to(change.resolve()):
            return match.group(0)
        relocated_parent = archive / path.relative_to(change).parent
        adjusted = Path(os.path.relpath(resolved, relocated_parent)).as_posix() + suffix
        if mark:
            adjusted += mark + anchor
        adjusted_raw = '<' + adjusted + '>' if angle else adjusted
        if adjusted_raw != raw:
            records.append({'before': raw, 'after': adjusted_raw, 'target': str(resolved), 'exists_before': resolved.exists()})
        return '](' + adjusted_raw + ')'
    updated = link_pattern.sub(relocate, original)
    if records:
        rewrites.append({'file': path.relative_to(change).as_posix(), 'sha256_before': digest(path), 'content_after': updated, 'links': records})

snapshot = {
    'change': str(change), 'archive': str(archive), 'main': str(main),
    'existing_specs': {str(p.relative_to(root)): digest(p) for p in (root / 'openspec/specs').rglob('*') if p.is_file()},
    'change_files': {p.relative_to(change).as_posix(): digest(p) for p in change.rglob('*') if p.is_file()},
    'history_before': (root / 'docs/DEVELOPMENT_HISTORY.md').read_text(encoding='utf-8'),
    'production_tests': {str(p.relative_to(root)): digest(p) for folder in ('dxf_import', 'tests') for p in (root / folder).rglob('*.py')},
    'rewrites': rewrites,
}
Path(__file__).with_name('snapshot.json').write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
navigation = '''# DXF Review Preview Pan Specification

## 閱讀導航

- **P0 現在必讀**：「持續拖動須更新最新視野」「放開後完成單次收尾」「拖入新區域不得缺圖」；先理解 coverage 充足時重用、不足時可受控重畫，且不能漏圖。
- **P1 實作前閱讀**：其餘 Requirements，特別是圖面與命中一致性、場景變更、中斷及正式資料隔離；實作背景見[歸檔 design](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/design.md) D1～D5。
- **P2 需要時再讀**：[既有可見性規格](../dxf-review-layer-visibility/spec.md) 的角色／高程、聚焦例外及工具 overlay Requirements；[錯誤來源選取](../dxf-review-preview-error-selection/spec.md)「圖面可選取未解析錯誤來源」及「重疊歧義與既有操作優先序」；[清單定位](../dxf-review-member-selection/spec.md)「背景定位須維持既有操作及資料邊界」。效能及驗證證據見[歸檔 performance report](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/performance-report.md) 與[verification report](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/verification-report.md)。
- 可先跳過 Solver、辨識、Main 預覽及成果匯出規格；本 spec 不改其行為。

## Purpose
'''
main.parent.mkdir(parents=True, exist_ok=True)
main.write_text(navigation + purpose + '\n## Requirements\n' + requirements, encoding='utf-8', newline='\n')
synced = main.read_text(encoding='utf-8')
assert synced.split('## Purpose\n', 1)[1].split('\n## Requirements', 1)[0] == purpose
assert synced.split('## Requirements\n', 1)[1] == requirements
print(json.dumps({'main_created': str(main.relative_to(root)), 'requirements': 6, 'scenarios': 21, 'tasks_completed': len(markers), 'archive_link_files': len(rewrites), 'archive_links': sum(len(r['links']) for r in rewrites), 'missing_external_links_before': [link for r in rewrites for link in r['links'] if not link['exists_before']], 'snapshot': str(Path(__file__).with_name('snapshot.json'))}, ensure_ascii=False, indent=2))
