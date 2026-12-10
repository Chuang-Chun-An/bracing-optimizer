"""Transient, optional observations of one complete recognition operation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
import logging


STAGES = (
    "prepare", "waler", "strut", "brace", "corner_brace", "column",
    "beam", "associations", "validation", "review",
)


@dataclass(frozen=True)
class RecognitionProgress:
    stage_id: str
    layer_name: str | None = None

    def __post_init__(self) -> None:
        if self.stage_id not in STAGES:
            raise ValueError(f"Unknown recognition stage: {self.stage_id}")

    @property
    def stage_index(self) -> int:
        return STAGES.index(self.stage_id) + 1

    @property
    def total_stages(self) -> int:
        return len(STAGES)


ProgressCallback = Callable[[RecognitionProgress], None]


class ProgressReporter:
    """Non-authoritative observer; retries share the same high-water mark."""

    def __init__(self, callback: ProgressCallback | None = None) -> None:
        self._callback = callback
        self._current: RecognitionProgress | None = None

    def __call__(self, stage_id: str, layer_name: str | None = None) -> None:
        event = RecognitionProgress(stage_id, layer_name)
        if self._current is not None and event.stage_index < self._current.stage_index:
            return
        if event == self._current:
            return
        self._current = event
        if self._callback is not None:
            try:
                self._callback(event)
            except Exception:
                # Observation must never change recognition or its failure semantics.
                logging.getLogger(__name__).exception("Recognition progress observer failed")
                self._callback = None

    def retry(self) -> None:
        """Keep the operation stage, clear stale layer detail during replay."""
        if self._current is not None:
            self(self._current.stage_id)
