param(
    [Parameter(Mandatory)][string] $Stage,
    [Parameter(Mandatory)][string] $Root,
    [string] $Chrome = (Join-Path $env:ProgramFiles 'Google/Chrome/Application/chrome.exe')
)
& "$PSScriptRoot/../test.ps1" -Stage $Stage -Root $Root -Phase retry -Chrome $Chrome
