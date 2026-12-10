"""Run selected current tests with only the pre-B1 RailTrack builder."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))


def load_before_module():
    path = (
        ROOT
        / "tmp/corner_brace_decision_card1_20261126/source-snapshot"
        / "corner_brace_recognition.py"
    )
    spec = importlib.util.spec_from_file_location(
        "dxf_import._b1_test_before_corner_brace_recognition", path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main():
    import dxf_import.corner_brace_recognition as core

    before = load_before_module()
    names = sys.argv[1:] or [
        "tests.test_corner_brace_ownership_comparison",
        "tests.test_corner_brace_tolerant_activation",
        "tests.test_corner_brace_canonical_terminal",
        "tests.test_corner_brace_elevation_restore",
        "tests.test_corner_brace_normalization_scope",
    ]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    with patch.object(
        core,
        "build_corner_brace_rail_tracks",
        before.build_corner_brace_rail_tracks,
    ):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
