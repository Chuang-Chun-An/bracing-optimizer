"""Tests for the local verification entrypoint (tools.verify).

Spec: openspec change add-local-verification-entrypoint, capability
local-verification and regression-test-baseline. Fake test modules are written
to a temporary directory so injected failures never touch the real suite.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import verify  # noqa: E402
from tools.verify_known import (  # noqa: E402
    VERDICT_FAILING,
    VERDICT_FLAKY,
    KnownList,
    KnownListError,
    load_known_list,
    parse_known_list,
)
from tools.verify_worker import (  # noqa: E402
    ERROR,
    EXPECTED_FAILURE,
    FAILURE,
    PASSED,
    SKIPPED,
    UNEXPECTED_SUCCESS,
)

REAL_KNOWN_LIST = ROOT / "docs" / "KNOWN_FAILING_TESTS.md"

ALL_OUTCOMES_MODULE = """
import unittest

class Outcomes(unittest.TestCase):
    def test_pass(self):
        pass
    def test_fail(self):
        self.assertEqual(1, 2)
    def test_error(self):
        raise RuntimeError("boom")
    @unittest.skip("not here")
    def test_skip(self):
        pass
    @unittest.expectedFailure
    def test_expected_failure(self):
        self.assertTrue(False)
    @unittest.expectedFailure
    def test_unexpected_success(self):
        pass
"""

PASSING_MODULE = """
import unittest

class Ok(unittest.TestCase):
    def test_ok(self):
        pass
"""

FAILING_MODULE = """
import unittest

class Broken(unittest.TestCase):
    def test_broken(self):
        self.fail("injected")
"""

SKIPPING_MODULE = """
import unittest

class Skips(unittest.TestCase):
    @unittest.skip("a")
    def test_a(self):
        pass
    @unittest.skip("b")
    def test_b(self):
        pass
"""

# Fails while a marker file is absent, then creates it: fails in the parallel
# phase and passes on the solo rerun, like a timing-dependent GUI test.
FLAKY_MODULE = """
import pathlib, unittest

MARKER = pathlib.Path(__file__).with_suffix(".ran")

class Flaky(unittest.TestCase):
    def test_flaky(self):
        if not MARKER.exists():
            MARKER.write_text("x")
            self.fail("first run fails")
"""

IMPORT_ERROR_MODULE = """
raise ImportError("cannot import this module")
"""

CRASH_MODULE = """
import os, unittest

class Crash(unittest.TestCase):
    def test_crash(self):
        os._exit(3)
"""

SLOW_MODULE = """
import time, unittest

class Slow(unittest.TestCase):
    def test_slow(self):
        time.sleep(60)
"""

SETUP_CLASS_ERROR_MODULE = """
import unittest

class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise RuntimeError("fixture broken")
    def test_never(self):
        pass
"""


def _known_list_text(failing: dict[str, str] | None = None, skips: dict[str, int] | None = None) -> str:
    lines = ["# 已知失敗", "", "## 1. 會失敗的測試", "", "### 1.1 已解決", "", "- `test_x.Done.test_resolved`：已解決", ""]
    lines += ["### 1.2 目前", "", "| 測試 | 判定 | 原因摘要 |", "|---|---|---|"]
    for test_id, verdict in (failing or {}).items():
        lines.append(f"| `{test_id}` | {verdict} | 測試用 |")
    lines += ["", "## 2. 跳過", "", "| 模組 | 跳過數 |", "|---|---:|"]
    for module, count in (skips or {}).items():
        lines.append(f"| `{module}` | {count} |")
    return "\n".join(lines) + "\n"


class _Sandbox:
    """Temporary root with a tests/ directory of fake modules and a known list."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.tests = self.root / "tests"
        self.tests.mkdir()
        self.known = self.root / "KNOWN.md"
        self.known.write_text(_known_list_text(), encoding="utf-8")
        self.status_dir = self.root / "tmp" / "case"

    def module(self, name: str, source: str) -> None:
        (self.tests / f"{name}.py").write_text(textwrap.dedent(source), encoding="utf-8")

    def known_list(self, failing: dict[str, str] | None = None, skips: dict[str, int] | None = None) -> None:
        self.known.write_text(_known_list_text(failing, skips), encoding="utf-8")

    def options(self, tier: str = verify.TIER_FULL, modules: list[str] | None = None, workers: int = 2,
                timeout: float = 120.0) -> verify.VerifyOptions:
        return verify.VerifyOptions(
            tier=tier,
            modules=modules or [],
            label="case",
            workers=workers,
            module_timeout=timeout,
            run_root=self.root,
            tests_dir=self.tests,
            known_list=self.known,
            status_dir=self.status_dir,
        )

    def run(self, **kwargs: object) -> tuple[int, dict]:
        return verify.run_verification(self.options(**kwargs), echo=lambda _line: None)

    def cleanup(self) -> None:
        self._tmp.cleanup()


