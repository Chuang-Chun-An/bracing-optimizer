"""F 6.1: the old CornerBrace recognizer has been removed from the code base.

Its functions no longer exist anywhere in production code (dxf_import,
bracing_optimizer, tools, main.py). Historical legacy comparisons survive only
as archived verification evidence, not as executable code. Every formal entry
still runs the full lifecycle on the unified finite-support core.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dxf_import.corner_brace_recognition as corner_brace_recognition
import dxf_import.recognition as recognition
from dxf_import.importer import DXFImporter, import_dxf
from dxf_import.models import ExcludedSource
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_source_formats import ROLES
from tests.test_corner_brace_synthetic_lifecycle import CASES, _corner_answer, _write_source

ROOT = Path(__file__).resolve().parents[1]
REMOVED_NAMES = frozenset({
    '_corner_brace_candidates_from_group',
    '_refine_corner_brace_axis_intersections_legacy',
    '_corner_brace_center_axis',
    '_rail_pair_midline',
    'build_corner_brace_body_hypotheses',
    '_terminal_plates',
})


def _production_files():
    for folder in ('dxf_import', 'bracing_optimizer', 'tools'):
        yield from sorted((ROOT / folder).rglob('*.py'))
    yield ROOT / 'main.py'


def _removed_name_occurrences():
    """(file, line, name) for every definition, import, reference or string of a removed name."""
    found = []
    for path in _production_files():
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names = [node.name]
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [part for alias in node.names
                         for part in (alias.name.rpartition('.')[2], alias.asname) if part]
            elif isinstance(node, ast.Name):
                names = [node.id]
            elif isinstance(node, ast.Attribute):
                names = [node.attr]
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                # Catches __all__ entries and getattr/patch-style string access.
                names = [node.value]
            else:
                continue
            for name in names:
                if name in REMOVED_NAMES:
                    found.append((path.relative_to(ROOT).as_posix(), node.lineno, name))
    return found


class StaticRemovalTests(unittest.TestCase):
    def test_production_code_has_no_trace_of_a_removed_algorithm(self):
        self.assertEqual([], _removed_name_occurrences())


class RuntimeRemovalTests(unittest.TestCase):
    def test_recognition_modules_do_not_expose_a_removed_algorithm(self):
        for module in (recognition, corner_brace_recognition):
            for name in sorted(REMOVED_NAMES):
                with self.subTest(module=module.__name__, name=name):
                    self.assertFalse(hasattr(module, name))
        self.assertNotIn('build_corner_brace_body_hypotheses', corner_brace_recognition.__all__)


class FormalEntryLifecycleTests(unittest.TestCase):
    def test_every_formal_entry_completes_the_lifecycle_on_the_unified_core(self):
        with tempfile.TemporaryDirectory() as folder:
            for case in CASES:
                with self.subTest(case=case):
                    path = _write_source(Path(folder), *case)
                    direct = DXFImporter(path).read().convert(layer_roles=ROLES)
                    helper = import_dxf(path, layer_roles=ROLES)
                    self.assertEqual(direct.corner_brace_body_evidence, helper.corner_brace_body_evidence)
                    fresh = DXFReviewWorkflow(DXFImporter(path).read(), path)
                    fresh.recognize(ROLES)
                    self.assertEqual(direct.corner_brace_body_evidence,
                                     fresh.world_result.corner_brace_body_evidence)
                    expected = _corner_answer(fresh)
                    state = fresh.serialize_review_state()
                    cached = DXFReviewWorkflow(DXFImporter(path).read(), path, initial_state=state,
                                               initial_world_result=fresh.world_result, resume_review=True)
                    cached.recognize(ROLES)
                    disk = DXFReviewWorkflow(DXFImporter(path).read(), path,
                                             initial_state=json.loads(json.dumps(state)), resume_review=True)
                    disk.recognize(ROLES)
                    self.assertEqual(expected, _corner_answer(cached))
                    self.assertEqual(expected, _corner_answer(disk))
                    root, = {handle for body in direct.corner_brace_body_evidence
                             for handle in body.source_handles} or {
                        handle for message in direct.messages if message.code.startswith('CORNER_BRACE_')
                        for handle in message.source_handles}
                    excluded = fresh.plan_source_exclusion_change((ExcludedSource('corner_brace', (root,)),))
                    fresh.commit_source_exclusion_plan(excluded)
                    self.assertEqual((), fresh.world_result.corner_brace_body_evidence)
                    restored = fresh.plan_source_exclusion_change(())
                    fresh.commit_source_exclusion_plan(restored)
                    self.assertEqual(expected, _corner_answer(fresh))


class DirectEntryContractTests(unittest.TestCase):
    def test_late_importer_error_keeps_its_public_type_after_canonical_recognition(self):
        from dxf_import.models import DXFImportError
        with tempfile.TemporaryDirectory() as folder:
            path = _write_source(Path(folder), *CASES[1])  # LWPOLYLINE: one canonical Body
            self.assertTrue(import_dxf(path, layer_roles=ROLES).corner_brace_body_evidence)
            failure = DXFImportError('late importer failure')
            with patch('dxf_import.elevation_relations.revalidate_elevation_relations', side_effect=failure):
                for call in (lambda: import_dxf(path, layer_roles=ROLES),
                             lambda: DXFImporter(path).read().convert(layer_roles=ROLES)):
                    with self.assertRaises(DXFImportError) as raised:
                        call()
                    self.assertIs(failure, raised.exception)


if __name__ == '__main__':
    unittest.main()
