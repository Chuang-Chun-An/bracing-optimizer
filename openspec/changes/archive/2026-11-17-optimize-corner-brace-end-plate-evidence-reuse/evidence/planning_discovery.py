"""Read-only caller/input/return discovery; executes original predicates, no memo."""
from __future__ import annotations
import ast
from collections import Counter
import hashlib
import inspect
import json
import math
from pathlib import Path
import pickle
import random
import struct
import subprocess
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tmp/corner_brace_contour_investigation'))
from investigate import canonical,candidate_reference
import dxf_import.recognition as rec
import dxf_import.corner_brace_end_plate_ownership as own
import dxf_import.corner_brace_end_plate_geometry as geo

def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2),encoding='utf8')

def formal_manifest():
    names=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode('utf8').split('\0')
    skip=('tmp/','.archify/','openspec/changes/optimize-corner-brace-end-plate-evidence-reuse/')
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() if (ROOT/name).is_file() else None
            for name in names if name and not name.startswith(skip)}

def ordered_bits(first,second,precision):
    return struct.pack('>9d',precision,*first[0],*first[1],*second[0],*second[1])

before=formal_manifest();save('formal-before.json',before)
calls=[]
for path in (ROOT/'dxf_import').glob('*.py'):
    tree=ast.parse(path.read_text(encoding='utf8'))
    for function in ast.walk(tree):
        if isinstance(function,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for node in ast.walk(function):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='finite_junctions':
                    calls.append({'file':str(path.relative_to(ROOT)),'function':function.name,'line':node.lineno,
                                  'arguments':ast.unparse(node),'scope':'target A' if path.name=='corner_brace_end_plate_ownership.py' else 'unchanged'})
save('caller-map.json',{'direct_call_sites':calls,'predicate_source':inspect.getsource(geo.finite_junctions),
                       'helpers':{name:inspect.getsource(getattr(geo,name)) for name in ('point_on_segment','station','interpolate','distance')},
                       'actual_precision':geo.SOURCE_PRECISION_MM,'precision_bits':struct.pack('>d',geo.SOURCE_PRECISION_MM).hex(),
                       'ownership_alias_is_geometry_function':own.finite_junctions is geo.finite_junctions})

with (ROOT/'tmp/corner_brace_contour_investigation/Y05_3.root-inputs.pkl').open('rb') as f:roots=pickle.load(f)
rows=[]
for handle in ('1941','178D','19D4'):
    root=next(r for r in roots if r['handles']==[handle]);stats=Counter();exact=set();python_keys=set();callers=Counter()
    original=own.finite_junctions
    original_geometry=geo.finite_junctions
    caller_keys={}
    def observe(first,second):
        frame=sys._getframe(1)
        while frame.f_code.co_name.startswith('<') and frame.f_back is not None:frame=frame.f_back
        caller=Path(frame.f_code.co_filename).name+':'+frame.f_code.co_name
        stats['calls']+=1;callers[caller]+=1
        coordinates=(*first[0],*first[1],*second[0],*second[1])
        stats['all_float_tuple_inputs']+=int(type(first) is tuple and type(second) is tuple and
            all(type(p) is tuple for p in (*first,*second)) and all(type(v) is float and math.isfinite(v) for v in coordinates))
        stats['negative_zero_coordinates']+=sum(v==0.0 and math.copysign(1.0,v)<0 for v in coordinates)
        key=ordered_bits(first,second,geo.SOURCE_PRECISION_MM)
        exact.add(key);caller_keys.setdefault(caller,set()).add(key);python_keys.add((first,second))
        result=original(first,second)
        stats['empty_returns']+=int(not result)
        stats['deep_immutable_float_returns']+=int(type(result) is tuple and all(type(p) is tuple and all(type(v) is float for v in p) for p in result))
        return result
    own._classify_cached.cache_clear();own.finite_junctions=observe;geo.finite_junctions=observe
    group,tolerances,kwargs=root['args'];start=time.perf_counter()
    try:result=rec._corner_brace_candidates_from_group(group,tolerances,**kwargs)
    finally:
        elapsed=time.perf_counter()-start;own.finite_junctions=original;geo.finite_junctions=original_geometry
    ownership=result[0][0].corner_brace_end_plate_ownership if result[0] else None
    row={'root':handle,'stats':dict(stats),'callers':dict(callers),'binary64_unique_keys':len(exact),
         'binary64_unique_keys_by_caller':{k:len(v) for k,v in caller_keys.items()},
         'previous_style_python_unique_keys':len(python_keys),'exact_repeats':stats['calls']-len(exact),
         'wall_with_observer_seconds':elapsed,'candidate_reference_equal':candidate_reference(result)==root['expected'],
         'ownership_reference_equal':canonical(ownership)==canonical(root['assessment'])}
    rows.append(row);save('exact-input-census.json',rows)
    print('PLANNING CENSUS',handle,stats['calls'],len(exact),row['candidate_reference_equal'],flush=True)

# Black-box observations only: not a cache, not a production/test modification.
line=((0.0,0.0),(1.0,1.0));other=((0.0,1.0),(1.0,0.0))
variants={'base':(line,other),'swap_arguments':(other,line),'reverse_first':(line[::-1],other),
          'negative_zero':(((-0.0,0.0),(1.0,1.0)),other),
          'one_ulp':(((math.nextafter(0.0,1.0),0.0),(1.0,1.0)),other)}
key_observations={name:ordered_bits(a,b,geo.SOURCE_PRECISION_MM).hex() for name,(a,b) in variants.items()}
observations={'keys':key_observations,'all_variant_keys_distinct':len(set(key_observations.values()))==len(variants),
              'precision_change_is_distinct':ordered_bits(line,other,geo.SOURCE_PRECISION_MM)!=ordered_bits(line,other,math.nextafter(geo.SOURCE_PRECISION_MM,math.inf)),
              'float_input_result':canonical(geo.finite_junctions(line,other)),
              'int_endpoint_result':canonical(geo.finite_junctions(((0,0),(1,0)),((0,0),(0,1)))),
              'empty_result':canonical(geo.finite_junctions(((0.0,0.0),(1.0,0.0)),((0.0,2.0),(1.0,2.0))))}
try:geo.finite_junctions(([0.0,0.0],[1.0,1.0]),other)
except Exception as exc:observations['unsupported_mutable_input_exception']={'type':type(exc).__name__,'message':str(exc)}
save('key-return-observations.json',observations)
after=formal_manifest();changed=[k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)]
save('planning-readonly-verification.json',{'files_checked':len(before),'changed':sorted(changed),'identical':not changed,
                                        'memo_implemented':False,'production_modified':False,'all_original_calls_executed':True})
print('READ ONLY',len(before),'changed',changed,flush=True)
