"""Write the user-approved current Y05 third-floor regression baseline."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from tests.current_y05_corner_brace_baseline import (  # noqa: E402
    current_y05_corner_brace_projection,
    write_current_y05_corner_brace_baseline,
)


if __name__ == "__main__":
    payload = current_y05_corner_brace_projection()
    write_current_y05_corner_brace_baseline(payload)
    print(payload["counts"], flush=True)
