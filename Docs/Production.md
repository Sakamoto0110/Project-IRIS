# How IRIS produces and delivers assets

[Project overview](../README.md) · [Architecture](Architecture.md) · [Coordination map](../Coordination/README.md) · [Character presentation](../CharacterPresentation.md)

Start with the file you need to deliver. An editable study, an illustrated reaction, a gameplay actor and a set of material maps each have a different producer. The arrows below show **file handoffs**. The operator chooses when to run each tool and when to accept an output.

```mermaid
flowchart TD
    Studio[CatgirlsStudio] -->|selected catalog rows| W[Character workshop]
    Uniform[Approved Sunburst texture] -->|fitted Violeta only| W
    Studio -->|selection and local code| I[Isolation]
    I -->|reviewed tables and originals| C[Body calibration]
    W -->|generator, rig and viewer modules| C
    C --> Studies[Editable pilots and measurements]
    W --> Study[Actor study and verified ZIP]
    Study --> Bake[Pixie export]
    Bake -->|gameplay pair| Game[Lumen project]
    Lab[NPC lab] --> Art[Illustrations and pose editor]
    Lab -->|approved depth model copied to Lumen| Companion[Lumen companion builder]
    Companion -->|historical Iris pair| Game
    Materials[Material workshop] --> Maps[Texture maps and inventory]
```

## Identify the actor first

