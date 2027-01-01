# Violeta and Iris acceptance on the Titan bridge

Both drivers use the exported game and the [player controls](https://github.com/Sakamoto0110/Lumen/blob/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/README.md#player-controls).
Use Python 3.10 or later on Windows 10 or 11. The scripts need only the standard
library. Build and verify the packages separately, then use a fresh evidence
directory outside every package. These scripts never build, patch or copy a game.

## Inspect or test the routes offline

```powershell
python -B tools/iris-acceptance/run.py --plan --cases 07 08 violeta
python -B -m unittest discover -s tools/iris-acceptance -v
```

The offline tests use in-memory replies and mock Windows handles. Neither command
opens an application. Both live drivers accept a space-separated list of names
or two-digit IDs after `--cases`. Leave this option out for cases 01–08.
The optional Violeta demonstration is available through MCP as `violeta` or `09`.

## DevOps through PixieMcp

Set `$bridge` to the local PixieMcp DLL or executable, `$privateSdk` to its
matching SDK root and `$dev` to the isolated test bundle directory containing
`pixie-test-build.json`. PixieMcp requires the local-development Release profile
for this bundle. Use a fresh child directory of `$evidence` in each example.

```powershell
python -B tools/iris-acceptance/run.py --mcp $bridge --sdk $privateSdk --project $dev --output "$evidence/mcp" --cases entry reflection
```

The driver checks the private SDK and bundle metadata and requires both Iris
models and the gameplay mapping. PixieMcp checks the complete inventories and
opens the player. The client initializes MCP over local stdio, discovers tools,
checks `world.hello`, pauses once and resets the session before each case.
Keys, mouse buttons, cursor motion and wheel input are consumed by explicit
60 Hz steps. The player runs in the same process for the selected cases.
The driver stops on an uncertain command and never retries a mutation.

`run.json` records the engine identity, file hashes, case results and PNG
receipts. `receipts.jsonl` contains each request and its native reply.
`host.log` holds PixieMcp and player diagnostics. Each file in `captures` must
match the PNG returned through MCP, its framebuffer size and the requested tick.
Round-trip time includes rendering, readback and communication. Use game
telemetry for frame cost.

The mirror sequence covers five simulated seconds including both endpoints.
`--mirror-fps 12` gives 61 uniformly spaced frames. Use `--mirror-fps 0` for
eight stills of the same action. Input event timing is independent of this choice.

## Graphics options

Run `--cases graphics` (case 10) on either driver. The menu route captures stills
only. It covers input ownership, all four SMAA presets, maximum MSAA, the
one-pixel minimum, the maximum preview, a combined 75% scene, movement after
resume, 125% supersampling and reset. The largest preview stays unapplied
because the combined allocation can be larger than the available VRAM.

```powershell
python -B tools/iris-acceptance/run.py --mcp $bridge --sdk $privateSdk --project $dev --output "$evidence/graphics" --cases graphics
python -B tools/iris-acceptance/shipping.py --require-violeta --profile shipping --project $shipping --output "$evidence/graphics-shipping" --cases graphics
```

The native trace includes `graphics` on every frame. Its `internal` and `output`
sizes separate the actual render target from the window. The native screenshots
capture the scene before the HUD. Inspect the MCP PNGs to review the menu.

### Native frame cost

Run [graphics_benchmark.py](graphics_benchmark.py) once per export, one process
at a time. Set `$shipping` to the isolated Shipping folder containing
`Lumen.exe`. Keep the GPU, driver, power settings and background load the same.
The commands below use the defaults.

```powershell
python -B tools/iris-acceptance/graphics_benchmark.py --profile devops --project $dev --output "$evidence/bench-dev"
python -B tools/iris-acceptance/graphics_benchmark.py --profile shipping --project $shipping --output "$evidence/bench-shipping"
```

Each run uses a private Windows desktop, 1280×720 output, 60 simulation updates
per second, an uncapped frame rate and VSync off. Violeta stays stationary
during each sample. The route starts at the entrance, faces the NPCs, then
walks to the mirror and switches to first person. The driver applies settings
through Escape and checks the actual scale, SMAA, MSAA and internal dimensions.
Review `quality` in `benchmark.json` for the device's `sampleCounts` and applied
values. The full run requires 4× MSAA support.

| Mode | Scale | SMAA | MSAA |
| --- | ---: | --- | --- |
| `native`, `repeat` | 100% | Off | Off (1 sample) |
| `smaa-low`, `smaa-ultra` | 100% | Low, Ultra | Off |
| `msaa-4`, `msaa-max` | 100% | Off | 4×, highest reported count |
| `scale-75`, `scale-125` | 75%, 125% | Off | Off |
| `combined` | 125% | Ultra | 4× |

The entrance uses only `native`, `combined` and `repeat`. The NPC and mirror
views use the full table. Shipping reverses the intermediate modes. Compare
the two native measurements within each view to check for drift.

The driver captures a PNG before measurement, advances four ticks, waits
1.5 seconds and samples three consecutive windows of at least 1.85 seconds.
To adjust these defaults, use `--warmup`, `--windows` and `--seconds`. For each
window and the full interval, `fps` divides the native frame count delta by
elapsed wall time, `ms` is elapsed milliseconds per frame and `ups` uses the
simulation tick delta. The timer observes trace records from another process.
These are end-to-end averages that include telemetry and scheduling overhead.
They cannot establish GPU time or individual frame percentiles. Inspect
`inputs.jsonl`, `captures/frames.jsonl` and the per-window results when rates
vary. Native shots can differ in animation phase.

### Compare the retired study

Set `$devBefore` to a preserved DevOps export with Violeta, the graphics menu
and the original `Depth-Long/Iris-long.glb`. The native driver requires that
file only with `--before` and rejects it otherwise. Use `--compact` on both
sides for the same three modes at each view.

```powershell
python -B tools/iris-acceptance/graphics_benchmark.py --profile devops --project $devBefore --before --compact --output "$evidence/bench-before"
python -B tools/iris-acceptance/graphics_benchmark.py --profile devops --project $dev --compact --output "$evidence/bench-after"
```

For Shipping, use `--profile shipping` and the two corresponding Shipping
exports. Compare matching views, settings and profiles. Check the runtime
hash, player hashes, `view`, screenshots and `bystanders` where available.
An older trace can lack the roster. Report the difference in ms per frame
and FPS as a build comparison if other changes could affect rendering.

### Matched DevOps stills

[graphics_stills.py](graphics_stills.py) runs a separate PixieMcp session.
Use the matching SDK and PixieMcp for each bundle. The historical command
assumes both bundles share the same SDK. Omit `--require-violeta` only for
the historical package so its study can be present.

```powershell
python -B tools/iris-acceptance/graphics_stills.py --mcp $bridge --sdk $privateSdk --project $dev --require-violeta --output "$evidence/stills-dev"
python -B tools/iris-acceptance/graphics_stills.py --mcp $bridge --sdk $privateSdk --project $devBefore --output "$evidence/stills-before"
```

The script detects the historical model and limits that package to `native`
and `combined`. Current exports run every mode, including `repeat`. Each mode
starts from reset and captures `settings`, `entry`, `npcs`, `companion`,
`approach` and `mirror` at matching simulation ticks. Verify the menu PNG
before comparing the scene images. The 4× selection assumes the first two
MSAA steps above Off are 2× and 4×. The maximum uses End. Compare matching
suffixes and ticks in `run.json` and inspect the PNGs at native size. Reserve
`receipts.jsonl` for checking commands and replies. MCP timings include
communication and image readback and cannot measure frame cost.

## Verify Violeta as the default player

Use the same exported DevOps package for the MCP demonstration and the native
turn and diagonal runs. Each command writes a separate evidence directory.

```powershell
python -B tools/iris-acceptance/run.py --mcp $bridge --sdk $privateSdk --project $dev --output "$evidence/violeta" --cases violeta
python -B tools/iris-acceptance/turns.py --require-violeta --profile devops --project $dev --output "$evidence/violeta-turns"
python -B tools/iris-acceptance/diagonals.py --require-violeta --profile devops --project $dev --output "$evidence/violeta-diagonals"
```

Case 09 uses ordinary controls from spawn. It walks to the east ring, holds
Alt to orbit, zooms in with the wheel and taps L to wave. It returns to the
rear camera with Z, steps 45° left, walks with W+D for 105 ticks, adds Shift
for 80 ticks, releases the keys and steps 90° right. Review `violeta.apng` and
the `09-violeta-face.png`, `09-violeta-three-quarter.png` and
`09-violeta-wave.png` frames under `captures`. Confirm the same character
responds to movement and turns. The demonstration uses its own sampling
schedule and works alongside the mirror sequence.

The MCP report records `expectedPlayer` and `playerAssetHashes`. The driver
checks both Violeta files against the bundle manifest, checks the model size
and SHA-256 against its mapping, and retains the original Iris requirements.
The private-window drivers verify the actual player on each telemetry sample.
Their reports include `playerIdentity` and `identitySamples` for each run or
case. A missing field or a mid-run change fails the run.

| Native field | Expected value |
| --- | --- |
| `playerId` | `violeta-api` |
| `playerModel` | `assets/npcs/violeta-api/gameplay.glb` |
| `playerMapping` | `assets/npcs/violeta-api/gameplay.json` |

Case 09 always requires the Violeta assets. Use `--require-violeta` to check
current exports. It requires both Violeta files and rejects the retired
1,536-strand `Depth-Long/Iris-long.glb` study in the package or MCP manifest.
Omit the flag to compare older exports. If either Violeta file is present,
both are required and the native identity checks apply.

The current native trace lists the loaded `bridgeBystanders` on each frame.
The two roles are `companion` (gameplay Iris) and `reference` (Depth Iris).
Each entry records the model path and whether the renderer submitted that
actor to the main or reflected view. The native driver checks the roster
and reports `bridgeModels` and `rosterSamples`. With `--require-violeta`,
`shipping.py` also rejects missing roster data.

## Lossless mirror playback

Both drivers write `mirror.apng` at the evidence root when a sequence is
available. Open it in a browser to watch the recorded perspectives. The
packager checks PNG chunk checksums and dimensions, recompresses the unchanged
RGBA scanlines and uses successive tick differences for frame delays. It holds
the final frame for one more interval before looping. The source PNGs remain
available for inspection.

For an earlier run that contains a sequence and `run.json` but no animation,
use the same packager directly. It refuses to overwrite an existing animation.

```powershell
python -B tools/iris-acceptance/mirror.py --run "$evidence/mcp"
```

## Real window, private Windows desktop

First exercise the window driver against the same DevOps bundle without MCP.
For the second run, set `$shipping` to the separate, verified Shipping export.
Both folders must contain `Lumen.exe`, `Lumen.pixie` and the packaged assets.

```powershell
python -B tools/iris-acceptance/shipping.py --profile devops --project $dev --output "$evidence/window-dev" --cases 07
python -B tools/iris-acceptance/shipping.py --profile shipping --project $shipping --output "$evidence/window-shipping" --size 1280x720
python -B tools/iris-acceptance/shipping.py --require-violeta --profile shipping --project $shipping --output "$evidence/showcase" --cases showcase
```

The driver opens a fresh process from the same package for each case. It creates
a private desktop with no right to switch the visible desktop. It posts messages
only to the visible GLFW window owned by the new process and its main thread.
There is no global keyboard or mouse input. The driver closes the child window
and waits for exit. A hung child is terminated after ten seconds. The game also
has a five-minute lifetime limit per case.

Shipping starts with a new empty working directory. The game finds its project
beside the executable. DevOps uses the bundle as its working directory for loose
asset resolution. Isolation from the source checkout still needs a separate
package verification run with source assets unavailable.

Each child gets an empty absolute `LUMEN_CAPTURE_DIR` under the case directory.
The native photo feature writes `frames.jsonl` and numbered PNGs. Keypad plus
requests a single frame. Keypad minus starts a six-second mirror burst at up to
12 frames per second. The burst's tick values give the actual sample times.
Each case has an `events.jsonl` log of sent inputs and `run.json` at the output
root records the observed state and checks. Inspect each failed measure before
replaying into a fresh directory. A successful run still requires visual review.

A five-degree glance checks mouse scale and sign before each route. Movement
near the mirror, chair and stairs uses the recorded position to end key holds.
The driver never writes player pose or camera values. GLFW cancels synthetic
Shift when the physical key is up. The window driver uses the regular **Right
Ctrl** on-foot run binding. MCP exercises both movement and **Shift** through
session input. The entry case checks for a real Run gait. Window focus messages
exercise the game's focus path without physically switching applications.
MCP exercises explicit pointer release separately. Check actual app switching
with Alt held in an interactive run.

The optional `showcase` route runs separately from cases 01–08. It approaches
the wall mirror, presses **F4** to pause the NPCs and set the wrist override,
and walks while checking both clocks. A second **F4** releases the wrist and
resumes playback. No Alt input occurs during this route. The driver then
presses the grave accent key and records the walkers around
the first outfit change and on the far side of the route. While the walkers
are active, both regular bystanders stay loaded and leave the draw list.
The route restores them, steps closer to the mirror, and waves while switching
perspective. Check the jacket, wrist accessory, foot placement and reflections
against the snapshots. Numeric rig and LOD validation remains in the native tests.

## Turn and contact measurements

Use [turns.py](turns.py) separately from cases 01–08. The standard invocation
uses the private Windows driver for both exports. The game must emit the turn,
head, spine, foot and plant ID fields in `frames.jsonl`. Run the following from Lumen.

```powershell
python -B tools/iris-acceptance/turns.py --plan
python -B tools/iris-acceptance/turns.py --profile devops --project $dev --output "$evidence/turns-dev"
python -B tools/iris-acceptance/turns.py --profile shipping --project $shipping --output "$evidence/turns-shipping"
```

After staging on the flat east walkway near (12.5, 4, 8.65), the driver moves
the third-person camera back two notches and raises the aim by five degrees
to lower the camera and keep the feet in view. The recorded schedule spans
1,976 simulation ticks (32.93 seconds). Tick offsets below start after the
walk to the test position. The MCP session reaches that point at tick 479.

| Relative tick | Input and expected response |
| --- | --- |
| 0–359 | Hold 5°, 11°, 12.5°, ±20°, ±25°, 26° and −38°, returning to neutral each time. Both feet keep their original contacts. Above 25° the torso helps the head aim. |
| 360 | Aim 20° and undo the command four ticks later. The feet must remain idle throughout. |
| 392 | Pan to 30° over thirty ticks and return. The torso prepares without a step. |
| 458 and 546 | Aim +45° and −45° from center. The body follows by 39° on each side. |
| 626 and 716 | Turn the body +73° and −73° using the 90° clips. |
| 806 and 898 | Turn +90° and −90°. |
| 990 and 1122 | Turn +178° and −178°. Two cursor samples preserve the intended direction through the rear. |
| 1254 | Reverse the requested turn before the first step finishes. |
| 1364 | Begin an in-place turn, then hold W at relative tick 1375. Walking takes over the active step. |
| 1458 and 1552 | Steer while walking and running. Travel uses the 12° follow threshold. |
| 1640 | Hold Alt through a small glance and a large independent orbit, then release. |
| 1760 and 1868 | Turn during a wave, then turn while switching perspectives. |

The stationary threshold is 40° once the head is ready. Moderate gestures
give the head and torso time to lead. A gesture of at least 60° requests
immediate follow. Completed turns leave six degrees between gaze and motor.

Open `turns.apng` to check the feet against the floor pattern, the change of
support during reversal and the transition into travel. The animation uses
only native framebuffer PNGs, timed by their actual simulation ticks. Native
photo bursts renew every 5.5 seconds. Rendering can span several simulation
ticks and shift input delivery or photo timing by a few ticks. `events.jsonl`
records input dispatch, and `captures/frames.jsonl` includes the initial walk
to the test area. The measured interval starts at `firstFrame` in `run.json`.
The Windows driver requests an extra native photo during the brief glance.
It issues the undo at the first observed update at least four ticks after
the original command. During the slow pan it combines skipped pointer steps
into the next available render poll. Review `lookCommands` for scheduled and
actual dispatch ticks.

In `run.json`, each segment records the signed motor and visual pose changes
after settling, their ratios to the target angle, active clips and swing
height. The yaw calculation sums wrapped frame increments. Both angles must
finish within 1° of target. Each stationary gesture of 45° or more requires
one unplanted foot to rise over 10 mm above its latest support height. Swing height uses
the starting foot height until the first observed plant.

Each segment's `latency` records the dispatch, visible gaze, motor, pose,
turn clip, unplant and gait ticks. The first rendered aim sample counts as
tick one for onset. A 45° look normally starts to move on tick four. The
driver allows six observed ticks for moderate gestures and three for those
of 60° or more. Both the motor and turn clip must start inside the limit.
`dispatchToViewTicks` measures the separate delay through the window event
queue and renderer. The brief glance has separate commanded and observed hold
durations. Native simulation tests cover updates between rendered frames.

The `contacts` section groups uninterrupted samples by side and plant ID.
A released foot or changed ID starts a fresh measurement, even if two
contacts occurred between rendered frames. The driver calculates peak and
nearest-rank p95 in millimetres for three quantities.

- `driftMm` measures 3D world displacement from the first observed point of
  each plant. The first sample itself contributes no displacement value.
- `adjacentMm` measures displacement between consecutive samples of that plant.
- `reportedMm` uses the game solver's distance to its original contact anchor.

Any value above 1 mm fails the route. `contacts.exceedances` identifies the
side, ID, frame, tick, game time, gait, clip and world point. Single-sample
contacts have no independent displacement measurement. Changes between
rendered frames require native simulation tests. Review the pictures even
when the numeric checks pass.

For an optional fixed-step **visual replay** in DevOps, use the MCP options.
The driver checks 396 PNGs against the session receipts and writes
`turns.apng`. It samples every five ticks, shifting tick 365 to 364 to show
the held 20° glance just before release. MCP exposes no per-foot contact stream, so
use the private-window runs above for all displacement and angle claims.

```powershell
python -B tools/iris-acceptance/turns.py --profile devops --project $dev --sdk $privateSdk --mcp $bridge --output "$evidence/turns-mcp"
```

## Compare diagonal strides

Run [diagonals.py](diagonals.py) once per export in a fresh folder. It uses
the same private desktop and in-game capture path as the turn measurements.

```powershell
python -B tools/iris-acceptance/diagonals.py --profile devops --project $dev --output "$evidence/diagonal-dev"
python -B tools/iris-acceptance/diagonals.py --profile shipping --project $shipping --output "$evidence/diagonal-shipping"
```

The driver holds the camera at −45° near (13.15, 4, 9.15). W+D and S+A
follow one aisle in opposite directions. W+A and S+D follow the other.
The eight full passes use 168 walking ticks or 120 running ticks. Four short
passes add and release a direction without stopping. Review `diagonals.apng`
alongside `run.json`. The first 18 ticks of each full pass are excluded from
steady measurements. The full trace remains in `captures/frames.jsonl`.

Completion verifies motion delivery, straight travel at the expected speed,
fixed heading and at least two cycles on each full pass. Both old and new
exports report world contact drift and ankle geometry. `axisErrorDegrees`
measures the principal horizontal swing axis relative to travel after
subtracting each ankle's mean position in the moving frame. Negative
`minSeparationMm` indicates reversed left-right order across the stride,
including during backpedaling. Compare these values and `crossedFrames`
across exports. Newer players also report knee motion and stride yaw.
Alignment and contact errors remain visible in successful baseline runs.

## Evidence to review

| Case | Camera checks | Inspect |
| --- | --- | --- |
| 01 entry | CAM-09 | Visible third-person spawn, forward and reverse gait, strafing, run, first-person bob and zero bob |
| 02 gaze | CAM-06 | Five-degree glance, ±30° with feet still, 45° step onset, pitch stops and immediate reversal with and without Alt |
| 03 free-look | CAM-03 | Rear crossing during a straight walk, both shoulders in the open and near a wall |
| 04 center | CAM-04 | Z during independent look and return, next frame, stopped follow motion |
| 05 switch | CAM-07 | First-person body, X during Alt, blend reversal and local head mask |
| 06 contact | CAM-01, CAM-02, CAM-05 | Both zoom limits, clearance at the wall and railing, recovery and upper landing |
| 07 reflection | CAM-08 | Two waves, first and third person, parallax, asymmetric trim, face, hair and room without a reflected HUD |
| 08 ownership | CAM-10 | Shoulder, distance, bob and perspective across seats and temporary views, remapped keys, cup pickup while seated, carrying through the stand animation, release, pointer and focus |
| 09 violeta | MCP only | Playable Violeta in profile and close-up, wave, two stationary turns, diagonal walk and run |

The route assumes the middle-floor spawn near (3, 4, 9.75), mirror center
(5.5, 5.18, 11.91), chair approach (0, 4, 8.91), 60 updates per second,
0.0025 radians per pixel and six degrees of residual body-follow angle.
Update [routes.py](routes.py) if these settings or the room layout change.
Review the captures and state together. A changing PNG hash alone cannot
establish correct gaze, hair clearance or reflection geometry.
