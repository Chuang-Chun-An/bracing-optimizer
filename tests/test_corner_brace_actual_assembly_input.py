"""Actual loose-LINE inputs retain constituent authority through the staged core.

S-BEAM is an explicit source-class control, not the default Y05 role map or
an assertion that these hypotheses are admitted/formal CornerBraces.
"""
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_body_selection import _source_raw_indices
from dxf_import.corner_brace_recognition import _canonical_terminal_cuts
from dxf_import.corner_brace_replay_trace import (
    _CornerBraceReplayOperation, _project_corner_brace_replay_trace,
    _corner_brace_replay_trace_valid,
)
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_geometry_support_from_group
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH, Y29_FIRST_FLOOR_DXF_PATH


T = GeometryTolerances()


def current_inputs(path, layers):
    importer = DXFImporter(path).read()
    workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
    roles = dict.fromkeys(layers, 'corner_brace')
    context = ElevationContext(prepare_unassigned_sources=True,
                              initial_source_values=workflow._new_source_values(roles))
    scopes = workflow._corner_brace_scope_context(roles, context, (), ())
    original, assembled = [], []
    for layer in layers:
        groups = importer._geometry_groups('corner_brace', layer,
            importer.entities_on_layer(layer), [], [], _scope_usages=roles)
        original.extend(groups)
        assembled.extend(importer._merge_related_line_groups(groups, T, elevation_context=context))
    return workflow, roles, context, scopes, tuple(original), tuple(assembled)


def stage_source(operation, importer, group, context):
    group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
        tuple(p.scope_evidence for p in group.primitives), operation.contexts)
    scope = None
    if group.constituent_groups:
        scope, reasons = importer._corner_brace_assembly_scope(group, operation.contexts, context, T)
        if reasons:
            raise AssertionError(('actual assembly scope', group.key, reasons))
    candidates, messages = operation._stage_source_candidates(group, T, _source_scope=scope)
    if candidates or messages:
        raise AssertionError(('source preparation must only defer', candidates, messages))
    return operation._roots[group.key]


class ActualAssemblyInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = current_inputs(Y05_THIRD_FLOOR_DXF_PATH, ('S-BEAM',))

    def assert_route_mapping(self, operation, route):
        bundle, scope = route.bundle, route.context
        group = route.deferred.group
        self.assertEqual('canonical', route.route)
        self.assertIs(bundle, route.deferred.input_bundle)
        self.assertTrue(operation._source_input_matches(group, bundle))
        self.assertIsNone(scope.elevation_owner)
        self.assertIsNone(scope.activity_owner)
        members = {g.key: g for g in group.constituent_groups}
        children = {s.root_key: s for s in scope.constituents}
        self.assertEqual(len(group.constituent_groups), len(members))
        self.assertEqual(len(scope.constituents), len(children))
        self.assertEqual(set(members), set(children))
        self.assertEqual(set(group.handles), {r.source_handle for r in bundle.raw})
        self.assertEqual(set(members), {r.leaf.root_key for r in bundle.raw})
        self.assertEqual(len(group.primitives), len(bundle.raw))
        mapped = set()
        for index, support in enumerate(bundle.supports):
            indices = _source_raw_indices(support, bundle, index)
            self.assertTrue(indices)
            mapped.update(indices)
            for raw_index in indices:
                raw = bundle.raw[raw_index]
                member, child = members[raw.leaf.root_key], children[raw.leaf.root_key]
                self.assertIn(raw.source_handle, member.handles)
                self.assertEqual(tuple(sorted(member.handles)), child.source_handles)
                self.assertEqual(raw.leaf, member.primitives[0].scope_evidence)
                self.assertIn(child, operation.contexts)
                self.assertNotEqual(group.key, raw.leaf.root_key)
        self.assertEqual(set(range(len(bundle.raw))), mapped)
        trace = _project_corner_brace_replay_trace(group, (scope,), operation=operation.owner.token,
            source_fingerprint=operation.owner.source_fingerprint)
        self.assertEqual((), trace.issues)
        self.assertTrue(_corner_brace_replay_trace_valid(trace, operation=operation.owner))
        self.assertEqual(bundle.raw, trace.raw)
        geometry = route.deferred.geometry
        self.assertEqual(tuple(s.line for s in bundle.supports), tuple(s.line for s in geometry.sources))
        by_id = {s.id: i for i, s in enumerate(geometry.sources)}

        def source_roots(identifier):
            index = by_id[identifier]
            return {bundle.raw[i].leaf.root_key for i in
                    _source_raw_indices(bundle.supports[index], bundle, index)}

        cuts = tuple(_canonical_terminal_cuts(body, geometry.sources, T) for body in geometry.bodies)
        for body, body_cuts in zip(geometry.bodies, cuts):
            rail_roots = set().union(*(source_roots(f.id) for track in body.rail_tracks
                                      for f in track.fragments))
            self.assertGreater(len(rail_roots), 1)
            for cut in body_cuts:
                self.assertTrue(source_roots(cut.carrier_id))
                self.assertGreater(len(rail_roots | source_roots(cut.carrier_id)), 1)
        return trace, cuts

    def test_all_current_assemblies_stage_with_complete_raw_and_cross_constituent_cuts(self):
        workflow, _, context, scopes, _, groups = self.inputs
        assemblies = tuple(g for g in groups if g.constituent_groups)
        # Actual current sources, not six mandatory formal models. The former
        # 20-handle location now has missing entities and several components.
        anchors = {'223C': (65, 1, 0), '1068': (59, 2, 4), '14CB': (8, 0, 0),
                   '14DA': (12, 0, 0), 'FC2': (2, 0, 0), 'FC3': (2, 0, 0), '1F7B': (2, 0, 0)}
        seen, traces = set(), []
        with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                _CornerBraceRecognitionOperation(owner, scopes) as operation, \
                patch('dxf_import.recognition._corner_brace_candidates_from_group',
                      side_effect=AssertionError('old recognizer forbidden')):
            for group in assemblies:
                with self.subTest(root=group.key):
                    leaves = tuple(p.scope_evidence for p in group.primitives)
                    route = stage_source(operation, workflow.importer, group, context)
                    trace, cuts = self.assert_route_mapping(operation, route)
                    traces.append(trace)
                    anchor, = (h for h in anchors if h in group.handles)
                    seen.add(anchor)
                    self.assertEqual(anchors[anchor], (len(route.bundle.raw),
                        len(route.deferred.geometry.bodies), sum(map(len, cuts))))
                    self.assertEqual(leaves, tuple(p.scope_evidence for p in group.primitives))
            self.assertEqual(set(anchors), seen)
        self.assertTrue(all(not _corner_brace_replay_trace_valid(v, operation=owner) for v in traces))
        self.assertEqual({}, operation._roots)
        self.assertIsNone(workflow.world_result)

    def test_actual_shared_saved_owner_preserves_geometry_and_all_original_leaf_roots(self):
        workflow, roles, context, scopes, _, groups = self.inputs
        for group in (g for g in groups if g.constituent_groups):
            with self.subTest(root=group.key):
                with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                        _CornerBraceRecognitionOperation(owner, scopes) as operation:
                    route = stage_source(operation, workflow.importer, group, context)
                    baseline = route.deferred.geometry
                source = 'corner_brace:' + '|'.join(sorted(group.handles))
                record = ElevationRecord(source, 'corner_brace', source, 'primary_support', 1375)
                saved = ElevationContext(records=(record,), preserved_subjects=frozenset((source,)),
                    source_bindings=tuple((m.key, source) for m in group.constituent_groups))
                saved_scopes = workflow._corner_brace_scope_context(roles, saved, (), ())
                rebuilt, = workflow.importer._merge_related_line_groups(group.constituent_groups, T,
                                                                       elevation_context=saved)
                self.assertEqual(group.key, rebuilt.key)
                with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                        _CornerBraceRecognitionOperation(owner, saved_scopes) as operation:
                    route = stage_source(operation, workflow.importer, rebuilt, saved)
                    self.assert_route_mapping(operation, route)
                    self.assertEqual(baseline, route.deferred.geometry)
                    self.assertTrue(all(c.elevation_owner == record.identity and c.authority == 'protected'
                                        for c in route.context.constituents))
                    self.assertEqual((record,), saved.records)

    def test_actual_saved_formal_and_catalogue_records_of_one_joined_source_prove_its_owner(self):
        # Legacy-elevation saves keep a formal and a catalogue Body record of
        # the full joined source; Resume reads that source as owner, picking no
        # record, and keeps the exact fresh geometry. Mixed status stays unproved.
        workflow, roles, context, scopes, _, groups = self.inputs
        for group in (g for g in groups if g.constituent_groups):
            with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                    _CornerBraceRecognitionOperation(owner, scopes) as operation:
                baseline = stage_source(operation, workflow.importer, group, context).deferred.geometry
            source = 'corner_brace:' + '|'.join(sorted(group.handles))

            def records(*statuses, values=(-3500, -3500)):
                return tuple(ElevationRecord(f'["{source}","{kind}"]', 'corner_brace', source,
                                             'primary_support', value, status, '')
                             for kind, value, status in zip(('BODY-PHYSICAL-V1:a', 'CORE-BODY:b'),
                                                            values, statuses))
            for status in ('active', 'requires_review'):
                with self.subTest(root=group.key, status=status):
                    saved = ElevationContext(records=records(status, status))
                    saved_scopes = workflow._corner_brace_scope_context(roles, saved, (), ())
                    rebuilt, = workflow.importer._merge_related_line_groups(
                        group.constituent_groups, T, elevation_context=saved)
                    with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                            _CornerBraceRecognitionOperation(owner, saved_scopes) as operation:
                        route = stage_source(operation, workflow.importer, rebuilt, saved)
                        if status == 'active':
                            self.assert_route_mapping(operation, route)
                        # requires_review keeps its existing elevation-review trace
                        # issue; the owner and computed geometry are still exact.
                        self.assertEqual(baseline, route.deferred.geometry)
                        self.assertTrue(all((c.elevation_owner, c.elevation_status) == (source, status)
                                            for c in route.context.constituents))
            for label, disagreeing in (('mixed_status', records('active', 'requires_review')),
                                       ('mixed_value', records('active', 'active', values=(0, 1375)))):
                with self.subTest(root=group.key, status=label):
                    mixed = ElevationContext(records=disagreeing)
                    mixed_scopes = workflow._corner_brace_scope_context(roles, mixed, (), ())
                    self.assertTrue(all(s.elevation_owner is None for s in mixed_scopes
                                        if s.source_handles[0] in group.handles))
                    scope, reasons = workflow.importer._corner_brace_assembly_scope(
                        group, mixed_scopes, mixed, T)
                    # Unproved constituent owners keep the joined reference a
                    # non-unique partition, so the union is refused before the owner gate.
                    self.assertIsNone(scope)
                    self.assertEqual(('partition_nonunique',), reasons)

    def test_actual_separate_saved_owners_do_not_reuse_former_assembly_even_at_equal_elevation(self):
        workflow, roles, _, _, _, groups = self.inputs
        for group in (g for g in groups if g.constituent_groups):
            for different_elevation in (False, True):
                with self.subTest(root=group.key, different_elevation=different_elevation):
                    records = tuple(sorted((ElevationRecord(m.key, 'corner_brace', m.key, 'primary_support',
                        1375 if different_elevation and i == 0 else 0)
                        for i, m in enumerate(group.constituent_groups)), key=lambda r: r.identity))
                    context = ElevationContext(records=records,
                        preserved_subjects=frozenset(r.source_identity for r in records))
                    scopes = workflow._corner_brace_scope_context(roles, context, (), ())
                    rebuilt = workflow.importer._merge_related_line_groups(group.constituent_groups, T,
                                                                          elevation_context=context)
                    self.assertEqual({m.key for m in group.constituent_groups}, {g.key for g in rebuilt})
                    self.assertTrue(all(not g.constituent_groups for g in rebuilt))
                    scope, reasons = workflow.importer._corner_brace_assembly_scope(group, scopes, context, T)
                    self.assertIsNone(scope)
                    self.assertEqual(('existing_assembly_owner_unproved',), reasons)
                    self.assertEqual(records, context.records)

    def test_real_y29_default_corner_layers_keep_their_existing_composites(self):
        workflow, _, context, scopes, _, groups = current_inputs(
            Y29_FIRST_FLOOR_DXF_PATH, ('ES_角撐', 'ES_角撐400'))
        assemblies = tuple(g for g in groups if g.constituent_groups)
        self.assertEqual(2, len(assemblies))
        with _CornerBraceReplayOperation(source_fingerprint=workflow.importer.source_fingerprint) as owner, \
                _CornerBraceRecognitionOperation(owner, scopes) as operation:
            for group in assemblies:
                route = stage_source(operation, workflow.importer, group, context)
                self.assert_route_mapping(operation, route)
                self.assertEqual(5, len(route.bundle.raw))
                self.assertEqual(1, len(route.deferred.geometry.bodies))
        self.assertIsNone(workflow.world_result)


if __name__ == '__main__':
    unittest.main()
