# Offline transfer and checks

Run from the NPC experiment directory with Blender 5.3 installed.

```powershell
pwsh -NoProfile -File Lab/Long/Bake/run.ps1
```

The inputs are `artifacts/Depth-Long/Iris-long-pose.blend` and `Lab/Long/motion.json`. The pose file is opened with auto-execution disabled. The script writes the animated `Iris-long.blend` and `Iris-long.glb` beside the original. A repeat run replaces those two generated outputs. The optional `-Smoke` switch uses synthetic motion and writes the models under this directory's `tmp` folder.

Input motion consists of 900 samples at 30 Hz, beginning on Blender frame 1. Each quaternion is an XYZW delta in glTF world axes relative to the bind orientation, indexed by frame and then by bone. Convert the vector part to Blender axes as (x, −z, y) and keep the scalar. For each joint, strip the parent's delta, change basis using the bone's armature-space bind orientation, and ensure continuous quaternion signs across samples. The armature has identity object transform. The controller also keys subtle ear and eyelid motion.

The saved native file is reopened and its evaluated world matrices are sampled. The GLB receives a separate full check of every supplied joint at every frame. This reconstructs the skin's transforms from the binary accessors, checks rotations against the input deltas and checks positions against forward kinematics using the rest joint offsets. The GLB starts at 1/30 s, and the last sample lands at 30 s. Results and input/output hashes are written to `checks.json`. The checks concern transfer accuracy and timing. Hair contacts are computed upstream, before the bake.
