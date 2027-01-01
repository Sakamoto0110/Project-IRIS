# IRIS coordination and command reference

**To recover published source**, use the separate [continuity guide](../Docs/Continuity/README.md) and [restore.py](restore.py). Its [source manifest](sources.json) selects twelve repositories for reproduction. The operator commands below inspect the installed integration environment and the original studies. They have a different scope.

The [public VDR catalog](../Docs/Continuity/VDR.md) is a separate project at `dev/.resources`. The current restoration tool accepts `--only VDR` for the store or `--with-vdr` to add it to the selected products. Its [reviewed assets](assets.json) can also verify an existing v1.0.0 recovery with no network access.

Both VDR restoration modes also install [the parent instructions](../Docs/Continuity/VDR.md#agent-discovery). The [installer](vdr_agents.py) provides `--print`, `--install PARENT` and read-only `--check PARENT`. It keeps existing files and reports conflicts before installing. The [offline companion](AgentFiles/README.md) contains the same installer and the five approved assets. [package_vdr.py](package_vdr.py) builds it from the reviewed VDR revision.

For the [offline release](../Docs/Continuity/Offline.md), use the copy of [recover.py](recover.py) in the extracted kit. It expects a sibling contents manifest, Git bundle and archives. The GitHub-generated source ZIP lacks those data files. The offline command restores the complete set, checks Git and LFS integrity, and optionally stages the two Pixie patches.

[IRIS home](../README.md) · [Architecture](../Docs/Architecture.md) · [Connection register](../Docs/Contracts.md) · [Operations](../Docs/Operations.md)

This is the operator's reference for the local map. The owner sets priorities and spending decisions. A maintainer or Codex follows the map during active work. Each producer owns its files and each receiver decides which version to adopt. The reader has no background service, job queue or automatic authority over another project.

## Commands and effects

Run in PowerShell from the IRIS repository root. [iris.cmd](../iris.cmd) forwards arguments to [iris.py](iris.py) using `python -B`. The same reader can be called as `python -B Coordination/iris.py`. The reader uses the standard library and requires Python 3.11+. Use Python 3.12+ for the workshop and the full source checkout.

```powershell
.\iris.cmd --help
.\iris.cmd tools
.\iris.cmd project workshop
.\iris.cmd plan actor-delivery
$code = $LASTEXITCODE
"Plan returned $code"
```

| Invocation after `.\iris.cmd` | Reads and reports | Side effects and limits |
| --- | --- | --- |
| `status` or no command | Provider observation, free space on the checkout volume, project and plan IDs | Read-only. Output can include private credit information. |
| `tools` | Top-level guides under `Tools/*/README.md` | Read-only. Counts source groups, independently of the resource tools available on the host. |
| `project <id>` | Root, role, scoped tools and relations touching this project or its workspace | Read-only. Prints missing tools without failing a successful query. Workspace IDs themselves are not valid project arguments. |
| `assets [id] [--root PATH]` | Verify all five public receivers by default, one named receiver, or the source catalog with `assets vdr`. Use `assets vaw` only on an installed checkout. | Read-only. The root is the parent of the repositories, defaulting to the parent of IRIS. Exit 0 for verified files and 1 for a missing file, unknown receiver, wrong digest or invalid record. No VDR command runs. |
| `plan <id>` | Ordered steps, anchors, specified tools, recorded inputs and acceptance criteria | Read-only. Does not run a step or check every possible precondition. |
| `check` | The full installation and original Violeta delivery described below | Read-only. Stops at the first failed requirement. It can fail because of an unrelated missing historical file. |
| `api` | Local provider record or tracked defaults | Read-only without update arguments. Explicit updates write only the ignored local record. |
| `stage <path> --dry-run` | Working versions of tracked tools and potential destination conflicts | Preflight only. Requires a Git checkout. |
| `stage <path>` | The same tracked paths, relative to `Tools` | Copies files with exclusive creation. Use a fresh working area. Read [staging details](#staging-and-workshop). |
| `workshop [--headless] [--root PATH]` | [Character studio](../Tools/Procedural-01/app.py) and selected local library | Starts a loopback server and creates the library if absent. UI actions can generate files, export and replace eligible archives. Stop with Ctrl+C. |

Capture `$LASTEXITCODE` immediately after a command. The following states are specific to the planner.

| Exit | How to interpret it |
| --- | --- |
| 0 | A query succeeded. For `plan`, `INPUTS FOUND` means all declared prerequisites tested by that plan were found. Read the remaining acceptance text. |
| 1 | Unknown identifier, invalid data, missing proof or another handled error. Read the first `Review required` message. |
| 2 | `BLOCKED` when an anchor, tool or input is missing, disabled, paused or wrong. `DEFERRED` takes precedence for a deferred plan. Argument parsing also uses 2 for invalid syntax. |
| 3 | `REVIEW` when at least one manual or provider check remains and nothing blocks the plan. |

An installed application can return its own status. A tool labeled `found` may lack a required version, active compiler environment or usable GPU. A plan marked `documented` can return any prerequisite status.

## Choose a plan

The exact order and acceptance criteria live in [pipelines.json](pipelines.json). A plan represents a task, not the full dependency graph. Arrows can go both ways because a consumer can supply feedback or a separately adapted source.

| Plan ID | Order and purpose | What the operator still needs to establish |
| --- | --- | --- |
| `asset-review` | VDR resolves a curated asset, its origin and required notices before a consumer reviews the copy. | Check intended use, terms and the selected receiver's build or package. A ready store still returns `REVIEW`. [VDR walkthrough](../Docs/Continuity/VDR.md#review-one-adoption) |
| `image-batch` | Studio prepares selections and estimates, then uses its provider only if requested. | Reuse existing originals first. Establish scope and budget, account for failures and retain receipts. [Studio image path](../Docs/Catgirls.md#trace-a-single-image) |
| `upscale` | Studio reads an approved original and runs Real-ESRGAN locally. | Check scale, test-time augmentation, dimensions and transparency against the source. Preserve the original. |
| `graph-review` | Engine package → CLI → Calibrator | Verify actual loaded modules, staged CLI and catalog. [Runtime identity](../Docs/Catgirls.md#replay-and-runtime-identity) |
| `body-fit` | Inspect the two cohorts, use workshop modules, build and check the pilots. | Verify complete originals, manifests, fitted contours and overlays. [Pilot workflow](../Tools/Iris-Base/README.md) |
| `actor-delivery` | Verify the study, export the pair, inspect installation in Lumen, then evaluate the player. | The listed example checks an existing Violeta delivery. A missing downstream ZIP is expected before the first export. [Rehearsal](../Docs/Production.md#5-rehearse-export-and-installation-in-isolation) |
| `geometry` | Compare a workshop profile, then measure it in Lumen. | Hold actor, camera, lighting and hardware fixed. Review silhouette and motion independently of speed. [Geometry](../Geometry.md) |
| `lumen-dev` | Identify the development SDK and toolchain, then use the selected Lumen preset. | Check the actual build, installed cast and runtime evidence. [Development setup](../Docs/Pixie-Lumen.md#resolve-the-sdk-before-rebuilding) |
| `lumen-shipping` | Select an isolated project copy and compatible public SDK, then verify the export. | Inspect the exporter identity and manifest, launch without source assets and record the walkthrough. Publication is separate. |
| `hybrid-dialogue` | Examine the NPC study and compare illustrated and animated close-ups. | Deferred. The [design](../CharacterPresentation.md) has no verified consumer for the proposed illustrated shots. |
| `materials` | Bake four map sets, verify their contents and review the surfaces. | Inspect seams, color spaces and lighting. Record consumer adoption separately. [Materials](../Tools/Materials-01/README.md) |

There is no separate automatic route for each tool. For example, [Isolation](../Tools/Isolation/README.md) prepares inputs for body fitting and the [Lumen snapshot](../Tools/Lumen/README.md) preserves three suites at a known revision. Their commands remain explicit.

For the full list of valid `project` arguments, including projects with no current plan, use the [project lookup](../Docs/Contracts.md#project-lookup).

## Read a record

| File | Key fields and validation |
| --- | --- |
| [projects.json](projects.json) | `workspaces` names the two containers with their membership and composition files. Each `projects` entry has a stable ID, root, anchor file, role, tool list and optional workspace. `context-only` entries cannot own pipeline steps. |
| [relations.json](relations.json) | `from` and `to` reference a known project or workspace. `delivers` names the contribution. `proof` identifies a file. `state` determines how to interpret it. Observed VDR rows map aliases to paths relative to the receiving project under `copies`. `localOnly` excludes a receiver from the public file check. |
| [assets.json](assets.json) | Reviewed VDR repository, commit and subset of aliases. Each entry records the catalog path and SHA-256. An optional `notice` points to the text file that must accompany each copy. [File checks](asset_checks.py) use these pins even if the store is absent. |
| [resources.json](resources.json) | `tools` defines one locator per tool. `artifacts` records named input paths. `providers` supplies safe defaults for new clones. `sharedTools` adds common utilities. `disabledTools` and `disabledByProject` can narrow access in the planner. |
| [pipelines.json](pipelines.json) | Each key names a goal, stage, ordered nonempty `steps` and acceptance text. Every step names a project, action, scoped tool IDs and artifact IDs. A new step must reference entries defined in the other records. |

These are five version-1 schemas, each named `iris.<file-stem>/1`. The loader checks the schema string. The reader resolves paths relative to its own location and rejects resolved paths outside the selected root. The [connection register](../Docs/Contracts.md) explains the recorded relationships.

| Prefix | Resolution | Example |
| --- | --- | --- |
| `iris/` | IRIS repository | `iris/Tools/Procedural-01/catalog.py` |
| `dev/` | Parent of the IRIS repository | `dev/Lumen/.pixie-code/sdk.json` |
| `pictures/` | `Path.home() / "Pictures"` | `pictures/Catgirls/Iris/Procedural-01/artifacts/violeta-api/actor.glb` |
| `programs/` | `ProgramFiles` environment variable with a Windows fallback | `programs/Blender Foundation/Blender 5.3/blender.exe` |

An alternate Git worktree can have a different parent. Redirected Pictures folders and custom tool paths may also differ from the recorded layout. Check the resolved location before diagnosing a missing file. A workshop override changes that process only.

`Map.tool_status` considers global and per-project exclusions first. It checks `command` on PATH, `module` through Python import discovery, `path` or every entry in `paths` for existence, and an optional `selector` against `sdkId`. A `manual` locator always needs review. A `provider` can be paused, unavailable or require review. Context-only projects receive no shared assignments. Editing these records affects planning, while the standalone programs retain their own controls.

## What the full check proves

[Map.check](iris.py) reads local files in the following order.

1. Check each project anchor, relationship proof and recorded artifact. Then compare the reviewed VDR catalog entries, their source bytes and all six receivers, including local VAW Setup. Verify the parent agent guides and launcher alongside the resource store. For a partial checkout use [targeted checks](../Docs/Continuity/VDR.md#verify-the-receivers) instead.
2. For each workspace compare its ID and member set with the registry and composition. Compare member paths. Require an observed relation for each declared build dependency.
3. For each package row require a known manifest path in the consumer's tool scope, inside the workspace. Compare the manifest SHA-256 with the composition. There are five Catgirls rows and one Pixie row in the reviewed composition. Three rows use the same graph manifest for different receivers.
4. Compare the full SDK IDs in the declared selectors and their package catalogs. A file comparison does not inspect a running binary. See the [Calibrator mismatch](../Docs/Catgirls.md#replay-and-runtime-identity).
5. Read the installed Violeta mapping. Check schema, ID, relative model path and the GLB digest. Compare both installed files with their matching entries in the recorded **original** package. The implementation compares content digests. It never changes either copy.

A successful run leaves several questions open. It does not compare member Git HEADs, detect uncommitted work, validate all files inside an SDK, test a provider, inspect every PNG, verify the companion rig contents, enforce an exact ZIP inventory, inspect the live cast or run the game. Use [the dedicated exporter](../Tools/Procedural-01/pixie_export.py) for archive validation and [consumer checks](../Docs/Pixie-Lumen.md) for runtime behavior.

## Staging and workshop

[stage.py](stage.py) enumerates `git ls-files -- Tools/`, then reads **working tree** bytes at those paths. An uncommitted edit to a tracked file travels into a rehearsal. An untracked script stays behind. Record the source commit and local differences. Files under the destination that are unrelated to the stage stay in place.

The copier accepts a directory outside the checkout or beneath `.local`. It preflights missing or linked source paths, conflicting destinations and non-directory parents. Identical files are reused. Any detected content conflict stops the copy before the write phase. A disk or permission error during writing can leave a partial working directory. Keep it for diagnosis, then repeat in a fresh destination. Staging never fetches original studies.

The [launcher](iris.py) checks the original Pictures library and fitted texture before starting the workshop. Directly running `app.py` uses its own sibling `artifacts` directory. [Production](../Docs/Production.md#1-find-the-active-library-and-inputs) describes the precedence and HTTP actions. A separate optimizer also has a file named `stage.py`. That [game variant tool](../Tools/Procedural-01/optimization/stage.py) works with prepared models.

## Provider state

The ignored file `Coordination/provider.local.json` holds the local provider record. A clone without that file uses tracked defaults. `api` with update arguments validates the change, writes a temporary file, checks for a concurrent edit and replaces the local record. It does not change the tracked defaults. Preserve a damaged or conflicting record for review.

**The pause is a planning decision.** Studio, the NPC runner and the isolation clients do not consult the IRIS map. Never infer authorization from a tool's presence, a credit observation or a previous run.

The owner can report availability and credit in conversation. Codex can record the report or confirm the balance from the [organization billing overview](https://platform.openai.com/settings/organization/billing/overview) when signed in. Refresh the page before recording the amount. Check that the intended organization is selected. No scheduled polling is configured.

- `availability` records technical availability as available, unavailable or unknown. Seeing a credit balance alone cannot establish service availability.
- `use` records the owner's pause or eligibility decision. Even when eligible, chargeable work requires a matching owner request. A balance update preserves both decisions.
- `balance` holds the last observation, currency, source, timestamp and optional next expiration. It represents shared organization credit. Check it again before relying on it for a new batch. A new observation without expiry details clears the previous expiry.
- Keep credentials, browser data, account identifiers and payment information out of these files. Use existing local credential handling only in the authorized producer.

Examples below show local updates. Use the owner's actual values. An observation from the dashboard uses `--source billing-overview` and can include `--expires YYYY-MM-DD --expiring AMOUNT`. An owner report uses `--source owner`.

```powershell
.\iris.cmd api
.\iris.cmd api --use paused
.\iris.cmd api --availability unavailable
.\iris.cmd api --balance $observedUsd --source owner
```

Keep billing evidence separate from production estimates. Studio can repeat usage metadata for each returned image. Count a request once by request ID when calculating from usage, or sum the allocated per-image costs. Never add both. Match organization, period, request scope and intervening credit changes before attributing a balance difference to a pricing error.

## Maintaining the map

1. Find the consumer's actual contract and a stable proof file. Record the new owner, ID, folder, anchor and tools in `projects.json`. Add a new resource locator only if one is needed.
2. Record the transfer and its state in `relations.json`. Add the same pair, evidence and verification method to [Contracts](../Docs/Contracts.md). An observed edge requires support from a real file. A proposal needs a design record.
3. Describe a repeatable job in `pipelines.json` with the minimum scoped tools and named inputs. Add a row to [the plan index](#choose-a-plan). Keep approval and manual observation distinct from tool detection.
4. Run the [offline checks](../Docs/Operations.md#first-hour-with-only-iris). Query the affected project and plan. On the reference machine run `.\iris.cmd check`. Compare the actual executable or installed files using the receiving project's guide.
5. Record what changed, the evidence and remaining gaps in the [handoff](../Docs/Operations.md#handoff-record). Keep operational state local. An edit to IRIS never updates a VAW installation, changes a workspace pin or publishes a consumer.
