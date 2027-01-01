# How Pixie and Lumen consume an IRIS delivery

For a new installation, begin with [Pixie](Continuity/Pixie.md) or [Lumen](Continuity/Lumen.md). This chapter traces a particular installed environment, including the earlier Catgirls baseline. The [public Catgirls revision](Continuity/Catgirls.md) selects a different Calibrator package.

[IRIS overview](../README.md) · [Architecture](Architecture.md) · [Production](Production.md) · [Coordination map](../Coordination/README.md) · [Actor export format](../PixieExport.md) · [Lumen tools in IRIS](../Tools/Lumen/README.md)

**Who owns a change?** IRIS builds a character and its mapping. Lumen decides which files to include, who plays the role and how that character behaves. PixieEngine supplies the runtime that loads and animates the model. PixieEditor is a separate way to author and inspect the project. A player can run with prepared content and its runtime after all the authoring applications have closed.

This guide follows the Windows x64 handoff reviewed on 1 January 2027. Paths beginning with a repository or workspace name start under `$HOME\dev`. Within a section about a single checkout, paths start at that checkout. Recheck the named files when a package or checkout moves.

If the immediate problem is a missing model, start at [the cast and asset list](#trace-violeta-from-files-to-the-screen). For a build failure, start at [SDK selection](#resolve-the-sdk-before-rebuilding). For a package that behaves differently from the source checkout, use [the handoff checks](#choose-the-evidence-that-answers-the-question).

## Follow the dependencies

```mermaid
flowchart LR
    Lib["PixieLib"] -->|"managed NuGet"| Inspector["PixieInspector"]
    Lib -->|"native source snapshot"| Engine["PixieEngine"]
    Inspector -->|"core and ImGui view"| Editor["PixieEditor"]
    Engine -->|"SDK bindings and native session"| Editor
    Engine -->|"Calibrator SDK"| Cal["CatgirlsCalibrator"]
    Engine -->|"selected SDK"| Game["Lumen player"]
    Editor -.->|"saved authoring changes"| Content["Lumen project files"]
    Iris["IRIS workshop"] -->|"actor pair"| Content
    Iris -->|"generator and recipes"| Duty["Lumen duty uniform baker"]
    Duty -->|"prepared uniforms"| Content
    Content -->|"scene, code and assets"| Game
    Game -.->|"isolate runtime regression"| Engine
```

### The four Pixie repositories

Start at `PixieEngineWorkspace/workplace.json` for membership, `composition.json` for source commits, package digests and build order, and `recipes/solution.json` for the solution layout. Each member has its own Git history. Lumen and IRIS are separate checkouts. Directory proximity alone gives a project no role in a build.

| Owner | What the consumer actually reads | Where to trace it |
| --- | --- | --- |
| PixieLib | Native primitives and math enter the Engine as a vendored copy. The managed library reaches Inspector through NuGet at 0.2.0. | `PixieEngine/external/CMakeLists.txt`, `PixieEngine/external/pixielib/cpp/`, `PixieInspector/PixieInspector/PixieInspector.csproj` |
| PixieInspector | The core and the ImGui view supply the Editor's property UI. The default pair is 0.4.0. A local project reference requires an explicit `PixieInspectorLocalRoot` selection. | `PixieEditor/src/PixieEditor.csproj`, `PixieEditor/src/packages.lock.json` |
| PixieEngine | The native runtime owns the World, components, model loading, rendering, C API, SDK packaging and native export. An installed package carries the headers, bindings, libraries and CMake support used by consumers. | `PixieEngine/cmake/sdk/`, `PixieEngine/docs/handbook/`, `PixieEngine/docs/game-export.md` |
| PixieEditor | A .NET 10 host loads a native session. Inspector fields reach the component through descriptors and the C API. The Editor owns scene authoring and project selection. The Engine owns runtime data. | `PixieEditor/docs/architecture.md`, `PixieEditor/eng/EngineSdk.props`, `PixieEditor/docs/native-toolchains.md` |

**Why two arrows can appear to point in opposite directions.** The native PixieLib target in the *workspace* takes GLM headers from `PixieEngine/external/glm`. That explains the Engine prerequisite in the workspace recipe. The *Engine product* compiles its own saved PixieLib copy. Editing the sibling PixieLib repository leaves that copy unchanged. Likewise, having Inspector sources in the solution does not select them in the Editor. Inspect the actual package lock or local build properties before debugging an edit that appears to have had no effect.

## Resolve the SDK before rebuilding

A **source pin** selects a Git revision. A **package pin** identifies a particular manifest by path and digest. A **selector** states what a consumer needs. A **resolved package** is the directory the build or running Editor actually used. Record these separately. The suffixes below abbreviate the SDK ID and the SHA-256 of the root `sdk.json`. Compare full values in the files.

| Consumer | Selection and package observed | Adoption check |
| --- | --- | --- |
| CatgirlsCalibrator, installed reference | `CatgirlsWorkspace/CatgirlsCalibrator/config/baseline.json` at the earlier revision selects generation 4, public `authoring/Release`. The package is under `CatgirlsWorkspace/SDKs/PixieEngine/0.6.0.0/4b08aa27-8388b311`. | Match the SDK ID and catalog digest to the baseline and workspace pin. This provides the Explorer's graphics. Its graph DLL and staged CLI come from the [Catgirls side](Catgirls.md). The new public composition selects `1db5853b-2024e298`. |
| Lumen public build | At `65123c7` the public wrapper in `cmake/public` selects `0.8.0.0/e776cafb-9e637e1e` via its own `.pixie-code/sdk.json`. | `tools/Build-Public.ps1` builds the public player with the development channel disabled. Add `-Export` for the staged Shipping route. The root project's selector below remains separate. |
| PixieEditor build | `PixieEngineWorkspace/composition.json` pins `SDKs/public/0.6.0.0/1db5853b-2024e298`. `PixieEditor/global.json` requires .NET SDK 10.0.403 with roll-forward disabled. | `eng/EngineSdk.props` checks the catalog, bindings, native metadata and header. Record the running Editor's selected project SDK separately. The two 0.6.0.0 packages have different identities. |
| Lumen development | `Lumen/.pixie-code/sdk.json` requests `pixie.project/3`, `local-development`, Windows x64. The observed SDK is under `PixieEngineWorkspace/SDKs/internal/0.8.0.0/02eb730c-a13127e0`. | Match the full SDK ID, profile, platform, compiler and CPU requirements. A private development Editor can open this project with its matching SDK. The public Editor cannot load this private selection. |
| Lumen Shipping | Resolve a compatible public `authoring` requirement and its paired `shipping/Release` exporter in an isolated project copy. | Check the selected root's `features.pairedExport`, `tools.exporter`, tool identity and runtime. None of the preceding rows chooses a Shipping package for this release. |

### Inspect the current selection without building

Run from PowerShell 7. The commands read files and Git revisions. They do not fetch packages or launch a player.

```powershell
$pixie = "$HOME/dev/PixieEngineWorkspace"
$lumen = "$HOME/dev/Lumen"
$composition = Get-Content -Raw "$pixie/composition.json" | ConvertFrom-Json
foreach ($member in $composition.sources) {
    $head = git -C "$pixie/$($member.folder)" rev-parse HEAD
    [pscustomobject]@{
        Member = $member.id
        Pinned = $member.commit
        Actual = $head
        Matches = $head -eq $member.commit
    } | Format-List
}
foreach ($pin in $composition.packages) {
    $path = Join-Path $pixie $pin.manifest
    $catalog = Get-Content -Raw $path | ConvertFrom-Json
    [pscustomobject]@{
        Consumer = $pin.consumer
        SdkId = $catalog.sdkId
        CatalogMatches = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -eq $pin.sha256
    } | Format-List
}
Get-Content -Raw "$lumen/.pixie-code/sdk.json"
$cache = "$lumen/build/lumen/CMakeCache.txt"
if (Test-Path -LiteralPath $cache) {
    Select-String -LiteralPath $cache -Pattern '^(PIXIE_SDK_ROOT|LUMEN_RESOLVED_SDK_ROOT):'
}
```

An absent cache means this checkout has no recorded Release selection there. A matching HEAD can still have local edits. Check `git status --short` inside the relevant member. The [IRIS checks](../Coordination/README.md) compare package pins and selector IDs. They do not inspect the active Editor process or qualify the game.

### Compare the selected package with its consumer

Continue in the same PowerShell session. This reads the Calibrator baseline and searches the preset's default Lumen store. If you overrode that store, set `$store` to its actual location. An explicit SDK root bypasses discovery. In that case compare its catalog directly with the project requirement and cache.

```powershell
$cats = "$HOME/dev/CatgirlsWorkspace"
$baseline = Get-Content -Raw "$cats/CatgirlsCalibrator/config/baseline.json" | ConvertFrom-Json
$calFile = "$cats/SDKs/PixieEngine/0.6.0.0/4b08aa27-8388b311/sdk.json"
$calSdk = Get-Content -Raw $calFile | ConvertFrom-Json
[pscustomobject]@{
    CalibratorIdMatches = $calSdk.sdkId -eq $baseline.sdkId
    CalibratorHashMatches = (Get-FileHash -LiteralPath $calFile).Hash -eq $baseline.catalogSha256
} | Format-List

$requirement = Get-Content -Raw "$lumen/.pixie-code/sdk.json" | ConvertFrom-Json
$store = "$pixie/SDKs/internal"
$prefix = $requirement.sdkId.Substring(0, 8)
$candidates = @(Get-ChildItem -Path "$store/*/$prefix-*/sdk.json" -File | Where-Object {
    $entry = Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json
    $entry.sdkId -ceq $requirement.sdkId -and $entry.distributionClass -ceq 'local-private'
})
$candidates.Count
$candidates.FullName
```

Expect two true comparisons and one discovery match for the documented layout. The Calibrator path above is a snapshot. If it changes, read the current `CatgirlsWorkspace/composition.json` before evaluating the result. A matching manifest alone cannot prove that every runtime file is intact or that a project will load.

### From SDK to running Editor

For Inspector integration, `PixieEditor/src/PixieEditor.csproj` rejects a simultaneous `PixieInspectorLocalRoot` and `PixieInspectorPackageVersion`. A local Inspector root is for development only. Clear it for publication, disable `PixieDevelopmentTools` and allow the publish operation to build the Editor. The target also rejects `NoBuild=true`.

A build of the Editor uses the binding source and native metadata from its build SDK. The supported entry point is `PixieEditor/eng/build.ps1`, with `-SdkRoot`, `-CatalogSha256` and `-Locked`. Use the approved catalog hash in the workspace pin. Supplying a hash computed from an unreviewed download would only prove that the same download was read twice.

At launch, the Editor selects a project SDK. When opening a saved project, a native session combines project state, scene data and the optional code module into a candidate World. After the session publishes that World, the Editor rebuilds its object and component bindings. If a property appears correct only until reopening, inspect saved scene data and the selection first. If it fails after a reload, trace the binding revision and component handles in `PixieEditor/docs/architecture.md`. Finally compare against the standalone player. A property change visible in the viewport alone cannot establish persistence or export.

### When trying another SDK

1. Keep the working package installed. The `lumen` and `lumen-debug` presets in `Lumen/CMakePresets.json` use Ninja and the workspace MSVC 19.52.37029 toolchain. A package override does not supply the toolchain. Check the Windows SDK, AVX2, F16C and FMA requirements in the Lumen handoff and selector.
2. Without an override, `Lumen/cmake/DevOpsSdk.cmake` narrows the search by prefix and requires one exact SDK ID with distribution class `local-private`. For a deliberate trial use an absolute `PIXIE_SDK_ROOT` in a dedicated shell. Automatic discovery can leave that override empty. Read `LUMEN_RESOLVED_SDK_ROOT` in each cache.
3. Follow **Test a new engine SDK** in `Lumen/README.md`. A fresh configure and build replace local outputs. Compare `build/lumen/candidate-sdk.json` and `build/lumen-debug/candidate-sdk.json` with the tracked requirement. Test both players and the intended exports before updating the selector and development Editor selection together.
4. For a rejected trial, close the override shell and configure both presets afresh against the retained selection. Recheck the resolved paths. Keep candidate logs with the trial.

## Trace Violeta from files to the screen

**Installation, inclusion and casting are independent decisions.** For example, an extra actor can pass the archive verifier and enter the package while Violeta continues to play the lead.

| Step | Evidence in Lumen | What to check |
| --- | --- | --- |
| 1. Install the pair | `assets/npcs/violeta-api/gameplay.glb` and `gameplay.json` | Verify the [IRIS transport archive](../PixieExport.md) first. Keep the GLB and mapping from the same revision. The editable study and the ZIP stay outside the runtime asset list. |
| 2. Include it | `CMakeLists.txt` → `cmake/IrisActors.cmake` → `pixie_game` | Violeta is listed by default. `LUMEN_IRIS_ACTORS` adds IDs. The helper validates each ID, both files, schema `iris-pixie/1`, model path and GLB digest. Inspect `build/lumen/pixie-export/Release/Lumen.json` after configuring. |
| 3. Assign roles | `src/BridgePlayer.hpp`, `src/IrisStage.cpp` | `defaultPlayer` is Violeta. Iris uses the legacy `assets/npcs/iris-gameplay/Iris-gameplay.*` pair. The separate depth model is a reference. A pre-workshop development project can select Iris when her model exists and **both** Violeta files are absent. Shipping has no such fallback. |
| 4. Bind behavior | `src/IrisStage.cpp`, `src/IrisLocomotion.hpp`, `src/CrewUniform.hpp` | Check the selected profile, eye height, named joints, gesture mask and clips. The district can attach separate duty meshes. Use **F6** there to distinguish a duty uniform from Violeta's original blazer. Check gaze, a planted turn, a wave, sitting and the mirror. |
| 5. Verify the project | `Lumen.pixie` → `scenes/main.scene` → `src/LumenScenes.hpp` and `src/LumenProject.cpp` | The project selects its start scene. Named scopes share an active World. Lumen owns game input, the simulation and actor placement. Compare the same route in the standalone player and exported copy. |

**Two different workshop paths.** The game-owned `assets/crew_district/duty.py` takes the `Procedural-01` root for generator modules and recipes. Running it replaces `models/crew/duty.glb` or `duty-iris.glb`. The optional optimized development export takes `Procedural-01/optimization` instead. Its `--workshop` and `--play` options require `stage.py` and local `release/play` variants. A source checkout alone lacks those generated variants. Use the [workshop guide](../Tools/Procedural-01/README.md) and [geometry report](../Geometry.md) to reconstruct the inputs.

The original Iris rig flows from `assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb` through Lumen's `tools/iris/build.py`. Four short-hair variants are retained in the asset list. The long-hair study is excluded. Lumen owns the integrated tools. The [IRIS snapshot](../Tools/Lumen/README.md) and the workshop's adapted motion routines have independent histories. Compare revisions before carrying fixes across. The 2D prototype code in Lumen's `third_party/` is also a snapshot. Building the game uses the included source.

**Legacy fallback applies at runtime.** The current `CMakeLists.txt` always passes `violeta-api` to `iris_append_actors`. The helper stops configuration if either file is missing. Removing Violeta to exercise the legacy behavior would break a fresh build. Use an existing development player with a pre-workshop project for that specific check.

### Walk the actor in an existing build

Use a local bundle approved for interactive use. Set the working directory to the folder containing `Lumen.exe`. The player can locate its project beside the executable while some game content still resolves from the working directory. Start on foot and close any active desk or menu before testing these controls.

1. In the crew district, stay in third person (press **X** only if needed) and use **F6** to alternate the duty suit and blazer. Check both shoulders and the hem. If only the duty version fails, inspect `models/crew/duty.glb` and the joint binding in `src/CrewUniform.hpp` before rebuilding the base actor. Iris has her own `duty-iris.glb`.
2. Turn slowly while standing. A small glance moves the head and eyes. A sustained turn of about 40 degrees should bring the feet around on a compatible rig. Check foot contact during the first step. In a development capture compare `advancedTurn`, `turnClip`, `leftSlipMm` and `rightSlipMm` from `src/IrisCapture.hpp`. Record values alongside the observed pose.
3. Approach the tall mirror beside the aft entry door's orange mark. Press **L** to wave and sidestep. Compare the reflection and the direct view in both camera modes. Check the face and fabric. Press **E** at a seat and check the contact with the chair, then stand again.
4. Record the visible cast and, where available, the captured `playerId`, `playerModel` and `playerMapping`. For the default handoff expect `violeta-api` and its gameplay pair. If the cast differs, inspect the working directory, the two Violeta files and the selected project before changing the C++ role. A shipping run needs its own observation.

## Choose the evidence that answers the question

Run the asset checks from the Lumen root. An IRIS plan can find an installed CMake by absolute path even if your shell cannot resolve `cmake`. Check `Get-Command cmake`. On the reference machine the Release cache's `CMAKE_COMMAND` points to the workspace toolchain. In that layout, use the following read-only checks in PowerShell.

```powershell
Set-Location "$HOME/dev/Lumen"
$cmake = "$HOME/dev/PixieEngineWorkspace/PixieEngine/.local/msvc-14.52.37029/tools/CMake/bin/cmake.exe"
& $cmake -P tests/RuntimeAssets.cmake
if ($LASTEXITCODE) { throw 'Review the runtime input set' }
$product = 'build/lumen/pixie-export/Release/Lumen.json'
if (Test-Path -LiteralPath $product) {
    python -B tools/check_handoff.py --product $product --reference tests/runtime-assets.json --list
    if ($LASTEXITCODE) { throw 'Review the configured asset set' }
} else {
    Write-Warning 'Release descriptor absent. Only the source asset check ran.'
}
```

On 2027-01-01 the first check verified 58 runtime inputs and both mappings. The existing Release descriptor contained 58 assets with zero additions or omissions. All 392 development inputs passed inspection. These counts identify that revision. Inspect any differences against the intended change before accepting a new baseline. Reconfigure after asset declaration changes so that a previous descriptor cannot stand in for the new build.

| Question | Procedure and scope |
| --- | --- |
| Is the checkout complete? | From Lumen, `cmake -P tests/RuntimeAssets.cmake` checks the committed asset list, notices, file signatures and actor inputs. A Git LFS pointer is insufficient. For independent simulation and content checks, see `docs/PROJECTS.md`. |
| Did configuration include the intended assets? | From Lumen after a default Release configure, run `python -B tools/check_handoff.py --product build/lumen/pixie-export/Release/Lumen.json --reference tests/runtime-assets.json --list`. Exit 1 means review changes or omissions. Exit 2 means the check could not run. Use the reviewed custom list for an intentional extra cast. |
| Does the private bundle contain the intended bytes? | `tools/crew_export.py` uses the local Release cache and Pixie test-build exporter. Creating a bundle writes to a new directory under `build/`. For an existing one, run `python -B tools/crew_export.py --verify "$bundle"` from Lumen. This checks `pixie-test-build.json`, membership, notices, sizes and hashes. Compare retained actors to source with `cmake "-DLUMEN_PACKAGE=$bundle" -P tests/IrisPackagingTests.cmake` on the original-detail package. |
| Does gameplay work? | Repeat the actor route and the separate desk walkthrough from `Lumen/docs/HANDOFF.md` in the exported folder. `python -B tools/iris-acceptance/run.py --plan` only describes routes. Mock tests exercise the driver. Live DevOps runs use the private SDK and PixieMcp. Native Shipping checks use `tools/iris-acceptance/shipping.py`. Record build, actor IDs, renderer, controls, screenshots and observations separately from performance. |
| Is a Shipping build ready for review? | Follow `PixieEngine/docs/game-export.md` with the selected public package. From PowerShell, `& "$publicSdk/tools/export/Release/pixie-export.exe" --sdk "$publicSdk" --identity` reports the pair. Export the isolated saved project into a fresh folder outside it. Verify with the same tool, SDK and work directory's `export-manifest.json`. Launch from the output with source assets unavailable. Publishing remains a separate decision. |

For the bundle checks, set `$bundle` to the absolute directory containing the existing `Lumen.exe` and `pixie-test-build.json`. For the public exporter, set `$publicSdk` to the selected public package root containing `sdk.json`. The development manifest travels in its bundle. Keep the native Shipping exporter's work manifest in the work directory. It records source paths and lets the matching exporter verify the payload with `--verify`. A source plan and a delivered package serve different audiences.

**Focused native tests.** For an existing configured Lumen build, inspect `ctest --preset lumen -N` from the game root with the matching CTest on PATH. Look for `LumenIrisPackaging`, `LumenCrewUniform`, `LumenIrisModel`, `LumenIrisVariants`, `LumenIrisMotion`, `LumenIrisLocomotion` and `LumenVioletaLocomotion`. Listing them establishes discovery only. After a requested build, use `--no-tests=error` and record the names and count of tests actually run. The two locomotion cases exercise distinct profiles.

**A Release preset can still be private.** The `lumen` preset selects `local-development/Release`. Public code export builds a separate `shipping/Release` player with the development channel disabled. In `src/CdcDisplays.cpp`, development asset resolution can fall back to the build checkout. Windows Shipping resolves relative to the executable. If a model appears only on the developer's machine, compare the declared asset list with the package and test the delivered folder before changing the renderer.

**Recorded limit.** The 1 January 2027 entry in `Lumen/docs/VALIDATIONS.md` records a successful exported walkthrough and a separate full Release run with 25 of 26 checks passing. Consult the latest record before citing that result. An Editor session, hardware benchmark and Shipping acceptance each need their own evidence.

### Diagnose a missing or stale delivery

| Symptom | First discriminating check | Next owner |
| --- | --- | --- |
| The game builds but the exporter says the SDK is missing. | Read the Release cache. `tools/crew_export.py` checks the checkout root, Release configuration and resolved SDK directory. An older cache may contain only an empty override. Reconfigure the correct preset after confirming the toolchain. | Lumen build owner |
| Several packages match, or the Editor refuses a project that builds. | Compare full IDs, distribution class and project profile. Check the Editor's selected SDK as well as the SDK used to build the Editor. | Consumer selecting the package, then PixieEditor if a compatible selection is rejected |
| A check passes with fewer models or tests than expected. | Compare the reviewed baseline to the generated Release declaration. `CMakeLists.txt` discovers several models by directory scan and conditionally includes district targets. Check `src/TitanCdcBindings.hpp` and Git LFS hydration. | Lumen content and build owner |
| A detailed bundle passes but the Play variant differs in hashes. | The optimizer deliberately replaces three GLBs and Violeta's mapping. Use `Procedural-01/optimization/stage.py` with `--base`, `--variants` and `--verify` for that derivative. It checks the original hashes against `stats.json` and preserves the Iris mapping's original rig provenance. | IRIS geometry producer, then Lumen's bundle verifier |
| Correct files load but deformation differs across players. | Reproduce with the same GLB, mapping, camera, SDK ID and profile. Compare the [offline rig tests](../Tools/Lumen/README.md) with the first differing native pose. If only the Editor differs, include the saved scene and the Editor's selected SDK. | Lumen for game binding, PixieEngine for a reproducible loader or animation difference, PixieEditor for a session-only difference |

When a defect crosses repositories, send the owning maintainer the source revision, full SDK identity and catalog digest, profile, configuration, actor IDs, smallest reproducing step, expected and observed behavior, and the first environment where the failure appears. Keep local logs and captures in the producing project. Recheck the consuming game after the producer fixes the defect.
