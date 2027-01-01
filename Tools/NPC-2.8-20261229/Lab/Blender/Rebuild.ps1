[CmdletBinding()]
param(
    [string]$Blender = (Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe'),
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$Cache = Join-Path $PSScriptRoot 'cache'
[void][IO.Directory]::CreateDirectory($Cache)
$PrivateEnvironment = @{
    TEMP = $Cache
    TMP = $Cache
    BLENDER_USER_CONFIG = Join-Path $Cache 'config'
    BLENDER_USER_SCRIPTS = Join-Path $Cache 'scripts'
    BLENDER_USER_DATAFILES = Join-Path $Cache 'data'
    BLENDER_USER_EXTENSIONS = Join-Path $Cache 'extensions'
    PYTHONDONTWRITEBYTECODE = '1'
}
$Previous = @{}
foreach ($Pair in $PrivateEnvironment.GetEnumerator()) {
    $Previous[$Pair.Key] = [Environment]::GetEnvironmentVariable($Pair.Key)
    [Environment]::SetEnvironmentVariable($Pair.Key,$Pair.Value)
}
$Previous['NODE_PATH'] = $env:NODE_PATH
Push-Location -LiteralPath $Root
try {
    $Options = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
    $Verification = @('artifacts/Blender/Iris.blend','--python','Lab/Blender/verify.py','--')
    if (-not $CheckOnly) {
        & $Blender @Options --python Lab/Blender/build.py
        if ($LASTEXITCODE) { throw "Build failed with code $LASTEXITCODE" }
        $Verification += '--render'
    }
    & $Blender @Options @Verification
    if ($LASTEXITCODE) { throw "Verification failed with code $LASTEXITCODE" }
    if (-not $CheckOnly) {
        $Node = (Get-Command node -CommandType Application | Select-Object -First 1).Source
        $Modules = Join-Path (Split-Path $Node) '..\node_modules'
        if (Test-Path -LiteralPath $Modules) {
            $env:NODE_PATH = @($env:NODE_PATH,(Resolve-Path -LiteralPath $Modules).Path) -join ';'
        }
        & $Node Lab/Blender/sheets.cjs
        if ($LASTEXITCODE) { throw "Overview export failed with code $LASTEXITCODE" }
    }
}
finally {
    Pop-Location
    foreach ($Pair in $Previous.GetEnumerator()) {
        [Environment]::SetEnvironmentVariable($Pair.Key,$Pair.Value)
    }
}
