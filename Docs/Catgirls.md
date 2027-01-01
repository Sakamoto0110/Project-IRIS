# From Catgirls to IRIS

**Which revision is this?** This integration trace uses the earlier `68a6b8f` workspace with Pixie `4b08aa27`. For a new installation use the [public Catgirls continuity guide](Continuity/Catgirls.md) at `5d2eb68`. Its Calibrator selects `1db5853b`. Always compare the executable to its own checkout and graph package. Matching the other workspace's Pixie ID by coincidence cannot establish a successful migration.

[IRIS overview](../README.md) · [Architecture](Architecture.md) · [Production](Production.md) · [Pixie and Lumen](Pixie-Lumen.md)

A character starts as a set of choices in Studio. Three different products can come out of those choices. A writer can copy the prompt, an illustrator can approve an image, and a workshop artist can use selected colors, garments and artwork to fit a rig. Only the last route can deliver a playable actor to Lumen. Each transition requires a separate decision.

| If you need to… | Start with |
| --- | --- |
| Reproduce a checkout, select a dependency or understand a build | [Workspace and package selection](#workspace-and-package-selection) |
| Explain a prompt or recover a saved image | [Studio and the two catalogs](#studio-and-the-two-catalogs) |
| Explain a scene decision or investigate an SDK mismatch | [Replay and runtime identity](#replay-and-runtime-identity) |
| Carry a design into IRIS, fit a pilot or trace a game asset | [The four IRIS handoffs](#the-four-iris-handoffs) |

## Workspace and package selection

The Catgirls workspace has five Git histories. Paths in this section are relative to `$HOME\dev\CatgirlsWorkspace`. The [IRIS repository](../README.md) and `$HOME\dev\PixieEngineWorkspace` are siblings of that root.

| Owner | What it supplies | Who needs it |
| --- | --- | --- |
| CatgirlsWorkspace | `workplace.json` names the members. `composition.json` selects commits and package hashes. `recipes/solution.json` describes targets, build order and package locations. | Maintainers assembling or verifying the four checkouts |
| CatgirlsEngine | The C++ implementation, public C interface in `include/CatgirlEngine/CatgirlEngine.h` and packaging scripts | Studio, CLI and Calibrator consume the published **CatgirlEngine** SDK. The product name is singular. |
| CatgirlsStudio | The WPF workbench, catalog sources, selection rules, prompts, favorites and image library | Creators, the frozen scene dataset and the IRIS tools below |
| CatgirlsCLI | `catgirl-scene25.exe` accepts files and prints the native scene result as JSON | Automated replay and the staged Calibrator command-line tool |
| CatgirlsCalibrator | A native 3D graph inspector, also called Explorer. It normalizes its source copies, displays provenance and reviews rankings. | Maintainers who need to explain a rule, inspect graph connections or compare consumers |

```mermaid
flowchart LR
    E[CatgirlsEngine] -->|C ABI| S[CatgirlsStudio]
    E -->|C ABI| C[CatgirlsCLI]
    E -->|C ABI| G[CatgirlsCalibrator]
    C -->|Staged command| G
    P[PixieEngine] -->|Rendering SDK| G
    F[Frozen Studio scene files] -->|Matching copies| G
    F -->|Packaged scene graph| S
    S -->|Selected rows and artwork| W[IRIS workshop]
    S -->|Image and selection records| I[IRIS isolation]
    I -->|Reviewed cohorts| B[IRIS body fitting]
    W -->|Generator and rig| B
    W -->|Gameplay export| L[Lumen]
```

Studio calls the native library directly. It can run with the CLI and Calibrator closed. Calibrator links the same graph library and uses Pixie to draw its own viewer. The staged CLI provides another client for comparison. Calibrator does not generate or measure character bodies.

### Identify the selected version

At CatgirlsWorkspace revision `68a6b8f`, the selected member commits are Engine `c324b75`, CLI `8316971`, Studio `9e8c36c` and Calibrator `d801f5e`. Treat these prefixes as a historical reference. Read the full IDs from the composition in the checkout being diagnosed.

From the workspace root, this PowerShell inspection reads each member separately and compares the SHA-256 of each package manifest to the workspace pin. A missing checkout or package needs provisioning first.

```powershell
Set-Location "$HOME\dev\CatgirlsWorkspace"
$plan = Get-Content -Raw ./composition.json | ConvertFrom-Json
git status --short --branch
foreach ($member in $plan.sources) {
    $dir = $member.folder
    if (!(Test-Path "$dir/.git")) {
        Write-Warning "Missing checkout $dir"
        continue
    }
    $head = git -C $dir rev-parse HEAD
    "$dir  selected=$($member.commit)  actual=$head"
    git -C $dir status --short --branch
}
foreach ($pkg in $plan.packages) {
    $ok = (Test-Path -LiteralPath $pkg.manifest -PathType Leaf) -and
          ((Get-FileHash -LiteralPath $pkg.manifest -Algorithm SHA256).Hash -eq $pkg.sha256)
    "$($pkg.consumer)  $($pkg.manifest)  match=$ok"
}
```

Expect four matching commits and five matching package rows. Review uncommitted edits even when every HEAD matches. Use `git -C CatgirlsStudio worktree list` or the equivalent member command before editing. Preserve other branches and ongoing work.

On a fresh root clone, `.\Bootstrap.ps1` defaults to inspection in PowerShell 7.5+. The workspace README covers acquisition, preview, preparation and rollback. Provision SDKs separately. For an installed workspace, follow the activation lookup in its local `.governance/README.md`. Keep those records outside IRIS.

| Package selected at this revision | Verify at the consumer |
| --- | --- |
| `SDKs/CatgirlEngine/0.2.0.0/manifest.json` | Windows x64 Release, ABI 1, SDK ID beginning `sha256:dd1cc395` and the hash of `bin/CatgirlEngine.dll`. This one manifest accounts for three rows. |
| `SDKs/CatgirlEngine/catalogs/2.5.2/manifest.json` | Studio's scene reference begins `sha256:a910cbc6`. The graph hash begins `f78e0f59`. Compare the four input hashes independently. |
| `SDKs/PixieEngine/0.6.0.0/4b08aa27-8388b311/sdk.json` | Calibrator selects generation 4, `authoring`, `Release` in `CatgirlsCalibrator/config/baseline.json`. The directory suffix contains prefixes of the SDK ID and the hash of `sdk.json`. |

Building an Engine target leaves already installed packages and running clients unchanged. For a new baseline, validate the candidate using `CatgirlsEngine/packaging/README.md`, review the composition and consumer pins, then rebuild and independently check the affected clients. For the standalone Calibrator build, install the matching CLI at `CatgirlsCLI/build/weighted/bin` first. The workspace recipe instead passes its integrated CLI output through `CATGIRL_SCENE_CLI`. Check the actual CMake cache when diagnosing a missing executable.

## Studio and the two catalogs

**The workbench catalog describes the editable character.** At the selected Studio commit, the desktop opens Iris in v2.75 and can also load v1, v2 and v2.5. `CatgirlsStudio/src/CatgirlsStudio.Core/CatalogParts.cs` assembles the v2.5 base from `data/catalogs/2.5`. `CatalogExpansion.cs` applies the v2.75 sources. Presentation controls character fields. The wardrobe pool controls which garments and accessories are available. Species is a separate choice. Restore the profile before interpreting IDs. A v2.75 selection without the profile falls back to the v2.5 base. A newer edition visible in a local working tree needs its own revision and tests before it becomes part of this baseline.

**The scene catalog describes a graph for evaluating drafts.** Studio freezes `catalog.json`, `outfits.json` and `prefabs.json` under `data/scenes/2.5/`, plus `data/scene25.json`. Calibrator keeps corresponding copies under `data/source/` and `data/scene25.json`. Its build generates a scene dataset from those copies. The Engine package supplies Studio with the prebuilt graph and scene manifest. Editing a workbench garment leaves this graph unchanged.

The selected `CatgirlsEngine/packaging/package_catalog.py` still reads all four Studio files directly under `data/`. For onboarding use the provisioned 2.5.2 package. Before regenerating it, reconcile the packager with the composition's `consumerInputs`, compare the bytes in both products against the scene manifest and review Studio's pinned graph constants. Replacing the frozen files with editable catalog data would invalidate replay.

This read-only check from the workspace root uses the selected scene package. Expect four rows with both comparisons true and a final graph match. An input mismatch tells you which producer copy to inspect. If both copies match but the graph does not, check the packaged output and the selected manifest before editing the sources.

```powershell
Set-Location "$HOME\dev\CatgirlsWorkspace"
$plan = Get-Content -Raw ./composition.json | ConvertFrom-Json
$scene = $plan.packages | Where-Object id -eq 'scene-catalog'
$manifest = Get-Content -Raw $scene.manifest | ConvertFrom-Json
foreach ($entry in $manifest.files.psobject.Properties) {
    $name = $entry.Name
    if ($name -eq 'scene25.json') {
        $source = "data/$name"
        $copy = $source
    } else {
        $source = $scene.consumerInputs.$name
        $copy = "data/source/$name"
    }
    [pscustomobject]@{
        File = $name
        Studio = (Get-FileHash -LiteralPath "CatgirlsStudio/$source").Hash -eq $entry.Value
        Calibrator = (Get-FileHash -LiteralPath "CatgirlsCalibrator/$copy").Hash -eq $entry.Value
    }
}
$file = Join-Path (Split-Path $scene.manifest) 'graph.json'
"Graph match = $((Get-FileHash -LiteralPath $file).Hash -eq $manifest.graphSha256)"
```

### Trace a single image

1. In `CatgirlsStudio/src`, start at `CatgirlsStudio.App/Workbench.cs` for selected IDs, locks and text. `CatgirlsStudio.Core/OutfitEngine.cs` resolves layers and applicable properties. `PromptEngine.cs` produces the English text. A saved property can be inactive when a garment is hidden.
2. Compare the generated prompt with the submitted text. Manual edits survive later field edits until **Voltar ao gerado**. A successful catalog switch migrates compatible choices and locks, regenerates the prompt and clears the manual edit. Save a favorite before switching.
3. `CatgirlsStudio.App/Studio/Generation.cs` captures the selection and submitted prompt. Copying text and running simulation stay local. Live generation and edits can send the prompt and selected source image to a paid provider. Repeated usage on images from the same request counts once when grouped by request ID.
4. `CatgirlsStudio.App/Studio/ImageStore.cs` pairs the PNG with JSON under `manifests/` in the selected output or model folder. Inspect `selection`, `catalogVersion`, `prompt`, `handEdited` and `parent` where present. Keep older adjacent sidecars, originals, thumbnails and upscaled copies together. Inspect `image-output.json` in `%APPDATA%\CatgirlStudio-2.5` for current and previous library locations. The default library is its `images` child. An explicit `--out` selects a separate location for that run.

From an extracted Studio distribution, this offscreen test uses a fresh temporary directory, simulated responses and a new report. Check exit code zero and `success` equal to `true`. For manual inspection, use another fresh directory and launch with only `--simulate`, `--data` and `--out` in a visible window.

```powershell
$run = Join-Path $env:TEMP ("studio-check-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $run | Out-Null
$process = Start-Process -FilePath .\CatgirlsStudio.exe -Wait -PassThru -WindowStyle Hidden -ArgumentList @(
    '--simulate', '--data', "`"$run\state`"", '--out', "`"$run\images`"",
    '--catalog-report', "`"$run\catalog.json`""
)
$process.ExitCode
(Get-Content -Raw "$run\catalog.json" | ConvertFrom-Json).success
```

If Studio rejects the package, inspect `CatgirlsStudio.Engine/CatgirlsStudio.Engine.csproj` and `PackagedCatgirlEngine.cs`. The assembly embeds the DLL, SDK manifest, graph and scene manifest. The loader checks source hashes, graph identity and the extracted runtime. Use `--catgirl-engine-report` in place of `--catalog-report` with a fresh path to inspect the loaded identity. Republish Studio after changing embedded resources. Replacing a loose DLL beside the application cannot update those resources.

## Replay and runtime identity

Use this path when an option appears unavailable, a rank looks wrong or a graphics build claims the correct version but behaves differently.

### 1. Inspect the binaries that will actually run

The following commands read the two installed executables and package selectors. Use PowerShell from the Catgirls workspace root. Adjust the first two paths to the specific builds under investigation. Read both identity reports before interpreting a replay.

```powershell
Set-Location "$HOME\dev\CatgirlsWorkspace"
$cli = './CatgirlsCLI/build/weighted/bin/catgirl-scene25.exe'
$cal = './CatgirlsCalibrator/build/build/explorer/CatgirlsCalibrator.exe'
$base = Get-Content -Raw ./CatgirlsCalibrator/config/baseline.json | ConvertFrom-Json
$engine = './SDKs/CatgirlEngine/0.2.0.0/manifest.json'
$graph = Get-Content -Raw $engine | ConvertFrom-Json
$ci = & $cli --identity | ConvertFrom-Json
if ($LASTEXITCODE -or !$ci.modulePath) { throw 'CLI identity unavailable' }
$gi = & $cal --identity | ConvertFrom-Json
if ($LASTEXITCODE -or !$gi.catgirlEngine.path) { throw 'Calibrator identity unavailable' }
$expected = $graph.files.($graph.runtime)
[pscustomobject]@{
    CliDll = $ci.modulePath
    CliMatches = ($ci.version -eq $graph.version -and $ci.abiVersion -eq $graph.abiVersion -and
        (Get-FileHash -LiteralPath $ci.modulePath).Hash -eq $expected)
    CalibratorDll = $gi.catgirlEngine.path
    CalibratorMatches = ($gi.catgirlEngine.sdkId -eq $graph.sdkId -and
        $gi.catgirlEngine.abiVersion -eq $graph.abiVersion -and $gi.catgirlEngine.sha256 -eq $expected)
    PixieSelected = $base.sdkId
    PixieHeaders = $gi.headerSdkId
    PixieLoaded = $gi.runtime.sdkId
    PixieMatches = ($gi.headerSdkId -eq $base.sdkId -and $gi.runtime.sdkId -eq $base.sdkId)
} | Format-List
```

This example uses the independent CLI build. To verify the copy staged for Calibrator, repeat the block with `$cli = './CatgirlsCalibrator/build/build/Release/catgirl-scene25.exe'`. Keep that value for the replay below. In this layout the staged CLI loads `Release/CatgirlEngine.dll` and the viewer loads `explorer/CatgirlEngine.dll`. Check both even when the executables came from one build tree.

Both graph checks and the Pixie check must be true to report the intended combination. The [IRIS environment check](../Coordination/iris.py) compares the selectors and package manifests on disk. It cannot identify the DLLs loaded by an existing executable.

**Example from 2027-01-01.** The primary build above and `CatgirlsCalibrator/out/Release-software/CatgirlsCalibrator.exe` both reported Pixie headers and runtime beginning `1db5853b`. The baseline, workspace package and local preset selected `4b08aa27`. The primary graph DLL and CLI DLL matched CatgirlEngine. Thus a graph comparison was useful, but those builds could not qualify the selected graphics SDK. Recheck after any rebuild. An old migration report can accurately describe its original environment while disagreeing with today's selector.

If they differ, preserve the full reports and the executable paths. Check the selected preset, `PIXIE_SDK_ROOT`, `PIXIE_SDK_PROFILE`, `CATGIRL_ENGINE_SDK_ROOT` and `CATGIRL_SCENE_CLI` in the active CMake configuration. Reproduce in a fresh build directory with the selected SDK, the matching CLI and the consumer's build instructions. Re-run identity, then replay, then the viewer smoke test. Keep the old bundle intact until replacement succeeds. Preserve `runtime25/` beside the app, custom links and the separate connection preferences. Changing a pin to silence a mismatch would change the requested baseline.

### 2. Compare the decisions

With the variables above, run this from the same directory with Python 3.11+ and assertions enabled. The verifier creates a temporary directory under the current directory and removes it after the run. It prints the summary to stdout. To retain the detailed Calibrator report, pass `--output` with a fresh local filename in an existing evidence directory.

```powershell
$pilot = './CatgirlsCalibrator/tests/fixtures/weighted-pilot.json'
$catalog = './SDKs/CatgirlEngine/catalogs/2.5.2'
python -B ./CatgirlsCalibrator/tests/WeightedReplay.py $cal $pilot $catalog $engine --cli $cli
if ($LASTEXITCODE) { throw 'Weighted replay failed' }
```

Expect `status` equal to `passed`. The verifier checks the executable and graph identities, fixture and graph hashes, rankings, seeded draws and rejection of stale requests. For the mirror example, portrait gains 0.75 and landscape loses 0.25. Both remain eligible. Inspect `ranking` for order and `candidates` for explanations. The CLI can return exit code zero for `SAT`, `UNSAT` or `UNKNOWN`. Only the first confirms a feasible choice. An unresolved domain produces no draws.

If the two clients disagree, compare the exact draft, `catalogRef`, alternatives, preference revision, locks, mode and ordered seeds. Studio's workbench dice make a sequence of choices. A weighted scene request ranks an explicit set of alternatives in one operation. Comparing those as identical trials would give misleading results.

In Calibrator use **Inspect → Show source details** for canonical IDs. **Calibrate** needs a scene input. Launch with `--weighted-pilot` and the pilot file to inspect a recorded rank, or use `--connections-draft` with a current draft and `--connection-preferences` with a separate local preferences file. Preview the preference before saving. A manual graph annotation alone has no scoring effect. See `CatgirlsCalibrator/docs/connection-review.md` for removal and reload.

## The four IRIS handoffs

These paths are relative to IRIS. See the [production guide](Production.md) for the complete delivery sequence.

### 1. Workbench choices to the character workshop

[The importer](../Tools/Procedural-01/catalog.py) reads selected rows in five Studio files. Its [snapshot](../Tools/Procedural-01/recipes/catalog-source.json) stores source file hashes and the exact choices needed by the workshop. The workshop normally reads that snapshot offline. It does not poll Studio. For example, the procedural Violeta recipe selects a blazer, striped stockings and loafers. The reversed stocking colors are a deliberate workshop override recorded in the trace.

From the IRIS workshop, compare the snapshot to the local Studio catalog without writing either. This reads only authored catalog files. Substitute your IRIS checkout path when needed.

```powershell
Set-Location "$HOME\dev\Project-IRIS\Tools\Procedural-01"
@'
import json
import catalog
saved = json.loads(catalog.COPY.read_text(encoding="utf-8"))
local = catalog.extract(catalog.SOURCE)
for key in ("sourceSHA256", "rows"):
    print(key, [k for k in sorted(set(saved[key]) | set(local[key]))
                if saved[key].get(k) != local[key].get(k)])
'@ | python -B -
```

Two empty lists mean identical source hashes and selected rows. A changed hash with identical rows can reflect another option in the same file. For instance, during the 2027-01-01 check, the five hashes matched Studio commit `9e8c36c`. One working copy had edits in `2.75/personagem/both.json` while all selected rows still matched. Check the source Git diff before deciding to adopt an update. Run `python -B catalog.py --refresh "$HOME/dev/CatgirlsWorkspace/CatgirlsStudio/data/catalogs"` only for an intentional snapshot change, then review the diff and run `python -B tests/workshop.py`. The test covers recipe loading and local operation without a private reference. Check regenerated actors separately.

`--refresh` writes only `recipes/catalog-source.json`. It prints a derived recipe to the console. The saved `violeta.json` and `violeta-api.json` presets keep their previous values. Review the intended recipe separately. For an approved change, inspect the trace and colors on a newly generated study before [following the files to Lumen](Production.md#6-trace-a-delivery-without-changing-the-game).

### 2. Approved artwork to a textured actor

For the fitted Violeta, the selected illustration goes through local 2× Real-ESRGAN with test-time augmentation. The [upscale helper](../Tools/Procedural-01/tools/Upscale/Program.cs) reads a Studio installation containing `CatgirlsStudio.dll` and the upscaler. It writes a derivative and provenance alongside each source. [The texture check](../Tools/Procedural-01/sunburst_source.py) requires the approved PNG digest. Re-exporting a different illustration under the same filename fails that check.

Keep the actor recipe, original art, manifest and chosen derivative. The [workshop](../Violeta.md) owns manually fitted geometry, UVs, rig and the study archive. The [Pixie exporter](../PixieExport.md) creates a separate `gameplay.glb` and `gameplay.json` pair. Lumen installs the pair under `assets/npcs/<id>/`, assigns a role and tests the resulting movement. Editing a Studio favorite cannot update an installed actor. A sleeve that clips in a valid pose belongs to the fitting review. A correct export appearing on the wrong actor belongs to Lumen's cast selection.

### 3. Studio selections to isolation and body fitting

[Isolation](../Tools/Isolation/README.md) uses the Studio catalog, its compiled Core and Engine assemblies for verification, and linked Studio sources for the image clients. Check [the build inputs](../Tools/Isolation/Studio.targets) before mixing binaries and source revisions. `IRIS_STUDIO` selects a nonstandard Studio checkout. A verifier reads a selection, checks one-field changes and writes `validated.json` in the cohort's private run directory. The [organizer and gallery](../Tools/Isolation/Offline.md) create the study tree and record reviews. Keep both the run directory and the study. The run directory holds send markers and review decisions needed to explain incomplete results.

[Body fitting](../Tools/Iris-Base/README.md) expects a staged `Iris-Base/` next to `Procedural-01/`. Supply `isolation/resultados-revisados.csv` with 140 selected originals and `isolation-male/results.csv` with 182, each with its own `pilot.json`, matching originals and manifests. [Measurement](../Tools/Iris-Base/calibration/scripts/measure.py) checks profile, single-field edits, file paths, hashes and the original 1024 × 1536 transparent image. It writes `calibration/artifacts/measurements.json`. Blender uses the workshop generator and rig to fit two study models. Inspect `calibration/index.html` and `calibration/evidence/validation.json` for overlays and validation. The frontal fit estimates shape in the drawing. It cannot establish true depth, physical stature or gameplay readiness.

### 4. Historical image edits to the NPC lab

The [NPC lab](../Tools/NPC-2.8-20261229/README.md) uses the A09 masters for separate expression, contact, depth and hair studies. Its [runner](../Tools/NPC-2.8-20261229/Lab/Runner/Runner.csproj) links Studio source and accepts a local experiment file. The tracked example permits zero requests. The gallery and tests use local material. Lumen integration of illustrated dialogue remains a [separate design decision](../CharacterPresentation.md).

**Paid operations.** Studio's live mode, the NPC runner's `run` command and the isolation submission clients can incur charges. The coordination map records a decision for the operator. Standalone clients have their own checks. Never infer authorization from an old request, an available key or a positive balance. For a partial run, preserve successful originals, request records, failure files and send markers before reconciling what happened. A missing gallery thumbnail alone is insufficient reason to submit again.

## What to record before handing off

Keep the selected and actual member revisions, local change status, package manifest hashes, loaded identities, test commands and exit codes with the run evidence. Identify temporary paths before cleanup. Store original image and receipt paths in private study records. Share only the necessary sanitized observations in a repository. Record a product defect in its owning member, a cross-consumer mismatch with the workspace combination, and an IRIS handoff change in [the relationship map](../Coordination/relations.json). Keep software verification, artwork review and in-game acceptance as separate outcomes.
