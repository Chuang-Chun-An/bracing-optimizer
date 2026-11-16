"""Standalone Canvas ablations: identify native costs, never product options."""
from __future__ import annotations

from collections import Counter
import copy
import statistics
import time
from typing import Any, Callable

try:
    from .dxf_preview_pan_measurements import native_scene, assert_scene_equal, hit_records, assert_hits_equal
except ImportError:  # Direct benchmark script execution.
    from dxf_preview_pan_measurements import native_scene, assert_scene_equal, hit_records, assert_hits_equal


def native_content_probe(dialog: Any, root: Any, drain: Callable, clock: Callable,
                         *, rounds: int = 3, steps: int = 21) -> dict:
    """Alter ONLY disposable clones, retain source Dialog and hits unchanged.

    Omitted items / solid dashes intentionally change visible content. These
    controls cannot prove a product speedup or satisfy renderer equivalence.
    Full clone is the exact visible native scene; other clones are exact selected
    subsequences (solid_lines changes only the explicit dash option).
    """
    import tkinter as tk

    reference, original_hits = native_scene(dialog.canvas), hit_records(dialog)
    width, height = dialog.canvas.winfo_width(), dialog.canvas.winfo_height()
    modes = ('full', 'no_text', 'only_text', 'no_rotated_text',
             'only_rotated_text', 'solid_lines', 'empty')
    rows = []
    for repeat in range(rounds):
        for mode in (modes if repeat % 2 == 0 else tuple(reversed(modes))):
            selected = []
            for kind, coords, options in copy.deepcopy(reference):
                text = kind == 'text'
                rotated = text and abs(float(options.get('angle', 0))) % 360 > 1e-9
                if (mode == 'empty' or mode == 'no_text' and text
                        or mode == 'only_text' and not text
                        or mode == 'no_rotated_text' and rotated
                        or mode == 'only_rotated_text' and not rotated):
                    continue
                if mode == 'solid_lines' and kind == 'line':
                    options['dash'] = ''
                selected.append((kind, coords, options))
            window = tk.Toplevel(root)
            window.title('DXF native content diagnostic: '+mode)
            parent = tk.Frame(window, cursor='crosshair')
            parent.pack()
            canvas = tk.Canvas(parent, width=width-2, height=height-2, background='white',
                               highlightthickness=1, highlightbackground='#999', cursor='')
            canvas.pack()
            try:
                for kind, coords, options in selected:
                    getattr(canvas, 'create_'+kind)(*coords, **options)
                drain()
                assert (canvas.winfo_width(), canvas.winfo_height()) == (width, height)
                assert_scene_equal(native_scene(canvas), selected)
                samples = []
                total_dx = total_dy = 0
                for i in range(steps):
                    time.sleep(1/60)
                    dx, dy = (2, 1) if i % 2 == 0 else (-2, -1)
                    move = clock(lambda: canvas.move('!coordinate_axis', dx, dy))
                    idle = clock(root.update_idletasks)
                    rest = clock(drain)
                    samples.append(dict(move=move, idle=idle, rest=rest))
                    total_dx += dx
                    total_dy += dy
                expected = []
                for kind, coords, options in selected:
                    points = coords if 'coordinate_axis' in options['tags'] else tuple(
                        value+(total_dx if index % 2 == 0 else total_dy)
                        for index, value in enumerate(coords))
                    expected.append((kind, points, options))
                assert_scene_equal(native_scene(canvas), expected)
                # Full invalidation, with no movement: unchanged Canvas cursor
                # configuration is the same diagnostic trigger as the prior probe.
                invalidations = []
                for _ in range(steps):
                    time.sleep(1/60)
                    configure = clock(lambda: canvas.configure(cursor='crosshair'))
                    idle = clock(root.update_idletasks)
                    rest = clock(drain)
                    invalidations.append(dict(configure=configure, idle=idle, rest=rest))
                assert_scene_equal(native_scene(canvas), expected)
                row = dict(mode=mode, round=repeat+1, items=len(selected),
                    kinds=dict(Counter(kind for kind, _, _ in selected)),
                    samples=samples, invalidations=invalidations,
                    clone_scene_equal=True,
                    eligible_product_candidate=(mode == 'full'))
                rows.append(row)
                print('native content', repeat+1, mode, 'items', len(selected), 'move idle',
                      round(statistics.median(s['idle']['wall_ms'] for s in samples[1:]), 3),
                      'invalidate idle', round(statistics.median(
                          s['idle']['wall_ms'] for s in invalidations[1:]), 3), flush=True)
            finally:
                window.destroy()
                drain()
    assert_scene_equal(native_scene(dialog.canvas), reference)
    assert_hits_equal(hit_records(dialog), original_hits)
    return dict(rows=rows, source_scene_equal=True, source_hits_equal=True,
        reference_items=len(reference), kinds=dict(Counter(kind for kind, _, _ in reference)),
        rotated_texts=sum(kind == 'text' and abs(float(opts.get('angle', 0))) % 360 > 1e-9
                          for kind, _, opts in reference),
        dashed_lines=sum(kind == 'line' and bool(opts.get('dash')) for kind, _, opts in reference),
        limitation='Content/style ablations are diagnostic controls, not eligible product implementations.')
