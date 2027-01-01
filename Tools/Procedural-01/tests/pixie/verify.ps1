# Build an isolated SDK consumer and check one actor. No engine or game build is needed.
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)][string]$Glb,
    [switch]$Gameplay,
    [switch]$RequireTexture,
    [ValidatePattern('^[A-Za-z0-9_-]+$')][string]$Name = 'actor',
    [string]$JsonInclude = "$HOME\dev\Lumen\third_party\nlohmann-json",
    [string]$SdkRoot,
    [string]$LumenSource = "$HOME\dev\Lumen\src",
    [string]$Toolchain = "$HOME\dev\PixieEngineWorkspace\PixieEngine\.local\msvc-14.52.37029\pixie-msvc.cmake"
)
$ErrorActionPreference = 'Stop'
$inputFile = (Get-Item -LiteralPath $Glb).FullName
if (-not $SdkRoot) {
    $selection = Join-Path (Split-Path -Parent $LumenSource) '.pixie-code\sdk.json'
    $sdkId = (Get-Content -LiteralPath $selection -Raw | ConvertFrom-Json).sdkId
    if ($sdkId -notmatch '^[a-f0-9]{64}$') {throw 'Select a valid SDK in Lumen or pass -SdkRoot.'}
    $candidates = @(Get-ChildItem -Path "$HOME\dev\PixieEngineWorkspace\SDKs\internal\*\$($sdkId.Substring(0,8))-*\sdk.json" -File |
        Where-Object {(Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json).sdkId -eq $sdkId})
    if ($candidates.Count -ne 1) {throw 'Cannot resolve the exact Lumen SDK. Pass -SdkRoot.'}
    $SdkRoot = $candidates[0].DirectoryName
}
$sdk = (Get-Item -LiteralPath $SdkRoot).FullName
$tool = (Get-Item -LiteralPath $Toolchain).FullName
$metadata = Get-Content -LiteralPath (Join-Path $sdk 'sdk.json') -Raw | ConvertFrom-Json
$profile = if ($metadata.distributionClass -eq 'public') { 'shipping' } else { 'local-development' }
if ($metadata.sdkId -notmatch '^[a-f0-9]{64}$') { throw 'Invalid SDK identity' }
$cmake = Join-Path (Split-Path -Parent $tool) 'tools\CMake\bin\cmake.exe'
if (-not (Test-Path -LiteralPath $cmake)) { $cmake = (Get-Command cmake.exe).Source }
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$evidence = Join-Path $root 'evidence\pixie-native'
$build = Join-Path $evidence ('build-' + $metadata.sdkId.Substring(0, 12))
$report = Join-Path $evidence "$Name.json"
$hash = (Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash.ToLowerInvariant()
# Ninja automatically rechecks the package and the source list once configured.
$cache = Join-Path $build 'CMakeCache.txt'
$setup = @("-DPIXIE_SDK_ROOT:PATH=$sdk", "-DPIXIE_SDK_PROFILE=$profile", "-DIRIS_LUMEN_SOURCE:PATH=$LumenSource")
if (-not (Test-Path -LiteralPath (Join-Path $sdk 'third-party\include\nlohmann\json.hpp'))) {
    $setup += "-DIRIS_JSON_INCLUDE:PATH=$JsonInclude"
}
$configuration = @($tool, $sdk, $profile, $JsonInclude, $LumenSource) -join [Environment]::NewLine
$selector = Join-Path $build 'iris-selection.txt'
if (-not (Test-Path -LiteralPath $cache) -or -not (Test-Path -LiteralPath (Join-Path $build 'build.ninja')) -or
    -not (Test-Path -LiteralPath $selector) -or (Get-Content -LiteralPath $selector -Raw) -ne $configuration) {
    & $cmake -G Ninja -S $PSScriptRoot -B $build "-DCMAKE_TOOLCHAIN_FILE:FILEPATH=$tool" '-DCMAKE_BUILD_TYPE=Release' @setup | Out-Host
    if ($LASTEXITCODE) { throw 'Could not configure the Pixie SDK probe.' }
    [IO.File]::WriteAllText($selector, $configuration)
}
& $cmake --build $build --target IrisPixieProbe | Out-Host
if ($LASTEXITCODE) { throw 'Could not build the Pixie SDK probe.' }
$runtime = $metadata.files | Where-Object path -EQ "profiles/$profile/Release/bin/pixie.dll"
$dllHash = (Get-FileHash -LiteralPath (Join-Path $build 'pixie.dll') -Algorithm SHA256).Hash.ToLowerInvariant()
if ($dllHash -ne $runtime.sha256) { throw 'Staged pixie.dll does not match the selected SDK.' }
$options = @()
if ($Gameplay) { $options += '--gameplay' }
if ($RequireTexture) { $options += '--require-texture' }
$result = & (Join-Path $build 'IrisPixieProbe.exe') $inputFile @options
$status = $LASTEXITCODE
if (-not $result) { throw "Native probe produced no JSON (exit $status)." }
$check = ($result -join [Environment]::NewLine) | ConvertFrom-Json
if ($check.sdkId -ne $metadata.sdkId) { throw 'The probe was built with a different SDK.' }
if ((Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash -ne $hash) { throw 'GLB changed during verification.' }
$check | Add-Member -NotePropertyName sha256 -NotePropertyValue $hash
$check | Add-Member -NotePropertyName runtimeSha256 -NotePropertyValue $dllHash
$check | Add-Member -NotePropertyName productVersion -NotePropertyValue $metadata.productVersion
$check | Add-Member -NotePropertyName file -NotePropertyValue ([IO.Path]::GetFileName($inputFile))
$json = $check | ConvertTo-Json -Depth 12
[IO.File]::WriteAllText($report, $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
if ($status -or -not $check.ok) { throw "Pixie check failed ($report). $($check.error)" }
Write-Output $report
