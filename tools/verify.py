"""Local verification entrypoint: run tests and decide whether anything is new.

Examples::

    python -m tools.verify --tier focused test_dxf_input test_project_service
    python -m tools.verify --tier boundary
    python -m tools.verify --tier full --clean --change <change-name>
    python -m tools.verify --tier full --low-load
    python -m tools.verify --status --change <change-name>

Exit codes: 0 passed, 1 new failures / new skips / module errors, 2 tool error.
A failure is "known" only when docs/KNOWN_FAILING_TESTS.md lists its full id.
Progress and results are written to tmp/<change or adhoc>/verify_last.json.
See openspec change add-local-verification-entrypoint for the contract.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import ctypes
import datetime as _dt
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

try:  # works both as `python -m tools.verify` and as a plain import in tests
    from tools.verify_known import KnownList, KnownListError, VERDICT_FAILING, VERDICT_FLAKY, load_known_list
    from tools.verify_worker import FAILED_OUTCOMES, SKIPPED
except ImportError:  # pragma: no cover - fallback when run as a script
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools.verify_known import KnownList, KnownListError, VERDICT_FAILING, VERDICT_FLAKY, load_known_list
    from tools.verify_worker import FAILED_OUTCOMES, SKIPPED

EXIT_PASSED = 0
EXIT_NEW_PROBLEMS = 1
EXIT_TOOL_ERROR = 2

TIER_FOCUSED = "focused"
TIER_BOUNDARY = "boundary"
TIER_FULL = "full"
BOUNDARY_MODULES = (
    "test_application_domain_boundaries",
    "test_dxf_module_boundaries",
    "test_presentation_module_boundaries",
)

LOW_LOAD_WORKERS = 2
DEFAULT_MODULE_TIMEOUT_SECONDS = 3600
HEARTBEAT_SECONDS = 30
STALE_HEARTBEAT_SECONDS = 3 * HEARTBEAT_SECONDS
DEFAULT_LABEL = "adhoc"
STDERR_TAIL_LINES = 50

VERDICT_RUNNING = "running"
VERDICT_PASSED = "passed"
VERDICT_FAILED = "failed"
VERDICT_TOOL_ERROR = "tool_error"
VERDICT_INTERRUPTED = "interrupted"

TOOL_ROOT = Path(__file__).resolve().parent.parent
WORKER_PATH = Path(__file__).resolve().parent / "verify_worker.py"
DURATIONS_FILE_NAME = "verify_module_durations.json"

FOREGROUND_MARKER = "VERIFY_REQUIRES_FOREGROUND"
_FOREGROUND_MARKER_RE = re.compile(rf"^{FOREGROUND_MARKER}\s*=\s*True\b", re.MULTILINE)
_CLASS_FIXTURE_RE = re.compile(r"^(?:setUpClass|tearDownClass|setUpModule|tearDownModule) \((.+)\)$")


class ToolError(RuntimeError):
    """Problem with the tool's inputs; reported with exit code 2."""


def _now() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def default_workers() -> int:
    return max(1, (os.cpu_count() or 2) - 1)


# --------------------------------------------------------------------------- status file


