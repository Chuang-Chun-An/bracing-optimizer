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
from bracing_optimizer.domain.support_projection_numeric import ProjectedPredicateResult

SEMANTICS_KEY = 'support_comparison_semantics'
COMMON_SEMANTICS = 'common-regions-v1'
PROJECTED_SEMANTICS = 'projected-spacing-v1'
ASSESSMENT_KEY = 'support_common_assessment'
COMPARISON_KEYS = frozenset((SEMANTICS_KEY,ASSESSMENT_KEY,'adjacency_units','adjacency_pairs'))
_MISSING = object()
LEGACY_SOURCE_LABEL = '舊語意／來源未確認；共同規則未重算'
COMMON_SOURCE_LABEL = '共同區域比較（已保存判定）'
INCONSISTENT_SOURCE_LABEL = '共同區域語意；保存評估證據不足或矛盾'
PROJECTED_SOURCE_LABEL = '投影間距比較（不分區域；已保存判定）'
PROJECTED_INCONSISTENT_SOURCE_LABEL = '投影間距語意；保存評估證據不足或矛盾'


class SupportComparisonSemantics(str,Enum):
    LEGACY_OR_UNKNOWN = 'legacy-or-unknown'
    COMMON_REGIONS_V1 = COMMON_SEMANTICS
    PROJECTED_SPACING_V1 = PROJECTED_SEMANTICS


class SavedCommonAssessmentStatus(str,Enum):
    UNASSESSED = 'unassessed'
    APPLICABLE = 'applicable-comparisons'
    NO_PAIRS = 'no-applicable-pairs'
    INCONSISTENT = 'saved-assessment-inconsistent'
    INVALIDATED = 'assessment-invalidated'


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
    boundary_statuses: tuple[str,...] = ()
    saved_spacing_verdict: bool | None = None
    engineering_applicable: bool = True

    @property
    def label(self) -> str:
        if not self.engineering_applicable:
            return '原整體工程檢核不再適用；比較資料為修改前歷史評估'
        if self.semantics is SupportComparisonSemantics.LEGACY_OR_UNKNOWN:
            return LEGACY_SOURCE_LABEL
        if self.semantics is SupportComparisonSemantics.PROJECTED_SPACING_V1:
            return PROJECTED_INCONSISTENT_SOURCE_LABEL if self.saved_status is SavedCommonAssessmentStatus.INCONSISTENT else PROJECTED_SOURCE_LABEL
        return INCONSISTENT_SOURCE_LABEL if self.saved_status is SavedCommonAssessmentStatus.INCONSISTENT else COMMON_SOURCE_LABEL

    @property
    def spacing_status(self) -> str:
        """Describe the saved assessment without claiming a current recomputation."""
        if not self.engineering_applicable:
            return 'assessment_invalidated'
        if self.saved_status is SavedCommonAssessmentStatus.UNASSESSED:
            return 'unassessed'
        if self.saved_status is SavedCommonAssessmentStatus.INCONSISTENT:
            return 'saved_assessment_inconsistent'
        if self.semantics is SupportComparisonSemantics.COMMON_REGIONS_V1:
            return 'historical_common_regions'
        if self.saved_status is SavedCommonAssessmentStatus.APPLICABLE:
            return 'applicable_comparisons'
        return 'no_neighbor' if self.boundary_statuses == ('no_neighbor',) else 'no_actual_jack_pairs'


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


