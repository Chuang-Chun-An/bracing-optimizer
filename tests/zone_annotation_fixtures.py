"""Equivalent geometry inputs for the two design-zone preview owners."""

import math
from types import SimpleNamespace

from bracing_optimizer.application.design_zone_annotation_projection import ZoneGeometryFact
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignSettings, MemberDesignZone
from dxf_import.member_elevations import elevation_identity


def fact(identifier, position=0, angle=0, *, zone="A", role="strut", visible=True):
    dx, dy = 10000 * math.cos(math.radians(angle)), 10000 * math.sin(math.radians(angle))
    return ZoneGeometryFact("same", zone, zone + "區", (role, identifier),
                            ((10000 - dx, position - dy), (10000 + dx, position + dy)), 0, visible)


def equivalent_owners():
    members = [SimpleNamespace(id="display-" + str(i), start=(0., float(y)), end=(20000., float(y)),
                               source_handles=("H" + str(i),))
               for i, y in enumerate((0, 5000, 10000, 15000, 20000, 25000))]
    zone_ids = ("A", "A", "B", "B", "A", "A")
    zones = (MemberDesignZone("A", "A區"), MemberDesignZone("B", "B區"))
    rows = [dict(StrutID="project-" + str(i), StartX=m.start[0], StartY=m.start[1], EndX=m.end[0], EndY=m.end[1])
            for i, m in enumerate(members)]
    data = ProjectDataModel(struts=rows)
    data.support_design_settings = MemberDesignSettings(zones=zones, assignments=tuple(
        MemberAssignment("strut", row["StrutID"], zone) for row, zone in zip(rows, zone_ids)))
    review_settings = MemberDesignSettings(zones=zones, assignments=tuple(
        MemberAssignment("strut", elevation_identity("strut", member), zone) for member, zone in zip(members, zone_ids)))
    result = SimpleNamespace(struts=tuple(members), walers=(), braces=(), corner_braces=())
    return data, result, review_settings
