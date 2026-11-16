"""Reuse the planning observation protocol without overwriting its evidence."""
from pathlib import Path
import importlib.util
import sys

original = Path(__file__).resolve().parents[1] / 'probe.py'
label = sys.argv[1]
output = Path(__file__).parent / label
output.mkdir(exist_ok=True)
source = original.read_text(encoding='utf8').replace(
    'OUT = Path(__file__).parent', f'OUT = Path({str(output)!r})')
if label == 'before-paired':
    sys.path.insert(0, str(original.parents[4]))
    import dxf_import
    baseline = Path(__file__).parent/'before/dxf_import/dialog.py'
    spec = importlib.util.spec_from_file_location('dxf_import.dialog', baseline)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    dxf_import.dialog = module
source = source.replace("    report['samples'].append(row)", """    from tools.dxf_preview_pan_prepared_probe import NormalReference
    reference = NormalReference(d, root)
    try:
        reference.compare()
        row['normal_reference_equal'] = True
    finally:
        reference.close()
    report['samples'].append(row)""")
exec(compile(source, str(original), 'exec'), {'__file__': str(original), '__name__': '__main__'})
