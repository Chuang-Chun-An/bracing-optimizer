"""Block template metadata must come from actual current LINE definitions."""
from contextlib import contextmanager
from dataclasses import replace
import math
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_block_body_templates import (
    _block_body_source, _CornerBraceTemplateMiss, _make_block_body_template,
    _apply_block_body_template, _CornerBraceTemplateGeometry,
)
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_tolerant_activation import prepare


@contextmanager
def template_sources(*, attributes=None, leaf_color=256, lines=None,
                     placements=((0.,0.),(5000.,4000.)), second_rotation=90., deferred=False):
    document = ezdxf.new('R2010')
    document.layers.add('S-BEAM', color=3, lineweight=50)
    definition = document.blocks.new('BRACE_SOURCE')
    for line in lines or (((0.,0.),(1600.,0.)), ((0.,300.),(1600.,300.)),
                          ((0.,0.),(0.,300.)), ((1600.,0.),(1600.,300.))):
        definition.add_line(*line, dxfattribs={'layer':'0','color':leaf_color})
    roots = [document.modelspace().add_blockref(definition.name, placements[0],
              dxfattribs={'layer':'S-BEAM'}),
             document.modelspace().add_blockref(definition.name, placements[1],
              dxfattribs={'layer':'S-BEAM','rotation':second_rotation, **(attributes or {})})]
    importer = DXFImporter('unused.dxf')
    importer._document = document
    importer._source_fingerprint = 'F'*64
    workflow = DXFReviewWorkflow(importer, importer.file_path)
    contexts = workflow._corner_brace_scope_context({'S-BEAM':'corner_brace'},
        ElevationContext(fresh=True), (), ())
    groups = importer._geometry_groups('corner_brace','S-BEAM',roots,[],[],
        _scope_usages={'S-BEAM':'corner_brace'})
    with _CornerBraceReplayOperation(source_fingerprint=importer.source_fingerprint) as owner:
        with _CornerBraceRecognitionOperation(owner,contexts) as operation:
            for index, group in enumerate(groups):
                prepare(group,contexts)
                operation.candidates(group,GeometryTolerances(),
                    **({'_block_source':roots[index]} if deferred else {}))
            def source(index):
                group = groups[index]
                route = operation._roots[group.key]
                return _block_body_source(roots[index],group,route.bundle,route.context,owner,
                    operation._support_evidence.get(group.key))
            yield document, roots, groups, operation, source


def activate(operation, roots, *, local_waler=-200., local_strut=1800.):
    from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
    roles={'corner_brace':[],'waler':[],'strut':[]}
    for index,root in enumerate(roots):
        matrix=root.matrix44()
        for role,x in (('waler',local_waler),('strut',local_strut)):
            line=tuple((float(p.x),float(p.y)) for p in
                matrix.transform_vertices(((x,-1000.,0.),(x,1300.,0.))))
            roles[role].append(_member_candidate(*line,handle=f'{role}-{index}'))
    operation.activate_deferred_roots(roles,GeometryTolerances())
    return roles


