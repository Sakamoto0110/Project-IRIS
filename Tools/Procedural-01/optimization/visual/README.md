# Iris visual regression

After generating the gallery, open the local `index.html` directly in a browser. Select the actor, detail level and pose. In the paired layout, click an image to inspect the full resolution PNG. In the wipe layout, drag the divider or focus it and use the arrow keys.

## Reproduce

Run the following commands from this directory in PowerShell. The scripts use local Node.js, Playwright, pngjs and Google Chrome. Set IRIS_CHROME to override the browser executable. Playwright uses an offline context with software WebGL 2. The local reference GLBs are under the user's dev/Lumen/assets/npcs directory.

```powershell
node compare.cjs reference
node compare.cjs compare
node compare.cjs compare ../close/assets/npcs
node compare.cjs compare ../distance/assets/npcs
node gallery.cjs
```

The second command reads the Game candidates under ../output/assets/npcs. An optional actor argument after the NPC directory restricts a run to iris or violeta. The self command compares the same source twice to test repeatability. Script changes invalidate cached reference renders. The gallery command checks PNG hashes, camera centers, rig and morph hashes and renderer identity before regenerating summary.json and index.html.

## Scope

The renderer uses the workshop's viewer-core.js and viewer-render.js, increasing the shader palette from 62 to 64 joints for the gameplay files. Input geometry, skin weights, textures and animations come from the actual GLBs. Each pair uses the same orthographic camera and exact keyframes. Front, back, neutral face, blink, wink, profile and squat use the original study clip. The other cases sample Wave over Idle, Walk, TurnRight90 and SitIdle. These poses test skinned mesh deformation. The game supplies additional root rotation, procedural IK, lighting and camera behavior outside this review.

PNG dimensions are 640 × 960 for full-body shots and 560 × 560 for details. The native renders have transparent backgrounds. A foreground pixel belongs to at least one of the two character masks. Pixels outside the union are excluded from metrics. Where only one mesh covers the pixel the uncovered sample uses RGB (128, 128, 128). Mean absolute error averages absolute channel differences on a 0–255 scale. The above8 field counts pixels where any channel differs by more than eight levels. Silhouette intersection over union measures coverage independently of color. The pooled statistics weight each frame by foreground area. They describe only these captured poses, scales and this renderer.
