# Project Iris | Original PixieEngine roadmap

**Reading this roadmap.** The status and gaps below describe the original planning baseline. Use [Pixie and Lumen](Docs/Pixie-Lumen.md) for the current consumer paths, control checks and SDK selections. Engine links point to the planning revision. Game links point to the Lumen checkout reviewed for this handoff, where bindings and line positions may have changed. Later source changes alone do not establish exported-game acceptance.

**First milestone** — Walk onto the Titan bridge in an exported build of Lumen, look around in third person, approach a wall mirror, switch to first person and wave at your reflection. The same character must answer the controls and appear in the mirror.

**Status at planning time** — Planned. The acceptance target is the native game exported with a candidate PixieEngine SDK. The Editor redesign and its full test suite have a separate schedule. Keep the engine, SDK, export and consumer checks that exercise this work.

This document belongs to Project Iris, outside VAW management. PixieEngine owns reusable runtime features. Lumen owns the player bindings, character assets, mirror placement and playable acceptance scene.

[Character presentation](CharacterPresentation.md) describes standalone 2D, 3D actors and hybrid dialogue. Dialogue close-ups can stay in 3D or use illustrated 2D expressions, shot by shot. The proposed Lumen dialogue checks are separate from the first playable milestone below.

## 1. What PixieEngine needs to implement

The 17 items below cover character support and export. Section 3 lists ten additional camera requirements. The baseline is PixieEngine `131d4ed`. All items were open when this list was written. To evaluate one today, record the SDK build and the exported Lumen result against its ID.

### P0 — Animated characters in the exported game

