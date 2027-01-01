# Violeta and the Iris character workshop

[IRIS home](README.md) · [How the study becomes a game asset](Docs/Production.md) · [Isolated export exercise](Docs/Production.md#5-rehearse-export-and-installation-in-isolation)

## Open the local experiment

From the Iris repository, run `.\iris.cmd workshop` to open the [current workshop](Tools/Procedural-01/README.md) with the local actor library. The original study remains in `%USERPROFILE%\Pictures\Catgirls\Iris\Procedural-01`. From an extracted authoring archive, open `Abrir Iris.cmd`. The Python server listens on a random loopback port. Leave its console open while generating. Use Ctrl+C to stop it.

Select **Violeta API** for the fitted graphite and violet uniform. Use **Posar em 3D** to pose the finished actor. The standalone `artifacts/violeta-api/pose.html` also works offline in a WebGL 2 browser. Open `pose.blend` to start with the native controls and `motion.blend` for the animated version.

The original **Violeta** is the earlier procedural comparison. **Iris** uses the original casual rig template. All names refer to separate output directories.

## Reuse the outfit

1. Choose the blazer and enable **Usar uniforme da Violeta e cauda peluda**. This selects the cached uniform, fur and fixed garment colors. Changing the garment palette switches back to procedural fabric.
2. Change hair, face, body proportions or seed. Give the new actor a unique identifier.
3. Choose **Gerar personagem**. The workshop generates the model locally and verifies its runtime ZIP. The operation issues no API requests. Loading a recipe never overwrites an existing actor.

The workshop includes four hairstyles and five garment families. The catalog-backed uniform uses Studio 2.75 selections `blazer`, `thighstripe`, `loafers`, `starpins` and `fluffy`. The requested color reversal makes the stockings white with two thin black stripes each. The catalog snapshot in `recipes/catalog-source.json` retains the original rows. Other garment families are local shape studies. New garment cuts require fitted geometry and a material mapping.

## Face fit

The fitted Violeta identity uses seed 652 with the Sunburst uniform. Keep that seed, face width 1.00 and eye size 1.04 to retain this fit. The high ponytail includes the matching fringe. Other seeds can wear the uniform with their own features.

The generator reproduces a manually calibrated face. It cannot infer arbitrary characters from a new API image. Violeta uses her own eye and upper face landmarks, the Iris lower cheek sections from rows 247 through 270, and a rounded chin derived from the last section. A localized cheek relief follows the same surface as the expression layers. The fitted face has a softer shading transition to keep the cheek contour visible. The original Iris head retains its own geometry.

The local experiment includes `reference/Rosto.html` for comparing the previous and current frontal renders at equal on-screen pupil spacing. The guides are approximate. Side depth is reconstructed and the face still supports blinking, gaze, speech and expression changes.

## Reference and mesh

The Studio OpenAI image provider generated the initial adult character and edited the uniform. The final edit keeps a dark graphite ground and violet checks. Real-ESRGAN animevideov3 ran locally at 2× with test-time augmentation on the color and alpha planes. The 2048 × 3072 result is packed inside the native files and GLB. Its file hash and four textured mesh names are checked during generation.

The UVs sample the crest area on the jacket, both sleeves and the skirt. Front cloth repeats around the sides and back. The rig, body, hair, ribbon, tailoring, socks, shoes and fur use Blender geometry. The mapping is calibrated to this image. A new image or clothing family may require different landmarks. The front view alone does not specify the back of the outfit. The hair follows the head and the fur follows nine tail bones. Free hair, fur and cloth dynamics remain future work.

The full experiment includes `reference/Comparar.html` for visual review. Its example view reads the original Studio gallery file. The standalone authoring archive requires only the chosen texture and the bundled recipe data.

## Rebuild offline

Tested on Windows with Python 3.15 and Blender 5.3.1. Set `IRIS_BLENDER` to the Blender executable if automatic discovery fails. From an extracted authoring archive, run the following commands in PowerShell.

```powershell
python -B generate.py recipes/violeta-api.json --portrait
python -B bundle.py pack artifacts/violeta-api
python -B bundle.py verify artifacts/violeta-api/violeta-api.zip
```

For a separate build of an existing identifier, supply a fresh output parent with `--out`. Use the resulting actor directory in the pack command. The study archive contains `assets/npcs/violeta-api/actor.json` and `actor.glb`. It includes the skin, 62 deform joints, 21 facial weights and one 292-frame clip at 24 frames per second. The Blender project, browser and authoring tools stay separate.

## Export a playable actor

Select a saved actor in **Elenco** and use **Exportar para Pixie**. The workshop prepares the selected saved model. Edits in **Nova variação** remain a draft until generated. Once the package is ready, use **Baixar ZIP da Pixie**. The process is local. It runs the Python interpreter shipped with Blender 5.3 for NumPy. Set `IRIS_PYTHON` to another interpreter with NumPy if needed.

The geometry selector defaults to **Original**. Use **Jogo** for normal gameplay, **Close-up** for detailed dialogue shots or **NPCs distantes** for small actors. The workshop exports each choice separately. Existing original ZIPs stay available when the profile changes. A new optimized export needs Node.js on PATH as well as NumPy. The included meshoptimizer module works offline. Programmatic equivalents use `--profile play`, `--profile focus` or `--profile crowd`.

```powershell
python -B pixie_export.py export artifacts/violeta-api --profile play
python -B pixie_export.py verify artifacts/violeta-api/violeta-api-pixie-play.zip
```

Run the original export commands from the workshop root.

```powershell
python -B pixie_export.py export artifacts/violeta-api
python -B pixie_export.py verify artifacts/violeta-api/violeta-api-pixie.zip
```

**Receiver write.** The next command installs files in the actual Lumen checkout. Use the [isolated exercise](Docs/Production.md#5-rehearse-export-and-installation-in-isolation) for a first run. Check the selected worktree and confirm that this is the actor and project you intend to update before installing.

```powershell
python -B pixie_export.py install artifacts/violeta-api/violeta-api-pixie.zip --project "$HOME\dev\Lumen"
```

The export requires the original verified study archive, GLB and recipe. Installation writes only `assets/npcs/<id>/gameplay.glb` and `gameplay.json`. An identical pair is reusable. A different or incomplete destination stops the installation. Keep the previous actor and generate a new identifier for a revision.

The game reads the uncompressed files. Lumen includes Violeta by default and assigns her to the player. Use `LUMEN_IRIS_ACTORS` for additional IDs in a quoted semicolon-separated CMake list. The game must still instantiate each additional actor, select its actions and bind its textures. The export supplies no scene or gameplay code.

## Verification scope

The local checks exercise pose playback, IK, blink weights, native-file loading, GLB reimport, texture identity and browser export. The Violeta gameplay pair was installed in Lumen and tested through the native Pixie SDK. The checks do not certify arbitrary poses, cloth collision, in-game appearance or frame rate. See the separate Project Iris handoff in `PixieExport.md`.
