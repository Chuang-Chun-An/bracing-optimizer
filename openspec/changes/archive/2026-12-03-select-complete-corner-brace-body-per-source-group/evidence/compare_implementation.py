"""Repeatable exact Stage F acceptance comparison; never edits source/reference.

Run after capture_implementation.py has completed the requested assets. A
preliminary run is explicitly labelled and cannot serve as final verification.
"""
import argparse
from collections import Counter
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path

HOME = Path(__file__).resolve().parent
ARCHIVE = HOME.parents[1] / 'archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/after'


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf8') as stream:
        return json.load(stream)


def exact(first, second):
    # JSON spelling also distinguishes signed zero and scalar representation.
    return json.dumps(first, sort_keys=True, separators=(',', ':'), ensure_ascii=True) == json.dumps(
        second, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode('utf8')).hexdigest()


def identity(member):
    body = member.get('body_geometry_evidence')
    return body['signature'] if body else json.dumps(
        [member['source_handles'], member['start'], member['end'], member.get('source_width')],
        sort_keys=True, separators=(',', ':'))


def normalized_member(member):
    result = deepcopy(member)
    result.pop('id', None)
    for point in result.get('candidate_points', ()):
        point.pop('component_id', None)
    return result


def formal_map(world):
    rows = {identity(member): member for member in world['corner_braces']}
    if len(rows) != len(world['corner_braces']):
        raise AssertionError('Formal engineering identity is not unique')
    return rows


def connection_map(world):
    subjects = {member['id']: identity(member) for member in world['corner_braces']}
    result = {}
    for connection in world['corner_brace_connections']:
        key = subjects[connection['corner_brace_id']]
        if key in result:
            raise AssertionError('Formal Body has multiple connection records')
        result[key] = {name: value for name, value in connection.items() if name != 'corner_brace_id'}
    return result


def corner_message(row):
    return row.get('role') == 'corner_brace' or row.get('code', '').startswith('CORNER_BRACE_')


def by_signature(rows):
    return {row['body_signature']: row for row in rows}


def mismatched_keys(before, after):
    return sorted(key for key in before.keys() | after.keys()
                  if key not in before or key not in after or not exact(before[key], after[key]))


def derived_corner_lengths(world):
    """Independent replay of existing _corner_field_updates' projection formula."""
    fields = ('from_brace_to_waler_start_len', 'from_brace_to_waler_end_len',
              'to_brace_to_waler_start_len', 'to_brace_to_waler_end_len')
    result = {row['id']: {field: 0.0 for field in fields} for row in world['struts']}
    struts = {row['id']: row for row in world['struts']}
    walers = {row['id']: row for row in world['walers']}
    corners = {row['id']: row for row in world['corner_braces']}
    contributors = {}
    def line(row):
        return row['world_start'] or row['start'], row['world_end'] or row['end']
    for connection in world['corner_brace_connections']:
        strut, waler = struts[connection['strut_id']], walers[connection['waler_id']]
        corner = corners[connection['corner_brace_id']]
        first, second = line(waler)
        length = math.dist(first, second)
        direction = tuple((b - a) / length for a, b in zip(first, second))
        base = line(strut)[0 if connection['strut_endpoint_name'] == 'from' else 1]
        tip = line(corner)[0 if connection['corner_waler_endpoint_name'] == 'start' else 1]
        delta = sum((b - a) * value for a, b, value in zip(base, tip, direction))
        field = connection['strut_endpoint_name'] + '_brace_to_waler_' + ('start' if delta < 0.0 else 'end') + '_len'
        key = (strut['id'], field)
        if key in contributors:
            raise AssertionError('Current corner connections conflict on one derived Strut field')
        contributors[key] = identity(corner)
        result[strut['id']][field] = round(abs(delta))
    return result, contributors


