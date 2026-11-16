"""Scoped projections of the existing Solver inputs for edit comparison.

These projections deliberately do not run zone geometry gates or a Solver.
Unrelated incomplete rows must not prevent comparison of a known dependency.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

from .project_data import ProjectDataModel
from .solver_input_builder import SupportInputBuilder, WalerInputBuilder


def _copy_elevation_metadata(source, scoped):
    from .member_elevations import ID_FIELDS
    for table, field in ID_FIELDS.items():
        ids = {str(row.get(field, '')).strip() for row in scoped.rows(table)}
        scoped.member_elevations[table] = {key: value for key, value in source.member_elevations[table].items() if key in ids}
    # Private fact projections do not decode or rebuild this immutable source
    # aggregate. Keep its complete dependencies, including BIM proof hosts.
    scoped.engineering_constraint_sources = source.engineering_constraint_sources
    return scoped


@dataclass(frozen=True)
class UnknownFacts:
    reason: str


def member_id(row: dict, table: str) -> str:
    return str(row.get({"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table], "") or "").strip()


def connected_walers(row: dict) -> set[str]:
    return {str(row.get(name, "") or "").strip() for name in ("FromWaler", "ToWaler")} - {""}


def shared_closure(data: ProjectDataModel, identifiers: set[str]) -> set[str]:
    groups = {str(row.get("SharedLayoutGroup", "") or "").strip()
              for row in data.struts if member_id(row, "struts") in identifiers} - {""}
    return identifiers | {member_id(row, "struts") for row in data.struts
                          if str(row.get("SharedLayoutGroup", "") or "").strip() in groups}


def scoped_support_data(data: ProjectDataModel, identifier: str) -> ProjectDataModel:
    identifiers = shared_closure(data, {identifier})
    rows = [row for row in data.struts if member_id(row, "struts") in identifiers]
    waler_ids = set().union(*(connected_walers(row) for row in rows))
    return _copy_elevation_metadata(data, ProjectDataModel(
        struts=copy.deepcopy(rows),
        walers=[copy.deepcopy(row) for row in data.walers if member_id(row, "walers") in waler_ids],
        inventory=copy.deepcopy(data.inventory), material_specs=copy.deepcopy(data.material_specs),
    ))


def scoped_zone_data(data: ProjectDataModel, zoning: str) -> ProjectDataModel:
    rows = [row for row in data.struts if str(row.get("Zoning", "") or "").strip() == zoning]
    walers = set().union(*(connected_walers(row) for row in rows))
    return _copy_elevation_metadata(data, ProjectDataModel(struts=copy.deepcopy(rows),
                            walers=[copy.deepcopy(row) for row in data.walers if member_id(row, "walers") in walers],
                            inventory=copy.deepcopy(data.inventory), material_specs=copy.deepcopy(data.material_specs)))


def support_config(data: ProjectDataModel, identifier: str):
    """Reuse exact builder normalization, merged piles and required contexts."""
    return next((config for config in SupportInputBuilder._build_configs(scoped_support_data(data, identifier), None)
                 if config.support_id == identifier), None)


def support_layout_facts(data: ProjectDataModel, identifier: str):
    try:
        config = support_config(data, identifier)
        if config is None:
            return UnknownFacts("找不到支撐工程輸入")
        contexts = tuple((item.support_id, tuple(item.required_joints), item.total_length,
                          tuple(item.pile_centers), tuple(item.waler_centers),
                          item.from_waler_type, item.to_waler_type)
                         for item in config.required_joint_contexts)
        group_rows = scoped_support_data(data, identifier).struts
        shared_contract = tuple(sorted((member_id(row, "struts"), row.get("Zoning", ""),
                                        row.get("FromWaler", ""), row.get("ToWaler", ""))
                                       for row in group_rows)) if config.shared_layout_group else ()
        from .elevation_validation import member_eligibility_facts
        return (member_eligibility_facts(data, 'struts', identifier), config.total_length, tuple(config.pile_centers), tuple(config.waler_centers),
                config.jack_count, tuple(config.required_joints), config.material_spec,
                config.from_waler_type, config.to_waler_type, tuple(config.steel_lengths),
                shared_contract, contexts)
    except (ValueError, TypeError, KeyError) as exc:
        return UnknownFacts(str(exc))


def support_search_facts(data: ProjectDataModel, identifier: str):
    try:
        config = support_config(data, identifier)
        return (config.target_jack_regions,) if config else UnknownFacts("找不到支撐搜尋輸入")
    except (ValueError, TypeError, KeyError) as exc:
        return UnknownFacts(str(exc))


def waler_layout_facts(data: ProjectDataModel, identifier: str):
    try:
        from .waler_group_contract import require_waler_group_contract
        group = require_waler_group_contract(data, target_ids=frozenset({identifier})).group_for(identifier)
        identifiers = set(group.member_ids) if group else {identifier}
        # Include both physical lanes and their actual dependencies. Support
        # grouping, orientation and Column station union remain unrelated.
        scoped = ProjectDataModel(
            walers=[copy.deepcopy(row) for row in data.walers if member_id(row, "walers") in
                    (identifiers | set().union(*(connected_walers(item) for item in data.struts + data.braces
                                                     if identifiers.intersection(connected_walers(item)))))],
            struts=[{key: copy.deepcopy(value) for key, value in row.items()
                     if key in {"StrutID", "StartX", "StartY", "EndX", "EndY", "FromWaler", "ToWaler",
                                "FromBraceToWalerStartLen", "FromBraceToWalerEndLen",
                                "ToBraceToWalerStartLen", "ToBraceToWalerEndLen"}}
                    for row in data.struts if identifiers.intersection(connected_walers(row))],
            braces=[copy.deepcopy(row) for row in data.braces if identifiers.intersection(connected_walers(row))],
            inventory=copy.deepcopy(data.inventory), material_specs=copy.deepcopy(data.material_specs),
        )
        _copy_elevation_metadata(data, scoped)
        inputs = WalerInputBuilder._build_prepared(scoped, target_ids=frozenset(identifiers))
        item = inputs.get(identifier)
        if item is None:
            return UnknownFacts("找不到圍令工程輸入")
        from .elevation_validation import member_eligibility_facts
        own = (member_eligibility_facts(data, 'walers', identifier), item.total_length, item.forbidden_points, item.material_spec,
                tuple(item.purchasable_lengths),
                tuple(tuple(sorted(stock.items())) for stock in item.stock_items))
        if group is None:
            return own
        return (*own, group.signature, tuple((key, inputs[key].total_length, inputs[key].forbidden_points,
                   inputs[key].material_spec, inputs[key].purchasable_lengths) for key in sorted(identifiers)))
    except (ValueError, TypeError, KeyError) as exc:
        return UnknownFacts(str(exc))


def zone_geometry_facts(data: ProjectDataModel, zoning: str) -> tuple:
    return tuple(sorted((member_id(row, "struts"),
                         *(row.get(key, "") for key in ("StartX", "StartY", "EndX", "EndY")),
                         str(row.get("SharedLayoutGroup", "") or "").strip())
                        for row in data.struts if str(row.get("Zoning", "") or "").strip() == zoning))
