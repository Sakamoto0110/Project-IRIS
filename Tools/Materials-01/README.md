# Iris material workshop

The [generator](generator/) builds four seamless surfaces from deterministic seeds. Titan Shell and Bridge Rail include emission. Solar Veil and Flight Weave model foil and fabric. All four export base color, OpenGL tangent normals, roughness, metallic, ambient occlusion and 16-bit height. No input textures or external services are required.

Run these PowerShell commands in a staged copy of `Materials-01`. Blender 5.3 supplies Python and NumPy. Adjust the installation directory if necessary. Rebuilding replaces existing outputs in that copy.

```powershell
$install = Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.3'
$python = Join-Path $install '5.3\python\bin\python.exe'
$blender = Join-Path $install 'blender.exe'
& $python -B generator/bake.py
if ($LASTEXITCODE) { throw 'Texture bake failed' }
& $python -B generator/publish.py
if ($LASTEXITCODE) { throw 'Texture validation or publication failed' }
& $blender -b --factory-startup -t 6 --python-exit-code 9 --python generator/studio.py -- final
if ($LASTEXITCODE) { throw 'Studio render failed' }
```

The bake creates 2048 px PNGs under `materials/` and intermediates under `artifacts/`. After the first complete bake, pass a material ID such as `bridge-rail` to `bake.py` to update one set. Publication verifies dimensions and checksums, writes `materials.json` and embeds 1024 px previews in `Viewer.html`. The optional final step builds `Studio.blend` and renders the sample meshes into `previews/`. Keep the materials folder beside the Blender scene.
