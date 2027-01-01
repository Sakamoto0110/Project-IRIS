# Iris wardrobe sprites

This experiment reuses the local 2× alpha plates P11 and P12 to dress the frontal A09 skeleton. The two looks are called `sage` and `pajamas`. The original images and A09 fallback files remain unchanged.

## Runtime integration

Load `artifacts/wardrobe/<look>/atlas.json` and only the PNGs referenced by its `parts` entries. Each look provides 14 replacement sprites. `top` and `hips` are shared across both sides. The paired names are `sleeve`, `upper`, `fore`, `thigh`, `shin` and `foot`, each followed by R or L. R is Iris's right, on screen left in the reference. Missing parts use the original A09 face and hair, ears, hands and tail.

Both atlases use a logical 1024 × 1536 stage. Each PNG has twice the width and height of its drawing rectangle. The rotation origins are copied from the original A09 atlas. The optional `ink` object carries matching joint fill colors and an elbow radius. The sleeves and cuffs include their own shoulder and wrist coverage. The base outfit's additional shoulder and wrist circles should be disabled for these long-sleeve looks.

## Construction

The local Node tool uses the Canvas RGBA data from the unmodified alpha masters. Hand-placed seam guides distinguish the sleeve fabric from the torso and the trouser waist from the shirt hem. A nearby dark outline refines each cut. Rounded overlaps at elbows and knees keep the original fabric folds visible when bending. A local affine adjustment of the lower forearm brings the source cuff to the A09 wrist without stretching the upper arm. A small hidden skin bridge supports the original hands. The pajama pant stripe stays on the shin. The matching underlap on the slipper side uses the fabric immediately below the stripe.

The high-resolution neck fragment underneath the chin comes from the A09 torso. The P11 raglan collar and the P12 lapels stay on their own shirts. Small areas normally hidden by sleeves and waistbands have simple fills sampled to match nearby cloth.

## Reproduction

Run these commands from the experiment root. The only dependencies are the supplied local Node runtime, its installed canvas packages, the original body atlas and the parent renderer.

```powershell
node Lab/Wardrobe/survey.cjs
node Lab/Wardrobe/sprites.cjs
node Lab/Wardrobe/components.cjs
node Lab/Wardrobe/proof.cjs
node Lab/Wardrobe/verify.cjs
```

In each outfit directory, `poses.png` and `preview.png` show the integrated artwork at two scales. `source.png` is a reference crop and `center.png` shows the dressed A09 torso. The joint sheets magnify the two shoulders, neck, elbows, spine, wrists, pelvis, knees and left ankle. `hips-check.png` covers six leg positions.

The verification report records dimensions, hashes, alpha components, neutral pixel comparisons and the integrated motion checks. Each fixed pose must have one connected region of at least 36 pixels at half scale. Tiny isolated pixels are recorded separately. A four-unit disk around each tested joint and twenty points along each upper and lower limb are sampled for coverage. The deterministic motion probes also test these points. This verifies overlap in the sampled positions, without evaluating every possible pose.

## Limits

These are articulated 2D cutouts. Strong shoulder rotation, wide leg separation or a sharply rotated slipper can reveal a change in the fold pattern or contour at an overlap. The neutral checks compare specific protected A09 areas and specific interior garment patches. The cuff placement and hidden joins are deliberately adapted to the A09 joints.
