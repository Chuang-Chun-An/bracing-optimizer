"""Runtime source indices survive source-operation cleanup without authority."""
from dataclasses import FrozenInstanceError, asdict, fields, replace
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_body_disposition import (
    _corner_brace_root_source_audit,
    corner_brace_blocking_admissions,
    project_corner_brace_body_dispositions,
)
from dxf_import.corner_brace_body_ranking import _rank_corner_brace_body_units
from dxf_import.corner_brace_body_selection import _prove_corner_brace_body_units
from dxf_import.corner_brace_recognition import (
    _admit_corner_brace_body, _build_canonical_geometry,
    _canonical_body_measurement_projection, _CornerBraceFiniteMember,
)
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_tolerant_support import _tolerant_support_bundle_from_group
from tests.test_corner_brace_body_group_selection import _fixture, _prove, _rectangle
from tests.test_corner_brace_body_ranking import Y1A_FINITE_SUPPORTS, Y1A_MEMBERS
from tests.test_corner_brace_body_selection_activation import _workflow, ROLES, TOLERANCES
from tests.test_corner_brace_visible_support_geometry import scoped_group


def _attach(fixture):
    geometry, bundle, _context, admissions = fixture
    plan = _prove(fixture)
    ranking = _rank_corner_brace_body_units(geometry, plan, admissions)
    by_signature = {admission.body_signature: admission for admission in admissions}
    candidates = tuple(SimpleNamespace(
        corner_brace_body_evidence=body,
        corner_brace_admission_evidence=by_signature[body.signature],
    ) for body in geometry.bodies)
    _CornerBraceRecognitionOperation._attach_body_dispositions(
        candidates, plan, ranking, geometry, bundle,
    )
    return plan, tuple(candidate.corner_brace_body_disposition for candidate in candidates)


