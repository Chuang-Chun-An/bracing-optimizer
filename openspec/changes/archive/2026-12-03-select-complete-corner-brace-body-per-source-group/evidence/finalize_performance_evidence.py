"""Summarize completed fresh-process captures; never executes recognition."""
from __future__ import annotations

from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path

E = Path(__file__).resolve().parent
P = E / "performance"


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    normal = load(P / "normal-b2-01/summary.json")
    control = load(P / "candidate-control-01/summary.json")
    observed = load(P / "attribution-b2-01/summary.json")
    phases = load(P / "attribution-b2-01/phase-attribution.json.gz")
    validation = load(P / "candidate-control-01/control-validation.json")
    parity = load(P / "metadata-delta-behavior-comparison.json")
    before = load(E / "before/y05-third-root-ledger.json.gz")
    focus = set(phases["single_unit_multi_admitted_roots"])
    assert len(focus) == 16 and len(phases["root_counts"]) == len(before) == 76
    assert not validation["strict_equivalent_control"] and parity["passed"]
    assert parity["field_count"] == 11 and all(parity["instrumented_vs_normal"].values())
    expected_driver = "cde98e46ed0a1003c7f5a46a054a0484d0fe68ccabe6d4e8c5acd25da63d096e"
    assert hashlib.sha256((E / "measure_performance.py").read_bytes()).hexdigest() == expected_driver
    assert all(s["source_preserved"] and s["code_snapshot_unchanged"] and s["driver_sha256"] == expected_driver
               for s in (normal, control, observed))
    roots = []
    for key, row in sorted(phases["root_counts"].items()):
        old = before[key]
        assert old["route"] == row["route"] == "canonical"
        geometry = old["geometry"]
        previous = {"raw": len(old["bundle"]["projection"]["raw"]), "supports": len(geometry["sources"]),
                    "tracks": len(geometry["tracks"]), "pairs": len(geometry["pairs"]), "bodies": len(geometry["bodies"]),
                    "admitted": sum(a["admitted"] for a in old["admissions"]),
                    "contours": old["ownership"]["assessment"]["contour_count"],
                    "outlines": len(old["ownership"]["assessment"]["outlines"]),
                    "active": len(old["ownership"]["bodies"])}
        assert all(previous[k] == row[k] for k in ("raw", "supports", "tracks", "pairs", "bodies", "admitted", "contours"))
        previous["outline_loop_opportunity_bound"] = previous["active"] * 2 * previous["contours"]
        current = {k: row[k] for k in previous if k != "outline_loop_opportunity_bound"}
        current["outline_loop_opportunity_bound"] = row["active"] * 2 * row["contours"]
        roots.append({"root": key, "focus_16": key in focus, "units": row["units"],
                      **{"before_" + k: v for k, v in previous.items()},
                      **{"after_" + k: v for k, v in current.items()}})
    write_csv(P / "root-work-counts.csv", roots)
    counts = {}
    for scope in ("all_roots", "single_unit_multi_admitted"):
        selected = roots if scope == "all_roots" else [r for r in roots if r["focus_16"]]
        counts[scope] = {"roots": len(selected), "before": {}, "after": {}}
        for phase in ("before", "after"):
            for name in ("raw", "supports", "tracks", "pairs", "bodies", "admitted", "active", "contours", "outlines", "outline_loop_opportunity_bound"):
                counts[scope][phase][name] = sum(r[phase + "_" + name] for r in selected)
    counters = {scope: Counter() for scope in ("all_roots", "single_unit_multi_admitted", "drawing_only")}
    for entry in phases["execution_counts"]:
        scope = "all_roots" if entry["root"] in before else "drawing_only"
        counters[scope][entry["kind"]] += entry["count"]
        if entry["root"] in focus:
            counters["single_unit_multi_admitted"][entry["kind"]] += entry["count"]
    invalid = [r for r in phases["execution_counts"] if ("disabled" in r["kind"] or "invalid" in r["kind"]) and r["count"]]
    assert invalid == []
    for scope in ("all_roots", "single_unit_multi_admitted"):
        assert counters[scope]["outlines.body_terminal_contour_loop_bound"] == counts[scope]["after"]["outline_loop_opportunity_bound"]
    write_csv(P / "phase-costs.csv", [{**r, "inclusive_costs_cannot_be_summed": True} for r in phases["phase_aggregates"]])
    write_csv(P / "root-phase-costs.csv", [{**r, "inclusive_costs_cannot_be_summed": True} for r in phases["phase_totals"]])
    write_json(P / "execution-counts-summary.json", {**{k: dict(v) for k, v in counters.items()},
               "memo_disabled_or_invalid_requests": 0, "memo_disabled_inside_query": 0,
               "invalid_counter_entries": invalid,
               "outline_loop_bound_is_an_opportunity_bound_not_predicate_executions": True})
    observations = []
    for label, s in (("normal-b2-01", normal), ("candidate-control-01", control), ("attribution-b2-01", observed)):
        observations.append({"label": label, "instrumented": s["instrumented"], "candidate_control": s["candidate_control"],
                             "full_read_and_recognize_wall_seconds": s["full_read_and_recognize_wall_seconds"],
                             "read_seconds": s["read_seconds"], "recognize_wall_seconds": s["recognize_wall_seconds"],
                             "counts": s["counts"], "driver_sha256": s["driver_sha256"]})
    delta = normal["full_read_and_recognize_wall_seconds"] - control["full_read_and_recognize_wall_seconds"]
    relative = delta / control["full_read_and_recognize_wall_seconds"] * 100
    result = {"performance_conclusion": "inconclusive", "observations": observations,
              "normal_minus_candidate_control_seconds": delta,
              "normal_minus_candidate_control_percent": relative,
              "directional_observation": "The single normal B2 observation is longer than the single candidate-control observation; this direction is preserved, not presented as a proven regression.",
              "strict_historical_equivalent_control": False,
              "control_validation": "candidate-control-01/control-validation.json",
              "original_projection_fields_exact": 11, "projection_keys_equal": True,
              "control_world_new_field": "_corner_brace_body_dispositions",
              "control_private_guard_equal": False, "control_ignore_policy_widened": False,
              "normal_vs_instrumented_projection_world_review_exact": parity["instrumented_vs_normal"],
              "normal_vs_accepted_pre_G4_snapshot": "All 11 projection fields, Review, private guard and every existing World field are exact; only the explicitly approved selected_source_ids/source_audit metadata fields are new.",
              "memo_disabled_or_invalid_requests": 0, "memo_disabled_inside_query": 0,
              "root_work_counts": counts, "focus_roots": sorted(focus),
              "phase_aggregates": phases["phase_aggregates"], "execution_counts": {k: dict(v) for k, v in counters.items()},
              "limitations": ["One run per mode, no statistical repeats or historical equivalent source checkout.",
                              "Candidate control fails the unchanged strict World equivalence requirement and is not a historical baseline.",
                              "Normal wall installs no observation hooks; attribution is a separate fresh process with overlapping inclusive timings.",
                              "Tcl root initialization, serialization/evidence export and hashing are outside the timed read-and-recognize scope.",
                              "No concurrent heavy repository suite or asset recognition during the three captures; lightweight reads/report writing continued.",
                              "The observed lower instrumented wall does not establish acceleration or instrumentation overhead; no causal inference from single fresh-process timings.",
                              "Unchanged raw fragments, full 602 Body/admission ledger and 215 provenance/terminal proof calls are retained; this is active-host reduction, not elimination of all loser work.",
                              "Phase costs overlap. Do not sum parent/child or root/drawing aggregates, and do not extrapolate 16 roots to all drawings."],
              "source_snapshot_boundaries": "Full repository suite and four-asset after-final are pre-G4 shared-source-audit metadata. These three measurements include the final G4 delta; separate exact metadata/parity comparisons validate the final current Y05 pipeline."}
    write_json(P / "performance-summary.json", result)
    phase_index = {(r["scope"], r["phase"]): r for r in phases["phase_aggregates"]}
    lines = ["# Stage G 效能證據", "", "## 閱讀導航", "",
             "- P0／現在必讀：下列觀測與結論、比較限制。", "- P1／實作前閱讀：`../performance-method.md` 的隔離契約與 hook 範圍。",
             "- P2／需要時再讀：`performance-summary.json`、逐 root CSV 及三個原始 capture 目錄。", "",
             "## 觀測與結論", "", "**完整 wall time 結論仍是 inconclusive。** 三個 fresh process 依序執行，未與完整 suite 或其他重型 DXF 辨識並行。正式 normal 沒有 observer；attribution 是另一個有記時 hook 的執行。", "",
             "| 執行 | read + recognize 秒 | read 秒 | recognize 秒 | formal／Bodies |", "|---|---:|---:|---:|---:|"]
    for r in observations:
        lines.append(f"| {r['label']} | {r['full_read_and_recognize_wall_seconds']:.6f} | {r['read_seconds']:.6f} | {r['recognize_wall_seconds']:.6f} | {r['counts']['formal_corner_braces']}／{r['counts']['structured_bodies']} |")
    lines += ["", f"單次 normal 比 candidate control 長 **{delta:.6f} 秒（{relative:.2f}%）**。保留這個方向性觀測；目前不能宣稱加速，也不能將它定為確定退化。attribution 的較短 wall 也不能用來反推正式流程較快。", "",
              "候選 control 的11個原 projection fields、keys 與 Review 全部和 Before 相同；World 新增 `_corner_brace_body_dispositions`，私有 guard 也不同，所以未通過原本嚴格的歷史等價條件。**沒有擴大忽略欄位，也沒有把它稱為歷史 baseline。**", "",
              "最終 normal 和 accepted after-final 的11欄 projection、Review、私有 guard 與所有原 World 欄位完全相同；World 僅多出已核准的來源摘要 metadata。normal／instrumented 的完整 projection、含新 audit 的 World、Review 全部完全相同。memo disabled／invalid requests 及 query 內 disable 次數都是0。", "",
              "## 工作量", "", "| 範圍 | raw／supports | Tracks／pairs／Bodies | admitted | Ownership active hosts | contours | outlines |", "|---|---:|---:|---:|---:|---:|---:|"]
    for scope, label in (("all_roots", "全部76 roots"), ("single_unit_multi_admitted", "集中增加的16 roots")):
        a, b = counts[scope]["before"], counts[scope]["after"]
        lines.append(f"| {label} | {b['raw']}／{b['supports']} | {b['tracks']}／{b['pairs']}／{b['bodies']} | {b['admitted']}（不變） | {a['active']}→{b['active']} | {a['contours']}→{b['contours']} | {a['outlines']}→{b['outlines']} |")
    lines += ["", "原始 fragments、25 mm Tracks／pairs／Bodies 與全部 admission truths 保留。減少的是進入 active Ownership 的 hosts 及其 outlines；全部215筆 admitted 的 terminal／provenance proof views 仍會建立（其中16 roots為155筆）。不能將 host 減少視為所有下游成本等比例下降。", "",
              "`hosts × 2 terminals × contours` 的 outline 迴圈機會上界，全76 roots為161680→57152，16 roots為116560→12032；這是機會上界，**不是實際幾何 predicate 比較次數**。實際 memo requests、entry additions 與 grouping comparisons 在 `execution-counts-summary.json`。", "",
              "## 分段成本（秒）", "", "下表為 attribution 的 inclusive 成本。Ownership adapter 包含 terminal／Ownership；Ownership 包含 contours／outlines；outlines 包含 anchoring。**不能加總這些列，也不能與 drawing-only 成本或完整 wall 相加。**", "",
              "| Phase | 全部76 roots | 16 roots |", "|---|---:|---:|"]
    for phase in ("grouping", "ranking", "core", "terminal_cuts", "contours", "outlines", "anchoring", "ownership_adapter", "ownership_total", "provenance_view", "provenance_runtime_audit", "diagnostic_stopped_evidence"):
        lines.append(f"| {phase} | {phase_index['all_roots', phase]['inclusive_seconds']:.6f} | {phase_index['single_unit_multi_admitted', phase]['inclusive_seconds']:.6f} |")
    lines += ["", "Drawing-only phases 沒有依候選數分攤到16 roots：", "", "| Phase | 秒 |", "|---|---:|"]
    for r in phases["phase_aggregates"]:
        if r["scope"] == "drawing_only":
            lines.append(f"| {r['phase']} | {r['inclusive_seconds']:.6f} |")
    lines += ["", "finite finalization 位於連接建立前；result finalization 位於實際 Workflow connection 之後，兩者分開量測。G4 runtime audit 按 root共享建立，不把 evidence JSON 匯出時間算成產品 provenance 成本。", "",
              "## 比較限制", "", "每個模式只有一次觀測；沒有可通過嚴格全 World 契約的歷史隔離控制，也沒有統計重複。三次 wall 不同，無證據能將差值歸因於單一 phase。Tk初始化、序列化、gzip匯出與hash在計時外。完整 suite／四檔 after-final 屬 metadata delta 前快照；最後 actual Y05 pipeline 與 metadata exact比較另列，不能說成重新執行完整 suite。", "",
              "詳情：`metadata-delta-behavior-comparison.json`、`candidate-control-01/control-validation.json`、`candidate-control-01/control-validation-supplement.json`、`phase-costs.csv`、`root-phase-costs.csv`、`root-work-counts.csv`。不外推全檔效益，不宣稱加速或確定退化。", ""]
    (P / "performance-report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"performance_conclusion": "inconclusive", "observations": [{"label": r["label"], "wall": r["full_read_and_recognize_wall_seconds"]} for r in observations], "root_work_counts": counts, "parity": parity["instrumented_vs_normal"], "disabled_invalid_counters": 0}, ensure_ascii=True))


if __name__ == "__main__":
    main()
