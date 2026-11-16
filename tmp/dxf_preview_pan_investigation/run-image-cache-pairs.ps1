param([string]$OutputRoot = 'tmp/dxf_preview_pan_investigation/image-cache-pairs')
$ErrorActionPreference = 'Stop'
$dxf = (Get-ChildItem -LiteralPath assets/sample_dxf -Filter 'Y1A*.dxf' | Select-Object -First 1).FullName
$order = @('vector-1', 'image-1', 'image-2', 'vector-2', 'vector-3', 'image-3')
foreach ($sample in $order) {
    Write-Output "START $sample"
    $arguments = @('-B', '-X', 'utf8', 'tools/benchmark_dxf_preview_image_cache.py',
        '--module-root', '.', '--source', $dxf, '--output',
        "$OutputRoot/$sample.json",
        '--product-pan-probe', '--rounds', '1')
    if ($sample.StartsWith('image-')) { $arguments += '--image-cache' }
    & .venv/Scripts/python.exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed: $sample" }
    Write-Output "DONE $sample"
}