| Name on screen or in a request | Source of truth | What to look for |
| --- | --- | --- |
| Iris, Lumen companion | [NPC depth study](../Tools/NPC-2.8-20261229/Lab/Depth/build.py) and [Lumen's builder](../Tools/Lumen/tools/iris/build.py) | The approved `Iris-depth.glb` feeds `assets/npcs/iris-gameplay/Iris-gameplay.glb` and `Iris-gameplay.json`. |
| Iris, workshop preset | [iris.json](../Tools/Procedural-01/recipes/iris.json) | A procedural actor with ID `iris`. An export goes under `assets/npcs/iris/`. Changing this recipe leaves the companion untouched. |
| Violeta | [violeta.json](../Tools/Procedural-01/recipes/violeta.json) | Procedural comparison with ID `violeta`. |
| Violeta API, reference player | [violeta-api.json](../Tools/Procedural-01/recipes/violeta-api.json) | Actor ID `violeta-api`. The name records the origin of the fitted uniform. Rebuilding from the approved texture works offline. |
| Female and male pilots | [Calibration compiler](../Tools/Iris-Base/calibration/scripts/compile.py) | Fitted studies for comparing shapes and projections. Their deliverables are the review page, editable files and measurement evidence. |

For a game issue, read the actor ID, mapping filename and model path before comparing poses or hashes. The companion and workshop exports follow different naming and metadata conventions.

## Violeta from recipe to game

### 1. Find the active library and inputs

The [launcher](../Coordination/iris.py) starts [app.py](../Tools/Procedural-01/app.py) on a random loopback port. `iris.cmd workshop` uses the existing `Pictures/Catgirls/Iris/Procedural-01/artifacts` library when present and falls back to `.local/actors`. A direct `python -B app.py` uses `artifacts` beside that script. In either case `--root` selects the **parent** of the actor folders. It does not redirect the catalog or the texture.

The [browser UI](../Tools/Procedural-01/studio/app.js) reads `GET /api/library`. A saved actor appears when its directory name matches the valid recipe ID and it contains `preview.png`, `pose.html`, `actor.glb` and `pose.blend`. Its ZIP links appear separately. The browser sends a full recipe to `POST /api/generate`, receives a 202 response and polls `GET /api/status`. The worker generates the study and then packs it. `POST /api/pixie` takes a saved ID and optional profile. Unsaved changes to the draft have no effect on that export. The busy flag serializes jobs within one server process. Avoid two writers to the same library.

Three inputs determine the fitted example.

- [recipe.py](../Tools/Procedural-01/recipe.py) checks IDs, colors, dimensions and style combinations. The fitted preset uses seed 652, a ponytail, the blazer and the graphite and purple palette. The identifier must start with a lowercase letter and contain 2–31 lowercase letters, digits or hyphens. Windows device names are reserved.
- [catalog.py](../Tools/Procedural-01/catalog.py) reads [selected Studio rows](../Tools/Procedural-01/recipes/catalog-source.json) from 2.75 and palette entries from 2.5. A Studio edit reaches this copy only after a deliberate refresh and review. The workshop can therefore reproduce its selections without loading a live Studio installation.
- [sunburst_source.py](../Tools/Procedural-01/sunburst_source.py) checks the SHA-256 of `reference/Sunburst/violeta-amethyst-up-2x-tta.png`. The launcher discovers the original study's copy. For a direct command, set `IRIS_SUNBURST` to the absolute file path or provide it in the staged workshop. The UI picks a default from file presence. A file with the wrong digest fails on use.

Refreshing the catalog updates the selection snapshot. It leaves the saved recipes and actors untouched. [Generation](../Tools/Procedural-01/generate.py) can record a custom recipe when the saved values diverge from the catalog selection. If the goal is a new palette, review the actual recipe colors and regenerate the actor. Re-exporting an old study preserves its colors.

### 2. Build the editable study

[generate.py](../Tools/Procedural-01/generate.py) creates a temporary sibling of the final actor folder. It saves the recipe, records the blazer selection in `catalog.json` and starts a fresh Blender process. [compile_actor.py](../Tools/Procedural-01/generator/compile_actor.py) sets the body scale before importing the mesh builders, assembles surfaces and the skeleton, and applies the [uniform projection](../Tools/Procedural-01/generator/projection.py). It exports a GLB, renders the preview and saves two Blender scenes. Open `motion.blend` for the example animation or `pose.blend` for free posing.

The Python parent checks the GLB and the four textured meshes, builds the self-contained `pose.html` from the viewer templates and `controls.json`, records the GLB digest in `build.json` and renames the folder to `violeta-api`. A failed build leaves a diagnostic directory. Read its `blender.log` and the server console. A packing failure occurs **after** the rename, so the actor may appear in the library without a study ZIP.

### 3. Understand the three archives

| Archive | Contents and responsibility |
| --- | --- |
| `Iris-Workshop.zip` | [Authoring pack](../Tools/Procedural-01/tools/pack_workshop.py) containing workshop sources, recipes, the private fitted texture, guides and the Lumen CMake helper. This is a private tool distribution. |
| `violeta-api.zip` | [Study pack](../Tools/Procedural-01/bundle.py) with `actor.json` and `actor.glb` under `assets/npcs/violeta-api/`. The `iris-actor/1` manifest records 62 deform joints, 21 expression weights, one 292-sample clip at 24 fps, markers and digests. Keep the adjacent `recipe.json` and loose `actor.glb` for future exports. |
| `violeta-api-pixie.zip` | [Gameplay pack](../Tools/Procedural-01/pixie_export.py) with `gameplay.glb` and `gameplay.json` at that same relative directory. The mapping uses `iris-pixie/1`. Lumen consumes the two unpacked files. |

Packing compares the loose GLB with `build.json` and refuses a different existing study ZIP. Export checks the directory ID, the verified study ZIP, the digest of the normalized recipe and the loose GLB together. The normalized digest uses `bundle.compact`, so a direct hash of the indented recipe file will usually differ.

### 4. Bake and choose geometry

The [gameplay builder](../Tools/Procedural-01/pixie/build.py) uses NumPy and the workshop's [motion routines](../Tools/Procedural-01/pixie/motion.py). It keeps the reference clip and adds 13 actions and eight turns. Two eye joints bring the total to 64. The mapping records gaze limits, the wave mask, seat offsets, clip durations, root yaw curves and foot contact intervals. Use metres with +Y up, +Z forward and +X toward the character's left in the runtime model. The mapping's `source.sha256` identifies the study GLB. Its `runtime.sha256` identifies the resulting gameplay GLB.

The default `original` export needs no simplification. The [optimizer](../Tools/Procedural-01/optimization/optimize.py) sends meshes to a local Node.js [meshoptimizer worker](../Tools/Procedural-01/optimization/simplify.mjs) for `play`, `focus` or `crowd`. The exporter checks that the mapping matches the original apart from runtime byte count and digest. The profiles append their names to the ZIP, for example `violeta-api-pixie-play.zip`. They all target the **same** runtime paths. A first export of `play` can build its base in temporary storage and leave only the profiled ZIP. Request `original` explicitly when the handoff calls for it.

### 5. Rehearse export and installation in isolation

Use this path when an approved study is available and you need to test the exporter. Start in the IRIS repository with PowerShell, Git, Python 3.12+ and Blender 5.3's Python with NumPy. If Blender is absent, point `IRIS_PYTHON` to a Python executable with NumPy. The original export reads the texture embedded in the study. This rehearsal skips rendering, paid generation and game builds.

The three source files below must belong to the **same study**. Set `$saved` to the actor directory inside the library you chose. A fresh clone alone lacks those inputs. The next commands allocate a new local working copy and install into a disposable fixture like the one in the [package tests](../Tools/Procedural-01/tests/pixie_package.py).

```powershell
$saved = Join-Path $HOME 'Pictures/Catgirls/Iris/Procedural-01/artifacts/violeta-api'
$run = Join-Path $PWD ('.local/rehearsal-' + [guid]::NewGuid().ToString('N'))
$files = 'recipe.json', 'actor.glb', 'violeta-api.zip'
foreach ($name in $files) {
    if (!(Test-Path -LiteralPath "$saved/$name" -PathType Leaf)) { throw "Missing $saved/$name" }
}
.\iris.cmd stage "$run"
if ($LASTEXITCODE) { throw 'Staging failed' }
$tool = Join-Path $run 'Procedural-01'
$candidate = Join-Path $tool 'artifacts/violeta-api'
$fixture = Join-Path $run 'fixture'
New-Item -ItemType Directory -Path $candidate, $fixture -ErrorAction Stop | Out-Null
foreach ($name in $files) {
    Copy-Item -LiteralPath "$saved/$name" -Destination $candidate -ErrorAction Stop
}
Set-Content -LiteralPath "$fixture/CMakeLists.txt" -Value '# Local installation test' -ErrorAction Stop
python -B "$tool/bundle.py" verify "$candidate/violeta-api.zip"
if ($LASTEXITCODE) { throw 'Study verification failed' }
python -B "$tool/pixie_export.py" export "$candidate" --profile original
if ($LASTEXITCODE) { throw 'Gameplay export failed' }
$zip = Join-Path $candidate 'violeta-api-pixie.zip'
python -B "$tool/pixie_export.py" install "$zip" --project "$fixture"
if ($LASTEXITCODE) { throw 'Fixture installation failed' }
Get-ChildItem -LiteralPath "$fixture/assets/npcs/violeta-api" -File | Get-FileHash -Algorithm SHA256
```

The export report should show 64 joints, 21 morph weights, 22 clips and four textured primitives. Expect two files in the fixture, `gameplay.glb` and `gameplay.json`. The hash of the former should equal `runtime.sha256` in the report. This fixture tests file placement only. Keep the `$run` path and report for comparison. The fixture has no game code.

For an optimized candidate, use `--profile play` with Node.js on PATH. Verify `violeta-api-pixie-play.zip` separately. Use another fresh fixture for its installation because the original pair already occupies the target ID.

### 6. Trace a delivery without changing the game

Run this read-only comparison from the IRIS repository in PowerShell. It assumes the recorded study and Lumen checkout exist. Set `$actor` to the actual saved actor folder for a different library. The example uses the original geometry profile. It imports the same [study verifier](../Tools/Procedural-01/bundle.py) and [gameplay verifier](../Tools/Procedural-01/pixie_export.py) used during export.

```powershell
$workshop = Join-Path $PWD 'Tools/Procedural-01'
$actor = Join-Path $HOME 'Pictures/Catgirls/Iris/Procedural-01/artifacts/violeta-api'
$game = Join-Path $HOME 'dev/Lumen/assets/npcs/violeta-api'
@'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import bundle, pixie_export, recipe

actor, game = map(Path, sys.argv[2:])
spec = recipe.load(actor / "recipe.json")
study = bundle.verify(actor / "violeta-api.zip")
package, model, mapping = pixie_export.contents(actor / "violeta-api-pixie.zip")
checks = {
    "Actor ID": actor.name == spec["id"] == study["id"] == package["id"] == game.name,
    "Recipe to study": bundle.sha(bundle.compact(spec)) == study["recipeSHA256"],
    "GLB to study": bundle.sha((actor / "actor.glb").read_bytes()) == study["asset"]["sha256"],
    "Study recipe to export": study["recipeSHA256"] == package["recipeSHA256"],
    "Study GLB to export": study["asset"]["sha256"] == package["source"]["sha256"],
    "Export to installed GLB": model == (game / "gameplay.glb").read_bytes(),
    "Export to installed JSON": mapping == (game / "gameplay.json").read_bytes(),
}
for name, result in checks.items():
    print(name, result)
if not all(checks.values()):
    raise SystemExit("Delivery mismatch")
'@ | python -B - "$workshop" "$actor" "$game"
if ($LASTEXITCODE) { throw 'Review the first failed comparison or verifier message' }
```

Expect seven `True` lines. A missing file or a damaged archive can stop the verifier before the table prints. An internally valid study ZIP can still be stale. The first three checks connect it to the folder using the normalized recipe and exact model bytes. The next two check source identity in the gameplay mapping. The final two compare the installed pair byte for byte. For a separate installation check, `.\iris.cmd check` follows [resources.json](../Coordination/resources.json), independently of the workshop's `--root` or the variables above.

**Example of a stale input.** In a disposable copy, changing only the recipe seed from 652 to 653 produced `Recipe to study False`. All six other comparisons still passed. The installed game was consistent with the old study. To adopt the new seed, regenerate the study and review it before exporting. To reproduce the installed game, recover the original recipe instead.

For a build, use the [Violeta instructions](../Violeta.md) in a fresh working copy of [Procedural-01](../Tools/Procedural-01/README.md). Use `generate.py --out` with a new parent to rebuild the same ID for comparison. Use a new recipe ID for a revision that must coexist with the old actor. Re-exporting a matching source can replace the previous same-profile ZIP. Preserve the approved archive before experimenting.

The explicit `pixie_export.py install` command requires a game root containing `CMakeLists.txt`. It stages and validates a new pair under `assets/npcs`, reuses an exact existing pair and stops on any different or additional files. A browser download performs no installation. [Pixie export and game integration](../PixieExport.md) covers casting and playback. A successful installation alone says nothing about which actor a build includes or selects.

| Symptom | First thing to establish | Recovery |
| --- | --- | --- |
| Empty **Elenco** list | Compare the active library parent with the location of `recipe.json`, the four files required for display and the directory ID. | Reopen with `--root` pointing to the intended parent. Keep incomplete folders for diagnosis. |
| Study ZIP missing after generation | Inspect `build.json`, the model digest and the final packing message. | Run `bundle.py pack` on a separate complete copy. If the model differs from its recorded digest, recover the matching study or build a new revision. |
| Profile export rejects the base | Check the unprofiled ZIP's source digest, actor ID and recipe against the selected study. | Repeat step 5 with only the three matching inputs. Preserve the foreign archive. |
| Model hashes agree but character behavior differs | Compare the installed JSON, selected build, active role and loaded SDK. | Use the full archive comparison, then inspect the actual game's asset list and binding. The GLB hash alone cannot catch an edited turn curve. |

## Other production paths

### NPC lab and the historical companion

The [NPC lab](../Tools/NPC-2.8-20261229/README.md) preserves multiple experiments built around A09. The [image validator](../Tools/NPC-2.8-20261229/validation/README.md) checks two pinned A09 inputs and reports format, opacity and geometry measurements for requested pairs. Visual review still decides whether a change of expression, silhouette or clothing is appropriate.

| Branch | How data moves |
| --- | --- |
| Illustrated actor | The [body runtime](../Tools/NPC-2.8-20261229/Lab/Body/runtime.cjs) loads local sprite atlases, A09 and the stage. [package.cjs](../Tools/NPC-2.8-20261229/Lab/Body/package.cjs) embeds the artwork and pose previews into `artifacts/Iris/assets/bundle.js`. Keep the authored [editor modules](../Tools/NPC-2.8-20261229/artifacts/Iris/lib/) separate from that generated bundle. |
| Planar Blender rig | [Lab/Blender](../Tools/NPC-2.8-20261229/Lab/Blender/README.md) packs image materials and pose controls into `artifacts/Blender/Iris.blend`. Rebuilding replaces the scene and proof files. |
| Depth study | [Lab/Depth](../Tools/NPC-2.8-20261229/Lab/Depth/build.py) constructs procedural 3D surfaces. With `--glb`, its usual destination is `Lab/Depth/proofs/Iris-depth.glb`. Adding `--publish` selects `artifacts/Depth/Iris-depth.glb` inside the experiment. Hair and long-hair studies have independent controllers and outputs. |

Lumen has its own approved copy under `assets/npcs/NPC-2.8-20261229/Depth/`. The [companion builder](../Tools/Lumen/tools/iris/build.py) pins that source digest and can overwrite its output pair. If the digest differs, establish which original the game accepted before rebuilding. A lab publication never updates the game automatically.

[Tools/Lumen](../Tools/Lumen/README.md) preserves a specific upstream revision. Scripts resolve paths relative to that snapshot. Keep its rig fixtures in a staged copy, and compare the pinned scripts with Lumen before relying on them for a newer game. Changes in Lumen's motion implementation also require a separate review of the workshop adaptation.

### Isolation to body calibration

[Isolation](../Tools/Isolation/README.md) asks what changes when one catalog field varies. [Calibration](../Tools/Iris-Base/README.md) measures the resulting drawings. These tools have separate inputs from the Calibrator project's graph explorer.

1. The [female](../Tools/Isolation/female/verify/Program.cs) and [male](../Tools/Isolation/male/verify/Program.cs) verifiers use Studio assemblies and catalog files to reconstruct a pilot. `--check` stops after the control preview. Supplying an output path expands the choices and writes `validated.json`. Keep that file in a fresh **run-state directory** for each cohort. The male plan needs [field ordering](../Tools/Isolation/male/prepare.py).
2. [Organization](../Tools/Isolation/organize_core.py) requires a separate empty **study directory**. It writes `pilot.json`, field favorites and `selections.csv`. Each field begins with the same control. The female image plan contains 140 variants. The male plan includes one pilot and 181 variants.
3. The [gallery](../Tools/Isolation/gallery_core.py) reconciles send markers, manifests, originals, failures and upscales. A sent marker without a result means the outcome needs investigation. Preserve markers and check the corresponding receipt before considering a retry. The [review procedure](../Tools/Isolation/Offline.md) describes the approved replacements and how to regenerate tables. A finalized gallery can include failures. Calibration requires a selected original for every row.
4. [measure.py](../Tools/Iris-Base/calibration/scripts/measure.py) reads `Iris-Base/isolation/resultados-revisados.csv` and `Iris-Base/isolation-male/results.csv`. Each row resolves to a matching manifest and an original 1024 × 1536 RGBA PNG. Checks cover the exact pilot selection plus one override, file path, digest and duplicates. It computes medians from 98 female and 119 male control observations and writes `calibration/artifacts/measurements.json`. Keep the flags for review. Garments and hair affect a frontal outline, and the drawing provides no measured depth.
5. [compile.py](../Tools/Iris-Base/calibration/scripts/compile.py) imports the sibling workshop's generator, skeleton and Iris recipe. Keep the staged folder layout intact. [Native validation](../Tools/Iris-Base/calibration/scripts/validate_native.py) reopens both neutral pilots in Blender and checks the sliders, foot placement and motion. [publish.py](../Tools/Iris-Base/calibration/scripts/publish.py) validates six views per pilot and requires a maximum absolute projected width error below 3%. Read `calibration/evidence/validation.json` and inspect the overlays in `calibration/index.html`. Publishing refreshes both pilots in the working copy. Keep Python assertions enabled throughout these checks.

**Cost boundary.** Work from saved inputs whenever available. The isolation dispatchers validate offline at cap zero and can still write local state. A positive submission, a recovery client or the [NPC runner](../Tools/NPC-2.8-20261229/Lab/Runner/Program.cs) in `run` mode can incur charges. These clients have their own arguments and never consult the coordination pause. Obtain a current owner request before paid work. Keep credentials, send records and receipts local.

### Procedural materials

The [material workshop](../Tools/Materials-01/README.md) runs without character inputs. [bake.py](../Tools/Materials-01/generator/bake.py) selects each generator and seed, writes 2048 px maps under `materials/<id>/PNG/2k/` and records hashes, physical dimensions and edge statistics. [publish.py](../Tools/Materials-01/generator/publish.py) expects all four sets. It verifies map roles, PNG integrity, size, bit depth and hashes, then writes `materials.json` and `Viewer.html`. Both scripts replace their outputs.

Use the inventory paths relative to `materials.json` for integration. Base color and emission use sRGB. Treat the remaining maps as data, with OpenGL +Y normals and 16-bit height. The viewer uses reduced 1024 px previews and packs occlusion, roughness and metallic into RGB. Inspect repeated edges and lighting in the intended renderer before adoption. The optional [Blender scene](../Tools/Materials-01/generator/studio.py) provides another preview.

## Which check answers the question?

| Question | Evidence and limits |
| --- | --- |
| Can a clean checkout read recipes and open an empty library? | [Workshop smoke tests](../Tools/Procedural-01/tests/workshop.py) use a temporary library and loopback server. They do not exercise Blender. |
| Can we install or repeat the handoff safely? | [Package tests](../Tools/Procedural-01/tests/pixie_package.py) exercise a temporary game root, malformed packages and local edits. [Profile tests](../Tools/Procedural-01/tests/pixie_profiles.py) check separate variants and source preservation. Both suites require local fixtures. |
| Did geometry or motion change? | [Motion tests](../Tools/Procedural-01/tests/pixie_motion.py) compare the study with the **original** gameplay model. Use the [geometry checker](../Tools/Procedural-01/optimization/check.py) for the optimizer's output directory with its `stats.json` and matching source tree. Review the [profile comparisons](../Geometry.md) separately. |
| Can the selected Pixie SDK load the actor? | [verify.ps1](../Tools/Procedural-01/tests/pixie/verify.ps1) builds a native probe and writes `evidence/pixie-native/<Name>.json`. Use `-Gameplay -RequireTexture` for fitted Violeta. The [CMake project](../Tools/Procedural-01/tests/pixie/CMakeLists.txt) enables Lumen binding only when both required headers exist. Look for `lumenLocomotionBound: true` in the result before claiming that check. |
| Does the game use the right actor and render it correctly? | Record the actual build and actor selection, then exercise the [acceptance routes](../Tools/Lumen/tools/iris-acceptance/README.md). Inspect gaze, texture, foot contact, seated clearance and reflection. A route plan or mock test supplies no rendered frames. [Crowd replay](../Tools/Lumen/tools/iris-crowd/README.md) measures a separate workload. |

When handing off a problem, include the source revision, actor or material ID, profile, library path, archive and model digests, selected SDK identity and the first failed check. Identify the last accepted output and keep it alongside the candidate in separate local directories.
