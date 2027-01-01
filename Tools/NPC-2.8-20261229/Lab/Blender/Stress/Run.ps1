[CmdletBinding()]
param(
    [string]$Blender = (Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe'),
    [ValidateRange(2704,20000)][int]$Count = 6144
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..')).Path
$Out = Join-Path $Root 'artifacts\benchmarks\BlenderStress'
$SourceDirectory = Join-Path $Root 'artifacts\Blender'
$Source = Join-Path $SourceDirectory 'Iris.blend'
$Cache = Join-Path $PSScriptRoot 'cache'
$Fixture = Join-Path $Cache 'roundtrip-test.blend'
$Script = Join-Path $PSScriptRoot 'stress.py'
$Pinned = '2f5643c8c2b7146491eafa697e209c5a911f8201047c21f39cd9677ad7ef4010'
[void][IO.Directory]::CreateDirectory($Cache)
[void][IO.Directory]::CreateDirectory($Out)

function Get-IrisEvidenceInventory {
    foreach ($Item in (Get-ChildItem -LiteralPath $SourceDirectory -Recurse -File | Sort-Object FullName)) {
        [ordered]@{
            file = $Item.FullName.Substring($SourceDirectory.Length+1).Replace('\','/')
            bytes = $Item.Length
            lastWriteUtc = $Item.LastWriteTimeUtc.ToString('o')
            sha256 = (Get-FileHash -LiteralPath $Item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        }
    }
}
$Before = @(Get-IrisEvidenceInventory)
if ((Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash -ne $Pinned) {
    throw 'Iris.blend does not match the pinned shipped build.'
}
$PrivateEnvironment = @{
    TEMP = $Cache
    TMP = $Cache
    BLENDER_USER_CONFIG = Join-Path $Cache 'config'
    BLENDER_USER_SCRIPTS = Join-Path $Cache 'scripts'
    BLENDER_USER_DATAFILES = Join-Path $Cache 'data'
    BLENDER_USER_EXTENSIONS = Join-Path $Cache 'extensions'
    PYTHONDONTWRITEBYTECODE = '1'
    OMP_NUM_THREADS = '2'
}
$Previous = @{}
foreach ($Pair in $PrivateEnvironment.GetEnumerator()) {
    $Previous[$Pair.Key] = [Environment]::GetEnvironmentVariable($Pair.Key)
    [Environment]::SetEnvironmentVariable($Pair.Key,$Pair.Value)
}
Push-Location -LiteralPath $PSScriptRoot
try {
    $Opts = @('--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1')
    & $Blender @Opts $Source --python $Script -- --mode run --count $Count
    if ($LASTEXITCODE) { throw "Primary stress run failed with code $LASTEXITCODE" }
    & $Blender @Opts $Fixture --python $Script -- --mode reload --count $Count
    if ($LASTEXITCODE) { throw "Saved-copy verification failed with code $LASTEXITCODE" }
    $Report = Get-Content -LiteralPath (Join-Path $Out 'report.json') -Raw | ConvertFrom-Json
    if ($Report.result -ne 'passed') { throw 'Driver checks failed. See report.json.' }
    if ((Get-FileHash -LiteralPath $Fixture -Algorithm SHA256).Hash -eq $Report.roundTrip.copySha256) {
        Remove-Item -LiteralPath $Fixture
    }
}
finally {
    Pop-Location
    foreach ($Pair in $Previous.GetEnumerator()) {
        [Environment]::SetEnvironmentVariable($Pair.Key,$Pair.Value)
    }
    $After = @(Get-IrisEvidenceInventory)
    $Same = (ConvertTo-Json -InputObject $Before -Depth 8 -Compress) -ceq (ConvertTo-Json -InputObject $After -Depth 8 -Compress)
    $Integrity = [ordered]@{
        unchanged = $Same
        filesChecked = $Before.Count
        checkedFolder = 'artifacts/Blender'
        before = $Before
        after = $After
    }
    $Integrity | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $Out 'immutable-inputs.json') -Encoding utf8
    if (-not $Same) { throw 'Input inventory changed while the stress test ran.' }
    Write-Output "$($Before.Count) prior evidence files verified unchanged."
}
