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
