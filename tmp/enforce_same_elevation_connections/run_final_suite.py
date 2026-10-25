"""Run the README discovery contract with a UTF-8 log and exact result counts."""
from contextlib import redirect_stderr, redirect_stdout
import json
from pathlib import Path
import sys
import time
import unittest

root = Path('tmp/enforce_same_elevation_connections')
started = time.perf_counter()
with (root/'full-regression-final.log').open('w',encoding='utf-8',buffering=1) as stream:
    with redirect_stderr(stream), redirect_stdout(stream):
        suite = unittest.defaultTestLoader.discover('tests')
        result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report = {
    'command':'python -B -m unittest discover -s tests -v (equivalent loader/runner; UTF-8 capture)',
    'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
    'skipped':len(result.skipped),'expected_failures':len(result.expectedFailures),
    'unexpected_successes':len(result.unexpectedSuccesses),'seconds':time.perf_counter()-started,
    'failure_details':[{'test':test.id(),'traceback':detail} for test,detail in result.failures],
    'error_details':[{'test':test.id(),'traceback':detail} for test,detail in result.errors],
}
report['passed'] = report['tests'] - sum(report[key] for key in ('failures','errors','skipped','expected_failures','unexpected_successes'))
(root/'full-regression-final.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({key:value for key,value in report.items() if not key.endswith('_details')}),flush=True)
sys.exit(0 if result.wasSuccessful() else 1)
