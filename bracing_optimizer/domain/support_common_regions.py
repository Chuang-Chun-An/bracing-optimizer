"""Current-world Support projection geometry; no Project, UI or solver state."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math

from bracing_optimizer.domain.support_adjacency import SupportAxisFact
from bracing_optimizer.domain.support_projection_numeric import (
    ProjectionExpression, ProjectedPredicateResult, expression, square_root,
    certified_compare,
)



class SupportCommonRegionError(ValueError):
    def __init__(self, code: str, member_ids: tuple[str,...], facts: dict | None = None):
        self.code, self.member_ids, self.facts = code, member_ids, facts or {}
        super().__init__(f"{code}: {', '.join(member_ids)}; {self.facts}")


def expression_value(value: ProjectionExpression) -> float:
    return certified_compare(value).materialized_value


@dataclass(frozen=True)
class SupportAxisProjection:
    member_id: str
    base: ProjectionExpression
    scale: ProjectionExpression
    length: ProjectionExpression
    start: tuple[float,float]
    end: tuple[float,float]

    def at(self, station: int | float | ProjectionExpression) -> ProjectionExpression:
        return self.base + expression(station)*self.scale


@dataclass(frozen=True)
class SupportLongitudinalFrame:
    origin: tuple[float,float]
    direction: tuple[ProjectionExpression,ProjectionExpression]
    axes: tuple[SupportAxisProjection,...]

    def axis(self, member_id: str) -> SupportAxisProjection:
        return next(item for item in self.axes if item.member_id == member_id)


def build_longitudinal_frame(axes: tuple[SupportAxisFact,...]) -> SupportLongitudinalFrame:
    if not axes:
        raise SupportCommonRegionError("ZONING_NO_AXES",())
    origin = min(point.as_tuple() for axis in axes for point in (axis.axis.start,axis.axis.end))
    vectors = tuple((fact, Fraction(fact.axis.end.x)-Fraction(fact.axis.start.x),
                          Fraction(fact.axis.end.y)-Fraction(fact.axis.start.y)) for fact in axes)
    if any(not dx and not dy for _,dx,dy in vectors):
        raise SupportCommonRegionError("ZONING_ZERO_LENGTH_AXIS",tuple(item.member_id for item in axes))
    # cos(2 theta), sin(2 theta) are rational in the exact source dx/dy.
    # The half-angle algebra is the same undirected axial mean, without trig roundoff.
    cosine = sum(((dx*dx-dy*dy)/(dx*dx+dy*dy) for _,dx,dy in vectors),Fraction(0))
    sine = sum((2*dx*dy/(dx*dx+dy*dy) for _,dx,dy in vectors),Fraction(0))
    if not sine:
        direction = (expression(1),expression(0)) if cosine>0 else (expression(0),expression(1))
    else:
        norm = square_root(expression(cosine*cosine+sine*sine))
        if cosine >= 0:
            x = square_root((norm+cosine)/(norm*2))
            y = expression(sine)/(norm*x*2)
        else:
            y = square_root((norm-cosine)/(norm*2)) * (1 if sine>0 else -1)
            x = expression(sine)/(norm*y*2)
        direction = x,y
    all_parallel = all(vectors[0][1]*dy == vectors[0][2]*dx for _,dx,dy in vectors)
    if all_parallel:
        # A primitive rational direction proves perpendicular/parallel identities,
        # independently of row order or the lengths of the member axes.
        _,dx,dy = vectors[0]
        denominator = math.lcm(dx.denominator,dy.denominator)
        ix,iy = int(dx*denominator),int(dy*denominator)
        divisor = math.gcd(ix,iy)
        ix,iy = ix//divisor,iy//divisor
        if ix<0 or (ix==0 and iy<0):
            ix,iy = -ix,-iy
        norm = square_root(expression(ix*ix+iy*iy))
        direction = expression(ix)/norm,expression(iy)/norm
    signs = {certified_compare(expression(dx)*direction[0]+expression(dy)*direction[1],0,inclusive=False).verdict
             for _,dx,dy in vectors}
    if len(signs)!=1:
        raise SupportCommonRegionError("ZONING_DIRECTION_INCONSISTENT",tuple(item.member_id for item in axes))
    if signs == {False}:
        direction = -direction[0],-direction[1]
    projections = []
    for fact,dx,dy in vectors:
        length = square_root(expression(dx*dx+dy*dy))
        base = (expression(Fraction(fact.axis.start.x)-Fraction(origin[0]))*direction[0]
                + expression(Fraction(fact.axis.start.y)-Fraction(origin[1]))*direction[1])
        # All collinear directions have an exact unit station scale.
        scale = expression(1) if all_parallel else (expression(dx)*direction[0]+expression(dy)*direction[1])/length
        projections.append(SupportAxisProjection(fact.member_id,base,scale,length,
            fact.axis.start.as_tuple(),fact.axis.end.as_tuple()))
    return SupportLongitudinalFrame(origin,direction,tuple(sorted(projections,key=lambda item:item.member_id)))


@dataclass(frozen=True)
class SupportJackComparisonFact:
    unit_id: str
    member_id: str
    piece_index: int
    local_center: float
    local_region: int
    world_point: tuple[float,float]
    common_center: float
    station: ProjectionExpression
    outside_physical_coverage: bool

    @property
    def identity(self) -> tuple[str,str,int]:
        return self.unit_id,self.member_id,self.piece_index

    def to_diagnostics(self) -> dict:
        return {"unit_id":self.unit_id,"member_id":self.member_id,"piece_index":self.piece_index,
                "local_center":self.local_center,"local_region":self.local_region,
                "world_point":list(self.world_point),"common_center":self.common_center,
                "outside_physical_coverage":self.outside_physical_coverage}


def project_jack_fact(frame: SupportLongitudinalFrame,unit_id: str,member_id: str,
                      piece_index: int,center: float,local_region: int) -> SupportJackComparisonFact:
    axis = frame.axis(member_id)
    station = axis.at(center)
    length = math.hypot(axis.end[0]-axis.start[0],axis.end[1]-axis.start[1])
    point = tuple(axis.start[i]+(axis.end[i]-axis.start[i])/length*center for i in range(2))
    if not all(math.isfinite(value) for value in point):
        from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved
        raise ProjectionNumericUnresolved(ProjectedPredicateResult(None,None,None,"indeterminate",320,None))
    outside = center<0 or not certified_compare(axis.length-expression(center)).verdict
    return SupportJackComparisonFact(unit_id,member_id,piece_index,center,local_region,point,
        expression_value(station),station,bool(outside))
