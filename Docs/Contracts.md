# Connection register

[IRIS home](../README.md) · [Architecture](Architecture.md) · [Operations](Operations.md) · [CLI reference](../Coordination/README.md)

When a producer changes and a consumer appears unchanged, **start in the receiver column**. Establish the actual input, then trace its origin. A transfer can be a file, package, decision or review. The programs need not run at the same time.

The tables from [Governance](#governance) through [Pixie and the game](#pixie-and-the-game) cover [every recorded relationship](../Coordination/relations.json). The [additional connections](#additional-connections-outside-the-route-list) explain dependencies outside that file. Evidence links open in IRIS. Other evidence paths start under `$HOME/dev` on the [reference machine](Architecture.md#find-a-checkout).

## Project lookup

Run `.\iris.cmd project <id>` with a project ID below. Its anchor is the file the reader expects at that location. An anchor can exist before you have built or installed anything. Check the [project manifest](../Coordination/projects.json) for scoped tools and the [plan index](../Coordination/README.md#choose-a-plan) for jobs.

| Project ID | First file to check | Responsibility |
| --- | --- | --- |
| `vaw` | `VAW/README.md` | Governance source. Inspect the receiving project's installed version too. |
| `vdr` | `.resources/manifest.json` | Public vD-Resources catalog, asset identities, provenance, notices and selection tools. |
| `catgirls-engine` | `CatgirlsWorkspace/CatgirlsEngine/README.md` | Produce the graph engine and its SDK. |
| `catgirls-cli` | `CatgirlsWorkspace/CatgirlsCLI/README.md` | Inspect and replay graph requests from a shell. |
| `catgirls-calibrator` | `CatgirlsWorkspace/CatgirlsCalibrator/README.md` | Visualize the graph and examine selected decisions. |
| `catgirls-studio` | `CatgirlsWorkspace/CatgirlsStudio/README.md` | Design characters, manage catalogs and produce reference artwork. |
| `npc-lab` | [NPC study](../Tools/NPC-2.8-20261229/README.md) | Test expression, contact and motion across illustrated and rigged studies. |
| `workshop` | [Character generator](../Tools/Procedural-01/generate.py) | Generate the editable rig and prepare gameplay derivatives. |
| `isolation` | [First cohort verifier](../Tools/Isolation/female/verify/Program.cs) | Check which originals qualify for calibration. |
| `body-fit` | [Measurements](../Tools/Iris-Base/calibration/scripts/measure.py) | Measure the selected originals and compare fitted models. |
| `materials` | [Material baker](../Tools/Materials-01/generator/bake.py) | Produce texture sets for review. |
| `pixieengine` | `PixieEngineWorkspace/PixieEngine/README.md` | Provide the runtime, published SDKs and compatible export tools. |
| `pixielib` | `PixieEngineWorkspace/PixieLib/README.md` | Maintain the native and managed libraries. |
| `pixieinspector` | `PixieEngineWorkspace/PixieInspector/README.md` | Provide the inspection model and UI adapters. |
| `pixieeditor` | `PixieEngineWorkspace/PixieEditor/README.md` | Author project data and host an engine session. |
| `lumen` | `Lumen/README.md` | Select assets, implement game behavior and validate the packaged player. |
| `nekolib` | `NekoLib/README.md` | Independent library family, VDR marks in the manual and BundlerTool, and historical PixieLib context. |

The workspace IDs `catgirls-workspace` and `void-workplace` refer to `CatgirlsWorkspace` and `PixieEngineWorkspace` respectively. Inspect a member to see its workspace relationships. The [Lumen tool snapshot](../Tools/Lumen/README.md) is the sixth IRIS tool group. It has no separate project ID. Query `lumen` for the live consumer.

## Reading a relationship

| State | What the record means |
| --- | --- |
| `observed` | An integration can be inspected. Verify the running consumer separately. |
| `derived` | A maintained copy. Compare provenance and changes before resynchronizing. |
| `review` | Evidence flows upstream for investigation. The cause can still lie in game code, assets or the selected SDK. |
| `historical` | Documents origin or earlier use. Check the present consumer before assuming a dependency. |
| `proposed` | A design with an open delivery boundary. |

## Governance

| Supplier | Receiver | State | Transfer and verification | Evidence |
| --- | --- | --- | --- | --- |
| `vaw` | `catgirls-workspace` | `observed` | Four installed project profiles. Compare the active selection with workplace membership. A fresh workspace has a separate bootstrap route. | `CatgirlsWorkspace/.governance/README.md` |
| `vaw` | `void-workplace` | `observed` | Four Pixie members and local policy authorities. The recorded blocked operations include `push` and `publish` in this workspace. | `PixieEngineWorkspace/workplace.json` |
| `vaw` | `lumen` | `observed` | Independent game binding. Follow `Lumen/AGENTS.md` for managed work. Public asset checks use the game’s own instructions. | `Lumen/.governance/profile.json` |

## Shared assets

Use [the VDR guide](Continuity/VDR.md) to resolve a name, compare hashes or reproduce the copy. Here `observed` means the consumer has matching bytes and a use site. Some projects additionally record the original import command. The same alias in two consumers does not link their releases.

| Supplier | Receiver | State | Transfer and verification | Evidence |
| --- | --- | --- | --- | --- |
| `vdr` | `catgirls-studio` | `observed` | Neko Purple Light ICO. Check the application icon and WPF resource, then the icon on a secondary window. | `CatgirlsWorkspace/CatgirlsStudio/src/CatgirlsStudio.App/CatgirlsStudio.App.csproj` |
| `vdr` | `pixieengine` | `observed` | Inter Regular and its notice in seven samples. Also check the sprites sample's PNG against `samples/sprites/README.md` and its main scene. | `PixieEngineWorkspace/PixieEngine/DEPENDENCIES.md` |
| `vdr` | `pixieeditor` | `observed` | Check the application ICO and the embedded stream read by `src/Ui/WindowIcon.cs`. | `PixieEngineWorkspace/PixieEditor/src/PixieEditor.csproj` |
| `vdr` | `lumen` | `observed` | Inter Regular and its notice appear in `lumen_assets`. Check both files in the export and render a text screen. | `Lumen/CMakeLists.txt` |
| `vdr` | `nekolib` | `observed` | Check the reference site's PNG and the distinct legacy ICO selected by `src/Tools/BundlerTool/BundlerTool.csproj`. | `NekoLib/docs/reference/build.py` |
| `vdr` | `vaw` | `observed` | The Setup app embeds the ICO as an application icon and a WPF resource. This local check is independent of the public recovery set. | `VAW/apps/Vaw.Setup/Vaw.Setup.csproj` |

## Character design and graph inspection

| Supplier | Receiver | State | Transfer and verification | Evidence |
| --- | --- | --- | --- | --- |
| `catgirls-engine` | `catgirls-cli` | `observed` | Graph SDK. Compare the CLI module path, ABI and DLL hash with the selected manifest. | `CatgirlsWorkspace/composition.json` |
| `catgirls-engine` | `catgirls-calibrator` | `observed` | Graph SDK. Compare `catgirlEngine` in the viewer’s identity report with the native package independently of Pixie. | `CatgirlsWorkspace/composition.json` |
| `catgirls-engine` | `catgirls-studio` | `observed` | Graph SDK and scene catalog. Check both Studio package rows, then compare the frozen input digests and embedded dataset. | `CatgirlsWorkspace/composition.json` |
| `catgirls-cli` | `catgirls-calibrator` | `observed` | Staged executable. In the example build, inspect `Release/catgirl-scene25.exe` and its DLL. The viewer loads a separate copy in `explorer/`. A CLI found on PATH can give a different result. | `CatgirlsWorkspace/CatgirlsCalibrator/README.md` |
| `catgirls-studio` | `catgirls-calibrator` | `observed` | Catalog files. Check the profile, selection, source folder and local overrides. Studio can be closed. | `CatgirlsWorkspace/CatgirlsCalibrator/README.md` |
| `pixieengine` | `catgirls-calibrator` | `observed` | Graphics SDK. Compare the baseline to the package, compiled headers and loaded DLL. All three need to agree. | `CatgirlsWorkspace/CatgirlsCalibrator/config/baseline.json` |

See [graph replay and runtime identity](Catgirls.md#replay-and-runtime-identity) for executable checks and a reproduced mismatch.

## IRIS production

| Supplier | Receiver | State | Transfer and verification | Evidence |
| --- | --- | --- | --- | --- |
| `catgirls-studio` | `npc-lab` | `historical` | The A09 study reused Studio image and pricing code. Rebuilding its runner still needs the linked sources. The original masters and receipts stay local. | [`Runner.csproj`](../Tools/NPC-2.8-20261229/Lab/Runner/Runner.csproj) |
| `catgirls-studio` | `workshop` | `observed` | Selected Studio rows. Compare IDs, values and original digests with [the snapshot](../Tools/Procedural-01/recipes/catalog-source.json). The [fitted texture](../Tools/Procedural-01/sunburst_source.py) has its own digest. | [`catalog.py`](../Tools/Procedural-01/catalog.py) |
| `catgirls-studio` | `isolation` | `observed` | Release assemblies for the verifiers and selected Studio source files for workers. Check catalog and assembly revisions before accepting a reconstructed plan. | [`Studio.targets`](../Tools/Isolation/Studio.targets) |
| `catgirls-studio` | `body-fit` | `observed` | Originals and manifests give the pixel and selection identity. Upscaled copies change the dimensions and digest. | [`measure.py`](../Tools/Iris-Base/calibration/scripts/measure.py) |
| `isolation` | `body-fit` | `observed` | The two reviewed tables select the originals. Check [replacement history](../Tools/Isolation/Offline.md) and the manifest for each row. This is the selection step for the original image inputs. | [`measure.py`](../Tools/Iris-Base/calibration/scripts/measure.py) |
| `workshop` | `body-fit` | `observed` | Rig, generator and viewer templates. Stage the sibling directories together. The [viewer builder](../Tools/Iris-Base/calibration/scripts/viewer.py) also depends on this layout. | [`compile.py`](../Tools/Iris-Base/calibration/scripts/compile.py) |
| `lumen` | `workshop` | `derived` | Adapted motion code. Compare with [the pinned game version](../Tools/Lumen/tools/iris/motion.py) and rerun clip and foot contact checks before copying a change. | [`motion.py`](../Tools/Procedural-01/pixie/motion.py) |
| `workshop` | `lumen` | `observed` | The gameplay GLB and JSON under `assets/npcs/<id>`. Check inclusion, cast selection and exported behavior separately. | `Lumen/cmake/IrisActors.cmake` |
| `npc-lab` | `lumen` | `proposed` | This row concerns illustrated dialogue only. An appearance contract and live consumer remain open. The depth rig below is a separate delivery. | [`CharacterPresentation.md`](../CharacterPresentation.md) |

## Pixie and the game

| Supplier | Receiver | State | Transfer and verification | Evidence |
| --- | --- | --- | --- | --- |
| `pixieengine` | `pixielib` | `observed` | The standalone native library target gets GLM from `PixieEngine/external/glm` according to `recipes/solution.json`. See the reverse product relationship below. | `PixieEngineWorkspace/composition.json` |
| `pixielib` | `pixieinspector` | `observed` | Managed PixieLib via NuGet. Check the resolved package when a local library edit has no effect. | `PixieEngineWorkspace/PixieInspector/PixieInspector/PixieInspector.csproj` |
| `pixieinspector` | `pixieeditor` | `observed` | Core Inspector and ImGui view. `PixieEditor/src/PixieEditor.csproj` distinguishes the default packages from an explicit local project root. | `PixieEngineWorkspace/composition.json` |
| `pixieengine` | `pixieeditor` | `observed` | Public SDK for building the Editor. Check `PixieEditor/eng/EngineSdk.props`. A project opened in the Editor has a separate selection. | `PixieEngineWorkspace/composition.json` |
| `pixieengine` | `lumen` | `observed` | Private development SDK. Compare the preset, CMake cache and actual runtime. A shipping release selects a public authoring package and paired exporter independently. | `Lumen/.pixie-code/sdk.json` |
| `lumen` | `pixieengine` | `review` | Game evidence. Supply a minimal reproduction, SDK ID, revision, inputs, expected behavior and observed failure. Mock route tests and live sessions answer different questions. | `Lumen/tools/iris-acceptance/README.md` |
| `pixielib` | `nekolib` | `historical` | The .NET Framework compatibility comment explains an older design decision. It establishes no active build edge. NekoLib is `context-only` and cannot own a plan. | `PixieEngineWorkspace/PixieLib/dotnet/PixieLib/PixieLib.csproj` |

## Additional connections outside the route list

The CLI groups several contracts together. Other dependencies live only in the consumer. Check these boundaries before changing a build or declaring an asset adopted.

| Boundary | What the receiver reads | How to verify or recover |
| --- | --- | --- |
| Native PixieLib → Engine | `PixieEngine/external/CMakeLists.txt` compiles a saved copy under `external/pixielib/cpp` using vendored GLM. | Compare the embedded sources with the proposed change. Building the sibling PixieLib checkout leaves the embedded copy intact. |
| Editor → Lumen | A compatible Editor can author project files. Start at `Lumen/Lumen.pixie` and `scenes/main.scene`. | Review the actual saved diff. Test reload, then player behavior, then an isolated export. |
| Lumen → IRIS tool snapshot | [Three suites and their license](../Tools/Lumen/README.md) came from a recorded Lumen commit. The game retains the integrated copies. | Compare all three directories with the recorded revision. Preserve the notice and review game-side Python imports. |
| NPC depth study → Lumen companion | A selected `Depth/Iris-depth.glb` feeds the game-owned [companion builder](../Tools/Lumen/tools/iris/build.py). Its mapping records the source digest. | `Depth-Hair/Iris-depth.glb` is another rig with the same basename. Compare the parent directory and digest, then run the [rig tests](../Tools/Lumen/README.md#rig-fixtures-and-live-runs). |
| Workshop → duty clothing | `Lumen/assets/crew_district/duty.py` takes `--workshop` pointing to `Procedural-01`. It uses the generator, recipes and optimization modules. | It replaces `models/crew/duty.glb` or `duty-iris.glb` in the game checkout. Use an isolated copy. Verify the actual room and uniform. |
| Optimizer → optional crew package | `Lumen/tools/crew_export.py` takes `--workshop` pointing one level deeper to `Procedural-01/optimization`. Its Play copy requires `stage.py` and `release/play`. | A source-only stage lacks those release variants. Check their source hashes. Full detail can omit both `--workshop` and `--play`. |
| IRIS materials → prospective consumer | [Material publication](../Tools/Materials-01/generator/publish.py) creates a local inventory and preview. | Check the receiving material paths and channel assignments. A material named after a ship supplies no proof that the game loads it. |
| Earlier 2D prototype → Lumen | The game carries a source snapshot under `Lumen/third_party`. Its [project guide](https://github.com/Sakamoto0110/Lumen/blob/3b75124d6e954e89e92dc95c2e8f8258c6f885ac/docs/PROJECTS.md) describes provenance and notices. | The build reads the copy inside Lumen. Treat a change in the originating project as a separate integration decision. |
| Image service → local records | Studio and explicit IRIS image clients can produce images, receipts and failure records. | Preserve the original, matching manifest, request identity and retry history locally. Read the [provider boundary](../Coordination/README.md#provider-state) before submitting. |

For a new connection, identify the exact input, producer, receiver and first check that would detect a mismatch. If no receiver reads the output yet, record a study or proposal. Use the [handoff record](Operations.md#handoff-record) to pass on the evidence.
