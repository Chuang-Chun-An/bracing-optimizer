"""Rebase links after the reviewed archive move and record its spec-sync closure."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
OLD = ROOT / 'openspec/changes/improve-support-design-zone-editing'
ARCHIVE = ROOT / 'openspec/changes/archive/2026-10-24-improve-support-design-zone-editing'
assert ARCHIVE.is_dir() and not OLD.exists()
assert (ARCHIVE / '.openspec.yaml').read_bytes() == (OUT / 'change_before_archive/.openspec.yaml').read_bytes()
count = 0
for path in ARCHIVE.rglob('*.md'):
    old_path = OLD / path.relative_to(ARCHIVE)
    def rebase(match):
        global count
        link = match.group(1)
        if link.startswith('#') or re.match(r'^[A-Za-z][\w+.-]*:', link):
            return match.group(0)
        target, separator, fragment = link.partition('#')
        resolved = (old_path.parent / target).resolve()
        if resolved.is_relative_to(OLD):
            return match.group(0)
        rewritten = os.path.relpath(resolved, path.parent).replace(os.sep, '/')
        rewritten += separator + fragment
        count += 1
        return '](' + rewritten + ')'
    text = path.read_text(encoding='utf-8')
    rewritten = re.sub(r'\]\(([^)]+)\)', rebase, text)
    if rewritten != text:
        path.write_text(rewritten, encoding='utf-8')

main = ROOT / 'openspec/specs/support-design-zone-settings/spec.md'
text = main.read_text(encoding='utf-8')
old_link = '../../changes/improve-support-design-zone-editing/verification.md'
new_link = '../../changes/archive/2026-10-24-improve-support-design-zone-editing/verification.md'
assert text.count(old_link) == 1
main.write_text(text.replace(old_link, new_link), encoding='utf-8')

report = ARCHIVE / 'verification.md'
text = report.read_text(encoding='utf-8')
text = text.replace('封存仍有一項主規格同步依賴。', '原主規格同步依賴已於下列封存收尾解除，change 已移至封存目錄。')
closure = '''## 封存收尾（2026-10-24）

- 已補齊原分區 change 在 `support-design-zone-settings` 缺少的八條需求，保留原主規格三條較新的成果歷史規則；入口／材料來源兩條中已被取代的舊成果政策亦依目前保留＋pending 契約合併。
- 本 change 的兩條 ADDED 與三條 MODIFIED 已同步；最終主規格共 13 條需求，五條 delta 與主規格逐條一致，沒有重複標題或 delta operation header。
- 封存前 `openspec validate --specs --strict --json`：59 passed、0 failed；本 change strict：valid、issues 為空，原 MODIFIED 基準缺失 INFO 已解除。
- 僅封存 `improve-support-design-zone-editing`。原 `add-support-design-zones-and-forms` 仍為 active，其餘 capability 不在這次同步範圍。封存文件對外連結已依目錄深度修正，`.openspec.yaml` 原樣保留。
- 本次封存處理規格、文件連結與開發歷程，未重跑程式測試；先前實作測試及原始失敗／補測紀錄保留如下。同步證據位於 repository 的 `tmp/improve_support_design_zone_editing/archive_20261024/`。

'''
assert '## 已實作行為' in text and '## 封存收尾' not in text
text = text.replace('## 已實作行為', closure + '## 已實作行為', 1)
text = text.replace('**WARNING：1**，封存前的主規格同步依賴，詳見本節同步說明。', '**WARNING：0**，原主規格同步依賴已解除，詳見「封存收尾」。')
start = text.index('- `openspec validate improve-support-design-zone-editing --strict` 通過，CLI 回報一項 INFO：')
end = text.index('\n', start)
text = text[:start] + '- Apply／verify 時曾有 MODIFIED 基準缺失的 INFO；本次封存依已核准的同步順序補齊原分區條款、保留較新成果歷史政策後套入本 delta，strict 重驗已無 issues。' + text[end:]
text = text.replace('- 本次只 apply／verify，未 sync／archive，未替其他 change 勾選或改寫 artifacts。',
                    '- 實作階段僅 apply／verify；本次依使用者 archive 指示完成本 capability 同步並封存此 change。沒有替其他 change 勾選、改寫 artifacts 或一併封存。')
report.write_text(text, encoding='utf-8')

broken = []
for path in [*ARCHIVE.rglob('*.md'), main]:
    for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        if link.startswith('#') or re.match(r'^[A-Za-z][\w+.-]*:', link):
            continue
        if not (path.parent / link.partition('#')[0]).exists():
            broken.append((str(path.relative_to(ROOT)), link))
assert not broken, broken
print('Archive complete; rebased', count, 'external artifact links; main-spec link and verification closure updated.')
print('All archived artifact and main-spec links valid; metadata preserved.')
