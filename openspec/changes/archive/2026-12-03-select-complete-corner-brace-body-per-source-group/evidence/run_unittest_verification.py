"""Run real repository unittest cases with a working desktop and durable logs."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import tkinter as tk
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent / 'tests'


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.cases.append({'test': test.id(), 'result': 'passed'})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.append({'test': test.id(), 'result': 'failure',
                           'traceback': self._exc_info_to_string(err, test)})

    def addError(self, test, err):
        super().addError(test, err)
        self.cases.append({'test': test.id(), 'result': 'error',
                           'traceback': self._exc_info_to_string(err, test)})

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.cases.append({'test': test.id(), 'result': 'skipped', 'reason': reason})

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.cases.append({'test': test.id(), 'result': 'expected_failure'})

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.cases.append({'test': test.id(), 'result': 'unexpected_success'})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.cases.append({'test': test.id(), 'subtest': subtest.id(),
                               'result': ('failure' if issubclass(err[0], test.failureException)
                                          else 'error'),
                               'traceback': self._exc_info_to_string(err, test)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('label')
    parser.add_argument('modules', nargs='*')
    parser.add_argument('--discover', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.withdraw()
    root.update()
    gui = {'root_created_updated_destroyed': True,
           'tcl': root.tk.call('info', 'patchlevel'),
           'tk': root.tk.call('package', 'require', 'Tk'),
           'windowing_system': root.tk.call('tk', 'windowingsystem')}
    root.destroy()
    suite = (unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
             if args.discover else unittest.defaultTestLoader.loadTestsFromNames(args.modules))
    started = time.perf_counter()
    with (OUT / f'{args.label}.txt').open('w', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2,
                                        resultclass=RecordedResult).run(suite)
    outcomes = {}
    priorities = {'passed': 0, 'skipped': 1, 'expected_failure': 2,
                  'unexpected_success': 3, 'failure': 4, 'error': 5}
    for row in result.cases:
        parent = row['test']
        if parent not in outcomes or priorities[row['result']] > priorities[outcomes[parent]]:
            outcomes[parent] = row['result']
    summary = {'captured_utc': datetime.now(timezone.utc).isoformat(),
               'command': subprocess.list2cmdline([sys.executable, *sys.argv]),
               'python': sys.executable, 'python_version': sys.version,
               'platform': platform.platform(), 'gui': gui,
               'environment': {name: os.environ.get(name) for name in
                   ('TCL_LIBRARY', 'TK_LIBRARY', 'VIRTUAL_ENV', 'PYTHONPATH', 'DISPLAY', 'SESSIONNAME')},
               'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                                    text=True).strip(),
               'tests_run': result.testsRun, 'result_counts': dict(Counter(outcomes.values())),
               'counting_note': 'Subtest failure blocks share their parent case; setup/teardown error holders are explicit blocks and need not add to testsRun.',
               'failure_blocks': len(result.failures), 'error_blocks': len(result.errors),
               'skipped': len(result.skipped), 'successful': result.wasSuccessful(),
               'elapsed_seconds': time.perf_counter() - started,
               'cases': result.cases}
    (OUT / f'{args.label}-summary.json').write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({key: value for key, value in summary.items() if key != 'cases'}), flush=True)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
