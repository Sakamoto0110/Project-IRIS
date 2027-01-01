# First day, verification and recovery

[IRIS home](../README.md) · [Architecture](Architecture.md) · [Connection register](Contracts.md) · [Command reference](../Coordination/README.md)

Use this guide to decide how much of the environment to restore, verify a delivery or take over an unfinished change. The examples assume Windows x64 and PowerShell 7. Start in the IRIS checkout unless a section gives another location.

## First hour with only IRIS

**Goal** — inspect the architecture, validate the source distribution and open the workshop without touching a production library. You need Git and Python 3.12 or newer. The checkout tests use only the standard library. One test binds a local loopback port. To recover the four products themselves, start with [source recovery](Continuity/README.md).

On a new workstation, run the following once. On an existing workstation, go straight to the next block. Keep an existing folder and its work intact.

```powershell
git clone https://github.com/Sakamoto0110/Project-IRIS.git "$HOME/dev/Project-IRIS"
```

```powershell
Set-Location "$HOME/dev/Project-IRIS"
git rev-parse --show-toplevel
git status --short --branch
git worktree list
python --version
.\iris.cmd tools
.\iris.cmd status
python -B -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Repository checks failed' }
python -B Tools/Procedural-01/tests/workshop.py
if ($LASTEXITCODE) { throw 'Workshop checks failed' }
.\iris.cmd stage .local/first-study --dry-run
if ($LASTEXITCODE) { throw 'Review the destination before staging' }
```

Expect six group guides, a list of project and plan IDs, two successful test runs and a proposed copy count. On a fresh clone the provider starts paused with no credit observation. `status` on an existing machine can show account information. Keep its output local. The dry run leaves the destination unchanged.

To open the user interface in isolation, choose a fresh directory. This command starts a local process and creates the specified library. The command remains active until Ctrl+C.

```powershell
$library = Join-Path $PWD ('.local/demo-' + [guid]::NewGuid().ToString('N'))
.\iris.cmd workshop --headless --root "$library"
```

Open the printed `http://127.0.0.1:<port>/` URL on the same machine. **Elenco** should be empty. The default draft is Iris when the private texture is absent. An available Sunburst reference can select Violeta API even with an empty library. Stop before **Gerar personagem** if you only need the interface. Close the server with Ctrl+C in the terminal. Closing a browser tab alone leaves it running.

**Checkpoint** — you can explain why an empty library is expected, which process serves it and why the full `check` can still fail. The checkout contains the tools. The recorded studies, SDKs, local provider state and installed games belong to their owners.

## Choose the smallest environment for the job

