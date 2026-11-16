"""Physical Waler reference faces for tests of other DXF workflows.

The requested segment is the member-facing rail. The explicit offset places
the other rail outside the support bay, preserving the test's contact geometry.
"""


def add_waler_face(model, start, end, *, offset, dxfattribs):
    return model.add_lwpolyline(
        [start, end, (end[0] + offset[0], end[1] + offset[1]),
         (start[0] + offset[0], start[1] + offset[1])],
        close=True, dxfattribs=dxfattribs,
    )
