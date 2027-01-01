# Taking over Lumen

[Project IRIS](../../README.md) · [Project continuity](README.md) · [Pixie integration, actor delivery and export](../Pixie-Lumen.md)

**Start in [Lumen](https://github.com/Sakamoto0110/Lumen), the game repository.** The player is the new head of the Combat Direction Center (CDC) on a Titan-class escort ship. The captain decides the route and the pilots fly. The player has to interpret events, decide when to intervene and live with the consequences. The playable prototype lets you walk the ship, use stations and change shared systems. A continuing campaign, crew relationships and consequences across contracts are design goals.

This guide follows [revision 65123c7](https://github.com/Sakamoto0110/Lumen/commit/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1) on 1 January 2027. Lumen paths below are relative to its checkout. Links to code and records identify that revision. Start new work from the current branch selected for the task and compare changes since this reference. The public history starts at a snapshot. Earlier local revision IDs in design records may be unavailable. Use dated decisions and stable work IDs to follow them.

| You want to… | Start here |
| --- | --- |
| Recover a fresh checkout, even without any private tools | [Restore the game](#restore-the-game) |
| Recognize a healthy player | [Walk the ship](#walk-the-ship) |
| Trace a control or find the owner of a symptom | [Follow one frame](#follow-one-frame) and [find the subsystem](#find-the-subsystem) |
| Edit a room and retain collision, displays and working routes | [Change the district](#change-the-district) |
| Investigate a regression, compare packages or sign off a build | [Test and diagnose](#test-and-diagnose) and [prepare a handoff](#prepare-a-handoff) |
| Decide where to resume a workstream | [Read the outstanding work](#read-the-outstanding-work) |

## Restore the game

Read [AGENTS.md](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/AGENTS.md), [the developer handoff](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/HANDOFF.md) and [project dependencies](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/PROJECTS.md). Public contributors can start with Git, Git LFS and a compiler. Prepared content is in Lumen. The game runs independently of IRIS, the character workshop, Catgirls, VAW and PixieEditor. A managed workspace additionally uses the installed project binding, its registered checkout or linked worktree and the checks in `AGENTS.md`. Recreate local configuration through the installation process. Keep it off the public branch.

### 1. Get the content and prove the baseline

Use PowerShell 7 in a short writable parent directory for a fresh clone. If resuming an existing checkout, inspect the root, branch, changes and LFS status before pulling files or regenerating anything. All later commands start in the Lumen root. Stop at the first failed command and retain its output.

```powershell
git lfs install
git clone https://github.com/Sakamoto0110/Lumen.git
Set-Location ./Lumen
git rev-parse --show-toplevel
git rev-parse HEAD
git status --short --branch
git lfs pull
git lfs fsck --objects HEAD
git lfs fsck --pointers HEAD
```

With CMake 3.25+ and a C++20 compiler, run the [independent checks](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/PROJECTS.md#independent-checks). Use a dedicated build directory because the checks-only configuration returns before any player target is created.

```powershell
cmake -S . -B build/checks -DLUMEN_CHECKS_ONLY=ON
cmake --build build/checks --config Release
ctest --test-dir build/checks -C Release --no-tests=error --output-on-failure
```

Expect **two** tests. `LumenPowerQuality` exercises the game's power and recording code. `LumenRuntimeAssets` checks the prepared inputs and actor mappings. A failed GLB signature often means a text pointer survived checkout. Inspect `git lfs status`, [the LFS patterns](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/.gitattributes) and the affected path. Restore the object before changing the asset list. If only CMake is available, run `cmake -P tests/RuntimeAssets.cmake` for the content check alone.

### 2. Build the public Windows player

Use Windows x64 with AVX2, F16C and FMA, OpenGL 4.5, Visual Studio 2026 Desktop development with C++, MSVC v145 (19.52.37029 or later in that toolset), the x64 runtime, Windows SDK 10.0.26100.0 and C++ CMake tools. The [public script](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/tools/Build-Public.ps1) looks for the bundled CMake first. Standalone CMake 4.2+ supports the required Visual Studio 18 generator.

```powershell
./tools/Build-Public.ps1
./build/public-release/bin/Release/Lumen.exe
```

Run the second line only after a successful build and **four** passing tests. The script ends after printing the player path. The player finds `Lumen.pixie` above its executable and uses the checkout's assets. Leave it in place.

The script downloads the pinned PixieEngine 0.8.0.0 ZIP from Lumen's `build-inputs-2027-01-01` release, checks the archive and verifies `sdk.json` and its listed files. For offline setup, hydrate LFS first and pass `-Archive` with the local path to the original `PixieEngine-SDK-0.8.0.0-e776cafb.zip`. An existing SDK under `build/inputs/e776cafb-9e637e1e` is verified again. If it fails, preserve the suspect folder separately and retry with the original package. Supplying an archive alone leaves an existing installation in place.

| Product | Selection and output | What passing means |
| --- | --- | --- |
| Public player | [Public wrapper](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/cmake/public/CMakeLists.txt) and [exact SDK requirement](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/cmake/public/.pixie-code/sdk.json), `authoring/Release`, ID beginning `e776cafb`. Cache in `build/public-release`. | Development channel disabled and default asset names compared. Four focused checks cover Bridge services and engineering. The player still needs its checkout. |
| Managed player | [Root requirement](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/.pixie-code/sdk.json), `local-development`, ID beginning `02eb730c`. [Presets](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/CMakePresets.json) `lumen` and `lumen-debug` use separate caches and output to `bin/Release` and `bin/Debug`. | Private automation and development export become available with their matching tooling. Record which tests and walkthroughs ran. |
| Development test bundle | `tools/crew_export.py` uses the managed Release cache and private test exporter. | A verified local package can exercise the game away from the source layout. |
| Shipping player | Isolated export project, approved public authoring SDK and paired native exporter. | Verify the shipping manifest and test the delivered directory independently before any distribution decision. |

The two SDKs carry the same version label. Compare **full** identities using the requirements above. Setting an SDK directory cannot supply a missing toolchain, turn the public player into a development host or convert a test bundle into a shipping release.

## Walk the ship

Start on foot on deck 05 in third person. Record the build, effective graphics settings and renderer first. Use this route both before and after a change.

1. **Establish position.** Walk with **WASD**, look with the mouse and use **F1** for the map. **X** changes perspective on foot. **F10** visits the exterior spectator and returns to the same interior state. Keep the game running when comparing systems across views.
2. **Change one real service.** At the [straight desk](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/Bridge.md) press **E** near the rail chair, or press **Backspace** twice from the start. In the center bay select **Air → Inspect**, change fan speed once and press **Esc**. Watch the reading settle. Compare with General Engineering. **A** and **D** move between desk bays. Wait for travel to finish before clicking.
3. **Change only the presentation.** Point at one tile, press **Z** and assign Water. Try **Save**, **Plant**, **Mine** and **Undo**. Other tiles should keep their assignments when editing one tile. Restoring a layout should leave the fan setting alone. These layouts last for the session. **Enter** opens the directory, **D** there opens its log. Close panels with **Esc** and stand with **E**.
4. **Check travel and power.** Follow Crew Deck into Lift A and press **3** for 09. Visit the greenhouse and return via Stair A to 05. At General Engineering use **E**, or **F5** on foot. In the game's [power exercise](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/Electrical.md#try-a-change), isolate the AC inverter and observe circulation coast down. A moving lift finishes its trip while a fresh departure is unavailable. DC lights stay on. Restore **Auto** and confirm recovery. Repeat a doorway in both perspectives.
5. **Visit deck 00.** Take Lift A with **1**. In Commons, sit with **E** and open Panorama with **F7**. **Tab** switches to Habitat. For a separate [closed-tank flood exercise](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/Water.md), start dry, select **2 Flow → Cabin B**, leave the common link off and confirm **F** twice within five seconds, with a pause between presses. Wait for **At target** and check the other rooms before opening the door. Observe flow on **3 Cameras → Drill** using **O** to hold the door, release it and return to Flow. Use **R** to drain and confirm recovery. Closing the panel alone leaves the exercise running.

If input goes to the wrong place, record whether the player is standing, seated at the straight desk or the other station, looking through a free camera or inside a panel. Keys change meaning with focus. **X** at the straight desk changes its layout mode. Close panels before using **Esc** for Graphics. See [player controls](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/README.md#player-controls) and [the actor and mirror checks](../Pixie-Lumen.md).

## Follow one frame

[`Lumen.pixie`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/Lumen.pixie) opens [`scenes/main.scene`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/scenes/main.scene). Its single World has 20 logical scopes at the reference revision, comprising Space, Bridge and 18 district scopes. [`LumenScenes.hpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/LumenScenes.hpp) binds scope and entity IDs. The entrance stores position and yaw in `BridgeEntry3D`. Preserve IDs when reordering or renaming entries. A visible room model alone cannot restore a missing entrance, chair, collision surface or portal.

In [`src/LumenProject.cpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/LumenProject.cpp), follow `Build`, its `PreUpdate` callback, `TickShip`, then the drawing callbacks. A fan change is a small way to follow all four stages.

```mermaid
flowchart LR
    UI["Focused station or panel"] -->|request| District["CrewDistrict and CrewHabitat"]
    District -->|controls and demand| Tick["TickShip"]
    Tick -->|one step| Ship["ShipSimulation"]
    Ship --> Plant["Engineering and Power"]
    Plant -->|meters| District
    Plant --> Recorder["PowerRecorder"]
    District --> Readings["ServiceReadings"]
    Readings --> Desk["Bridge displays"]
    Readings --> Panel["Station directory"]
    Recorder --> Log["Event log"]
```

1. `Build` resets the ship, binds models, builds the CDC view and installs shared camera and simulation callbacks. The pre-update phase restores the previous visibility mask, samples controls and begins the district step. The terminal or Graphics menu can consume player input. Simulation time still advances.
2. `TickShip` supplies `GridControls()` and `GridDemand()` to `ElectricalInputs`, clears the one-shot request, calls `ship_.Step` once and supplies `EngineeringMeters()` back to the district. Check requested speed, granted power and delivered speed independently. A lingering request or a second step can make a UI change consume resources twice.
3. The update finishes district motion and character state, then selects visible rooms or Space. A closed door can hide a wet room while water continues moving. Compare meter values before investigating a visibility bug.
4. Drawing uses the resulting state. The watch samples history twice per simulated second. The service atlas refreshes ordinary readings about four times per second and reacts immediately to interactions. Expect brief sampling differences. Compare settled values on both displays before changing the solver.

## Find the subsystem

The test names below are CTest names. Look for their target and arguments in [`CMakeLists.txt`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/CMakeLists.txt) before invoking a binary directly. Several tests take the project root or a particular model as an argument.

| Symptom or task | First files to inspect | A discriminating check |
| --- | --- | --- |
| Wrong room, missing entrance or exterior showing through an interior | [`LumenScenes.hpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/LumenScenes.hpp), `CdcView.hpp`, [`CrewDistrict.cpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/CrewDistrict.cpp), `CrewLayout.generated.hpp` | `LumenSceneViews` and `LumenCdcWalk`. Compare the same doorway open and closed. `District::Build` returns early for a scene without the concourse. |
| Lost input, clipping through a wall, lift or stairs | `CharacterControls.hpp`, [`CdcView.hpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/CdcView.hpp), `CrewCamera.hpp`, `CrewHud.hpp` and `CrewDistrict.cpp` | `LumenCharacterControls` and `LumenCrewDistrict`. Compare first person, third person and the same trip by stairs. Check a moving door as well as static collision. |
| Wrong desk, stale page, misaligned switch or event log | `CrewTerminal.hpp`, [`BridgeWatch.cpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/BridgeWatch.cpp), `BridgeConsole.cpp`, `BridgeNetwork.hpp`, `BridgeWatchFace.hpp`, `CrewDesk.cpp` | `LumenBridgeWatch` checks hit areas and input at six viewport sizes. `LumenBridgeServices` exercises integration. Compare the glass location, pointer hit and observed reading. |
| Classic console or second seat behaves differently | `LumenProject.cpp` functions `LoadBench` and `UseBench`, `Bench.cpp`, `BenchWiring.cpp`, `BenchRenderer.cpp` and `CdcDisplays.cpp` | `LumenBench`, `LumenCdcBindings` and `LumenCdcZoom`. Check the Kestrel model and the active seat before editing the straight desk. |
| Power, service history, relay recovery or unexplained demand | [`src/sim/ShipSimulation.cpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/sim/ShipSimulation.cpp), `Engineering.cpp`, `Power.cpp` and `PowerRecorder.cpp` in the same directory, then `src/CrewElectrical.cpp` | `LumenShipSimulation`, `LumenEngineering`, `LumenPowerQuality`. Compare request and delivery across two stations. Acknowledging an event leaves the underlying condition active. |
| Water enters the wrong room or looks wrong | [`CrewHabitat.cpp`](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/src/CrewHabitat.cpp) and district collision for the basin, `CrewPanel.cpp` for commands, `CrewResponder.hpp` for the companion, `CrewWater.cpp` and `CrewWaterShaders.hpp` for presentation | `LumenCrewWater` and `LumenCrewDistrict`. Check gauges and door state before judging reflections. A balancing duct can transfer water with the door shut. |
| Character, outfit, gesture or reflection | `BridgePlayer.hpp`, `IrisStage.cpp`, `IrisLocomotion.hpp`, `CrewUniform.hpp`, `CharacterVisibility.hpp` and `OutfitBatches.hpp` | [Actor tests and visual acceptance](../Pixie-Lumen.md#choose-the-evidence-that-answers-the-question). Violeta plays the lead. Iris is the comparison character. Test a pose visible only in the mirror. |
| Image quality, day cycle or frame time | `GraphicsMenu.cpp`, `GraphicsState.hpp`, `CrewSky.cpp`, `CrewAmbience.hpp`, `PanelProjection.hpp`, `CrewFrameProbe.hpp` | `LumenGraphicsMenu` and [performance comparisons](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/README.md#isolate-a-frame-cost). Compare the Active settings, GPU, window, camera, render scale, VSync and frame cap. |

The game also contains an exterior prototype, contact simulation and classic CDC interactions. Their progression and acceptance belong to the [game roadmap](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/ROADMAP.md#delivery-overview). The `third_party` prototype sources are snapshots. An edit to a separate upstream checkout cannot change the running game by itself.

## Change the district

For an example, move an entrance in the crew district. First identify what the player should see from each side and how the adjacent route works with the lift unavailable. Check [the design rules](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/gdd/doc_rules.md), `gdd/WorldDocs/Titan Class Design.md` and the current drawings in `gdd/Autoria/Intermediates/blueprints/atual/`. Record any conflict between approved text, drawing and current play before deciding which geometry to change.

1. Locate the room in [the district compiler](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/build.py) and its inputs under `assets/crew_district/`. Start with `architecture.py` for room structure, `furnishing.py` for props, `plant_rooms.py` or `upper_decks.py` for specialist spaces and `conservatory.py` for the greenhouse. Preserve entity IDs and adjust the walking surface, portal, door sweep and sightline together.
2. For desk work also check `bridge_console.py` for furniture and `bridge_glass.py` for panel placement. The original console assembly and the straight service desk have separate authoring histories. Avoid fixing a generated header in isolation.
3. Preserve a clean comparison point. In a configured managed Release checkout with CMake, Ninja, Python and Pillow available, follow the [rebuild procedure](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/assets/crew_district/README.md#rebuild-the-room-assets).

```powershell
cmake --build build/lumen --target LumenCrewBake
python -B assets/crew_district/build.py --rays 48 --scene
python -B assets/crew_district/check_bridge.py
python -B assets/crew_district/bridge_console.py --check
python -B assets/crew_district/bridge_glass.py --check
python -B tests/test_titan_scene.py
git status --short
```

**The generator writes files.** It refreshes art, collision, furniture and `src/CrewLayout.generated.hpp`. `--scene` also merges district placements into `scenes/main.scene`. Omitting it still writes generated assets and then checks for scene drift. `--preview` produces unbaked surfaces and still requires the baker. Restore the full bake before reviewing the result. Inspect the changed files as a set, especially unrelated scopes, generated IDs and changed model names.

Rebuild the player and affected tests. Check both sides of the entrance, camera clearance, moving collision and visibility with the door shut. Confirm that the exported room behaves the same. If the new scene breaks another area, preserve the diff and compare the generator, derived headers, models and scene against one known-good revision before regenerating. Mixing old collision and a new visible room can hide the original defect.

## Test and diagnose

For public contributors with Python 3.11+, `python -B tests/test_handoff.py` exercises handoff failure cases. `python -B -m unittest discover -s tools/iris-acceptance -v` uses simulated driver replies. The public build's four tests are `LumenBridgeWatch`, `LumenBridgeServices`, `LumenEngineering` and `LumenPowerQuality`. Check CTest's actual list. A missing `src/TitanCdcBindings.hpp` or omitted models can remove whole targets.

For a managed installation, use [the development setup](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/HANDOFF.md#managed-development-and-export) to select its toolchain, CMake and Ninja. Confirm the resolved package in `build/lumen/CMakeCache.txt` after configure. The following commands are for that shell. A full build can replace existing local binaries.

```powershell
cmake --preset lumen
ctest --preset lumen -N
cmake --build --preset lumen --parallel 1
ctest --preset lumen --no-tests=error --output-on-failure
```

Use `cmake --workflow --preset lumen-debug` for the separate Debug workflow. Record failures independently. A test list proves discovery only. After a failing run preserve the first assertion, command, revision, working directory, SDK identity, configuration, fixture and `Testing/Temporary/LastTest.log` under the relevant build cache before running another selection.

| Evidence | What it established | What remains open |
| --- | --- | --- |
| [RUN-002 and RUN-003](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/VALIDATIONS.md#export-after-automatic-sdk-discovery) | A failed export with an empty SDK override was followed by successful implicit and explicit selection. At `95055ad`, the independent clone, four focused tests and a 111-file development package were checked. The fan stayed at 18 rpm through a page change, then responded to high, quiet and normal. | This predates the public build wrapper. Recheck the selected revision and each product. An empty `PIXIE_SDK_ROOT` can be valid when `LUMEN_RESOLVED_SDK_ROOT` identifies the package. |
| [Full Release status](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/VALIDATIONS.md) | The 1 January record reports 25 of 26 passing. `LumenWeaponSelection` encountered room and lighting assumptions, then a later interaction assertion in a local trial. | Reproduce from a clean revision. Keep the original failure distinct from the local trial. Four focused passes cannot close this regression. |
| [IRIS content inspection](../Pixie-Lumen.md#choose-the-evidence-that-answers-the-question) | The inspected checkout had 58 runtime inputs, both mappings and 392 development inputs. The earlier independent clone reported 386 development inputs. | Lists evolve. Reconfigure and compare the actual names on each candidate. These counts establish neither rendering nor full gameplay acceptance. |

For a slow frame, first reproduce with one player and an identical camera. `tools/crew_tour.py` drives bounded simulation steps for behavior checks. Use `tools/crew_benchmark.py` for normal-speed comparisons, `tools/crew_costs.py` to isolate a rendering pass and `tools/crew_walk_profile.py` for movement through a slow area. A software-rendered test can verify controls. Gather frame-time evidence on target hardware separately.

## Prepare a handoff

**Check the font and its notice together.** The game declares `fonts/inter-regular.ttf` and `fonts/inter-license.txt` in `lumen_assets`. From a current IRIS checkout, run `.\iris.cmd assets lumen --root "$tree"` where `$tree` is the parent of `Lumen`. This [VDR check](VDR.md#verify-the-receivers) works without the store. Verify inclusion in the actual player export below.

1. **Compare inputs.** From a clean candidate after configuration, run the command below. For the managed player substitute `build/lumen` for `build/public-release`. A changed file, missing path or difference in names warrants review. Exit code 2 means the check could not run.

   ```powershell
   python -B tools/check_handoff.py --product build/public-release/pixie-export/Release/Lumen.json --reference tests/runtime-assets.json --list
   ```

   Check additions and omissions against [the reviewed list](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/tests/runtime-assets.json). Directory scans can silently lose a missing asset. Keep a custom cast separate. When intentionally updating the default list, use [the project procedure](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/PROJECTS.md#changes-that-cross-a-boundary) and repeat on a fresh clone.

2. **Build a standalone public player** with `./tools/Build-Public.ps1 -Export` from a clean Git checkout. This separate path requires PowerShell 7.2+, Visual Studio 2026, Ninja and internet access for the verified toolchain selector. It skips the ordinary in-tree build and its four tests. Run those separately. The script refuses an existing `build/ship`. Preserve the previous tree elsewhere first.

   The [export function](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/tools/Build-Public.ps1) copies working files selected by `git ls-files` into `build/ship/project` and substitutes the public requirement in that copy. New untracked files are omitted and local edits to tracked files can enter. Check both the tracked paths and the script's selection when adding a new asset directory. The paired exporter builds `shipping/Release` and verifies the output using `build/ship/work/export-manifest.json`. The script also checks the default asset names and development flags. Keep the SDK, project and work directory in place through verification.

3. **Exercise the delivered folder.** Copy only `build/ship/player` intact outside the checkout. Launch `Lumen.exe` from that folder with source assets unavailable. Repeat the route, camera and actor checks. Confirm the Lumen, Inter and JSON notices. If only the export fails, inspect its product declaration under `build/ship/work/build/pixie-export/Release/`, the copied project and the delivered files before debugging the renderer.

4. **For private development replay**, use the separate [test bundle helper](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/tools/crew_export.py) with a configured managed Release cache and a fresh output under `build/`. Stop on any failing step.

   ```powershell
   $bundle = Join-Path $PWD ("build/watch-" + [guid]::NewGuid().ToString('N'))
   python -B tools/crew_export.py --output $bundle --jobs 1
   python -B tools/crew_export.py --verify $bundle
   python -B tools/crew_tour.py --player "$bundle/Lumen.exe" --root $bundle --route watch --size 1280x720
   ```

   Pass both paths so the route targets the package. Keep the development bundle, machine-specific manifests and local captures out of public releases. If access is unavailable, mark the development replay untested.

5. **Report scope.** Include revision, clean or modified state, LFS integrity, full SDK ID, product and configuration, checks discovered and run, renderer and settings, observed player behavior, omissions and open issues. Preserve the previous accepted build and its matching SDK until the candidate passes. Review [the license and content terms](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/PROJECTS.md#what-you-can-reuse) before sharing. The source license and permissions for artwork, story, models and other creative assets have separate scopes.

## Read the outstanding work

Use [the roadmap](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/ROADMAP.md), [work register](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/.governance/tracking/TODO.md) and [tracking guide](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/.governance/tracking/GUIDE.md) together. The following order is a suggested way to resume.

1. **Reproduce the outstanding Release failure.** Save the failing assertion and identify which player context and fixture it assumes. Compare current room and lighting against approved changes. Preserve a separate result for the subsequent interaction failure. Re-run the full suite after any accepted correction.
2. **Verify Bridge traversal against R017 and T014.** The straight desk already has three chair stops. The register still lists room-wide rail travel and ladder access as open. Test each separately against the approved plan, including dismount, collision and return to the aisle. Distinguish the Bridge's internal levels from the district's numbered decks.
3. **Reconcile design before expanding the ship.** R003 records active design work. R004 and R007 depend on it even though drawings and a playable cutaway exist. Check the author's notebook in `gdd/Autoria/gdd_wip.md`, the living GDD in `gdd/Autoria/Intermediates/gdd.md` and the dated WorldDocs decisions. Keep proposals and unresolved choices visible. R008 crew design remains distinct from the two test characters.
4. **Protect the campaign boundary.** R010 still awaits owner play. R011 through R016 describe later progression toward an encounter, contract, continuing consequences, life aboard and tutorial. The [proposed continuity test](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/HANDOFF.md#a-first-contribution) compares arrival and resupply across reloads. Start with stable IDs, fuel and progress, check that a second reload cannot duplicate credit and leave autosave timing as a design question. Session-only desk layouts provide no campaign persistence.

For a new observation, record the environment and minimum reproduction in `docs/FINDINGS.md`. Link a confirmed issue in `docs/ISSUES.md`. Specify acceptance in `docs/VALIDATION_REQUIREMENTS.md` and append results to `docs/VALIDATIONS.md`, including earlier failures. Retain work IDs and update the roadmap overview, history and changelog when a change is accepted. Leave the next maintainer a concrete first action and the evidence needed to close it.