| Task | Add to the basic checkout | First useful check |
| --- | --- | --- |
| Review decisions or inspect a route | Nothing for the manifests. Some queries need local files to resolve a selector. | `.\iris.cmd project workshop` and `.\iris.cmd plan actor-delivery`. Missing assets are expected before restoration. |
| Trace a shared icon, logo, font or notice | A consumer checkout for file checks. Add [VDR](Continuity/VDR.md) and Pillow to run the store's CLI. | `.\iris.cmd project vdr` lists the receivers. `.\iris.cmd assets lumen` checks Lumen's pair without calling the store. |
| Make a procedural actor | Blender 5.3 and a WebGL 2 browser for pose review | Follow the [workshop](../Tools/Procedural-01/README.md) in a staged directory. Start with the procedural Iris preset. |
| Export an existing study | Matching study folder and Python with NumPy, often Blender's bundled interpreter. Add Node.js for optimized profiles. | Rehearse the [Violeta delivery](Production.md#5-rehearse-export-and-installation-in-isolation) in a disposable fixture. |
| Work on illustrated poses or hair | For kinematics, Node.js 24. Other checks need the A09 masters, Canvas, Sharp, Playwright, Chrome, Pillow or Blender as listed in the [NPC lab](../Tools/NPC-2.8-20261229/README.md). | Run `node Lab/Body/ik-test.cjs` from a staged NPC lab. It writes a local benchmark report. |
| Inspect scene choices or restore a catalog | [Catgirls workspace](Catgirls.md) and the selected graph package. Add the staged CLI and Pixie package for the viewer. | Compare source revisions and graph inputs, then check the actual executable identities. |
| Recreate isolation or fit pilots | Matching Studio assemblies and source for [isolation](../Tools/Isolation/README.md). Reviewed originals and receipts, Pillow, Blender and sibling workshop tools for [calibration](../Tools/Iris-Base/README.md). | Verify the pilot offline before writing a plan. For an existing cohort, verify the selected CSV rows and PNGs before measuring. |
| Produce tileable materials | Blender's Python with NumPy, a working directory and optional Blender scene review | Follow [Materials](../Tools/Materials-01/README.md). Check the full-resolution maps and seams independently of the preview. |
| Inspect the Lumen handoff | Lumen source, actual Git LFS content, CMake and a compatible compiler for native checks | Review [content and rig checks](Pixie-Lumen.md#choose-the-evidence-that-answers-the-question). No new image request is needed. |
| Work in the Editor, build the player or export Shipping | [Consumer-specific SDKs and toolchains](Pixie-Lumen.md#resolve-the-sdk-before-rebuilding) | Identify the resolved SDK, profile and exporter before configuring a new build. Record the package separately from source. |

### Restore the neighboring checkouts

1. Use the [checkout layout](Architecture.md#find-a-checkout). For Catgirls and Pixie start from their **workspace roots**, each with its own origin. On an existing machine inspect the root and each affected member with `git status --short --branch` and `git worktree list`. A clean root says nothing about uncommitted changes in members.
2. On a fresh machine, inspect the selected root commit, `workplace.json`, `composition.json` and `Bootstrap.ps1`. Follow the [Catgirls procedure](https://github.com/Sakamoto0110/CatgirlsWorkspace/blob/68a6b8f9ffc4fbb032c6d27b574e7608918c2621/README.md#prepare-a-fresh-clone) or [Pixie procedure](https://github.com/Sakamoto0110/PixieEngineWorkspace/blob/eda92e4e2e5bd1dec16a07e649d7d0d2c598df02/README.md#prepare-a-fresh-clone). Both separate offline inspection, bounded source acquisition, package provisioning, preview, preparation and verification. Save the preparation operation ID for restore. On an existing managed workspace use the installed composition instructions.
3. Compare **each** member HEAD with its selected commit and inspect its working tree. Check package digests against the reviewed composition. A successful clone cannot supply private SDKs by itself. Do not substitute a package solely because its version matches.
4. For Lumen, follow its [first checkout](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/README.md#first-checkout) and [independent checks](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/docs/PROJECTS.md#independent-checks). A Git LFS pointer is a small text record. Retrieve the actual objects before interpreting model or texture failures.
5. Restore [the optional public VDR checkout](Continuity/VDR.md#recover-the-store) for shared resource work. To inspect installed governance, use the registered VAW setup for the relevant checkout. Keep another owner's profiles, local identity, sessions and private data off the new machine. IRIS has no installation step in VAW.

### Resolve local overrides

| Setting | Reader and meaning | Common trap |
| --- | --- | --- |
| `IRIS_BLENDER` | [Generator](../Tools/Procedural-01/generate.py) expects the path to the executable. | It cannot fix a missing NumPy installation in the export worker. |
| `IRIS_PYTHON` | [Pixie exporter](../Tools/Procedural-01/pixie_export.py) selects the interpreter for the worker. | Running `python --version` in the shell can describe another interpreter. Check NumPy in the worker itself. |
| `IRIS_SUNBURST` | [Texture verifier](../Tools/Procedural-01/sunburst_source.py) reads the fitted PNG. Use its absolute path. | A present file may still have the wrong digest. The workshop launcher supplies a default from Pictures when available. |
| `IRIS_STUDIO` | [Isolation build](../Tools/Isolation/Directory.Build.props) and [NPC runner](../Tools/NPC-2.8-20261229/Lab/Runner/Runner.csproj) can resolve a different Studio checkout. | The workshop's saved catalog snapshot and the coordination map have their own paths. |
| `--root` on `workshop` | Sets the parent of the actor directories. | It leaves the texture, recorded ZIP and installed game unchanged. |
| `PIXIE_SDK_ROOT` | One consumer's SDK override, where supported by its build. | Keep overrides in a dedicated shell. Inspect the actual CMake cache and restart in a fresh build directory after a selection change. |

Close a temporary shell to drop process-level overrides. Record the settings relevant to a reproduction without pasting credentials or an entire environment dump.

## Protect the inputs

| Location | What belongs there | Recovery rule |
| --- | --- | --- |
| Git in IRIS | Authored tools, presets, reviewed catalog excerpt, default manifests, docs, tests and notices | Start a new working copy from a known commit. Review uncommitted edits before comparing results. |
| `.local` inside IRIS | Disposable staging, rehearsals and the default fallback actor library | Ignored files do not travel with a clone. Preserve any unique actors or work before retiring the folder. |
| `Pictures/Catgirls/Iris` | Original studies, approved art, actor libraries, manifests, working files and historical evidence | Restore matched sets from an authorized local backup. Keep the original read-only during an investigation. Never point `stage` at the originals as a repair. |
| Cohort run-state directory | Plans, send markers, failure and completion records, approvals and report ownership | Preserve state together with its separate study directory. Investigate a missing receipt before retrying any request. |
| `Coordination/provider.local.json` | Last local provider decision and optional observation | Keep private. Restore from a trusted local copy or obtain a fresh decision. An invalid record needs investigation. |
| Consumer repository or package | Approved input pair, selected package identity, inclusion rules and evidence owned by that project | Restore model and mapping as a unit. Preserve the previous working package until its replacement passes. |

`.gitignore` reduces accidental additions but does not recognize every form of private data. Inspect `git diff --cached --name-status` and the staged contents before publishing. The authoring ZIP contains a private texture. The gameplay ZIP embeds artwork in the GLB. Treat both according to the rights and scope of their contents.

## Diagnose a failure

Work from the last known good result. At each row, stop at the first disagreement. Record both values before changing a file.

| Symptom | Inspect first | Next safe action |
| --- | --- | --- |
| `check` fails on an unrelated project | The first missing anchor, proof or artifact in the message | Use `project` and `plan` for the narrower job. Restore the named dependency if full environment validation is required. |
| A plan reports `INPUTS FOUND` and a command fails | Tool version, real executable path, omitted inputs and consumer selection | Check the relevant guide. The planner only tests declared items. |
| `stage` reports conflicts | Compare the local destination with the tracked working version. Check for a linked path or an existing file in place of a directory. | Use a new destination. Keep the conflicting tree. After an interrupted copy, verify existing files before retrying. |
| A Studio edit has no effect | Profile, saved selection, manual prompt override, active catalog and the workshop's copied rows | Follow [the two catalogs](Catgirls.md#studio-and-the-two-catalogs). Refresh deliberately only after reviewing the intended differences. |
| Calibrator and Studio disagree | Compare graph DLLs, package, source data and preferences before inspecting the viewer’s graphics SDK. | Follow [binary identity and replay](Catgirls.md#replay-and-runtime-identity). Keep the failing executable and reports. |
| The workshop shows an empty library or cannot export | Inspect the chosen parent, ID, required files and matched study archive. | Use [the study checks](Production.md#6-trace-a-delivery-without-changing-the-game). Preserve partial builds and logs. |
| An export installs but the player looks unchanged | Verify both files, package selection, cast, fallback and room uniform. | Compare [the actual player paths](Pixie-Lumen.md#trace-violeta-from-files-to-the-screen) and run an isolated package. |
| A package works only on the build machine | Check the declared list, LFS content, runtime search path and private versus public configuration. | Keep the source checkout unavailable to the isolated test. Verify with the matching exporter and work manifest. |
| A local request has no matching result | Look for its send marker, failure report and provider receipt. | Stop retries, reconcile the request once, and preserve the evidence. The accounting record never authorizes a new submission. |

## Handoff record

Keep full local paths, private run evidence and account details in the owning environment. For the next maintainer, supply the following as a short record with relative references.

```text
Change and intended user-visible result
Producer repository, revision, working-tree state and tool version
Source identity, selected catalog or recipe and approved input digest
Candidate output paths, profile, mapping identity and digests
Receiver repository, revision, selected SDK and actual loaded identity
Checks run, commands, environment and observed results
Checks still missing, manual observations and first failing comparison
Previous working version and how to restore it
Next owner, decision needed and evidence location
```

**Example from the 2027-01-01 review.** An isolated re-export of the original `violeta-api` study produced a 16,810,832-byte GLB with 64 joints and 22 clips. The fixture's GLB and JSON matched the installed Lumen files byte for byte. The model digest began `8060631d` and the mapping digest began `76753593`. These prefixes identify this example only. Compare full values on the next run. No game files were replaced. This verified export and placement. It did not exercise a live player, visual acceptance or Shipping.

Before declaring a change complete, state which of these results you have established separately — producer output, consumer adoption, runtime load, visual behavior and packaged distribution. A later stage can fail after every earlier one passes.