def _audit_saved_evidence(result,evidence,*,semantics=SupportComparisonSemantics.COMMON_REGIONS_V1):
    projected = semantics is SupportComparisonSemantics.PROJECTED_SPACING_V1
    version = 2 if projected else 1
    if evidence is _MISSING:
        return (SavedAssessmentIssue('missing_evidence'),)
    if not isinstance(evidence,dict):
        return (SavedAssessmentIssue('malformed_evidence'),)
    if type(evidence.get('evidence_version')) is not int or evidence['evidence_version']!=version:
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
        if projected:
            actual_jacks={(_get(plan,'support_id'),index) for plan in plans
                          for index,piece in enumerate(_get(plan,'pieces',())) if piece[0]=='jack'}
            require(expected==actual_jacks)
            require(len(expected)==sum(len(_get(plan,'jack_placements',())) for plan in plans))
        seen_members=[];unit_ids=[];facts_by_unit={};physical_ids=set()
        for unit in units:
            uid=unit['unit_id'];members=unit['member_ids'];facts=unit['jack_facts']
            require(isinstance(uid,str) and uid and uid not in unit_ids)
            require(isinstance(members,list) and members and all(isinstance(m,str) and m for m in members))
            require(len(members)==len(set(members)) and isinstance(facts,list))
            unit_ids.append(uid);seen_members.extend(members)
            facts_by_unit[uid]={}
            for fact in facts:
                member=fact['member_id'];index=fact['piece_index']
                region=fact['common_region'] if not projected else None
                require(member in members and type(index) is int and index>=0)
                if not projected:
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
                physical_ids.add(identity);facts_by_unit[uid][identity]=fact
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
                if projected:
                    require(boundary['distance'] is None and boundary['valid'] is True)
                continue
            left,right=facts_by_unit[edge[0]],facts_by_unit[edge[1]]
            expected_pairs={((edge[0],*a),(edge[1],*b)) for a,b in product(left,right)
                            if projected or left[a]['common_region']==right[b]['common_region']}
            actual=set()
            for comparison in comparisons:
                identity=_pair_id(boundary,comparison)
                require(identity in expected_pairs and identity not in actual)
                actual.add(identity)
                if not projected:
                    require(comparison['region_id']==left[identity[0][1:]]['common_region'])
                else:
                    first,second=left[identity[0][1:]],right[identity[1][1:]]
                    for prefix,fact in (('first',first),('second',second)):
                        require(type(comparison[prefix+'_piece_index']) is int,'malformed_evidence')
                        require(type(comparison[prefix+'_local_region']) is int,'malformed_evidence')
                        require(_finite(comparison[prefix+'_local_center']),'malformed_evidence')
                        require(_finite(comparison[prefix+'_center'])
                                and comparison[prefix+'_center']==fact['common_center'])
                        require(comparison[prefix+'_local_center']==fact['local_center']
                                and comparison[prefix+'_local_region']==fact['local_region'])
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
            empty_status='no_actual_jack_pairs' if projected else 'no_common_actual_region'
            require(boundary['status']==('applicable_comparisons' if actual else empty_status))
            if projected:
                require(not boundary.get('skipped_pairs'))
                distances=[row['distance'] for row in comparisons]
                require(boundary['distance'] is None or _finite(boundary['distance']),'malformed_evidence')
                require(boundary['distance']==min(distances,default=None),'minimum_mismatch')
                require(type(boundary['valid']) is bool
                        and boundary['valid']==all(row['valid'] for row in comparisons))
        require(type(evidence['applicable_pair_count']) is int and evidence['applicable_pair_count']==len(pairs))
        saved_minimum=_get(result,'min_jack_distance');minimum=evidence['minimum_mm'];ids=evidence['minimum_pair_ids']
        require(isinstance(ids,list),'malformed_evidence')
        if not pairs:
            require(saved_minimum is None and minimum is None and not ids,'minimum_mismatch')
        else:
            require(_finite(minimum) and _finite(saved_minimum) and minimum==saved_minimum==min(pairs.values()),'minimum_mismatch')
            if projected:
                require(all(isinstance(pair,list) and len(pair)==2 and all(
                    isinstance(endpoint,list) and len(endpoint)==3
                    and isinstance(endpoint[0],str) and isinstance(endpoint[1],str)
                    and type(endpoint[2]) is int for endpoint in pair) for pair in ids),'malformed_evidence')
            minimum_ids=[tuple(tuple(endpoint) for endpoint in pair) for pair in ids]
            require(bool(minimum_ids) and len(minimum_ids)==len(set(minimum_ids)),'minimum_mismatch')
            require(set(minimum_ids)=={pair for pair,value in pairs.items() if value==minimum},'minimum_mismatch')
        return ()
    except (KeyError,TypeError,ValueError,IndexError,OverflowError,InvalidOperation) as exc:
        code=str(exc) if str(exc) in {'coverage_mismatch','minimum_mismatch','malformed_evidence'} else 'malformed_evidence'
        return (SavedAssessmentIssue(code),)


