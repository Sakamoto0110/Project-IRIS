# Project IRIS 1.0.0 — Offline Recovery Kit

[Release and checksums](https://github.com/Sakamoto0110/Project-IRIS/releases/tag/v1.0.0) · [Download the offline kit](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-Offline.zip) · [Maintainer guides](https://github.com/Sakamoto0110/Project-IRIS/blob/v1.0.0/Docs/Continuity/README.md)

Restore Project IRIS and twelve independent source checkouts from the 1 January 2027 handoff. The Lumen models and textures travel with the kit. After downloading, you can restore the sources without GitHub access, an account, an API key or the original workstation.

**Scope.** This is a source recovery kit. Building each product still needs its compilers, third-party dependencies and SDKs. If you will be offline, provision those first using the project guides. Personal workspaces, image libraries, private SDKs, machine-specific test runs and credentials are excluded.

## 1. Check the download

Use Windows x64, Python 3.12 or newer, Git for Windows and Git LFS. These examples use PowerShell 7. Allow at least 6 GB of free space for the download, its extraction and one restored copy. Builds and extra copies need additional space. Choose a short destination to leave room for deep project paths.

Download **`Project-IRIS-1.0.0-Offline.zip`** and **`SHA256SUMS.txt`** from the release. GitHub also offers automatic source archives. Those contain only the IRIS checkout. The named offline ZIP contains all the source checkouts and cached LFS objects.

In a folder containing the two downloaded files, run the following before opening the kit.

```powershell
$zip = 'Project-IRIS-1.0.0-Offline.zip'
$expected = ((Get-Content -LiteralPath .\SHA256SUMS.txt -Raw).Trim() -split '  ', 2)
if ($expected.Count -ne 2 -or $expected[1] -ne $zip -or
    (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected[0]) {
    throw 'Download did not match the release checksum'
}
$kit = Join-Path $PWD 'iris-kit'
if (Test-Path -LiteralPath $kit) { throw 'Choose an unused kit directory' }
[IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path -LiteralPath $zip).Path, $kit)
Set-Location -LiteralPath $kit
```

If you have already extracted the ZIP, start in the folder containing this README and `recover.py`. Keep the inner ZIP files closed. The script reads them directly.

## 2. Recover the sources

Run this one command from the extracted kit. Choose a new directory outside your existing repositories. The recovery stops if the destination already exists. No administrator privileges or global Git configuration changes are needed.

```powershell
python -B recover.py "$HOME/dev/iris-v1"
```

To check the files without writing any project, use `python -B recover.py --verify-only`. This checks the internal manifest. It does not replace verifying the original download against the release checksum.

A successful recovery verifies the following.

- The eight payload files listed in `CONTENTS.sha256`, including the source archive and IRIS Git bundle.
- The IRIS commit in `snapshot.json`, all twelve source commits and the two workspaces' member selections.
- All 592 materialized Lumen files against their content hashes, backed by 422 distinct Git LFS objects.
- The individual repositories' Git object databases, indexes and working files.

Expect `Recovered Project IRIS and 12 source checkouts.` Open `Project-IRIS/Docs/Continuity/README.md` under the destination. The local guides work without GitHub. Links to an upstream commit are an additional way to inspect the same revision.

| Directory under the destination | What to open first |
| --- | --- |
| `Project-IRIS` | `README.md` for the tools, then `Docs/Architecture.md` for cross-project ownership |
| `CatgirlsWorkspace` | `Project-IRIS/Docs/Continuity/Catgirls.md` for Engine, CLI, Calibrator and Studio |
| `PixieEngineWorkspace` | `Project-IRIS/Docs/Continuity/Pixie.md` for Engine, Lib, Inspector and Editor |
| `Lumen` | `Project-IRIS/Docs/Continuity/Lumen.md` and `Lumen/docs/HANDOFF.md` for game systems, public builds and export |
| `NekoLib` | `Project-IRIS/Docs/Continuity/NekoLib.md` for version 3.1.0 and the 24-package family |

## 3. Choose a baseline before editing

The default is the clean, pinned source set. The twelve product repositories have shallow histories and detached HEADs. The IRIS bundle restores `main`. Each origin points to its public upstream. To keep your own changes, create a branch in the appropriate member. Use a fork or another writable remote for publication. Check the owning project's worktree and contribution instructions first.

For example, to begin local work on Studio after the default recovery, run the following from the kit folder.

```powershell
$studio = "$HOME/dev/iris-v1/CatgirlsWorkspace/CatgirlsStudio"
git -C $studio status --short --branch
git -C $studio switch -c work/studio-maintenance
```

When you need the later Pixie development work, create a **second** copy from the kit. This leaves your clean reference available for comparison.

```powershell
python -B recover.py "$HOME/dev/iris-v1-pixie" --local-pixie
```

The optional mode checks the original bases and patch digests, applies both patches, and compares the staged Git trees to the recorded trees. Expect 51 changed files in PixieEngine and 27 in PixieEditor. Inspect `git diff --cached --stat` inside each one. These changes are work in progress. Review the staged files before committing. A matching source tree does not qualify an engine build, SDK or editor session.

## 4. Diagnose a failed recovery

| Observation | Action |
| --- | --- |
| No `recover.py` or `CONTENTS.sha256` | Confirm you extracted the named offline kit. Both files should sit beside `Sources-and-Lumen-LFS.zip`. |
| `python`, `git` or `git lfs` cannot run | Check `python --version`, `git --version` and `git lfs version` from the same shell. Install the missing prerequisite and open a fresh terminal. |
| Integrity or file size error | Verify the outer checksum. Extract into a new folder. Keep the original disk copy until the replacement verifies. |
| Destination exists or a path is too long | Preserve existing work. Choose a short new destination you can write to. |
| Missing models or unresolved LFS pointers | The kit contains the object cache. Verify the kit, Git LFS installation and free space. Retry a fresh recovery before considering any network transfer. |
| Source check fails after editing | Inspect `git status --short --branch` and both staged and unstaged diffs in the named repository. A legitimate edit changes the reference state. |
| `iris.cmd check` reports missing installed tools or assets | This optional command examines the original integration environment. For a recovered source tree use the command below. |

From the default restored IRIS checkout, repeat the source inspection and the IRIS tests.

```powershell
Set-Location "$HOME/dev/iris-v1/Project-IRIS"
python -B Coordination/restore.py --check ..
python -B -m unittest discover -s tests -v
python -B Tools/Procedural-01/tests/workshop.py
```

For the Pixie variant, run the source inspection from its own IRIS checkout with `--local-pixie` added. Run it before editing. The project guides describe dependency installation, builds and acceptance separately.

## Optional VDR companion

The same release offers [Project-IRIS-1.0.0-VDR.zip](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-VDR.zip) and [Project-IRIS-1.0.0-VDR.sha256](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-VDR.sha256). [Check and extract the companion](../../Coordination/AgentFiles/README.md) separately. From its folder run `python -B vdr_agents.py --install "$HOME/dev/iris-v1"`, using the same destination as the main recovery. The three new files and `.resources` belong above the individual Git roots. The add-on includes five reviewed assets with their provenance and a local CLI. The main ZIP, checksum and release tag are unchanged.

## Archive contents and terms

`Project-IRIS.bundle` holds the release's IRIS checkout and history. `Sources-and-Lumen-LFS.zip` preserves the twelve public source selections and the Lumen LFS cache. `snapshot.json` identifies the exact commits, optional patches and expected asset counts. Keep these files and the checksum list together.

`CatgirlsStudio-legacy.zip` and `CatgirlsStudio-legacy.patch` preserve the earlier Studio source for comparison. The patch is relative to `9e8c36c6eef6f156d0da2319bf3efe7afc21ec11`. The public pin already contains the same 36 implementation, catalog and technical documentation changes plus a newer README. The recovery deliberately leaves these two historical files outside the active Studio checkout.

Project IRIS is distributed under the MIT license in `LICENSE`. Preserve the notices supplied with the independent repositories and third-party components. See `Lumen/LICENSE` for the game's separate terms for code, assets and creative content.