class _SandboxTest(unittest.TestCase):
    def setUp(self) -> None:
        self.box = _Sandbox()
        self.addCleanup(self.box.cleanup)


class WorkerTests(_SandboxTest):
    def test_records_every_outcome_kind(self) -> None:
        self.box.module("test_outcomes", ALL_OUTCOMES_MODULE)
        outcome = verify.run_worker(["test_outcomes"], run_root=self.box.root, tests_dir=self.box.tests,
                                    work_dir=self.box.status_dir, name="w", timeout=120)
        self.assertIsNone(outcome.error)
        by_name = {t["id"].rsplit(".", 1)[1]: t["outcome"] for t in outcome.tests}
        self.assertEqual(
            by_name,
            {
                "test_pass": PASSED,
                "test_fail": FAILURE,
                "test_error": ERROR,
                "test_skip": SKIPPED,
                "test_expected_failure": EXPECTED_FAILURE,
                "test_unexpected_success": UNEXPECTED_SUCCESS,
            },
        )
        self.assertTrue(all(t["id"].startswith("test_outcomes.Outcomes.") for t in outcome.tests))

    def test_import_failure_is_a_module_error(self) -> None:
        self.box.module("test_import_error", IMPORT_ERROR_MODULE)
        outcome = verify.run_worker(["test_import_error"], run_root=self.box.root, tests_dir=self.box.tests,
                                    work_dir=self.box.status_dir, name="w", timeout=120)
        self.assertIsNotNone(outcome.error)
        self.assertIn("cannot import this module", outcome.error)

    def test_single_test_target(self) -> None:
        self.box.module("test_outcomes", ALL_OUTCOMES_MODULE)
        outcome = verify.run_worker(["test_outcomes.Outcomes.test_pass"], run_root=self.box.root,
                                    tests_dir=self.box.tests, work_dir=self.box.status_dir, name="w", timeout=120)
        self.assertEqual([(t["id"], t["outcome"]) for t in outcome.tests],
                         [("test_outcomes.Outcomes.test_pass", PASSED)])


