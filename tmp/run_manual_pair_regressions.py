"""Keep native stderr noise out of the test evidence file."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
target, *modules = sys.argv[1:]
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
with Path(target).open("w", encoding="utf-8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
print(f"tests={result.testsRun} failures={len(result.failures)} errors={len(result.errors)} skipped={len(result.skipped)} log={target}", flush=True)
raise SystemExit(not result.wasSuccessful())