class BlockBodySourceTests(unittest.TestCase):
    def test_same_actual_content_can_share_geometry_across_xy_rotation_translation(self):
        with template_sources() as (document,roots,groups,operation,source):
            first, second = source(0), source(1)
            self.assertTrue(first.same_content(second))
            self.assertEqual(first.lookup_key,second.lookup_key)
            self.assertIs(first.document,document)
            self.assertIs(first.definition,second.definition)
            self.assertIsNot(first.insert,second.insert)
            self.assertNotEqual(first.root,second.root)
            self.assertTrue(first.current())
            self.assertTrue(second.current())

    def test_same_name_handles_and_fingerprint_in_another_document_do_not_match(self):
        with template_sources() as first_values, template_sources() as second_values:
            first = first_values[-1](0)
            second = second_values[-1](0)
            self.assertEqual(first.insert.dxf.name,second.insert.dxf.name)
            self.assertEqual(first.insert.dxf.handle,second.insert.dxf.handle)
            self.assertEqual(first.fingerprint,second.fingerprint)
            self.assertFalse(first.same_content(second))
            self.assertNotEqual(first.lookup_key,second.lookup_key)

    def test_definition_mutation_invalidates_snapshot_and_old_raw_binding(self):
        with template_sources() as (_doc,_roots,_groups,_operation,source):
            original=source(0)
            original.definition[0].dxf.end=(1700.,0.,0.)
            self.assertFalse(original.current())
            with self.assertRaisesRegex(_CornerBraceTemplateMiss,'wcs_bits'):
                source(1)

    def test_effective_byblock_style_is_part_of_content_eligibility(self):
        with template_sources(attributes={'color':1},leaf_color=0) as (_doc,_roots,_groups,_op,source):
            self.assertFalse(source(0).same_content(source(1)))

    def test_table_and_header_style_dependency_drift_invalidates_the_snapshot(self):
        with template_sources() as (document,_roots,_groups,_op,source):
            original=source(0)
            document.layers.get('S-BEAM').dxf.color=1
            self.assertFalse(original.current())
        with template_sources() as (document,_roots,_groups,_op,source):
            original=source(0)
            document.header['$LTSCALE']=2.0
            self.assertFalse(original.current())

    def test_nonunit_scale_including_one_ulp_and_reflection_keep_the_original_route(self):
        for attributes in ({'xscale':2.},{'yscale':-1.},{'zscale':2.},
                           {'xscale':math.nextafter(1.,math.inf)}):
            with self.subTest(attributes=attributes), template_sources(attributes=attributes) as values:
                with self.assertRaises(_CornerBraceTemplateMiss):
                    values[-1](1)

    def test_array_and_unknown_extension_dictionary_cannot_be_used_as_templates(self):
        with template_sources(attributes={'column_count':2}) as values:
            with self.assertRaises(_CornerBraceTemplateMiss):values[-1](1)
        with template_sources() as (_doc,roots,_groups,_op,source):
            roots[1].new_extension_dict()
            with self.assertRaises(_CornerBraceTemplateMiss):source(1)

    def test_nested_and_non_line_definitions_do_not_supply_a_template(self):
        for kind in ('nested','circle'):
            with self.subTest(kind=kind), template_sources() as (doc,roots,_groups,_op,source):
                definition=doc.blocks.get(roots[0].dxf.name)
                if kind=='nested':
                    inner=doc.blocks.new('INNER')
                    inner.add_line((0.,0.),(100.,0.))
                    definition.add_blockref('INNER',(0.,0.))
                else:
                    definition.add_circle((0.,0.),50.)
                with self.assertRaisesRegex(_CornerBraceTemplateMiss,'line_only'):
                    source(0)

    def test_current_scope_owner_is_required_and_foreign_equal_value_context_is_not_authority(self):
        with template_sources() as (_doc,roots,groups,operation,source):
            first=source(0)
            route=operation._roots[groups[0].key]
            evidence=operation._support_evidence[groups[0].key]
            for context in (replace(route.context),replace(route.context,authority='protected')):
                with self.assertRaises(_CornerBraceTemplateMiss):
                    _block_body_source(roots[0],groups[0],route.bundle,context,operation.owner,evidence)
            operation.owner._source_fingerprint='FOREIGN'
            with self.assertRaises(_CornerBraceTemplateMiss):source(0)


