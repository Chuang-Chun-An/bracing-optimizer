from pathlib import Path
import re

source = Path('tmp/simplify_single_member_solver_dialogs/full_suite.log').read_text(encoding='utf-8', errors='replace')
print('Result lines:', len(re.findall(r'\.\.\. (?:ok|skipped|FAIL|ERROR)', source)))
print('Failure statuses:', len(re.findall(r'(?:\.\.\. |^)(?:FAIL|ERROR)\s*$', source, re.M)))
print('\n'.join(source.splitlines()[-2:]))
