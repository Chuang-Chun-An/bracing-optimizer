"""Original final suite plus read-only foreground ownership observations.

No product/test mutation, focus correction, waiting, event pumping or exception
waiver is installed. The original foreground value and assertions are preserved.
"""
from pathlib import Path
import ast
import ctypes
from ctypes import wintypes
import faulthandler
import hashlib
import json
import os
import sys
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
sys.path[:0] = [str(ROOT/'tests'), str(ROOT)]
original_runner = ROOT/'tmp/dxf_preview_pan_closure_20261113/run_checks.py'
tree = ast.parse(original_runner.read_text(encoding='utf-8'))
groups = next(ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and any(
                  isinstance(target, ast.Name) and target.id == 'GROUPS' for target in node.targets))
modules = groups['final']
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
layout = sys.modules['test_dxf_review_layout']
cls = layout.DxfMemberSelectionFocusGuiTests
original_foreground = cls.foreground_window
user32 = ctypes.windll.user32
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND

def window_info(handle):
    pid = wintypes.DWORD()
    thread = user32.GetWindowThreadProcessId(handle, ctypes.byref(pid)) if handle else 0
    return {'hwnd': handle, 'pid': pid.value, 'thread': thread, 'test_process': pid.value == os.getpid()}

with (OUT/'foreground-observations.jsonl').open('w', encoding='utf-8') as observations:
    def observed_foreground():
        handle = original_foreground()
        caller = sys._getframe(1)
        values = caller.f_locals
        case = values.get('self')
        row = {'time_ns': time.perf_counter_ns(), 'case': case.id() if case is not None else None,
               'state': values.get('state'), 'action': values.get('action'),
               'foreground': window_info(handle), 'owned_windows': {}}
        if case is not None:
            dialog = getattr(case, 'dialog', None)
            for label, widget in (('root', getattr(case, 'root', None)),
                                  ('review', getattr(dialog, 'window', None)),
                                  ('preview', getattr(dialog, 'preview_window', None))):
                if widget is not None:
                    try:
                        hwnd = user32.GetAncestor(widget.winfo_id(), 2)  # GA_ROOT; query only.
                        row['owned_windows'][label] = window_info(hwnd)
                    except Exception as error:
                        row['owned_windows'][label] = {'query_error': str(error)}
        observations.write(json.dumps(row, ensure_ascii=False)+'\n')
        observations.flush()
        return handle

    started = time.perf_counter()
    with (OUT/'final-foreground.log').open('w', encoding='utf-8') as stream:
        faulthandler.enable(file=stream)  # Fatal reporting only; no timed dump.
        with patch.object(cls, 'foreground_window', staticmethod(observed_foreground)):
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    data = {'modules': modules, 'run': result.testsRun,
            'failures': [(str(test), trace) for test, trace in result.failures],
            'errors': [(str(test), trace) for test, trace in result.errors],
            'skipped': [(str(test), reason) for test, reason in result.skipped],
            'seconds': time.perf_counter()-started, 'foreground_observation_only': True,
            'timed_thread_dump': False,
            'test_hashes': {name: hashlib.sha256((ROOT/'tests'/f'{name}.py').read_bytes()).hexdigest()
                            for name in modules}}
(OUT/'final-foreground.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: data[k] for k in ('run', 'seconds')}, ensure_ascii=False))
print('failures',len(result.failures),'errors',len(result.errors),'skipped',len(result.skipped))
sys.exit(not result.wasSuccessful() or bool(result.skipped))
