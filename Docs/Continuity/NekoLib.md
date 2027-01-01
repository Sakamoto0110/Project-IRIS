# Maintaining NekoLib after 3.1.0

[Continuity index](README.md) · [IRIS home](../../README.md) · [NekoLib source](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/README.md) · [Release](https://github.com/Sakamoto0110/NekoLib/releases/tag/v3.1.0)

NekoLib is a family of libraries for Windows terminals, kiosks and point-of-sale applications. Its release is independent of the game and both workspaces. A maintainer can start here with a single checkout. IRIS lists NekoLib as historical context in the Pixie map because PixieLib mentions an older compatibility decision. No Pixie or Catgirls build is required for this guide.

## Pick the baseline before changing anything

The stable reference for this handoff is `v3.1.0` at `7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4`. The development branch is `master`. The tag is annotated. Resolve its commit before comparing it to a release or package. The source of a particular deployment may differ.

For the exact handoff revision, use the [source restoration procedure](README.md) with `--only NekoLib`. For ongoing development, a full clone is useful because it includes tags, history and remote branches. From an empty parent directory run the following once.

```powershell
git clone https://github.com/Sakamoto0110/NekoLib.git NekoLib
if ($LASTEXITCODE) { throw 'Clone failed' }
Set-Location NekoLib
git status --short --branch
git worktree list
git rev-parse 'v3.1.0^{commit}'
git log --oneline v3.1.0..origin/master
```

An empty log means there are no additional commits on that remote branch relative to the tag. For a reproduction use a fresh checkout of the release. For a fix select the intended development branch and record any divergence. Preserve uncommitted work. The restored shallow copy already starts at the exact commit. It may have no tag refs.

Before attempting a fix, identify which application shows the issue, its resolved package versions, the target framework, the UI adapter if any, the process architecture and the operation that fails. A NuGet consumer, a source project reference and a test with an in-process substitute answer different questions. Retain a small reproduction on the released family.

## Build and test from source

Use Windows x64, PowerShell 7, Git, the .NET Framework 4.8.1 developer pack, the .NET 10 SDK and a .NET 9 runtime with the desktop components. The [CI definition](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/.github/workflows/ci.yml) installs the 9 and 10 SDKs. A machine with a newer default SDK may select it. Check from the solution directory. To reproduce a particular selection, put a `global.json` choosing the installed SDK in an isolated parent outside the checkout. Record the result of `dotnet --version`.

```powershell
dotnet --list-sdks
dotnet --list-runtimes
dotnet --version
dotnet restore NekoLib.sln
if ($LASTEXITCODE) { throw 'Restore failed' }
dotnet build NekoLib.sln --configuration Release --no-restore
if ($LASTEXITCODE) { throw 'Release build failed' }
dotnet test NekoLib.sln --configuration Release --no-build --no-restore -m:1
if ($LASTEXITCODE) { throw 'Inspect the first failing target and test' }
```

The restore resolves the package graph. The build compiles the selected target frameworks. The test command runs the solution suites serially. On a constrained machine `-m:3` on the build limits MSBuild parallelism. Count the target runs, failed and skipped tests as well as totals. A filtered test does not establish solution coverage.

The release's [master CI](https://github.com/Sakamoto0110/NekoLib/actions/runs/52219719962) and [tag CI](https://github.com/Sakamoto0110/NekoLib/actions/runs/52220139952) each recorded 2,369 tests over 26 target runs, with zero skips or failures. Compare against the matching revision. A different total needs an explanation by assembly and framework. Windows desktop scenarios, interactive designers, real equipment and package-only consumers have separate procedures.

## Reproduction record

On 1 January 2027 a clean checkout of the release commit built in Release mode with SDK 10.0.402, 178 warnings and zero errors. Documentation and premise validation passed. The API check verified 42 baseline files. When using `verify-public-api.ps1 -NoBuild`, first build `src/Tools/NekoLib.PublicApiTool/NekoLib.PublicApiTool.csproj` in Release. Building the solution alone left that executable absent. The default verification command builds its prerequisites.

The first solution run passed 2,367 of 2,369 tests with zero skips. Preserve these two observations if a later run fails intermittently.

| Target | First failure | Follow-up on the same binaries |
| --- | --- | --- |
| Watchdog, `net481` | `WatchdogAttachTests.Start_ValidInitialPid_AttachesWithoutLaunchingSecondProcess` failed while reading the initial process module name. | The individual test passed, then the whole target passed 146 of 146. |
| Devices, `net9.0` | `DevicesF1Tests.SendAsync_DefaultOff_LateReplyIsDeliveredToTheNextOperation` saw an unexpected true value. | The whole target passed 50 of 50. |

A second complete solution run on the same Release binaries passed **2,369 of 2,369 tests across 26 target runs**, with zero skips. Keep the initial logs when rerunning. Record the framework, elapsed time, concurrent processes and first exception. A passing retry does not explain the original cause. Do not change a timeout, remove an assertion or update a baseline solely to obtain a green run.

## Locate the owning code

For branding, the reference manual reads `docs/assets/neko-purple-light.png` while BundlerTool selects `NekoLibPurpleIco.ico`. These match different [VDR aliases](VDR.md#verify-the-receivers). Run `.\iris.cmd assets nekolib --root "$tree"` from current IRIS, using the parent of `NekoLib` as `$tree`. Verify the published site and the executable separately. The library packages can still be maintained without a VDR checkout.

Start at the [module map](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/README.md#module-map). The following table covers all 24 published IDs. Prefix each name with `NekoLib.`. The last column gives the first useful observation for a change.

| Package suffixes | Source under `src/` and contract | First verification |
| --- | --- | --- |
| `Core` | [Core](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Core/REFERENCE.md) | Establish ownership and disposal order. Reproduce a failure while another consuming module still holds a reference. |
| `Logging`, `Telemetry`, `Inspection` | Corresponding folders, each with a separate reference in `docs/modules/` | Compare what an observer receives, the callback lifetime and the disabled case. Avoid leaking application payloads into diagnostics. |
| `Diagnostics`, `Diagnostics.Windows` | [Diagnostics](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Diagnostics/REFERENCE.md) | Run the portable path separately from the Windows integration and capture OS-specific error handling. |
| `Data` | [Data](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Data/REFERENCE.md), `Data/NekoLib.Data/Query/QueryBuilder.cs` | Compare the structured query, bound parameters, null/type conversions and old caller overload resolution. |
| `Devices`, `Pipes` | [Devices](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Devices/REFERENCE.md) and [Pipes](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Pipes/REFERENCE.md) | Distinguish device ownership from IPC. Check disconnect, cancellation and disposal. A fake transport cannot qualify hardware. |
| `Mvvm` | [Mvvm](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Mvvm/REFERENCE.md) | Check property notifications, command state and disposal in a consumer. |
| `Navigation`, `Navigation.WinForms`, `Navigation.Wpf` | [Navigation](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Navigation/REFERENCE.md) | Exercise two hosts and dispose one while the other is active. Verify the owning UI thread and the surviving page. |
| `Navigation.WinForms.Design`, `Navigation.Wpf.Design`, `Navigation.Generators` | [Navigation manifest](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Navigation/MANIFEST.md) | Distinguish controls, design-time dependencies and generated registrations. Check the installed app without loading IDE tooling. |
| `Watchdog`, `Watchdog.Host` | [Watchdog](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Watchdog/REFERENCE.md) and [host](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/WatchdogHost/REFERENCE.md) | Check client, child process and host protocol independently. Run recovery tests only against disposable test applications. |
| `Http`, `Http.Contracts`, `Http.AspNetCore` | [Client](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Http/REFERENCE.md) and [hosting](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Http/HOSTING.md) | Check contract selection, response lifetime, cancellation, stream completion and disconnect handling. |
| `Mcp`, `Mcp.Generators`, `Mcp.AspNetCore` | [Runtime](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Mcp/REFERENCE.md), [generator](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Mcp/GENERATOR.md), [HTTP](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Mcp/HTTP.md) | Compare advertised schemas and real invocations across the selected transports. Exercise endpoint access, cancellation and cleanup. |

The package set comes from [pack-local.ps1](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/eng/pack-local.ps1). `src/Hosting/NekoLib` supplies compatibility and version code. `Watchdog.Generators` is an internal project. Neither adds another published ID to that list. The two published generation packages target `netstandard2.0`. Both ASP.NET Core adapters target `net10.0`. Check the selected project for `net481`, `net9.0` or `net9.0-windows` client support. A build for one target cannot substitute for a different host's test.

## Trace a change to a real consumer

### Navigation and desktop lifetime

Start with `src/Navigation/NekoLib.Navigation/NavigationHost.cs` and `Runtime/Core/NavigationRuntime.cs` under that project. Follow the adapter that binds the actual panel or window. The application owns a separate host reference for each display. Hosts have their own current page, history, session, timers, overlays and cache. Check the binding in the [migration guide](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/modules/Navigation/migrations/host-binding.md) before updating older code.

1. Bind two panels with valid handles on their UI thread. Navigate in A, then in B. Verify each stack and current page separately.
2. Close B during outstanding callbacks. Observe whether the caller sees teardown failure and whether subscriptions, timers and overlays detach. Keep A usable.
3. If cleanup fails, surface the failure to the owner and block recreation on the same binding until cleanup is confirmed. A heartbeat shows that some code ran. It cannot diagnose the cause of a stalled callback.
4. Compare the [pilot closeout](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/history/nekolib-3-pilot-closeout-2026-12-26.md) with the current code before making a claim about the release. The injection results describe the tested pilot. Proposed supervision requires its own implementation and verification.

Run the Navigation unit project, then the relevant package consumer under `tests/NekoLib.PackageConsumers/NavigationHosts`. For design-time work verify both IDE behavior and the runtime output directory. Keep optional designer dependencies out of the deployed terminal. A controls assembly used by the application may be a runtime dependency.

### MCP or HTTP

A missing tool can originate in discovery, registration, endpoint visibility or the handler. Inspect `src/Mcp/NekoLib.Mcp/McpToolRegistry.cs`, then the registration and generated code used by the consumer. Use `McpDescription` for MCP metadata. Check generator diagnostics and keep the analyzer dependency private. Compare generated and reflection-based discovery with the same fixture. Test cancellation during a call and disposal with a live session.

For a web-only difference, inspect per-request identity and allowed tools at the endpoint, then the selected handlers. For shared operations, establish which transports use the same executor. Never record credentials in a reproduction. For ordinary HTTP, trace the shared contracts into `Http/NekoLib.Http.AspNetCore/HttpRoutes.cs` and `HttpEventWriter.cs`. Reproduce a partial response, client cancellation and final disposal separately. Check [the changelog](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/CHANGELOG.md#310) for dependency and .NET Framework binding changes when a consuming application fails to load an assembly.

### Data or another library

Choose the narrowest test that reproduces the issue. After a successful Release build, these commands exercise one legacy client and one modern client.

```powershell
dotnet test tests/NekoLib.Data.Tests/Unit/NekoLib.Data.Tests.Unit.csproj -c Release -f net481 --no-build
if ($LASTEXITCODE) { throw 'Data regression on .NET Framework' }
dotnet test tests/NekoLib.Data.Tests/Unit/NekoLib.Data.Tests.Unit.csproj -c Release -f net9.0 --no-build
if ($LASTEXITCODE) { throw 'Data regression on .NET 9' }
```

When changing overloads, restore and compile the [legacy package consumer](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/tests/NekoLib.PackageConsumers/DataLegacyOverloads/DataLegacyOverloads.csproj) against the candidate. When changing process lifetime, use the documented [runtime scenarios](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/runtime_tests/README.md). Building a scenario leaves execution untested. The [test catalog](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/tests/README.md) distinguishes these checks.

## Keep contracts, packages and releases aligned

1. Read [development](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/docs/development.md), [roadmap](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/ROADMAP.md) and [promoted work](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/TODO.md). A previously promoted item can still have an implementation gate. Confirm whether an older documentation task still applies. Record a new finding in its owning module before treating it as scheduled work.
2. Inspect the module's `MANIFEST.md`, `REFERENCE.md`, `ISSUES.md`, `FINDINGS.md` and `VALIDATION_REQUIREMENTS.md`. Update the contract and append dated validation evidence. Keep historical results at their original revisions.
3. Compare compiled API signatures against `eng/public-api/`. Review the member, target, consumer impact and migration path before changing an approved baseline. A regenerated baseline alone removes the signal the check was designed to give.

```powershell
.\eng\verify-docs.ps1
.\eng\verify-premises.ps1
.\eng\verify-public-api.ps1
git diff --check
```

4. For a candidate, use `eng/pack-local.ps1 -PackageVersion <new-version>` on a clean checkout. Choose a fresh version from the intended family. The default `1.0.0-local.3` is a development setting. Keep the 24 packages aligned. Build the separate, out-of-solution bundler with `eng/build-bundler.ps1` if needed. Check produced packages in `artifacts/local-feed`. Retain hashes and source commit.
5. Run `eng/test-candidate-packages.ps1 -PackageVersion <same-version>` against that feed. Its cases cover WinForms, WPF, MCP and Data. Verify the affected application with NuGet inputs and no accidental direct source reference. Inspect the resolved graph, binding redirects for older targets and runtime output. Preserve the previous set so the application can roll back as a unit.
6. Publication is a separate, authorized operation. The [release workflow](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/.github/workflows/publish-nuget.yml) consumes a reviewed draft release, source commit, coordinated version and asset-set digest. The [3.1.0 run](https://github.com/Sakamoto0110/NekoLib/actions/runs/52220630102) used 24 packages and 21 symbol archives. After publication, [verify-published-packages.ps1](https://github.com/Sakamoto0110/NekoLib/blob/7ce7f6d5b043b8379ac3ce46dc5e9eb942747de4/eng/verify-published-packages.ps1) compares signed downloads to the candidate with a fresh evidence directory. Account for index propagation before retrying a publication.

Leave a [handoff record](../Operations.md#handoff-record) with the failing consumer version, first failing target, reproducer, changed contracts, package IDs, tested platforms, result and the next decision. Keep a stable release in place until the consuming application has been checked.