| ID | Engine capability | Current gap | Acceptance in exported Lumen |
| --- | --- | --- | --- |
| P0-01 | Import GLB skeletons and skins | The [reader](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/src/StaticModel3D.cpp#L240) rejects skinned nodes. | Load the bridge and the original Iris together. Preserve the hierarchy, rest pose, inverse bind matrices and all 62 joints across 16 skinned meshes. |
| P0-02 | Skinning and vertex weights | [Mesh vertices](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/engine/render/include/pixie/render/3d/Mesh3D.hpp#L15) carry position, normal and UV. Add joint indices and weights. | Bend an elbow and knee. Compare weighted vertices and normals with reference poses. Returning to rest restores the original shape. |
| P0-03 | Skeletal animation playback | The static model path has no clip player. | Play, pause, seek and loop the 292-frame fixture. Compare joint transforms at the start, middle and end, including stepped and interpolated motion. |
| P0-04 | Morph targets and facial expressions | Add animated weights and morph deformation before skinning. | Read all 21 expression weights. Blink and smile during a head turn. Check the face directly and in the mirror. |
| P0-05 | Sparse glTF accessors | The [accessor reader](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/src/StaticModel3D.cpp#L110) rejects sparse data. | Load the original GLB with its 408 sparse position accessors. Compare the face against an equivalent dense reference at the same weights. |
| P0-06 | Independent control per instance | Static placements lack independent pose, clip and expression state. | Spawn two actors sharing one asset. Pause one and change its expression while the other keeps walking with its own expression. |
| P0-07 | Export animated characters | The native exporter exists. Animated dependencies and playback need end-to-end verification. | Verify the shipping package, isolate it from the source tree and launch it. The player and NPC still animate and respond to different inputs. |

### P1 — Motion, contact and attachments

| ID | Engine capability | Current gap | Acceptance in exported Lumen |
| --- | --- | --- | --- |
| P1-01 | Clip transitions and layered blending | Add reusable crossfades, masks and layer weights. | Transition from idle to walk to run and back while waving. The gait continues through the gesture and the arm blends back without snapping. |
| P1-02 | Individual bone control | Expose joint lookup, local and world transforms, overrides and release through the SDK. | Override one wrist during playback. Its fingers follow, the opposite arm keeps playing and release returns the wrist to the clip. |
| P1-03 | Real-time inverse and forward kinematics (IK/FK) | Add joint limits, reach targets, bend direction and IK/FK blending. | Sit down, plant the feet and reach for a cup. Switch control modes without a pose jump. An unreachable target leaves limb lengths intact. |
| P1-04 | Colliders bound to the skeleton | The [character capsule](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/CollisionWorld3D.hpp#L53) does not describe moving shoulders or limbs. | Raise an arm and turn the torso. Contact probes follow the animated shoulder, arm and back in the same tick, including while seated. |
| P1-05 | Hair, ear and tail physics | Recorded joint motion needs a live, per-actor solver. | Apply an unscripted turn, stop and gust. Hair clears the shoulders and back, ears settle and the tail follows the pelvis with independent damping. Check the mirror too. |
| P1-06 | Bone attachment points | Existing [model sockets](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/ModelAsset3D.hpp#L38) describe buttons. Add named bone sockets with local offsets. | Attach a cup to the hand, walk, turn and release it. The grip holds through motion and detaching preserves the cup's world pose. |

### P2 — Reuse and performance

| ID | Engine capability | Current gap | Acceptance in exported Lumen |
| --- | --- | --- | --- |
| P2-01 | Interchangeable clothing and accessories | Add compatible garment binding and accessory replacement per actor. | Swap a jacket and accessory on one of two walking actors. Its pose continues, the other actor stays unchanged and the mirror shows the new outfit. |
| P2-02 | Animation retargeting | Map joints and rest poses across rigs with different proportions. | Play one walk and wave on two differently proportioned characters. Check foot contact and arm reach. Report missing required joints clearly. |
| P2-03 | Geometry, skeleton and simulation levels of detail (LOD) | Add independent controls for mesh density, active bones and simulation rate. | Move an NPC away and back. Log each level separately, preserve clip time and verify continuity of the face, hands, hair and attached prop. |
| P2-04 | Multi-NPC optimization | Measure and reduce per-actor update and rendering cost. | Replay the same bridge route before and after optimization with increasing NPC counts. Compare frame times, memory and pose quality with the mirror visible and hidden. |

## 2. Player controls in Lumen

The agreed controls are third person on entry, eyes and head leading the body, hold **Alt** for free look, **L** to wave, **Z** to center and **X** to switch perspective. The tuning values and transition details below are proposed defaults for the first playable build.

| Input on foot | Expected response |
| --- | --- |
| Mouse | Look immediately. Eyes lead, the head follows, then the body turns after a small horizontal angle. |
| W / S | Walk forward or backward relative to the body. |
| A / D | Strafe left or right. Hold Shift to run while moving. |
| Hold Alt + mouse | Look independently of the body. Keep walking on the same heading while W is held. |
| Release Alt | Ease the gaze and camera back toward the body's forward direction. Keep the feet on their current heading. |
| Z | Face straight ahead and level the pitch immediately. Preserve perspective, chosen shoulder and preferred distance. |
| X | Blend between third and first person once per press. Preserve body heading, movement and the current action. |
| L | Play one visible wave, then blend back. Walking and looking around continue during the gesture. |
| Mouse wheel | Adjust third-person follow distance. Remember it across perspective changes. |
| Middle mouse button (proposed) | Switch between left and right shoulder in third person. Pressing the wheel leaves zoom unchanged. |
| E | Preserve nearby interaction, including sitting down and standing up. |

### One action per input

Use named actions in the runtime. Keep the letter assignments in Lumen. **L, Z and X take priority for the player.** The older Lumen shortcuts may move. Audit their bindings in [DrivePanel.hpp](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/src/DrivePanel.hpp) and [TargetPanel.hpp](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/src/TargetPanel.hpp), choose available replacements where needed and update the game's help and control tests together.

Default to captured mouse look while walking. Give visible UI, seated interaction and spectator modes their own input ownership. Returning to the character restores the previous perspective, shoulder and distance. Clear held input on focus loss, release capture and discard the first stale mouse delta on return. One press must never trigger both a panel action and a character action.

## 3. Camera and gaze

The critical change is to separate **view direction**, **body heading** and **the final animated pose**. The original `CdcView::Walk` built the walking axes from the camera yaw. Use body yaw for those axes so a glance cannot steer the character. In the reviewed Lumen revision, follow [the movement calculation](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/src/CdcView.hpp#L371) into `character_.MoveDirection`.

### Normal look

1. Apply mouse movement to the view. Aim the eyes and head along the viewing direction. In third person, the character looks toward what the player is observing, even though the camera sits behind the character.
2. Measure the shortest signed horizontal angle from the body to the view. Small glances leave the pelvis and feet facing forward. Vertical look alone never turns the feet.
3. Start a smooth body turn when that angle exceeds the follow threshold. Preserve the requested view direction as the body catches up. Reduce the head offset by the amount the body turned. Use a smaller stop threshold to prevent oscillation.
4. Start testing with **12° to engage and 6° to settle**. Expose both values, turn speed and pose limits as tuning data. A 5° glance should leave the feet still. A sustained 30° look should turn the body without a second camera rotation.

### Free look and perspective

- **Alt down** suspends body follow, including an unfinished turn. Continue to accept movement input. In third person the camera can orbit 360°. Eyes, neck and optional upper-spine rotation stop at the rig's comfortable limits. Avoid a left-to-right head snap when crossing the rear direction.
- **Alt up** starts a smooth return to body forward. Keep body follow suspended during the return so looking behind never makes the player turn around. Fresh mouse input takes over from the current view without a jump.
- **First person** places the camera at a stabilized eye anchor. Under Alt, constrain the view to the reachable head and torso range. Looking down reveals the body. Hide any obstructing head or hair geometry only for the local eye view.
- **X during free look** keeps Alt active. Ease an unreachable third-person angle into the first-person limits without rotating the character. Keep using the current view as the starting point if X is pressed again during the transition. Ignore keyboard auto-repeat.
- **Z during free look or return** cancels the current orbit offset and any residual camera motion immediately. Further mouse movement stays independent while Alt is held.

### Ten camera requirements and acceptance checks

PixieEngine owns camera motion, constraints and per-view visibility. Lumen selects the bindings and tuning. Run each check in the exported build during the numbered case in section 5.

| ID | Capability | Exercise in Lumen | Pass condition |
| --- | --- | --- | --- |
| CAM-01 | Camera collision | **06** · Back toward a wall and orbit beside a railing with Alt held. | The camera moves closer before any corner of its near plane crosses the obstacle. The character stays put when only the camera moves. |
| CAM-02 | Distance recovery | **06** · Walk into the open after the camera has moved closer. | The camera returns smoothly to the requested distance without a jump, overshoot or repeated bouncing. |
| CAM-03 | Shoulder switch | **03** · Swap shoulders during free look, first in the open and then beside a wall. | Framing moves across the character without changing view direction, body heading or zoom. If the selected side is blocked, the camera moves there once clear. |
| CAM-04 | Camera inertia | **04** · Start running, stop abruptly, release Alt and press Z during the return. | Follow motion eases in and out. Mouse look stays responsive. Z cancels the return in the same update with no drift on the next frame. |
| CAM-05 | Third-person zoom | **06** · Scroll to both distance limits. Change zoom again while a wall restricts the view, then walk away. | Zoom changes follow distance within bounds. It preserves field of view and perspective. After clearance the latest wheel setting takes effect. |
| CAM-06 | Vertical limits | **02** · Move the mouse past both pitch limits in each perspective, with and without Alt. | Pitch stops before inversion. The horizon stays upright, feet do not turn from pitch alone and reversing input moves the view immediately. |
| CAM-07 | Perspective transition | **05** · Hold Alt, orbit until the camera faces the character from the front, press X, then press X again halfway through. | Position and orientation change continuously, even on reversal. The camera clears nearby walls and never shows the inside of the head. Alt stays active and walking direction stays unchanged. |
| CAM-08 | Visible first-person body | **07** · Look down at the torso and legs, then face the mirror and wave. | The body and waving arm belong to the same pose seen in the mirror. The reflection retains the whole head and hair even when the eye view hides them. |
| CAM-09 | Adjustable head bob | **01** · In first person, walk, run and stop. Repeat with camera bob set to zero. | A subtle step motion follows gait and settles at rest. At zero the camera has no added bob. The body's gait and its reflection keep animating. |
| CAM-10 | Camera state preservation | **08** · Choose a shoulder and distance, press X twice, sit and stand, then enter and exit another view. | Each round trip restores the selected perspective, shoulder, preferred distance and bob setting. A temporary obstruction never overwrites these preferences. |

Keep the requested shoulder and distance separate from the current camera position. Smooth the desired movement, then check the path and near plane for collisions on every frame, including shoulder changes and perspective transitions. Shorten the path immediately when blocked. Apply smoothing on recovery. Reflect the final, collision-adjusted camera across the mirror plane so both views stay synchronized.

## 4. Delivery sequence

The first playable build must pass the seven P0 checks in section 1 and the eight cases in section 5, which include CAM-01 through CAM-10. Implement the gaze and wave controls needed for that build. P1-01 and P1-02 extend those controls to arbitrary clips and joints through the public SDK.

### Iris files in the Lumen checkout

For new workshop actors use the [Pixie export pipeline](PixieExport.md). Violeta is installed separately at [assets/npcs/violeta-api](https://github.com/Sakamoto0110/Lumen/tree/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/violeta-api). The original studies below remain the historical acceptance fixtures.

Start at [Lumen/assets/npcs/NPC-2.8-20261229](https://github.com/Sakamoto0110/Lumen/tree/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229). The owner copied the experiment artifacts directly into this directory. The paths below start there. Two files share the name `Iris-depth.glb`. Keep their parent directories when selecting assets.

| Test | File | Joints | Use |
| --- | --- | --- | --- |
| P0 | [Depth/Iris-depth.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb) | 62 | Original body, face and animation reference. Start here. |
| P1 | [Depth-Long/Iris-long.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth-Long/Iris-long.glb) | 248 | Compare recorded long hair with live simulation. |
| P2 | [Depth-Hair/Iris-depth.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth-Hair/Iris-depth.glb) | 106 | Short hair, level 0, close view. |
| P2 | [Depth-Hair/Iris-game.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth-Hair/Iris-game.glb) | 106 | Level 1, nearby NPC. |
| P2 | [Depth-Hair/Iris-distance.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth-Hair/Iris-distance.glb) | 106 | Level 2, reduced detail. |
| P2 | [Depth-Hair/Iris-crowd.glb](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/assets/npcs/NPC-2.8-20261229/Depth-Hair/Iris-crowd.glb) | 106 | Level 3, distant NPCs. |

**Handoff to the game.** For the P0 playback test, Lumen must declare `assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb` in `lumen_assets` and request that same project-relative path through the SDK. PixieEngine receives the path from the game. Keep character names and workstation paths out of the engine. Copying files into the checkout does not register them with the exporter.

**Package selection.** The six GLBs total 46.02 MiB and contain their own playback data. Select only the models needed for the run. Declare any extra gameplay clips, rig mappings and live simulation data separately. Exclude the gallery, Blender scenes, recordings, reports, static pose snapshot and `Iris-PNG/Iris-recovered.glb`, which duplicates the long-hair model. The six original studies use a manual handoff. Verify the selected inputs are available in the build checkout before export.

### P0 — Play an animated GLB through the public SDK

Extend the [model data](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/ModelAsset3D.hpp) while preserving static bridge loading. Use `Depth/Iris-depth.glb` as the reference asset for P0-01 through P0-06.

- Decode `JOINTS_0` and `WEIGHTS_0`. Support the fixtures' `STEP` and `LINEAR` translation, rotation, scale and weight channels. Reject invalid indices or malformed animation data with an actionable load error.
- Share immutable model data. Give each actor its own clip time, pose, expression weights and visibility. Expose playback, pause and seek through the SDK.

### P0 — Put the player behind the controls

Build the look controller on the existing [3D camera](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/CameraFollow3D.hpp), [action input](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/ActionInput.hpp) and [character motor](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/runtime/include/pixie/runtime/CharacterMotor3D.hpp). Expose a camera obstruction query and control of the eye, neck, upper-body and arm pose. Lumen supplies idle, walk, run and wave motion plus the rig mapping. The reference clip demonstrates playback and does not establish a complete locomotion set.

Blend the wave on the arm and upper body while gait and head tracking continue independently. Keep the player pose in world space when switching cameras. The first-person camera must not inherit every small step, blink or hair movement.

**Exit test** — Pass the movement, look and gesture cases in section 5 in the exported game. Confirm that an NPC using the same model remains independent.

### P0 — Add a working wall mirror

Lumen places a full-length mirror prop on an accessible solid wall of the bridge. Leave room to step back and sidestep. Keep doors, stairs, windows and walking routes clear. Put one recognizable asymmetric detail beside the mirror to make orientation easy to check.

PixieEngine provides a planar reflection view. Reflect the active camera across the mirror plane, clip geometry behind it, account for reversed winding and render into a [depth-backed target](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/engine/render/include/pixie/render/RenderTarget.hpp). Restrict the result to the mirror surface. Exclude the mirror itself and screen UI from the reflection pass.

Use one evaluated pose for both views. The reflection includes the complete player, face, hair, clothing, other visible actors and surrounding room. An eye-view visibility mask must not remove the player's head from the mirror. Render both views from the same simulation tick without advancing animation twice.

**Exit test** — Moving sideways changes the reflected room with the correct parallax. In first person, the player sees their face turn and hand wave in the mirror. An off-screen object in front of the mirror can appear in the reflection. A flipped screen image cannot pass this test.

### P1 — Live motion and contact

- Add clip transitions, bone attachments and IK/FK control. Use a reachable seat and a handheld prop to verify foot placement, grip and release in Lumen.
- Drive hair, ears and tail per actor. Evaluate body animation and IK, update moving shoulder and torso colliders, advance the guide chains, then skin once for both views.
- Use `Depth-Long/Iris-long.glb` to check 248 joints, including 186 hair joints driving 1,536 visible strands. Its 900 frames contain recorded motion. Disable the recorded hair channels for live simulation. Turn at unpredictable times and vary the wind while walking. Check shoulder and back contact from both the camera and the mirror.

### P2 — Reuse and scale

The four short-hair assets in `Depth-Hair/` share a 106-joint rig. They demonstrate geometry switching only. For P2-03, also record the number of evaluated joints and the simulation update rate. For P2-04, report median and 95th-percentile frame time, animation and reflection costs, peak memory and visible defects on the same hardware. Use those results to propose crowd budgets.

## 5. Acceptance run in exported Lumen

Start the shipping executable on the Titan bridge. Use the same package throughout. Run the main action and the listed camera checks in each case. Restore the starting perspective before the next case.

| Case | Action | Pass condition |
| --- | --- | --- |
| 01 · Entry (CAM-09) | Start on foot. Walk, strafe, reverse and run. | Third person opens behind the visible character. Gait and travel agree. |
| 02 · Gaze (CAM-06) | Make a small glance, then a larger turn in each direction. | Eyes and head lead. Feet turn only after the threshold. The view stays stable as the body catches up. |
| 03 · Free look (CAM-03) | Hold W, then Alt. Orbit through the rear direction and release Alt. | Travel stays straight, the head stops naturally and the camera returns smoothly. The body never turns toward the last orbit angle. |
| 04 · Center (CAM-04) | Look up and sideways with Alt, press Z and keep moving. | View centers immediately. New mouse movement stays free until release. |
| 05 · Switch (CAM-07) | Press X while moving, then hold Alt and look around. Look down. Press X again. | First-person free look respects joint limits. The torso is visible without facial geometry crossing the lens. Third-person distance returns. |
| 06 · Contact (CAM-01, CAM-02, CAM-05) | Back toward a wall, walk up the stairs, then step into the open. | Camera clears obstacles without clipping, jitter or a forced perspective switch. Distance recovers. |
| 07 · Reflection (CAM-08) | Face the mirror. Sidestep while waving with L. Press X mid-wave. Repeat from first person. | Reflected perspective, head, face, hair and hand agree with the world pose. Each press plays one wave that survives the switch. Feet keep moving. The mirror contains no HUD. |
| 08 · Input ownership (CAM-10) | Sit and stand, enter and exit another view, then switch apps while holding Alt. Try the remapped panel controls. | Every action fires only in its own context. No stuck free look, lost cursor, unexpected wave or camera jump. |

## 6. Release evidence

1. Build the engine and run focused importer, animation, camera, reflection and static-model regression tests. Publish a candidate SDK locally and record its identity. Check the [workspace SDK](https://github.com/Sakamoto0110/PixieEngineWorkspace/blob/eda92e4e2e5bd1dec16a07e649d7d0d2c598df02/composition.json) and [Lumen preset](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/CMakePresets.json) explicitly. Their current selections differ.
2. Build Lumen against that candidate. Declare every directly loaded character, clip, material and mirror dependency through [the game's asset list](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/CMakeLists.txt#L72). Use the candidate's paired [native exporter](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/docs/game-export.md#L45) for shipping and verification.
3. Launch the exported executable in an isolated folder with no access to source assets. Confirm the bridge, player and mirror work without the Editor, Blender, a development host or a network service.
4. Record the engine and Lumen revisions, SDK identity, export verification, hardware, resolution, frame times and results for cases 01–08. Report CAM-01 through CAM-10 individually, including the shoulder binding and camera settings used. Keep a short continuous capture of the mirror sequence in both perspectives. Report engine tests, package verification and visual acceptance separately.
5. For each capability in the current milestone, record its ID, result, evidence location and any remaining limitation. Keep untested items open. The eight player cases cover the first playable build. Later milestones have their own acceptance checks in section 1.

Use the exporter from the candidate SDK, a fresh work directory and a separate output folder. Keep the verification manifest in the work directory.

```text
pixie-export --sdk <sdk> --identity
pixie-export --sdk <sdk> --work <work> <Lumen-project-folder> <output>
pixie-export --sdk <sdk> --verify <work>/export-manifest.json <output>
```

Check the export manifest against the selected files in section 4. A passing build loads its packaged assets with both the original experiment directory and the Lumen checkout unavailable.
