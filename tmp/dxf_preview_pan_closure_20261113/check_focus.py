"""Same existing GUI assertion, current and saved pre-pan DXF subsystem."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
results = []
case = 'test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_not_created_preview_matrix'
for label, module_root in (
    ('current', ROOT), ('pre-pan', ROOT/'tmp/dxf_preview_pan_baseline_20261110')):
    for repeat in range(1, 4):
        log = OUT/f'focus-{label}-{repeat}.log'
        code = (
            "import sys,unittest; "
            f"sys.path[:0]=[{str(ROOT/'tests')!r},{str(module_root)!r},{str(ROOT)!r}]; "
            "import dxf_import.dialog; print('DXF source:',dxf_import.dialog.__file__,flush=True); "
            f"result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName({case!r})); "
            "sys.exit(not result.wasSuccessful() or bool(result.skipped))"
        )
        with log.open('w',encoding='utf-8') as stream:
            result = subprocess.run([sys.executable,'-B','-X','utf8','-c',code],
                                    cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
        results.append({'version':label,'repeat':repeat,'exit_code':result.returncode,'log':log.name})
        (OUT/'focus-comparison.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        print(label,repeat,result.returncode,flush=True)