_REPLACE_RETRIES = 40
_REPLACE_RETRY_SECONDS = 0.05


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    """Write via a unique temp file and os.replace, so readers never see half a file.

    On Windows os.replace fails while another process has the target open for
    reading (for example `--status`), so it is retried briefly.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.part")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    for attempt in range(_REPLACE_RETRIES):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == _REPLACE_RETRIES - 1:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(_REPLACE_RETRY_SECONDS)


def process_alive(pid: int) -> bool:
    """True when a process with this pid exists. Never sends a signal."""
    if pid <= 0:
        return False
    if os.name == "nt":
        # os.kill(pid, 0) would *terminate* the process on Windows; query instead.
        process_query_limited_information = 0x1000
        still_active = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == still_active
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def describe_status(status_path: Path, now: float | None = None) -> tuple[str, dict[str, Any] | None]:
    """Return (verdict, status). A running status with a dead pid or stale heartbeat is interrupted."""
    if not status_path.exists():
        return "missing", None
    status = json.loads(status_path.read_text(encoding="utf-8"))
    verdict = status.get("verdict", VERDICT_RUNNING)
    if verdict == VERDICT_RUNNING:
        current = time.time() if now is None else now
        heartbeat = float(status.get("heartbeat_epoch", 0))
        if not process_alive(int(status.get("pid", 0))) or current - heartbeat > STALE_HEARTBEAT_SECONDS:
            verdict = VERDICT_INTERRUPTED
    return verdict, status


def format_status(verdict: str, status: dict[str, Any] | None, status_path: Path) -> str:
    if status is None:
        return f"沒有狀態檔：{status_path}"
    lines = [
        f"狀態：{verdict}",
        f"範圍：{status.get('tier')}　開始：{status.get('started_at')}　最後心跳：{status.get('heartbeat_at')}",
        f"進度：{status.get('done_modules', 0)}/{status.get('total_modules', 0)} 個模組　階段：{status.get('phase')}",
    ]
    if status.get("running"):
        lines.append("執行中模組：" + ", ".join(status["running"]))
    summary = status.get("summary") or {}
    if summary:
        lines.append(
            "新失敗 {new_failures}、新跳過 {new_skips}、模組錯誤 {module_errors}、已知失敗 {known_failures}、"
            "偶發重跑通過 {flaky_passed_on_rerun}".format(**{k: len(v) for k, v in summary.items() if isinstance(v, list)})
        )
    if status.get("error"):
        lines.append("工具錯誤：" + status["error"])
    return "\n".join(lines)


# --------------------------------------------------------------------------- running modules


@dataclass
class ModuleOutcome:
    module: str
    tests: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None  # module-level error: crash, timeout, load failure
    duration: float = 0.0


def _kill_tree(proc: subprocess.Popen[bytes]) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, check=False)
    else:
        proc.kill()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        pass


def _tail(path: Path, lines: int = STDERR_TAIL_LINES) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(text.splitlines()[-lines:])


def run_worker(
    targets: list[str],
    *,
    run_root: Path,
    tests_dir: Path,
    work_dir: Path,
    name: str,
    timeout: float,
) -> ModuleOutcome:
    """Run the worker subprocess for the targets; never raises for test problems."""
    out_json = work_dir / "results" / f"{name}.json"
    log_path = work_dir / "logs" / f"{name}.log"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if out_json.exists():
        out_json.unlink()
    command = [
        sys.executable,
        str(WORKER_PATH),
        "--root",
        str(run_root),
        "--tests-dir",
        str(tests_dir),
        "--out",
        str(out_json),
        *targets,
    ]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    started = time.perf_counter()
    with log_path.open("wb") as log:
        proc = subprocess.Popen(command, cwd=str(run_root), stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            return ModuleOutcome(
                name,
                error=f"逾時（超過 {timeout:.0f} 秒），已終止\n{_tail(log_path)}",
                duration=time.perf_counter() - started,
            )
    duration = time.perf_counter() - started
    if code not in (0, 1) or not out_json.exists():
        return ModuleOutcome(name, error=f"worker 異常結束（結束碼 {code}）\n{_tail(log_path)}", duration=duration)
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    error = None
    if payload.get("load_errors"):
        error = "無法載入：\n" + "\n".join(item["detail"] for item in payload["load_errors"])
    return ModuleOutcome(name, tests=payload.get("tests", []), error=error, duration=duration)


# --------------------------------------------------------------------------- classification


def rerun_target(test_id: str) -> str:
    """Map a failed id to a loadable name (class/module fixtures map to their owner)."""
    match = _CLASS_FIXTURE_RE.match(test_id)
    return match.group(1) if match else test_id


def module_of(test_id: str) -> str:
    return rerun_target(test_id).split(".", 1)[0]


@dataclass
class Classification:
    new_failures: list[dict[str, Any]] = field(default_factory=list)
    new_skips: list[dict[str, Any]] = field(default_factory=list)
    module_errors: list[dict[str, Any]] = field(default_factory=list)
    known_failures: list[str] = field(default_factory=list)
    flaky_passed_on_rerun: list[str] = field(default_factory=list)
    known_now_passing: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return not (self.new_failures or self.new_skips or self.module_errors)

    def as_dict(self) -> dict[str, Any]:
        return {
            "new_failures": self.new_failures,
            "new_skips": self.new_skips,
            "module_errors": self.module_errors,
            "known_failures": self.known_failures,
            "flaky_passed_on_rerun": self.flaky_passed_on_rerun,
            "known_now_passing": self.known_now_passing,
            "counts": self.counts,
        }


def classify(
    outcomes: list[ModuleOutcome],
    known: KnownList,
    rerun_results: dict[str, bool],
) -> Classification:
    """Apply the spec's rules. rerun_results maps a failed test id to "passed on solo rerun"."""
    result = Classification()
    counts: dict[str, int] = {}
    skips_by_module: dict[str, int] = {}
    for outcome in outcomes:
        if outcome.error:
            result.module_errors.append({"module": outcome.module, "detail": outcome.error[-2000:]})
        for test in outcome.tests:
            kind = test["outcome"]
            counts[kind] = counts.get(kind, 0) + 1
            test_id = test["id"]
            if kind == SKIPPED:
                module = module_of(test_id)
                skips_by_module[module] = skips_by_module.get(module, 0) + 1
                continue
            verdict = known.failing.get(test_id)
            if kind not in FAILED_OUTCOMES:
                if verdict == VERDICT_FAILING:
                    result.known_now_passing.append(test_id)
                continue
            rerun_passed = rerun_results.get(test_id)
            if verdict == VERDICT_FAILING:
                result.known_failures.append(test_id)
            elif verdict == VERDICT_FLAKY and rerun_passed:
                result.flaky_passed_on_rerun.append(test_id)
            else:
                if verdict == VERDICT_FLAKY:
                    note = "清單上為偶發，但單獨重跑仍失敗"
                elif rerun_passed is None:
                    note = "未單獨重跑"
                elif rerun_passed:
                    note = "單獨重跑通過（疑似新偶發）"
                else:
                    note = "單獨重跑仍失敗"
                result.new_failures.append(
                    {"id": test_id, "outcome": kind, "note": note, "detail": test.get("detail", "")[-2000:]}
                )
    for module, actual in sorted(skips_by_module.items()):
        allowed = known.skips.get(module, 0)
        if actual > allowed:
            result.new_skips.append({"module": module, "skipped": actual, "known": allowed, "new": actual - allowed})
    counts["total"] = sum(counts.values())
    result.counts = counts
    return result


