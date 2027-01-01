# Take over the projects

[Project IRIS](../../README.md) · [Architecture](../Architecture.md) · [Connection register](../Contracts.md) · [Operator guide](../Operations.md)

If the original maintainer is unavailable, begin with the product you need to change. Each guide explains the architecture, a clean start, where to edit, how to test a first change, known limitations and where to record the next decision. All four products have independent entry points.

**For a single download**, use the [offline release](https://github.com/Sakamoto0110/Project-IRIS/releases/tag/v1.0.0) and [recovery instructions](Offline.md). This path uses the packaged Lumen cache. The GitHub restoration procedure below is an alternative for retrieving selected sources directly from the upstream repositories.

| Product | First task for a new maintainer | What to deliver back |
| --- | --- | --- |
| [Lumen](Lumen.md) | Restore the game assets. Follow a single watch from input through simulation and presentation. | An asset check, the player and SDK identity, a tested route and any remaining export or playtest gaps. |
| [PixieEngineWorkspace](Pixie.md) | Recover Engine, Lib, Inspector and Editor. Identify the selected SDKs and decide whether you need the two source changes below. | The producer revision, tests, new package identity if applicable and evidence from a specific consumer. |
| [CatgirlsWorkspace](Catgirls.md) | Recover Engine, CLI, Calibrator and Studio. Reproduce the same graph decision in the CLI and viewer. | Matching DLL identities, catalog and fixture digests, the decision result, and Studio behavior for the selected profile. |
| [NekoLib](NekoLib.md) | Reproduce the stable library release or one failing application. | The affected package, framework and host, a focused test, a checked public API diff and a package-only consumer result. |

## What is frozen here

The [source manifest](../../Coordination/sources.json) records a reproducible public selection from 1 January 2027. These abbreviated IDs are for recognition. The restoration tool uses the full commit IDs. The rows describe **12 separate Git repositories**. IRIS is the thirteenth checkout. The operator map counts internal tool groups and external participants separately.

| Parent | Selected repositories | Keep separate |
| --- | --- | --- |
| CatgirlsWorkspace `5d2eb68` | CatgirlsEngine `4082b59`, CatgirlsCLI `cdb645e`, CatgirlsCalibrator `3be368f`, CatgirlsStudio `c1b5c87` | Public build recipe with Pixie `1db5853b`. The earlier [installed integration](../Catgirls.md) uses another root and selector. |
| PixieEngineWorkspace `ad37dc0` | PixieEngine `131d4ed`, PixieLib `738be5f`, PixieInspector `73a8224`, PixieEditor `827b924` | The released Editor build package, Engine source, development changes and the game's runtime each have their own identity. |
| Lumen `65123c7` | Independent game, with Git LFS assets | Public authoring build, public standalone export and private development are separate configurations. |
| NekoLib `7ce7f6d` | Independent library family at `v3.1.0` | Released packages, a newly built candidate and the version an application resolved are separate evidence. |

**Optional shared store.** [vD-Resources](VDR.md) joined the public coordination map after the first release. The [asset selection](../../Coordination/assets.json) records the reviewed commit `8bd25a4`, five catalog entries and their digests. Run `.\iris.cmd assets --root "$HOME/dev/iris-v1"` from current IRIS to verify the copies already in a recovered v1.0.0 tree.

For agent discovery without a network connection, use the [VDR companion](../../Coordination/AgentFiles/README.md) on the recovered parent. Both the optional GitHub recovery and the offline companion install [the common instructions](VDR.md#agent-discovery) above the individual Git roots.

Prefer a full clone using the individual guide if you need branch history, tags or long-term development. Use the following procedure to reproduce this exact selection without relying on branch names. An earlier diagnostic in the IRIS operator guides is evidence about its named machine and revision. For a fresh public build, the four guides above take precedence.

## Restore an exact source set

Open PowerShell 7 in the IRIS checkout with Git and Python 3.12+ on PATH. Install Git LFS before working on the game. The [restoration tool](../../Coordination/restore.py) has no external Python dependencies. Listing is offline. Restoring downloads the selected commits from GitHub. Choose a short, new directory outside any existing checkout. Do not create the destination in advance.

```powershell
python -B Coordination/restore.py
$root = Join-Path $HOME 'dev/iris-recovery'
python -B Coordination/restore.py --restore "$root"
if ($LASTEXITCODE) { throw 'Inspect the failed checkout before retrying' }
python -B Coordination/restore.py --check "$root"
if ($LASTEXITCODE) { throw 'Source selection or checkout state changed' }
```

Expect `12 sources verified`. Each workspace comes first, followed by its children in their expected directories. Every directory has its own `.git`. The script fetches one commit per repository, checks out a detached HEAD, compares each workspace's membership and commits to `composition.json`, then checks the index, working tree and nonignored untracked files. It leaves ignored files alone. A successful check cannot establish the contents of an ignored SDK store. For a single family add `--only Lumen`, `--only NekoLib`, `--only CatgirlsWorkspace` or `--only PixieEngineWorkspace` to **both** commands. Use a new root for each separate restore.

To add the public resource catalog to a new restoration, include `--with-vdr` in both commands. Expect `13 sources verified` for the complete product selection plus `.resources`. Use `--only VDR` for the store alone. The [VDR guide](VDR.md#recover-the-store) covers both cases.

**Large assets are a separate download.** Restoration skips LFS smudging. A checkout can have the right commit while its model files are still text pointers. From the same PowerShell session use the following for the game.

```powershell
git -C "$root/Lumen" lfs install --local
git -C "$root/Lumen" lfs pull origin
if ($LASTEXITCODE) { throw 'Lumen LFS content is incomplete' }
git -C "$root/Lumen" lfs fsck
if ($LASTEXITCODE) { throw 'Inspect missing or corrupt LFS objects' }
```

Follow [Lumen restoration](Lumen.md#restore-the-game) for the asset and playable checks. For either workspace go straight to the dependency and package steps in the relevant guide. Skip cloning a second time or acquiring members over the populated folders. Build from the correct workspace root or member as directed. For a shallow checkout that needs branch history, fetch the intended ref and its history in that repository or use a separate full clone.

The operator's `iris.cmd check` looks for a specific historical installation next to IRIS. It is independent of `restore.py --check`. The public source set includes no personal VAW deployment, provider state, image library or private SDK. The IRIS checkout can sit anywhere for source restoration. Commands that use the installed layout assume [these sibling folders](../Architecture.md#find-a-checkout).

## Recover the local Pixie work

The selected commits alone miss two bodies of work from the reference checkout. The following option restores a **second, isolated copy** with both sets of changes staged for inspection. It never edits the first copy. Compare against the clean selection before building. These are development sources. They carry no claim of release, qualification or compatibility with a given SDK.

| Repository | Captured delta | First review |
| --- | --- | --- |
| [PixieEngine](../../Continuity/Changes/PixieEngine.patch) | 51 files, including the move from 0.7 to 0.8, character rigs, variants, camera, turning, rendering, planar reflection, SMAA, packaging and tests | Read `docs/animated-characters.md`, `version.json`, `DEPENDENCIES.md`, renderer changes and the new runtime tests together. Keep the embedded SMAA license. |
| [PixieEditor](../../Continuity/Changes/PixieEditor.patch) | 27 files, including viewport and project workspace behavior, session handling and regression tests | Compare `src/Ui/ProjectWorkspace.cs`, `SceneViewport.cs`, `ViewportPanel.Scene.cs` and the changes under `tests/code-components/`. Establish which SDK the Editor actually loaded. |

```powershell
$trial = Join-Path $HOME 'dev/iris-pixie-trial'
python -B Coordination/restore.py --only PixieEngineWorkspace --local-pixie --restore "$trial"
if ($LASTEXITCODE) { throw 'Do not use a partial restoration' }
python -B Coordination/restore.py --only PixieEngineWorkspace --local-pixie --check "$trial"
if ($LASTEXITCODE) { throw 'Source trees differ from the reviewed changes' }
foreach ($name in 'PixieEngine','PixieEditor') {
    $repo = Join-Path "$trial/PixieEngineWorkspace" $name
    git -C $repo status --short --branch
    git -C $repo diff --cached --stat
}
```

Expect `5 sources verified` and staged differences in exactly those two members. Ordinary `git diff` can be empty when all changes are staged. The tool checks each patch's SHA-256, its base commit and the resulting Git tree. Keep the patch bytes intact. The Engine patch contains third-party source with legacy text encoding. License notices are preserved for [Engine](../../Continuity/Changes/PixieEngine.LICENSE.txt) and [Editor](../../Continuity/Changes/PixieEditor.LICENSE.txt). Before continuing on a restored member, create a named branch there, review its staged changes and record a local commit if keeping that work. Never apply these deltas blindly on a newer branch.

The Studio comparison covered 37 local paths. The selected public revision already contains the 36 matching code, catalog and technical documentation files. The remaining difference was an older README. Use the selected revision's fresh-build instructions. The stable NekoLib tag needs no source patch. A technical brief for an older version cannot substitute for the current reference.

## Resume after a failure

| Observation | Decision |
| --- | --- |
| The target directory exists | Leave it in place. Use `--check` with the same selection, or choose a new directory for another restore. |
| A Git fetch failed | Record the repository and full ID. Check connectivity and access to that commit. Recover it from another trusted checkout or archive if necessary. Never silently replace a missing commit with the default branch. |
| The workspace and manifest disagree | Compare both root commits and all four member rows. The restore stops before accepting a different composition. Review any intended upgrade as a new selection. |
| A source check fails after development began | Inspect `git status --short --branch`, `git diff` and `git diff --cached` inside the reported checkout. A legitimate edit also makes a historical comparison fail. Preserve it. |
| LFS, SDK or a native tool is missing | Use the individual guide for that dependency. Record the exact version, source and digest. Do not infer software availability from a passing Git check. |
| A source fix passed but the user sees the old behavior | Trace the actual package, copied file, runtime DLL or process that the receiving application uses. See [connections](../Contracts.md) and [failure diagnosis](../Operations.md#diagnose-a-failure). |

## Verification record

The checks below were run on 1 January 2027. The results apply to the selected revisions. Treat them as a starting point when reviewing a new revision.

| Exercise | Result | Remaining boundary |
| --- | --- | --- |
| Clone Project IRIS without a credential helper | The initial checkout passed 13 repository tests and two workshop tests. Version 1.0.0 adds six offline recovery tests. Staging carries 418 tool files plus the MIT notice. The provider was paused with no local observation. | No service, paid operation or private study was needed. |
| Restore from GitHub | Twelve source checkouts matched the full IDs and both workspace compositions. | SDK provisioning, dependencies and compilation are separate steps. |
| Download v1.0.0 anonymously and recover outside an existing Git checkout | The ZIP matched the release checksum. Both workspace inspections found all four members. Lumen passed `LumenPowerQuality` and `LumenRuntimeAssets`. The recovered IRIS passed 19 repository tests and two workshop tests. | These Lumen checks use `LUMEN_CHECKS_ONLY`. They do not build or run a complete player. |
| Add the [VDR store](VDR.md) after v1.0.0 | The optional GitHub restore verified 13 repositories. The standalone store matched all five pins. All 21 consumer files in the restored ZIP matched byte for byte. `vdr cp` staged the same Inter font and notice as Lumen. | The first release contains the consumer copies. The separate store and the later coordination commands are optional. |
| Verify the [top-level agent instructions](VDR.md#agent-discovery) | Codex CLI 0.169.1 included the VDR pointer in all 12 product checkouts with the launcher. The Lumen check also found the game instructions. The Claude import resolved to `.resources/AGENTS.md`. | The Codex diagnostic inspected prompt input locally. Claude Code session loading still needs confirmation via `/memory`. |
| Recover from an offline archive on the reference machine | A fresh extraction restored all twelve Git checkouts. Lumen's 422 distinct LFS objects populated 592 files with no pointers left. Git LFS integrity checks and the runtime asset check passed. | The [public offline kit](Offline.md) excludes machine-specific test logs, personal state and private build prerequisites. |
| Repeat Pixie recovery in a second directory | The five checkouts verified with both staged patches. The Git trees matched the captured Engine and Editor trees, including previously untracked files. | These development changes need their own builds and consumer acceptance. |
| Compare the earlier Catgirls installation | The staged CLI and Calibrator agreed on eight replay cases and 44 comparisons. Studio 2.75's simulated catalog report succeeded. The older viewer loaded Pixie `1db5853b` while its baseline required `4b08aa27`. | No rebuild was performed. Use the public recipe's own selection for a new checkout. |
| Trace Violeta and inspect the game | A fresh [isolated export](../Production.md#5-rehearse-export-and-installation-in-isolation) matched both installed files. All seven comparisons passed. A changed recipe seed failed exactly one comparison. The existing Release declaration matched 58 assets and 392 development inputs. | A game walkthrough, full Release suite and Shipping acceptance remain separate. |
| Rebuild the NekoLib release | [NekoLib verification](NekoLib.md#reproduction-record) distinguishes the full suite from reruns, API baselines and publication history. | No packages were republished. |

## Leave the next checkpoint

Use the [handoff record](../Operations.md#handoff-record) for each affected receiver. Include the source revision, uncommitted work, the exact failing or passing command, inputs, tools, what changed on screen, rollback and the first unresolved decision. Keep access credentials and user data on the owning machine.

When advancing this source set, review both compositions, choose independent Lumen and NekoLib commits, update the full IDs, reconcile or retire the two patches and repeat both restoration exercises from empty directories. Review each guide against the newly selected code. A new project release does not by itself update this handoff.