class KnownListTests(unittest.TestCase):
    def test_real_list_is_readable(self) -> None:
        known = load_known_list(REAL_KNOWN_LIST)
        failing = {k for k, v in known.failing.items() if v == VERDICT_FAILING}
        # §1.4 one (§1.2 resolved by fix-review-resume-preservation and
        # relax-double-waler-pair-corner-brace-blocking)
        self.assertEqual(len(failing), 1)
        self.assertEqual(len(known.flaky), 15)  # §1.3: 4 original + 6 added 2026-12-15 + 2 added 2026-12-16 + 1 added 2026-12-17 + 2 added 2026-12-18 by user decision
        self.assertIn(
            "test_dxf_assets.DXFAssetTests.test_sample_dxf_sources_are_an_exact_readable_allowlist", failing
        )
        # §1.1 resolved items must not be read as known failures.
        self.assertNotIn(
            "test_dxf_input.DXFInputRecognitionTests.test_corner_brace_pair_uses_original_axis_member_intersections",
            known.failing,
        )
        self.assertEqual(sum(known.skips.values()), 43 + 11)  # §2 and §3 totals

    def test_resolved_bullets_are_ignored(self) -> None:
        known = parse_known_list(_known_list_text({"test_a.B.test_c": VERDICT_FAILING}))
        self.assertEqual(known.failing, {"test_a.B.test_c": VERDICT_FAILING})

    def test_skip_counts_add_up_across_tables(self) -> None:
        text = _known_list_text(skips={"test_m": 2}) + "\n## 3. 其他\n\n| 模組 | 跳過數 | 原因 |\n|---|---:|---|\n| `test_m` | 3 | x |\n"
        self.assertEqual(parse_known_list(text).skips, {"test_m": 5})

    def test_format_errors_are_not_guessed(self) -> None:
        bad_texts = {
            "invalid verdict": _known_list_text({"test_a.B.test_c": "大概"}),
            "duplicate": _known_list_text({"test_a.B.test_c": VERDICT_FAILING}).replace(
                "| `test_a.B.test_c` | 失敗 | 測試用 |", "| `test_a.B.test_c` | 失敗 | x |\n| `test_a.B.test_c` | 偶發 | y |"
            ),
            "plain module name": _known_list_text(skips={"test_m": 1}).replace("`test_m`", "其他（多資產 fixture）"),
            "missing verdict column": "## 1. x\n\n| 測試 | 原因 |\n|---|---|\n| `test_a.B.test_c` | y |\n",
            "not a full id": _known_list_text({"test_a": VERDICT_FAILING}),
            "count not int": _known_list_text(skips={"test_m": 1}).replace("| `test_m` | 1 |", "| `test_m` | 一 |"),
        }
        for label, text in bad_texts.items():
            with self.subTest(label):
                with self.assertRaises(KnownListError):
                    parse_known_list(text)

    def test_missing_file_is_an_error(self) -> None:
        with self.assertRaises(KnownListError):
            load_known_list(ROOT / "docs" / "does_not_exist.md")


