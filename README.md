# Project IRIS

**Interproject Resource Integration & Synthesis**

IRIS brings the Catgirls, Pixie and Lumen projects together. This private repository holds the production tools, the coordination map and the handoff documentation. Each project still owns its own checkout and delivery.

## Start here

Keep this checkout at `$HOME\dev\.Iris` next to the participating projects. Open PowerShell in the checkout with Git and Python 3.12 or newer on PATH. On other platforms, replace `.\iris.cmd` with `python -B Coordination/iris.py` for the portable commands.

```powershell
.\iris.cmd tools
.\iris.cmd status
.\iris.cmd workshop
```

The workshop runs on loopback. Close it with Ctrl+C. It opens the existing `Pictures\Catgirls\Iris\Procedural-01\artifacts` library if available. A new machine starts with an empty `.local\actors` library and the procedural Iris recipe. Use `workshop --root PATH` to pick another library. The fitted Violeta uniform uses the local Sunburst PNG. Set `IRIS_SUNBURST` to its full path if it lives elsewhere.

## Tools

| Group | What it does |
| --- | --- |
| [Character workshop](Tools/Procedural-01/README.md) | Creates and poses actors, optimizes geometry and packages Pixie exports. |
| [NPC lab](Tools/NPC-2.8-20261229/README.md) | Provides the 2D editors, expression and contact tests, Blender rigs, hair studies and A09 validation. |
| [Isolation](Tools/Isolation/README.md) | Verifies and organizes the two pilot cohorts, builds galleries and audits replacements. |
| [Body calibration](Tools/Iris-Base/README.md) | Measures the selected originals and checks the fitted models. |
| [Materials](Tools/Materials-01/README.md) | Bakes procedural PBR maps and builds a local viewer. |
| [Lumen integration](Tools/Lumen/README.md) | Preserves the actor builder, acceptance drivers and crowd replay at a recorded Lumen revision. |

Edit tool sources here. Some studies write beside their inputs. Use a fresh working directory when repeating one of those studies.

```powershell
.\iris.cmd stage .local\study --dry-run
.\iris.cmd stage .local\study
```

Staging copies the working versions of Git-tracked files under `Tools`, preserving their relative paths. It checks for conflicts before writing and never replaces an existing file. Supply local inputs as described in each group guide. Keep original studies, identity references, models, manifests from runs, provider records, credentials and builds outside Git. The original studies under `Pictures\Catgirls\Iris` remain independent.

## Coordination

Start at the [private coordination map](Coordination/README.md). Iris is local to this owner's environment and specialized for these projects. VAW is private and reusable across different projects. Codex currently coordinates work during active conversations. The map records the relationships, permitted tools, resource observations and delivery checks that would otherwise live only in those conversations.

Use `.\iris.cmd project workshop` or `.\iris.cmd plan actor-delivery` for a particular owner or handoff. The [resource manifest](Coordination/resources.json) contains defaults. The local API observation is stored separately in the ignored `Coordination/provider.local.json`. A fresh checkout starts paused with no credit observation. Reading a plan never dispatches a job. Keep Iris outside VAW workspaces, registries and automated deployment.

## Offline checks

```powershell
python -B -m unittest discover -s tests -v
python -B Tools/Procedural-01/tests/workshop.py
.\iris.cmd check
```

The first two checks run on a clean checkout. The last checks the installed workspaces, SDK pins, study files and the Lumen player against its delivery archive. It requires the owner's local environment.

## Characters

[Character presentation](CharacterPresentation.md) defines the three workstreams and their acceptance criteria.

- **2D** covers standalone sprites, portraits and illustrated dialogue. A character can ship entirely in 2D.
- **3D** covers playable characters, NPCs and fully animated 3D dialogue close-ups.
- **Hybrid dialogue** lets a conversation switch between 3D shots and illustrated 2D close-ups of the same speaker.

Both close-up styles are first-class choices. A conversation can stay in 3D throughout or use 2D for selected shots.

See the [character workshop](Violeta.md), [3D geometry profiles](Geometry.md), [3D gameplay export](PixieExport.md) and [PixieEngine roadmap](ForPixie.md) for implementation details.
