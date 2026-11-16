"""Prepare both code versions, then alternate measured rounds in AB/BA order."""
import json
import os
from pathlib import Path
import subprocess
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--instrument', type=Path)
parser.add_argument('--suffix', default='paired')
parser.add_argument('--rounds', type=int, default=6)
parser.add_argument('--cprofile', action='store_true')
args = parser.parse_args()

folder = Path(__file__).resolve().parent
root = folder.parents[1]
source = root / 'assets/sample_dxf/Y1A擋土支撐簡化版.dxf'
workers = {}
logs = {}
try:
    for label, version in ((f'v3_{args.suffix}', folder/'v3_32ad37a'), (f'current_{args.suffix}', root)):
        logs[label] = (folder/f'{label}.stderr.log').open('w', encoding='utf-8')
        command = [sys.executable, '-u', str(folder/'benchmark.py'), '--version-root', str(version),
            '--source', str(source), '--label', label, '--output', str(folder/f'{label}.json'),
            '--bounds', str(folder/'view.json'), '--controlled']
        if args.instrument:
            command.extend(['--instrument', str(args.instrument)])
        if args.cprofile:
            command.extend(['--cprofile', str(folder/f'{label}.pstats')])
        workers[label] = subprocess.Popen(command, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=logs[label], text=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING':'utf-8'})
    def until(label, marker):
        while True:
            line = workers[label].stdout.readline()
            if not line:
                raise RuntimeError(f'{label} exited with {workers[label].poll()} before {marker}')
            print(line.rstrip(), flush=True)
            if line.strip() == marker:
                return
    for label in workers:
        until(label, 'READY')
    for round_index in range(args.rounds):
        order = tuple(workers) if round_index % 2 == 0 else tuple(reversed(workers))
        for label in order:
            workers[label].stdin.write(f'{round_index}\n')
            workers[label].stdin.flush()
            until(label, 'ROUND_DONE')
    for label, process in workers.items():
        process.stdin.write('stop\n')
        process.stdin.flush()
    for label, process in workers.items():
        output = process.communicate(timeout=30)[0]
        print(label, output.strip(), flush=True)
        assert process.returncode == 0, (label, process.returncode)
finally:
    for process in workers.values():
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
    for log in logs.values():
        log.close()
