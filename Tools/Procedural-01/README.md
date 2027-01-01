# Iris character workshop

Use PowerShell in `Procedural-01` with Python 3.12 or newer. A source checkout can open the local studio, validate the six recipes and run the smoke tests without character files.

```powershell
python -B tests/workshop.py
python -B app.py
```

The studio opens a random loopback port. Stop it with Ctrl+C. Use `--headless` to print the URL without opening a browser. Use `--root PATH` to select a local actor library instead of the default `artifacts` directory. The library starts empty. The initial recipe is Iris unless the fitted Sunburst texture is present.

## Offline production

Run builds from a local copy of this directory. Set `IRIS_BLENDER` to Blender 5.3 if discovery fails. The studio uses WebGL 2 for poses. Pixie export uses Blender's Python or `IRIS_PYTHON` with NumPy. Optimized profiles also need Node.js on PATH. The [MIT-licensed meshoptimizer simplifier](optimization/vendor/meshoptimizer/LICENSE.md) is included for offline processing.

```powershell
python -B generate.py recipes/iris.json
python -B bundle.py pack artifacts/iris
python -B bundle.py verify artifacts/iris/iris.zip
python -B pixie_export.py export artifacts/iris --profile play
python -B pixie_export.py verify artifacts/iris/iris-pixie-play.zip
```

A new actor needs an unused ID or a fresh output parent via `--out`. Game installation is a separate step. The `tests/pixie` native probe requires the matching Pixie SDK and build toolchain.

The motion routines in `pixie` are adapted from [Lumen's Iris tools](../Lumen/tools/iris/README.md). Keep the [Lumen MIT notice](../Lumen/LICENSE) with those sources. The workshop and game maintain their versions independently.

## Local inputs

- The selected Studio rows in `recipes/catalog-source.json` support the blazer presets. To update those rows intentionally, run `python -B catalog.py --refresh PATH_TO_STUDIO_CATALOGS` and review the diff.
- The fitted Violeta recipe requires `reference/Sunburst/violeta-amethyst-up-2x-tta.png`. Set `IRIS_SUNBURST` to its full path to reuse a texture outside this directory. The workshop verifies the original digest. The optional comparison pages also use the local Sunburst gallery, actor renders and earlier face captures. Keep these files outside Git.
- `tools/Upscale` uses .NET 10 for Windows and a local CatgirlsStudio installation with Real-ESRGAN. Pass the Studio binary directory followed by source PNG paths. Derivatives and their metadata are written beside each input.
- `tools/pack_workshop.py` creates a **private** authoring ZIP that includes the fitted texture. Use `--docs` for the Iris documentation root and `--lumen` for the game checkout containing `cmake/IrisActors.cmake`.
- Pose, motion and packaging regressions need local studies and gameplay archives. The [geometry checks](optimization/quality/README.md) and [visual gallery](optimization/visual/README.md) use Node.js 24, Playwright, pngjs, Chrome and existing model files. The historical release audit expects its original Lumen build and qualification data.
