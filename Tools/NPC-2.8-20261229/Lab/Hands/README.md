# Iris hand module

The standalone browser script in `artifacts/Iris/lib/hands.js` exposes `window.IrisHands`. The rig draws the hand from local curves in Canvas 2D. No network, images, fonts, or external libraries are needed by the runtime. The original A09 skin palette guided the fill, shadow and ink colors.

## Drawing

Translate the context to the wrist first. The caller owns rotation. One unit is one pixel of the original 1024 × 1536 A09 stage. The hand points along local positive Y. The root is 29 units wide, including a small 3-unit overlap into the forearm. The module saves and restores canvas state.

```js
ctx.save();
ctx.translate(wristX, wristY);
ctx.rotate(wristRadians);
IrisHands.draw(ctx, {
  side: 'R', preset: 'open', palm: true, spread: 0.7,
  curl: 0.1, fingers: [undefined, 0, 0, 1, 1]
});
ctx.restore();
```

- `presets` lists the 12 IDs and Brazilian Portuguese labels.
- `defaultCurls(id)` returns a new array. Order is thumb, index, middle, ring, little.
- `resolve(cfg)` returns the effective preset, side, palm, spread, turn and digit curls. A finite digit value overrides the global curl, which overrides the preset. All normalized controls accept 0 to 1. Curl increases from extended to closed.
- `turn` adjusts foreshortening toward a side view. The front or back is selected independently by `palm`. In dorsal view, the right hand has its thumb on the positive X side and appears at image left in neutral. Changing either the anatomical side or the viewed surface reverses the silhouette.
- Poses include hand-specific presentation choices. The neutral hand uses an oblique view. Contact poses guide the index and thumb toward a common target. Extreme arbitrary settings can produce overlapping digits. This is a projected 2D rig with scripted occlusion, without collision simulation.

## Asset registration

`artifacts/hands/manifest.json` lists every preset for both anatomical sides and views. Files are named `{preset}-{R|L}-{back|palm}` in the `png` and `svg` directories.

| Coordinate system | Full size | Wrist anchor |
| --- | --- | --- |
| SVG and original stage | 144 × 132 | (72, 8) from top left |
| Transparent 4× PNG | 576 × 528 | (288, 32) from top left |
| Normalized UV | 1 × 1 | (0.5, 0.9393939394) from bottom left |

Place each image on a 144 × 132 unit plane. Relative to the wrist, X runs from −72 to 72, and downward Y runs from −8 to 124. In a Blender front view with Z upward, local Z runs from −124 to 8. Apply the same world-unit conversion as the rest of the stage. Do not mirror already-exported sides.

The two pose sheets rotate each drawing for reading. The gesture with a raised thumb uses a quarter turn. All PNG and SVG files retain the native downward orientation.

## Offline checks

Use Node with `@napi-rs/canvas` available in its module search path. To run the checks without writing output, call `node Lab/Hands/validate.cjs --check-only` from the experiment root. Omit the flag to refresh the exports, three contact sheets and `validation.json`.

The tests cover default views, binary curl combinations, 61-step closing sweeps, isolated digit changes and seeded asymmetric controls. They also verify wrist coverage, clipping, connected silhouettes, mirror agreement, repeatability and caller state restoration. Measurements use source-scale raster output. Alpha differences sum absolute coverage differences divided by 255. These are checks of local rendering behavior. Integration with the character stage and host performance are separate.
