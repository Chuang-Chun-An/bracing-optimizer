"""Real filesystem controls for architecture-source coverage, no mocked walk."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_dxf_module_boundaries import (
    PROJECT_ROOT, package_root_import_offenders, repository_python_sources,
)

BAD = "from dxf_import import DXFImporter\n"
GOOD = "from dxf_import.importer import DXFImporter\n"


class RepositorySourceScopeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="boundary-scope-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def write(self, path: str, source=BAD):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(source, encoding="utf8")
        return file

    def link_directory(self, link: Path, target: Path):
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:
                raise
            # Windows junctions exercise the same real traversal without
            # requiring developer-mode symbolic-link privilege. No skip.
            result = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertTrue(link.is_symlink() or link.is_junction())
        self.assertTrue(os.path.samefile(link,target))

    def assert_gate_fails(self, expected):
        offenders = package_root_import_offenders(self.root)
        self.assertEqual({str(Path(v)) for v in expected}, set(offenders))
        with self.assertRaises(AssertionError):
            self.assertEqual([], offenders)

    def test_new_untracked_production_tests_tools_and_other_sources_remain_gated(self):
        paths=("dxf_import/new.py", "bracing_optimizer/application/new.py",
            "tests/new.py", "tools/new.py", "scripts/new.py", "new_entry.py")
        for path in paths:
            self.write(path)
        # There is intentionally no .git and no tracked-source dependency.
        self.assert_gate_fails(paths)

    def test_owner_module_import_is_valid_and_api_publisher_exception_is_unchanged(self):
        self.write("dxf_import/new.py", GOOD)
        self.write("tools/new.py", GOOD)
        self.write("dxf_import/__init__.py")
        self.assertEqual([], package_root_import_offenders(self.root))

    def test_top_level_evidence_is_not_an_architecture_source(self):
        path=self.write("tmp/immutable-evidence/probe.py")
        before=hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual((), repository_python_sources(self.root))
        self.assertEqual([], package_root_import_offenders(self.root))
        self.assertEqual(before, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_tmp_like_and_nested_artifact_names_do_not_exempt_managed_source(self):
        paths=("dxf_import/tmp/new.py", "tests/tmp/new.py", "tools/tmp/new.py",
            "tmp-not-evidence/new.py", "analysis/tmp/new.py",
            "dxf_import/build/new.py", "tests/dist/new.py", "tools/.venv/new.py",
            "tools/__pycache__/new.py", "tools/tmp_like/new.PY")
        for path in paths:self.write(path)
        self.assert_gate_fails(paths)

    def test_relative_root_normalization_does_not_hide_source(self):
        self.write("dxf_import/new.py")
        (self.root/"tmp").mkdir()
        for root in (self.root, self.root/"tmp"/"..", self.root/"."):
            self.assertEqual([str(Path("dxf_import/new.py"))], package_root_import_offenders(root))

    def test_managed_symlink_to_excluded_evidence_is_scanned(self):
        self.write("tmp/evidence/probe.py")
        self.link_directory(self.root/"tools"/"evidence_alias", self.root/"tmp"/"evidence")
        self.assert_gate_fails(("tools/evidence_alias/probe.py",))

    def test_managed_symlink_to_external_source_is_scanned(self):
        with tempfile.TemporaryDirectory(prefix="boundary-target-") as directory:
            target=Path(directory)
            (target/"new.py").write_text(BAD,encoding="utf8")
            self.link_directory(self.root/"dxf_import"/"alias",target)
            self.assert_gate_fails(("dxf_import/alias/new.py",))

    def test_cycle_and_excluded_alias_cannot_remove_real_managed_source(self):
        self.write("dxf_import/new.py")
        self.link_directory(self.root/"dxf_import"/"cycle",self.root)
        self.link_directory(self.root/"tmp"/"alias",self.root/"dxf_import")
        self.assert_gate_fails(("dxf_import/new.py",))

    def test_linked_file_has_no_physical_target_exemption(self):
        target=self.write("tmp/evidence/probe.py")
        link=self.root/"linked.py"
        try:
            link.symlink_to(target)
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:raise
            # Hard links retain the same file bytes while the managed entry
            # must remain scanned; junction coverage above tests directory links.
            os.link(target,link)
        self.assert_gate_fails(("linked.py",))
        self.assertTrue(os.path.samefile(link,target))


if __name__=="__main__":unittest.main()
