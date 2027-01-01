# Iris long hair viewer

The companion viewer at `artifacts/Depth-Long/index.html` embeds the exact GLB and plays its baked animation locally. Open it in a WebGL 2 browser. Its two cameras share a single pose sampler. Their orbit, pan and zoom controls are independent.

- Click **Iniciar** or press Space on the stage. Select **0,25×** for slow motion. Click a chapter or scrub the timeline to review a turn or gust. Left and right arrow keys move one frame. Shift + arrow moves one second.
- Drag a camera to orbit. Scroll or pinch to zoom. Shift + drag to pan. Double-click the stage to reset. The primary camera starts in a rear three-quarter view. **Detalhe** opens a synchronized close-up with shoulder, back and tip presets. It starts hidden on the narrowest screens.
- **Rastro das pontas** draws up to 0.6 seconds of motion for 20 weighted vertices. Each is a distal point strongly influenced by the last joint of a long guide. Mint represents back layers and apricot represents front layers. The traces use bind positions and current skin matrices. They project through geometry to keep the path visible. They cannot establish whether a strand penetrates clothing.
- **Vento** is the magnitude of the two wind components divided by the strongest sampled gust. The value is a relative percentage. On the smallest screens this readout is hidden.
- **Salvar PNG** exports the primary camera with transparent background, excluding controls and trail overlays. **Vídeo** opens the sibling MP4.

## Build and verification

Run the following from the Iris experiment root after generating the final rig, solver trace and 900-frame baked GLB.

```powershell
node Lab/Long/Viewer/clip-check.cjs
node Lab/Long/Viewer/pack.cjs --publish
node Lab/Long/Viewer/check.cjs
```

The packer adapts the earlier GLB reader and WebGL renderer at build time and allocates a 256-matrix uniform block. The clip contains 248 weighted joints. The sampler accounts for Blender's one-frame time origin and both LINEAR and STEP channels. The camera does not drive the baked simulation.

Clip validation covers sample finiteness, the separation between each tracked vertex and its associated solver tip and the lower edge of the default camera. Browser validation checks the embedded file against the final GLB, independent camera controls, both render passes, playback timing, frame stepping, looping, wind, trail rendering, PNG export, narrow layouts, idle rendering and network isolation. Screens and results are in `proofs`.
