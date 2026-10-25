"""Run this change's checks with the existing local Tcl scripts and UTF-8 logs."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
os.chdir(root)
env = dict(os.environ, PYTHONIOENCODING="utf-8",
           TCL_LIBRARY="tmp/add_support_design_zones_and_forms/tk_runtime/tcl8.6",
           TK_LIBRARY="tmp/add_support_design_zones_and_forms/tk_runtime/tk8.6")
path = Path(sys.argv[1])
with path.open("w", encoding="utf-8") as log:
    result = subprocess.run([sys.executable, "-m", "unittest", *sys.argv[2:]],
                            stdout=log, stderr=subprocess.STDOUT, env=env)
print(path.read_text(encoding="utf-8")[-9000:])
sys.exit(result.returncode)
