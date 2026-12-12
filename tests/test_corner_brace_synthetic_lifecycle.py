"""Task 5.5: synthetic source classes keep one CornerBrace answer across the Review lifecycle.

Each existing Importer source class (LINE, LWPOLYLINE, POLYLINE, INSERT, nested and
rotated/reflected INSERT) is recognised fresh through the staged entry, saved, then
reopened from the in-process cache and from disk. Body evidence, catalogue rows and
CornerBrace diagnostics must be identical; the old recognizer must never run.
"""
from __future__ import annotations

from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_source_formats import OUTLINE, ROLES

CASES = (
    ('LINE', 0., 1., False), ('LWPOLYLINE', 0., 1., False), ('POLYLINE', 0., 1., False),
    ('INSERT', 0., 1., False), ('nested', 0., 1., False), ('INSERT', 30., 1., True),
    ('nested', 30., 1.25, True),
)


def _write_source(folder: Path, kind: str, rotation: float, scale: float, reflected: bool) -> Path:
    document = ezdxf.new('R2010')
    for layer in ROLES:
        document.layers.add(layer, color=3, lineweight=50)
    model = document.modelspace()
    if kind == 'LINE':
        model.add_line(OUTLINE[0], OUTLINE[1], dxfattribs={'layer': 'C'})
    elif kind == 'LWPOLYLINE':
        model.add_lwpolyline(OUTLINE, close=True, dxfattribs={'layer': 'C'})
    elif kind == 'POLYLINE':
        model.add_polyline2d(OUTLINE, close=True, dxfattribs={'layer': 'C'})
    else:
        block = document.blocks.new('BODY')
        for start, end in zip(OUTLINE, (*OUTLINE[1:], OUTLINE[0])):
            block.add_line(start, end, dxfattribs={'layer': '0'})
        name = 'BODY'
        if kind == 'nested':
            document.blocks.new('PARENT').add_blockref('BODY', (20., 30., 0.), dxfattribs={'layer': '0'})
            name = 'PARENT'
        model.add_blockref(name, (1000., 2000., 7.), dxfattribs={
            'layer': 'C', 'rotation': rotation,
            'xscale': -scale if reflected else scale, 'yscale': scale, 'zscale': scale})
    path = folder / f'{kind}-{rotation}-{scale}-{reflected}.dxf'
    document.saveas(path)
    return path


def _corner_answer(session: DXFReviewWorkflow):
    world = session.world_result
    return dict(
        bodies=tuple(sorted(repr(body) for body in world.corner_brace_body_evidence)),
        formal=tuple(sorted(repr(member) for member in world.corner_braces)),
        catalogue=tuple(sorted(repr(row) for row in world.source_member_catalogue
                               if row[0] == 'corner_brace')),
        diagnostics=tuple(sorted((m.code, m.severity, tuple(m.source_handles), m.message) for m in world.messages
                                 if m.role == 'corner_brace' or m.code.startswith('CORNER_BRACE_'))),
    )


class SyntheticSourceClassLifecycleTests(unittest.TestCase):
    def test_every_source_class_is_identical_after_cached_and_disk_resume(self):
        with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
            stack.enter_context(patch.object(Operation, 'candidates', Operation._stage_source_candidates))
            stack.enter_context(patch('dxf_import.recognition._corner_brace_candidates_from_group',
                                      side_effect=AssertionError('old recognizer')))
            for case in CASES:
                with self.subTest(case=case):
                    path = _write_source(Path(folder), *case)
                    fresh = DXFReviewWorkflow(DXFImporter(path).read(), path)
                    fresh.recognize(ROLES)
                    expected = _corner_answer(fresh)
                    self.assertTrue(expected['catalogue'] or expected['diagnostics'] or expected['bodies'])
                    state = fresh.serialize_review_state()
                    cached = DXFReviewWorkflow(DXFImporter(path).read(), path, initial_state=state,
                                               initial_world_result=fresh.world_result, resume_review=True)
                    cached.recognize(ROLES)
                    self.assertEqual(expected, _corner_answer(cached))
                    disk = DXFReviewWorkflow(DXFImporter(path).read(), path,
                                             initial_state=json.loads(json.dumps(state)), resume_review=True)
                    disk.recognize(ROLES)
                    self.assertEqual(expected, _corner_answer(disk))


if __name__ == '__main__':
    unittest.main()