class ClassificationTests(_SandboxTest):
    """One test per spec scenario of 判定是否有新失敗 / 偶發失敗單獨重跑."""

    def test_unlisted_failure_is_new(self) -> None:
        self.box.module("test_broken", FAILING_MODULE)
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual([f["id"] for f in status["summary"]["new_failures"]], ["test_broken.Broken.test_broken"])
        self.assertEqual(status["summary"]["new_failures"][0]["note"], "單獨重跑仍失敗")

    def test_listed_failure_is_known(self) -> None:
        self.box.module("test_broken", FAILING_MODULE)
        self.box.known_list({"test_broken.Broken.test_broken": VERDICT_FAILING})
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_PASSED)
        self.assertEqual(status["summary"]["known_failures"], ["test_broken.Broken.test_broken"])

    def test_listed_flaky_passing_on_rerun_is_accepted(self) -> None:
        self.box.module("test_flaky", FLAKY_MODULE)
        self.box.known_list({"test_flaky.Flaky.test_flaky": VERDICT_FLAKY})
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_PASSED)
        self.assertEqual(status["summary"]["flaky_passed_on_rerun"], ["test_flaky.Flaky.test_flaky"])

    def test_listed_flaky_failing_on_rerun_is_new(self) -> None:
        self.box.module("test_broken", FAILING_MODULE)
        self.box.known_list({"test_broken.Broken.test_broken": VERDICT_FLAKY})
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual(status["summary"]["new_failures"][0]["note"], "清單上為偶發，但單獨重跑仍失敗")

    def test_unlisted_failure_passing_on_rerun_stays_new(self) -> None:
        self.box.module("test_flaky", FLAKY_MODULE)
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual(status["summary"]["new_failures"][0]["note"], "單獨重跑通過（疑似新偶發）")

    def test_extra_skip_is_new(self) -> None:
        self.box.module("test_skips", SKIPPING_MODULE)
        self.box.known_list(skips={"test_skips": 1})
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual(status["summary"]["new_skips"], [{"module": "test_skips", "skipped": 2, "known": 1, "new": 1}])

    def test_fewer_skips_than_listed_is_fine(self) -> None:
        self.box.module("test_skips", SKIPPING_MODULE)
        self.box.known_list(skips={"test_skips": 5})
        code, _ = self.box.run()
        self.assertEqual(code, verify.EXIT_PASSED)

    def test_known_failure_now_passing_only_hints(self) -> None:
        self.box.module("test_ok", PASSING_MODULE)
        self.box.known_list({"test_ok.Ok.test_ok": VERDICT_FAILING})
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_PASSED)
        self.assertEqual(status["summary"]["known_now_passing"], ["test_ok.Ok.test_ok"])
        self.assertIn("應更新清單", (self.box.status_dir / "verify_last.md").read_text(encoding="utf-8"))

    def test_unexpected_success_is_new(self) -> None:
        self.box.module("test_outcomes", ALL_OUTCOMES_MODULE)
        self.box.known_list(
            {"test_outcomes.Outcomes.test_fail": VERDICT_FAILING, "test_outcomes.Outcomes.test_error": VERDICT_FAILING},
            skips={"test_outcomes": 1},
        )
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual([f["id"] for f in status["summary"]["new_failures"]],
                         ["test_outcomes.Outcomes.test_unexpected_success"])

    def test_setup_class_error_is_new_and_rerun_by_class(self) -> None:
        self.box.module("test_fixture", SETUP_CLASS_ERROR_MODULE)
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        failure = status["summary"]["new_failures"][0]
        self.assertEqual(failure["id"], "setUpClass (test_fixture.Fixture)")
        self.assertEqual(failure["note"], "單獨重跑仍失敗")


class SchedulingTests(_SandboxTest):
    def test_crashing_module_does_not_stop_others(self) -> None:
        self.box.module("test_crash", CRASH_MODULE)
        self.box.module("test_ok", PASSING_MODULE)
        code, status = self.box.run()
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertEqual([e["module"] for e in status["summary"]["module_errors"]], ["test_crash"])
        self.assertEqual(status["summary"]["counts"].get(PASSED), 1)
        self.assertEqual(status["done_modules"], 2)

    def test_timeout_is_a_module_error(self) -> None:
        self.box.module("test_slow", SLOW_MODULE)
        started = time.monotonic()
        code, status = self.box.run(timeout=3)
        self.assertLess(time.monotonic() - started, 50)
        self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
        self.assertIn("逾時", status["summary"]["module_errors"][0]["detail"])

    def test_worker_count_does_not_change_classification(self) -> None:
        self.box.module("test_broken", FAILING_MODULE)
        self.box.module("test_ok", PASSING_MODULE)
        self.box.module("test_skips", SKIPPING_MODULE)
        self.box.known_list({"test_broken.Broken.test_broken": VERDICT_FAILING}, skips={"test_skips": 2})
        summaries = []
        for workers in (1, 3):
            code, status = self.box.run(workers=workers)
            self.assertEqual(code, verify.EXIT_PASSED)
            summary = dict(status["summary"])
            summaries.append(json.dumps(summary, sort_keys=True))
        self.assertEqual(summaries[0], summaries[1])


TIMED_MODULE = """
{marker}
import json, pathlib, time, unittest

LOG = pathlib.Path(__file__).with_suffix(".times")

class Timed(unittest.TestCase):
    def test_timed(self):
        started = time.time()
        time.sleep(1.0)
        LOG.write_text(json.dumps([started, time.time()]))
"""

