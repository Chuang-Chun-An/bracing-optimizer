$ErrorActionPreference = 'Stop'
& .venv/Scripts/python.exe -B -X utf8 tools/investigate_dxf_preview_capture.py --output tmp/dxf_preview_pan_investigation/black-frame-diagnosis/confirmed-2 --count 20 --reverse
if ($LASTEXITCODE -ne 0) { throw 'confirmed-2 failed' }
& .venv/Scripts/python.exe -B -X utf8 tools/investigate_dxf_preview_capture.py --output tmp/dxf_preview_pan_investigation/black-frame-diagnosis/confirmed-3 --count 20
if ($LASTEXITCODE -ne 0) { throw 'confirmed-3 failed' }
