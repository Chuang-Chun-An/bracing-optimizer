"""Native Canvas adapter for the shared non-interactive annotation layout."""

from __future__ import annotations

from bracing_optimizer.presentation.design_zone_annotations import (
    ANNOTATION_FONT_SIZE, annotation_fit_bounds, annotation_fit_drawable, layout_zone_annotations,
)

LAYER = "zone_annotations"
FONT = ("Arial", int(ANNOTATION_FONT_SIZE))
COLOR = "#455a64"


def _canvas_metrics(canvas):
    cache = {}
    def measure(text):
        if text not in cache:
            item = canvas.create_text(-10000, -10000, text=text, font=FONT, anchor="center")
            try:
                x0, y0, x1, y1 = canvas.bbox(item)
                cache[text] = (float(x1-x0), float(y1-y0))
            finally:
                canvas.delete(item)
        return cache[text]
    return measure


def _dpi(canvas):
    try:
        return float(canvas.winfo_fpixels("1i")) / 96.0
    except AttributeError:  # Lightweight Canvas test doubles have no native DPI.
        return 1.0


def _drawable(viewport):
    margin = viewport.margin
    return margin, margin, viewport.canvas_width-margin, viewport.canvas_height-margin


def fit_canvas_annotation_viewport(canvas, viewport, blocks, geometry_points):
    """Initial/full extent only: one extra fit, then the caller draws its scene."""
    if not blocks or not any(block.visible_points() for block in blocks):
        return
    drawable, dpi = _drawable(viewport), _dpi(canvas)
    measure = _canvas_metrics(canvas)
    fitting_drawable = annotation_fit_drawable(drawable, blocks, measure, dpi)
    layouts = layout_zone_annotations(blocks, transform=viewport.data_to_screen, drawable=fitting_drawable,
        measure_text=measure, geometry_points=geometry_points, dpi_scale=dpi)
    x0, x1, y0, y1 = viewport.view_bounds
    fitted = annotation_fit_bounds((x0, y0, x1, y1), drawable, layouts, dpi_scale=dpi, y_down=True)
    if fitted != (x0, y0, x1, y1):
        viewport.fit((fitted[0], fitted[2], fitted[1], fitted[3]))


def draw_canvas_zone_annotations(renderer, viewport, blocks):
    renderer.delete_layer(LAYER)
    if not blocks or not any(block.visible_points() for block in blocks):
        return ()
    canvas = renderer.canvas
    text_boxes, geometry_boxes, geometry_points = [], [], []
    for item in canvas.find_all():
        tags = canvas.gettags(item)
        if LAYER in tags or canvas.itemcget(item, "state") == "hidden":
            continue
        box = canvas.bbox(item)
        if box is None:
            continue
        if canvas.type(item) == "text":
            text_boxes.append(tuple(map(float, box)))
        elif any(tag in tags for tag in ("engineering_members", "source_geometry", "auxiliary_geometry")):
            geometry_boxes.append(tuple(map(float, box)))
            coordinates = canvas.coords(item)
            geometry_points.extend(viewport.screen_to_data((x, y)) for x, y in zip(coordinates[::2], coordinates[1::2]))
    dpi = _dpi(canvas)
    layouts = layout_zone_annotations(blocks, transform=viewport.data_to_screen, drawable=_drawable(viewport),
        measure_text=_canvas_metrics(canvas), geometry_points=geometry_points, text_obstacles=text_boxes,
        geometry_obstacles=geometry_boxes, dpi_scale=dpi)
    for layout in layouts:
        for start, end in layout.segments:
            renderer.create_line(LAYER, *start, *end, fill=COLOR, width=max(1., dpi))
        # Tk angles are counter-clockwise in a Y-down Canvas.
        renderer.create_text(LAYER, *layout.text_center, text=layout.text, angle=-layout.angle,
                             font=FONT, fill=COLOR, anchor="center")
    return layouts