# Overlap is proven by handshake, not by sleeping: a foreground module stays
# "running" until it sees the regular module, which looks for a running one.
HANDSHAKE_FOREGROUND_MODULE = """
{marker}
import json, pathlib, time, unittest

HERE = pathlib.Path(__file__)
RUNNING = HERE.with_suffix(".running")
SEEN = HERE.with_name("regular.seen")

class Foreground(unittest.TestCase):
    def test_foreground(self):
        started = time.time()
        RUNNING.write_text("x")
        deadline = time.monotonic() + 60
        while not SEEN.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        HERE.with_suffix(".times").write_text(json.dumps([started, time.time()]))
        RUNNING.unlink()
"""

HANDSHAKE_REGULAR_MODULE = """
import pathlib, time, unittest

HERE = pathlib.Path(__file__)

class Regular(unittest.TestCase):
    def test_regular(self):
        deadline = time.monotonic() + 60
        while not list(HERE.parent.glob("*.running")) and time.monotonic() < deadline:
            time.sleep(0.05)
        seen = bool(list(HERE.parent.glob("*.running")))
        if seen:
            HERE.with_name("regular.seen").write_text("x")
        self.assertTrue(seen, "no foreground module was running beside this one")
"""

FOREGROUND_LINE = verify.FOREGROUND_MARKER + " = True"


class ForegroundLaneTests(_SandboxTest):
    """Spec: local-verification, 需要前景視窗的測試模組必須一次只跑一個."""

    def _timed(self, name: str, foreground: bool) -> None:
        self.box.module(name, TIMED_MODULE.format(marker=FOREGROUND_LINE if foreground else ""))

    def _interval(self, name: str) -> tuple[float, float]:
        started, ended = json.loads((self.box.tests / f"{name}.times").read_text())
        return started, ended

    @staticmethod
    def _overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
        return a[0] < b[1] and b[0] < a[1]

    def test_marker_is_read_from_source_text(self) -> None:
        self.box.module("test_fg", FOREGROUND_LINE + "\nraise ImportError('never imported')\n")
        self.box.module("test_plain", "X = 1\n")
        self.box.module("test_comment", "# " + FOREGROUND_LINE + "\nY = '" + FOREGROUND_LINE + "'\n")
        self.box.module("test_false", verify.FOREGROUND_MARKER + " = False\n")
        self.assertTrue(verify.requires_foreground(self.box.tests, "test_fg"))
        self.assertTrue(verify.requires_foreground(self.box.tests, "test_fg.Some.test_method"))
        self.assertFalse(verify.requires_foreground(self.box.tests, "test_plain"))
        self.assertFalse(verify.requires_foreground(self.box.tests, "test_comment"))
        self.assertFalse(verify.requires_foreground(self.box.tests, "test_false"))
        self.assertFalse(verify.requires_foreground(self.box.tests, "test_missing"))

    def test_foreground_modules_never_overlap_but_run_beside_regular_ones(self) -> None:
        for name in ("test_fg_a", "test_fg_b"):
            self.box.module(name, HANDSHAKE_FOREGROUND_MODULE.format(marker=FOREGROUND_LINE))
        self.box.module("test_regular", HANDSHAKE_REGULAR_MODULE)
        code, status = self.box.run(workers=3)
        # test_regular passes only if it saw a foreground module running at the same time.
        self.assertEqual(code, verify.EXIT_PASSED, status["summary"])
        self.assertEqual(status["done_modules"], 3)
        self.assertFalse(self._overlap(self._interval("test_fg_a"), self._interval("test_fg_b")))

    def test_one_worker_runs_everything_one_at_a_time(self) -> None:
        self._timed("test_fg_a", True)
        self._timed("test_regular", False)
        code, _status = self.box.run(workers=1)
        self.assertEqual(code, verify.EXIT_PASSED)
        self.assertFalse(self._overlap(self._interval("test_fg_a"), self._interval("test_regular")))

    def test_foreground_only_run_goes_one_at_a_time(self) -> None:
        self._timed("test_fg_a", True)
        self._timed("test_fg_b", True)
        code, _status = self.box.run(workers=4)
        self.assertEqual(code, verify.EXIT_PASSED)
        self.assertFalse(self._overlap(self._interval("test_fg_a"), self._interval("test_fg_b")))

    def test_marker_does_not_change_classification(self) -> None:
        self.box.known_list(
            {"test_broken.Broken.test_broken": VERDICT_FAILING, "test_flaky.Flaky.test_flaky": VERDICT_FLAKY},
            skips={"test_skips": 2},
        )
        summaries = []
        # Each fake module starts with a blank line; the marker takes its place so
        # traceback line numbers in the summary stay identical.
        for marker in ("", FOREGROUND_LINE):
            (self.box.tests / "test_flaky.ran").unlink(missing_ok=True)
            self.box.module("test_broken", marker + FAILING_MODULE)
            self.box.module("test_new", marker + FAILING_MODULE.replace("Broken", "Fresh"))
            self.box.module("test_skips", marker + SKIPPING_MODULE)
            self.box.module("test_flaky", marker + FLAKY_MODULE)
            self.box.module("test_ok", PASSING_MODULE)
            code, status = self.box.run(workers=3)
            self.assertEqual(code, verify.EXIT_NEW_PROBLEMS)
            self.assertEqual(status["summary"]["flaky_passed_on_rerun"], ["test_flaky.Flaky.test_flaky"])
            summaries.append(json.dumps(status["summary"], sort_keys=True))
        self.assertEqual(summaries[0], summaries[1])


