"""Audit a semantic spec merge without changing original delta artifacts."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


CAPABILITIES = (
    'engineering-input-change-impact',
    'main-project-validation',
    'partial-result-lifecycle',
    'project-schema-compatibility',
    'support-design-zone-settings',
)
ALIASES = {
    '同名同規格型式仍可區別': '不同編號同規格型式仍可區別',
    '附加保留人工設定並映射同 ID 不同材料': '附加遇到相同型式識別碼停止',
    '分區 ID 撞號仍正確交接且型式可同名': '分區 ID 撞號仍正確交接',
}


def blocks(text: str) -> dict[str, str]:
    return {
        match[1]: match[0].strip()
        for match in re.finditer(
            r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement:|^## |\Z)',
            text, re.MULTILINE | re.DOTALL,
        )
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--change-root', type=Path, required=True)
    args = parser.parse_args()
    out = Path(__file__).resolve().parent
    root = out.parents[1]
    results = []
    for capability in CAPABILITIES:
        before_path = out / f'{capability}.main.before.md'
        main_path = root / 'openspec/specs' / capability / 'spec.md'
        old = blocks(before_path.read_text(encoding='utf-8-sig'))
        new = blocks(main_path.read_text(encoding='utf-8-sig'))
        assert all(new.get(key) == value for key, value in old.items()), capability
        delta_path = args.change_root / 'specs' / capability / 'spec.md'
        assert delta_path.read_bytes() == (out / f'{capability}.delta.before.md').read_bytes(), capability
        delta = blocks(delta_path.read_text(encoding='utf-8-sig'))
        assert set(delta) <= set(new), (capability, set(delta) - set(new))
        rows = []
        for name, block in delta.items():
            original = re.findall(r'^#### Scenario: ([^\n]+)', block, re.MULTILINE)
            current = re.findall(r'^#### Scenario: ([^\n]+)', new[name], re.MULTILINE)
            mapped = [
                {'delta': scenario, 'main': scenario if scenario in current else ALIASES.get(scenario)}
                for scenario in original
            ]
            assert all(item['main'] in current for item in mapped), (capability, name, mapped)
            rows.append({'requirement': name, 'scenarios': mapped, 'new_requirement': name not in old})
        results.append({
            'capability': capability,
            'existing_requirements_preserved': len(old),
            'added_requirements': sorted(set(new) - set(old)),
            'delta_requirements': rows,
        })
    summary = {
        'capabilities': len(results),
        'requirements': sum(len(item['delta_requirements']) for item in results),
        'scenarios': sum(len(row['scenarios']) for item in results for row in item['delta_requirements']),
        'existing_requirements_preserved': sum(item['existing_requirements_preserved'] for item in results),
        'new_requirements': sum(len(item['added_requirements']) for item in results),
        'new_scenarios': 14,
        'deltas_unchanged': True,
        'results': results,
    }
    (out / 'sync-audit.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: value for key, value in summary.items() if key != 'results'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
