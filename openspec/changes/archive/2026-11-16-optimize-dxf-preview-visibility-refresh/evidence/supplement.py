"""Observe current synthetic native fixture; never applies proposed strategy."""
from pathlib import Path
import copy
import json
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from test_dxf_preview_pan_prepared import PreparedNativePanTests
from dxf_import.preview_visibility import ElevationFilter
from dxf_import.preview import RenderDirty

rows = []
case = PreparedNativePanTests('test_direct_visibility_never_exposes_preloaded_geometry')
case.setUpClass()
try:
    case.setUp()
    d = case.d
    case.add_incoming_sources()
    for context in ('unfocused_error', 'focused_error', 'focused_member', 'selected_candidate', 'pending_tool'):
        d.focus_handles = {'ERR'} if context == 'focused_error' else set()
        d.focus_member_ids = {'W2'} if context == 'focused_member' else set()
        d.selection_state.selected_candidate_point_id = 'P1' if context == 'selected_candidate' else ''
        d.selection_state.mode = 'pick_start' if context == 'pending_tool' else 'idle'
        d.preview_elevation_filter = ElevationFilter()
        d.role_visibility_vars['waler'].set(True)
        d.role_visibility_vars['beam'].set(True)
        d.preview_view_bounds = (-1., 11., -2., 10.)
        d._draw_preview()
        case.pump()
        for name, choice in (('all_to_-3500', ElevationFilter('exact', -3500)),
                             ('-3500_to_-6000', ElevationFilter('exact', -6000)),
                             ('-6000_to_unset', ElevationFilter('unset')),
                             ('unset_to_all', ElevationFilter())):
            previous = copy.deepcopy(d.selection_state)
            count = d.performance_diagnostics.full_scene_rebuilds
            d._set_preview_elevation_filter(choice)
            gap_members = sorted(set(x[0] for x in d.canvas_member_hit_lines))
            case.pump()
            case.assert_normal_scene()
            outside = d._pan_coverage.outside_items(d.preview_view_bounds)
            rows.append(dict(context=context, action=name,
                full_count=d.performance_diagnostics.full_scene_rebuilds-count,
                normal_reference_equal=True, selection_equal=previous == d.selection_state,
                gap_members=gap_members, member_hits=sorted(set(x[0] for x in d.canvas_member_hit_lines)),
                error_hits=sorted(set(x[0] for x in d.canvas_error_source_hit_lines)),
                candidate_hits=sorted(set(x[0] for x in d.canvas_candidate_hit_points)),
                outside_hidden=all(d.canvas.itemcget(i,'state') == 'hidden' for i in outside)))
        for value in (False, True):
            count = d.performance_diagnostics.full_scene_rebuilds
            d.role_visibility_vars['beam'].set(value)
            d._on_preview_visibility_changed()
            case.pump()
            case.assert_normal_scene()
            rows.append(dict(context=context, action='beam_role_'+str(value),
                full_count=d.performance_diagnostics.full_scene_rebuilds-count,
                normal_reference_equal=True,
                error_hits=sorted(set(x[0] for x in d.canvas_error_source_hit_lines))))
finally:
    case.doCleanups()
    case.tearDown()
    case.tearDownClass()
    Path(__file__).with_name('synthetic-baseline.json').write_text(
        json.dumps({'rows': rows, 'callback_errors': case.errors,
                    'fixture': 'PreparedNativePanTests: W1=-3500, W2=-6000, unresolved ERR with incoming source/text'},
                   ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE', len(rows), 'normal reference comparisons', flush=True)