class RuntimeCornerBraceSourceAuditTests(unittest.TestCase):
    def test_actual_workflow_exit_keeps_shared_audit_and_original_selected_ids(self):
        workflow, _roots = _workflow()
        operations = []
        original_exit = _CornerBraceRecognitionOperation.__exit__

        def observe(operation, *args):
            try:
                return original_exit(operation, *args)
            finally:
                operations.append(operation)

        with patch.object(_CornerBraceRecognitionOperation, '__exit__', observe):
            workflow.recognize(ROLES)
        self.assertTrue(operations)
        self.assertTrue(all(not operation.active and not operation._roots for operation in operations))
        result = workflow.world_result
        rows = result._corner_brace_body_dispositions
        self.assertGreater(len(rows), 2)
        audit = rows[0].source_audit
        self.assertIsNotNone(audit)
        self.assertTrue(all(row.source_audit is audit for row in rows))
        bodies = {body.signature: body for body in result.corner_brace_body_evidence}
        indices = dict(audit.source_raw_indices)
        refs = {ref.raw_index: ref for ref in audit.raw_source_refs}
        units = {unit.unit_key: unit for unit in audit.units}
        for row in rows:
            self.assertTrue(row.body_signature.startswith('BODY-PHYSICAL-V1:'))
            expected = tuple(tuple(fragment.id for fragment in track.fragments)
                             for track in bodies[row.body_signature].rail_tracks)
            self.assertEqual(expected, row.selected_source_ids)
            for side in row.selected_source_ids:
                for source_id in side:
                    self.assertTrue(source_id.startswith('GEOMETRY:'))
                    self.assertTrue(indices[source_id])
                    self.assertTrue(any(source_id in units[key].source_ids for key in row.unit_keys))
                    for index in indices[source_id]:
                        self.assertTrue(refs[index].raw_id)
                        self.assertEqual(refs[index].leaf_handle, refs[index].instance_path[-1])
        projected = project_corner_brace_body_dispositions(result)
        self.assertEqual(len(rows), len(projected))
        self.assertEqual(asdict(audit), projected[0]['source_audit'])
        self.assertEqual([list(side) for side in rows[0].selected_source_ids],
                         projected[0]['selected_source_ids'])
        json.dumps(projected, allow_nan=False)

    def test_exact_duplicate_covered_sources_and_nested_lineage_are_frozen(self):
        lines, members = _rectangle(width=280.0)
        fixture = _fixture((*lines, lines[0], tuple(reversed(lines[0])),
                            ((100.0, 0.0), (300.0, 0.0))), (members,), nested=True)
        plan, rows = _attach(fixture)
        audit = rows[0].source_audit
        self.assertEqual(set(range(7)), {ref.raw_index for ref in audit.raw_source_refs})
        self.assertTrue(any(set(indices) == {0, 4, 5} for _source, indices in audit.source_raw_indices))
        # The real nested reflection introduces distinct WCS binary64 bits on
        # the covered subline. Preserve that original source independently.
        self.assertTrue(any(6 in indices for _source, indices in audit.source_raw_indices))
        self.assertTrue(all(len(ref.instance_path) == 3 for ref in audit.raw_source_refs))
        self.assertEqual(plan.units[0].raw_indices, audit.units[0].raw_indices)
        self.assertEqual(plan.units[0].principal_support_ids, audit.units[0].principal_support_ids)
        for target, name, value in ((audit, 'root_key', 'OTHER'),
                                    (audit.units[0], 'source_ids', ()),
                                    (audit.raw_source_refs[0], 'instance_path', ())):
            with self.assertRaises(FrozenInstanceError):
                setattr(target, name, value)
        self.assertFalse(any(name in asdict(audit) for name in ('operation', 'context', 'authority', 'geometry')))
        self.assertTrue(all(not hasattr(unit, 'body_signatures') for unit in audit.units))
        exact = _fixture((*lines, lines[0], tuple(reversed(lines[0])),
                           ((100.0, 0.0), (300.0, 0.0))), (members,))
        _exact_plan, exact_rows = _attach(exact)
        self.assertTrue(any(set(indices) == {0, 4, 5, 6}
                            for _source, indices in exact_rows[0].source_audit.source_raw_indices))

    def test_tolerant_aliases_include_contributors_outside_representative_atoms(self):
        lines, members = _rectangle()
        group, contexts = scoped_group((*lines, ((0.0, 5e-11), (1600.0, 5e-11))))
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner:
            bundle, reasons = _tolerant_support_bundle_from_group(group, contexts, owner=owner)
            self.assertEqual((), reasons)
            geometry = _build_canonical_geometry(group.key, tuple(sorted(group.handles)),
                                                 bundle.supports, TOLERANCES)
            walers = (_CornerBraceFiniteMember(('W',), members[0]),)
            struts = (_CornerBraceFiniteMember(('S',), members[1]),)
            admissions = tuple(_admit_corner_brace_body(
                _canonical_body_measurement_projection(body, TOLERANCES), walers, struts, TOLERANCES,
            ) for body in geometry.bodies)
            plan = _prove_corner_brace_body_units(geometry, bundle, contexts[0], admissions, TOLERANCES)
            self.assertTrue(plan.proved, plan.reasons)
            audit = _corner_brace_root_source_audit(geometry, bundle, plan)
            alias_source = next(source_id for source_id, indices in audit.source_raw_indices if 4 in indices)
            index = next(i for i, source in enumerate(geometry.sources) if source.id == alias_source)
            atom_indices = {raw for atom in bundle.supports[index].atoms for raw in atom.raw_indices}
            self.assertNotIn(4, atom_indices)
        self.assertFalse(owner.active)
        self.assertEqual({0, 4}, set(dict(audit.source_raw_indices)[alias_source]))
        self.assertEqual(group.primitives[4].scope_evidence.leaf_handle, audit.raw_source_refs[4].leaf_handle)
        self.assertEqual(set(range(5)), set(audit.units[0].raw_indices))

    def test_cross_unit_selected_sides_and_unassigned_sources_remain_distinct(self):
        fixture = _fixture(Y1A_FINITE_SUPPORTS, (Y1A_MEMBERS,))
        plan, rows = _attach(fixture)
        cross = [row for row in rows if len(row.unit_keys) == 2]
        self.assertEqual(4, len(cross))
        audit = cross[0].source_audit
        units = {unit.unit_key: set(unit.source_ids) for unit in audit.units}
        for row in cross:
            owners = tuple(tuple(key for key in row.unit_keys if set(side) <= units[key])
                           for side in row.selected_source_ids)
            self.assertEqual((1, 1), tuple(map(len, owners)))
            self.assertNotEqual(owners[0], owners[1])
        left, lm = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, rm = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        extra = (((0.0, 0.0), (0.0, 200.0)),)
        remaining_fixture = _fixture((*left, *right, *extra), (lm, rm))
        remaining_plan, remaining_rows = _attach(remaining_fixture)
        remaining = remaining_rows[0].source_audit
        self.assertEqual(remaining_plan.unassigned_source_ids, remaining.unassigned_source_ids)
        self.assertEqual(1, len(remaining.unassigned_source_ids))
        self.assertEqual((8,), dict(remaining.source_raw_indices)[remaining.unassigned_source_ids[0]])
        self.assertTrue(all(8 not in unit.raw_indices for unit in remaining.units))
        self.assertTrue(all(row.source_audit is remaining for row in remaining_rows))

    def test_audit_metadata_does_not_change_equality_blocking_cache_or_serializers(self):
        for parallel in (False, True):
            with self.subTest(parallel=parallel):
                workflow, _roots = _workflow(parallel=parallel)
                workflow.recognize(ROLES)
                result = workflow.world_result
                stripped = tuple(replace(row, selected_source_ids=(), source_audit=None)
                                 for row in result._corner_brace_body_dispositions)
                forged = tuple(replace(row, selected_source_ids=(('GEOMETRY:FORGED',),),
                                       source_audit=replace(row.source_audit, root_key='corner_brace:FORGED', units=()))
                               for row in result._corner_brace_body_dispositions)
                for changed_metadata in (stripped, forged):
                    self.assertEqual(result._corner_brace_body_dispositions, changed_metadata)
                    self.assertEqual(tuple(map(hash, result._corner_brace_body_dispositions)),
                                     tuple(map(hash, changed_metadata)))
                    control = replace(result, _corner_brace_body_dispositions=changed_metadata)
                    self.assertEqual(corner_brace_blocking_admissions(result), corner_brace_blocking_admissions(control))
                    self.assertEqual(workflow._corner_brace_cache_guard(result), workflow._corner_brace_cache_guard(control))
                    self.assertEqual(result.to_debug_dict(), control.to_debug_dict())
                state = json.dumps(workflow.serialize_review_state())
                for private_name in ('source_audit', 'selected_source_ids', 'raw_source_refs', 'source_raw_indices'):
                    self.assertNotIn(private_name, state)
                    self.assertNotIn(private_name, json.dumps(result.to_debug_dict()))
                semantic_fields = {entry.name for entry in fields(result._corner_brace_body_dispositions[0]) if entry.compare}
                self.assertNotIn('source_audit', semantic_fields)
                self.assertNotIn('selected_source_ids', semantic_fields)
                if parallel:
                    self.assertTrue(corner_brace_blocking_admissions(result))

    def test_projector_is_detached_and_has_no_live_source_unit_objects(self):
        workflow, _roots = _workflow()
        workflow.recognize(ROLES)
        result = workflow.world_result
        row = result._corner_brace_body_dispositions[0]
        projected = project_corner_brace_body_dispositions(result)[0]
        projected['source_audit']['root_key'] = 'CHANGED'
        projected['selected_source_ids'][0].append('CHANGED')
        self.assertNotEqual('CHANGED', row.source_audit.root_key)
        self.assertFalse(any('CHANGED' in side for side in row.selected_source_ids))
        self.assertTrue(all(not hasattr(row.source_audit, name)
                            for name in ('owner', 'operation', 'context', 'bundle', 'geometry')))


if __name__ == '__main__':
    unittest.main()
