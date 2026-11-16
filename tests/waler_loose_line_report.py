"""Compare exact-source fixture evidence without re-recording expectations."""
from __future__ import annotations

import json
from pathlib import Path


DIRECT_FIELDS = ("recognition_method", "start", "end", "source_width", "source_width_state",
                 "material_spec", "contact_face_state", "engineering_line_authority")


def build_report(before: dict, after: dict) -> dict:
    report = {}
    for name, old in before.items():
        new = after[name]
        unchanged = []
        for identity, facts in old["source_facts"].items():
            if facts["root_type"] != "LINE":
                assert new["source_facts"].get(identity) == facts, (name, identity, "non-LINE facts changed")
                unchanged.append(identity)
        suppressed = lambda value: [(item["handle"], item["detail"]) for item in value["debug"]
                                    if "AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY" in item["detail"]]
        assert suppressed(old) == suppressed(new), (name, "suppression changed")
        old_members = {tuple(item["source_handles"]): item for item in old["walers"]}
        new_members = {tuple(item["source_handles"]): item for item in new["walers"]}
        changes = []
        for handles in sorted(old_members.keys() | new_members.keys()):
            first, second = old_members.get(handles), new_members.get(handles)
            changed_fields = {field: {"before": first.get(field) if first else None,
                                     "after": second.get(field) if second else None}
                              for field in DIRECT_FIELDS
                              if first is None or second is None or first.get(field) != second.get(field)}
            if changed_fields:
                changes.append({"handles": handles, "fields": changed_fields,
                                "before_facts": old["source_facts"].get("|".join(handles)),
                                "after_facts": new["source_facts"].get("|".join(handles))})
        line_sources = []
        for item in new["debug"]:
            if item["role"] != "waler" or item["entity_type"] != "LINE":
                continue
            handle = item["handle"]
            evidence = None
            if item["detail"].startswith('{"policy":"waler_loose_line_v1"'):
                evidence = json.loads(item["detail"])
            line_sources.append({
                "handle": handle, "status": item["status"],
                "before_subjects": [handles for handles in old_members if handle in handles],
                "after_subjects": [handles for handles in new_members if handle in handles],
                "before_problems": [message for message in old["messages"] if handle in message["source_handles"]],
                "after_problems": [message for message in new["messages"] if handle in message["source_handles"]],
                "evidence": evidence,
            })
        downstream = []
        for role in ("struts", "braces"):
            first = {tuple(item["source_handles"]): item for item in old[role]}
            second = {tuple(item["source_handles"]): item for item in new[role]}
            for handles in sorted(first.keys() | second.keys()):
                a, b = first.get(handles), second.get(handles)
                fields = {field: {"before": a.get(field) if a else None, "after": b.get(field) if b else None}
                          for field in set(a or {}) | set(b or {})
                          if field not in {"candidate_points", "line_candidates"} and
                          (a is None or b is None or a.get(field) != b.get(field))}
                if fields:
                    downstream.append({"role": role, "handles": handles, "fields": fields})
        report[name] = {"fingerprint": old["fingerprint"], "counts": [len(old_members), len(new_members)],
                        "unchanged_non_line_source_facts": unchanged, "suppression_unchanged": True,
                        "waler_changes": changes, "line_sources": line_sources, "downstream_changes": downstream}
    return report


def main():
    root = Path("openspec/changes/revise-waler-loose-line-recognition/verification")
    before, after = (json.loads((root / name).read_text(encoding="utf8")) for name in ("before.json", "after.json"))
    report = build_report(before, after)
    (root / "exact-source-comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    for name, record in report.items():
        print(name, record["counts"], "non-LINE unchanged", len(record["unchanged_non_line_source_facts"]),
              "Waler changes", len(record["waler_changes"]), "downstream", len(record["downstream_changes"]))


if __name__ == "__main__":
    main()