# --------------------------------------------------------------------------- orchestration


@dataclass
class VerifyOptions:
    tier: str
    modules: list[str]
    label: str
    workers: int
    module_timeout: float
    run_root: Path
    tests_dir: Path
    known_list: Path
    status_dir: Path
    clean_source: str | None = None  # short sha when running in a clean export


class _Status:
    """Thread-safe owner of the status file contents."""

    def __init__(self, path: Path, payload: dict[str, Any]) -> None:
        self.path = path
        self.payload = payload
        self.lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.flush()

    def update(self, **changes: Any) -> None:
        with self.lock:
            self.payload.update(changes)
        self.flush()

    def mutate(self, fn: Callable[[dict[str, Any]], None]) -> None:
        with self.lock:
            fn(self.payload)
        self.flush()

    def flush(self) -> None:
        with self.write_lock:  # one writer at a time; keeps file updates in order
            with self.lock:
                self.payload["heartbeat_at"] = _now()
                self.payload["heartbeat_epoch"] = time.time()
                snapshot = json.loads(json.dumps(self.payload))
            write_json_atomic(self.path, snapshot)


def start_heartbeat(status: "_Status") -> threading.Event:
    """Flush the status every HEARTBEAT_SECONDS until the returned event is set."""
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(HEARTBEAT_SECONDS):
            status.flush()

    threading.Thread(target=beat, name="verify-heartbeat", daemon=True).start()
    return stop