_FOCUS_CALL_RE = re.compile(r"(?<!def )\b(?:focus_get|focus_force|focus_displayof)\(")


def modules_missing_foreground_marker(tests_dir: Path, exclude: str = "") -> list[str]:
    """test_*.py modules that call a focus API directly (definitions of fakes don't count) without the marker."""
    return [
        path.stem
        for path in sorted(tests_dir.glob("test_*.py"))
        if path.name != exclude
        and _FOCUS_CALL_RE.search(path.read_text(encoding="utf-8", errors="replace"))
        and not verify.requires_foreground(tests_dir, path.stem)
    ]


class ForegroundMarkerCoverageTests(_SandboxTest):
    """Spec: local-verification, 漏標記."""

    def test_focus_using_modules_declare_the_marker(self) -> None:
        missing = modules_missing_foreground_marker(ROOT / "tests", exclude=Path(__file__).name)
        self.assertEqual(missing, [], "以下模組直接呼叫焦點操作，必須宣告 " + verify.FOREGROUND_MARKER + " = True")

    def test_unmarked_focus_call_is_listed(self) -> None:
        self.box.module("test_unmarked", "def check(widget):\n    return widget.focus_get()\n")
        self.box.module("test_marked", FOREGROUND_LINE + "\ndef check(widget):\n    widget.focus_force()\n")
        self.box.module("test_fake_only", "class Fake:\n    def focus_get(self):\n        return None\n")
        self.assertEqual(modules_missing_foreground_marker(self.box.tests), ["test_unmarked"])


