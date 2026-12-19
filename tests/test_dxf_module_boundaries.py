import ast
import importlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DXF_PACKAGE = PROJECT_ROOT / "dxf_import"
PUBLIC_API = {
    "CoordinateSystem": "dxf_import.models",
    "DXFImportDialog": "dxf_import.dialog",
    "DXFImportDialogOutcome": "dxf_import.dialog",
    "DXFImportError": "dxf_import.models",
    "DXFImportResult": "dxf_import.models",
    "GeometryTolerances": "dxf_import.models",
    "import_dxf": "dxf_import.importer",
    "read_dxf_layers": "dxf_import.importer",
    "review_state_matches_source": "dxf_import.source_exclusion",
    "source_file_fingerprint": "dxf_import.source_exclusion",
}
WORKFLOW_OWNED_DIALOG_FIELDS = {
    "world_result",
    "result",
    "problem_records",
    "review_items",
    "excluded_sources",
    "double_support_decisions",
    "review_confirmations",
    "selected_origin_world",
    "coordinate_valid",
    "import_mode",
    "last_manual_replay_report",
}

# Repository-root artifact roles, not path-component names inside source.
# tmp holds investigation reports, frozen baselines and test output (including
# Git-tracked historical copies); it is not a Python source/fixture producer.
# See README packaging, .gitignore and the boundary contract evidence. All other
# Python source remains covered, including new/untracked packages and tools.
_NON_SOURCE_ROOT_DIRECTORIES = frozenset({
    ".git", ".venv", ".pytest_cache", "__pycache__", "build", "dist", "tmp",
})


def repository_python_sources(root: Path) -> tuple[Path, ...]:
    """Scan source entry paths; a managed alias cannot inherit tmp exclusion.

    Follow directory symlinks/junctions, pruning only ancestor cycles. Never
    globally deduplicate resolved targets: the same target can also be reached
    through a managed entry path. Filesystem errors in source fail the gate.
    """
    root = Path(os.path.abspath(root))

    def visit(directory: Path, ancestors: frozenset[Path]):
        resolved = directory.resolve(strict=True)
        if resolved in ancestors:
            return
        ancestors = ancestors | {resolved}
        for path in sorted(directory.iterdir()):
            if directory == root and os.path.normcase(path.name) in _NON_SOURCE_ROOT_DIRECTORIES:
                continue
            mode = path.stat().st_mode  # Follow links; unreadable/dangling source fails closed.
            if stat.S_ISDIR(mode):
                yield from visit(path, ancestors)
            elif path.suffix.casefold() == ".py" and stat.S_ISREG(mode):
                yield path

    return tuple(visit(root, frozenset()))


# __all__ order before lazy loading (the original facade listed it alphabetically).
ORIGINAL_PUBLIC_ORDER = [
    "CoordinateSystem",
    "DXFImportDialog",
    "DXFImportDialogOutcome",
    "DXFImportError",
    "DXFImportResult",
    "GeometryTolerances",
    "import_dxf",
    "read_dxf_layers",
    "review_state_matches_source",
    "source_file_fingerprint",
]

# Imports that must not pull in the DXF Dialog/Tkinter through the package root.
# The last group is what project persistence imports while checking dxf_import_state.
NON_PRESENTATION_IMPORTS = (
    ("dxf_import.models",),
    ("dxf_import.review_workflow",),
    (
        "dxf_import.design_zones",
        "dxf_import.double_waler_persistence",
        "dxf_import.member_design_projection",
        "dxf_import.member_elevations",
        "dxf_import.waler_split_persistence",
    ),
)


def _modules_loaded_after_importing(modules) -> set[str]:
    # A fresh interpreter: the test process may already have Tkinter loaded.
    code = (
        "import importlib, sys\n"
        f"for name in {list(modules)!r}:\n"
        "    importlib.import_module(name)\n"
        "print('\\n'.join(sys.modules))\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return set(completed.stdout.split())


def package_root_import_offenders(root: Path) -> list[str]:
    root = Path(os.path.abspath(root))
    offenders = []
    for path in repository_python_sources(root):
        if path == root / "dxf_import" / "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "dxf_import":
                offenders.append(str(path.relative_to(root)))
    return offenders


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0])
    return roots


