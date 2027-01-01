# Iris facial rig

The runtime is `artifacts/Iris/lib/face.js`. It is a classic script with no package, browser storage, network or service requirement. Pass a decoded, fixed A09 image, preferably the 2048 × 3072 TTA upscale. All geometry uses the 1024 × 1536 space of the source.

## Rendering

```js
ctx.save();
// Use the same head transform for both calls.
ctx.drawImage(image, 0, 0, 1024, 1536);
IrisFace.draw(ctx, {preset: 'curious', gazeX: .35, viseme: 'E'}, image);
ctx.restore();
```

`IrisFace.resolve(cfg)` returns 17 numeric values. A preset supplies the starting pose. A viseme replaces the relevant mouth values. Explicit finite numeric controls have final precedence. `IrisFace.presets` and `IrisFace.visemes` each contain entries with an id and Portuguese label. `IrisFace.controls` includes the key, group, label, minimum, maximum, step and neutral value. Screen left is the viewer's left. Positive gaze X moves right and positive gaze Y moves down. Both blink controls run from open at zero to closed at one. Teeth and tongue become visible with an open mouth.

Neutral draws nothing. Gaze-only changes preserve the original eyelids and lashes. Animated eyelids use painted curves and sample the green eyes from the supplied A09 texture. Each brow follows the bangs by interpolating between short exposed strips of the reference. The module caches those strips by image identity and the most recent feature layers by canvas context. Keep the supplied image unchanged. For animation, repaint the source head and then the expression on every frame. Do not repeatedly paint new expressions over old ones.

## PNG overlays

The manifest in `artifacts/face/overlay-index.json` lists the resolved controls, preset or viseme and both matching PNGs. Relative paths start in `artifacts/face`.

- Use the 2048 × 3072 files in `full/` on an A09 plane with matching UVs.
- The matching 320 × 256 files in `overlays/` begin at (864, 320) in the upscaled image. Coordinates start at the upper left.
- Use straight-alpha PNG input and source-over compositing. Apply one expression over the reference head. Each speech file changes only the mouth and can be layered over a neutral mouth. For custom combinations of expressions and speech, render the combined controls in one call.
- The neutral and speech-rest overlays are intentionally transparent.

## Reproduce the checks

Run from the experiment root with Node and the locally installed `@napi-rs/canvas` package. The optional browser check uses local Playwright and a local Chromium executable. The test profile is disposable. No web access is needed.

```powershell
node Lab/Face/survey.cjs
node Lab/Face/proof.cjs
node Lab/Face/verify.cjs
node Lab/Face/browser.cjs
```

The proof script writes expression, gaze, blink, voice and enlarged inspection sheets. The verifier reads the exported PNGs and records source and module hashes, protected areas, changes per pose and control, eye motion and 144 deterministic mixed-control frames in `artifacts/face/checks.json`. The local browser script records its results in `chromium.json` and the unlabelled contact sheet in `chromium.png`. The browser check uses the actual script and embedded local pixel data, with page networking disabled.

## Scope

The geometry is specific to the frontal A09 head. Large turns, head reconstruction and audio timing are outside this module. The lips, changing lid contours and the small hair tips revealed by closing the eyes are hand-shaped approximations. At high magnification they may differ in line weight and edge softness from the original painting. The numeric checks cover masks, motion, neutral identity and placement. They cannot establish the artistic quality of every combination.