def support_comparison_view(result_id: str,result,*,current_assessment=None,lifecycle=None) -> SupportComparisonView | None:
    if result is None:
        return None
    raw=_get(result,'search_diagnostics',{})
    raw=raw if isinstance(raw,dict) else {}
    marker=raw.get(SEMANTICS_KEY)
    semantics=SupportComparisonSemantics.LEGACY_OR_UNKNOWN
    if type(marker) is str and marker in (COMMON_SEMANTICS,PROJECTED_SEMANTICS):
        semantics=SupportComparisonSemantics(marker)
    recognized=semantics is not SupportComparisonSemantics.LEGACY_OR_UNKNOWN
    applicable = not lifecycle or lifecycle.get('engineering_assessment') != 'invalidated'
    issues=_audit_saved_evidence(result,raw.get(ASSESSMENT_KEY,_MISSING),semantics=semantics) if recognized and applicable else ()
    status=SavedCommonAssessmentStatus.UNASSESSED
    if recognized and applicable:
        status=SavedCommonAssessmentStatus.INCONSISTENT if issues else (
            SavedCommonAssessmentStatus.APPLICABLE if raw[ASSESSMENT_KEY]['applicable_pair_count'] else SavedCommonAssessmentStatus.NO_PAIRS)
    if not applicable:
        status=SavedCommonAssessmentStatus.INVALIDATED
    boundaries=raw[ASSESSMENT_KEY]['boundary_records'] if recognized and not issues and applicable else []
    verdict=(all(row['valid'] for boundary in boundaries for row in boundary['comparisons'])
             if status is SavedCommonAssessmentStatus.APPLICABLE else None)
    return SupportComparisonView(str(result_id),semantics,
        SEMANTICS_KEY in raw,status,issues,_get(result,'valid'),_get(result,'min_jack_distance'),current_assessment,
        tuple(boundary['status'] for boundary in boundaries),verdict,
        applicable)


def export_support_provenance(result_id: str,member_id: str,result=None,*,lifecycle=None) -> ExportSupportProvenance:
    view=support_comparison_view(result_id,result,lifecycle=lifecycle)
    if view is None:
        return ExportSupportProvenance(str(result_id),str(member_id),SupportComparisonSemantics.LEGACY_OR_UNKNOWN,
            SavedCommonAssessmentStatus.UNASSESSED,LEGACY_SOURCE_LABEL)
    return ExportSupportProvenance(str(result_id),str(member_id),view.semantics,view.saved_status,view.label)


