# Iris gameplay export for Pixie

[Rehearse the export](Docs/Production.md#5-rehearse-export-and-installation-in-isolation) · [Trace the installed pair](Docs/Pixie-Lumen.md#trace-violeta-from-files-to-the-screen)

The full guides live in the IRIS checkout. In the standalone workshop archive, read `README.md` for operator steps and `cmake/IrisActors.cmake` for the game integration helper.

## What to open

The workshop keeps its source model and its gameplay derivative separate. See [the operator instructions](Violeta.md) for the button, CLI and install commands. Select **ZIP do estudo** for the original 62-joint rig. Select **Baixar ZIP da Pixie** for the gameplay pair. Deliver the latter to a game project. No API requests are required.

The Workshop offers three optimized derivatives in addition to the original. Each ZIP keeps the same runtime paths. The [geometry report](Geometry.md) describes the fixed export profiles, fidelity tests and the separate DevOps-IrisPlay build. Use one profile at a time for each actor. Switching profiles in the workshop changes the download, leaving the installed game unchanged.

The two runtime files for this 3D actor export live under `assets/npcs/<id>/`. Their names are stable across exports. [Standalone 2D and hybrid dialogue](CharacterPresentation.md) use separately authored artwork. This export does not include portraits.

| File | Consumer | Content |
| --- | --- | --- |
| `gameplay.glb` | Pixie `LoadModelGlb` | Skinned meshes, embedded materials and images, 64 joints, 21 morph weights and 22 animation clips |
| `gameplay.json` | Game controller | `iris-pixie/1` mapping, model path and digest, eye limits, wave mask, clip timings, foot contacts, turn curves, seat information and source identity |

The engine loads a project-relative GLB. The game parses the JSON. The ZIP only transports the files. Keep the workshop, API images outside the GLB, native Blender files, logs and test reports out of the game package.

## Project integration

1. Install a verified archive into the game root. A mismatched destination is preserved. A second installation of the same pair changes nothing.
2. Lumen's [asset list](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/CMakeLists.txt) includes Violeta alongside the original Iris assets. The [actor helper](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/cmake/IrisActors.cmake) validates and adds the selected pairs before `pixie_game`. Use `LUMEN_IRIS_ACTORS` for additional workshop actors. Keep any extra selections in a fresh shipping configuration and inspect its export plan.
3. Resolve `assets/npcs/violeta-api/gameplay.json` with the game's asset resolver. Resolve its `model` from the project root. Use `pixie::LoadModelGlb` and give each actor a separate `pixie::ModelInstance3D`. Bind the mapping with `titan::IrisLocomotion::Bind`. Use joint and clip lookups by name. The JSON joint indices refer to positions in the skin's joint array.
4. For each textured primitive, resolve `ModelAsset3D.materials[primitive.material].baseColor` through the texture table to the embedded image. Upload the image once and keep its GPU texture alive. Set the material copy's `albedo` to that texture for both the main camera and the mirror. Passing the bare imported surface leaves that texture unbound.
5. The [bridge player selection](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/src/BridgePlayer.hpp) assigns Violeta to the player. Iris remains a companion. Verify the checked skirt and crest, a blink, a wave and a planted turn in both views. Keep this visual acceptance separate from SDK import.

## Playback contract

The original 292-frame study stays at clip zero. The 21 gameplay clips comprise idle, eight directional walking and running cycles, one right-arm wave, three seat actions and eight left/right turns at 20, 45, 90 and 180 degrees. Play `Idle` explicitly. Apply the wave mask as an upper-body layer. Respect the gait contact phases and use the turn root curves in the controller. Clip keys encode the pose relative to that heading.

The producer bakes poses on each character's bind skeleton with a local copy of the motion routines from Lumen's `tools/iris`. It preserves original binary streams and adds two eye joints under the head. Only the painted iris layers on the expression mesh acquire eye weights. The solver estimates pivot depth and seated contact. Verify skirt and chair clearance on a new body. Hair remains attached to the head and the tail has nine joints. The package carries no live cloth or hair simulation.

## Verification record

The following results refer to the initial installation of `violeta-api`, before the default player changed. Use the [coordination map](Coordination/README.md) and current game sources for the active selection.

- The workshop and CLI produced the same verified gameplay ZIP. The exported GLB has 19 meshes, 64 joints, 21 morph weights, 22 clips and one 2048 × 3072 image referenced by four primitives.
- The native probe read the installed GLB through Pixie 0.8.0.0 development and shipping libraries. The development probe also bound Lumen's actual locomotion controller and mapping. These tests do not start the game or establish textured rendering.
- Six sampled frames of the original clip matched within 0.000001 metre. Ten loops closed. Each eye moved only its own 2,673 face vertices. The tests exercised eight turns and the wave mask.
- Lumen's isolated CMake configuration kept Iris and selected only the two Violeta files as additions. The default selection included no workshop actors. Duplicate IDs were deduplicated. An invalid ID and an absent actor both failed.
- Local reports under `evidence/pixie-native` contain model and SDK identities, motion checks and the CMake selection results. Run `tests/pixie/verify.ps1 -Glb <gameplay.glb> -Gameplay -RequireTexture` from the full workshop to repeat the native check. Specify `-SdkRoot` for a particular SDK. Omit `-RequireTexture` for actors using flat colors.

No shipping executable was produced by this handoff. The receiving project owns scene changes, material binding and exported-game acceptance.
