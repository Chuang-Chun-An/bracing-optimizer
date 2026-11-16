"""Versioned provenance linking two historical physical Waler plans."""
from __future__ import annotations

from collections.abc import Mapping


def validate_waler_shared_link(value: object, *, member_id: str | None = None) -> dict:
    if (not isinstance(value, Mapping)
            or set(value) != {"version", "candidate_id", "member_ids", "input_signature"}
            or type(value["version"]) is not int or value["version"] != 1):
        raise ValueError("雙圍令共同候選 link 格式或版本錯誤。")
    for field in ("candidate_id", "input_signature"):
        token = value[field]
        if not isinstance(token, str) or len(token) != 64 or any(c not in "0123456789abcdef" for c in token):
            raise ValueError("雙圍令共同候選 signature 無效。")
    identifiers = value["member_ids"]
    if (not isinstance(identifiers, (list, tuple)) or len(identifiers) != 2
            or any(not isinstance(identifier, str) or not identifier.strip() for identifier in identifiers)
            or len(set(identifiers)) != 2 or member_id is not None and member_id not in identifiers):
        raise ValueError("雙圍令共同候選必須引用兩支不同且包含本支的實體圍令。")
    return {"version": 1, "candidate_id": value["candidate_id"], "member_ids": list(identifiers),
            "input_signature": value["input_signature"]}
