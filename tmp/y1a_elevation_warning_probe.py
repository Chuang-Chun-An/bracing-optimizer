"""Reproduce Y1A Review warnings without changing source DXF or user projects."""
from pathlib import Path
import sys
import json
import logging
from dataclasses import asdict
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.validation import review_item_guidance
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles
from tests.sample_dxf_assets import Y1A_DXF_PATH

logging.getLogger('ezdxf').setLevel(logging.ERROR)


def verify_issue_panel(session):
    """Exercise the real panel renderer against isolated Tk widgets."""
    import tkinter as tk
    from tkinter import ttk
    from types import SimpleNamespace
    from dxf_import.dialog import DXFImportDialog

    root = tk.Tk()
    root.withdraw()
    try:
        panel = SimpleNamespace(
            detail_problem_tree=ttk.Treeview(root, columns=('severity', 'type', 'description')),
            detail_problem_record_by_iid={},
            detail_problem_empty_var=tk.StringVar(root),
            detail_guidance_var=tk.StringVar(root),
            _update_review_confirmation_action_state=lambda item: None,
            _update_source_exclusion_action_state=lambda item: None,
        )
        levels = DXFImportDialog._member_issue_levels(session)
        output = {}
        for identifier in ('W1', 'W2', 'W3', 'W4', 'B1'):
            item = next(item for item in session.review_items if item.member_id == identifier)
            DXFImportDialog._update_review_issue_panel(panel, item)
            rows = [panel.detail_problem_tree.item(iid, 'values')
                    for iid in panel.detail_problem_tree.get_children()]
            assert len(rows) == len(item.problems)
            output[identifier] = {
                'rows': rows, 'summary': panel.detail_problem_empty_var.get(),
                'guidance': panel.detail_guidance_var.get(),
                'preview_error_color': '#d32f2f' if levels.get(identifier) == 'error' else None,
            }
        assert output['W1']['rows'] and output['W4']['rows']
        assert not output['W3']['rows']
        return output
    finally:
        root.destroy()


def snapshot(session):
    result = session.world_result
    items = {item.member_id: item for item in session.review_items if item.member_id}
    return {
        'counts': {name: len(getattr(result, name)) for name in
                   ('walers', 'struts', 'braces', 'beams', 'corner_braces')},
        'can_import': result.can_import,
        'message_counts': dict(Counter(message.code for message in result.messages)),
        'walers': [{
            'id': member.id, 'handles': member.source_handles,
            'elevation_mm': session.elevation('waler', member.id).value_mm,
            'contact_face_state': member.contact_face_state,
            'connected_struts': [x.id for x in result.struts if member.id in (x.from_waler, x.to_waler)],
            'connected_braces': [x.id for x in result.braces if member.id in (x.from_waler, x.to_waler)],
            'severity': items[member.id].highest_severity,
            'problems': [asdict(p) for p in items[member.id].problems],
            'guidance': review_item_guidance(items[member.id]),
        } for member in result.walers],
        'braces': [{
            'id': member.id, 'elevation_mm': session.elevation('brace', member.id).value_mm,
            'from_waler': member.from_waler, 'to_waler': member.to_waler,
            'problems': [asdict(p) for p in items[member.id].problems],
            'guidance': review_item_guidance(items[member.id]),
        } for member in result.braces],
        'beam_elevations': {x.id: session.elevation('beam', x.id).value_mm for x in result.beams},
        'strut_elevations': {x.id: session.elevation('strut', x.id).value_mm for x in result.struts},
    }


def main():
    importer = DXFImporter(Y1A_DXF_PATH).read()
    session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
    session.recognize(_internal_layer_roles(importer, Y1A_LAYER_MAPPING))
    session.set_elevation_groups({'primary_support': '-3.5', 'beam': '-3.5', 'brace': '-3.5'})
    report = {'same_plane': snapshot(session)}
    session.set_elevation_groups({'brace': '-4.5'})
    report['split_plane'] = snapshot(session)
    report['issue_panel'] = verify_issue_panel(session)
    session.set_elevation_groups({'brace': '-3.5'})
    report['restored_same_plane'] = snapshot(session)
    assert report['same_plane'] == report['restored_same_plane']
    assert report['split_plane']['message_counts']['WALER_CONTACT_FACE_UNRESOLVED'] == 2
    assert report['split_plane']['message_counts']['BRACE_NOT_CONNECTED'] == 16
    output = ROOT / 'tmp' / 'y1a_elevation_warning_probe.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    for name, case in report.items():
        if name == 'issue_panel':
            print('Tk issue panel verified:', ', '.join(case))
            continue
        print(name, case['counts'], case['message_counts'])
        for member in case['walers']:
            print(member['id'], member['contact_face_state'], member['severity'],
                  member['connected_struts'], member['connected_braces'],
                  [p['code'] for p in member['problems']])
    print(output)


if __name__ == '__main__':
    main()
