# Iris NPC 2.8 lab

This is the source for the A09 research tools. Use a disposable local copy of the experiment when running them. Keep the directory names under `NPC-2.8-20261229` intact. Builders and tests can replace study outputs. The original session, images, models, bundled pages, request files, measurements and logs stay in the local study.

## Offline checks

Run these from the staged experiment root in PowerShell with Node.js 24. The kinematics test needs only Node. Install `@napi-rs/canvas` and `sharp` in the local Node environment for the other two. The first two commands write JSON into `artifacts/benchmarks`.

```powershell
node Lab/Body/ik-test.cjs
node Lab/Body/anchors-test.cjs
node Lab/Hands/validate.cjs --check-only
```

For the [A09 validation suite](validation/README.md), provide the pinned original and enlarged copies as `sources/A09.png` and `upscaled/A09.png`. Use Python 3.11+ and Pillow 12.1+.

```powershell
python -B -m unittest discover -v -s validation -p test_validate_iris.py
```

## Tool map

| Area | Entry points and local inputs |
| --- | --- |
| 2D | [Face](Lab/Face/README.md), [hands](Lab/Hands/README.md), [head turns](Lab/HeadTurn/README.md), [wardrobe](Lab/Wardrobe/README.md) and `Lab/Body` use the A09 masters. `Lab/Body/package.cjs` builds the artwork bundle from the local atlases and stage. The gallery, pose editor, live reactions and contact demo have hand-written sources under `artifacts`. Run browser reviews with Playwright and Chrome. Set `IRIS_CHROME` to override the executable. |
| 3D | [Blender rig](Lab/Blender/README.md), [stress checks](Lab/Blender/Stress/README.md), `Lab/Depth` and `artifacts/Depth/Recover-IrisPose.ps1` use Blender 5.3. The wrappers accept `-Blender`. The depth viewer needs a local GLB and the two files produced by `Lab/Depth/viewer_grips.py` from the native scenes. |
| Hair | [Blender controller](artifacts/Depth-Hair/BlenderHair.md), `Lab/Hair` and the long hair [bake](Lab/Long/Bake/README.md) and [viewer](Lab/Long/Viewer/README.md) depend on the matching rig and solver data. For the Node adapter, stage `game.cjs`, `spring.js` and `render.js` from `Lab/Hair`, `viewer-core.js` from `Lab/Depth`, and `viewer-grips.json` and `viewer-calibration.json` from `Lab/Depth/proofs` under `artifacts/Depth-Hair/runtime` with the matching GLBs one level above it. |
| Packaging | `node artifacts/Iris-PNG/iris.cjs verify` checks the original `Iris-preview.png` and its embedded GLB in memory. The fingerprint is specific to this study. |

## Optional Studio runner

`Lab/Runner` targets .NET 10 on Windows and links CatgirlsStudio source files. Set `IRIS_STUDIO` to the local Studio checkout if it is outside the default `$HOME/dev/CatgirlsWorkspace/CatgirlsStudio` path. Build with `dotnet build Lab/Runner/Runner.csproj`. Building and displaying `--help` are offline.

Keep `experiment.json` local. [The example](experiment.example.json) allows zero requests. Local enlargement reads `generated` and writes `upscaled`, `cache` and `evidence/real-esrgan` using Studio's Real-ESRGAN installation. The separate `run` command sends paid image edits and requires explicit authorization. Historical plans, settings and receipts do not authorize new work.
