from pathlib import Path

import ezdxf

from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow


def write_split_dxf(path: Path, *, length=7000, support_stations=(2000, 3000), prefix_count=0) -> None:
    doc = ezdxf.new("R2010")
    for layer in ("WALER", "STRUT"):
        doc.layers.add(layer)
    space = doc.modelspace()
    for index in range(prefix_count):
        space.add_point((-10000, -10000 - index))
    for x in (-350, 10000):
        space.add_lwpolyline([(x, -2000), (x + 350, -2000),
            (x + 350, length - 2000), (x, length - 2000)], close=True, dxfattribs={"layer": "WALER"})
    for station in support_stations:
        y = station - 2000
        space.add_line((0, y), (10000, y), dxfattribs={"layer": "STRUT"})
    doc.saveas(path)


def open_split_workflow(path: Path, *, usage="waler") -> DXFReviewWorkflow:
    importer = DXFImporter(path).read()
    session = DXFReviewWorkflow(importer, path)
    session.recognize({"WALER": usage, "STRUT": "strut"})
    return session