class BlockBodyGeometryTests(unittest.TestCase):
    def test_failed_first_instance_does_not_prevent_the_next_qualified_prototype(self):
        with template_sources() as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            first,second=(operation._roots[g.key] for g in groups)
            # The first current local relationship is absent. The second has
            # its own actual Waler/Strut; neither display IDs nor handle rank
            # may turn the failed first result into a prototype.
            current={**roles,'strut':roles['strut'][1:]}
            with self.assertRaises(_CornerBraceTemplateMiss):
                _make_block_body_template(source(0),first,current,GeometryTolerances(),
                    operation._support_evidence[first.root],generation=1)
            template=_make_block_body_template(source(1),second,current,GeometryTolerances(),
                operation._support_evidence[second.root],generation=1)
            self.assertEqual(second.root,template.prototype_root)

    def test_reversed_instance_frame_has_its_own_canonical_midline_and_source_ids(self):
        with template_sources(second_rotation=180.) as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            first,second=(operation._roots[g.key] for g in groups)
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            body,=geometry.bodies
            self.assertLessEqual(body.midline[0],body.midline[1])
            self.assertGreaterEqual(body.canonical_direction[0],0.)
            self.assertTrue(all(abs(p[1]-3850.)<1e-8 for p in body.midline))
            self.assertEqual(second.root,body.group_key)

    def test_application_does_not_call_the_full_core_or_ranker(self):
        import dxf_import.corner_brace_recognition as core
        import dxf_import.corner_brace_body_ranking as ranking
        with patch.object(core,'_build_canonical_geometry',wraps=core._build_canonical_geometry) as build, \
                patch.object(ranking,'_rank_corner_brace_body_units',wraps=ranking._rank_corner_brace_body_units) as rank:
            with template_sources() as (_doc,roots,groups,operation,source):
                roles=activate(operation,roots)
                first,second=(operation._roots[g.key] for g in groups)
                template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                    operation._support_evidence[first.root],generation=1)
                before=build.call_count,rank.call_count
                _apply_block_body_template(template,source(1),second.bundle,second.context,
                    operation.owner,operation._support_evidence[second.root],GeometryTolerances())
                self.assertEqual(before,(build.call_count,rank.call_count))

    def test_first_complete_body_is_localized_without_rewriting_either_raw_source(self):
        with template_sources() as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            first,second=(operation._roots[g.key] for g in groups)
            originals=tuple(tuple(raw.binary64 for raw in r.bundle.raw) for r in (first,second))
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            self.assertIsInstance(geometry,_CornerBraceTemplateGeometry)
            self.assertEqual((),geometry.pairs)
            self.assertEqual(2,len(geometry.tracks))
            body,=geometry.bodies
            self.assertAlmostEqual(300.,body.rail_separation_mm)
            self.assertTrue(all(abs(p[0]-4850.)<1e-8 for p in body.midline))
            self.assertAlmostEqual(1600.,math.dist(*body.midline))
            self.assertEqual(second.bundle.source_handles,body.source_handles)
            self.assertTrue(all(f.source_handle==roots[1].dxf.handle for f in body.fragments))
            self.assertEqual(originals,tuple(tuple(raw.binary64 for raw in r.bundle.raw) for r in (first,second)))
            self.assertEqual(1,len(geometry.unit_plan.units))
            self.assertEqual('block_definition_single_unit_template',geometry.unit_plan.units[0].proof_kind)

    def test_no_template_is_created_for_ties_multiple_units_or_missing_current_relationship(self):
        with template_sources() as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            route=operation._roots[groups[0].key]
            bad_routes=[replace(route,body_ranking=replace(route.body_ranking,active_signatures=())),
                replace(route,unit_plan=replace(route.unit_plan,units=route.unit_plan.units*2)),
                replace(route,ownership_blocked=True)]
            for bad in bad_routes:
                with self.assertRaises(_CornerBraceTemplateMiss):
                    _make_block_body_template(source(0),bad,roles,GeometryTolerances(),
                        operation._support_evidence[route.root],generation=1)
            with self.assertRaisesRegex(_CornerBraceTemplateMiss,'current_finite_relationship'):
                _make_block_body_template(source(0),route,{**roles,'strut':[]},GeometryTolerances(),
                    operation._support_evidence[route.root],generation=1)
            # Original singleton unproved contours are not a new prototype gate.
            self.assertTrue(any(c.status!='proved' for c in route.computation.assessment.components))
            self.assertIsNotNone(_make_block_body_template(source(0),route,roles,GeometryTolerances(),
                operation._support_evidence[route.root],generation=1))

    def test_positive_gap_changes_current_support_piece_count_without_copying_the_first_union(self):
        gap=math.nextafter(300.,math.inf)
        lines=(((0.,0.),(300.,0.)),((gap,0.),(600.,0.)),((0.,300.),(600.,300.)),
               ((0.,0.),(0.,300.)),((600.,0.),(600.,300.)))
        with template_sources(lines=lines,placements=((100000.,0.),(0.,0.)),second_rotation=0.) as values:
            _doc,roots,groups,operation,source=values
            roles=activate(operation,roots,local_strut=800.)
            first,second=(operation._roots[g.key] for g in groups)
            self.assertEqual(len(first.bundle.supports)+1,len(second.bundle.supports))
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            self.assertEqual(len(second.bundle.supports),len(geometry.sources))
            side=min(geometry.bodies[0].rail_tracks,key=lambda t:min(p[1] for f in t.fragments for p in f.line))
            self.assertEqual(2,len(side.fragments))
            segments=sorted((min(p[0] for p in f.line),max(p[0] for p in f.line)) for f in side.fragments)
            self.assertLess(segments[0][1],segments[1][0])
            self.assertEqual(300.,segments[0][1])
            self.assertEqual(gap,segments[1][0])

    def test_current_relationships_and_visible_length_are_remeasured_from_actual_sides(self):
        import dxf_import.corner_brace_recognition as core
        with template_sources() as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            first,second=(operation._roots[g.key] for g in groups)
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            view=core._canonical_body_measurement_projection(geometry.bodies[0],GeometryTolerances())
            walers=tuple(core._finite_member_from_candidate('waler',m) for m in roles['waler'])
            struts=tuple(core._finite_member_from_candidate('strut',m) for m in roles['strut'])
            admitted=core._admit_corner_brace_body(view,walers,struts,GeometryTolerances())
            self.assertTrue(admitted.admitted)
            self.assertEqual(('waler-1',),admitted.relationships[0].waler_source_handles)
            self.assertEqual(('strut-1',),admitted.relationships[0].strut_source_handles)
            self.assertAlmostEqual(2000.,admitted.expected_span_mm)
            self.assertEqual((1600.,1600.),admitted.visible_lengths_mm)
            missing=core._admit_corner_brace_body(view,walers,(),GeometryTolerances())
            self.assertFalse(missing.admitted)
            self.assertEqual(('zero_finite_relationships',),missing.rejection_reasons)
            competing=replace(struts[1],source_handles=('OTHER-CURRENT-STRUT',))
            ambiguous=core._admit_corner_brace_body(view,walers,(*struts,competing),GeometryTolerances())
            self.assertFalse(ambiguous.admitted)
            self.assertEqual(('multiple_finite_relationships',),ambiguous.rejection_reasons)

    def test_current_extension_limit_and_visible_threshold_are_not_template_tolerances(self):
        import dxf_import.corner_brace_recognition as core
        from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
        with template_sources() as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots)
            first,second=(operation._roots[g.key] for g in groups)
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            body=core._canonical_body_measurement_projection(geometry.bodies[0],GeometryTolerances())
            walers=tuple(core._finite_member_from_candidate('waler',m) for m in roles['waler'])
            for y,accepted in ((6200.,True),(math.nextafter(6200.,math.inf),False)):
                current=_member_candidate((3700.,y),(6000.,y),handle='CURRENT')
                strut=core._finite_member_from_candidate('strut',current)
                admission=core._admit_corner_brace_body(body,walers,(strut,),GeometryTolerances())
                self.assertEqual(accepted,admission.admitted)
        rectangle=(((0.,0.),(600.,0.)),((0.,300.),(600.,300.)),
                   ((0.,0.),(0.,300.)),((600.,0.),(600.,300.)))
        with template_sources(lines=rectangle) as (_doc,roots,groups,operation,source):
            roles=activate(operation,roots,local_strut=800.)
            first,second=(operation._roots[g.key] for g in groups)
            template=_make_block_body_template(source(0),first,roles,GeometryTolerances(),
                operation._support_evidence[first.root],generation=1)
            geometry=_apply_block_body_template(template,source(1),second.bundle,second.context,
                operation.owner,operation._support_evidence[second.root],GeometryTolerances())
            body=core._canonical_body_measurement_projection(geometry.bodies[0],GeometryTolerances())
            w=core._finite_member_from_candidate('waler',_member_candidate((3700.,3400.),(6000.,3400.),handle='W'))
            s=core._finite_member_from_candidate('strut',_member_candidate((3700.,5200.),(6000.,5200.),handle='S'))
            equal=core._admit_corner_brace_body(body,(w,),(s,),GeometryTolerances())
            self.assertEqual(600.,equal.visible_threshold_mm)
            self.assertEqual((600.,600.),equal.visible_lengths_mm)
            self.assertFalse(equal.admitted)
            self.assertIn('visible_length_below_minimum',equal.rejection_reasons)


if __name__=='__main__':unittest.main()
