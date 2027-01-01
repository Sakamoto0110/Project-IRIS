# Iris tools

Build and check [`assets/npcs/iris-gameplay`](https://github.com/Sakamoto0110/Lumen/blob/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/assets/npcs/iris-gameplay/README.md).
They need Blender 5.3 and use its bundled Python, which includes NumPy.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3'
$python = "$blender\5.3\python\bin\python.exe"
& $python tools/iris/build.py
& $python -m unittest discover -s tools/iris -v
```

| File | Purpose |
| --- | --- |
| `build.py` | Adds the eye joints and clips, then writes the GLB and JSON |
| `motion.py` | Gait, turn, idle, wave and seated poses, with their tuning values |
| `glb.py` | GLB reader, writer and skinning evaluator |
| `reference.py` | Records Blender's deformation of the original GLB |
| `render.py` | Renders contact sheets |
| `test_iris.py` | Tests for the files above |

`build.py` edits the GLB container directly. It stops if the source hash changes,
and the same source always gives the same bytes.

The reference only needs a new run when the source changes. Run it and the
previews through Blender:

```powershell
& "$blender\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/iris/reference.py
& "$blender\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/iris/render.py -- assets/npcs/iris-gameplay/Iris-gameplay.glb assets/npcs/iris-gameplay/preview eyes Walk Run
```

In the previews, blinks and mouth shapes come from the original clip, which
Blender keeps playing on the face.

## What the tests cover

- The source hash, original joints, inverse bind matrices, accessors, nodes and
  clip are unchanged, and the original clip deforms both files alike.
- `glb.py` agrees with the Blender reference on joints, positions and weights.
- Each eye joint moves only its own iris, in the documented direction.
- Clips are in place, close their loops and use only the promised channels.
- Planted feet follow the ground at clip speed. The last key interval of each
  contact is excluded because it already blends into the swing.
- Turns begin and end in `Idle`. With the root curve applied, planted soles stay
  within 1 mm, one foot always bears weight and the shoes never overlap.
- `Wave` over `Walk` leaves the pelvis and feet untouched.
