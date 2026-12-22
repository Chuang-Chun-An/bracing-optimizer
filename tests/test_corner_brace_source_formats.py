"""Existing Importer source formats feed one finite source/core contract."""
from __future__ import annotations

from dataclasses import asdict, replace
import unittest

import ezdxf

from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_geometry_support_from_group
from dxf_import.review_workflow import DXFReviewWorkflow


OUTLINE = ((0., 0.), (1500., 0.), (1500., 300.), (0., 300.))
ROLES = {'C': 'corner_brace', 'W': 'waler', 'S': 'strut'}


def source_fixture(kind, *, rotation=0., scale=1., reflected=False, style='BYLAYER'):
    document = ezdxf.new('R2010')
    for layer in ROLES:
        document.layers.add(layer, color=3, lineweight=50)
    model = document.modelspace()
    if kind == 'LINE':
        root = model.add_line(OUTLINE[0], OUTLINE[1], dxfattribs={'layer': 'C'})
    elif kind == 'LWPOLYLINE':
        root = model.add_lwpolyline(OUTLINE, close=True, dxfattribs={'layer': 'C'})
    elif kind == 'POLYLINE':
        root = model.add_polyline2d(OUTLINE, close=True, dxfattribs={'layer': 'C'})
    else:
        block = document.blocks.new('BODY')
        attributes = {'layer': '0', 'color': 0 if style == 'BYBLOCK' else 256,
                      'linetype': style, 'lineweight': -2 if style == 'BYBLOCK' else -1}
        for start, end in zip(OUTLINE, (*OUTLINE[1:], OUTLINE[0])):
            block.add_line(start, end, dxfattribs=attributes)
        name = 'BODY'
        if kind == 'nested':
            parent = document.blocks.new('PARENT')
            parent.add_blockref('BODY', (20., 30., 0.), dxfattribs={'layer': '0'})
            name = 'PARENT'
        root = model.add_blockref(name, (1000., 2000., 7.), dxfattribs={
            'layer': 'C', 'rotation': rotation,
            'xscale': -scale if reflected else scale, 'yscale': scale, 'zscale': scale,
        })
    importer = DXFImporter('unused.dxf')
    importer._document = document
    importer._source_fingerprint = 'F'*64
    workflow = DXFReviewWorkflow(importer, importer.file_path)
    scopes = workflow._corner_brace_scope_context(ROLES, ElevationContext(fresh=True), (), ())
    group, = importer._geometry_groups('corner_brace', 'C', (root,), [], [], _scope_usages=ROLES)
    return workflow, root, group, scopes


class SourceFormatTests(unittest.TestCase):
    def compute(self, group, scopes):
        bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
        self.assertEqual((), reasons)
        self.assertIsNotNone(bundle)
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles,
                                              bundle.supports, GeometryTolerances())
        return bundle, geometry

    def test_single_line_is_reliable_source_but_does_not_invent_a_body(self):
        workflow, root, group, scopes = source_fixture('LINE')
        bundle, geometry = self.compute(group, scopes)
        self.assertEqual(1, len(bundle.raw))
        self.assertEqual((), geometry.bodies)
        self.assertEqual((root.dxf.handle,), bundle.source_handles)
        self.assertIsNone(workflow.world_result)

    def test_polyline_and_insert_use_the_same_complete_finite_body(self):
        for kind in ('LWPOLYLINE', 'POLYLINE', 'INSERT'):
            with self.subTest(kind=kind):
                _, root, group, scopes = source_fixture(kind)
                original = tuple(tuple(p.points) for p in group.primitives)
                leaves = tuple(asdict(p.scope_evidence) for p in group.primitives)
                bundle, geometry = self.compute(group, scopes)
                self.assertEqual(4, len(bundle.raw))
                self.assertEqual(1, len(geometry.bodies))
                self.assertAlmostEqual(300., geometry.bodies[0].rail_separation_mm)
                self.assertTrue(all(r.source_handle == root.dxf.handle for r in bundle.raw))
                self.assertEqual(original, tuple(tuple(p.points) for p in group.primitives))
                self.assertEqual(leaves, tuple(asdict(p.scope_evidence) for p in group.primitives))

    def test_nested_rotation_reflection_and_valid_scale_do_not_require_a_template(self):
        for kind, rotation, scale, reflection in (
                ('nested', 0., 1., False), ('INSERT', 30., 1., False),
                ('INSERT', 0., 1., True), ('nested', 30., 1.25, True)):
            with self.subTest(case=(kind, rotation, scale, reflection)):
                _, _, group, scopes = source_fixture(kind, rotation=rotation, scale=scale,
                                                     reflected=reflection)
                original = tuple(tuple(p.points) for p in group.primitives)
                bundle, geometry = self.compute(group, scopes)
                self.assertEqual(1, len(geometry.bodies))
                self.assertAlmostEqual(300.*scale, geometry.bodies[0].rail_separation_mm, places=7)
                self.assertTrue(all(r.leaf.transform and r.leaf.instance_path for r in bundle.raw))
                self.assertEqual(original, tuple(tuple(p.points) for p in group.primitives))
                if kind == 'nested':
                    self.assertTrue(all(len(r.leaf.instance_path) == 3 for r in bundle.raw))

    def test_bylayer_byblock_and_layer_zero_have_actual_resolved_style_and_lineage(self):
        for style in ('BYLAYER', 'BYBLOCK'):
            _, root, group, scopes = source_fixture('nested', style=style)
            bundle, geometry = self.compute(group, scopes)
            self.assertEqual(1, len(geometry.bodies))
            for raw in bundle.raw:
                self.assertEqual('C', raw.leaf.effective_layer)
                self.assertEqual(root.dxf.handle, raw.leaf.instance_path[0])
                self.assertEqual('CONTINUOUS', dict(raw.leaf.style)['linetype'])
                self.assertTrue(dict(raw.leaf.proofs)['style'])
                self.assertEqual('corner_brace', raw.leaf.usage)

    def test_reverse_fragment_order_retains_geometry_and_raw_identity(self):
        _, _, group, scopes = source_fixture('INSERT')
        before, first = self.compute(group, scopes)
        group.primitives.reverse()
        for primitive in group.primitives:
            primitive.points.reverse()
        after, second = self.compute(group, scopes)
        self.assertEqual(first, second)
        self.assertEqual({r.leaf.instance_path for r in before.raw},
                         {r.leaf.instance_path for r in after.raw})
        self.assertNotEqual(tuple(r.line for r in before.raw), tuple(r.line for r in after.raw))

    def test_missing_lineage_or_wrong_usage_retains_original_source_and_rejects_input(self):
        _, _, group, scopes = source_fixture('nested')
        primitive = group.primitives[0]
        original_leaf = primitive.scope_evidence
        original_points = tuple(primitive.points)
        for leaf in (replace(original_leaf, instance_path=()),
                     replace(original_leaf, usage='waler'),
                     replace(original_leaf, transform=())):
            primitive.scope_evidence = leaf
            bundle, reasons = _corner_brace_geometry_support_from_group(group, scopes)
            self.assertIsNone(bundle)
            self.assertTrue(reasons)
            self.assertEqual(original_points, tuple(primitive.points))
        primitive.scope_evidence = original_leaf
