# Character geometry for Pixie

[Production guide](Docs/Production.md#4-bake-and-choose-geometry) · [Profile comparison procedure](Tools/Procedural-01/optimization/quality/README.md) · [Game checks](Docs/Pixie-Lumen.md#choose-the-evidence-that-answers-the-question)

The original comparison and measurements are local outputs. Open `index.html` and `audit.json` under `$HOME/Pictures/Catgirls/Iris/Procedural-01/optimization/release/` on the reference machine. Its optimized game build lives under `$HOME/dev/Lumen/build/iris-0.8.0.0/DevOps-IrisPlay/`. A source clone contains the procedures for making comparisons.

## Current release

In the Iris Workshop, select a saved actor, choose **Jogo**, then export for Pixie. **Original** remains the default. **Close-up** retains more surface detail. **NPCs distantes** reduces the face as well and should be reviewed at its intended size. Each selection produces its own verified ZIP. No image service is involved. The profiles are fixed at export time. The runtime does not switch levels automatically.

| Model | Original | Close-up | Game | Distant |
|---|---:|---:|---:|---:|
| Iris gameplay | 207,109 | 125,635 | 84,769 | 29,523 |
| Iris study | 207,109 | 125,635 | 84,769 | 29,523 |
| Violeta API | 252,219 | 159,627 | 112,549 | 42,245 |
| Bridge total | 666,437 | 410,897 | 282,087 | 101,291 |

Counts measure indexed triangles for one submission per mesh. The game profile cuts 57.7% of that inventory. Vertex count falls from 401,660 to 151,570. The two Iris models share the same source geometry but have distinct skeletons and clips. One is a 64-joint gameplay actor, the other a 62-joint reference. The staged game uses the **game** profile for all three characters. The old DevOps build, workshop studies and Lumen source assets remain unchanged.

### Why Iris was dense

The authoring model sculpts the bob from capped 16-sided tubes, five spline samples per path segment, plus separate fine strands, glints and ridges. Fifteen rear locks alone contribute 29,220 triangles before their accent tubes. The shoes contain rounded eyelets, tubular laces and multiple high-resolution rings for the sole and upper. The face uses several expression panels. Violeta also has many duplicated corners from an unused UV channel on flat-color parts.

| Iris region | Original | Game |
|---|---:|---:|
| Hair and bangs | 80,029 | 21,925 |
| Both shoes | 26,024 | 10,778 |
| Head, eyes and speech | 31,160 | 31,160 |
| Remaining surfaces | 69,896 | 20,906 |

The authoring meshes retain this detail. During export, the optimizer welds complete matching records on eligible surfaces, removes unused UVs on untextured surfaces and reduces triangles within each material. It locks open boundaries, preserves folds, treats skin weights as continuous per-joint fields and includes active UVs in the error metric. The verifier checks surviving vertex records and boundary edges, animation payloads, bind matrices, embedded images and mappings before publishing. Normalized error parameters guide local reduction. They cannot predict screen-space fidelity on their own.

Game and close-up keep the expression meshes unchanged. Fine strokes, trim, laces and highlights have their own tolerances. An earlier 69,313-triangle Iris and 90,921-triangle Violeta showed more angular laces and changes in the fringe. The selected version restores some of those triangles. The distant variant uses the leading directions of the expression displacement field to choose vertices, then carries every surviving vertex's original morph deltas into the new mesh. It preserves all 21 channels while making more visible changes at close range.

### Verification

The visual comparison has 177 matched pairs. Each of the three profiles covers 16 gameplay views per character and 11 views of the study. Another 48 pairs cover freshly generated Sol (braids, atelier), Lyra (ponytail, flight) and Mika (pixie cut, varsity) in the game profile. Their triangle counts fell from 209,083 to 93,685, 215,047 to 99,935 and 206,907 to 87,601 respectively. The lowest game silhouette intersection-over-union was 99.294% across all 91 game pairs. The Iris and Violeta game-profile mean absolute RGB errors were 1.28 and 1.54 on a 0–255 scale. A silhouette score cannot detect an interior shading change. Inspect the wipe at the bangs, clothing seams and shoe edges. The WebGL captures sample poses and expressions. They do not prove identical pixels, flawless temporal motion or clothing collision.

Twelve native imports passed on Pixie 0.8.0.0. All gameplay models bound Lumen locomotion and sampled the 22 clips at five times each. Each study sampled its single clip. The probe checked skin deformation and blink override and release. The original DevOps build and DevOps-IrisPlay contain the same player and runtime binaries. The package builder verifies the source manifest and the three source model digests, then changes only the three GLBs, the Violeta runtime mapping and the derived manifest. The Iris mapping records the original study as its authoring source.

| Bridge on RTX 5060 Ti | Original | Game | Frame time saved |
|---|---:|---:|---:|
| Stock player, third person, startup settings | 42.52 FPS | 62.90 FPS | 7.62 ms |
| Instrumented free camera, SMAA Ultra and MSAA 16×, 100% | 36.32 FPS | 64.17 FPS | 11.95 ms |

Each series ran original, variant, variant, original at 2560 × 1080, uncapped with VSync off and an unpaused 60 Hz simulation. The hidden OpenGL window was stationary. A stock run covered three 2.5-second windows and an instrumented run covered three 1.9-second windows after warm-up. Rates use total frames divided by total time. The graphics settings were explicitly verified only for the instrumented series. Both NPCs, the player, mirror and three external feeds were enabled. The mirror was outside the view. These averages are not guaranteed minimums. One instrumented game window reached 54.2 FPS. A separate unpaired startup smoke test recorded 53.7 FPS and is included in the audit separately.

DevOps-IrisPlay is an independent runnable deliverable. It includes the unmodified runtime dependencies so it can be moved independently. The dry adoption report recorded 13 candidate files, no links or reclaimed bytes and no skipped files. Logs are in the Lumen qualification directory under `bridge-no-mirror/lod`.

### Reproduce a new variant

From a working copy of the [current workshop](Tools/Procedural-01/README.md) with the local actor inputs, use Python with NumPy and Node.js on PATH. The workshop locates Blender's Python automatically. The offline simplifier and its MIT license are bundled. A fresh destination is required.

```powershell
python -B pixie_export.py export artifacts/violeta-api --profile play
python -B pixie_export.py verify artifacts/violeta-api/violeta-api-pixie-play.zip
$python = 'C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe'
& $python -B optimization/optimize.py --bridge --profile play --output optimization/new-play
& $python -B optimization/check.py optimization/new-play
python -B optimization/stage.py --variants optimization/new-play --dry-run
```

For new characters use the workshop or `--archive` with any verified compatible gameplay ZIP. To read custom installed pairs use `--input <npc-root> --actor <id>` and repeat the actor argument as needed. Recognized families use the workshop mesh naming convention. New families require visual review. A generic rig from an unrelated tool is outside the import contract. Use `stage.py --variants optimization/new-play --output <new-game-folder>` for a separate local Bridge package and `--verify <new-game-folder>` to check the result. [Comparison instructions](Tools/Procedural-01/optimization/quality/README.md) cover custom actors. Run `python -B optimization/quality/review.py` and `python -B optimization/quality/audit.py` to recheck the recorded release.

## Historical geometry study

The following records describe the previous close, game and distance candidates. Their profile names and preservation rules remain available in the low-level optimizer. The current workshop names use `focus`, `play` and `crowd` instead.


See the [offline comparison procedure](Tools/Procedural-01/optimization/visual/README.md). The study's generated gallery is `optimization/visual/index.html` under the local `Procedural-01` library.

### What to use

These profiles control 3D mesh detail. Use `close` for animated 3D dialogue close-ups. An author can also choose an [illustrated 2D close-up](CharacterPresentation.md) for a particular shot. Camera distance alone never selects the artwork.

This is an offline export step. The game does not automatically switch these files. Keep the source meshes in the workshop. The destination of each build contains a standard pair under `assets/npcs/<id>/` and the original filenames. Put only the selected pair in a separate game staging tree and rebuild its manifest. Do not overwrite a packaged executable's assets in place.

| Actor | Profile | Triangles | Vertices | Recommended use |
|---|---|---:|---:|---|
| Violeta | Original | 252,219 | 188,602 | Reference |
| Violeta | close | 252,219 | 130,687 | 3D dialogue and close camera |
| Violeta | game | 197,045 | 103,101 | Full character candidate |
| Violeta | distance | 159,401 | 84,215 | Distant character candidate |
| Iris | Original and close | 207,109 | 106,529 | 3D dialogue and close camera |
| Iris | game | 148,861 | 77,409 | Full character candidate |
| Iris | distance | 113,767 | 59,856 | Distant character candidate |

The long-haired lab actor has 431,920 triangles. The figures above are for the regular gameplay Iris and Violeta. They count indexed triangles for one submission of each mesh. The cost of the reflection pass, material batches, skinning, fill rate and antialiasing must be measured in the game.

### What is preserved

* The close profile discards unused UV channels only on untextured, non-morph primitives. It welds corners whose remaining attributes are identical. Every triangle retains its original corner positions, normals, active UVs, joint indices and weights. This removes 57,915 vertices on Violeta.
* The other two profiles also simplify eligible surfaces with meshoptimizer 1.3.0, locking borders, preserving folds and using a continuous weight field per joint. The face, morphs, hands, footwear, star clips and primitives using a texture retain their triangle corner data. The original material, image, skeletal and animation payloads are checked independently after repacking.
* Each model keeps its 64 joints, 21 facial weights and 22 clips. The existing Iris mapping is copied verbatim. Violeta keeps the existing mapping with updated GLB size and digest. The optimizer does not bake new textures or animation. Its local error limits are simplifier parameters, not screen-space accuracy guarantees.

### Reproduce

Run in PowerShell from `$HOME\Pictures\Catgirls\Iris\Procedural-01`. The Python interpreter needs NumPy. Blender 5.3 includes it. Node.js 24 was used for the local WebAssembly simplifier. The MIT-licensed module and its license are in `optimization/vendor/meshoptimizer`. No API access is required.

```powershell
$python = 'C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe'
& $python -B optimization/optimize.py --profile game --output optimization/new-game
& $python -B optimization/check.py optimization/new-game
& $python -B optimization/optimize.py --profile close --archive artifacts/violeta-api/violeta-api-pixie.zip --output optimization/new-close
```

The default input is the two gameplay pairs in `$HOME\dev\Lumen\assets\npcs`. Use `--input` to specify another NPC root. Use `--archive` to process a single compatible workshop ZIP. The destination must be new. `check.py` expects a corresponding unmodified NPC root. A fresh actor needs visual review and its own comparison camera. Geometry selection follows the mesh naming scheme of these two actors.

### Evidence

The delivered game profile is under `optimization/output`. The other profiles are under `optimization/close` and `optimization/distance`. Each has `stats.json`, native SDK probe reports, model pairs and a verified Violeta archive. The automated checks cover the actual Lumen locomotion binding and five samples per clip in Pixie 0.8.0.0. They do not measure frame rate or clothing collisions.

The comparison gallery uses the workshop WebGL renderer with identical cameras, pose matrices and morph values. Each actor has 11 views, including front, back, close facial views, wave, walking, turn and seated poses. All 22 close comparisons matched. The lowest game silhouette intersection-over-union was 99.936% for Violeta and 99.901% for Iris. This metric describes only silhouette coverage. Fine hair and shading can differ inside the silhouette. Use the wipe and the RGB errors to assess this. The distance variants visibly change more pixels in close-ups.

To rerender the comparison gallery, use Node.js with Playwright, pngjs and Chrome available. Run from `optimization/visual`. Supply the candidate NPC directories as shown. Keep the gallery next to its PNG subdirectories.

```powershell
node compare.cjs compare
node compare.cjs compare ../close/assets/npcs
node compare.cjs compare ../distance/assets/npcs
node gallery.cjs
```
