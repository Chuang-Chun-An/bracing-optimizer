"""Synthetic fault experiment: known-frame oracle vs incomplete capture heuristics.

No engineering image is edited or shown. Known marker/full-frame hashes are
diagnostic ground truth only, not a general product validation mechanism.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def sha(frame: Image.Image) -> str:
    return hashlib.sha256(frame.tobytes()).hexdigest()


def check(output: Path) -> dict:
    size = (840, 600)
    expected = Image.new('RGB', size, 'white')
    expected.paste((12, 34, 56), (8, 8, 88, 68))
    expected.paste((0, 128, 64), (420, 300, 832, 592))
    markers = ((16, 16), (500, 400))
    partial = expected.copy()
    partial.paste((0, 0, 0), (100, 80, 400, 200))  # Markers remain correct.
    stale = expected.copy()
    stale.paste((250, 200, 190), (100, 80, 400, 200))
    blank = Image.new('RGB', size, 'black')
    wrong_size = Image.new('RGB', (839, 600), 'white')
    report = dict(scope='diagnostic known-frame oracle; not generic product qualification', cases=[],
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    try:
        for name, frame in (('correct', expected), ('partial', partial), ('stale', stale),
                            ('black_instead_of_expected', blank), ('wrong_size', wrong_size)):
            marker_pass = frame.size == size and all(frame.getpixel(p) == expected.getpixel(p) for p in markers)
            full_pass = frame.size == size and sha(frame) == sha(expected)
            report['cases'].append(dict(case=name, marker_pass=marker_pass,
                full_known_oracle_pass=full_pass, two_repeated_reads_equal=sha(frame) == sha(frame.copy())))
            assert full_pass == (name == 'correct')
            if name in ('partial', 'stale'):
                assert marker_pass, 'fault was meant to leave marker pixels valid'
        white = Image.new('RGB', size, 'white')
        black = Image.new('RGB', size, 'black')
        try:
            report['legitimate_uniform_synthetic_frames'] = dict(
                white_expected_valid=sha(white) == sha(Image.new('RGB', size, 'white')),
                black_expected_valid=sha(black) == sha(Image.new('RGB', size, 'black')))
        finally:
            white.close()
            black.close()
        report['conclusion'] = 'marker/uniform-color/stable-repeat heuristics cannot certify arbitrary complete current content'
        return report
    finally:
        for frame in (expected, partial, stale, blank, wrong_size):
            frame.close()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    check(parser.parse_args().output)
    print('PASS: known oracle rejected all four faults; marker/repeat heuristics missed partial and stale frames')
