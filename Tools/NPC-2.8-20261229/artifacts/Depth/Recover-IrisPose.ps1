# Rebuild the static GLB saved by the Iris browser studio as an editable pose.
# The original files remain untouched. Results appear in a new exports folder.
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [string]$PoseFile,

    [ValidateRange(0, 6144)]
    [int]$PreviewHeight = 1536,

    [string]$Blender = (Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe')
)
$ErrorActionPreference = 'Stop'
$pose = (Resolve-Path -LiteralPath $PoseFile).Path
if ([System.IO.Path]::GetExtension($pose) -ne '.glb') {
    throw 'Choose the GLB saved with the pose export control in the browser studio.'
}
$executable = (Resolve-Path -LiteralPath $Blender).Path
$lab = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\Lab\Depth')).Path
$helper = (Resolve-Path -LiteralPath (Join-Path $lab 'recover.py')).Path
$temporary = [System.IO.Directory]::CreateDirectory((Join-Path $lab 'tmp')).FullName
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
try {
    $env:TEMP = $temporary
    $env:TMP = $temporary
    & $executable --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python $helper -- --input $pose --save --preview $PreviewHeight
    if ($LASTEXITCODE -ne 0) {
        throw "Blender did not recover the pose. Exit code $LASTEXITCODE."
    }
}
finally {
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
}