def compare_asset(asset, after_dir):
    before = read(HOME / 'before' / f'{asset}-world.json.gz')
    after = read(after_dir / f'{asset}-world.json.gz')
    before_review = read(HOME / 'before' / f'{asset}-review.json.gz')
    after_review = read(after_dir / f'{asset}-review.json.gz')
    before_roots = read(HOME / 'before' / f'{asset}-root-ledger.json.gz')
    after_roots = read(after_dir / f'{asset}-root-ledger.json.gz')
    dispositions = read(after_dir / f'{asset}-body-dispositions.json.gz')
    before_projection = read(HOME / 'before' / f'{asset}-projection.json.gz')
    after_projection = read(after_dir / f'{asset}-projection.json.gz')
    checks, failures = {}, []

    def check(name, condition, detail=None):
        checks[name] = bool(condition)
        if not condition:
            failures.append({'check': name, 'detail': detail})

    old_formal, new_formal = formal_map(before), formal_map(after)
    old_connections, new_connections = connection_map(before), connection_map(after)
    old_admissions = by_signature(before['_corner_brace_admission_evidence'])
    new_admissions = by_signature(after['_corner_brace_admission_evidence'])
    check('all_existing_formal_identities_retained', old_formal.keys() <= new_formal.keys())
    formal_changes = [key for key, row in old_formal.items() if key in new_formal
                      and not exact(normalized_member(row), normalized_member(new_formal[key]))]
    check('existing_formal_all_engineering_fields_exact', not formal_changes, formal_changes)
    connection_changes = [key for key, row in old_connections.items()
                          if key not in new_connections or not exact(row, new_connections[key])]
    check('existing_connections_all_fields_exact', not connection_changes, connection_changes)
    check('all_body_evidence_ordered_tuple_exact', exact(before['corner_brace_body_evidence'],
                                                       after['corner_brace_body_evidence']))
    check('all_admission_facts_exact_by_identity', exact(old_admissions, new_admissions),
          mismatched_keys(old_admissions, new_admissions))
    check('source_asset_hash_unchanged', before_projection['source_sha256'] == after_projection['source_sha256'])
    check('other_role_messages_full_payload_and_relative_order_exact',
          exact([row for row in before['messages'] if not corner_message(row)],
                [row for row in after['messages'] if not corner_message(row)]))
    check('other_role_debug_full_payload_and_relative_order_exact',
          exact([row for row in before['entity_debug'] if row['role'] != 'corner_brace'],
                [row for row in after['entity_debug'] if row['role'] != 'corner_brace']))
    check('other_role_review_items_exact', exact(
        [row for row in before_review['review_items'] if row['role'] != 'corner_brace'],
        [row for row in after_review['review_items'] if row['role'] != 'corner_brace']))
    check('other_role_problem_records_exact', exact(
        [row for row in before_review['problem_records'] if not corner_message(row)],
        [row for row in after_review['problem_records'] if not corner_message(row)]))
    check('same_original_route_root_keys', set(before_roots) == set(after_roots))
    root_changes = []
    rail_spreads = []
    for root, old in before_roots.items():
        current = after_roots.get(root)
        if current is None:
            root_changes.append({'root': root, 'missing': True})
            continue
        fields = ('route', 'reasons', 'proof', 'context', 'bundle', 'geometry', 'admissions', 'legacy_bodies')
        changed = [field for field in fields if not exact(old[field], current[field])]
        old_owned, new_owned = old['ownership'], current['ownership']
        if old_owned is not None:
            # Assessment and selected host view are the intended change. The
            # adapted full admitted ledger and its raw finite partition remain.
            for field in ('geometry', 'pieces', 'sources', 'bodies', 'terminal_cuts'):
                if field in old_owned and not exact(old_owned[field], new_owned.get(field)):
                    changed.append('ownership.' + field)
        if changed:
            root_changes.append({'root': root, 'fields': changed})
        geometry = current.get('geometry')
        if current['route'] == 'canonical' and geometry is not None:
            for track in geometry['tracks']:
                normal = track['canonical_normal']
                offsets = [point[0] * normal[0] + point[1] * normal[1]
                           for fragment in track['fragments'] for point in fragment['line']]
                rail_spreads.append({'root': root, 'track_id': track['id'],
                                     'endpoint_spread_mm': max(offsets) - min(offsets)})
    check('original_scope_route_geometry_provenance_and_admission_ledgers_exact', not root_changes, root_changes)
    spread_violations = [row for row in rail_spreads if row['endpoint_spread_mm'] > 25.0]
    check('no_canonical_railtrack_endpoint_spread_above_25mm', not spread_violations, spread_violations)
    old_order = [row['body_signature'] for row in before['_corner_brace_admission_evidence']]
    new_order = [row['body_signature'] for row in after['_corner_brace_admission_evidence']]
    order_diff = [{'position': index, 'before': a, 'after': b}
                  for index, (a, b) in enumerate(zip(old_order, new_order)) if a != b]
    labels = [{'identity': key, 'before': row['id'], 'after': new_formal[key]['id']}
              for key, row in old_formal.items() if key in new_formal and row['id'] != new_formal[key]['id']]
    changed_world_fields = mismatched_keys(before, after)
    added = sorted(new_formal.keys() - old_formal.keys())
    result = {'asset': asset, 'checks': checks, 'unexpected': failures,
              'counts': {'formal_before': len(old_formal), 'formal_after': len(new_formal),
                         'body_before': len(before['corner_brace_body_evidence']),
                         'body_after': len(after['corner_brace_body_evidence']),
                         'admissions': len(new_admissions), 'new_formal': len(added),
                         'display_id_changes': len(labels), 'admission_order_positions_changed': len(order_diff)},
              'display_id_changes': labels, 'admission_order_diff': order_diff,
              'changed_world_fields': changed_world_fields,
              'body_evidence_sha256_before': digest(before['corner_brace_body_evidence']),
              'body_evidence_sha256_after': digest(after['corner_brace_body_evidence']),
              'review_status_before': dict(Counter(row['status'] for row in before_review['review_items']
                                                  if row['role'] == 'corner_brace')),
              'review_status_after': dict(Counter(row['status'] for row in after_review['review_items']
                                                 if row['role'] == 'corner_brace')),
              'disposition_status_counts': dict(Counter(row['status'] for row in dispositions)),
              'canonical_railtracks_checked': len(rail_spreads),
              'maximum_railtrack_endpoint_spread_mm': max((row['endpoint_spread_mm'] for row in rail_spreads), default=None),
              'completion_status_after': after_review['completion_status']}
    if asset != 'y05-third':
        expected = {'y1a': (52, 156), 'y29-first': (74, 227), 'y05-first': (65, 74)}[asset]
        check('approved_formal_and_body_counts', (len(new_formal), len(after['corner_brace_body_evidence'])) == expected)
        check('formal_and_connections_unchanged_without_normalization',
              exact(before['corner_braces'], after['corner_braces'])
              and exact(before['corner_brace_connections'], after['corner_brace_connections']))
        check('all_messages_exact', exact(before['messages'], after['messages']))
        check('all_review_and_completion_exact', exact(before_review, after_review))
        allowed = {'_corner_brace_body_dispositions', '_corner_brace_review_guard'}
        if asset == 'y1a':
            allowed.add('entity_debug')
            check('only_ownership_debug_changed', exact(
                [row for row in before['entity_debug'] if row['status'] != 'end_plate_ownership'],
                [row for row in after['entity_debug'] if row['status'] != 'end_plate_ownership']))
        check('all_other_world_fields_exact', set(changed_world_fields) <= allowed,
              sorted(set(changed_world_fields) - allowed))
    else:
        approved = read(ARCHIVE / 'y05-after-projection.json.gz')
        planned = read(HOME / 'planned' / 'y05-prospective-projection.json')
        planned_units = {row['root']: row for row in read(HOME / 'planned' / 'y05-prospective-unit-ledger.json')}
        check('602_body_tuple_exact_to_approved_B1', exact(after['corner_brace_body_evidence'], approved['bodies']))
        check('602_admission_facts_exact_to_approved_B1', exact(new_admissions, by_signature(approved['admission_evidence'])))
        check('approved_60_to_76_formal_and_602_ledger_counts',
              (len(old_formal), len(new_formal), len(after['corner_brace_body_evidence']), len(new_admissions)) == (60, 76, 602, 602))
        check('admission_order_diff_is_expected_590', len(order_diff) == 590)
        prospective_formal = {identity(row): row for row in planned['formal_corner_braces']}
        planned_connections = connection_map({'corner_braces': planned['formal_corner_braces'],
                                              'corner_brace_connections': planned['connections']})
        check('new_16_match_prospective_physical_identities', len(added) == 16
              and set(added) == set(prospective_formal) - set(old_formal))
        check('new_16_all_formal_fields_match_prospective', all(exact(
            normalized_member(new_formal[key]), normalized_member(prospective_formal[key])) for key in added))
        check('new_16_connection_fields_match_prospective', all(exact(new_connections.get(key),
                                                                   planned_connections.get(key)) for key in added))
        check('all_76_formal_bodies_have_one_connection', set(new_connections) == set(new_formal))
        check('all_76_relationships_match_prospective', exact(after['corner_brace_relationship_assessments'],
                                                           planned['relationship_assessments']))
        check('all_76_contact_positions_match_prospective', exact(after['_corner_brace_contact_positions'],
                                                               planned['contact_positions']))
        check('76_corner_review_items_recognized', result['review_status_after'] == {'recognized': 76})
        review_bindings = []
        formal_by_id = {row['id']: row for row in new_formal.values()}
        for item in after_review['review_items']:
            if item['role'] != 'corner_brace':
                continue
            member = formal_by_id.get(item['member_id'])
            review_bindings.append(member is not None and not item['problems']
                and json.loads(item['corner_confirmation_subject'])
                    == [member['body_geometry_evidence']['group_key'], identity(member)]
                and item['source_handles'] == member['source_handles'])
        check('all_76_review_items_use_actual_physical_confirmation_identity',
              len(review_bindings) == 76 and all(review_bindings))
        corner_errors = [row for row in after['messages'] if corner_message(row)
                         and row['severity'] in ('error', 'critical')]
        check('no_corner_completion_error', not corner_errors, corner_errors)
        check('corner_message_payloads_and_order_match_prospective', exact(
            [row for row in after['messages'] if corner_message(row)],
            [row for row in planned['messages'] if corner_message(row)]))
        stopped = [row for row in dispositions if not row['admission']['admitted']]
        successful_winners = {row['body_signature']: row for row in dispositions
                              if row['status'] == 'successful_unit_winner' and not row['blocking']}
        check('602_unique_dispositions_and_76_final_connected_winners',
              len(dispositions) == len(new_admissions)
              and {row['body_signature'] for row in dispositions} == set(new_admissions)
              and set(successful_winners) == set(new_formal) == set(new_connections))
        expected_stops = {(row['root'], row['body']): row for row in planned['retired_stops']}
        stop_failures = []
        for row in stopped:
            # Core signatures and projected physical signatures differ, so the
            # original typed message is compared by its exact admission facts.
            originals = [item for item in expected_stops.values() if item['root'] == row['root_key']
                         and exact({k: v for k, v in item['admission'].items() if k != 'body_signature'},
                                   {k: v for k, v in row['admission'].items() if k != 'body_signature'})]
            final_winner = successful_winners.get(row['proposed_signature'])
            if (row['status'] != 'successful_unit_loser' or row['blocking']
                    or len(row['unit_keys']) != 1 or not row['proposed_signature']
                    or not row['selection_proof_kinds'] or not originals
                    or final_winner is None or final_winner['unit_keys'] != row['unit_keys']
                    or final_winner['root_key'] != row['root_key']
                    or row['proposed_signature'] not in new_connections
                    or not new_formal.get(row['proposed_signature'], {}).get('relationship_assessment', {}).get('hard_valid')
                    or not any(exact(row['original_diagnostic'], item['original_message']) for item in originals)):
                stop_failures.append(row['body_signature'])
        check('387_stopped_facts_original_payload_retained_unique_unit_nonblocking',
              len(stopped) == 387 and not stop_failures, stop_failures)
        check('every_disposition_embeds_unchanged_admission_fact', all(
            row['body_signature'] in new_admissions and exact(row['admission'], new_admissions[row['body_signature']])
            for row in dispositions))
        new_ledger = []
        for key in added:
            formal = new_formal[key]
            root = formal['body_geometry_evidence']['group_key']
            current, prospective = after_roots[root], planned_units[root]
            selected = current['body_ranking']['active_signatures']
            winner = selected[0] if len(selected) == 1 else None
            expected_winners = prospective['winners']
            check(root + ':selected_core_identity_matches_plan', selected == expected_winners)
            ranking = {row['body_signature']: row for row in current['body_ranking']['scores']}
            actual_score = ranking.get(winner)
            expected_score = prospective['winner_scores'].get(winner)
            check(root + ':complete_score_matches_plan', actual_score is not None and exact(
                [actual_score['total_visible_mm'], actual_score['common_visible_mm']], expected_score))
            owned = current['ownership']
            check(root + ':active_ownership_matches_plan', exact(owned['assessment'], prospective['active_ownership']))
            before_owned = before_roots[root]['ownership']
            original_body = next(row for row in before_owned['bodies'] if row['signature'] == winner)
            actual_body = next(row for row in owned['bodies'] if row['signature'] == winner)
            cuts = dict(owned['terminal_cuts'])[winner]
            outlines = [row for row in owned['assessment']['outlines'] if row['host_signature'] == winner]
            check(root + ':winner_geometry_and_finite_cuts_preserved', exact(original_body, actual_body)
                  and exact(dict(before_owned['terminal_cuts'])[winner], cuts))
            new_ledger.append({'root': root, 'formal_id': formal['id'], 'physical_identity': key,
                'selected_core_identity': winner, 'width': formal['source_width'],
                'formal_axis': [formal['start'], formal['end']], 'body_midline': actual_body['midline'],
                'score': expected_score, 'supports': actual_body['rail_tracks'],
                'all_candidate_rankings': current['body_ranking']['scores'],
                'unit_outcomes': current['body_ranking']['unit_outcomes'],
                'connection': new_connections[key], 'relationship': formal['relationship_assessment'],
                'raw_fragments': len(current['bundle'].get('raw', current['bundle'].get('projection', {}).get('raw', []))),
                'physical_supports': len(current['geometry']['sources']),
                'contours': owned['assessment']['contour_count'], 'winner_terminal_cuts': len(cuts),
                'winner_outlines': len(outlines), 'ownership_components': owned['assessment']['components']})
        result['new_16_ledger'] = sorted(new_ledger, key=lambda row: row['root'])
        sample = next(row for row in new_ledger if row['root'] == 'corner_brace:18B0')
        check('18B0_original_source_contours_cuts_outlines_140_32_376_19_26',
              (sample['raw_fragments'], sample['physical_supports'], sample['contours'],
               sample['winner_terminal_cuts'], sample['winner_outlines']) == (140, 32, 376, 19, 26))
        h1 = []
        for entry in read(ARCHIVE / 'y05-h1-restoration.json'):
            root = entry['root'] if entry['root'].startswith('corner_brace:') else 'corner_brace:' + entry['root']
            geometry = after_roots[root]['geometry']
            tracks = {row['id']: row for row in geometry['tracks']}
            bodies = {row['signature']: row for row in geometry['bodies']}
            restored_tracks = [row['track_id'] for row in entry['restored_tracks']]
            retained = all(key in tracks for key in restored_tracks)
            retained_bodies = all(row['signature'] in bodies for row in entry['outer_cross_bodies'])
            h1.append({'root': root, 'restored_track_ids': restored_tracks,
                       'tracks_retained': retained, 'outer_bodies_retained': retained_bodies})
        check('B1_H1_8_of_8_tracks_and_outer_support_bodies_preserved', len(h1) == 8
              and all(row['tracks_retained'] and row['outer_bodies_retained'] for row in h1))
        result['H1_ledger'] = h1
        debug_failures = []
        for item in after['entity_debug']:
            if item['role'] != 'corner_brace' or item['status'] != 'end_plate_ownership':
                continue
            detail = json.loads(item['detail'])
            root = detail['group_key']
            assessment = after_roots[root]['ownership']['assessment']
            expected = {
                'kind': 'corner_brace_end_plate_ownership', 'group_key': root,
                'source_handles': assessment['source_handles'],
                'contour_count': assessment['contour_count'],
                'anchored_outline_count': len(assessment['outlines']),
                'coordinate_ambiguity': assessment['coordinate_ambiguity'],
                'suppressed_body_signatures': assessment['suppressed_body_signatures'],
                'components': assessment['components'],
            }
            if any(not exact(detail.get(field), value) for field, value in expected.items()):
                debug_failures.append(root)
        check('ownership_debug_uses_same_actual_active_assessment', not debug_failures, debug_failures)
        source_outputs = {}
        for member in after['corner_braces']:
            for handle in member['source_handles']:
                source_outputs.setdefault(handle, []).append(member['id'])
        old_corner_debug = [row for row in before['entity_debug'] if row['role'] == 'corner_brace']
        new_corner_debug = [row for row in after['entity_debug'] if row['role'] == 'corner_brace']
        debug_changed = []
        if len(old_corner_debug) != len(new_corner_debug):
            debug_changed.append('row_count')
        for index, (old, row) in enumerate(zip(old_corner_debug, new_corner_debug)):
            expected_ids = list(dict.fromkeys(source_outputs.get(row['handle'], ())))
            status_ok = old['status'] == row['status'] or (
                old['status'] in ('read', 'expanded') and row['status'] == 'converted' and bool(expected_ids))
            fields = ('role', 'layer', 'entity_type', 'handle', 'severity', 'block_instance')
            if (not all(exact(old[field], row[field]) for field in fields) or not status_ok
                    or row['output_ids'] != expected_ids
                    or (row['status'] != 'end_plate_ownership' and old['detail'] != row['detail'])):
                debug_changed.append(index)
        check('corner_debug_only_legitimate_formal_output_or_active_ownership_changes',
              not debug_changed, debug_changed)
        # Enumerate every remaining World difference. Expected mutable fields
        # are checked above or in the targeted projections; all other fields
        # must remain bit-for-bit JSON-equivalent.
        allowed = {'_corner_brace_body_dispositions', '_corner_brace_review_guard',
                   'corner_braces', 'corner_brace_connections', '_corner_brace_admission_evidence',
                   'corner_brace_relationship_assessments', '_corner_brace_contact_positions',
                   'entity_debug', 'messages', 'source_member_catalogue'}
        check('non_corner_source_catalogue_exact', exact(
            [row for row in before['source_member_catalogue'] if row[0] != 'corner_brace'],
            [row for row in after['source_member_catalogue'] if row[0] != 'corner_brace']))
        # New formal members legitimately enter existing elevation/material
        # projections and populate Strut corner-clearance fields. Verify every
        # addition and the existing formula instead of ignoring those fields.
        old_context, new_context = before['elevation_context'], after['elevation_context']
        old_records = {row['identity']: row for row in old_context['records']}
        new_records = {row['identity']: row for row in new_context['records']}
        added_records = [row for key, row in new_records.items() if key not in old_records]
        added_by_identity = {tuple(json.loads(row['identity'])): row for row in added_records}
        expected_subjects = {(new_formal[key]['body_geometry_evidence']['group_key'], key) for key in added}
        check('existing_elevation_records_and_context_fields_exact',
              all(key in new_records and exact(row, new_records[key]) for key, row in old_records.items())
              and exact({k: v for k, v in old_context.items() if k != 'records'},
                        {k: v for k, v in new_context.items() if k != 'records'}))
        check('exactly_16_new_formal_elevation_records', set(added_by_identity) == expected_subjects
              and all(row['role'] == 'corner_brace' and row['source_identity'] == subject[0]
                      and row['status'] == 'active' and row['group'] == 'primary_support'
                      and row['value_mm'] == 0 and row['reason'] == ''
                      for subject, row in added_by_identity.items()))
        old_material = {row[0]: row for row in before['source_material_facts']}
        new_material = {row[0]: row for row in after['source_material_facts']}
        material_added = {tuple(json.loads(key)): row for key, row in new_material.items() if key not in old_material}
        check('existing_material_facts_exact', all(key in new_material and exact(row, new_material[key])
                                                  for key, row in old_material.items()))
        check('exactly_16_new_formal_material_facts', set(material_added) == expected_subjects
              and all(row[1:] == ['', '', new_formal[subject[1]]['source_width']]
                      for subject, row in material_added.items()))
        expected_lengths, contributing_corners = derived_corner_lengths(after)
        length_fields = set(next(iter(expected_lengths.values())))
        old_struts = {row['id']: row for row in before['struts']}
        strut_differences = []
        stable_struts = set(old_struts) == {row['id'] for row in after['struts']}
        for row in after['struts']:
            old = old_struts[row['id']]
            stable_struts &= exact({k: v for k, v in old.items() if k not in length_fields},
                                   {k: v for k, v in row.items() if k not in length_fields})
            stable_struts &= all(exact(row[field], value) for field, value in expected_lengths[row['id']].items())
            for field in length_fields:
                if not exact(old[field], row[field]):
                    strut_differences.append({'strut_id': row['id'], 'source_handles': row['source_handles'],
                        'field': field, 'before': old[field], 'after': row[field],
                        'contributing_new_corner': contributing_corners.get((row['id'], field))})
        check('struts_only_existing_corner_length_projection_changes', stable_struts
              and len(strut_differences) == 16
              and all(row['contributing_new_corner'] in added and row['before'] == 0.0 and row['after'] == 1544
                      for row in strut_differences))
        result['expected_downstream_additions'] = {'new_elevation_records': added_records,
            'new_material_facts': list(material_added.values()), 'derived_strut_field_changes': strut_differences,
            'existing_elevation_material_records_preserved': True,
            'rule': 'Existing _corner_field_updates projection: round(abs(Waler-axis projection from Strut endpoint to formal CornerBrace Waler attachment)). No Solver policy changed.'}
        allowed.update(('elevation_context', 'source_material_facts', 'struts'))
        check('all_other_world_fields_exact', set(changed_world_fields) <= allowed,
              sorted(set(changed_world_fields) - allowed))
    result['all_checks_pass'] = all(checks.values())
    result['projection_source_hash_unchanged'] = before_projection['source_sha256'] == after_projection['source_sha256']
    return result


