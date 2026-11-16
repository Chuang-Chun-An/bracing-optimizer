"""Y1A filter-intent -> same press -> prepared pan -> release, by stage."""
from pathlib import Path

original = Path(__file__).resolve().parents[1]/'probe.py'
out = Path(__file__).parent/'pan-after'
out.mkdir(exist_ok=True)
source = original.read_text(encoding='utf8').replace(
    'OUT = Path(__file__).parent', f'OUT = Path({str(out)!r})')
function = '''
def pan_sequence(context, kind, intent):
    from types import SimpleNamespace as Event
    from tools.dxf_preview_pan_prepared_probe import NormalReference
    before = signature()
    stages = []
    def stage(name, action, pump=True):
        full = d.performance_diagnostics.full_scene_rebuilds
        start = time.perf_counter()
        action()
        handler_end = time.perf_counter()
        if pump:
            drain()
        end = time.perf_counter()
        stages.append(dict(name=name, handler_ms=(handler_end-start)*1000,
            tk_drain_ms=(end-handler_end)*1000, total_ms=(end-start)*1000,
            full=d.performance_diagnostics.full_scene_rebuilds-full))
    stage('filter_intent', intent, False)
    stage('press_adopts_filter_full', lambda:d._start_canvas_pan(Event(x=500,y=300)))
    stage('first_pan', lambda:d._drag_canvas_pan(Event(x=502,y=301)))
    stage('sustained', lambda:d._drag_canvas_pan(Event(x=504,y=302)))
    reference = NormalReference(d, root)
    try:
        reference.compare()
        stage('release', lambda:d._end_canvas_pan(Event(x=504,y=302)))
        reference.compare()
        stage('duplicate_release', lambda:d._end_canvas_pan(Event(x=504,y=302)))
    finally:
        reference.close()
    assert [x['full'] for x in stages] == [0,1,0,0,1,0], stages
    assert before['selection'] == signature()['selection']
    assert before['formal'] == signature()['formal']
    report.setdefault('pan_samples',[]).append(dict(context=context, kind=kind,
        stages=stages, normal_reference_equal=True, selection_and_formal_equal=True))

'''
source = source.replace('try:\n    source = next', function+'try:\n    source = next', 1)
start = source.index('        for diagnostic in (False, True):')
end = source.index('finally:\n    if d is not None:', start)
source = source[:start]+'''        for context in ('no_focus','pending_tool'):
            prepare(context)
            def role_intent():
                d.role_visibility_vars['strut'].set(False)
                d._on_preview_visibility_changed()
            pan_sequence(context, 'role', role_intent)
            prepare(context)
            pan_sequence(context, 'elevation', lambda:d._set_preview_elevation_filter(choice))
'''+source[end:]
exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
