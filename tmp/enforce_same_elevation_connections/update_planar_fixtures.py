"""Opt existing planar calculation fixtures into explicit zero elevations."""
import ast
from pathlib import Path
import sys

for name in sys.argv[1:]:
    path=Path('tests')/(name+'.py')
    source=path.read_text(encoding='utf-8')
    tree=ast.parse(source)
    lines=source.splitlines(keepends=True)
    calls=sorted((node.func for node in ast.walk(tree) if isinstance(node,ast.Call)
        and isinstance(node.func,ast.Name) and node.func.id=='ProjectDataModel'),
        key=lambda node:(node.lineno,node.col_offset),reverse=True)
    for node in calls:
        raw=lines[node.lineno-1].encode('utf-8')
        lines[node.lineno-1]=(raw[:node.col_offset]+b'same_plane_project'+raw[node.end_col_offset:]).decode('utf-8')
    if calls and 'from tests.elevation_fixtures import same_plane_project' not in source:
        insertion=0
        for node in tree.body:
            if isinstance(node,ast.ImportFrom) and node.module=='__future__':
                insertion=node.end_lineno
            elif isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
                insertion=node.end_lineno
            else:
                break
        lines.insert(insertion,'from tests.elevation_fixtures import same_plane_project\n')
    path.write_text(''.join(lines),encoding='utf-8')
