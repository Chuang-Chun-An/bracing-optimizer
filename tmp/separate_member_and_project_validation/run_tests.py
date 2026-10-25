import subprocess
import sys
from pathlib import Path

log = Path(__file__).parent / sys.argv[1]
with log.open('w', encoding='utf-8') as output:
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'unittest',
                             *sys.argv[2:], '-v'], stdout=output, stderr=subprocess.STDOUT)
print(log.read_text(encoding='utf-8')[-4000:])
print('LOG', log, 'EXIT', result.returncode)
raise SystemExit(result.returncode)
