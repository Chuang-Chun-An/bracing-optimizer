"""Result provenance and saved-evidence views, separate from engineering validity.

Auditing saved evidence never projects geometry or invokes a solver. Only the
explicit complete producer below can replace the reserved comparison keys.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from itertools import product

from bracing_optimizer.algorithms import support

SEMANTICS_KEY = 'support_comparison_semantics'
COMMON_SEMANTICS = 'common-regions-v1'
ASSESSMENT_KEY = 'support_common_assessment'
COMPARISON_KEYS = frozenset((SEMANTICS_KEY,ASSESSMENT_KEY,'adjacency_units','adjacency_pairs'))
_MISSING = object()
LEGACY_SOURCE_LABEL = '舊語意／來源未確認；共同規則未重算'
COMMON_SOURCE_LABEL = '共同區域比較（已保存判定）'
INCONSISTENT_SOURCE_LABEL = '共同區域語意；保存評估證據不足或矛盾'


class SupportComparisonSemantics(str,Enum):
    LEGACY_OR_UNKNOWN = 'legacy-or-unknown'
    COMMON_REGIONS_V1 = COMMON_SEMANTICS


class SavedCommonAssessmentStatus(str,Enum):
    UNASSESSED = 'unassessed'
    APPLICABLE = 'applicable-comparisons'
    NO_PAIRS = 'no-applicable-pairs'
    INCONSISTENT = 'saved-assessment-inconsistent'


class CurrentCommonAssessmentStatus(str,Enum):
    APPLICABLE = 'applicable-comparisons'
    NO_PAIRS = 'no-applicable-pairs'
    GEOMETRY_UNEVALUABLE = 'geometry-unevaluable'
    NUMERIC_UNRESOLVED = 'numeric-unresolved'


@dataclass(frozen=True)
class SavedAssessmentIssue:
    code: str
    detail: str = ''


@dataclass(frozen=True)
class CurrentCommonAssessment:
    status: CurrentCommonAssessmentStatus
    minimum_mm: float | None = None
    verdict: bool | None = None
    boundary_records: tuple[dict,...] = ()


@dataclass(frozen=True)
class SupportComparisonView:
    result_id: str
    semantics: SupportComparisonSemantics
    marker_present: bool
    saved_status: SavedCommonAssessmentStatus
    evidence_issues: tuple[SavedAssessmentIssue,...]
    historical_valid: bool | None
    historical_minimum: float | None
    current_assessment: CurrentCommonAssessment | None = None

    @property
    def label(self) -> str:
        if self.semantics is SupportComparisonSemantics.LEGACY_OR_UNKNOWN:
            return LEGACY_SOURCE_LABEL
        return INCONSISTENT_SOURCE_LABEL if self.saved_status is SavedCommonAssessmentStatus.INCONSISTENT else COMMON_SOURCE_LABEL


@dataclass(frozen=True)
class ExportSupportProvenance:
    result_id: str
    member_id: str
    semantics: SupportComparisonSemantics
    saved_status: SavedCommonAssessmentStatus
    label: str


def _get(value,name,default=None):
    return value.get(name,default) if isinstance(value,dict) else getattr(value,name,default)


def _finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def _pair_id(boundary,comparison):
    return ((boundary['first_unit_id'],comparison['first_member_id'],comparison['first_piece_index']),
            (boundary['second_unit_id'],comparison['second_member_id'],comparison['second_piece_index']))


def _audit_saved_evidence(result,evidence):
    if evidence is _MISSING:
        return (SavedAssessmentIssue('missing_evidence'),)
    if not isinstance(evidence,dict):
        return (SavedAssessmentIssue('malformed_evidence'),)
    if type(evidence.get('evidence_version')) is not int or evidence['evidence_version']!=1:
        return (SavedAssessmentIssue('unsupported_evidence_version'),)
    try:
        def require(condition,code='coverage_mismatch'):
            if not condition:
                raise ValueError(code)
        require(evidence.get('complete') is True,'malformed_evidence')
        units=evidence['unit_records'];boundaries=evidence['boundary_records']
        require(isinstance(units,list) and units and isinstance(boundaries,list),'malformed_evidence')
        plans=list(_get(result,'plans',()))
        plan_ids=[_get(plan,'support_id') for plan in plans]
        require(len(plan_ids)==len(set(plan_ids)))
        placements={(_get(plan,'support_id'),_get(item,'piece_index')):item for plan in plans
                    for item in _get(plan,'jack_placements',())}
        expected=set(placements)
        seen_members=[];unit_ids=[];facts_by_unit={};physical_ids=set()
        for unit in units:
            uid=unit['unit_id'];members=unit['member_ids'];facts=unit['jack_facts']
            require(isinstance(uid,str) and uid and uid not in unit_ids)
            require(isinstance(members,list) and members and all(isinstance(m,str) and m for m in members))
            require(len(members)==len(set(members)) and isinstance(facts,list))
            unit_ids.append(uid);seen_members.extend(members)
            facts_by_unit[uid]={}
            for fact in facts:
                member=fact['member_id'];index=fact['piece_index'];region=fact['common_region']
                require(member in members and type(index) is int and index>=0)
                require(type(region) is int and region>0)
                identity=(member,index)
                require(identity not in physical_ids)
                require(fact['unit_id']==uid and _finite(fact['local_center']) and _finite(fact['common_center']),'malformed_evidence')
                require(type(fact['local_region']) is int and fact['local_region']>0,'malformed_evidence')
                point=fact['world_point']
                require(isinstance(point,list) and len(point)==2 and all(_finite(v) for v in point),'malformed_evidence')
                require(type(fact['outside_physical_coverage']) is bool,'malformed_evidence')
                require(identity in placements and fact['local_center']==_get(placements[identity],'center')
                        and fact['local_region']==_get(placements[identity],'region_id'))
                physical_ids.add(identity);facts_by_unit[uid][identity]=region
        require(len(seen_members)==len(set(seen_members)) and set(seen_members)==set(plan_ids))
        require(physical_ids==expected)
        expected_edges=list(zip(unit_ids,unit_ids[1:])) if len(units)>1 else [(unit_ids[0],None)]
        require(len(boundaries)==len(expected_edges))
        seen_edges=set();pairs={}
        for boundary in boundaries:
            edge=(boundary['first_unit_id'],boundary['second_unit_id'])
            require(edge in expected_edges and edge not in seen_edges)
            seen_edges.add(edge)
            comparisons=boundary['comparisons']
            require(isinstance(comparisons,list),'malformed_evidence')
            if edge[1] is None:
                require(boundary['status']=='no_neighbor' and not comparisons)
                continue
            left,right=facts_by_unit[edge[0]],facts_by_unit[edge[1]]
            expected_pairs={((edge[0],*a),(edge[1],*b)) for a,b in product(left,right) if left[a]==right[b]}
            actual=set()
            for comparison in comparisons:
                identity=_pair_id(boundary,comparison)
                require(identity in expected_pairs and identity not in actual)
                actual.add(identity)
                require(comparison['region_id']==left[identity[0][1:]])
                distance=comparison['distance'];predicate=comparison['predicate']
                require(_finite(distance) and distance>=0,'malformed_evidence')
                require(isinstance(predicate,dict) and type(predicate.get('verdict')) is bool,'malformed_evidence')
                require(type(comparison['valid']) is bool and comparison['valid']==predicate['verdict'],'malformed_evidence')
                require(predicate['method'] in {'float-certified','refined','exact-identity'},'malformed_evidence')
                require(type(predicate['precision_digits']) is int and predicate['precision_digits']>=0,'malformed_evidence')
                for key in ('raw_value','error_bound_mm'):
                    require(predicate.get(key) is None or _finite(predicate[key]),'malformed_evidence')
                require(predicate.get('error_bound_mm') is None or predicate['error_bound_mm']>=0,'malformed_evidence')
                if predicate.get('refined_value') is not None:
                    require(isinstance(predicate['refined_value'],str) and Decimal(predicate['refined_value']).is_finite(),'malformed_evidence')
                pairs[identity]=distance
            require(actual==expected_pairs)
            require(boundary['status']==('applicable_comparisons' if actual else 'no_common_actual_region'))
        require(type(evidence['applicable_pair_count']) is int and evidence['applicable_pair_count']==len(pairs))
        saved_minimum=_get(result,'min_jack_distance');minimum=evidence['minimum_mm'];ids=evidence['minimum_pair_ids']
        require(isinstance(ids,list),'malformed_evidence')
        if not pairs:
            require(saved_minimum is None and minimum is None and not ids,'minimum_mismatch')
        else:
            require(_finite(minimum) and _finite(saved_minimum) and minimum==saved_minimum==min(pairs.values()),'minimum_mismatch')
            minimum_ids=[tuple(tuple(endpoint) for endpoint in pair) for pair in ids]
            require(bool(minimum_ids) and len(minimum_ids)==len(set(minimum_ids)),'minimum_mismatch')
            require(set(minimum_ids)=={pair for pair,value in pairs.items() if value==minimum},'minimum_mismatch')
        return ()
    except (KeyError,TypeError,ValueError,IndexError,OverflowError,InvalidOperation) as exc:
        code=str(exc) if str(exc) in {'coverage_mismatch','minimum_mismatch','malformed_evidence'} else 'malformed_evidence'
        return (SavedAssessmentIssue(code),)


def support_comparison_view(result_id: str,result,*,current_assessment=None) -> SupportComparisonView | None:
    if result is None:
        return None
    raw=_get(result,'search_diagnostics',{})
    raw=raw if isinstance(raw,dict) else {}
    common=type(raw.get(SEMANTICS_KEY)) is str and raw[SEMANTICS_KEY]==COMMON_SEMANTICS
    issues=_audit_saved_evidence(result,raw.get(ASSESSMENT_KEY,_MISSING)) if common else ()
    status=SavedCommonAssessmentStatus.UNASSESSED
    if common:
        status=SavedCommonAssessmentStatus.INCONSISTENT if issues else (
            SavedCommonAssessmentStatus.APPLICABLE if raw[ASSESSMENT_KEY]['applicable_pair_count'] else SavedCommonAssessmentStatus.NO_PAIRS)
    return SupportComparisonView(str(result_id),SupportComparisonSemantics.COMMON_REGIONS_V1 if common else SupportComparisonSemantics.LEGACY_OR_UNKNOWN,
        SEMANTICS_KEY in raw,status,issues,_get(result,'valid'),_get(result,'min_jack_distance'),current_assessment)


def export_support_provenance(result_id: str,member_id: str,result=None) -> ExportSupportProvenance:
    view=support_comparison_view(result_id,result)
    if view is None:
        return ExportSupportProvenance(str(result_id),str(member_id),SupportComparisonSemantics.LEGACY_OR_UNKNOWN,
            SavedCommonAssessmentStatus.UNASSESSED,LEGACY_SOURCE_LABEL)
    return ExportSupportProvenance(str(result_id),str(member_id),view.semantics,view.saved_status,view.label)


def complete_common_result(result,units) -> None:
    """Only invoke on a new staged full result, never on a loaded/no-op value."""
    if not units or not all(unit.common_projected for unit in units):
        raise ValueError('COMMON_COMPARISON_CONTRACT_MISSING')
    boundaries=support._unit_pair_snapshots(units)
    if len(units)==1:
        boundaries=[{'first_unit_id':units[0].unit_id,'second_unit_id':None,'status':'no_neighbor',
                     'comparisons':[],'distance':None,'valid':True}]
    pairs={_pair_id(boundary,comparison):comparison['distance'] for boundary in boundaries
           for comparison in boundary['comparisons']}
    minimum=min(pairs.values(),default=None)
    evidence={'evidence_version':1,'complete':True,'unit_records':[
        {'unit_id':unit.unit_id,'member_ids':list(unit.member_ids),
         'jack_facts':[fact.to_diagnostics() for fact in unit.comparison_facts]} for unit in units],
        'boundary_records':boundaries,'applicable_pair_count':len(pairs),'minimum_mm':minimum,
        'minimum_pair_ids':[[list(endpoint) for endpoint in pair] for pair,value in pairs.items() if value==minimum]}
    issues=_audit_saved_evidence(result,evidence)
    if issues:
        raise ValueError('Incomplete common assessment: '+','.join(issue.code for issue in issues))
    raw=copy.deepcopy(_get(result,'search_diagnostics',{}) or {})
    raw={key:value for key,value in raw.items() if key not in COMPARISON_KEYS}
    raw.update(adjacency_units=[support._unit_diagnostic_snapshot(unit) for unit in units],
               adjacency_pairs=copy.deepcopy(boundaries) if len(units)>1 else [])
    raw[ASSESSMENT_KEY]=copy.deepcopy(evidence)
    raw[SEMANTICS_KEY]=COMMON_SEMANTICS
    result.search_diagnostics=raw


def assess_common_units(units) -> CurrentCommonAssessment:
    from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved
    try:
        if not units or not all(unit.common_projected for unit in units):
            return CurrentCommonAssessment(CurrentCommonAssessmentStatus.GEOMETRY_UNEVALUABLE)
        records=support._unit_pair_snapshots(units)
        if len(units)==1:
            records=[{'first_unit_id':units[0].unit_id,'second_unit_id':None,'status':'no_neighbor','comparisons':[]}]
        comparisons=[pair for record in records for pair in record['comparisons']]
        return CurrentCommonAssessment(CurrentCommonAssessmentStatus.APPLICABLE if comparisons else CurrentCommonAssessmentStatus.NO_PAIRS,
            min((pair['distance'] for pair in comparisons),default=None),
            all(pair['valid'] for pair in comparisons) if comparisons else None,tuple(copy.deepcopy(records)))
    except ProjectionNumericUnresolved:
        return CurrentCommonAssessment(CurrentCommonAssessmentStatus.NUMERIC_UNRESOLVED)


def format_common_target_mappings(contract) -> tuple[str, ...]:
    """Format previously computed mappings; never project or compare again."""
    return tuple(
        f"{mapping.member_id}：局部區 {mapping.local_region} → 共同區 {mapping.common_region}"
        for mapping in getattr(contract, 'target_mappings', ())
    )