def list_modules(tests_dir: Path, tier: str, requested: list[str]) -> list[str]:
    if not tests_dir.is_dir():
        raise ToolError(f"找不到測試目錄：{tests_dir}")
    available = {path.stem for path in tests_dir.glob("test_*.py")}
    if tier == TIER_FULL:
        return sorted(available)
    wanted = list(BOUNDARY_MODULES) if tier == TIER_BOUNDARY else requested
    if tier == TIER_FOCUSED and not wanted:
        raise ToolError("focused 範圍必須指定至少一個測試模組")
    missing = [name for name in wanted if name.split(".", 1)[0] not in available]
    if missing:
        raise ToolError("找不到測試模組：" + ", ".join(missing))
    return list(dict.fromkeys(wanted))


def _load_durations(status_dir: Path) -> dict[str, float]:
    path = status_dir.parent / DURATIONS_FILE_NAME
    try:
        return {k: float(v) for k, v in json.loads(path.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError, AttributeError):
        return {}


def _save_durations(status_dir: Path, outcomes: list[ModuleOutcome]) -> None:
    durations = _load_durations(status_dir)
    durations.update({o.module: round(o.duration, 1) for o in outcomes if not o.error})
    write_json_atomic(status_dir.parent / DURATIONS_FILE_NAME, durations)


def requires_foreground(tests_dir: Path, module: str) -> bool:
    """True when the module's source declares it needs the Windows foreground window.

    Read as text, never imported: importing would load Tk in the tool process.
    """
    path = tests_dir / f"{module.split('.', 1)[0]}.py"
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return _FOREGROUND_MARKER_RE.search(source) is not None


def order_modules(modules: list[str], tests_dir: Path, durations: dict[str, float]) -> list[str]:
    """Longest first: recorded duration when known, otherwise file size."""

    def weight(name: str) -> tuple[int, float]:
        if name in durations:
            return (1, durations[name])
        path = tests_dir / f"{name.split('.', 1)[0]}.py"
        return (0, float(path.stat().st_size) if path.exists() else 0.0)

    return sorted(modules, key=weight, reverse=True)


def _echo(line: str) -> None:
    print(line, flush=True)


def run_verification(options: VerifyOptions, echo: Callable[[str], None] = _echo) -> tuple[int, dict[str, Any]]:
    """Run, classify and record. Returns (exit code, final status payload)."""
    status_path = options.status_dir / "verify_last.json"
    status = _Status(
        status_path,
        {
            "tier": options.tier,
            "label": options.label,
            "started_at": _now(),
            "pid": os.getpid(),
            "workers": options.workers,
            "run_root": str(options.run_root),
            "clean_source": options.clean_source,
            "phase": "starting",
            "verdict": VERDICT_RUNNING,
            "total_modules": 0,
            "done_modules": 0,
            "running": [],
            "module_durations": {},
            "summary": {},
        },
    )
    stop = start_heartbeat(status)
    try:
        try:
            known = load_known_list(options.known_list)
            modules = list_modules(options.tests_dir, options.tier, options.modules)
        except (KnownListError, ToolError) as exc:
            status.update(phase="done", verdict=VERDICT_TOOL_ERROR, error=str(exc))
            echo(f"工具錯誤：{exc}")
            return EXIT_TOOL_ERROR, status.payload
        ordered = order_modules(modules, options.tests_dir, _load_durations(options.status_dir))
        status.update(phase="parallel", total_modules=len(ordered))
        echo(f"[verify] {options.tier}：{len(ordered)} 個模組，{options.workers} 個 worker，狀態檔 {status_path}")

        outcomes: list[ModuleOutcome] = []

        def run_one(module: str) -> ModuleOutcome:
            status.mutate(lambda p: p["running"].append(module))
            outcome = run_worker(
                [module],
                run_root=options.run_root,
                tests_dir=options.tests_dir,
                work_dir=options.status_dir,
                name=module.replace(".", "__"),
                timeout=options.module_timeout,
            )
            outcome.module = module

            def done(payload: dict[str, Any]) -> None:
                payload["running"].remove(module)
                payload["done_modules"] += 1
                payload["module_durations"][module] = round(outcome.duration, 1)

            status.mutate(done)
            return outcome

        foreground = [m for m in ordered if requires_foreground(options.tests_dir, m)]
        regular = [m for m in ordered if m not in foreground]
        if not foreground:
            lanes = [(options.workers, regular)]
        elif not regular or options.workers < 2:
            lanes = [(1, ordered)]  # foreground modules never overlap
        else:
            # Foreground modules take one worker slot and run one after another.
            lanes = [(options.workers - 1, regular), (1, foreground)]
        pools = [concurrent.futures.ThreadPoolExecutor(max_workers=size) for size, _ in lanes]
        try:
            futures = [pool.submit(run_one, m) for pool, (_, mods) in zip(pools, lanes) for m in mods]
            for future in concurrent.futures.as_completed(futures):
                outcome = future.result()
                outcomes.append(outcome)
                flag = "模組錯誤" if outcome.error else ""
                failed = sum(1 for t in outcome.tests if t["outcome"] in FAILED_OUTCOMES)
                echo(
                    f"[verify] {len(outcomes)}/{len(ordered)} {outcome.module} "
                    f"{outcome.duration:.0f}s 失敗 {failed} {flag}".rstrip()
                )
        finally:
            for pool in pools:
                pool.shutdown(wait=True)

        failed_ids = [t["id"] for o in outcomes for t in o.tests if t["outcome"] in FAILED_OUTCOMES]
        rerun_results: dict[str, bool] = {}
        if failed_ids:
            status.update(phase="rerun")
            echo(f"[verify] 單獨重跑 {len(failed_ids)} 個失敗測試（依序、不平行）")
            rerun_results = rerun_failed(failed_ids, options)

        result = classify(outcomes, known, rerun_results)
        _save_durations(options.status_dir, outcomes)
        verdict = VERDICT_PASSED if result.passed else VERDICT_FAILED
        status.update(phase="done", verdict=verdict, summary=result.as_dict(), finished_at=_now())
        summary_text = render_summary(options, result, status.payload)
        (options.status_dir / "verify_last.md").write_text(summary_text, encoding="utf-8")
        echo(summary_text)
        return (EXIT_PASSED if result.passed else EXIT_NEW_PROBLEMS), status.payload
    finally:
        stop.set()


def rerun_failed(failed_ids: list[str], options: VerifyOptions) -> dict[str, bool]:
    """Solo rerun: one worker per module, tests run one after another, no parallelism."""
    by_module: dict[str, list[str]] = {}
    for test_id in failed_ids:
        by_module.setdefault(module_of(test_id), []).append(test_id)
    results: dict[str, bool] = {}
    for module, ids in by_module.items():
        targets = list(dict.fromkeys(rerun_target(test_id) for test_id in ids))
        outcome = run_worker(
            targets,
            run_root=options.run_root,
            tests_dir=options.tests_dir,
            work_dir=options.status_dir,
            name=f"rerun__{module}",
            timeout=options.module_timeout,
        )
        by_id = {t["id"]: t["outcome"] for t in outcome.tests}
        for test_id in ids:
            target = rerun_target(test_id)
            if outcome.error:
                results[test_id] = False
            elif target != test_id:  # class/module fixture: passed when nothing under it failed
                results[test_id] = not any(
                    k.startswith(target + ".") and v in FAILED_OUTCOMES for k, v in by_id.items()
                ) and test_id not in by_id
            else:
                results[test_id] = by_id.get(test_id) not in FAILED_OUTCOMES and test_id in by_id
    return results


def render_summary(options: VerifyOptions, result: Classification, payload: dict[str, Any]) -> str:
    verdict = "通過" if result.passed else "不通過"
    lines = [
        f"# 驗證結果：{verdict}",
        "",
        f"- 範圍：{options.tier}；worker：{options.workers}；開始 {payload.get('started_at')}；結束 {payload.get('finished_at')}",
        f"- 執行目錄：{options.run_root}" + (f"（HEAD {options.clean_source} 乾淨匯出）" if options.clean_source else ""),
        "- 測試數：" + "、".join(f"{k} {v}" for k, v in sorted(result.counts.items())),
        f"- 新失敗 {len(result.new_failures)}；新跳過 {len(result.new_skips)}；模組錯誤 {len(result.module_errors)}；"
        f"已知失敗 {len(result.known_failures)}；偶發重跑通過 {len(result.flaky_passed_on_rerun)}",
    ]
    if result.new_failures:
        lines += ["", "## 新失敗"] + [f"- `{f['id']}`（{f['outcome']}，{f['note']}）" for f in result.new_failures]
    if result.new_skips:
        lines += ["", "## 新跳過"] + [
            f"- `{s['module']}`：跳過 {s['skipped']}，清單 {s['known']}，多出 {s['new']}" for s in result.new_skips
        ]
    if result.module_errors:
        lines += ["", "## 模組錯誤"] + [
            f"- `{e['module']}`：{e['detail'].splitlines()[0] if e['detail'] else ''}" for e in result.module_errors
        ]
    if result.flaky_passed_on_rerun:
        lines += ["", "## 偶發重跑通過"] + [f"- `{t}`" for t in result.flaky_passed_on_rerun]
    if result.known_now_passing:
        lines += ["", "## 已知失敗已通過，應更新清單"] + [f"- `{t}`" for t in result.known_now_passing]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- clean export


def git_short_head(repo: Path) -> str:
    out = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True, check=False
    )
    if out.returncode != 0:
        raise ToolError("無法取得 HEAD：" + out.stderr.strip())
    return out.stdout.strip()


