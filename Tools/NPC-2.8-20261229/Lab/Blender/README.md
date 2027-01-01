# Rebuilding Iris

Use Blender 5.3 and the local experiment tree. All source textures are read on each build. The delivered .blend runs independently after packing.

```powershell
.\Lab\Blender\Rebuild.ps1
```

Rebuilding overwrites the generated `artifacts/Blender/Iris.blend` and proof files. Keep edited scenes under different names. To check the existing file without rebuilding or writing renders, run the same script with `-CheckOnly`.

The builder reads the 2× sprite atlas, the hand manifest and 4× transparent PNGs, the 2× expression and mouth overlays, the 2× room and the bundled guide. It emits native image materials, an orthographic camera, 24 editable pose widgets, 14 hidden mechanism bones, an example action and a packed text guide. One original A09 pixel equals 0.01 Blender units. Positive stage Y points down. The armature and camera face along the Z axis.

Each IK chain uses the signed angle from the root to the target plus or minus the cosine-law offset. Its pole chooses the side by a planar cross product. The two driven links use independent global angles so rotating a parent cannot introduce an extra shoulder turn. The terminal bone copies the target rotation. Corrective shape keys round elbows and knees as the bend increases. The shirt and thighs carry blended seam weights. The tail is a weighted mesh across six linked controls. Image swaps and the optional stage use the same expressions for viewport and render visibility.

`verify.py` starts in a new background Blender process with Python auto-execution disabled. It checks packed images, all native drivers, saved workspace settings, target accuracy, out-of-range behavior, pole reversals, rotation independence, geometry changes, every discrete swap, and six sample frames. It can generate ten RGBA and room previews, two JSON files and the pose-control coordinates used by `sheets.cjs`. The latter generates the labelled guide and pose overview from the saved geometry and renders. It uses Node with `@napi-rs/canvas` available. No package installation or online service is needed.