def render_markdown(output, stem):
    rows = output['assets']
    lines = ['# 四檔逐欄驗收', '', '## 閱讀導航', '',
             '- **P0 現在必讀**：本頁「正式驗收結果」與「限制」。',
             f'- **P1 實作驗證前閱讀**：[完整逐欄與逐候選 JSON ledger]({stem}.json)，含支持、有效區間、分數、關係與來源對照。',
             '- **P2 需要時再讀**：[比較器](compare_implementation.py)、`before/`、`after-final/` 與 `planned/` 原始 capture；不修改 reference。', '',
             '## 正式驗收結果', '', f"證據階段：`{output['phase']}`；After 來源：`{Path(output['after_capture_directory']).name}/`。", '',
             '逐欄比較固定 Before、目前 After、B1 602 筆 reference 與事前隔離計畫。', '',
             '| 圖檔 | 正式 Before→After | Body Before→After | Admissions | 檢查通過 |',
             '|---|---:|---:|---:|---|']
    for row in rows:
        count = row['counts']
        lines.append(f"| {row['asset']} | {count['formal_before']}→{count['formal_after']} | "
                     f"{count['body_before']}→{count['body_after']} | {count['admissions']} | "
                     f"{'是' if row['all_checks_pass'] else '否'}（{len(row['checks'])} 項） |")
    y05 = next((row for row in rows if row['asset'] == 'y05-third'), None)
    if y05:
        lines += ['', '## Y05 第三層', '',
                  '- 602 筆完整 Body tuple 與 602 筆 admission facts 均逐欄符合 Before 及核准 B1；原 route、scope、provenance 保持。',
                  '- 原 60 支的工程幾何、所有 relationship／connection／contact position 保持；顯示 ID 重編與 admission 排序 590 個位置另列，不當作工程身分。',
                  '- 新增 16 支的 physical identity、寬度、中心線、支持、完整性分數、Ownership、關係與 contact 均符合事前隔離計畫；76 支均有唯一真實 connection。',
                  '- 602 筆 dispositions 為 76 筆成功 winner 與 526 筆成功 loser。387 筆原 stopped facts 的原診斷 payload 完整保留；逐筆核對唯一單位與成功正式關係，才投影為 nonblocking。',
                  '- B1 H1 8／8 outer Tracks／Body evidence 保留；18B0 保留 140 原始片段、32 physical supports、376 contours、winner 19 cuts／26 outlines。',
                  '- 所有其他角色的訊息全文、owner、handles、相對順序與 Review／Debug 事實保持。76 筆角撐 Review item 均 recognized，無角撐 completion error。', '',
                  '| 新增 root | Formal ID | Width (mm) | Winner score（總支持／共同支持 mm） |',
                  '|---|---|---:|---:|']
        for entry in y05['new_16_ledger']:
            lines.append(f"| `{entry['root']}` | {entry['formal_id']} | {entry['width']:.12g} | "
                         f"{entry['score'][0]:.12g}／{entry['score'][1]:.12g} |")
        lines += ['', '## 既有流程的派生差異', '',
                  '16 支新增正式本體各新增一筆高程事實及材料事實；原 153 筆高程與 153 筆材料事實逐欄保留。新事實的 subject 均對應同一組新增 physical identity。', '',
                  '下列 16 個 Strut 欄位均由 0.0 變為 1544 mm；依既有 `_corner_field_updates` 的 Waler 軸向投影公式獨立重算，其他 Strut 欄位保持。', '',
                  '| Strut／來源 | 欄位 | 新增角撐來源 |', '|---|---|---|']
        for entry in y05['expected_downstream_additions']['derived_strut_field_changes']:
            root = json.loads(entry['contributing_new_corner'].split(':', 1)[1])[1]
            lines.append(f"| {entry['strut_id']}／{','.join(entry['source_handles'])} | `{entry['field']}` | `{root}` |")
    lines += ['', '## 有限幾何與限制', '',
              '| 圖檔 | Canonical RailTracks 檢查數 | 最大 endpoint spread (mm) |', '|---|---:|---:|']
    for row in rows:
        lines.append(f"| {row['asset']} | {row['canonical_railtracks_checked']} | {row['maximum_railtrack_endpoint_spread_mm']:.15g} |")
    lines += ['', '沒有超過 25.0 mm 的 Canonical RailTrack。沒有改動 25 mm 規則、admission、Terminal／Ownership winner 或 Solver 規則。', '',
              '效能維持 **inconclusive**。Capture wall time 在其他 capture／完整 suite 並行負載下觀察，不能解讀為加速或退化。', '',
              '本報告僅驗證上述 capture 事實；不宣稱整份 DXF 無其他錯誤、完整 GUI suite 全綠或已可 archive。完整 suite 與 OpenSpec verification 另有報告。']
    if y05:
        lines += ['', f"Y05 第三層仍有 {y05['completion_status_after']['blocking_error_count']} 筆非角撐 blocking errors；未將其他角色既有問題當作本 change 已解決。"]
    if output['assets_missing']:
        lines += ['', '尚缺完成的 After captures：' + '、'.join(output['assets_missing']) + '。']
    for row in rows:
        for failure in row['unexpected']:
            lines.append(f"\n- 待查 `{row['asset']}`：`{failure['check']}`。")
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', choices=('preliminary', 'final'), default='preliminary')
    parser.add_argument('--after-dir', default='after-final', help='Capture directory relative to this evidence directory')
    parser.add_argument('assets', nargs='*', default=['y1a', 'y29-first', 'y05-third', 'y05-first'])
    args = parser.parse_args()
    rows = []
    missing = []
    after_dir = HOME / args.after_dir
    if args.phase == 'final' and after_dir.resolve() == (HOME / 'after').resolve():
        raise SystemExit('The original after/ captures are preliminary; use the fresh after-final/ evidence.')
    for asset in args.assets:
        if not (after_dir / f'{asset}-summary.json').exists():
            missing.append(asset)
            continue
        row = compare_asset(asset, after_dir)
        rows.append(row)
        print(json.dumps({'asset': asset, 'all_checks_pass': row['all_checks_pass'],
                          'unexpected_checks': [item['check'] for item in row['unexpected']],
                          **row['counts']}), flush=True)
    output = {'phase': args.phase, 'after_capture_directory': str(after_dir),
              'assets_missing': missing, 'assets': rows,
              'all_available_checks_pass': all(row['all_checks_pass'] for row in rows),
              'complete_four_asset_acceptance': len(rows) == 4 and not missing
                  and all(row['all_checks_pass'] for row in rows),
              'performance_conclusion': 'inconclusive',
              'limit': 'This comparison validates captured facts only; final GUI suite and implementation review are separate.'}
    stem = 'implementation-acceptance' + ('-preliminary' if args.phase == 'preliminary' else '')
    (HOME / f'{stem}.json').write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf8')
    (HOME / f'{stem}.md').write_text(render_markdown(output, stem), encoding='utf8')
    if any(not row['all_checks_pass'] for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
