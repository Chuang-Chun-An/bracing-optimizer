"""Compare historical/native DXF pan redraws without modifying either version."""
import argparse
from contextlib import nullcontext
import hashlib
import inspect
import json
import logging
from pathlib import Path
import statistics
import sys
import time
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch

parser = argparse.ArgumentParser()
parser.add_argument('--version-root', type=Path, required=True)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--label', required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--bounds', type=Path, required=True)
parser.add_argument('--controlled', action='store_true')
parser.add_argument('--instrument', type=Path)
parser.add_argument('--cprofile', type=Path)
parser.add_argument('--experiments', type=Path)
args = parser.parse_args()
version_root = args.version_root.resolve()
sys.path.insert(0, str(version_root))
from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
import dxf_import.dialog as dialog_module

assert Path(dialog_module.__file__).resolve().is_relative_to(version_root)
logging.getLogger('ezdxf').setLevel(logging.ERROR)
root = tk.Tk()
root.withdraw()
errors = []
root.report_callback_exception = lambda *exc: errors.append(str(exc))
result = dict(label=args.label, source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
    python=sys.version, source_module=str(dialog_module.__file__), rounds=[])
instrumentation = None
if args.instrument:
    import importlib.util
    spec = importlib.util.spec_from_file_location('phase_instrumentation', args.instrument.resolve())
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    instrumentation = module.install(DXFImportDialog)

def drain():
    root.update()
    if errors:
        raise AssertionError(errors)

