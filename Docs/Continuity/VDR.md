# vD-Resources and the projects that use it

[IRIS home](../../README.md) · [Source recovery](README.md) · [Connections](../Contracts.md#shared-assets) · [Public VDR repository](https://github.com/Sakamoto0110/vD-Resources)

**A game or an application reads its own copy.** vD-Resources (VDR) is the public catalog where maintainers select a shared asset and review its provenance. IRIS records which files match the catalog. The receiving project decides when to adopt a new copy, how to package it and what to test. An artist can change the catalog while an existing Lumen export continues to display the previous font.

| I need to | Start here |
| --- | --- |
| Add agent instructions and local asset lookup to the first kit | Install the [optional offline companion](../../Coordination/AgentFiles/README.md), then check [agent discovery](#agent-discovery). |
| Verify the files in the first offline kit | [Verify the receivers](#verify-the-receivers). Only a current IRIS checkout and the recovered projects are needed. |
| Reproduce the reviewed catalog | [Recover the store](#recover-the-store). The store can live separately from the projects. |
| Change a font, icon or logo | [Review one adoption](#review-one-adoption). Compare the source, the local copy and the built product. |
| Update an IRIS record after a deliberate adoption | [Maintain the map](#maintain-the-map). Preserve the proof and the terms of the copy. |

## Verify the receivers

Use PowerShell 7 with Python 3.12+. Run the commands from an IRIS checkout that contains [assets.json](../../Coordination/assets.json). **The IRIS copy inside [v1.0.0](Offline.md) predates this command.** Leave that copy intact. If you only have the kit, obtain [current IRIS](https://github.com/Sakamoto0110/Project-IRIS) in a separate folder while connected, then take both to the offline machine. The check uses the Python standard library and reads only local files.

```powershell
$tree = "$HOME/dev/iris-v1"
.\iris.cmd assets --root "$tree"
if ($LASTEXITCODE) { throw 'Review the first reported difference' }
.\iris.cmd assets lumen --root "$tree"
```

Pass the **parent** of `Lumen`, `PixieEngineWorkspace` and the other repositories. Omit `--root` when they already sit next to IRIS. For a partial restore, supply one project ID in the same position as `lumen`. The command reads the [exact receiver paths](../../Coordination/relations.json) and compares them with SHA-256 values from the reviewed source. It never invokes VDR, copies files or contacts GitHub.

| Receiver ID | What to expect | Where to confirm use |
| --- | --- | --- |
| `catgirls-studio` | 1 ICO under `src/CatgirlsStudio.App/Resources` | [Application resources](https://github.com/Sakamoto0110/CatgirlsStudio/blob/c1b5c87fc0838e56957a6dee2f65dfd908a1f5f3/src/CatgirlsStudio.App/CatgirlsStudio.App.csproj). Inspect Explorer and WPF windows after a rebuild. |
| `pixieengine` | 7 Inter fonts, their 7 notices and the sprites PNG | [Dependencies](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/DEPENDENCIES.md) and [sprites](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/samples/sprites/README.md). Check the selected sample's packaged files and rendered text or sprites. |
| `pixieeditor` | 1 ICO under `src/assets` | [Editor project](https://github.com/Sakamoto0110/PixieEditor/blob/827b924e2e713cb830aed9a4f64549fe356eaa1d/src/PixieEditor.csproj). Check both the executable icon and the embedded window resource. |
| `lumen` | `fonts/inter-regular.ttf` and `fonts/inter-license.txt` | [Game asset list](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/CMakeLists.txt). Inspect the export inventory and a text screen. |
| `nekolib` | `docs/assets/neko-purple-light.png` and `src/Tools/BundlerTool/NekoLibPurpleIco.ico` | [Reference generator](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/reference/build.py) and [BundlerTool](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/src/Tools/BundlerTool/BundlerTool.csproj). The latter has a legacy filename and matches `neko-purple`. |
| `vaw` | 1 ICO under `apps/Vaw.Setup/assets` | Optional local Setup project. Use `.\iris.cmd assets vaw` on that installation. It is excluded from the public run. |

The seven Pixie sample directories are `coupling-lab`, `light-machine`, `lumen-facility`, `particles`, `scene-lab`, `sparks` and `warehouse-lab`. Each has its own `fonts` directory. A single missing notice fails the check even if all seven fonts match.

A complete public run covers **21 files in five receivers**. The reference kit produced 21 byte-identical matches. Git on Windows may convert LF to CRLF in notices. The checker reports each such file separately and accepts it only if changing CRLF back to LF in memory reproduces the pinned digest. It never normalizes binary assets. A match proves the content of the file at that path. It cannot date the original import or confirm what a running process loaded.

## Recover the store

The reviewed source is [vD-Resources at 8bd25a4](https://github.com/Sakamoto0110/vD-Resources/tree/8bd25a47fb47513630b7b62a81e6af0bd40ca9de). The repository name on GitHub and the checkout name `.resources` differ. Choose an unused parent outside existing repositories. These commands fetch a shallow detached checkout. Existing destinations are preserved.

```powershell
$parent = "$HOME/dev/iris-store"
python -B Coordination/restore.py --only VDR --restore "$parent"
if ($LASTEXITCODE) { throw 'Inspect the incomplete restoration' }
python -B Coordination/restore.py --only VDR --check "$parent"
if ($LASTEXITCODE) { throw 'Review the selected commit and working tree' }
.\iris.cmd assets vdr --root "$parent"
if ($LASTEXITCODE) { throw 'Review the VDR catalog and source files' }
```

The Git check verifies the selected revision, checkout state and parent discovery files. The asset check reads `.resources/manifest.json` and verifies five selected aliases, file locations, hashes, license metadata and actual bytes. These two checks answer different questions. An updated store can still contain all five reviewed files. A clean checkout can contain a new catalog with different aliases.

For a **new combined recovery**, use a different unused parent. The default [twelve repositories](README.md#what-is-frozen-here) stay unchanged. Adding `--with-vdr` brings the count to 13. Provision [Lumen LFS separately](README.md#restore-an-exact-source-set) if starting from GitHub.

```powershell
$parent = "$HOME/dev/iris-with-store"
python -B Coordination/restore.py --with-vdr --restore "$parent"
if ($LASTEXITCODE) { throw 'Inspect the incomplete restoration' }
python -B Coordination/restore.py --with-vdr --check "$parent"
if ($LASTEXITCODE) { throw 'Review the checkout states' }
.\iris.cmd assets vdr --root "$parent"
if ($LASTEXITCODE) { throw 'Review the catalog' }
.\iris.cmd assets --root "$parent"
```

For ongoing store maintenance, a regular Git clone is more useful than a shallow snapshot. To use `project vdr` and `plan asset-review` against a live installation, put the clone at `.resources` beside the IRIS repository. The commands below start in IRIS. If a store already exists there, inspect its origin and HEAD before deciding what to use. Never replace someone else's checkout.

```powershell
$parent = Split-Path -Parent $PWD.Path
$store = Join-Path $parent '.resources'
if (Test-Path -LiteralPath $store) { throw 'Inspect the existing store first' }
git clone https://github.com/Sakamoto0110/vD-Resources.git "$store"
if ($LASTEXITCODE) { throw 'Inspect the incomplete clone' }
git -C "$store" rev-parse HEAD
python -B Coordination/vdr_agents.py --install "$parent"
if ($LASTEXITCODE) { throw 'Review existing parent instructions' }
.\iris.cmd project vdr
.\iris.cmd plan asset-review
```

A plan returns `REVIEW` (exit 3) when the tools are present and a person still has to review terms. `BLOCKED` (exit 2) identifies missing or disabled inputs. The [planner](../../Coordination/README.md#choose-a-plan) resolves installations relative to IRIS. Only the `assets` command accepts an alternate root for this workflow.

## Agent discovery

`AGENTS.md` and `CLAUDE.md` belong in the common parent. A session inside a sibling repository has no reason to descend into `.resources` to find its instructions. The parent files direct it there. For an online recovery, `--with-vdr` and `--only VDR` install these files automatically. The [offline companion](../../Coordination/AgentFiles/README.md) supplies them and a limited VDR catalog. The original source kit still works on its own.

```text
iris-v1/
├── AGENTS.md
├── CLAUDE.md
├── codex-vdr.cmd
├── .resources/
│   ├── AGENTS.md
│   ├── manifest.json
│   ├── tools/vdr.py
│   └── vdr.cmd
├── Project-IRIS/
├── CatgirlsWorkspace/
├── PixieEngineWorkspace/
├── Lumen/
└── NekoLib/
```

The [portable text](../../Coordination/AgentFiles/shared.md.in) adapts VDR's [two parent templates](https://github.com/Sakamoto0110/vD-Resources/tree/8bd25a47fb47513630b7b62a81e6af0bd40ca9de/templates). The original pointers assume `%USERPROFILE%\dev` and predate the public repository. The installer recognizes those exact copies at that original location and preserves them. New pointers locate the store relative to the common parent. They work even when `vdr` is missing from PATH or points to another checkout.

For an existing full store, run these commands from current IRIS. Set `$parent` to the directory that contains `.resources`. Preview both pointers and the launcher before installing.

```powershell
python -B Coordination/vdr_agents.py --print
python -B Coordination/vdr_agents.py --install "$parent"
if ($LASTEXITCODE) { throw 'Inspect the conflict before continuing' }
python -B Coordination/vdr_agents.py --check "$parent"
```

The installer checks all targets before creating any missing file. It refuses a Git root as the destination. If a parent has custom instructions, keep them. Review the matching section from `--print`, merge it into each relevant guide, then repeat the install. The launcher must match exactly. An existing VDR checkout and the offline subset must stay separate. No PATH entry, user configuration, workspace pin or member guide is rewritten.

### Codex CLI inside a member

[Codex instruction lookup](https://learn.chatgpt.com/docs/agent-configuration/agents-md) normally starts at the project root. In a nested Git repository this can skip the parent. Open PowerShell **inside the member** and run `& "$parent/codex-vdr.cmd"`. The [launcher](../../Coordination/AgentFiles/codex-vdr.cmd.in) sets [`project_root_markers`](https://learn.chatgpt.com/docs/config-file/config-reference) for that process. It uses its own filename as the marker because a member can have another directory called `.resources`. The child project's instructions stay in scope. Keep the launcher in the common parent.

To check the CLI's actual input on a version with `debug prompt-input`, run this from the parent of a recovered Lumen tree. The diagnostic requires no model request. Keep full prompt data local.

```powershell
$parent = $PWD.Path
Push-Location (Join-Path $parent 'Lumen')
try {
    $inputText = & "$parent/codex-vdr.cmd" debug prompt-input 'Check VDR discovery' | Out-String
    if ($LASTEXITCODE -or $inputText -notmatch 'vD-Resources' -or
        $inputText -notmatch 'Lumen project instructions') { throw 'Review Codex instruction discovery' }
} finally {
    Remove-Variable inputText -ErrorAction SilentlyContinue
    Pop-Location
}
```

This tests the CLI invocation. In another client, check the instructions shown for that session. Opening one member as a separate project may give the client a narrower root.

### Claude Code

The parent `CLAUDE.md` ends with `@.resources/AGENTS.md`. The [Claude Code import rules](https://code.claude.com/docs/en/memory) resolve this path relative to the importing file. Keep it on a separate line outside code fences. Review any import prompt and check `/memory` in a fresh session. Confirm both the common guidance and the member's own instructions. A local file check only proves that the import resolves on disk.

## Review one adoption

Read the store's [AGENTS.md](https://github.com/Sakamoto0110/vD-Resources/blob/8bd25a47fb47513630b7b62a81e6af0bd40ca9de/AGENTS.md) and [catalog](https://github.com/Sakamoto0110/vD-Resources/blob/8bd25a47fb47513630b7b62a81e6af0bd40ca9de/MANIFEST.md). The full VDR CLI imports Pillow. Check `python -c "from PIL import Image"` with the Python on PATH. Install Pillow in the intended Python environment if missing. The Git checks, IRIS file checks and offline companion's lookup and copy operations work without it.

Use `$parent` from one of the store procedures. `vdr.cmd` resolves its own scripts, so it need not be on PATH. A tag can select many files. An alias identifies one file. For example, `neko-purple-light` selects an ICO while `neko-purple-light.png` selects the PNG.

```powershell
$vdr = Join-Path $parent '.resources/vdr.cmd'
& $vdr search inter
& $vdr get inter-regular.ttf
& $vdr info inter-regular.ttf
& $vdr get neko-purple-light
& $vdr get neko-purple-light.png
```

For the Inter example, read the SIL Open Font License 1.1 entry. Review the target product and how it carries the accompanying notice. The following exercise stages two files in an empty folder and compares them with a restored game. Set `$tree` to the parent of `Lumen`.

```powershell
$stage = Join-Path $parent 'sample-font'
if (Test-Path -LiteralPath $stage) { throw 'Select a new staging folder' }
New-Item -ItemType Directory -Path $stage | Out-Null
& $vdr cp inter-regular.ttf "$stage"
if ($LASTEXITCODE) { throw 'Inspect the staged selection' }
foreach ($name in 'inter-regular.ttf', 'inter-license.txt') {
    $source = (Get-FileHash -LiteralPath "$stage/$name" -Algorithm SHA256).Hash
    $receiver = (Get-FileHash -LiteralPath "$tree/Lumen/fonts/$name" -Algorithm SHA256).Hash
    [pscustomobject]@{ File = $name; Identical = ($source -eq $receiver) }
}
```

`vdr cp` carries the font's notice. Keep the curated names on new imports. Compare the candidates before changing a consumer. If a deliberate update goes ahead, record the consumer revision, verify its inclusion rules and inspect a real build or package. Preserve the original terms. The MIT license of IRIS covers IRIS code. Catalog entries, vendor packs and other third-party files can carry separate terms.

## Rebuild the offline companion

From current IRIS, use `python -B Coordination/package_vdr.py "$parent/.resources" "$parent/vdr-build"` with a full VDR Git checkout containing the selected commit. The packaging machine needs Git, Python and Pillow. Choose an unused output folder. The [builder](../../Coordination/package_vdr.py) reads named Git blobs at the reviewed revision. It checks all five assets and their originals, validates the generated catalog with upstream tools and exports the installation and verification scripts. It adapts the VDR CLI to allow local lookup and copying, and defers image measurement dependencies. The tag vocabulary supports the validator. No pack contents, materials, remote sources, Git history, local cache, credentials or owner workspaces are bundled.

Check the ZIP and matching SHA-256 file on a second machine or a clean recovery. Run the [offline walkthrough](../../Coordination/AgentFiles/README.md), confirm that all 21 consumer copies verify and compare both files from the font exercise. Keep the original source kit and its checksum intact. Changes to the selection need separate review of provenance, notices and distribution terms.

## Maintain the map

1. Identify the selected commit with `git -C "$parent/.resources" rev-parse HEAD`. Review the source entry and each intended receiver. Preserve records of unchanged products when one consumer adopts a new version.
2. Edit [assets.json](../../Coordination/assets.json) for reviewed aliases and source digests. A `notice` refers to another pinned alias. The checker expects the notice alongside each consumer copy. The current format records one digest per alias. If versions must coexist, preserve the old evidence and extend the model and tests before changing a shared pin.
3. Edit [relations.json](../../Coordination/relations.json) with the actual receiver-relative paths and a proof file. Mirror it in the [connection register](../Contracts.md#shared-assets). Check the corresponding project and plan. Keep optional local consumers out of the default recovery.
4. Run `python -B -m unittest discover -s tests -v`, both sides of the asset check, and the affected consumer's tests. Record source equality, successful builds and runtime acceptance separately.

| Symptom | Next check |
| --- | --- |
| `assets` is an unknown command | Use current IRIS in a second directory. Point `--root` at the restored tree. |
| Alias or terms changed | Inspect the selected revision, `vdr info` and the entry in `manifest.json`. Review the change before updating a pin. |
| The source matches but a receiver differs | Inspect the consumer's Git diff and declared path. Preserve a deliberate variant. Review the companion notice and line endings. |
| The checked-in file matches but the displayed icon differs | Check the executable, embedded resource, installed location, window code and shell cache separately. |
| A pack or source is unavailable offline | A manifest can name a separate download or local cache. Check its origin, expected hash and terms. The VDR checkout includes the files tracked by Git. It excludes `.cache`, alternate material variants and locally held source archives. |