def remove_tree(path: Path) -> None:
    """rmtree that also clears read-only files (git object files are read-only on Windows)."""

    def clear_readonly(func: Callable[..., Any], target: str, _exc: BaseException) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=clear_readonly)


def _git(args: list[str], cwd: Path) -> None:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise ToolError(f"git {' '.join(args)} 失敗：{result.stderr.strip()}")


def export_clean_checkout(repo: Path, destination: Path) -> None:
    """Clone the repository and check out HEAD (detached) in destination.

    A clone, unlike `git archive`, has its own .git, so tests that run git
    commands see a real checkout instead of the outer repository. Cloning only
    reads the source repository; its branch, index, worktree list and stash are
    untouched.
    """
    remove_tree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=False)
    if head.returncode != 0:
        raise ToolError("無法取得 HEAD：" + head.stderr.strip())
    # core.longpaths only for these commands: archived OpenSpec evidence paths
    # exceed the Windows 260-character limit. The user's git config is untouched.
    _git(["-c", "core.longpaths=true", "clone", "--quiet", "--local", "--no-checkout", str(repo), str(destination)],
         cwd=repo)
    _git(["config", "core.longpaths", "true"], cwd=destination)  # the clone's own config
    _git(["checkout", "--quiet", "--detach", head.stdout.strip()], cwd=destination)


