"""Optional display locations attached where an existing check fails.

Locations never determine validity. Relative locations are resolved against the
same row snapshot as their original message, not by interpreting message text.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class InputIssueLocation:
    field: str
    table: str = ""
    row_index: int = 0
    slot: int | None = None
    subfield: str | None = None

    def resolve(self, table: str, row_index: int) -> InputIssueLocation:
        return replace(self, table=self.table or table, row_index=self.row_index or row_index)


class LocatedText(str):
    """String-compatible intermediate value; public reports keep plain messages."""

    locations: tuple[InputIssueLocation, ...]

    def __new__(cls, text: str, locations: tuple[InputIssueLocation, ...] = ()) -> LocatedText:
        value = super().__new__(cls, text)
        value.locations = locations
        return value

    def __getnewargs__(self):
        return str(self), self.locations


def located(message: str, *fields: str, slot: int | None = None,
            subfield: str | None = None) -> str:
    return LocatedText(message, tuple(InputIssueLocation(name, slot=slot, subfield=subfield)
                                     for name in fields))


def error_locations(error: ValueError, field: str) -> tuple[InputIssueLocation, ...]:
    """Use structural exception facts; an unknown slot stays a block location."""
    slots = getattr(error, "slot_indices", ())
    return tuple(InputIssueLocation(field, slot=slot, subfield=getattr(error, "subfield", None))
                 for slot in slots) or (InputIssueLocation(field),)
