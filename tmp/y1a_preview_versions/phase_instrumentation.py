"""In-memory statement grouping, preserving original order and return semantics."""
import ast
from collections import defaultdict
from contextlib import contextmanager
import inspect
import time
import textwrap


class Recorder:
    def __init__(self):
        self.active = False
        self.stack = []
        self.values = {}
        self.originals = []

    def replace(self, owner, name, replacement):
        self.originals.append((owner, name, getattr(owner, name)))
        setattr(owner, name, replacement)

    def restore(self):
        for owner, name, original in reversed(self.originals):
            setattr(owner, name, original)

    def begin_frame(self):
        self.values = defaultdict(lambda: [0., 0., 0., 0., 0])
        self.stack = []
        self.active = True
        self.started = time.perf_counter(), time.process_time()

    def end_frame(self):
        wall = (time.perf_counter()-self.started[0])*1000
        cpu = (time.process_time()-self.started[1])*1000
        self.active = False
        assert not self.stack
        phases = {key: dict(wall_ms=v[0]*1000, self_wall_ms=v[1]*1000,
                           cpu_ms=v[2]*1000, self_cpu_ms=v[3]*1000, calls=v[4])
                  for key, v in self.values.items()}
        top = sum(v['self_wall_ms'] for v in phases.values())
        phases['frame.other_event_dispatch_and_tk_paint'] = dict(wall_ms=wall-top, self_wall_ms=wall-top)
        return dict(wall_ms=wall, cpu_ms=cpu, phases=phases)

    @contextmanager
    def span(self, name):
        if not self.active:
            yield
            return
        started, cpu_started = time.perf_counter(), time.process_time()
        children = [0., 0.]
        self.stack.append(children)
        try:
            yield
        finally:
            elapsed, cpu = time.perf_counter()-started, time.process_time()-cpu_started
            self.stack.pop()
            value = self.values[name]
            value[0] += elapsed
            value[1] += elapsed-children[0]
            value[2] += cpu
            value[3] += cpu-children[1]
            value[4] += 1
            if self.stack:
                self.stack[-1][0] += elapsed
                self.stack[-1][1] += cpu


def calls(statement):
    return {node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id
            for node in ast.walk(statement) if isinstance(node, ast.Call)
            and isinstance(node.func, (ast.Attribute, ast.Name))}


def assignments(statement):
    if isinstance(statement, (ast.Assign, ast.AnnAssign)):
        targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
        return {node.id if isinstance(node, ast.Name) else node.attr
                for target in targets for node in ast.walk(target)
                if isinstance(node, (ast.Name, ast.Attribute))}
    return set()


def instrument(function, recorder, classifier, initial):
    tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
    definition = tree.body[0]
    groups = []
    current = initial
    for statement in definition.body:
        current = classifier(statement, current)
        if not groups or groups[-1][0] != current:
            groups.append((current, []))
        groups[-1][1].append(statement)
    definition.body = [ast.With(items=[ast.withitem(
        context_expr=ast.Call(func=ast.Name(id='_phase_span', ctx=ast.Load()),
                              args=[ast.Constant(value=name)], keywords=[]))], body=body)
                       for name, body in groups]
    ast.fix_missing_locations(tree)
    namespace = {**function.__globals__, '_phase_span': recorder.span}
    exec(compile(tree, function.__code__.co_filename, 'exec'), namespace)
    return namespace[function.__name__]


def scene_classifier(statement, current):
    names, assigned = calls(statement), assignments(statement)
    if 'member_styles' in assigned:
        return 'scene.source_and_visibility_inputs'
    if 'all_points' in assigned:
        return 'scene.geometry_and_focus_points'
    if 'width' in assigned and 'height' in assigned:
        return 'scene.bounds_scale_and_viewport'
    if 'preview_transform' in assigned and isinstance(statement, ast.Assign) and not isinstance(statement.value, ast.Constant):
        return 'scene.bounds_scale_and_viewport'
    stages = {
        '_draw_source_geometry_layer': 'scene.source_geometry',
        '_draw_source_text_layer': 'scene.source_text',
        '_draw_engineering_members': 'scene.engineering_members',
        '_rebuild_candidate_overlay': 'scene.candidates_selection_and_tools',
        '_draw_coordinate_axis_layer': 'scene.coordinate_axis',
        '_update_source_layer_visibility': 'scene.apply_source_visibility',
        '_rebuild_zone_annotation_layer': 'scene.zone_annotations',
        '_rebuild_error_source_hit_index': 'scene.error_hit_index',
        'tag_raise': 'scene.finalize',
    }
    for name, label in stages.items():
        if name in names:
            return label
    return current


def annotation_classifier(statement, current):
    names, assigned = calls(statement), assignments(statement)
    if isinstance(statement, ast.For) and 'find_all' in names:
        return 'zone.scan_canvas_obstacles'
    if 'dpi' in assigned:
        return 'zone.dpi_and_metrics_setup'
    if 'layouts' in assigned:
        return 'zone.layout'
    if isinstance(statement, ast.For) and 'create_line' in names:
        return 'zone.draw'
    return current


def install(dialog_class):
    recorder = Recorder()
    recorder.replace(dialog_class, '_rebuild_preview_scene', instrument(dialog_class._rebuild_preview_scene,
        recorder, scene_classifier, 'scene.clear_and_initialize'))
    for name, label in (('_drag_canvas_pan', 'navigation'),
                        ('_zone_annotation_world_blocks', 'zone.world_facts_and_blocks')):
        if not hasattr(dialog_class, name):
            continue
        original = getattr(dialog_class, name)
        def wrapped(self, *args, _original=original, _label=label, **kwargs):
            with recorder.span(_label):
                return _original(self, *args, **kwargs)
        recorder.replace(dialog_class, name, wrapped)
    if hasattr(dialog_class, '_rebuild_zone_annotation_layer'):
        import dxf_import.zone_annotation_rendering as adapter
        recorder.replace(adapter, 'draw_canvas_zone_annotations', instrument(adapter.draw_canvas_zone_annotations,
            recorder, annotation_classifier, 'zone.initialize'))
    return recorder
