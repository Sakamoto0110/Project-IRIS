# Iris body calibration

The [calibration scripts](calibration/scripts/) fit two adult pilot models to frontal silhouettes, check the rig and build an offline comparison page. A frontal fit estimates the visible contour. Body depth and hidden surfaces remain modeled estimates.

## Local inputs

Stage this group alongside `Procedural-01` in a disposable working directory. The scripts use its generator, viewer templates and `recipes/iris.json`. Copy the following private study inputs into the staged Iris-Base folder, preserving relative paths.

- `isolation/resultados-revisados.csv` lists the 140 selected female studies.
- `isolation-male/results.csv` lists the 182 male studies.
- Each cohort requires its own `pilot.json`, original transparent PNGs and matching Studio manifests. The measurement step verifies the selections and image hashes.

## Rebuild offline

Use Python 3.11 or later with Pillow and Blender 5.3. Run this PowerShell sequence from the staged `Iris-Base/calibration` directory. Set IRIS_BLENDER to the executable if installed elsewhere. Each rebuild replaces previous outputs in that working copy.

```powershell
$env:IRIS_BLENDER = Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3\blender.exe'
$stage = Join-Path $env:TEMP ('iris-pilots-' + [guid]::NewGuid().ToString('N'))
python -B scripts/measure.py --workers 4
if ($LASTEXITCODE) { throw 'Measurement failed' }
foreach ($sex in 'female','male') {
    & $env:IRIS_BLENDER -b --factory-startup -t 5 --python-exit-code 1 --python scripts/compile.py -- $sex "$stage/$sex" --deliver --views front turn side back face wave --size 1536
    if ($LASTEXITCODE) { throw "Build failed for $sex" }
}
python -B scripts/publish.py "$stage/female" "$stage/male"
if ($LASTEXITCODE) { throw 'Validation or publication failed' }
```

Open `index.html` locally for the overlays, pose viewers and isolated options. Measurements and models live in `artifacts/`. The native, animation and projection checks are recorded in `evidence/validation.json`. Keep the working copy and its source images together for comparisons.
