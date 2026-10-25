"""Explicit geometry/physical facts for isolated common-comparison tests.

The pure fact fixture declares common stations/regions; it makes no claim
about a complete engineering layout. The workflow fixture declares each
config's axis at x=0 and a separate transverse y, with its actual columns.
"""
from dataclasses import replace, asdict

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder,SupportZoneInput
from bracing_optimizer.domain.support_common_regions import SupportJackComparisonFact
from bracing_optimizer.domain.support_projection_numeric import expression


def declared_unit(unit):
    facts = tuple(SupportJackComparisonFact(unit.unit_id,member,placement.piece_index,
        placement.center,placement.region_id,(float(placement.center),float(index*1000)),
        placement.center,placement.region_id,expression(placement.center),False)
        for index,member in enumerate(unit.member_ids)
        for placement in unit.jack_placements)
    return replace(unit,comparison_facts=facts,common_projected=True)


def declared_units(plans):
    return [unit if unit.common_projected else declared_unit(unit)
            for unit in support._legacy_units_from_plans(plans)]


def make_declared_solution(plans,**kwargs):
    kwargs.setdefault('unit_candidates',declared_units(plans))
    result=support.make_global_solution(plans,**kwargs)
    result._adjacency_units=kwargs['unit_candidates']
    return result


def build_declared_solution(candidates_by_support,**kwargs):
    units=support._normalize_phase2_candidate_sets(candidates_by_support)
    return support.build_global_solution([[unit if unit.common_projected else declared_unit(unit)
        for unit in group] for group in units],**kwargs)


def zone_from_configs(configs,zoning='Z1'):
    rows = [{'StrutID':cfg.support_id,'Zoning':zoning,'StartX':0,'StartY':index*1000,
             'EndX':cfg.total_length,'EndY':index*1000,'SharedLayoutGroup':cfg.shared_layout_group,
             'ColumnPositions':','.join(str(value) for value in cfg.pile_centers),
             'JackCount':cfg.jack_count,'TargetJackRegions':list(cfg.target_jack_regions),
             'RequiredJoints':[asdict(item) for item in cfg.required_joints]}
            for index,cfg in enumerate(configs)]
    domain = ProjectDataModel(struts=rows).to_domain(strict=True)
    # This isolated operation fixture explicitly supplies prevalidated target
    # facts. Builder target failure behavior is tested with actual Projects.
    contract = SupportInputBuilder._build_adjacency_contract(domain,domain.struts,zoning,configs,
        automatic_targets=False)
    units=tuple(replace(unit,mapped_target_regions=unit.configs[0].target_jack_regions)
                for unit in contract.ordered_units)
    return SupportZoneInput(zoning,tuple(configs),replace(contract,ordered_units=units))
