# Project IRIS

[MIT License](LICENSE) · [Maintainer guides](Docs/Continuity/README.md) · [Recovery tools](Coordination/restore.py)

**Interproject Resource Integration & Synthesis**

IRIS brings together the source recovery tools, maintainer guides and production tools for four independent products and their shared resource store. Start with the product you want to continue. A new maintainer can recover the twelve product repositories at known revisions, inspect the changes that had not reached a branch, and follow the build, test and release instructions for each one.

## Download the offline kit

**[Project IRIS 1.0.0 — Offline Recovery Kit](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-Offline.zip)** · [Release and SHA-256](https://github.com/Sakamoto0110/Project-IRIS/releases/tag/v1.0.0) · [Offline instructions](Docs/Continuity/Offline.md)

The named ZIP includes IRIS, the twelve source checkouts and all 592 Lumen files managed by Git LFS. Verify and extract it, then run `python -B recover.py "$HOME/dev/iris-v1"` from the extracted folder. Choose an unused destination. You need Python 3.12+, Git and Git LFS. Source recovery works without a network connection. Building the products still requires their respective SDKs and toolchains.

**For shared assets and agent discovery**, add the [optional VDR ZIP](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-VDR.zip) and its [own checksum](https://github.com/Sakamoto0110/Project-IRIS/releases/download/v1.0.0/Project-IRIS-1.0.0-VDR.sha256). Follow the [offline setup](Coordination/AgentFiles/README.md). The installer places `AGENTS.md`, `CLAUDE.md`, `codex-vdr.cmd` and a five-file VDR catalog in the recovered projects' common parent. The catalog supports offline search, inspection and copying.

## Continue a project

| Product | What the guide covers |
| --- | --- |
| [Lumen](Docs/Continuity/Lumen.md) | Recover the game, build a public player, walk a watch, trace the simulation and export a standalone copy. |
| [PixieEngineWorkspace](Docs/Continuity/Pixie.md) | Build PixieEngine, PixieLib, PixieInspector and PixieEditor. Follow SDK and library changes to their consumers. |
| [CatgirlsWorkspace](Docs/Continuity/Catgirls.md) | Build CatgirlsEngine, CatgirlsCLI, CatgirlsCalibrator and CatgirlsStudio. Trace a design or graph decision and verify the distributed programs. |
| [NekoLib](Docs/Continuity/NekoLib.md) | Maintain the stable 3.1.0 library family, qualify an application and prepare a coordinated 24-package candidate. |
| [vD-Resources (VDR)](Docs/Continuity/VDR.md) | Recover the shared store, inspect asset provenance and verify the fonts, icons, logos and notices each consumer carries. |

**Using VDR with the first release?** The [public store](https://github.com/Sakamoto0110/vD-Resources) joined the coordination map after the original ZIP. From this version of IRIS, run `.\iris.cmd assets --root "$HOME/dev/iris-v1"` to check the 21 files already present in a restored kit. The check works offline without VDR installed. To retrieve the full store along with a fresh GitHub recovery, use [`--with-vdr`](Docs/Continuity/VDR.md#recover-the-store).

**Starting without the original machine?** Use the [continuity index](Docs/Continuity/README.md) for the exact revisions and recovery steps. From this checkout, `python -B Coordination/restore.py` lists the sources offline. [Recover the clean sources](Docs/Continuity/README.md#restore-an-exact-source-set) first. A separate [Pixie recovery](Docs/Continuity/README.md#recover-the-local-pixie-work) preserves 51 Engine and 27 Editor file changes. Each project retains its own Git history and release process.

The rest of this guide explains the connections. Catgirls supplies design choices and reference artwork. IRIS turns reviewed inputs into studies and deliverables. Lumen selects assets and game behavior. Pixie supplies engine technology. NekoLib can be maintained independently.

## Start here

**New to the integration?** Read [how the projects fit together](Docs/Architecture.md), then follow the [first hour on a clean checkout](Docs/Operations.md#first-hour-with-only-iris). You can explore the map, run the source tests and open an empty character workshop without restoring the owner's private library.

**Trace one character.** Start with [Violeta's design](Docs/Catgirls.md#the-four-iris-handoffs). Follow [the recipe, rig, export and installation](Docs/Production.md#violeta-from-recipe-to-game). Finish at [the game code that puts her on screen](Docs/Pixie-Lumen.md#trace-violeta-from-files-to-the-screen). At each step, identify the exact file the next program reads. This explains how a new illustration, a verified model and an older character in a running game can all coexist.

| Question | Guide |
| --- | --- |
| Which checkout owns a change? What do IRIS, Iris, VAW and the workspace names mean? | [Architecture and ownership](Docs/Architecture.md) |
| Who supplies this input? Where can I verify the connection? | [Connection register](Docs/Contracts.md) with the recorded relationships and additional handoffs found in source |
| How do the two catalogs, graph DLL, CLI, Studio and Calibrator interact? | [Catgirls](Docs/Catgirls.md) with identity checks and a replay |
| Which archive should I deliver? Where do the NPC studies, fitting and materials go? | [IRIS production](Docs/Production.md) with an isolated installation exercise |
| Why does the Editor, Calibrator or game use a different SDK? What proves the player works? | [Pixie and Lumen](Docs/Pixie-Lumen.md) with selection rules and runtime checks |
| What can I restore, how do I diagnose a failure and what should I leave for the next person? | [Operations and handoff](Docs/Operations.md) |
| What can I run? What do the exit codes and plan states mean? | [Command reference and plan index](Coordination/README.md) |

## Explore without changing a project

Open PowerShell 7 in the IRIS checkout with Git and Python 3.12 or newer on PATH. Use a [sibling layout](Docs/Architecture.md#find-a-checkout) for integration with installed projects. The public examples use `$HOME\dev\Project-IRIS`. An existing `$HOME\dev\.Iris` installation can use its own directory. For portable commands the equivalent entry point is `python -B Coordination/iris.py`.

```powershell
.\iris.cmd tools
.\iris.cmd project workshop
.\iris.cmd project vdr
.\iris.cmd plan actor-delivery
```

These commands list the six tool groups, identify the workshop's dependencies and inspect prerequisites for the example delivery. A fresh machine can report `BLOCKED` because the example uses local studies and an existing game installation. Reading a plan never dispatches a job. See [what each status means](Coordination/README.md#commands-and-effects).

The owner sets priorities and approves spending. Codex can coordinate work in an active conversation. VAW governs its own installations. Keep IRIS outside VAW workspaces, registries and automatic deployment. The [resource defaults](Coordination/resources.json) start paused with no recorded credit. Keep `Coordination/provider.local.json` and the output of `.\iris.cmd status` private.

## Tool sources

| Group | What it does |
| --- | --- |
| [Character workshop](Tools/Procedural-01/README.md) | Creates and poses actors, optimizes geometry and packages Pixie exports. |
| [NPC lab](Tools/NPC-2.8-20261229/README.md) | Provides the 2D editors, expression and contact tests, Blender rigs, hair studies and A09 validation. |
| [Isolation](Tools/Isolation/README.md) | Verifies and organizes the two pilot cohorts, builds galleries and audits replacements. |
| [Body calibration](Tools/Iris-Base/README.md) | Measures the selected originals and checks the fitted models. |
| [Materials](Tools/Materials-01/README.md) | Bakes procedural PBR maps and builds a local viewer. |
| [Lumen integration](Tools/Lumen/README.md) | Preserves the actor builder, acceptance drivers and crowd replay at a recorded Lumen revision. |

To open the workshop, use `.\iris.cmd workshop`. It serves a loopback URL until Ctrl+C. It can open an existing `Pictures\Catgirls\Iris\Procedural-01\artifacts` library. To keep the session separate, start with [a fresh library](Docs/Operations.md#first-hour-with-only-iris). The fitted Violeta uniform requires the local Sunburst PNG. Set `IRIS_SUNBURST` to its full path if stored elsewhere.

Edit tool sources here. Several studies write beside their inputs. For those, stage the tools into a fresh working directory before supplying local inputs.

```powershell
.\iris.cmd stage .local\study --dry-run
.\iris.cmd stage .local\study
```

[Staging](Coordination/README.md#staging-and-workshop) copies the working versions of Git-tracked files under `Tools`, preserving their relative paths. It checks for conflicts and never replaces an existing file. Keep original studies, identity references, models, run manifests, provider records, credentials and builds outside Git. The studies in `Pictures\Catgirls\Iris` remain independent.

## Verification

The [repository checks](.github/workflows/verify.yml) run on pushes and pull requests. They need no provider key, external project installation or private library. [Recovery evidence](Docs/Continuity/README.md#verification-record) records the separate checks made with real projects.

```powershell
python -B -m unittest discover -s tests -v
python -B Tools/Procedural-01/tests/workshop.py
```

Run both from a clean clone. The tests cover the repository, the documentation map and the workshop. For the installed environment, run `.\iris.cmd check`. It needs the owner's workspaces, SDK pins, study files and Lumen delivery. [Read the scope of this check](Coordination/README.md#what-the-full-check-proves) before claiming a runtime or visual result.

## Character references and design history

[Character presentation](CharacterPresentation.md) defines standalone 2D, animated 3D and hybrid dialogue. An illustrated close-up is a design option for selected shots. The [connection register](Docs/Contracts.md#iris-production) identifies which transfers have a working consumer.

Use [Violeta](Violeta.md) for workshop controls, [Geometry](Geometry.md) for mesh profiles and [Pixie export](PixieExport.md) for the gameplay format. The [original PixieEngine roadmap](ForPixie.md) preserves requirement IDs and acceptance targets. Check the receiving project for current implementation and release evidence.

## License

Project IRIS is distributed under the [MIT License](LICENSE). This covers the original code, tools, documentation and other original files in this repository. A staged tool directory includes [the same notice](Tools/LICENSE).

Preserve the notices for [meshoptimizer](Tools/Procedural-01/optimization/vendor/meshoptimizer/LICENSE.md), [the Lumen tools](Tools/Lumen/LICENSE), [PixieEngine](Continuity/Changes/PixieEngine.LICENSE.txt) and [PixieEditor](Continuity/Changes/PixieEditor.LICENSE.txt). The Engine patch carries the SMAA notice in `external/smaa/LICENSE.txt`. The source recovery tool retrieves independent repositories. Consult each checkout's notices for its own materials, including Lumen's separate terms for game assets.