def local_dxf_dependencies(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    dependencies = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level and node.module:
            dependencies.add(node.module.split(".", 1)[0])
    return dependencies


def reachable_dxf_modules(start: str) -> set[str]:
    reachable = set()
    pending = [start]
    while pending:
        module = pending.pop()
        if module in reachable:
            continue
        reachable.add(module)
        path = DXF_PACKAGE / f"{module}.py"
        if path.is_file():
            pending.extend(local_dxf_dependencies(path) - reachable)
    return reachable


def assigned_self_attributes(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    attributes = set()

    def collect(target):
        if (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
        ):
            attributes.add(target.attr)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for item in target.elts:
                collect(item)

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                collect(target)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            collect(node.target)
    return attributes


class DXFModuleBoundaryTests(unittest.TestCase):
    def test_package_init_is_an_import_only_public_api(self):
        tree = ast.parse((DXF_PACKAGE / "__init__.py").read_text(encoding="utf-8"))
        # PEP 562 lazy loading needs exactly one __getattr__ and one __dir__.
        classes = [
            node.name for node in tree.body if isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef))
        ]
        functions = sorted(node.name for node in tree.body if isinstance(node, ast.FunctionDef))
        self.assertEqual([], classes)
        self.assertEqual(["__dir__", "__getattr__"], functions)

    def test_package_root_exports_only_the_stable_public_api(self):
        public_api = importlib.import_module("dxf_import")
        self.assertEqual(set(public_api.__all__), set(PUBLIC_API))
        for name, owner_name in PUBLIC_API.items():
            with self.subTest(name=name):
                owner = importlib.import_module(owner_name)
                self.assertIs(getattr(public_api, name), getattr(owner, name))

    def test_package_root_does_not_export_private_helpers(self):
        public_api = importlib.import_module("dxf_import")
        for name in (
            "_Candidate",
            "_GeometryGroup",
            "_Primitive",
            "_active_monitor_work_areas",
            "_distance",
            "_point",
            "_replace_result_member",
            "_result_members",
        ):
            with self.subTest(name=name):
                self.assertFalse(hasattr(public_api, name))

    def test_repository_uses_owner_modules_instead_of_package_root(self):
        offenders = package_root_import_offenders(PROJECT_ROOT)
        self.assertEqual([], offenders)

    def test_fresh_from_import_loads_owner_and_keeps_public_api(self):
        code = (
            "import json, sys\n"
            "from dxf_import import DXFImportDialog\n"
            "import dxf_import\n"
            "print(json.dumps({\n"
            "    'same': DXFImportDialog is sys.modules['dxf_import.dialog'].DXFImportDialog,\n"
            "    'all': dxf_import.__all__,\n"
            "    'dir': [n for n in dir(dxf_import) if not n.startswith('_')\n"
            "            and sys.modules.get('dxf_import.' + n) is not getattr(dxf_import, n)],\n"
            "}))\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", code], cwd=PROJECT_ROOT, capture_output=True, text=True, check=True
        )
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        self.assertTrue(result["same"])
        self.assertEqual(ORIGINAL_PUBLIC_ORDER, result["all"])
        # Apart from loaded dxf_import submodules, dir() shows exactly the public names
        # (no helpers such as importlib).
        self.assertEqual(sorted(PUBLIC_API), sorted(result["dir"]))

    def test_package_root_defers_loading_owner_modules(self):
        loaded = _modules_loaded_after_importing(["dxf_import"])
        self.assertEqual(set(), set(PUBLIC_API.values()) & loaded)

    def test_non_presentation_modules_do_not_load_dialog_or_tkinter(self):
        for modules in NON_PRESENTATION_IMPORTS:
            with self.subTest(modules=modules):
                loaded = _modules_loaded_after_importing(modules)
                self.assertEqual(set(), {"tkinter", "dxf_import.dialog"} & loaded)

    def test_tkinter_is_confined_to_dialog_module(self):
        for path in DXF_PACKAGE.glob("*.py"):
            if path.name in {"dialog.py"}:
                continue
            with self.subTest(module=path.name):
                self.assertNotIn("tkinter", imported_roots(path))

    def test_recovery_matching_and_replay_stay_out_of_main_and_dialog(self):
        forbidden = {
            "match_critical_members",
            "rebind_manual_overrides",
            "critical_member_identity_map",
        }
        for path in (PROJECT_ROOT / "main.py", DXF_PACKAGE / "dialog.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            referenced = {
                node.id
                for node in ast.walk(tree)
                if isinstance(node, ast.Name)
            }
            with self.subTest(module=path.name):
                self.assertEqual(set(), forbidden.intersection(referenced))

    def test_ezdxf_is_confined_to_importer_module(self):
        for path in DXF_PACKAGE.glob("*.py"):
            if path.name == "importer.py":
                continue
            with self.subTest(module=path.name):
                self.assertNotIn("ezdxf", imported_roots(path))

    def test_core_modules_do_not_depend_on_dialog_or_importer(self):
        for name in (
            "block_member_recognition.py",
            "joist_recognition.py",
            "geometry.py",
            "models.py",
            "recognition.py",
            "candidate_points.py",
            "validation.py",
            "review_workflow.py",
        ):
            imports = imported_roots(DXF_PACKAGE / name)
            with self.subTest(module=name):
                self.assertTrue({"dialog", "importer"}.isdisjoint(imports))

    def test_review_workflow_has_no_presentation_dependency(self):
        reachable = reachable_dxf_modules("review_workflow")
        self.assertTrue(
            {"controllers", "dialog", "preview"}.isdisjoint(reachable)
        )

    def test_dialog_does_not_assign_workflow_owned_review_fields(self):
        assigned = assigned_self_attributes(DXF_PACKAGE / "dialog.py")
        self.assertTrue(WORKFLOW_OWNED_DIALOG_FIELDS.isdisjoint(assigned))

    def test_recognition_core_does_not_depend_on_review_or_presentation(self):
        forbidden = {"controllers", "dialog", "preview", "review_workflow"}
        for name in (
            "block_member_recognition.py",
            "joist_recognition.py",
            "geometry.py",
            "models.py",
            "recognition.py",
            "candidate_points.py",
            "validation.py",
            "support_pairing.py",
            "material_recognition.py",
        ):
            dependencies = local_dxf_dependencies(DXF_PACKAGE / name)
            with self.subTest(module=name):
                self.assertTrue(forbidden.isdisjoint(dependencies))

    def test_bim_geometry_interpretation_is_pure_and_stays_out_of_dialog(self):
        service_paths = (
            DXF_PACKAGE / "block_member_recognition.py",
            DXF_PACKAGE / "joist_recognition.py",
        )
        dialog_tree = ast.parse(
            (DXF_PACKAGE / "dialog.py").read_text(encoding="utf-8")
        )
        dialog_names = {
            node.id
            for node in ast.walk(dialog_tree)
            if isinstance(node, ast.Name)
        }

        for service_path in service_paths:
            with self.subTest(module=service_path.name):
                service_imports = imported_roots(service_path)
                service_dependencies = local_dxf_dependencies(service_path)
                self.assertTrue(
                    {"tkinter", "ezdxf", "main"}.isdisjoint(service_imports)
                )
                self.assertTrue(
                    {
                        "controllers",
                        "dialog",
                        "importer",
                        "preview",
                        "review_workflow",
                    }.isdisjoint(service_dependencies)
                )
        self.assertNotIn("recognize_component_like_strut", dialog_names)
        self.assertNotIn("BlockMemberRecognitionInput", dialog_names)

    def test_retired_initial_zoning_has_no_production_entrypoint(self):
        self.assertFalse((DXF_PACKAGE / "initial_zoning.py").exists())
        for path in DXF_PACKAGE.glob("*.py"):
            self.assertNotIn("initial_zoning", local_dxf_dependencies(path))


if __name__ == "__main__":
    unittest.main()
