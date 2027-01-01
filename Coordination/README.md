# Iris coordination

[Project Iris](../README.md) is the owner's private, local platform for coordinating production across projects. This folder records how the work fits together today. Codex follows the map during an active conversation. It has no resident service, scheduled jobs or automatic authority in another checkout.

## Start here

Run these commands in PowerShell with Python 3.11 or newer. The reader uses the standard library and resolves paths from this folder.

```powershell
Set-Location "$HOME\dev\.Iris\Coordination"
python -B iris.py status
python -B iris.py project lumen
python -B iris.py plan actor-delivery
python -B iris.py check
```

| Question | Local record |
| --- | --- |
| Which participant owns a step, where does it live and which tools can it use? | [Projects and workspaces](projects.json) |
| What crosses a project boundary and which file supports that claim? | [Relationships](relations.json) |
| Where are the tools, resources and default policies? | [Resource manifest](resources.json) |
| Which provider decision and credit observation apply on this machine? | `python -B iris.py api` reads the ignored `provider.local.json` when present. |
| In what order does a job move, and what counts as delivery? | [Pipeline plans](pipelines.json) |
| How do I inspect the map or record a resource decision? | [Local reader](iris.py) |

## Who coordinates what

The owner sets priorities, spending decisions and exceptions. Codex reads the current request, checks the relevant records and source files, and coordinates the requested work. An agent working inside a member project follows its checkout instructions and ownership boundaries. VAW supplies reusable local governance for the two workspaces and Lumen. Keep Iris itself outside VAW profiles, registries, generated updates and deployment packages.

This is the first explicit map of previously manual coordination. Reading it cannot grant permissions, message another thread or start a job. A new conversation in another repository may need an explicit pointer to this folder.

```mermaid
flowchart LR
  CG[CatgirlsEngine] -->|Graph SDK| CLI[CatgirlsCLI]
  CG -->|Graph SDK and scene catalog| S[CatgirlsStudio]
  CG -->|Graph SDK| C[CatgirlsCalibrator]
  CLI -->|Staged CLI| C
  S -->|Catalog data| C
  S -->|Originals and receipts| B[Iris body calibration]
  S -->|Catalog selections| W[Iris workshop]
  W -->|Rig and viewer| B
  W -->|Gameplay model and mapping| L[Lumen]
  L -.->|Motion source adapted locally| W
  P[PixieEngine] -->|Calibrator SDK| C
  P -->|Editor SDK| E[PixieEditor]
  P -->|Game SDK| L
  I[PixieInspector] --> E
  PL[PixieLib] -->|NuGet| I
  N[NPC studies] -.->|Proposed illustrated shots| L
```

An arrow identifies a specific contribution. The map includes feedback and adapted sources, so traversing every arrow would create cycles. Follow the ordered steps of the selected plan. In the relationship file, `observed` means a local contract is present, `derived` means a separately maintained copy, `review` describes feedback, `historical` records past use and `proposed` indicates future work. NekoLib is included for context only. The local PixieLib compatibility note does not establish an active integration.

## Delivery boundaries

- **Catalog and body work.** CatgirlsCalibrator inspects the character graph. The [isolation tools](../Tools/Isolation/README.md) prepare the two cohorts. The [body workshop](../Tools/Iris-Base/README.md) uses the original isolated PNGs and matching manifests. Its editable pilots are study assets. An upscale is a separate visual derivative.
- **Characters.** The [workshop](../Violeta.md) prepares an approved study. [Geometry profiles](../Geometry.md) are selected offline. [The export contract](../PixieExport.md) gives Lumen a gameplay GLB and an `iris-pixie/1` mapping. The ZIP transports the pair. Lumen owns installation, casting, game input and visual acceptance. The current [actor selection](../../Lumen/src/BridgePlayer.hpp) uses Violeta as player and Iris as companion. Other IDs are additional actors.
- **Engine and game.** The Calibrator and Editor use different Pixie SDK identities, even when the version strings match. Lumen's [development selector](../../Lumen/.pixie-code/sdk.json) identifies its own private SDK. Use [Lumen's instructions](../../Lumen/README.md) to resolve a matching public authoring package and exporter for Shipping. Import, editor checks, exported-game tests and visual acceptance are distinct results.
- **Dialogue.** [2D, 3D and hybrid presentation](../CharacterPresentation.md) remain independent choices. Emotional performance research is deferred. A gameplay package alone supplies no illustrated close-up.

