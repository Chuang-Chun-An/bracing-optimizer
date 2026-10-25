"""Replay selected failures with only this change's production modules reverted in memory."""
import importlib.abc
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
BEFORE = Path(__file__).parent / "before"
sys.path.insert(0, str(ROOT))


class BeforeModules(importlib.abc.MetaPathFinder):
    modules = {
        "bracing_optimizer.domain.support_required_joints",
        "bracing_optimizer.algorithms.support",
        "bracing_optimizer.application.project_validation",
        "bracing_optimizer.application.solver_input_builder",
        "bracing_optimizer.application.optimize_support_zone",
        "tests.test_support_required_joints",
        "tests.test_project_validation_rules",
        "tests.test_main_project_validation",
        "tests.test_optimize_single_support",
    }

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.modules:
            original = BEFORE.joinpath(*fullname.split(".")).with_suffix(".py")
            return importlib.util.spec_from_file_location(fullname, original)
        return None


sys.meta_path.insert(0, BeforeModules())
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
