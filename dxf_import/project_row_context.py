"""Read-only member naming shared by previews and formal Project conversion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping, Sequence

if TYPE_CHECKING:
    from .models import DXFImportResult


@dataclass(frozen=True)
class ProjectRowContext:
    waler_ids: tuple[str, ...]
    strut_ids: tuple[str, ...]
    brace_ids: tuple[str, ...]
    reserved_waler_groups: frozenset[str]


def project_row_context(
    result: DXFImportResult,
    existing_rows: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
) -> ProjectRowContext:
    """Allocate snapshot names without converting rows or checking completion."""
    existing_rows = existing_rows or {}

    def allocate(table: str, field: str, prefix: str, count: int) -> tuple[str, ...]:
        used = {str(row.get(field, "")) for row in existing_rows.get(table, ())}
        names = []
        number = 1
        while len(names) < count:
            candidate = f"{prefix}{number}"
            number += 1
            if candidate not in used:
                used.add(candidate)
                names.append(candidate)
        return tuple(names)

    return ProjectRowContext(
        allocate("walers", "WalerID", "W", len(result.walers)),
        allocate("struts", "StrutID", "S", len(result.struts)),
        allocate("braces", "BraceID", "B", sum(m.has_formal_connection for m in result.braces)),
        frozenset(str(row.get("SharedLayoutGroup", "") or "").strip()
                  for row in existing_rows.get("walers", ())),
    )
