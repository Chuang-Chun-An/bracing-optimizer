"""Explicit same-plane setup for existing planar engineering test cases."""
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.member_elevations import ID_FIELDS


def same_plane_project(**kwargs):
    kwargs.setdefault('material_specs', [
        {'Usage': usage, 'Spec': spec} for usage in ('圍令', '支撐') for spec in ('H350', 'H400', 'H350x350', 'H400x400')])
    model = ProjectDataModel(**kwargs)
    return set_test_elevations(model)


def set_test_elevations(model):
    """Explicit user facts for a planar calculation test, including loaded input."""
    for table, field in ID_FIELDS.items():
        for row in model.rows(table):
            identifier = str(row.get(field, '') or '').strip()
            if identifier:
                model.member_elevations[table].setdefault(identifier, 0)
    return model


def set_review_test_planes(workflow):
    """Explicitly submit zero for each available source group in a legacy fixture."""
    for _ in range(3):
        groups={subject.group for subject in workflow._elevation_state().subjects if subject.group and not subject.error}
        mutation=workflow.set_elevation_groups({group:'0' for group in groups})
        if not mutation.changed:
            break
    return workflow
