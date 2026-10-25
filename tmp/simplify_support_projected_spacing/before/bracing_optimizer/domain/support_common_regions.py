"""Current-world Support projection geometry; no Project, UI or solver state."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key
import math

from bracing_optimizer.domain.support_adjacency import SupportAxisFact
from bracing_optimizer.domain.support_projection_numeric import (
    ProjectionExpression, ProjectedPredicateResult, expression, square_root,
    certified_compare, classify_projected_overlap, absolute,
)

COMMON_COLUMN_ALIGNMENT_TOLERANCE_MM = 1.0


class SupportCommonRegionError(ValueError):
    def __init__(self, code: str, member_ids: tuple[str,...], facts: dict | None = None):
        self.code, self.member_ids, self.facts = code, member_ids, facts or {}
        super().__init__(f"{code}: {', '.join(member_ids)}; {self.facts}")


def expression_order(first: ProjectionExpression, second: ProjectionExpression) -> int:
    difference = first-second
    if difference.op == "constant" and not difference.value:
        return 0
    if certified_compare(difference,0,inclusive=False).verdict:
        return 1
    if certified_compare(-difference,0,inclusive=False).verdict:
        return -1
    return 0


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
    overlap_lower: ProjectionExpression
    overlap_upper: ProjectionExpression
    overlap_outcome: ProjectedPredicateResult

    def axis(self, member_id: str) -> SupportAxisProjection:
        return next(item for item in self.axes if item.member_id == member_id)


def build_longitudinal_frame(axes: tuple[SupportAxisFact,...]) -> SupportLongitudinalFrame:
    if not axes:
        raise SupportCommonRegionError("ZONING_NO_COMMON_OVERLAP",())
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
    projections, intervals = [], []
    for fact,dx,dy in vectors:
        length = square_root(expression(dx*dx+dy*dy))
        base = (expression(Fraction(fact.axis.start.x)-Fraction(origin[0]))*direction[0]
                + expression(Fraction(fact.axis.start.y)-Fraction(origin[1]))*direction[1])
        # All collinear directions have an exact unit station scale.
        scale = expression(1) if all_parallel else (expression(dx)*direction[0]+expression(dy)*direction[1])/length
        end = (expression(Fraction(fact.axis.end.x)-Fraction(origin[0]))*direction[0]
               +expression(Fraction(fact.axis.end.y)-Fraction(origin[1]))*direction[1])
        projections.append(SupportAxisProjection(fact.member_id,base,scale,length,
            fact.axis.start.as_tuple(),fact.axis.end.as_tuple()))
        intervals.append((base,end))
    lower = max((item[0] for item in intervals),key=cmp_to_key(expression_order))
    upper = min((item[1] for item in intervals),key=cmp_to_key(expression_order))
    outcome = classify_projected_overlap(lower,upper)
    if not outcome.verdict:
        raise SupportCommonRegionError("ZONING_NO_COMMON_OVERLAP",tuple(sorted(item.member_id for item in axes)),
            {"intervals":[[fact.member_id,expression_value(start),expression_value(end)]
                          for (fact,_,_),(start,end) in zip(vectors,intervals)],
             "overlap_lower":expression_value(lower),"overlap_upper":expression_value(upper)})
    return SupportLongitudinalFrame(origin,direction,tuple(sorted(projections,key=lambda item:item.member_id)),lower,upper,outcome)


@dataclass(frozen=True)
class SupportColumnSource:
    member_id: str
    input_index: int
    raw_station: float
    rounded_station: int
    effective_station: int
    source_coverage: bool

    @property
    def identity(self) -> tuple[str,int]:
        return self.member_id,self.input_index


@dataclass(frozen=True)
class CanonicalColumnPlane:
    plane_id: int
    station: ProjectionExpression
    sources: tuple[SupportColumnSource,...]
    span: ProjectionExpression


@dataclass(frozen=True)
class SupportTargetMapping:
    member_id: str
    local_region: int
    common_region: int
    original_bounds: tuple[float | None,float | None]
    aligned_bounds: tuple[float,float]
    plane_ids: tuple[int | None,int | None]
    boundary_shifts: tuple[float | None,float | None]


@dataclass(frozen=True)
class SupportCommonRegions:
    frame: SupportLongitudinalFrame
    sources: tuple[SupportColumnSource,...]
    planes: tuple[CanonicalColumnPlane,...]

    def region(self, station: ProjectionExpression) -> int:
        return 1 + sum(bool(certified_compare(station-plane.station,0).verdict) for plane in self.planes)

    def map_target(self, member_id: str, source_members: tuple[str,...], piles: tuple[int,...],
                   local_region: int, coverage_length: ProjectionExpression) -> SupportTargetMapping:
        axis = self.frame.axis(member_id)
        ordered = sorted(piles)
        facts = {"member_id":member_id,"local_target":local_region,"effective_piles":ordered}
        def fail(reason, **extra):
            raise SupportCommonRegionError("TARGET_COMMON_REGION_UNRESOLVED",(member_id,),{**facts,"reason":reason,**extra})
        if not 1 <= local_region <= len(ordered)+1:
            fail("local region does not exist")
        left = ordered[local_region-2] if local_region>1 else None
        right = ordered[local_region-1] if local_region<=len(ordered) else None
        original, aligned, plane_ids, shifts = [], [], [], []
        for bound,endpoint in ((left,axis.base),(right,axis.at(coverage_length))):
            original.append(expression_value(axis.at(bound)) if bound is not None else None)
            if bound is None:
                aligned.append(endpoint);plane_ids.append(None);shifts.append(None)
                continue
            contributors = tuple(source for source in self.sources
                                 if source.member_id in source_members and source.effective_station==bound)
            planes = [plane for plane in self.planes if any(source in plane.sources for source in contributors)]
            if len(planes)!=1:
                fail("boundary source is missing or maps to multiple planes",boundary=bound,
                     source_ids=[list(source.identity) for source in contributors],plane_ids=[p.plane_id for p in planes])
            aligned.append(planes[0].station);plane_ids.append(planes[0].plane_id)
            shifts.append(expression_value(planes[0].station-axis.at(bound)))
        lower = max((aligned[0],axis.base),key=cmp_to_key(expression_order))
        upper = min((aligned[1],axis.at(coverage_length)),key=cmp_to_key(expression_order))
        if not classify_projected_overlap(lower,upper).verdict:
            fail("aligned target has no positive interior",aligned_bounds=[expression_value(lower),expression_value(upper)])
        internal = [plane.plane_id for plane in self.planes
                    if certified_compare(plane.station-lower,0,inclusive=False).verdict
                    and certified_compare(upper-plane.station,0,inclusive=False).verdict]
        if internal:
            fail("local target spans multiple common regions",interior_planes=internal,
                 aligned_bounds=[expression_value(lower),expression_value(upper)])
        return SupportTargetMapping(member_id,local_region,self.region(lower),tuple(original),
            (expression_value(lower),expression_value(upper)),tuple(plane_ids),tuple(shifts))


def build_common_regions(frame: SupportLongitudinalFrame, sources: tuple[SupportColumnSource,...]) -> SupportCommonRegions:
    projected = [(source,frame.axis(source.member_id).at(source.raw_station)) for source in sources]
    projected.sort(key=cmp_to_key(lambda a,b: expression_order(a[1],b[1])))
    components = []
    for source,station in projected:
        if components and certified_compare(
            expression(COMMON_COLUMN_ALIGNMENT_TOLERANCE_MM)-absolute(station-components[-1][-1][1]),0,
        ).verdict:
            components[-1].append((source,station))
        else:
            components.append([(source,station)])
    planes = []
    for component in components:
        span = component[-1][1]-component[0][1]
        if not certified_compare(expression(COMMON_COLUMN_ALIGNMENT_TOLERANCE_MM)-span,0).verdict:
            raise SupportCommonRegionError("COMMON_COLUMN_ALIGNMENT_AMBIGUOUS",
                tuple(sorted({source.member_id for source,_ in component})),
                {"source_ids":[list(source.identity) for source,_ in component],
                 "projections":[expression_value(station) for _,station in component],"span_mm":expression_value(span)})
        count = len(component)
        median = component[count//2][1] if count%2 else (component[count//2-1][1]+component[count//2][1])/2
        planes.append(CanonicalColumnPlane(len(planes)+1,median,
            tuple(sorted((source for source,_ in component),key=lambda source:source.identity)),span))
    return SupportCommonRegions(frame,tuple(sorted(sources,key=lambda source:source.identity)),tuple(planes))


@dataclass(frozen=True)
class SupportJackComparisonFact:
    unit_id: str
    member_id: str
    piece_index: int
    local_center: float
    local_region: int
    world_point: tuple[float,float]
    common_center: float
    common_region: int
    station: ProjectionExpression
    outside_physical_coverage: bool

    @property
    def identity(self) -> tuple[str,str,int]:
        return self.unit_id,self.member_id,self.piece_index

    def to_diagnostics(self) -> dict:
        return {"unit_id":self.unit_id,"member_id":self.member_id,"piece_index":self.piece_index,
                "local_center":self.local_center,"local_region":self.local_region,
                "world_point":list(self.world_point),"common_center":self.common_center,
                "common_region":self.common_region,"outside_physical_coverage":self.outside_physical_coverage}


def project_jack_fact(common: SupportCommonRegions,unit_id: str,member_id: str,
                      piece_index: int,center: float,local_region: int) -> SupportJackComparisonFact:
    axis = common.frame.axis(member_id)
    station = axis.at(center)
    length = math.hypot(axis.end[0]-axis.start[0],axis.end[1]-axis.start[1])
    point = tuple(axis.start[i]+(axis.end[i]-axis.start[i])/length*center for i in range(2))
    if not all(math.isfinite(value) for value in point):
        from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved
        raise ProjectionNumericUnresolved(ProjectedPredicateResult(None,None,None,"indeterminate",320,None))
    outside = center<0 or not certified_compare(axis.length-expression(center)).verdict
    return SupportJackComparisonFact(unit_id,member_id,piece_index,center,local_region,point,
        expression_value(station),common.region(station),station,bool(outside))