# --------------------------------------------------------------------------- CLI


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tools.verify", description=__doc__.split("\n\n")[0])
    parser.add_argument("--tier", choices=(TIER_FOCUSED, TIER_BOUNDARY, TIER_FULL))
    parser.add_argument("modules", nargs="*", help="focused 範圍要跑的測試模組（或 模組.類別.方法）")
    parser.add_argument("--change", default=DEFAULT_LABEL, help="狀態檔資料夾名稱：tmp/<change>/")
    parser.add_argument("--status", action="store_true", help="只查詢上一次驗證的狀態")
    parser.add_argument("--clean", action="store_true", help="在 HEAD 的乾淨匯出目錄執行")
    load = parser.add_mutually_exclusive_group()
    load.add_argument("--low-load", action="store_true", help=f"只用 {LOW_LOAD_WORKERS} 個 worker")
    load.add_argument("--workers", type=int, help="同時執行的模組數")
    parser.add_argument("--module-timeout", type=float, default=DEFAULT_MODULE_TIMEOUT_SECONDS)
    parser.add_argument("--known-list", type=Path, help="已知失敗清單（預設 docs/KNOWN_FAILING_TESTS.md）")
    parser.add_argument("--tests-dir", type=Path, help="測試目錄（預設 <執行目錄>/tests）")
    parser.add_argument("--repo", type=Path, default=TOOL_ROOT, help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except AttributeError:
            pass
    try:
        args = _parse_args(argv)
    except SystemExit as exc:
        return EXIT_TOOL_ERROR if exc.code else EXIT_PASSED
    repo = args.repo.resolve()
    if not re.match(r"^[\w.-]+$", args.change):
        print(f"工具錯誤：--change 只能使用英數、底線、點與連字號：{args.change}")
        return EXIT_TOOL_ERROR
    status_dir = repo / "tmp" / args.change
    if args.status:
        verdict, status = describe_status(status_dir / "verify_last.json")
        print(format_status(verdict, status, status_dir / "verify_last.json"))
        return EXIT_PASSED if status is not None else EXIT_TOOL_ERROR
    if not args.tier:
        print("工具錯誤：必須指定 --tier（focused、boundary、full）或 --status")
        return EXIT_TOOL_ERROR
    if args.workers is not None and args.workers < 1:
        print("工具錯誤：--workers 必須至少為 1")
        return EXIT_TOOL_ERROR

    workers = LOW_LOAD_WORKERS if args.low_load else (args.workers or default_workers())
    clean_dir: Path | None = None
    clean_source: str | None = None
    try:
        if args.clean:
            clean_source = git_short_head(repo)
            clean_dir = status_dir / f"clean_{clean_source}"
            export_status = _Status(
                status_dir / "verify_last.json",
                {"tier": args.tier, "label": args.change, "verdict": VERDICT_RUNNING, "phase": "exporting",
                 "started_at": _now(), "pid": os.getpid(), "clean_source": clean_source,
                 "done_modules": 0, "total_modules": 0, "running": [], "summary": {}},
            )
            print(f"[verify] 匯出 HEAD {clean_source} 到 {clean_dir}", flush=True)
            stop_export_heartbeat = start_heartbeat(export_status)
            try:
                export_clean_checkout(repo, clean_dir)
            finally:
                stop_export_heartbeat.set()
        run_root = clean_dir or repo
        options = VerifyOptions(
            tier=args.tier,
            modules=args.modules,
            label=args.change,
            workers=workers,
            module_timeout=args.module_timeout,
            run_root=run_root,
            tests_dir=(args.tests_dir or run_root / "tests").resolve(),
            # The list is the expectation of the working tree, also in clean mode.
            known_list=(args.known_list or repo / "docs" / "KNOWN_FAILING_TESTS.md").resolve(),
            status_dir=status_dir,
            clean_source=clean_source,
        )
        code, _ = run_verification(options)
        return code
    except ToolError as exc:
        write_json_atomic(
            status_dir / "verify_last.json",
            {"tier": args.tier, "verdict": VERDICT_TOOL_ERROR, "error": str(exc), "heartbeat_at": _now(),
             "heartbeat_epoch": time.time(), "pid": os.getpid(), "phase": "done"},
        )
        print(f"工具錯誤：{exc}")
        return EXIT_TOOL_ERROR
    finally:
        if clean_dir is not None and clean_dir.exists():
            remove_tree(clean_dir)


if __name__ == "__main__":
    sys.exit(main())
