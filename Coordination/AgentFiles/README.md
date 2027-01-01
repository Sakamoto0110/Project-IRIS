# Project IRIS 1.0.0 — optional VDR companion

This add-on brings shared asset discovery to the [first offline recovery kit](https://github.com/Sakamoto0110/Project-IRIS/releases/tag/v1.0.0).
The original ZIP and Git tag remain unchanged. You can use this folder without
a network connection. The commands use PowerShell 7 and Python 3.12+.

## Verify and extract

Download `Project-IRIS-1.0.0-VDR.zip` and `Project-IRIS-1.0.0-VDR.sha256` from
the same release. Run this in the directory containing both files.

```powershell
$zip = 'Project-IRIS-1.0.0-VDR.zip'
$expected = ((Get-Content -LiteralPath 'Project-IRIS-1.0.0-VDR.sha256' -Raw).Trim() -split '  ', 2)
if ($expected.Count -ne 2 -or $expected[1] -ne $zip -or
    (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected[0]) {
    throw 'VDR download checksum mismatch'
}
$addon = Join-Path $PWD 'iris-vdr'
if (Test-Path -LiteralPath $addon) { throw 'Choose an unused extraction folder' }
[IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path -LiteralPath $zip).Path, $addon)
Set-Location -LiteralPath $addon
```

## Install in the common parent

Recover the main kit first. Set `$tree` to the directory containing
`Project-IRIS`, `CatgirlsWorkspace`, `PixieEngineWorkspace`, `Lumen` and `NekoLib`.
Keep this extracted add-on in a separate directory. Inspect the instructions
before installing them.

```powershell
$tree = "$HOME/dev/iris-v1"
python -B vdr_agents.py --print
python -B vdr_agents.py --install "$tree"
if ($LASTEXITCODE) { throw 'Review existing files and preserve the original installation' }
python -B vdr_agents.py --check "$tree"
if ($LASTEXITCODE) { throw 'Review the installed VDR layout' }
python -B check_copies.py "$tree"
if ($LASTEXITCODE) { throw 'Review the first difference in the restored products' }
```

The installer adds `AGENTS.md`, `CLAUDE.md`, `codex-vdr.cmd` and `.resources`
to the common parent. Repeating the command preserves matching files.
A conflict stops installation. Keep existing instructions and use `--print`
to review a manual merge. An existing full VDR checkout uses the
[full-store procedure](https://github.com/Sakamoto0110/Project-IRIS/blob/main/Docs/Continuity/VDR.md).
No global configuration or member repository is updated.

## Try the offline store

```powershell
$vdr = Join-Path $tree '.resources/vdr.cmd'
& $vdr search neko
& $vdr get neko-purple-light --abs
& $vdr info inter-regular.ttf
$stage = Join-Path $tree 'vdr-example'
if (Test-Path -LiteralPath $stage) { throw 'Choose an unused staging directory' }
New-Item -ItemType Directory -Path $stage | Out-Null
& $vdr cp inter-regular.ttf "$stage"
Get-ChildItem -LiteralPath $stage -Name
```

Expect `inter-regular.ttf` and `inter-license.txt`. The other curated files are
two ICOs and a PNG. This is the reviewed five-file selection used by the
public projects. The add-on excludes vendor packs, caches, materials and
unrelated assets. The VDR lookup and copy commands work without Pillow.
The software carries the IRIS MIT license. Keep the font notice with the font.

## Open an agent

From a project such as `$tree/Lumen`, run `& "$tree/codex-vdr.cmd"` in
PowerShell with Codex CLI installed. This starts Codex in the current
project, using the common parent as its instruction root for that session.
The member's own guidance still applies. To inspect the result without a model
request, use `& "$tree/codex-vdr.cmd" debug prompt-input` locally and look for
`vD-Resources`. Keep raw prompt output private. In Claude Code, open the tree,
review the relative `@.resources/AGENTS.md` import and use `/memory` to
confirm which files the session loaded. Restart existing sessions after setup.
