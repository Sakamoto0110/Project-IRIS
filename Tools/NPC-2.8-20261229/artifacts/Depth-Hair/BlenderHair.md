# Iris hair in Blender

## Watch the animation

Open **Iris-depth.blend** and press **Space**. The action includes hair rotation keys on all 292 frames at 24 fps. Script execution can remain disabled. The exported clip can play in a glTF animation player without Blender. An imported clip plays the recorded motion. A runtime that needs to respond to new head movements needs its own solver.

## Pose the character

1. Open **Iris-pose.blend** in Blender 5.3.1. Keep the armature in **Object Mode** or **Pose Mode**.
2. In the **Scripting** workspace, select **IrisHair.py** in the Text Editor, put the pointer over the text and press **Alt+P** once. If the workspace uses another layout, change any area to a Text Editor to run the same text. You can also open the sibling script from disk.
3. Return to a 3D View. Press **N** and open **Iris → Cabelo solto**. Select the head control in Pose Mode, rotate it by about 25° and stop. The ends should follow a little late, pass their resting position and settle. Orbiting the viewport alone leaves the character still.
4. For passive movement while posing, try **Brisa** around 0.25. Return it to zero to see the hair settle at rest.

The script runs in the current session. It does not install an add-on, use a network service or change auto-execution settings. Reopen the pose file and run the text again for a new session.

| Control | Behavior |
| --- | --- |
| Soltura | Scales the response to movement, tilt and wind. The default is 1. |
| Amortecimento | Higher values reduce the rebound. The default is 0.53. |
| Brisa | Adds an optional breeze, including at rest. It starts at zero. |
| Parar e restaurar | Stops the solver and restores the hair rotations captured on activation. The body keeps its current pose. |
| Congelar nesta pose | Stops the solver and leaves the current hair pose available to edit, save or key by hand. |
| Ativar movimento | Starts from the current manual hair pose. |

For direct strand editing, stop or freeze the controller first. Expose the **09 · Hair dynamics** bone collection, then rotate a **Hair.XX.A** root or **Hair.XX.B** tip in Pose Mode. Save a copy of the file to keep your own changes. Stop before changing armature structure in Edit Mode. The live controller pauses outside Pose and Object modes and during rendering. It also refuses an active action that already contains hair keys. Body-only animation can drive the live preview without inserting keys.

## How the motion works

The 22 guides have two deforming links each. Each link samples world motion of its neutral tip, including motion due to head rotation. A filtered acceleration drives damped springs with distinct root and tip frequencies. Tilting the head changes local gravity. The fringe moves less than the loose strands. The solver integrates in substeps up to 1/120 s and uses quaternion swing to preserve bone lengths. It sleeps after settling and wakes on movement or control changes.

The one-sided limits are tuned to this haircut and restrict inward swing toward the head. They approximate contact. Extreme angles, new hairstyles, nearby hands and clothing may still intersect. The preview uses elapsed time, so abrupt timeline scrubs and low frame rates can change its response. The sample animation uses fixed steps and eases into matching neutral endpoints.
