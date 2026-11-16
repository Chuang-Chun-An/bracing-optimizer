$ErrorActionPreference = 'Stop'
$panSource = (Get-ChildItem assets/sample_dxf -Filter 'Y1A*.dxf' -File | Select-Object -First 1).FullName
$panDirectory = 'tmp/dxf_preview_pan_investigation/timer8-product-final'
New-Item -ItemType Directory -Path $panDirectory -Force | Out-Null
$panRuns = @(
 @{ Name='before-1'; Root='tmp/dxf_preview_pan_investigation/m2-before-timer' },
 @{ Name='after-1'; Root='.' },
 @{ Name='after-2'; Root='.' },
 @{ Name='before-2'; Root='tmp/dxf_preview_pan_investigation/m2-before-timer' },
 @{ Name='before-3'; Root='tmp/dxf_preview_pan_investigation/m2-before-timer' },
 @{ Name='after-3'; Root='.' }
)
foreach ($panRun in $panRuns) {
 Write-Output ('Starting '+$panRun.Name)
 & .\.venv\Scripts\python.exe -u -B -X utf8 tools/benchmark_dxf_preview_pan.py --module-root $panRun.Root --source $panSource --output ($panDirectory+'/'+$panRun.Name+'.json') --product-pan-probe --rounds 1
 if ($LASTEXITCODE -ne 0) { throw ('Probe failed: '+$panRun.Name) }
}
