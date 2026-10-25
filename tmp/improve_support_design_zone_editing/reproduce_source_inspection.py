"""Diagnose inspect.getsource after a concurrent source-file edit, without writing main.py."""
import io
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
import tests.test_interface_presentation as interface_tests
import tests.test_main_ui_layout as layout_tests

source = (root / 'tmp/improve_support_design_zone_editing/baseline/main.py').read_text(encoding='utf-8-sig')
source = source.replace('variable.set(f"{design.form_id} / {design.form_name}" if design is not None and design.form_id else "")',
                        'variable.set(design.form_id if design is not None and design.form_id else "")')
source = source.replace('self.strut_design_form_var.set(f"{design.form_id} / {design.form_name}" if design.form_id else "")',
                        'self.strut_design_form_var.set(design.form_id if design.form_id else "")')
module = types.ModuleType('main_at_regression_start')
module.__file__ = str(root / 'main.py')
sys.modules[module.__name__] = module
exec(compile(source, module.__file__, 'exec'), module.__dict__)
names = [
    'tests.test_interface_presentation.InterfacePresentationTests.test_project_ui_delegates_project_application_workflows',
    'tests.test_interface_presentation.InterfacePresentationTests.test_support_plan_editor_delegates_engineering_workflow',
    'tests.test_interface_presentation.InterfacePresentationTests.test_waler_editor_stages_draft_and_commits_only_on_confirmation',
    'tests.test_main_ui_layout.MainUILayoutTests.test_both_support_windows_apply_the_responsive_geometry',
]
stream = io.StringIO()
with patch.object(interface_tests, 'SupportInputApp', module.SupportInputApp), patch.object(layout_tests, 'SupportInputApp', module.SupportInputApp):
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
(root / 'tmp/improve_support_design_zone_editing/source_inspection_repro.log').write_text(stream.getvalue(), encoding='utf-8')
print('Diagnostic reproduction only; loaded startup source, inspected current source.')
print('Expected four failures:', len(result.failures), 'Errors:', len(result.errors))
for test, trace in result.failures:
    print(test.id())
    print(trace.splitlines()[-1][:250])
raise SystemExit(0 if len(result.failures) == 4 and not result.errors else 1)
