"""Disposable pan input and culling facts; no model or Canvas ownership."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from bracing_optimizer.presentation.cad_view_interaction import ViewBounds

Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class CullFact:
    bounds: ViewBounds
    visible: bool

    def intersects(self, view: ViewBounds) -> bool:
        x0, x1, y0, y1 = self.bounds
        return not (x1 < view[0] or x0 > view[1] or y1 < view[2] or y0 > view[3])


@dataclass
class PanCoverage:
    """Record the normal renderer's predicates, rather than guessing a margin."""

    facts: list[CullFact] = field(default_factory=list)
    ready: bool = False

    def observe(self, points: Sequence[Point], view: ViewBounds | None) -> bool:
        if not points or view is None:
            return False
        xs, ys = zip(*points)
        bounds = (min(xs), max(xs), min(ys), max(ys))
        candidate = CullFact(bounds, False)
        visible = candidate.intersects(view)
        self.facts.append(CullFact(bounds, visible))
        return visible

    def covers(self, view: ViewBounds) -> bool:
        return self.ready and all(fact.intersects(view) == fact.visible for fact in self.facts)


class PanPreparationUnavailable(RuntimeError):
    """A bounded preparation must fall back to the normal renderer."""


@dataclass
class PreparedCullGroup:
    fact: CullFact
    items: list[int] = field(default_factory=list)
    components: set[str] = field(default_factory=set)


class PreparedPanScene(PanCoverage):
    """One disposable prepared scene; no widgets, model copies or Tk operations."""

    CULLED_LAYERS = frozenset({'source_geometry', 'auxiliary_geometry', 'engineering_members'})

    def __init__(self, margin: float, *, max_items: int = 5000, max_ratio: int = 4) -> None:
        super().__init__()
        self.margin = margin
        self.max_items = max_items
        self.max_ratio = max_ratio
        self.collecting = True
        self.base: ViewBounds | None = None
        self.prepared_bounds: ViewBounds | None = None
        self.groups: list[PreparedCullGroup] = []
        self.current: PreparedCullGroup | None = None
        self.item_ids: list[int] = []
        self.flags: tuple[bool, ...] | None = None
        self.states: dict[int, str] = {}
        self.applied_states: dict[int, str] = {}
        self.member_hits: tuple[tuple[str, Point, Point], ...] = ()
        self.scale = 1.0
        self.has_prepared_error_hits = False

    def _configure(self, view: ViewBounds) -> None:
        if self.base is None:
            self.base = view
            dx, dy = (view[1]-view[0])*self.margin, (view[3]-view[2])*self.margin
            self.prepared_bounds = (view[0]-dx, view[1]+dx, view[2]-dy, view[3]+dy)

    def observe(self, points: Sequence[Point], view: ViewBounds | None) -> bool:
        if not points or view is None:
            self.current = None
            return False
        self._configure(view)
        visible = super().observe(points, self.prepared_bounds)
        self.current = PreparedCullGroup(self.facts[-1])
        self.groups.append(self.current)
        return visible

    def before_item(self, layer: str) -> None:
        if len(self.item_ids) >= self.max_items:
            raise PanPreparationUnavailable('native_item_budget')
        if layer in self.CULLED_LAYERS and self.current is None:
            raise PanPreparationUnavailable('unmapped_culling_group')

    def record_item(self, item: int, layer: str, component_id: str | None = None) -> None:
        self.item_ids.append(item)
        if layer in self.CULLED_LAYERS:
            assert self.current is not None
            self.current.items.append(item)
            if component_id:
                self.current.components.add(component_id)

    def finish(self, view: ViewBounds, scale: float, states: dict[int, str],
               member_hits: Sequence[tuple[str, Point, Point]], *, has_error_hits: bool) -> None:
        self._configure(view)
        self.collecting = False
        normal_count = len(self.item_ids)-sum(len(g.items) for g in self.groups)
        normal_count += sum(len(g.items) for g in self.groups if g.fact.intersects(view))
        if len(self.item_ids) > self.max_ratio*max(normal_count, 1):
            raise PanPreparationUnavailable('native_item_ratio')
        components = [key for group in self.groups for key in group.components]
        if len(components) != len(set(components)):
            raise PanPreparationUnavailable('ambiguous_member_group')
        known = set(components)
        if any(hit[0] not in known for hit in member_hits):
            raise PanPreparationUnavailable('unmapped_member_hits')
        if any(fact.intersects(view) and not fact.visible for fact in self.facts):
            raise PanPreparationUnavailable('incomplete_preparation')
        self.scale = scale
        self.states = dict(states)
        self.applied_states = dict(states)
        self.member_hits = tuple(member_hits)
        self.has_prepared_error_hits = has_error_hits

    def covers(self, view: ViewBounds) -> bool:
        return self.ready and all(not fact.intersects(view) or fact.visible for fact in self.facts)

    def visibility_changes(self, view: ViewBounds) -> tuple[bool, list[tuple[int, str]]]:
        flags = tuple(group.fact.intersects(view) for group in self.groups)
        changed = flags != self.flags
        updates = []
        for index, (group, visible) in enumerate(zip(self.groups, flags)):
            if self.flags is None or visible != self.flags[index]:
                for item in group.items:
                    state = self.states[item] if visible else 'hidden'
                    if self.applied_states[item] != state:
                        updates.append((item, state))
                        self.applied_states[item] = state
        self.flags = flags
        return changed, updates

    def current_member_hits(self, applied_view: ViewBounds) -> list[tuple[str, Point, Point]]:
        assert self.base is not None and self.flags is not None
        visible = {key for group, shown in zip(self.groups, self.flags)
                   if shown for key in group.components}
        dx = (self.base[0]-applied_view[0])*self.scale
        dy = (applied_view[2]-self.base[2])*self.scale
        return [(key, (a[0]+dx, a[1]+dy), (b[0]+dx, b[1]+dy))
                for key, a, b in self.member_hits if key in visible]

    def outside_items(self, view: ViewBounds) -> list[int]:
        return [item for group in self.groups if not group.fact.intersects(view) for item in group.items]


@dataclass
class PanGesture:
    """Latest delivered input is pending until a complete scene adopts it."""

    generation: int = 0
    active: bool = False
    target: ViewBounds | None = None
    applied: ViewBounds | None = None
    origin: ViewBounds | None = None
    moved: bool = False
    final: bool = False

    def begin(self, bounds: ViewBounds, *, applied: ViewBounds | None = None) -> None:
        pending_final = self.final
        self.generation += 1
        self.active = True
        self.origin = self.target = bounds
        self.applied = bounds if applied is None else applied
        self.moved = False
        self.final = pending_final

    def offer(self, bounds: ViewBounds) -> bool:
        if not self.active:
            return False
        self.moved |= bounds != self.origin
        self.target = bounds
        return bounds != self.applied

    def finish(self, bounds: ViewBounds | None = None) -> bool:
        if not self.active:
            return False
        if bounds is not None:
            self.offer(bounds)
        self.active = False
        self.generation += 1
        self.final |= self.moved
        if not self.final:
            self.target = None
        return self.final

    def adopted(self, bounds: ViewBounds) -> None:
        self.applied = bounds
        self.final = False
        if not self.active:
            self.target = None

    def cancel(self) -> None:
        self.generation += 1
        self.active = self.final = self.moved = False
        self.target = None
