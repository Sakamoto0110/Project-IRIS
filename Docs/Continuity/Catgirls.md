# Maintaining CatgirlsWorkspace

[Project IRIS](../../README.md) · [Continuity index](README.md) · [From Catgirls to IRIS](../Catgirls.md)

Catgirls helps a creator keep an adult character's face, body and wardrobe while changing an expression, scene or framing. Studio can restore the choices and the English prompt. A reviewer still decides whether two rendered images look like the same person. This guide covers the complete Windows product and its diagnostic tools. You can build and test them without IRIS, Lumen, an image account or an existing installation.

| Your starting point | Read first |
| --- | --- |
| A clean machine | [Build the pinned workspace](#build-the-pinned-workspace) |
| An inherited installation | [Preserve the installation](#preserve-the-installation) |
| A bug or a proposed change | [Choose the owner](#choose-the-owner) and [Rebuild a member](#rebuild-a-member) |
| A result that changed | [Replay the decision](#replay-the-decision) |
| A candidate for distribution | [Release and recovery](#release-and-recovery) |

## Public checkpoint

Use the [workspace guide at 5d2eb68](https://github.com/Sakamoto0110/CatgirlsWorkspace/blob/5d2eb6872d4b829349e7c461cc2f17389d6fe82e/README.md) and its [composition.json](https://github.com/Sakamoto0110/CatgirlsWorkspace/blob/5d2eb6872d4b829349e7c461cc2f17389d6fe82e/composition.json) together. Each link below opens the member selected by that revision. A newer branch tip can select other sources or package bytes.

| Repository and revision | Input | Output and users |
| --- | --- | --- |
| CatgirlsWorkspace `5d2eb68` | `workplace.json` declares membership. `recipes/solution.json` describes targets and dependencies. `composition.json` locks their hashes, four commits and package manifests. | `Bootstrap.ps1` acquires independent Git repositories, checks inputs and optionally prepares a solution. The root owns integration records. |
| [CatgirlsEngine `4082b59`](https://github.com/Sakamoto0110/CatgirlsEngine/blob/4082b5934c36126c22f2384446750b039bd86e97/README.md) | Catalog, draft, constraints, optional preferences and caller requests | A C++ library with a public C interface. Its released SDK, **CatgirlEngine** in the singular, serves all three clients. |
| [CatgirlsCLI `cdb645e`](https://github.com/Sakamoto0110/CatgirlsCLI/blob/cdb645ee32c56ceb151e6fd63ab8cec9e839ad36/README.md) | SDK, scene package and JSON files | `catgirl-scene25.exe` exposes repeatable decisions for scripts and comparison with Calibrator. |
| [CatgirlsCalibrator `3be368f`](https://github.com/Sakamoto0110/CatgirlsCalibrator/blob/3be368f97659af42683aa10cbb4e1f9260e12d48/README.md) | Scene data, native SDK, staged CLI and PixieEngine | An interactive 3D graph inspector and offline diagnostics. Older paths use `explorer`. Pixie draws the graph. |
| [CatgirlsStudio `c1b5c87`](https://github.com/Sakamoto0110/CatgirlsStudio/blob/c1b5c87fc0838e56957a6dee2f65dfd908a1f5f3/README.md) | Authored catalogs, native SDK, user selections and optional references | A .NET 10 WPF workbench in Brazilian Portuguese. It writes favorites, prompts, images and metadata. It calls the SDK directly and can run with both diagnostic tools closed. |

**Keep the catalogs distinct.** Studio ships v1, v2, v2.5, v2.75, v2.9 and v3.0 at this checkpoint. Iris in v2.75 is the default. The native scene package **2.5.2** has a separate history. Engine's `packaging/package_catalog.py` checks Studio's frozen `data/scenes/2.5/{catalog,outfits,prefabs}.json` and `data/scene25.json` against Calibrator's `data/source/` and `data/scene25.json`. It builds and verifies the scene graph. Changing a garment in the active workbench does not regenerate these frozen inputs.

## Preserve the installation

Before replacing binaries, close applications and make a recoverable copy of the following state. Use synthetic inputs for public bug reports.

- **Source and packages.** Record the root revision, each member's revision, branch, registered worktrees, pending changes and package hashes. Keep uncommitted work, the old executable folders and the matching SDKs. Check the local `AGENTS.md` files. Work in the registered checkout for the intended branch. If `.governance` is present, follow that installation's composition process. The public build script rejects a managed workspace.
- **Studio.** Preserve `%APPDATA%\CatgirlStudio-2.5`. Inspect `image-output.json` for the current and earlier locations, including the default `images` directory. Keep PNGs, `manifests`, `thumbs`, `upscaled` and older adjacent JSON records together. Check that a restored copy can reopen an edited image and restore a favorite. Redirect output to the copy before generating anything.
- **Calibrator.** Preserve `runtime25` beside the executable, external manual links, cluster placement and separate connection preferences. Reopen copies to test persistence. Losing layout changes can move a node without changing its relationships.
- **Private material.** Keep settings, personal prompts, access keys, galleries and raw diagnostic reports outside source control. Paths in identity reports can identify a workstation.

Run this read-only inventory from the workspace root in PowerShell. The root status alone cannot describe the four nested repositories.

```powershell
git rev-parse HEAD
git status --short --branch
git worktree list
$plan = Get-Content -Raw ./composition.json | ConvertFrom-Json
foreach ($member in $plan.sources) {
    "$($member.folder) expects $($member.commit)"
    if (Test-Path "$($member.folder)/.git") {
        git -C $member.folder rev-parse HEAD
        git -C $member.folder status --short --branch
        git -C $member.folder worktree list
    }
}
foreach ($package in $plan.packages) {
    $path = $package.manifest
    $actual = if (Test-Path $path) { (Get-FileHash $path -Algorithm SHA256).Hash } else { 'missing' }
    "$path expected $($package.sha256) observed $actual"
}
```

A matching manifest digest identifies the descriptor. The package checks and the running binaries still need verification. If the selected commits differ, reproduce the public checkpoint alongside the installation. Preserve the original worktrees.

## Build the pinned workspace

Start in a short, writable parent directory on Windows x64 with PowerShell 7.5+, Git, Python 3.11+ available as `python`, stable .NET 10, Visual Studio 2026 Desktop development with C++, CMake 4.2+, Ninja and Windows SDK **10.0.26100.0**. Pixie requires AVX2, FMA and F16C. Its interactive viewer requires OpenGL 4.5. The initial build downloads from GitHub, Microsoft and NuGet.

```powershell
git clone https://github.com/Sakamoto0110/CatgirlsWorkspace.git Catgirls-checkpoint
Set-Location Catgirls-checkpoint
git switch --detach 5d2eb6872d4b829349e7c461cc2f17389d6fe82e
$revision = git rev-parse HEAD
./Bootstrap.ps1 -Action inspect
```

Expect `missing_sources` before acquisition. Review the selected revision and scripts. From the new root, acquire the four pinned commits with a 512 MiB source budget. Stop on errors. Run the build in a separate PowerShell process to isolate compiler settings.

```powershell
./Bootstrap.ps1 -Action acquire -Revision $revision -SourceBytes 512MB
pwsh -NoProfile -File ./CatgirlsCalibrator/tools/Build-Workspace.ps1 -Test -Jobs 2
```

The [build script](https://github.com/Sakamoto0110/CatgirlsCalibrator/blob/3be368f97659af42683aa10cbb4e1f9260e12d48/tools/Build-Workspace.ps1) defines the reproducible order.

1. Verify the [CI archive](https://github.com/Sakamoto0110/CatgirlsCalibrator/releases/tag/catgirls-ci-inputs-20261219-210c245ff4ca) against the full SHA-256 in the script. Install only the two SDKs. Recreate the catalog from source, then check the composition with `preview`. `-InputsOnly` stops here.
2. Cache pinned MSVC **19.51.36260.0** under `.local/github-build` using `tools/msvc-14.51.json`. Configure Ninja Multi-Config Release. Build Engine, CLI and Calibrator, in that order. **The consumers load the SDK DLL.** The separately compiled Engine DLL exercises the source regression suite. A change in Engine source alone will leave client results unchanged.
3. Check native identities. Enter Studio so `global.json` selects a stable .NET 10 SDK. Build and publish the app. With `-Test`, run Engine and Calibrator CTest, the two-client weighted replay and Studio's CatalogCheck. Omitting the switch configures native tests off.

| Verified input under `SDKs/` | How to recognize this checkpoint |
| --- | --- |
| `CatgirlEngine/0.2.0.0/manifest.json` | ABI 1, manifest SHA-256 starts `9c77cd7d` |
| `CatgirlEngine/catalogs/2.5.2/manifest.json` | Manifest starts `dfe31591`. Check `graph.json` against `graphSha256`. |
| `PixieEngine/0.6.0.0/1db5853b-2024e298/sdk.json` | Descriptor starts `2024e298`. Match `CatgirlsCalibrator/config/baseline.json`, including profile and SDK ID. |

Prefixes help spot mixed installs. Compare **full** hashes in `composition.json`. If an existing SDK directory has different bytes, preserve it and retry in an empty clone. If the compiler cannot find headers, check the exact Windows SDK component and compiler version. A generated Visual Studio solution can pick a different toolset.

For optional solution navigation, run the following in the clean root after provisioning. Review the printed plan before preparing it. Retain the operation ID. `./Bootstrap.ps1 -Action restore -OperationId $prepared.OperationId` rolls back solution preparation only.

```powershell
$review = ./Bootstrap.ps1 -Action preview -Revision $revision
$review
$prepared = ./Bootstrap.ps1 -Action prepare -Revision $revision -PlanId $review.PlanId
$prepared.OperationId
./Bootstrap.ps1 -Action verify -Revision $revision
```

## Choose the owner

Start with one failing example and a passing control. Branch in the owning repository before editing a detached checkout. Keep code and documentation in English. For a root recipe change, compare the preview, member pins, selected packages and generated targets in a fresh clone of the candidate commit. Use the workspace's `Docs/` registers for cross-project effects.

### Studio

Follow `src/CatgirlsStudio.App/Workbench.cs` and `WorkbenchCatalogs.cs` for selection, locks, switching and prompt state. Under `src/CatgirlsStudio.Core/`, `CatalogParts.cs` and `CatalogExpansion.cs` assemble profiles. `OutfitEngine.cs` resolves layers and applicable properties. `PromptEngine.cs` produces text. `src/CatgirlsStudio.Engine/PackagedCatgirlEngine.cs` locates native inputs. Investigate jobs in `src/CatgirlsStudio.App/Studio/Generation.cs` and saved lineage in `ImageStore.cs`.

A useful first regression test changes the wardrobe pool to **All** while preserving presentation, species, face and body. Check both saved IDs and visible text. A hidden garment property can remain saved. Test manual text through an ordinary field edit. The warning should appear and the text should survive. Save a favorite before switching catalogs. A successful switch rebuilds the prompt and keeps compatible IDs and locks. A failed or cancelled load should leave the last valid sheet usable. Exercise rapid switches to catch stale completions in `CatalogSwitchSelfTest.cs`.

Independent batch jobs use complete prompts. Sequential edits can use a previous image while profile and catalog remain compatible. Check parent metadata and retained successes after a partial failure. Only explicit live generation needs provider access and may incur charges. Keep offline work in simulation. The local provider is experimental. **NPCs** and **Cenas 2.5** remain disabled in Studio. Preserve their fixtures and tests.

### Engine

Start at the [public header](https://github.com/Sakamoto0110/CatgirlsEngine/blob/4082b5934c36126c22f2384446750b039bd86e97/include/CatgirlEngine/CatgirlEngine.h) and `src/Api`. Trace IDs through `src/Catalog` and `src/Graph`, scene state through `src/Scenes` and constraint search through `src/Solver`. `src/Weights` owns preference scoring. `src/Studio` serves the workbench.

For a surprising choice, reduce the draft to two alternatives. First check eligibility under locks and conflicts. Next compare scores with and without preferences. Add the smallest regression to `tests/ConstraintTests.cpp`, `ConfigurationSearchTests.cpp` or `WeightedSelectionTests.py`. Check ABI coverage in `AbiTests.py` and `CHeader.c` for interface changes. A preference must never make a forbidden option eligible. A search cutoff may give a lower bound. Distinguish raw assignments from unique effective outfits.

### CLI

`src/CatgirlSceneCli.cpp` owns argument handling, file reads, dispatch, stdout and stderr. Preserve `evaluate`, `rebase`, `migrate`, `query` and `edit` when changing `weighted-rank` or `weighted-sample`. For a parser fix, pair one malformed request with a valid control. A rejected request exits 1 and reports an error on stderr. A valid search can exit 0 with `SAT`, `UNSAT` or `UNKNOWN`. Inspect the result before treating the command as a solution.

Keep a preference set and its revision together. Record the draft, explicit alternatives, catalog, temperature and seeds. Repeated seeds reproduce draws for those inputs. They cannot reproduce generated pixels. Check the [weighted selection contract](https://github.com/Sakamoto0110/CatgirlsEngine/blob/4082b5934c36126c22f2384446750b039bd86e97/docs/weighted-selection.md) before changing request fields.

### Calibrator

Start at `src/App/Main.cpp`. Use `src/Graph` for loaded topology, `src/Layout` and `src/Rendering` for placement and display, `src/Calibration` for preference review and `src/Diagnostics` for replay. Trace source conversion through `tools/normalize.py`, `tools/topology.py` and `tools/build_scene25.py`. Preserve the frozen source copies during diagnosis.

A first visual check opens **Inspect**, selects **Hallway** and traces a relation through **Show source details**. Compare incoming, outgoing and undirected edges. Ask a catalog author to interpret them. A screenshot alone cannot show whether the direction was understood. Keep manual links, layout changes and [scoring preferences](https://github.com/Sakamoto0110/CatgirlsCalibrator/blob/3be368f97659af42683aa10cbb4e1f9260e12d48/docs/connection-review.md) separate. Pass `--cluster-layout` a scratch path for layout experiments. Use a disposable copy of the viewer folder for tests that save other runtime state.

## Rebuild a member

Use the trees configured by the full `-Test` build. After editing, the clean-state checks can refuse acquisition or preview. Build directly in the same working tree. For a separate worktree, configure its own build tree from the [original CMake arguments](https://github.com/Sakamoto0110/CatgirlsCalibrator/blob/3be368f97659af42683aa10cbb4e1f9260e12d48/tools/Build-Workspace.ps1). CMake caches contain absolute paths.

### Native projects

From the root in a fresh PowerShell process, restore the verified compiler environment and reuse the exact CMake selected during configuration. This changes the current process environment. Close it after the checks. Run only the relevant member commands below. Rebuild CLI before Calibrator if both changed.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$cache = Join-Path $PWD '.local/github-build'
./CatgirlsCalibrator/tools/Use-CiCompiler.ps1 -Destination "$cache/msvc" -DownloadDirectory "$cache/downloads" -Reuse
$line = Select-String '^CMAKE_COMMAND:INTERNAL=' ./CatgirlsEngine/build/github/CMakeCache.txt
$cmake = ($line.Line -split '=', 2)[1]
$ctest = Join-Path (Split-Path $cmake) 'ctest.exe'

& $cmake --build CatgirlsEngine/build/github --config Release --parallel 2
& $ctest --test-dir CatgirlsEngine/build/github -C Release --output-on-failure --no-tests=error

& $cmake --build CatgirlsCLI/build/github --config Release --parallel 2

& $cmake --build CatgirlsCalibrator/build/github --config Release --parallel 2
& $ctest --test-dir CatgirlsCalibrator/build/github -C Release --output-on-failure --no-tests=error
```

Engine produces `CatgirlsEngine/build/github/Release/CatgirlEngine.dll`. Look for failures in each native test tree's `Testing/Temporary/LastTest.log`. Use the CLI and Calibrator paths in the replay below for consumer checks.

### Studio

From the workspace root, build the solution, check the authored catalogs and publish locally. Then test the published executable with a new temporary profile and gallery. No live requests are needed.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$property = "-p:CatgirlEngineSdkRoot=$PWD/SDKs/CatgirlEngine"
Push-Location ./CatgirlsStudio
try {
    dotnet build CatgirlsStudio.slnx -c Release $property
    dotnet run --project tools/CatalogCheck -c Release --no-build
    dotnet publish src/CatgirlsStudio.App -c Release --no-build $property
} finally { Pop-Location }

$run = Join-Path $env:TEMP ('studio-check-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $run | Out-Null
$app = './CatgirlsStudio/publish/CatgirlsStudio.exe'
& $app --simulate --data "$run/state" --out "$run/images" --catalog-report "$run/report.json" | Out-Host
Get-Content -Raw "$run/report.json" | ConvertFrom-Json | Select-Object success
```

Expect a clean checker, exit code 0 and `success` equal to `true`. For the interactive test, run `& $app --simulate --data "$run/manual" --out "$run/gallery"`. With **Fixo** selected, change expression, save a favorite, generate a simulated result and reopen it. Compare its selection and submitted text to its JSON. Repeat with an extracted release candidate to catch missing data or DLLs. For the app alone, follow the [Studio-only SDK setup](https://github.com/Sakamoto0110/CatgirlsStudio/blob/c1b5c87fc0838e56957a6dee2f65dfd908a1f5f3/README.md#build-studio-from-a-fresh-clone).

## Replay the decision

Run in the root after a full build. These checks use tracked fixtures. They create a fresh local evidence directory. Keep Python assertions enabled.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$cli = './CatgirlsCLI/build/github/bin/Release/catgirl-scene25.exe'
$cal = './CatgirlsCalibrator/build/github/explorer/CatgirlsCalibrator.exe'
$sdk = './SDKs/CatgirlEngine/0.2.0.0'
$catalog = './SDKs/CatgirlEngine/catalogs/2.5.2'
$pilot = './CatgirlsCalibrator/tests/fixtures/weighted-pilot.json'
$baseline = './CatgirlsCLI/tests/reference/scene25-2.5.2-win-x64.json'
$proof = Join-Path $env:TEMP ('scene-check-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $proof | Out-Null
& $cli --identity | Tee-Object "$proof/cli.json"
& $cal --identity | Tee-Object "$proof/calibrator.json"
& $cli $catalog evaluate ./CatgirlsCalibrator/tests/fixtures/scene25/scene.json
$case = (Get-Content -Raw $pilot | ConvertFrom-Json).fixture
$case.draft | ConvertTo-Json -Depth 32 | Set-Content "$proof/draft.json" -Encoding utf8NoBOM
$case.request | ConvertTo-Json -Depth 32 | Set-Content "$proof/request.json" -Encoding utf8NoBOM
& $cli $catalog weighted-rank "$proof/draft.json" "$proof/request.json" | Tee-Object "$proof/ranking.json"
python -B ./CatgirlsCLI/tests/check_parity.py --cli $cli --catalog $catalog --sdk $sdk --baseline $baseline --output "$proof/parity"
python -B ./CatgirlsCLI/tests/replay_weighted.py --cli $cli --catalog $catalog --sdk $sdk --pilot $pilot --output "$proof/weighted"
python -B ./CatgirlsCalibrator/tests/WeightedReplay.py $cal $pilot $catalog "$sdk/manifest.json" --cli $cli --output "$proof/replay.json" | Tee-Object "$proof/comparison.json"
```

For a small control, open `ranking.json`. The mirror example should report `SAT`. Portrait scores +0.75 and landscape scores −0.25. Both remain eligible. Read `ranking` for order and `candidates` for explanations. Repeat with only `alternatives` in a separate request. Both scores should become zero and landscape should sort first.

| Evidence | Passing result | When it differs |
| --- | --- | --- |
| `cli.json` and `calibrator.json` | CLI reports version 0.2.0.0 and ABI 1. Its `modulePath` points beside the executable. Compare the loaded DLL hash to `files["bin/CatgirlEngine.dll"]` in the SDK manifest. Calibrator's `catgirlEngine.sdkId` matches that manifest's `sdkId`. | Check the actual loaded path, CMake cache and staged files. Rebuild in a fresh tree against the chosen SDK. |
| Calibrator `headerSdkId` and `runtime.sdkId` | Both equal `sdkId` in `config/baseline.json` for generation 4, `authoring`, Release. | Two matching IDs can still belong to another baseline. Withhold graphics approval until both match the selected package and the viewer passes an interactive check. |
| `parity/report.json` and retained streams | Zero differences in exit status, stdout and stderr versus the captured legacy reference. | Compare the first changed case and catalog hashes. Keep the reference intact. |
| `weighted/report.json` | Ranking, sampling and rejected requests pass against the pinned pilot. | Use the matching fixture, including `rejectedInputs`. An older pilot can omit required rejection cases. |
| `replay.json` and `comparison.json` | The viewer's offline report agrees with the CLI on the pilot, including seeded ranges. The verifier checks stale revisions and mismatched catalogs. | Compare the first changed candidate's eligibility, contributions and draw. Separate a changed preference revision from a changed algorithm. |

An earlier installation passed eight weighted cases with 44 CLI comparisons and a simulated v2.75 Studio catalog report while its Calibrator build differed from its selected Pixie baseline. Those observations illustrate the independence of these checks. Run them again on the public build before claiming acceptance.

## Release and recovery

For Studio branding changes, run `.\iris.cmd assets catgirls-studio --root "$tree"` from current IRIS with the parent of `CatgirlsWorkspace` as `$tree`. The [VDR check](VDR.md#verify-the-receivers) identifies the ICO selected by the application project. After publishing, inspect the executable and the main, batch and image windows. The graph SDK and character catalogs have independent revisions.

1. **Identify the change.** Keep member-only work in its repository. For a shared contract, use the root `Docs/ROADMAP.md` and `TODO.md` for scope, `FINDINGS.md` and `ISSUES.md` for observations and confirmed defects, `VALIDATION_REQUIREMENTS.md` and `VALIDATIONS.md` for criteria and runs. Record adoption and reasons in `CHANGELOG.md` and `HISTORY.md`.
2. **Qualify producers first.** A changed library needs a separately identified SDK, manifest and consumer tests. The [historical SDK promotion process](https://github.com/Sakamoto0110/CatgirlsEngine/blob/4082b5934c36126c22f2384446750b039bd86e97/packaging/README.md) requires a preserved 0.1.0.5 candidate. A fresh build alone cannot recreate that promotion history. For changed scene data, reconcile both source sets, version the package and verify graph and file hashes before updating consumers.
3. **Test packaged clients.** Check CLI parity, then Calibrator with that CLI and its own Pixie pin. Check Studio independently. Calibrator's `.github/workflows/deployment.yml` packages the Windows viewer. Studio's `.github/workflows/windows.yml` produces framework-dependent and self-contained archives and optionally a complete package with the upscaler. Verify checksums and run extracted packages with clean state. Keep visual review and any separately authorized provider tests distinct from offline results.
4. **Publish a reproducible selection.** Ensure every new member commit and package is retrievable before updating root pins. Review membership, recipe hashes, package selectors and the build script together. Rebuild from the resulting root commit in a fresh directory. Record source IDs, full digests, test outcomes and unresolved reviews. A local publish directory alone gives no evidence of a downloadable release or installed adoption.
5. **Recover as a set.** Keep the last passing root commit, its packages, binaries and pre-upgrade state. Reacquire that selection in a separate directory if necessary. Confirm identities and replay, then open copies of older state and verify favorites, image lineage and viewer preferences before switching back.

### Next decisions

The [pinned roadmap](https://github.com/Sakamoto0110/CatgirlsWorkspace/blob/5d2eb6872d4b829349e7c461cc2f17389d6fe82e/Docs/ROADMAP.md) identifies three concrete investigations. Recheck the current owner records before assigning work.

- **Studio** needs evidence that a creator can diagnose a failed request and recover successful items from a partially failed batch in an extracted package.
- **Engine CGE-TODO-005** tracks 48 cases where adding a positive general rating reduced an average. Compare contributions, resulting prompts and the unweighted control before proposing a scoring change. Test context-specific guards separately.
- **Calibrator and Engine CGE-TODO-002** need the author's interpretation of Hallway link directions. Retain the exact graph and review conditions. Use CLI parity when a proposed fix changes a shared decision.

For a downstream art discrepancy, first locate the approved prompt, image and selection. The [IRIS handoff](../Catgirls.md) explains what the workshop consumes. A changed Studio image cannot update a fitted rig, a game asset or Lumen's own Pixie dependency automatically.
