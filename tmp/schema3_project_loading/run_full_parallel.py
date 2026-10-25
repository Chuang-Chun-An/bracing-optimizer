"""Run every unittest discovery module; serialize GUI modules in one lane."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

root = Path.cwd()
destination = root / "tmp/schema3_project_loading/full_modules"
destination.mkdir(parents=True, exist_ok=True)
modules = sorted((root / "tests").glob("test_*.py"))
child_environment = {**os.environ,
    "TCL_LIBRARY": "tmp/schema3_project_loading/tcl/tcl8.6",
    "TK_LIBRARY": "tmp/schema3_project_loading/tcl/tk8.6"}
assert set(modules) == set((root / "tests").rglob("test_*.py")), "Nested modules need explicit discovery."
gui, pure = [], []
for module in modules:
    source = module.read_text(encoding="utf-8")
    is_gui = bool(re.search(r"\b(?:Tk|Toplevel)\s*\(", source)) or any(
        term in module.stem for term in ("gui", "dialog", "preview", "interface", "presentation"))
    (gui if is_gui else pure).append(module)


def run_module(module):
    log = destination / (module.stem + ".log")
    reuse = False
    if "--resume" in sys.argv and log.exists() and log.stat().st_mtime >= module.stat().st_mtime:
        previous = log.read_text(encoding="utf-8", errors="replace")
        reuse = bool(re.search(r"^Ran \d+ tests? in", previous, re.M)
                     and re.search(r"^OK(?: \(.*\))?\s*$", previous[-1000:], re.M)
                     and "Tk display unavailable" not in previous
                     and "Can't find a usable init.tcl" not in previous)
    returncode = 0
    if not reuse:
        with log.open("wb") as stream:
            process = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests",
                                      "-p", module.name, "-v"], cwd=root,
                                     stdout=stream, stderr=subprocess.STDOUT, env=child_environment)
        returncode = process.returncode
    text = log.read_text(encoding="utf-8", errors="replace")
    count = re.search(r"Ran (\d+) tests? in", text)
    tail = text[-3000:]
    skipped = re.findall(r"skipped=(\d+)", tail)
    failed = re.findall(r"failures=(\d+)", tail)
    errors = re.findall(r"errors=(\d+)", tail)
    return {"module": module.name, "tests": int(count[1]) if count else 0,
            "skipped": int(skipped[-1]) if skipped else 0,
            "failures": int(failed[-1]) if failed else 0,
            "errors": int(errors[-1]) if errors else int(returncode != 0 and not failed),
            "successful": returncode == 0, "reused_completed_log": reuse,
            "log": str(log.relative_to(root))}


def run_gui_lane():
    return [run_module(module) for module in gui]


start = time.monotonic()
results = []


def record(values):
    results.extend(values)
    progress = {"completed_modules": len(results), "total_modules": len(modules),
                "tests": sum(item["tests"] for item in results),
                "failed_modules": [item["module"] for item in results if not item["successful"]],
                "seconds": round(time.monotonic()-start, 3)}
    (destination.parent / "full_progress.json").write_text(json.dumps(progress, indent=2)+"\n", encoding="utf-8")


with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {executor.submit(run_gui_lane): True}
    futures.update({executor.submit(run_module, module): False for module in pure})
    for future in as_completed(futures):
        value = future.result()
        record(value if futures[future] else [value])
summary = {"tests": sum(item["tests"] for item in results),
           "failures": sum(item["failures"] for item in results),
           "errors": sum(item["errors"] for item in results),
           "skipped": sum(item["skipped"] for item in results),
           "seconds": round(time.monotonic()-start, 3), "modules": len(results),
           "successful": all(item["successful"] for item in results),
           "results": sorted(results, key=lambda item: item["module"])}
(destination.parent / "full_parallel.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
print(json.dumps({key: value for key, value in summary.items() if key != "results"}))
raise SystemExit(0 if summary["successful"] else 1)