def saved_neighbor_checks(result, member_id: str) -> tuple[dict,...]:
    """Project audited saved pairs for an editor/no-op view, without evaluating them."""
    view=support_comparison_view('',result)
    if view is None or view.saved_status in (SavedCommonAssessmentStatus.UNASSESSED,SavedCommonAssessmentStatus.INCONSISTENT):
        return ()
    evidence=_get(result,'search_diagnostics')[ASSESSMENT_KEY]
    units={unit['unit_id']:unit for unit in evidence['unit_records']}
    current_id=next((uid for uid,unit in units.items() if member_id in unit['member_ids']),None)
    if current_id is None:
        return ()
    facts={(fact['unit_id'],fact['member_id'],fact['piece_index']):fact
           for unit in units.values() for fact in unit['jack_facts']}
    checks=[]
    for boundary in evidence['boundary_records']:
        first,second=boundary['first_unit_id'],boundary['second_unit_id']
        if second is None or current_id not in (first,second):
            continue
        neighbor_id=second if current_id==first else first
        comparisons=[]
        for row in boundary['comparisons']:
            a,b=(facts[endpoint] for endpoint in _pair_id(boundary,row))
            predicate=row['predicate']
            comparisons.append(support.JackComparison(
                row['first_piece_index'],row['second_piece_index'],row['distance'],
                a['common_center'],b['common_center'],row['valid'],
                row['first_member_id'],row['second_member_id'],a['local_center'],b['local_center'],
                a['local_region'],b['local_region'],ProjectedPredicateResult(
                    predicate.get('raw_value'),predicate.get('refined_value'),predicate.get('error_bound_mm'),
                    predicate['method'],predicate['precision_digits'],predicate['verdict'])))
        checks.append({
            'relation':'下一支支撐' if current_id==first else '前一支支撐',
            'support_id':'、'.join(units[neighbor_id]['member_ids']),
            'unit_id':neighbor_id,'member_ids':tuple(units[neighbor_id]['member_ids']),
            'distance':boundary.get('distance'),'ok':boundary.get('valid'),
            'penalty':0.0,'region_penalty':0.0,'region_penalty_weight':0.0,
            'current_region':tuple(f['local_region'] for f in units[current_id]['jack_facts']),
            'neighbor_region':tuple(f['local_region'] for f in units[neighbor_id]['jack_facts']),
            'status':boundary['status'],'comparisons':tuple(comparisons),
            'first_unit_id':first,'second_unit_id':second,
            'minimum_distance':support.MIN_JACK_DISTANCE_BETWEEN_SUPPORTS,
            'comparison_source':'saved','comparison_semantics':view.semantics,
        })
    return tuple(checks)


def complete_common_result(result,units) -> None:
    """Commit new projected-spacing evidence, never upgrade a loaded/no-op value."""
    if not units or not all(unit.common_projected for unit in units):
        raise ValueError('COMMON_COMPARISON_CONTRACT_MISSING')
    boundaries=support._unit_pair_snapshots(units)
    if len(units)==1:
        boundaries=[{'first_unit_id':units[0].unit_id,'second_unit_id':None,'status':'no_neighbor',
                     'comparisons':[],'distance':None,'valid':True}]
    pairs={_pair_id(boundary,comparison):comparison['distance'] for boundary in boundaries
           for comparison in boundary['comparisons']}
    minimum=min(pairs.values(),default=None)
    evidence={'evidence_version':2,'complete':True,'unit_records':[
        {'unit_id':unit.unit_id,'member_ids':list(unit.member_ids),
         'jack_facts':[fact.to_diagnostics() for fact in unit.comparison_facts]} for unit in units],
        'boundary_records':boundaries,'applicable_pair_count':len(pairs),'minimum_mm':minimum,
        'minimum_pair_ids':[[list(endpoint) for endpoint in pair] for pair,value in pairs.items() if value==minimum]}
    issues=_audit_saved_evidence(result,evidence,semantics=SupportComparisonSemantics.PROJECTED_SPACING_V1)
    if issues:
        raise ValueError('Incomplete projected assessment: '+','.join(issue.code for issue in issues))
    raw=copy.deepcopy(_get(result,'search_diagnostics',{}) or {})
    raw={key:value for key,value in raw.items() if key not in COMPARISON_KEYS}
    raw.update(adjacency_units=[support._unit_diagnostic_snapshot(unit) for unit in units],
               adjacency_pairs=copy.deepcopy(boundaries) if len(units)>1 else [])
    raw[ASSESSMENT_KEY]=copy.deepcopy(evidence)
    raw[SEMANTICS_KEY]=PROJECTED_SEMANTICS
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


def format_local_targets(contract) -> tuple[str, ...]:
    """Display each member's own targets without deriving a cross-member map."""
    return tuple(
        f"{config.support_id}：{config.jack_count} 支 Jack，局部目標 {list(config.target_jack_regions)}"
        for unit in getattr(contract, 'ordered_units', ())
        for config in unit.configs
    )
