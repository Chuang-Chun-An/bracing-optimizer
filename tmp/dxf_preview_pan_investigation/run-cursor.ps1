$ErrorActionPreference = 'Stop'
$panSource = (Get-ChildItem assets/sample_dxf -Filter 'Y1A*.dxf' -File | Select-Object -First 1).FullName
$panDirectory = 'tmp/dxf_preview_pan_investigation/cursor-final'
New-Item -ItemType Directory -Path $panDirectory -Force | Out-Null
$panRuns = @(
    @{ Name='before-1'; Root='tmp/dxf_preview_pan_investigation/m1-before-cursor'; Reverse=$false },
    @{ Name='after-1'; Root='.'; Reverse=$false },
    @{ Name='after-2'; Root='.'; Reverse=$true },
    @{ Name='before-2'; Root='tmp/dxf_preview_pan_investigation/m1-before-cursor'; Reverse=$true },
    @{ Name='before-3'; Root='tmp/dxf_preview_pan_investigation/m1-before-cursor'; Reverse=$false },
    @{ Name='after-3'; Root='.'; Reverse=$false }
)
foreach ($panRun in $panRuns) {
    Write-Output ('Starting ' + $panRun.Name)
    $panArguments = @('-u','-B','-X','utf8','tools/benchmark_dxf_preview_pan.py','--module-root',$panRun.Root,'--source',$panSource,'--output',($panDirectory+'/'+$panRun.Name+'.json'),'--measurement-probe','--rounds','1')
    if ($panRun.Reverse) { $panArguments += '--reverse-probe-order' }
    & .\.venv\Scripts\python.exe @panArguments
    if ($LASTEXITCODE -ne 0) { throw ('Probe failed: '+$panRun.Name) }
}
