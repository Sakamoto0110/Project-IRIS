# Character presentation in Project Iris

**Design decision.** Iris supports three workstreams. A character can have 2D artwork, a 3D model or both. In a 3D game, the author can choose either close-up style for each shot, including when both assets are available. A conversation can stay entirely in 3D or combine the two styles.

| Close-up style | How the shot works | Example |
| --- | --- | --- |
| Animated 3D | Frame the live actor closely. Use the rig, gaze, facial animation and scene lighting. | The camera follows the speaker as she turns toward the player and smiles. |
| Illustrated 2D | Show artwork matching the current actor and outfit. The artist controls the expression directly. | A drawn reaction emphasizes a moment of surprise before the next 3D shot. |

Camera distance determines framing. The dialogue author chooses the presentation independently.

This document defines the intended behavior. The hybrid sequence below is a proposed acceptance test for exported Lumen. Runtime support remains to be verified.

## 1. Standalone 2D

Keep the original illustrations as source assets. Produce sprites, portraits, expression variants and dialogue illustrations as needed. A 2D character can appear in a visual novel, a story panel or a conversation without a mesh, skeleton or Blender project. A character with a 3D model can still use this same artwork independently.

**Acceptance.** Load a 2D-only speaker, change the expression during a line and advance the conversation. Verify the face, outfit and framing remain consistent. The sequence must work with no 3D files for that speaker.

## 2. Characters in the 3D world

Use the rigged actor for movement, interactions, gestures, gaze and reflections. For a 3D dialogue close-up, keep the camera on the actor and animate the eyes, face and head through the line. The [geometry profiles](Geometry.md) select mesh detail independently of the dialogue presentation.

**Acceptance.** In exported Lumen, play an entire conversation in 3D. Frame the face closely and check the blink, gaze, smile and head turn. Repeat with matching 2D artwork available. Both runs must keep the chosen 3D shot. The [PixieEngine roadmap](ForPixie.md) covers camera, movement and mirror checks. The [gameplay export](PixieExport.md) describes the model and animation files.

## 3. Hybrid dialogue during 3D gameplay

Use illustrated close-ups for selected exchanges. The dialogue sequence chooses when to switch. Moving the camera close to an actor during ordinary gameplay should leave that actor in 3D.

| Moment | What the player sees | What the game preserves |
| --- | --- | --- |
| Approach | The NPC in the 3D world | The active actor, current appearance and gameplay camera |
| Begin in 3D | A close-up of the animated speaker | The live pose, gaze, lighting and chosen framing |
| Switch to an illustrated shot | A 2D portrait of that speaker | The same actor in the scene, with one visible face in the dialogue framing |
| Deliver a line | The portrait changes expression with the line. Blinks, mouth shapes and small gestures can add motion. | Speaker identity, outfit, gaze direction and dialogue progress |
| Continue in 3D | A close-up of the same actor delivering the next line | Expression, direction of gaze and position in the conversation |
| Return to play | The 3D actor at the end of the exchange | World position, any story changes, camera mode and input ownership |

The portrait may appear over the live 3D scene with a softly blurred background. Camera movement, blur and the choice between complete illustrations and layered artwork are presentation options.

### What both representations share

Use the same character identity and active appearance when selecting the portrait and the world actor. Match facial proportions, eye colors and laterality, hair, ears, outfit, accessories and any visible tail markings. Keep expression intent independent of how each representation draws it. A smile can select an illustrated expression in 2D and drive several facial weights in 3D.

**Proposed fallback.** If the matching expression is missing, use an approved neutral portrait of the same appearance. If the current outfit has no matching portrait, keep the speaker in 3D for that exchange. A 2D-only conversation can retain its last matching portrait. Never substitute another speaker or silently change the outfit.

### Acceptance in exported Lumen

1. Approach Violeta with both representations available. Begin with a neutral 3D close-up. Switch to an illustrated close-up for a surprised reaction.
2. Return to a smiling 3D close-up while the conversation continues. Keep similar framing across all three shots. Check Violeta's cheek and chin contours, silver hair, star clips, eye color, graphite blazer and violet bow across both transitions.
3. Change speakers and return to Violeta. Verify the portrait follows the active speaker. If a mirror is visible, it reflects the world actor and excludes the dialogue overlay.
4. Finish the conversation, then repeat and interrupt it. Check camera and input restoration in both first and third person. Confirm the NPC remains in place and gameplay resumes without a duplicate actor.
5. Try an outfit without matching artwork. Record the fallback and verify the conversation can still finish offline.

Keep a continuous recording of entry, expression changes and return to play. Review likeness separately from the technical checks. An exported model that loads successfully still needs visual review against the illustration.

## Future research on emotional performance

**Recorded for later exploration.** This idea adds no implementation work or release requirement to the current roadmap.

Explore how well the player reads a strong reaction when the character moves between very different poses. Compare the same exchange in continuous 3D and in a hybrid cut. Keep the line, framing and duration consistent. In both versions, let the gaze, head, shoulders, hands, ears and tail react at different times. Check how the character shifts weight and settles into the next pose.

For the hybrid version, use the posed 3D actor as a composition reference for an illustrated reaction. Try a still illustration and a layered 2D version with subtle breathing, blinking and hair movement. Match the pose and gaze when returning to 3D. Ask viewers which emotion they read, when they recognized it and whether a movement or cut distracted them. Keep fully animated 3D and illustrated close-ups available as artistic choices.
