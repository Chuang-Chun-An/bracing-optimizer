"""Presentation text for transient recognition progress (no engineering logic)."""

from .recognition_progress import RecognitionProgress


STAGE_LABELS = {
    "prepare": "準備來源與圖層",
    "waler": "辨識圍令",
    "strut": "辨識支撐",
    "brace": "辨識斜撐",
    "corner_brace": "辨識角撐",
    "column": "辨識中間柱",
    "beam": "辨識托梁",
    "associations": "建立工程關聯",
    "validation": "驗證辨識結果",
    "review": "建立檢核畫面",
}


def progress_text(event: RecognitionProgress, elapsed_seconds: float) -> str:
    seconds = max(0, int(elapsed_seconds))
    minutes, seconds = divmod(seconds, 60)
    detail = f"｜圖層：{event.layer_name}" if event.layer_name is not None else ""
    return (
        f"辨識中（{event.stage_index}/{event.total_stages}）｜"
        f"{STAGE_LABELS[event.stage_id]}{detail}｜已耗時 {minutes:02d}:{seconds:02d}"
    )
