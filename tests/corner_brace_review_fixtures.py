"""Decode only the shipped CornerBrace Review JSON fixture records.

This is test infrastructure, not a product serializer or identity registry.
No historical investigation modules or pickle inputs are used at test runtime.
"""
from dataclasses import is_dataclass
import gzip
import importlib
import json
from pathlib import Path
import struct
from typing import Any


FIXTURES = Path(__file__).parent / "fixtures/corner_brace_review_compatibility"


def load_fixture(name: str) -> Any:
    with gzip.open(FIXTURES / name, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def _decode(value: Any, permitted: frozenset[str]) -> Any:
    if value is None or type(value) in (str, int, bool):
        return value
    if not isinstance(value, dict) or len(value) != 1 and set(value) != {"record", "fields"}:
        raise ValueError("Unsupported portable fixture value")
    if "binary64" in value:
        return struct.unpack(">d", bytes.fromhex(value["binary64"]))[0]
    if "path" in value:
        return Path(value["path"])
    if "record" in value:
        name = value["record"]
        if name not in permitted or not name.startswith(("dxf_import.", "bracing_optimizer.domain.")):
            raise ValueError("Unregistered fixture record")
        module, _, class_name = name.rpartition(".")
        record_type = getattr(importlib.import_module(module), class_name)
        if not is_dataclass(record_type):
            raise ValueError("Expected a dataclass fixture record")
        return record_type(**{k: _decode(v, permitted) for k, v in value["fields"].items()})
    if "mapping" in value:
        return {_decode(k, permitted): _decode(v, permitted) for k, v in value["mapping"]}
    for name, constructor in (("tuple", tuple), ("list", list), ("set", set), ("frozenset", frozenset)):
        if name in value:
            return constructor(_decode(v, permitted) for v in value[name])
    raise ValueError("Unknown portable fixture tag")


def load_canonical_review(case: str) -> dict[str, Any]:
    permitted = frozenset(json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))["record_classes"])
    return _decode(load_fixture(case + ".canonical-review.json.gz"), permitted)
