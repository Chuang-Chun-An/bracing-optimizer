"""Per-layout evidence from successful adoption, separate from engineering verdicts."""
from __future__ import annotations

from collections import Counter
import copy
import hashlib
import json
import re
from dataclasses import asdict, is_dataclass
from typing import Any, Iterable, Mapping, TYPE_CHECKING

from bracing_optimizer.domain.member_elevation import ELEVATION_CONNECTION_RULE_VERSION

if TYPE_CHECKING:
    from .project_data import ProjectDataModel

UNVERIFIED_ELEVATION_LABEL = '尚未依高程規則驗證'


def _members(item):
    if item.get('type') == 'support':
        result = item.get('result')
        plans = result.get('plans', ()) if isinstance(result, dict) else getattr(result, 'plans', ())
        return 'support', [plan.get('support_id') if isinstance(plan, dict) else plan.support_id for plan in plans]
    return 'waler', [(item.get('result') or {}).get('waler_id', '')]


def validate_item_evidence(raw: object, item: Mapping[str, Any],
                           input_data: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if (item.get('type') not in {'support','waler'} or not isinstance(raw, dict) or set(raw) != {'format_version','rule_version','members'}
            or type(raw['format_version']) is not int or raw['format_version'] != 1
            or type(raw['rule_version']) is not int or raw['rule_version'] != ELEVATION_CONNECTION_RULE_VERSION
            or not isinstance(raw['members'], list) or not raw['members']):
        raise ValueError('成果高程規則證據格式或版本錯誤。')
    role, retained = _members(item)
    counts, seen = Counter(retained), set()
    if input_data is not None:
        table, field = ('struts','StrutID') if role == 'support' else ('walers','WalerID')
        formal = Counter(str(row.get(field, '')).strip() for row in input_data.get(table, ()))
    for record in raw['members']:
        if (not isinstance(record, dict) or set(record) != {'role','member_id','input_signature'}
                or record['role'] != role or not isinstance(record['member_id'], str)
                or not record['member_id'] or counts[record['member_id']] != 1
                or record['member_id'] in seen or input_data is not None and formal[record['member_id']] != 1
                or not isinstance(record['input_signature'], str)
                or re.fullmatch('[0-9a-f]{64}', record['input_signature']) is None):
            raise ValueError('成果高程規則證據引用或工程輸入簽章錯誤。')
        seen.add(record['member_id'])
    return copy.deepcopy(raw)


def validate_result_evidence(input_data: Mapping[str, Any], result_payload: Mapping[str, Any] | None) -> None:
    for item in (result_payload or {}).get('best_solution', {}).get('result_items', ()):
        if 'elevation_rule_evidence' in item:
            validate_item_evidence(item['elevation_rule_evidence'], item, input_data)


def elevation_status(item: Mapping[str, Any], identifier: str | None = None) -> str:
    raw = item.get('elevation_rule_evidence')
    if 'elevation_rule_evidence' not in item:
        return UNVERIFIED_ELEVATION_LABEL
    state = validate_item_evidence(raw, item)
    _, retained = _members(item)
    expected = {identifier} if identifier is not None else set(retained)
    known = {record['member_id'] for record in state['members']}
    return '' if expected <= known else UNVERIFIED_ELEVATION_LABEL


def stamp_elevation_evidence(data: ProjectDataModel, item: dict[str, Any], identifiers: Iterable[str]) -> None:
    """Only successful, changed adoption boundaries call this function."""
    from .elevation_validation import require_valid_project
    from .engineering_facts import UnknownFacts, support_layout_facts, waler_layout_facts
    require_valid_project(data)
    role, retained = _members(item)
    updated = set(identifiers)
    if not updated:
        return
    if not updated <= set(retained):
        raise ValueError('高程規則證據必須對應此次實際採用的布局。')
    previous = item.get('elevation_rule_evidence')
    records = {} if 'elevation_rule_evidence' not in item else {record['member_id']: record for record in
        validate_item_evidence(previous, item)['members']}
    for identifier in updated:
        facts = (support_layout_facts if role == 'support' else waler_layout_facts)(data, identifier)
        if isinstance(facts, UnknownFacts):
            raise ValueError(facts.reason)
        def encode(value):
            if is_dataclass(value):
                return asdict(value)
            raise TypeError(f'不支援的工程事實型別：{type(value).__name__}')
        signature = hashlib.sha256(json.dumps(facts, sort_keys=True, ensure_ascii=False,
            allow_nan=False, default=encode).encode('utf-8')).hexdigest()
        records[identifier] = {'role':role, 'member_id':identifier, 'input_signature':signature}
    raw = {'format_version':1, 'rule_version':ELEVATION_CONNECTION_RULE_VERSION,
           'members':[records[key] for key in sorted(records) if key in retained]}
    item['elevation_rule_evidence'] = validate_item_evidence(raw, item, data.to_case_data())


def prune_elevation_evidence(item: dict[str, Any]) -> None:
    raw = item.get('elevation_rule_evidence')
    if raw is None:
        return
    _, retained = _members(item)
    raw['members'] = [record for record in raw['members'] if record['member_id'] in retained]
    if not raw['members']:
        item.pop('elevation_rule_evidence')
