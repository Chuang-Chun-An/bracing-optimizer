"""Per-surface state for the main Matplotlib project preview."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .cad_view_interaction import CADViewInteractionController


ViewLimits = tuple[tuple[float, float], tuple[float, float]]


@dataclass(frozen=True, slots=True)
class PreviewTargetKey:
    """Stable Presentation identity for one selectable preview target.

    The project scope is runtime-only.  It prevents an identifier reused by a
    newly opened Project from inheriting the previous Project's selection.
    """

    project_scope: int
    kind: str
    identifier: str
    result_scope: str = ""
    zoning: str = ""


@dataclass
class MainPreviewSurface:
    """Own every Matplotlib/Tk interaction state for one preview canvas."""

    figure: Figure | None
    ax: Any | None
    canvas: Any | None
    toolbar: Any | None = None
    owner: Any | None = None
    container: Any | None = None
    interactive: bool = True
    interaction: CADViewInteractionController | None = field(
        default_factory=CADViewInteractionController
    )
    home_xlim: tuple[float, float] | None = None
    home_ylim: tuple[float, float] | None = None
    content_viewport: ViewLimits | None = None
    selection_targets: list[dict[str, Any]] = field(default_factory=list)
    selection_overlay: list[Any] = field(default_factory=list)
    interaction_artist_states: list[tuple[Any, bool]] | None = None
    pan_pixels_per_data: tuple[float, float] | None = None
    after_ids: dict[str, Any] = field(default_factory=dict)
    connection_ids: list[int] = field(default_factory=list)
    tk_bindings: list[tuple[Any, str, str]] = field(default_factory=list)
    counts_text: Any | None = None
    zone_annotation_artist: Any | None = None
    active: bool = True
    staged: bool = False
    disposed: bool = False
    error_reported: bool = False
    generation: int = 0

    @classmethod
    def create_export(cls, figsize: tuple[float, float], dpi: float) -> "MainPreviewSurface":
        figure = Figure(figsize=figsize, dpi=dpi)
        canvas = FigureCanvasAgg(figure)
        return cls(
            figure=figure,
            ax=figure.add_subplot(111),
            canvas=canvas,
            interactive=False,
        )

    def current_viewport(self) -> ViewLimits:
        if self.disposed or self.ax is None:
            raise RuntimeError("Preview surface has been disposed")
        return tuple(self.ax.get_xlim()), tuple(self.ax.get_ylim())

    def set_viewport(self, viewport: ViewLimits) -> None:
        if self.disposed or self.ax is None:
            return
        self.ax.set_xlim(viewport[0])
        self.ax.set_ylim(viewport[1])

    def set_home(self, viewport: ViewLimits) -> None:
        if self.disposed:
            return
        self.home_xlim = tuple(viewport[0])
        self.home_ylim = tuple(viewport[1])

    @property
    def home_viewport(self) -> ViewLimits:
        if self.disposed or self.ax is None:
            raise RuntimeError("Preview surface has been disposed")
        xlim = self.home_xlim or tuple(self.ax.get_xlim())
        ylim = self.home_ylim or tuple(self.ax.get_ylim())
        return tuple(xlim), tuple(ylim)

    def effective_axes_aspect_ratio(self) -> float:
        if self.disposed or self.ax is None or self.figure is None:
            return 1.0
        try:
            position = self.ax.get_position(original=True)
            figure_width, figure_height = self.figure.get_size_inches()
            width = float(position.width) * float(figure_width)
            height = float(position.height) * float(figure_height)
        except Exception:
            width = height = 0.0
        if width <= 1e-9 or height <= 1e-9:
            width, height = self.figure.get_size_inches()
        return max(float(width), 1e-9) / max(float(height), 1e-9)

    def aspect_fit_viewport(self, viewport: ViewLimits) -> ViewLimits:
        x0, x1 = map(float, viewport[0])
        y0, y1 = map(float, viewport[1])
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        center_x = (x0 + x1) / 2.0
        center_y = (y0 + y1) / 2.0
        span_x = max(x1 - x0, 1e-9)
        span_y = max(y1 - y0, 1e-9)
        aspect = self.effective_axes_aspect_ratio()
        if span_x / span_y < aspect:
            span_x = span_y * aspect
        else:
            span_y = span_x / aspect
        return (
            (center_x - span_x / 2.0, center_x + span_x / 2.0),
            (center_y - span_y / 2.0, center_y + span_y / 2.0),
        )

    def zoom_percent(self) -> float:
        home_xlim, home_ylim = self.home_viewport
        current_xlim, current_ylim = self.current_viewport()
        home_width = abs(home_xlim[1] - home_xlim[0])
        home_height = abs(home_ylim[1] - home_ylim[0])
        current_width = abs(current_xlim[1] - current_xlim[0])
        current_height = abs(current_ylim[1] - current_ylim[0])
        if min(home_width, home_height, current_width, current_height) <= 0:
            return 100.0
        return math.sqrt(
            (home_width / current_width) * (home_height / current_height)
        ) * 100.0

    def connect(self, event_name: str, callback: Callable[..., Any]) -> int:
        if self.disposed or self.canvas is None:
            raise RuntimeError("Cannot connect a disposed preview surface")
        connection_id = self.canvas.mpl_connect(event_name, callback)
        self.connection_ids.append(connection_id)
        return connection_id

    def bind_tk(self, widget: Any, sequence: str, callback: Callable[..., Any]) -> str:
        if self.disposed:
            return ""
        binding_id = widget.bind(sequence, callback, add="+")
        if binding_id:
            self.tk_bindings.append((widget, sequence, binding_id))
        return binding_id

    def schedule_after(self, name: str, delay_ms: int, callback: Callable[[], Any]) -> Any:
        self.cancel_after(name)
        if not self.active or self.disposed or self.owner is None:
            return None
        generation = self.generation

        def guarded_callback() -> None:
            self.after_ids.pop(name, None)
            if self.disposed or not self.active or generation != self.generation:
                return
            callback()

        after_id = self.owner.after(delay_ms, guarded_callback)
        self.after_ids[name] = after_id
        return after_id

    def cancel_after(self, name: str) -> None:
        after_id = self.after_ids.pop(name, None)
        if after_id is None or self.owner is None:
            return
        try:
            self.owner.after_cancel(after_id)
        except Exception:
            pass

    def dispose(self) -> None:
        """Idempotently make callbacks inert before releasing UI resources."""

        if self.disposed:
            return
        self.active = False
        self.staged = False
        self.generation += 1
        if self.zone_annotation_artist is not None:
            self.zone_annotation_artist.dispose()
            self.zone_annotation_artist = None
        for name in tuple(self.after_ids):
            self.cancel_after(name)
        interaction = self.interaction
        if interaction is not None:
            interaction.end_pan()
        states = self.interaction_artist_states
        self.interaction_artist_states = None
        if states is not None:
            for artist, was_visible in states:
                try:
                    artist.set_visible(was_visible)
                except Exception:
                    pass
        canvas = self.canvas
        for connection_id in tuple(self.connection_ids):
            try:
                if canvas is not None:
                    canvas.mpl_disconnect(connection_id)
            except Exception:
                pass
        self.connection_ids.clear()
        for widget, sequence, binding_id in tuple(self.tk_bindings):
            try:
                widget.unbind(sequence, binding_id)
            except Exception:
                pass
        self.tk_bindings.clear()
        toolbar = self.toolbar
        if toolbar is not None:
            try:
                cancel_callbacks = getattr(toolbar, "cancel_preview_callbacks", None)
                if cancel_callbacks is not None:
                    cancel_callbacks()
            except Exception:
                pass
            try:
                nav_stack = getattr(toolbar, "_nav_stack", None)
                if nav_stack is not None:
                    nav_stack.clear()
            except Exception:
                pass
            try:
                toolbar.destroy()
            except Exception:
                pass
        if canvas is not None:
            try:
                widget = canvas.get_tk_widget()
                widget.destroy()
            except Exception:
                pass
        container = self.container
        if container is not None:
            try:
                container.destroy()
            except Exception:
                pass
        figure = self.figure
        if figure is not None:
            try:
                figure.clear()
            except Exception:
                pass
        self.selection_targets.clear()
        self.selection_overlay.clear()
        self.after_ids.clear()
        self.home_xlim = None
        self.home_ylim = None
        self.content_viewport = None
        self.counts_text = None
        self.pan_pixels_per_data = None
        self.toolbar = None
        self.canvas = None
        self.ax = None
        self.figure = None
        self.owner = None
        self.container = None
        self.interaction = None
        self.disposed = True


__all__ = ["MainPreviewSurface", "PreviewTargetKey", "ViewLimits"]
