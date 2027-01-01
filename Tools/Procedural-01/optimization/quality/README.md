# Character geometry review

Run these local checks from `Procedural-01` with Node.js 24, Playwright, pngjs and Chrome. Set `IRIS_CHROME` to the executable path if needed. Use a new report directory for every run.

```powershell
node optimization/quality/compare.cjs optimization/distance/assets/npcs optimization/quality/example
node optimization/quality/compare.cjs candidate/assets/npcs review source/assets/npcs --actor violeta-api
```

The first argument points to the candidate NPC directory. The second selects the report folder. The optional third argument selects an unmodified NPC directory. It defaults to `$HOME/dev/Lumen/assets/npcs`. Keep the reference tree separate from the optimized one. Both roots should carry the same relative model paths.

By default the script compares Iris gameplay and Violeta. It adds the 62-joint Iris study when the candidate root contains `NPC-2.8-20261229/Depth/Iris-depth.glb`. For a different set of compatible workshop characters repeat `--actor <id>` to select `<id>/gameplay.glb` pairs. A custom body must fit the same full-body framing and use the workshop joint names, facial channels and motion clips.

Open `index.html` for every image pair. Click either thumbnail for its full PNG. The files ending in `-comparison.png` highlight eight pairs per character including the lowest mask overlap and highest RGB error. Inspect full captures before accepting changes. A small missing detail can have a low overall error.

## Measurement

The harness renders both versions with the workshop WebGL viewer in an offline Chrome context using SwiftShader. It uses a 64-matrix shader palette and checks matching joint matrices, expression weights, clip counts, device and camera centers. The study rig uses 62 of those entries. No source model, game file or artwork is changed.

Gameplay actors get 16 views. The 11 study views include full body, a small projected silhouette, facial expressions, hair, wrist and shoes. Five gameplay-only views add a wave over idle, sitting, walking, a turn and shoe flex. Tiny projected silhouettes are sensitive to individual pixel shifts. Use the foreground pixel count in `summary.json` when interpreting them.

A pixel belongs to a silhouette when its alpha exceeds 127. Mask IoU compares the intersection to the union. RGB MAE averages absolute channel differences over the union on a 0–255 scale. A missing sample uses neutral gray at 128. The fraction above eight counts pixels where any channel differs by more than eight. Group metrics weight each view by its foreground union. The per-view measurements expose local changes that an average can hide.

For a repeatability check, use the same NPC directory as candidate and reference. Expect no pixel changes. These comparisons cover sampled animation keys under workshop lighting. Validate game performance, runtime lighting and motion separately in Pixie. Reports and screenshots stay local.
