"""Capture the unfiltered unittest discovery run without PowerShell stderr rewriting."""
import contextlib
import json
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
started = time.monotonic()
with Path('tmp/zone-waler-full.log').open('w', encoding='utf-8', buffering=1) as stream:
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        suite = unittest.defaultTestLoader.discover('tests')
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
summary = dict(tests=result.testsRun, seconds=time.monotonic()-started,
               failures=[(str(test), error) for test, error in result.failures],
               errors=[(str(test), error) for test, error in result.errors],
               skipped=[(str(test), reason) for test, reason in result.skipped])
Path('tmp/zone-waler-full-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({key: len(value) if isinstance(value, list) else value for key,value in summary.items()}))
sys.exit(not result.wasSuccessful())