## Operating the map

1. Identify the requested outcome and current owner instructions. Read `project <id>` and `plan <id>`. Check the actual consumer selection before using a candidate SDK or asset.
2. Reuse existing approved artifacts. Check applicable tools, storage, service availability and cost separately. The local map records eligible tools from the observed workflows. A tool listed here remains subject to the current task and the consumer's rules.
3. During an authorized operation, let each producer own its output and each consumer own adoption. Maintain Iris sources under [Tools](../Tools/). Keep study data and run evidence in local working directories.
4. Report producer output, consumer installation and runtime acceptance separately. For a changed handoff, update the relevant record and proof path, then rerun `check`. Retain historical evidence with its original scope.

### Tools and resources

Paths use `iris/` for this checkout, `dev/` for its parent, `pictures/` for the owner's Pictures folder and `programs/` for Program Files. Project tool lists record the initial working scope inferred from local sources. `sharedTools` adds common lookup tools. The owner can suspend a tool globally in `disabledTools` or locally in `disabledByProject`. For example, assigning `{"catgirls-studio": ["realesrgan"]}` to the latter suspends Studio upscaling while retaining other uses. An omitted tool has no recorded assignment. Changes to this inventory do not modify installed software or external permissions.

### API decisions and credit

The owner can report availability and credit in conversation. Codex can record the report or confirm the balance from the [organization billing overview](https://platform.openai.com/settings/organization/billing/overview) when signed in. Refresh the page before recording the amount. Check that the intended organization is selected. No scheduled polling is configured.

- `availability` records technical availability as available, unavailable or unknown. Seeing a credit balance alone cannot establish service availability.
- `use` records the owner's pause or eligibility decision. Even when eligible, chargeable work requires a matching owner request. A balance update preserves both decisions.
- `balance` holds the last observation, currency, source, timestamp and optional next expiration. It represents shared organization credit. Check it again before relying on it for a new batch. A new observation without expiry details clears the previous expiry.
- Keep credentials, browser data, account identifiers and payment information out of these files. Use existing local credential handling only in the authorized producer.

Examples below show local updates. Use the owner's actual values. An observation from the dashboard uses `--source billing-overview` and can include `--expires YYYY-MM-DD --expiring AMOUNT`. An owner report uses `--source owner`.

```powershell
python -B iris.py api
python -B iris.py api --use paused
python -B iris.py api --availability unavailable
python -B iris.py api --balance $observedUsd --source owner
```

Keep billing evidence separate from production estimates. Studio can repeat usage metadata for each returned image. Count a request once by request ID when calculating from usage, or sum the allocated per-image costs. Never add both. Match organization, period, request scope and intervening credit changes before attributing a balance difference to a pricing error.

### Reading the checks

`check` validates the map, local proof paths, workspace membership, build edges, pinned package digests, SDK selectors and the installed Violeta pair against its archive. It does not require API access. Tool location checks in `project` and `plan` establish presence only. A review step can still require a browser, GPU, specific build environment or owner decision.

| Exit | Meaning |
| --- | --- |
| 0 | Query or check succeeded, or listed local inputs were found. |
| 1 | Invalid or inconsistent record, missing proof or unknown identifier. |
| 2 | A plan is blocked or deferred, or command arguments are invalid. |
| 3 | A plan needs review of a dependency or external resource. |

Only `api` with update options writes provider decisions and observations to `provider.local.json`. A new checkout has no observed balance and starts paused. The reader never calls a provider. The separate `stage` and `workshop` commands copy local sources and start the loopback workshop respectively. See the [repository guide](../README.md) for the working directories and output locations.
