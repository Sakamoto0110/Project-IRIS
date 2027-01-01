# Small head turns for Iris A09

This offline study gives the existing front-facing Iris rig a modest change of viewpoint. The integrated app uses the same classic script as the study. The source for this study is `artifacts/HeadTurn/head-turn.js`.

## What the source shows

A09 supplies the frontal silhouette, visible hair and ears, eye positions, mouth, chin, neck colors and the order of the bangs over the face. The renderer uses the hand-traced A09 `hairFace`, `earR` and `earL` layers, plus the existing `IrisFace.draw` expression renderer. These use 1024 × 1536 logical coordinates. The reference texture is 2048 × 3072. In the browser the app can reconstruct its face sampling canvas from the embedded head layer alone.

## What the study estimates

* The front drawing contains no measured depth, camera calibration, rear view, or side view. The camera center of (508, 202) and focal length of 980 logical pixels are design choices.
* A smooth shell estimates the depth of the cranium and blends into shallower ear roots, curved cheeks and a narrower jaw. Local relief approximates the bridge of the nose, eye sockets, brow ridges, lip area, bangs and side locks.
* Each source location is placed on its original camera ray at its estimated depth. Yaw rotates around the vertical axis first. Pitch then rotates around the horizontal axis. A perspective divide returns screen coordinates. The nose moves farther than the chin when the head turns.
* For each nonzero view, an inverse mapping finds intersections between the camera rays and the rotated shell. A scalar Newton iteration solves a grid spaced eight physical pixels apart. The CPU interpolates the coordinates within each cell and samples the composed 2× texture. The alpha calculation premultiplies partial coverage at hair and ear edges.
* The hair behind rotating ears and the extension of the neck shadow under a raised jaw are hand-drawn continuations of visible contours and colors. The original source does not show those hidden patches.

The method preserves the drawn shading and existing expression layers. It cannot reveal the far side of the nose, reconstruct the back of the skull or relight the face. At the limits, the farther eye and loose hair strands compress and can soften. Keep the supplied angle limits. The neutral path bypasses the resampling step.

## Interface

Load `face.js` before `head-turn.js`. The host applies global posture, then the head transform about A09 neck point (509, 282). The following call replaces the ear, hair and face draws inside that transform.

```js
IrisTurn.draw(ctx, {
  ...q,
  face: state.face,
  supportEars: true,
  supportNeck: true
}, set.reference, set.base);
```

| Field | Unit and range | Meaning |
| --- | --- | --- |
| `yaw` | −12° to +12° | Positive turns the nose toward screen right |
| `pitch` | −8° to +8° | Positive looks down |
| `earR` / `earL` | −28° to +18° / −18° to +28° | Relative ear rotations. R is Iris’s right, at screen left |
| `head` | −28° to +28° | Existing local roll. Applied by the host |
| `nod` | −6 to +11 logical pixels | Existing vertical offset. Applied by the host |
| `breath` | −1 to +1 | Existing torso stretch. Applied by the host |
| `face` | Existing IrisFace configuration | Preset, viseme and numeric controls |
| `supportEars` | Boolean | Enables the rear crown when the ears swivel at zero camera angles. A nonzero turn includes this support automatically |
| `supportNeck` | Boolean | Extends the collar’s skin shadow beneath the chin when the head moves. Requires the same local head, nod and breath values the host used |

All numeric values default to zero. The study recommends a 0.5° UI increment while accepting continuous interpolation. `IrisTurn.limits` contains the yaw and pitch limits. `normalize` returns the bounded projection, ear and expression inputs. `project([x,y],cfg)` returns the local projected coordinates for any A09 point. `landmarks(cfg)` returns nominal positions for the face center, eyes, brows, nose, mouth, chin and ear roots. These points follow the shell. Gaze and mouth opening can move a feature within its projected region. Apply the same host head transform to obtain world coordinates.

The optional lower-level helpers `crown(ctx)` and `neck(ctx,cfg)` draw the inferred rear hair and neck support. The normal call already includes them. With both supports omitted and zero camera angles, the system directly draws the original ears and face even if the ears rotate. With both supports enabled, the stationary pose still matches the original. The optional moving-ear and raised-neck patches intentionally fill gaps in the original cutouts.

Use decoded, origin-clean local images. The projected path reads a small canvas. Reuse an immutable atlas object and reference image across frames. A weak per-atlas cache retains the last texture, camera mapping and projected result. Replace the atlas object when changing its images.

## Reproduce offline

From the experiment directory, use the existing local Node installation, `@napi-rs/canvas`, Playwright and Chrome. The browser run uses an offline context, blocks service workers, disables background networking, and reads the scripts and images from disk.

```powershell
node Lab/HeadTurn/proof.cjs
node Lab/HeadTurn/checks.cjs
node Lab/HeadTurn/browser.cjs
node Lab/HeadTurn/poses.cjs
```

Pass an alternative local Chrome executable path as the first argument to `browser.cjs` if needed. The pose check expects the integrated `artifacts/Iris/lib/turn.js` to match the study byte for byte.
