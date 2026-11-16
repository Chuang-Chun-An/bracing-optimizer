"""Read-only replay of selected tests against pre-apply source snapshots."""
import importlib.abc
import importlib.util
import json
import linecache
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path.cwd().resolve()
BASE = ROOT / 'tmp/simplify-dxf-initial-design-setup/baseline'
original_read = Path.read_text
snapshots = {str((ROOT / p.relative_to(BASE)).resolve()).casefold(): original_read(p, encoding='utf-8')
             for p in BASE.rglob('*.py')}

def snapshot_read(path, *args, **kwargs):
    content = snapshots.get(str(path.resolve()).casefold())
    return content if content is not None else original_read(path, *args, **kwargs)

class SnapshotLoader(importlib.abc.Loader):
    def __init__(self, filename, content):
        self.filename, self.content = filename, content
    def create_module(self, spec):
        return None
    def exec_module(self, module):
        module.__file__ = self.filename
        linecache.cache[self.filename] = (len(self.content), None, self.content.splitlines(True), self.filename)
        exec(compile(self.content, self.filename, 'exec'), module.__dict__)

class SnapshotFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        filename = ROOT.joinpath(*fullname.split('.')).with_suffix('.py')
        content = snapshots.get(str(filename).casefold())
        if content is not None:
            return importlib.util.spec_from_loader(fullname, SnapshotLoader(str(filename), content))
        return None

if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    sys.path.insert(1, str(ROOT / 'tests'))
    sys.meta_path.insert(0, SnapshotFinder())
    names = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    with patch.object(Path, 'read_text', snapshot_read):
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        with Path(sys.argv[2]).open('w', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    print(result)
    raise SystemExit(not result.wasSuccessful())
