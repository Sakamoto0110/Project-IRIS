# Recover and maintain the Pixie workspace

[Continuity index](README.md) · [Project IRIS](../../README.md) · [Pixie, Lumen and actor delivery](../Pixie-Lumen.md)

Use this guide to reconstruct the Windows build, make a change in one of the four products and prove which consumer received it. You can build the public workspace without IRIS, Lumen or a VAW installation. To build **Lumen itself**, skip to [the independent game build](#test-a-real-consumer).

## Choose the state you need

This is the source baseline checked on 1 January 2027. The [workspace instructions](https://github.com/Sakamoto0110/PixieEngineWorkspace/blob/ad37dc08a29bde1d0d48ecc157f36d174b04b4c5/README.md), [composition](https://github.com/Sakamoto0110/PixieEngineWorkspace/blob/ad37dc08a29bde1d0d48ecc157f36d174b04b4c5/composition.json) and [illustrated handover](https://github.com/Sakamoto0110/PixieEngineWorkspace/blob/4ae5dec23569da554e17bdb71dabecd263b0c844/Pixie-Maintainer-Handover.pdf) are pinned to specific revisions. The PDF lives in a separate history from the root README. Expected counts below belong to this composition. They are reference results for your run.

| Checkout and upstream guide | Commit | Version at that commit | Scope |
| --- | --- | --- | --- |
| PixieEngineWorkspace | `ad37dc08` | Composition schema 2 | Choose sources, package, dependencies and projects in the solution. |
| [PixieEngine](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/docs/architecture.md) | `131d4ed4` | 0.7.0.0 | Native runtime, player, C API, SDK and exporter. |
| [PixieLib](https://github.com/Sakamoto0110/PixieLib/blob/738be5f1132ea8b63ceb669d373b1571ac039a51/docs/development.md) | `738be5f1` | 0.3.0.0 | C++ and managed primitives, math, C++ events. |
| [PixieInspector](https://github.com/Sakamoto0110/PixieInspector/blob/73a8224887460c8e87b1c0570e95949f87c20410/docs/development.md) | `73a82248` | 0.4.0.1 | Object inspection, editing and four UI adapters. |
| [PixieEditor](https://github.com/Sakamoto0110/PixieEditor/blob/827b924e2e713cb830aed9a4f64549fe356eaa1d/docs/development.md) | `827b924e` | 0.6.0.0 | Desktop authoring, project and session management. |

**Recovering work beyond the pins.** At inspection, the four member HEADs matched the composition. Lib and Inspector were clean. The Engine working copy had moved its version file to 0.8.0.0 and contained additional 3D model support, rig and camera behavior, rendering, SDK and export changes. Editor had changes in project and viewport UI, scene editing, native session handling and tests. Some files were untracked. The [optional Pixie restoration](README.md#recover-the-local-pixie-work) includes those files and verifies the resulting Engine and Editor source trees. Compare that separate checkout to the clean baseline before continuing. An SDK ZIP alone cannot recover the corresponding development sources.

For an existing installation, start here from the workspace root. These queries examine each history separately. Keep any uncommitted work in place.

```powershell
$composition = Get-Content -Raw ./composition.json | ConvertFrom-Json
foreach ($folder in @('.') + $composition.sources.folder) {
    $folder
    git --no-optional-locks -C $folder status --short --branch --untracked-files=all
    git -C $folder rev-parse HEAD
    git -C $folder worktree list
    git -C $folder diff HEAD --stat
}
$composition.sources | Format-Table folder, commit
```

Check that each member is a separate repository with its own top level. A Git query inside an empty child directory can find the parent. Use `git -C <folder> rev-parse --show-toplevel` if uncertain. A clean workspace status by itself says little about a member. Compare against the full commit IDs even when a branch has the expected name.

## Restore a clean public workspace

Use Windows x64, Git, PowerShell 7.5+, Python 3.11+, Visual Studio 2026 with MSBuild, x64 C++ tools, Windows SDK 10.0.26100.0 and CMake 4.2+ including CTest. Put CMake and CTest from the same installation on PATH. Install **.NET SDK 10.0.403** for Editor and the .NET Framework 4.8.1 runtime for the second managed Lib test. The native runtime needs AVX2, FMA, F16C and OpenGL 4.5 core. Allow access to GitHub and NuGet.org. Use the VAW composition route separately for a managed installation.

Use one PowerShell session in a fresh, short parent directory. Stop on the first failed step. The example pins the root even if the default branch has advanced.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
git clone https://github.com/Sakamoto0110/PixieEngineWorkspace.git
Set-Location ./PixieEngineWorkspace
$revision = 'ad37dc08a29bde1d0d48ecc157f36d174b04b4c5'
git checkout --detach $revision
git status --short --branch
dotnet --list-sdks
cmake --version
ctest --version
python --version
```

Review `Bootstrap.ps1` and the pinned inputs. `workplace.json` defines membership. `composition.json` ties its digest and the digest of `recipes/solution.json` to four source commits and one SDK manifest. The recipe specifies which projects appear and the properties used in the generated solution. Avoid hand-editing the generated files.

```powershell
$inspection = ./Bootstrap.ps1 -Action inspect -Revision $revision
$inspection | Format-List Revision, State, Pins, Missing, Packages
```

Expect `missing_sources` on the first pass. Confirm all four sources and review the transfer allowance below before starting. A retry reuses completed members. If a commit cannot be retrieved, check the repository and commit in the composition with its maintainer. Substituting today's branch tip changes the baseline.

```powershell
./Bootstrap.ps1 -Action acquire -Revision $revision -SourceBytes 1800000000L
```

### Obtain the Editor SDK

The exact public SDK for this composition is in a historical CatgirlsCalibrator CI archive. Only its SDK subtree is needed. The current Calibrator selection and the standalone Engine release can have the same version and different SDK IDs. Verify the external archive, the catalog pinned by the composition and then the installed payload. The block stops if a destination already exists. If reusing an installation, compare its `sdk.json` hash to `$pin.sha256` and run the final verifier directly.

```powershell
$pin = $inspection.Packages | Where-Object id -EQ 'engine-sdk'
$sdk = Split-Path -Parent ([IO.Path]::GetFullPath($pin.manifest, $PWD.Path))
if (Test-Path -LiteralPath $sdk) { throw 'Inspect the existing SDK before continuing.' }
$download = Join-Path $env:TEMP ("pixie-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $download | Out-Null
$archive = Join-Path $download 'inputs.zip'
$url = 'https://github.com/Sakamoto0110/CatgirlsCalibrator/releases/download/catgirls-ci-inputs-20261219-210c245ff4ca/catgirls-calibrator-ci-inputs.zip'
Invoke-WebRequest -Uri $url -OutFile $archive
if ((Get-FileHash $archive -Algorithm SHA256).Hash -ine '210c245ff4ca5986ada48abcc7b9cabe56a5a7a3dbb12fdda8e4e496f1438e30') {
    throw 'Unexpected archive.'
}
[IO.Compression.ZipFile]::ExtractToDirectory($archive, "$download/inputs")
$source = "$download/inputs/SDKs/PixieEngine/0.6.0.0"
if ((Get-FileHash "$source/sdk.json" -Algorithm SHA256).Hash -ine $pin.sha256) {
    throw 'Unexpected catalog.'
}
New-Item -ItemType Directory -Path (Split-Path -Parent $sdk) -Force | Out-Null
Copy-Item -LiteralPath $source -Destination $sdk -Recurse
python -B ./PixieEngine/scripts/sdk/verify_sdk.py $sdk
```

Expect `SDKs/public/0.6.0.0/1db5853b-2024e298`, a public SDK ID beginning with `1db5853b` and 754 verified files. If retrieval is unavailable, seek an approved mirror matching the same digests. The native Engine, Lib and Inspector commands below can proceed from their sources while the Editor dependency is unresolved.

### Generate the solution and check the result

```powershell
$review = ./Bootstrap.ps1 -Action preview -Revision $revision
$review | Format-List PlanId, Members, Drift, Packages, Tools, SdkProperties, Changed, Files, Bytes
```

Check the SDK path, toolchain and planned writes. Resolve drift and repeat preview after any change. Supply the reviewed plan ID to generate the files.

```powershell
$prepared = ./Bootstrap.ps1 -Action prepare -Revision $revision -PlanId $review.PlanId
$prepared | Format-List State, OperationId
$verified = ./Bootstrap.ps1 -Action verify -Revision $revision
$verified | Format-List State, Drift, Changed, Solution, Filter, Projects, Filtered
dotnet sln $verified.Solution list
dotnet sln $verified.Filter list
```

Look for `unchanged`, no drift, no pending writes and 110 projects in `Integration/Pixie.Workspace.slnx` with 70 selected in `Integration/Pixie.Workspace.slnf`. Open the reported filter in Visual Studio. Keep the operation ID if preparation wrote files. To reverse that preparation, `./Bootstrap.ps1 -Action restore -OperationId $prepared.OperationId` restores the recorded integration files only. It leaves member histories, SDK installation and build outputs separate.

## Build and change one product at a time

The following are standalone builds. Start each block at the workspace root. Follow the composition's Engine → Lib and Inspector → Editor order. Record the original test results before editing. Choose a member branch or registered worktree for changes and leave the pinned recovery copy intact.

### PixieEngine

Start at `CMakeLists.txt`. The native route runs through `engine/app` and `engine/platform` for the player window, input, frame steps and presentation. The embedded route enters through `capi` with a context supplied by the host. Both reach `ProjectSession` and the `World` in `runtime`. `engine/core` supplies timing and diagnostics. `engine/render` owns graphics resources. A crash when closing a session warrants checking the order of teardown. Release GPU objects while the owning context is current, before the window or host releases it.

```powershell
Push-Location ./PixieEngine
try {
    cmake --preset vs2026 -DPIXIE_ENGINE_BUILD_TESTS=ON -DPIXIE_BUILD_SAMPLES=ON -DPIXIE_BUILD_TOOLS=ON
    foreach ($preset in 'vs2026-debug','vs2026-release') {
        cmake --build --preset $preset --parallel 2
        ctest --preset $preset --no-tests=error
    }
} finally { Pop-Location }
```

Expect a `build/` tree and configuration-specific outputs under `bin/`. Check `pixie.dll`, `pixie-player.exe` and `pixie-export.exe` in Release. The shorter workspace README build compiles just those targets with Engine tests disabled. A player compiled in Release can still be a development player. `cmake/PixiePlayerProfile.cmake` and the `player-devops`, `player-debug` and `player-shipping` presets distinguish capabilities.

For a first runtime fix, reduce the failing game to a component, input or scene transition. Add the smallest regression case under `tests/` and check its registration with `ctest --preset vs2026-debug -N`. Confirm the original failure, rerun both configurations and exercise the relevant sample. If the shared interface changes, follow the declaration in `capi/include` through the generated bindings and a rebuilt embedded host. To diagnose a rendering difference, capture the renderer and driver alongside the image. The pinned [Engine CI](https://github.com/Sakamoto0110/PixieEngine/blob/131d4ed4227323b6b5ebcdf511f97d00efa9e794/.github/workflows/ci.yml) uses Mesa llvmpipe, handles `lumen-facility-route` as a separate advisory sample and cannot establish hardware coverage or the state of the standalone Lumen game.

### PixieLib

Inspect `cpp/include` for primitives, `cpp/math` for math, and `cpp/events` for native event handling. Managed code lives in `dotnet/PixieLib`. For generated types edit the source templates under `Templates/`. The [layout contract](https://github.com/Sakamoto0110/PixieLib/blob/738be5f1132ea8b63ceb669d373b1571ac039a51/docs/layout.md) matters wherever values cross languages. Check field order, offsets, size and numeric type. The unsuffixed, `f` and `i` families use double, float and integer components respectively.

```powershell
$libBuild = Join-Path (Split-Path -Parent $PWD.Path) ("pixie-lib-" + [guid]::NewGuid())
cmake -S ./PixieLib/cpp -B $libBuild -G 'Visual Studio 18 2026' -A x64 "-DFETCHCONTENT_SOURCE_DIR_PIXIE_GLM=$PWD/PixieEngine/external/glm" -DPIXIE_BUILD_TESTS=ON
cmake --build $libBuild --config Release --parallel 2
ctest --test-dir $libBuild -C Release --output-on-failure --no-tests=error
dotnet build ./PixieLib/dotnet/PixieLib.slnx -c Release -m:2
dotnet run --project ./PixieLib/dotnet/PixieLib.Tests -c Release -f net10.0 --no-build
& ./PixieLib/dotnet/PixieLib.Tests/bin/Release/net481/PixieLib.Tests.exe
```

Require passing native tests and two managed `all checks passed` results. A first math change should add the same boundary case in both languages. Preserve the documented floating-point behavior, including `-ffp-contract=off` on GCC and Clang for parity tests. The managed checks are executables. A successful `dotnet test` with no discovered tests proves little here.

Why build Engine first? This Lib configuration borrows GLM headers from Engine's `external/glm`. In the other direction, Engine compiles a saved PixieLib 0.2.0 snapshot under `external/pixielib/cpp`, configured by `external/CMakeLists.txt`. To deliver a Lib fix there, update that dependency deliberately and rerun Engine tests. The managed path requires a separate package update in Inspector.

### PixieInspector

Start in `PixieInspector/Inspector.cs` inside this member. Trace reflection and selection through the node tree to `InspectorNode.Editing.cs` and the result or gesture seen by the host. Core behavior is shared. UI differences belong under `views/` for ImGui, WPF, WinForms or Avalonia. The core project restores managed PixieLib 0.2.0.

```powershell
Push-Location ./PixieInspector
try {
    dotnet build PixieInspector.slnx -c Release -p:EnableWindowsTargeting=true -warnaserror
    dotnet run --project hosts/TuxHost/TuxHost.csproj -c Release --no-build
    dotnet run --project hosts/TerminalHost/TerminalHost.csproj -c Release --no-build -- --dump
    dotnet pack PixieInspector.slnx -c Release --no-build -p:EnableWindowsTargeting=true -o artifacts
} finally { Pop-Location }
```

Require both hosts to exit successfully, `bindings: 36/36 ok` in the terminal dump and packages for core and four views. For a property defect, demonstrate the failing value in a host, including a multi-selection with mixed values and a locked field. Verify the proposed edit, cancellation and final object values. If the dump is correct and one view is wrong, test that view's interaction and focus handling. ImGui exposes chain and lock controls. Other views honor locks supplied by the host. A terminal dump alone cannot validate mouse interaction.

### PixieEditor

`src/Program.cs` starts the application. Follow `src/Ui/EditorWindow.cs`, `src/Editing/SceneAuthoring.cs`, `src/Inspection/` and `src/Native/EngineSession.cs` for scene changes. Editor tracks authored identity, selections and undo history. Engine owns the live World. After Play, Stop or another World replacement, verify the selection resolves against the new session before writing a property. A retained native handle can refer to an obsolete object.

```powershell
Push-Location ./PixieEditor
try {
    dotnet --version
    dotnet run --project tests/folder-browser/PixieEditor.FolderBrowserTests.csproj -c Release
    & ./eng/build.ps1 -SdkRoot $sdk -CatalogSha256 $pin.sha256 -Locked
    if ($LASTEXITCODE -ne 0) { throw 'Editor build failed.' }
} finally { Pop-Location }
```

The folder browser executable tests the model without a GPU or Engine SDK. It is a useful first change under `src/Ui/Browsing/`. Tests such as `tests/field-interactions` and `tests/start-screen` reference the full Editor and require its SDK properties. The locked build verifies the native header, generated C# binding and API metadata via `eng/EngineSdk.props`. Check `global.json` if SDK resolution fails. Editor disables .NET SDK roll-forward.

Open `PixieEditor/src/bin/Release/net10.0/PixieEditor.exe`. Select the verified folder with **Choose SDK**. In a disposable project, add an entity, edit a property, undo and redo, save and reopen. Enter Play, stop and edit the same entity again. Compare the saved value and the player's behavior. Protect unsaved edits if a file changes externally. Follow the [Editor handbook](https://github.com/Sakamoto0110/PixieEditor/blob/827b924e2e713cb830aed9a4f64549fe356eaa1d/docs/handbook.md) for the UI.

| Symptom | Check first |
| --- | --- |
| Sibling Inspector change has no effect | `src/PixieEditor.csproj` and `src/packages.lock.json` select Inspector and ImGui 0.4.0. A separate development build must explicitly select `PixieInspectorLocalRoot` or use candidate packages. Check the resolved references. |
| Editor builds but refuses a project | Compare the selected runtime's C API revision to the compiled bindings, then the project's SDK requirement and compatibility policy. Independent Scenes require revision 29. A public Editor cannot select a private development SDK. |
| Native game code fails after a successful Editor build | Check `profiles/authoring/Release/profile.json` in the pinned SDK. Its module build needs MSVC 19.51.36260.0 and Windows SDK 10.0.26100.0. Rebuild modules in the selected SDK's cache. Never reuse an incompatible DLL. |
| Editor fails before opening the first scene | Check the x64 .NET runtime, MSVC redistributable and graphics environment. The packaged Hexa backend imports the Vulkan loader even for an OpenGL session. |

## Test a real consumer

For shared asset changes, run `.\iris.cmd assets pixieengine --root "$tree"` and `.\iris.cmd assets pixieeditor --root "$tree"` from current IRIS. Use the parent of `PixieEngineWorkspace` as `$tree`. The [VDR checks](VDR.md#verify-the-receivers) cover the fonts and notices in seven samples, the sprites PNG and the Editor's ICO. Rebuild the affected target and inspect its own resources. Changing the sample image cannot replace the Editor's executable icon.

Lumen has an independent [public Windows handoff](https://github.com/Sakamoto0110/Lumen/blob/65123c7041097f5fd2ddb96c1025f6a2d8fc09d1/docs/HANDOFF.md#build-on-windows). For that baseline, start from a separate Lumen clone with Git LFS installed and hydrated, MSVC v145 19.52.37029 or newer in that toolset, the corresponding x64 redistributable and CMake tools. From the Lumen root, run `./tools/Build-Public.ps1`. It verifies a **public 0.8.0.0 SDK** under `build/inputs/e776cafb-9e637e1e`, uses `cmake/public/.pixie-code/sdk.json` for `authoring/Release`, checks assets, builds and runs four tests. Start `./build/public-release/bin/Release/Lumen.exe` inside the checkout and walk through the game. The build script never opens the window.

To test distribution separately, use `./tools/Build-Public.ps1 -Export` in a clean Lumen checkout with Ninja. This stages the public requirement under `build/ship/project` and invokes the paired exporter for `shipping/Release`. Keep the staging tree intact until verification finishes. The root `.pixie-code/sdk.json` remains the private local-development selection. See [Lumen continuity](Lumen.md) for the complete game and export checks.

**A successful public Lumen build tests its downloaded SDK.** To claim a fix from a new Engine revision, first build and verify an SDK candidate, explicitly select that candidate in a separate compatible consumer build, and record the actual catalog hash and runtime loaded. Repeat the original regression and the player check. The same rule applies to the Calibrator and Editor, which pin different 0.6.0.0 catalogs.

## Continue the work and prepare a release

1. **Reconcile scope.** Read the relevant member's `ROADMAP.md`, `TODO.md`, `TASKLIST.md` and `docs/VALIDATIONS.md`. At these pins, Engine lists standalone input, dynamic lines and markers, standalone UI and Unicode, and static 3D import as planned under `PIXIE-TODO-062` through `065`. Check later code and evidence before starting, especially for models. Editor records no active local parent. Inspector retains a conditional shared contribution in task 249. Lib records completed events adoption tasks. Historical status alone cannot settle the scope of new work.
2. **Trace one change to one owner.** For a missing Inspector property, check whether the native session exposes the descriptor, the Editor maps it, the Inspector core creates the node, then the view draws it. Capture the first failed step and a passing control. Run the member checks above and `pwsh -File ./checkdocs.ps1` from that member for documentation changes.
3. **Rehearse the correct artifact.** Engine's `.github/workflows/publish.yml` runs CI and prepares SDK and Runtime candidates, with a separate draft option. Validate the catalog and payload with `scripts/sdk/verify_sdk.py`, including the exporter described in `docs/game-export.md`. For Editor, `eng/rehearse-release.py` needs Engine's `release.json`, SDK ZIP, trusted archive and catalog hashes and a fresh output directory. Check the receipt, ZIP and checksums under `assets/`. Editor's `.github/workflows/ci.yml` receives the approved Engine run and artifact as explicit inputs.
4. **Check public versions.** Lib and Inspector project four-part `version.json` values to three-part NuGet versions. Inspector 0.4.0.1 still projects to 0.4.0. Check existing tags and package versions before choosing a release number. Their manual `publish.yml` workflows on main run CI before publishing and tagging. Inspector ships the core and four views together. A local pack is sufficient for rehearsal.
5. **Record adoption independently.** Keep the source revision, test configurations, renderer, failing and passing cases, artifact digests and consumer receipts. Update the relevant consumer's pin or lock in its own review. If changing the workspace, update the composition at the root, repeat preview and verify, then reproduce from a fresh checkout. Keep the previous verified composition and packages available for rollback. Preparing a workspace does not publish a product or move any consumer.