class CliTests(_SandboxTest):
    def _main(self, *args: str) -> int:
        return verify.main(["--repo", str(self.box.root), "--change", "case", "--tests-dir", str(self.box.tests),
                            "--known-list", str(self.box.known), *args])

    def test_exit_codes(self) -> None:
        self.box.module("test_ok", PASSING_MODULE)
        self.assertEqual(self._main("--tier", "full"), verify.EXIT_PASSED)
        self.box.module("test_broken", FAILING_MODULE)
        self.assertEqual(self._main("--tier", "full"), verify.EXIT_NEW_PROBLEMS)
        self.box.known.unlink()
        self.assertEqual(self._main("--tier", "full"), verify.EXIT_TOOL_ERROR)
        status = json.loads((self.box.status_dir / "verify_last.json").read_text(encoding="utf-8"))
        self.assertEqual(status["verdict"], verify.VERDICT_TOOL_ERROR)

    def test_focused_without_modules_runs_nothing(self) -> None:
        self.box.module("test_ok", PASSING_MODULE)
        self.assertEqual(self._main("--tier", "focused"), verify.EXIT_TOOL_ERROR)
        self.assertFalse((self.box.status_dir / "results").exists())

    def test_focused_runs_only_requested(self) -> None:
        self.box.module("test_ok", PASSING_MODULE)
        self.box.module("test_broken", FAILING_MODULE)
        self.assertEqual(self._main("--tier", "focused", "test_ok"), verify.EXIT_PASSED)

    def test_boundary_runs_the_three_boundary_modules(self) -> None:
        for name in verify.BOUNDARY_MODULES:
            self.box.module(name, PASSING_MODULE)
        self.box.module("test_broken", FAILING_MODULE)
        self.assertEqual(self._main("--tier", "boundary"), verify.EXIT_PASSED)
        status = json.loads((self.box.status_dir / "verify_last.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(status["module_durations"]), sorted(verify.BOUNDARY_MODULES))

    def test_missing_tier_is_a_tool_error(self) -> None:
        self.assertEqual(self._main(), verify.EXIT_TOOL_ERROR)


class StatusFileTests(_SandboxTest):
    REQUIRED_FIELDS = ("tier", "started_at", "heartbeat_at", "pid", "done_modules", "total_modules", "running",
                       "summary", "verdict")

    def test_status_while_running_and_after(self) -> None:
        self.box.module("test_ok", PASSING_MODULE)
        self.box.module("test_broken", FAILING_MODULE)
        seen: list[dict] = []
        status_path = self.box.status_dir / "verify_last.json"

        def echo(line: str) -> None:
            if status_path.exists() and not seen:
                seen.append(json.loads(status_path.read_text(encoding="utf-8")))

        verify.run_verification(self.box.options(), echo=echo)
        running = seen[0]
        for name in self.REQUIRED_FIELDS:
            self.assertIn(name, running)
        self.assertEqual(running["verdict"], verify.VERDICT_RUNNING)
        final = json.loads(status_path.read_text(encoding="utf-8"))
        self.assertEqual(final["verdict"], verify.VERDICT_FAILED)
        self.assertEqual(final["done_modules"], 2)
        self.assertTrue((self.box.status_dir / "verify_last.md").exists())

    def _write_running_status(self, pid: int, heartbeat_epoch: float) -> Path:
        path = self.box.status_dir / "verify_last.json"
        verify.write_json_atomic(path, {"tier": "full", "verdict": verify.VERDICT_RUNNING, "pid": pid,
                                        "heartbeat_epoch": heartbeat_epoch, "heartbeat_at": "t",
                                        "done_modules": 3, "total_modules": 10, "running": ["test_x"]})
        return path

    def test_dead_process_reads_as_interrupted(self) -> None:
        proc = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
        dead_pid = int(proc.stdout.strip())
        path = self._write_running_status(dead_pid, time.time())
        verdict, status = verify.describe_status(path)
        self.assertEqual(verdict, verify.VERDICT_INTERRUPTED)
        text = verify.format_status(verdict, status, path)
        self.assertIn("3/10", text)
        self.assertIn("interrupted", text)

    def test_stale_heartbeat_reads_as_interrupted(self) -> None:
        import os

        path = self._write_running_status(os.getpid(), time.time() - verify.STALE_HEARTBEAT_SECONDS - 5)
        self.assertEqual(verify.describe_status(path)[0], verify.VERDICT_INTERRUPTED)

    def test_live_process_reads_as_running(self) -> None:
        import os

        path = self._write_running_status(os.getpid(), time.time())
        self.assertEqual(verify.describe_status(path)[0], verify.VERDICT_RUNNING)

    def test_process_alive_never_kills(self) -> None:
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
        try:
            self.assertTrue(verify.process_alive(proc.pid))
            self.assertIsNone(proc.poll())
        finally:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    unittest.main()
