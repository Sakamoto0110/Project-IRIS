param(
    [string]$Blender=(Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe'),
    [switch]$Smoke
)
$ErrorActionPreference='Stop'
$dir=Join-Path $PSScriptRoot 'tmp'
[System.IO.Directory]::CreateDirectory($dir) | Out-Null
$env:TEMP=$env:TMP=$dir
$env:PYTHONDONTWRITEBYTECODE='1'
$log=Join-Path $PSScriptRoot 'bake.log'
$extra=@()
if($Smoke){
    $log=Join-Path $PSScriptRoot 'smoke.log'
    $extra=@('--smoke')
}
& $Blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 3 --python (Join-Path $PSScriptRoot 'bake.py') -- @extra *> $log
$status=$LASTEXITCODE
Get-Content -LiteralPath $log -Tail 16
exit $status
