from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DXF_DIR = PROJECT_ROOT / "assets" / "sample_dxf"

# The former sample ``Y29_test.dxf`` left the user materials on 2026-12-14.  The
# release project case ships the byte-identical drawing, so tests read it there.
# It is not part of SAMPLE_DXF_PATHS; replacing that project drawing affects
# these tests, which then fail instead of being skipped.
PROJECT_CASES_DIR = PROJECT_ROOT / "assets" / "project_cases"
Y29_DXF_PATH = PROJECT_CASES_DIR / "Y29車站第一層支撐" / "source" / "source.dxf"
Y29_FIRST_FLOOR_DXF_PATH = SAMPLE_DXF_DIR / "y29第一層.dxf"
Y1A_DXF_PATH = SAMPLE_DXF_DIR / "Y1A擋土支撐簡化版.dxf"
Y05_DXF_PATH = (
    SAMPLE_DXF_DIR
    / "670-CO-Y05-FW-圖紙 - 005 - Y05站 安全支撐系統 第一層支撐平面圖.dxf"
)
Y05_THIRD_FLOOR_DXF_PATH = SAMPLE_DXF_DIR / "Y05第三層支撐平面圖.dxf"

SAMPLE_DXF_PATHS = (
    Y29_FIRST_FLOOR_DXF_PATH,
    Y1A_DXF_PATH,
    Y05_DXF_PATH,
    Y05_THIRD_FLOOR_DXF_PATH,
)
SAMPLE_DXF_FILENAMES = frozenset(path.name for path in SAMPLE_DXF_PATHS)
