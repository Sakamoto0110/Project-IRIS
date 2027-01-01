# Iris A09 · Blender 5.3

Open `Iris.blend`. The saved Layout starts in Pose Mode, with the camera looking straight at the artwork and Wrist.R selected. Allow Material Preview a moment to compile. The file contains all 92 images and works with automatic Python execution disabled.

## Try a pose

1. Click a wrist ring, press G and move it toward the shoulder. Left-click to confirm. Press R to orient the hand. Ankle rings work the same way.
2. Move the corresponding orange diamond across the line between the shoulder and wrist to reverse the bend. Use the same gesture between the hip and ankle for a knee. A straight limb has to bend before the side change is visible.
3. With the wrist selected, open the Item sidebar with N if needed. Expand Properties. The same controls appear in Bone Properties under Custom Properties. Set Pose to 2 for an open hand or 3 for a fist. Palm shows the other surface. Front places the forearm and hand in front of the shirt.
4. Select the large oval around the head to set Expression, Speech, Blink.R or Blink.L. Select the double arrow below the feet and enable Backdrop to include the room and contact shadows.
5. Press F12 to render a 2048 × 3072 PNG. With Backdrop off the scene exports RGBA. Save the still from the Render Result with Image → Save As.

The character's right side (.R) appears at image left. Blue controls belong to .R and gold to .L. The active control turns white. Use Numpad 0 to return to the camera and the Show Overlays toggle if the handles are hidden.

## Control map

| Control | Gesture | Effect |
| --- | --- | --- |
| Root | G or R | Carry all targets and artwork together |
| Hips | G or R | Move the pelvis while wrist and ankle goals stay fixed |
| Torso, Head | R | Turn the chest or tilt the head |
| Shoulder.R/L | G | Adjust the arm root and shirt seam |
| Sleeve.R/L | R | Trim the angle relative to the upper arm |
| Wrist.R/L, Ankle.R/L | G or R | Move the two-link IK goal or rotate the hand or shoe independently |
| Elbow.R/L, Knee.R/L | G | Choose which side of the limb bends |
| Ear.R/L, Tail.01–06 | R | Tilt one ear or bend the tail progressively |

Wrist Pose values are 0 original A09, 1 relaxed, 2 open, 3 fist, 4 point, 5 peace, 6 wave, 7 pinch, 8 thumbs-up, 9 OK, 10 call, 11 horns and 12 paw. The original A09 hand has a single view. Other poses have palm and back variants.

Head Expression values are 0 neutral, 1 smile, 2 happy, 3 laughing, 4 wink, 5 curious, 6 shy, 7 smug, 8 skeptical, 9 determined, 10 angry, 11 sad, 12 worried, 13 startled, 14 sleepy and 15 blink.

Head Speech values are 0 rest, 1 A, 2 E, 3 I, 4 O, 5 U, 6 F, 7 L and 8 M. Values above zero replace the expression's mouth. Blink.R and Blink.L close the eyes independently.

## Pose examples and editing

Timeline markers select held poses. Frame 1 is neutral, 24 waves, 48 shows a peace sign, 72 points while speaking, 96 gives a thumbs-up and 120 resets. The examples use constant interpolation. There is no automatic tween between these examples.

Use Save As before editing. To retain an edit when changing frames, key the transformed controls with I. Hover each changed custom property and press I to key that value as well. To start an empty animation, go to frame 1 and unlink the example action in the Action Editor. The example action has a fake user and remains available. Alt+G and Alt+R reset a selected transform.

## Scope

This is a front-facing 2D cutout rig. The arms and legs preserve their lengths. A goal outside the reachable annulus continues to move while the limb stops at its physical limit. Rotate the selected wrist or ankle to turn its artwork independently. Extreme rotations or crossed limbs may reveal the edge of a drawing. Use modest adjustments to shoulders, ears, head and sleeves. The hand and facial libraries are discrete drawings. The separate Canvas hand rig supplies individual finger curls.
