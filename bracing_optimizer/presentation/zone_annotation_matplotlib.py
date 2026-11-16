"""Matplotlib display artist for fixed world-space design-zone blocks."""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from matplotlib.artist import Artist
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.transforms import Bbox, IdentityTransform

from .design_zone_annotations import (
    ANNOTATION_FONT_SIZE, ZoneAnnotationLayout, ZoneDisplayBlock,
    annotation_fit_bounds, annotation_fit_drawable, build_zone_blocks, layout_zone_annotations,
)
from bracing_optimizer.application.design_zone_annotation_projection import Point, ZoneGeometryFact

if TYPE_CHECKING:
    from matplotlib.backend_bases import RendererBase
    from .main_preview_surface import MainPreviewSurface

COLOR = "#455a64"


class ZoneAnnotationArtist(Artist):
    """Re-layout on native draw, including Home/zoom/export, without UI callbacks."""

    def __init__(self, surface: MainPreviewSurface, blocks: Iterable[ZoneDisplayBlock],
                 geometry_points: Iterable[Point]) -> None:
        super().__init__()
        self.surface = surface
        self.blocks = tuple(blocks)
        self.geometry_points = tuple(geometry_points)
        self.layouts = ()
        self.drawn_artists = ()
        self.set_zorder(4)
        self.set_label("_zone_annotations")

    def compute_layout(self, renderer: RendererBase, *, reserve_space: bool = False) -> tuple[ZoneAnnotationLayout, ...]:
        ax = self.axes
        font = FontProperties(size=ANNOTATION_FONT_SIZE)
        def measure(text):
            width, height, descent = renderer.get_text_width_height_descent(text, font, ismath=False)
            return width, height + descent
        obstacles = [tuple(text.get_window_extent(renderer).extents) for text in ax.texts if text.get_visible()]
        legend = ax.get_legend()
        if legend is not None and legend.get_visible():
            obstacles.append(tuple(legend.get_window_extent(renderer).extents))
        geometry_obstacles = [tuple(line.get_window_extent(renderer).extents) for line in ax.lines if line.get_visible()]
        dpi_scale = renderer.points_to_pixels(72.) / 96.
        drawable = tuple(ax.bbox.extents)
        if reserve_space:
            drawable = annotation_fit_drawable(drawable, self.blocks, measure, dpi_scale)
        return layout_zone_annotations(self.blocks, transform=lambda p: tuple(ax.transData.transform(p)),
            drawable=drawable, measure_text=measure, geometry_points=self.geometry_points,
            text_obstacles=obstacles, geometry_obstacles=geometry_obstacles,
            dpi_scale=dpi_scale)

    def draw(self, renderer: RendererBase) -> None:
        if not self.get_visible() or self.surface is None or self.surface.disposed or self.axes is None:
            return
        self.layouts = self.compute_layout(renderer)
        artists = []
        for layout in self.layouts:
            for start, end in layout.segments:
                artists.append(Line2D((start[0], end[0]), (start[1], end[1]), color=COLOR,
                                      linewidth=.8, transform=IdentityTransform()))
            artists.append(Text(*layout.text_center, layout.text, fontsize=ANNOTATION_FONT_SIZE, color=COLOR,
                                ha="center", va="center", rotation=layout.angle, rotation_mode="anchor",
                                transform=IdentityTransform()))
        for artist in artists:
            artist.set_figure(self.figure)
            artist.set_clip_box(self.axes.bbox)
            artist.set_clip_on(True)
            artist.set_gid("zone-annotation")
            artist.draw(renderer)
        self.drawn_artists = tuple(artists)
        self.stale = False

    def get_children(self) -> list[Artist]:
        return list(self.drawn_artists)

    def contains(self, mouseevent: object) -> tuple[bool, dict]:
        return False, {}

    def get_window_extent(self, renderer: RendererBase | None = None) -> Bbox:
        return Bbox.union([Bbox.from_extents(*layout.bounds) for layout in self.layouts]) if self.layouts else Bbox.null()

    def dispose(self) -> None:
        self.surface = None
        self.blocks = ()
        self.layouts = ()
        self.drawn_artists = ()


def install_main_zone_annotations(surface: MainPreviewSurface, facts: Iterable[ZoneGeometryFact],
                                  geometry_points: Iterable[Point], *, fit: bool) -> None:
    previous = surface.zone_annotation_artist
    if previous is not None:
        previous.dispose()
        if previous in surface.ax.get_children():
            previous.remove()
    surface.zone_annotation_artist = None
    blocks = build_zone_blocks(facts)
    if not blocks or not any(block.visible_points() for block in blocks):
        return
    artist = ZoneAnnotationArtist(surface, blocks, geometry_points)
    surface.ax.add_artist(artist)
    surface.zone_annotation_artist = artist
    if fit:
        # First draw finalizes native text metrics, legend and equal-aspect axes.
        surface.canvas.draw()
        ax = surface.ax
        base = (*ax.get_xlim(), *ax.get_ylim())
        fitting_layouts = artist.compute_layout(surface.canvas.get_renderer(), reserve_space=True)
        fitted = annotation_fit_bounds((base[0], base[2], base[1], base[3]), tuple(ax.bbox.extents), fitting_layouts,
            dpi_scale=surface.figure.dpi / 96.)
        content = ((fitted[0], fitted[2]), (fitted[1], fitted[3]))
        home = surface.aspect_fit_viewport(content)
        surface.content_viewport = content
        surface.set_home(home)
        ax.set_xlim(home[0])
        ax.set_ylim(home[1])
