param([string]$Blender=(Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe'),
      [string[]]$Only=@('baseline','light','medium','dense','extreme','crowd'))
$ErrorActionPreference='Stop'
$variants=[ordered]@{baseline=0;light=96;medium=384;dense=1536;extreme=4608;crowd=0}
$env:TEMP=$env:TMP=[IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot 'tmp')).FullName
$env:PYTHONDONTWRITEBYTECODE='1'
[System.IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot 'density')) | Out-Null
foreach($label in $variants.Keys){
  if($Only -notcontains $label){continue}
  $log=Join-Path $PSScriptRoot "density/$label.log"
  $env:IRIS_EXTRA_THREADS=[string]$variants[$label]
  $env:IRIS_BENCH_VARIANT=$label
  & $Blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 3 --python (Join-Path $PSScriptRoot 'build_hair.py') -- --glb *> $log
  if($LASTEXITCODE){ Get-Content -LiteralPath $log -Tail 16;exit $LASTEXITCODE }
  Get-Content -LiteralPath $log|Select-String -Pattern 'Hair groups|GLB .+ bytes|Done [0-9]' |ForEach-Object {$_.Line}
}
