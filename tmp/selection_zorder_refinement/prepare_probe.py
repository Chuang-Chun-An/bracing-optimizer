"""Derive a disposable paired probe from the preserved attribution harness."""
from pathlib import Path
import ast

root = Path(__file__).resolve().parents[2]
out = Path(__file__).parent
source = (root/'tmp/selection_attribution/probe.py').read_text(encoding='utf-8')
source = source.replace("BASE = ROOT / 'tmp/reduce_dxf_preview_selection_b2'", "BASE = Path(__file__).parent")
source = source.replace("seed=OUT/'recognized-input.pickle'", "seed=ROOT/'tmp/selection_attribution/recognized-input.pickle'")
source = source.replace("count=15 if mode=='low' else 3", "count=10 if mode=='refine' else 3")
source = source.replace("(10 if mode=='low' else 3)", "(10 if mode=='refine' else 3)")
source = source.replace("full=d.performance_diagnostics.full_scene_rebuilds\n    profile=", "native_before=set(d.canvas.find_all())\n    full=d.performance_diagnostics.full_scene_rebuilds\n    counts={}\n    profile=")
needle = "    with ExitStack() as stack:\n        if ablation=='resource':"
replacement = '''    with ExitStack() as stack:
        def counted(label, fn):
            def call(*args, **kwargs):
                counts[label]=counts.get(label,0)+1
                return fn(*args, **kwargs)
            return call
        for method,label in (('_restore_preview_layer_order','restore'),
                             ('_draw_engineering_members','member_hits'),
                             ('_rebuild_candidate_overlay','candidate_hits'),
                             ('_rebuild_error_source_hit_index','error_hits')):
            stack.enter_context(patch.object(d,method,counted(label,getattr(d,method))))
        for method in ('tag_raise','delete','create_line','create_oval','create_text','create_rectangle'):
            stack.enter_context(patch.object(d.canvas,method,counted(method,getattr(d.canvas,method))))
        if ablation=='resource':'''
assert needle in source
source = source.replace(needle,replacement)
source = source.replace("row=dict(kind=kind,index=index,ablation=ablation,initial=initial,final=after,", "row=dict(kind=kind,index=index,ablation=ablation,initial=initial,final=after,counts=counts,\n             native_created=sum(counts.get('create_'+t,0) for t in ('line','oval','text','rectangle')),\n             native_deleted=len(native_before-set(d.canvas.find_all())),native_ids_preserved=native_before==set(d.canvas.find_all()),")
# All reference comparisons occur after wrappers are removed. No ablation is run.
ast.parse(source)
(out/'probe.py').write_text(source,encoding='utf-8')
driver=(root/'tmp/selection_attribution/run.py').read_text(encoding='utf-8')
driver=driver.replace("(v,'low',str(i))", "(v,'refine',str(i))")
driver=driver.replace("jobs += [('before','profile','final'),('after','profile','final'),('after','ablation','final')]", '')
ast.parse(driver)
(out/'run.py').write_text(driver,encoding='utf-8')
regression=(root/'tmp/reduce_dxf_preview_selection_b2/final_regression.py').read_text(encoding='utf-8')
regression=regression.replace("started=time.perf_counter();result=unittest.TextTestRunner(verbosity=1,resultclass=Result).run(suite)",
    "started=time.perf_counter()\nwith (Path(__file__).parent/'regression.log').open('w',encoding='utf-8') as log:\n result=unittest.TextTestRunner(stream=log,verbosity=2,resultclass=Result).run(suite)")
(out/'regression.py').write_text(regression,encoding='utf-8')
print('Prepared separate pre-refinement snapshots, paired probe and regression driver.')