try:
    print(args.label, 'reading/recognizing', flush=True)
    setup = {}
    started = time.perf_counter()
    importer = DXFImporter(args.source).read()
    setup['read_dxf_ms'] = (time.perf_counter()-started)*1000
    roles = {layer: DXFImportDialog.USE_TO_ROLE[Y1A_LAYER_MAPPING[layer]]
             if layer in Y1A_LAYER_MAPPING else 'ignore' for layer in importer.layer_names}
    modern = 'support_design_version' in inspect.signature(DXFReviewWorkflow).parameters
    options = dict(support_design_enabled=True, support_design_version=2) if modern else {}
    started = time.perf_counter()
    workflow = DXFReviewWorkflow(importer, args.source, **options)
    setup['workflow_initialization_ms'] = (time.perf_counter()-started)*1000
    started = time.perf_counter()
    workflow.recognize(roles)
    setup['recognition_and_initial_settings_ms'] = (time.perf_counter()-started)*1000
    print(args.label, 'opening preview', flush=True)
    preference = args.output.with_suffix('.ui.json')
    with patch.object(DXFImportDialog, '_ui_state_path', return_value=preference):
        started = time.perf_counter()
        dialog = DXFImportDialog(root, args.source, initial_state=workflow.serialize_review_state(),
            initial_world_result=workflow.world_result, resume_review=True, **options)
        setup['dialog_construction_from_cached_result_ms'] = (time.perf_counter()-started)*1000
        started = time.perf_counter()
        drain()
        setup['initial_ui_restore_and_first_preview_flush_ms'] = (time.perf_counter()-started)*1000
        result['setup'] = setup
        dialog._open_preview_window()
        drain()
        dialog.preview_window.state('normal')
        dialog.preview_window.geometry('1100x800+80+80')
        drain()
        for _ in range(4):
            dx = 1000 - dialog.canvas.winfo_width()
            dy = 600 - dialog.canvas.winfo_height()
            if dx == 0 and dy == 0:
                break
            dialog.preview_window.geometry(f'{dialog.preview_window.winfo_width()+dx}x{dialog.preview_window.winfo_height()+dy}+80+80')
            drain()
        size = [dialog.canvas.winfo_width(), dialog.canvas.winfo_height()]
        assert size == [1000, 600], size
        result['canvas_size'] = size
        result['tk_patchlevel'] = root.tk.call('info', 'patchlevel')
        result['tk_scaling'] = root.tk.call('tk', 'scaling')
        result['roles'] = roles
        result['member_counts'] = {name: len(getattr(dialog.result, name))
            for name in ('walers', 'struts', 'braces', 'beams', 'columns', 'corner_braces')}
        if args.bounds.exists():
            baseline = tuple(json.loads(args.bounds.read_text())['bounds'])
        else:
            dialog._zoom_extents()
            drain()
            baseline = dialog.preview_view_bounds
            args.bounds.write_text(json.dumps(dict(bounds=baseline)), encoding='utf-8')
        result['bounds'] = baseline
        print(args.label, 'measuring', result['member_counts'], flush=True)
        variants = ('normal', 'without-zone-annotations') if modern else ('normal',)
        def rounds():
            if args.experiments:
                return
            if not args.controlled:
                yield from range(3)
                return
            print('READY', flush=True)
            for command in sys.stdin:
                if command.strip() == 'stop':
                    break
                yield int(command.strip())

        for round_index in rounds():
            dialog.preview_window.lift()
            drain()
            # Alternate current variants to reduce warm-up/order bias.
            for variant in variants if round_index % 2 == 0 else tuple(reversed(variants)):
                context = patch.object(dialog, '_rebuild_zone_annotation_layer', lambda: None) if variant != 'normal' else nullcontext()
                with context:
                    dialog.preview_view_bounds = baseline
                    dialog.preview_fit_all = False
                    dialog._draw_preview()
                    drain()
                    dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    # Warm the exact drawing path before collecting samples.
                    dialog._drag_canvas_pan(SimpleNamespace(x=208, y=203))
                    drain()
                    dialog._end_canvas_pan()
                    dialog.preview_view_bounds = baseline
                    dialog._draw_preview()
                    drain()
                    dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
                    samples = []
                    phases = []
                    rebuilds_before = dialog.performance_diagnostics.full_scene_rebuilds
                    for i in range(1, 13):
                        if instrumentation:
                            instrumentation.begin_frame()
                        started = time.perf_counter()
                        dialog._drag_canvas_pan(SimpleNamespace(x=200+i*8, y=200+i*3))
                        drain()
                        samples.append((time.perf_counter()-started)*1000)
                        if instrumentation:
                            phases.append(instrumentation.end_frame())
                    dialog._end_canvas_pan()
                    drain()
                    rebuilds = dialog.performance_diagnostics.full_scene_rebuilds - rebuilds_before
                    assert rebuilds == 12, rebuilds
                    entry = dict(round=round_index+1, variant=variant, samples_ms=samples,
                        median_ms=statistics.median(samples), max_ms=max(samples),
                        canvas_items=len(dialog.canvas.find_all()), full_scene_rebuilds=rebuilds)
                    if phases:
                        entry['phases'] = phases
                    result['rounds'].append(entry)
                    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
                    print(args.label, variant, round_index+1, 'median_ms', round(entry['median_ms'], 3),
                        'items', entry['canvas_items'], flush=True)
            if args.controlled:
                print('ROUND_DONE', flush=True)
        result['summary'] = {}
        for variant in variants:
            values = [value for entry in result['rounds'] if entry['variant'] == variant for value in entry['samples_ms']]
            if not values:
                continue
            result['summary'][variant] = dict(median_ms=statistics.median(values),
                p95_ms=sorted(values)[int(.95*(len(values)-1))], min_ms=min(values), max_ms=max(values), samples=len(values))
        result['callback_errors'] = errors
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(result['summary']), flush=True)
        if args.cprofile:
            import cProfile
            import pstats
            if instrumentation:
                instrumentation.restore()
            dialog.preview_view_bounds = baseline
            dialog._draw_preview()
            drain()
            dialog._start_canvas_pan(SimpleNamespace(x=200, y=200))
            profiler = cProfile.Profile()
            profiler.enable()
            for i in range(1, 4):
                dialog._drag_canvas_pan(SimpleNamespace(x=200+i*8, y=200+i*3))
                drain()
            profiler.disable()
            dialog._end_canvas_pan()
            profiler.dump_stats(str(args.cprofile))
            with args.cprofile.with_suffix('.profile.txt').open('w', encoding='utf-8') as stream:
                pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats('cumulative').print_stats(65)
                pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats('tottime').print_stats(50)
        if args.experiments:
            import importlib.util
            spec = importlib.util.spec_from_file_location('preview_experiments', args.experiments.resolve())
            experiment_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(experiment_module)
            experiment_module.run(dialog, drain, baseline, args.output.with_suffix('.experiments.json'))
finally:
    root.destroy()
