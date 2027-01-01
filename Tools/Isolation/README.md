# Iris isolation tools

These tools reproduce the Studio 2.75 pilot studies, organize single-field variants and audit the results. The [offline workflow](Offline.md) covers local preparation, galleries, review and recovery. The scripts preserve the original Portuguese UI and catalog labels.

## Build and verify

Use Windows, the .NET 10 SDK or later with the .NET 10 desktop runtime, and a matching CatgirlsStudio checkout. Set `IRIS_STUDIO` to override the default Studio folder. The verifiers read the Release assemblies from `src/CatgirlsStudio.Engine/bin/Release/net10.0`. Build those in Studio first or pass `-p:StudioEngine=PATH` to select a compatible build. The remaining projects link Studio source files at build time. No application binaries, provider settings or study files ship here.

Run the following from this directory. Use a new local directory for each cohort's run state. The female verifier reads a Studio manifest containing a `selection` object. The male verifier reads the female `pilot.json` produced during organization.

```powershell
$studio = "$HOME/dev/CatgirlsWorkspace/CatgirlsStudio"
dotnet build female/verify/Verify.csproj -c Release
dotnet build male/verify/Verify.csproj -c Release
dotnet run -c Release --no-build --project female/verify -- $studio $manifest --check
dotnet run -c Release --no-build --project female/verify -- $studio $manifest "$stage/validated.json"
```

After organizing the female study, run the male verifier with `$studio`, the female pilot path and the new male stage's `validated.json` path. Run `male/prepare.py` on that stage before organization. The `male/human` verifier takes the Studio path, the validated plan and either `male` or `female`. It checks that switching species preserves the other selections. The `female/oval` verifier takes the Studio path, a failed selection manifest and a new prompt path. Its `replay` subproject takes the Studio path and a local JSON array of manifest paths.

## Separate operations

- Both `dispatch` projects accept `STAGE ROOT CAP INTERVAL_MS WORKERS`. Use cap zero for offline validation. The example below checks the prepared cohort and writes only local run state. A positive cap submits paid requests and requires an explicit trailing `--submit`. The male project also checks the `male-isolation` argument before that flag.
- The three female recovery clients in `retry-01`, `retry-02` and `oval-image` are specific to their original selections. They use the corresponding plan subdirectory as stage. Each requires its historical batch selector and a separate `--submit`. They can also launch GPU upscaling.
- The shared `enhance` worker takes `female|male STAGE ROOT`. It watches the matching manifests and runs local Real-ESRGAN. It drains after `api-done.txt` appears in the stage. Use `stop-upscale.txt` to interrupt it. The API stop marker is `stop-api.txt`. Always preserve the original run state and send markers.
- The optional `qa/head.py` and `qa/feet.py` Blender scripts use the staged workshop and calibration modules and render beside the scripts. Pass `-- female` or `-- male` to the head check. Run `qa/fit.py` with the path to a complete local calibration directory and Pillow to compare measured landmarks.

```powershell
dotnet run -c Release --project female/dispatch -- $stage $root 0 1000 1
```

Paid generation requires a current owner request. The coordination map records the decision. The standalone clients do not consult it. Building projects and checking a zero-cap plan do not submit requests.
