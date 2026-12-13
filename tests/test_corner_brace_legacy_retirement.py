"""F 6.1: the old CornerBrace recognizer is outside every formal call graph.

The old functions stay defined only as historical test oracles. Production code
(dxf_import, bracing_optimizer, tools, main.py) must not call them, and every
formal entry must succeed while each of them is patched to fail.
"""
from __future__ import annotations

import ast
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dxf_import.importer import DXFImporter, import_dxf
from dxf_import.models import ExcludedSource
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_source_formats import ROLES
from tests.test_corner_brace_synthetic_lifecycle import CASES, _corner_answer, _write_source

ROOT = Path(__file__).resolve().parents[1]
RETIRED = frozenset({
    '_corner_brace_candidates_from_group',
    '_refine_corner_brace_axis_intersections_legacy',
    'build_corner_brace_body_hypotheses',
    '_terminal_plates',
})
RETIRED_TARGETS = (
    'dxf_import.recognition._corner_brace_candidates_from_group',
    'dxf_import.recognition._refine_corner_brace_axis_intersections_legacy',
    'dxf_import.recognition.build_corner_brace_body_hypotheses',
    'dxf_import.corner_brace_recognition.build_corner_brace_body_hypotheses',
    'dxf_import.corner_brace_recognition._terminal_plates',
)


def _production_files():
    for folder in ('dxf_import', 'bracing_optimizer', 'tools'):
        yield from sorted((ROOT / folder).rglob('*.py'))
    yield ROOT / 'main.py'


def _retired_references():
    """(file, line, name, enclosing function) for every retired-name reference."""
    found = []
    for path in _production_files():
        tree = ast.parse(path.read_text(encoding='utf-8'))
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                names = [alias.name for alias in node.names if alias.name in RETIRED]
            elif isinstance(node, (ast.Name, ast.Attribute)):
                name = node.id if isinstance(node, ast.Name) else node.attr
                names = [name] if name in RETIRED else []
            else:
                continue
            for name in names:
                owner = parents.get(node)
                while owner is not None and not isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    owner = parents.get(owner)
                found.append((path.relative_to(ROOT).as_posix(), node.lineno, name,
                              owner.name if owner is not None else None))
    return found


class StaticRetirementTests(unittest.TestCase):
    def test_no_production_function_references_a_retired_algorithm(self):
        # Retired functions may call one another (dead historical oracle);
        # nothing else may reference them. Module-level re-exports are listed
        # explicitly so a new caller cannot hide behind an import.
        allowed_module_exports = {
            ('dxf_import/recognition.py', 'build_corner_brace_body_hypotheses'),
            ('dxf_import/corner_brace_recognition.py', 'build_corner_brace_body_hypotheses'),
        }
        offending = [ref for ref in _retired_references()
                     if not (ref[3] in RETIRED
                             or (ref[3] is None and (ref[0], ref[2]) in allowed_module_exports))]
        self.assertEqual([], offending)


class FaultInjectionRetirementTests(unittest.TestCase):
    def test_every_formal_entry_succeeds_with_each_retired_algorithm_failing(self):
        with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
            spies = [stack.enter_context(patch(target, side_effect=AssertionError('retired: ' + target)))
                     for target in RETIRED_TARGETS]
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
            self.assertEqual([0] * len(spies), [spy.call_count for spy in spies])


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
