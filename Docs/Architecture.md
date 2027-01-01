# How the projects fit together

[IRIS home](../README.md) · [Connections and contracts](Contracts.md) · [First day and recovery](Operations.md)

A designer changes Violeta's jacket in CatgirlsStudio. The saved design changes. An already installed Lumen character keeps wearing the old jacket. To explain why, follow **which copy each program reads**.

1. Studio stores a selection of catalog IDs and can produce a reference illustration. The character workshop uses a reviewed selection of those catalog rows. A fitted outfit also uses a particular local texture.
2. The IRIS workshop builds a rigged study, converts it to a gameplay model and writes a mapping. The texture travels inside that model. Replacing an illustration on disk leaves the previous model intact.
3. Someone installs the verified pair in Lumen. The game declares the files for packaging, chooses the actor for the scene and can attach a separate duty uniform.
4. PixieEngine supplies the runtime that loads and draws the assets. The exported player reads its packaged copy. A successful preview in the workshop establishes only the appearance of the study.

That is the central maintenance rule. **Follow the consumer back to the exact bytes it loaded.** A commit, a package, a selection, a successful load and a reviewed result answer different questions.

## Read the system in three views

### 1. Production and runtime

```mermaid
flowchart TD
    Design["CatgirlsStudio"] -->|selected rows and artwork| Workshop["IRIS workshop"]
    Design -->|selections and originals| Isolation["IRIS isolation"]
    Isolation -->|reviewed tables| Fit["IRIS body calibration"]
    Workshop -->|rig and viewer| Fit
    Workshop -->|gameplay pair| Game["Lumen project"]
    Lab["IRIS NPC lab"] -->|selected study rigs| Game
    Game -->|declared files and game code| Player["Packaged player"]
    SDK["PixieEngine SDK"] -->|runtime and tools| Player
    Game -.->|motion code adapted once| Workshop
```

The workshop is a producer. Lumen can use prepared assets with Studio, the workshop, Blender, the Editor and the image service closed. The reverse direction is an intentional copy of selected motion code. A change in one copy requires review before it reaches the other.

Two useful products can end earlier. The NPC lab can deliver an illustrated study. The material generator can finish with checked texture maps and a local viewer. Neither output automatically enters the game's asset declaration. The [presentation design](../CharacterPresentation.md) describes where a future illustrated dialogue handoff would fit.

### 2. Building the tools

```mermaid
flowchart TD
    CG["CatgirlsEngine"] -->|graph SDK| CLI["CatgirlsCLI"]
    CG -->|graph SDK and scene data| S["CatgirlsStudio"]
    CG -->|graph SDK| C["CatgirlsCalibrator"]
    S -->|catalog files| C
    CLI -->|staged executable| C
    E["PixieEngine"] -->|Calibrator SDK| C
    E -->|Editor SDK| Editor["PixieEditor"]
    E -->|game SDK| G["Lumen"]
    Lib["PixieLib managed package"] --> Inspector["PixieInspector and ImGui"]
    Inspector --> Editor
    Editor -.->|optional authoring| G
```

These arrows identify **inputs**. They do not impose a single build order. For example, Studio can use its selected graph package without building the command-line tool. The Editor can restore a packaged Inspector while the independent Inspector repository is open in the same solution. The Engine's native math sources and the managed package in the diagram have different origins. See [the two native dependency directions](Contracts.md#pixie-and-the-game).

A workspace composition specifies the set of repositories and packages to assemble. A package carries the compiled interface and implementation that a consumer can actually use. Editing a sibling repository may have no effect until a package is rebuilt, selected and loaded.

### 3. Ownership and coordination

| Decision | Who owns it | Where to inspect it |
| --- | --- | --- |
| Which delivery matters, which reference to approve and whether a paid operation is permitted | Project owner | Current request and explicit approval. The [local provider record](../Coordination/README.md#provider-state) preserves a decision or observation. |
| Which producer can satisfy a request and how to verify the result | IRIS operator, currently a person or Codex during an active conversation | [Plans](../Coordination/pipelines.json), [connections](Contracts.md) and the receiving project's checks |
| Which repositories form a workspace, which commits and package manifests they select | Each workspace root | `workplace.json` declares membership. `composition.json` selects source revisions, dependencies and packages. `recipes/solution.json` describes the solution. |
| Which instructions, profiles, skills and local coordination services apply in an installed project | VAW and the project owner | Installed project guidance, bindings and activation records. A portable checkout has its own bootstrap instructions. |
| Which reusable icon, logo or asset has a known identity and provenance | The public [vD-Resources store](Continuity/VDR.md) | `dev/.resources/AGENTS.md` and `vdr info`. An alias identifies a file. A tag selects a set. Review terms before a handoff. |
| What ships and which tests count | The consuming project | Its asset declaration, build selection, package inventory and acceptance evidence |

IRIS stands for **Interproject Resource Integration & Synthesis**. Its [reader](../Coordination/iris.py) inspects records. It can open a loopback workshop or copy tracked sources on explicit commands. It has no resident job scheduler. There is no central transaction across repositories. A plan cannot grant authority, change another project's configuration, pair conversations or send an image request.

VAW means **Void Agent Workplace**. It manages work inside bound projects. The workspace roots and Lumen can have VAW installations. The [public IRIS recovery procedure](Continuity/README.md) operates independently. The optional IRIS installation check reads some installed records. A clean clone can run its own tests without VAW.

### Shared assets across the three views

`vdr` identifies both a project in the [operator map](../Coordination/projects.json) and a CLI available to several projects. The six arrows describe files already held by receivers. A change to the source store leaves every installed binary and checked-in copy unchanged.

```mermaid
flowchart LR
    VDR["vD-Resources"] -->|Inter and notice| Game["Lumen"]
    VDR -->|Inter, notice and PNG| Samples["PixieEngine samples"]
    VDR -->|ICO| Editor["PixieEditor"]
    VDR -->|ICO| Studio["CatgirlsStudio"]
    VDR -->|PNG and ICO| Neko["NekoLib docs and BundlerTool"]
    VDR -->|ICO| Setup["VAW Setup"]
```

The [file checks](Continuity/VDR.md#verify-the-receivers) compare each copy against a reviewed digest. An exact match establishes content identity. It cannot establish who first made the copy. Each consumer's own project file or packaging list determines where the resource is used. VAW Setup is local to the reference environment. The five public receivers can be checked independently.

## Find a checkout

These are sibling locations on the reference workstation. The tree shows ownership, not a list of mandatory clones. Each `[Git]` entry has a separate history. A path under `Tools` belongs to the IRIS repository.

```text
Home
├─ dev
│  ├─ AGENTS.md             common VDR guide for Codex
│  ├─ CLAUDE.md             common guide and relative VDR import
│  ├─ codex-vdr.cmd         session launcher for nested Git roots
│  ├─ Project-IRIS [Git]    named .Iris on the original workstation
│  │  ├─ Coordination       manifests, local reader and staging
│  │  ├─ Docs               this maintainer guide
│  │  ├─ Tools              six production and verification groups
│  │  ├─ tests              checkout and documentation checks
│  │  └─ .local             optional working copies, ignored by Git
│  ├─ CatgirlsWorkspace [Git]
│  │  ├─ CatgirlsEngine [Git]       native graph library and SDK
│  │  ├─ CatgirlsCLI [Git]          offline command-line client
│  │  ├─ CatgirlsStudio [Git]       character design and images
│  │  ├─ CatgirlsCalibrator [Git]   graph inspector
│  │  └─ SDKs                      selected graph, scene and Pixie packages
│  ├─ PixieEngineWorkspace [Git]
│  │  ├─ PixieEngine [Git]          runtime and SDK producer
│  │  ├─ PixieLib [Git]             native and managed libraries
│  │  ├─ PixieInspector [Git]       inspection and UI adapters
│  │  ├─ PixieEditor [Git]          authoring application
│  │  └─ SDKs                      separate public and internal selections
│  ├─ Lumen [Git]             game, installed actor pairs and tests
│  ├─ VAW [Git]               governance source
│  ├─ .resources [Git]        public vD-Resources catalog and CLI
│  └─ NekoLib [Git]           .NET libraries, reference manual and tools
└─ Pictures/Catgirls/Iris     private inputs, studies and run evidence
```

The [top-level files](Continuity/VDR.md#agent-discovery) belong beside the checkouts. The folder containing them can have any name. The offline companion places the reviewed catalog in `.resources` without a Git history. The full online recovery uses a separate Git checkout there. Keep these two kinds of store in separate parents.

The public workspace names link to their own setup guides at the revisions reviewed for this handoff. Use [CatgirlsWorkspace](https://github.com/Sakamoto0110/CatgirlsWorkspace/tree/68a6b8f9ffc4fbb032c6d27b574e7608918c2621) for character tools, [PixieEngineWorkspace](https://github.com/Sakamoto0110/PixieEngineWorkspace/tree/eda92e4e2e5bd1dec16a07e649d7d0d2c598df02) for engine tooling and [Lumen](https://github.com/Sakamoto0110/Lumen/tree/3b75124d6e954e89e92dc95c2e8f8258c6f885ac) for the game. Read the current composition before changing anything on a different revision.

## Names that look alike

| Name | Meaning in this project |
| --- | --- |
| IRIS, Iris, `iris` | The platform, the companion in Lumen, and a procedural recipe ID respectively. The procedural actor cannot replace the original companion just because both are called Iris. |
| `violeta` and `violeta-api` | Earlier procedural comparison and the fitted reference character. The latter ID also names a directory in Lumen. It does not request a new image. |
| CatgirlsEngine and CatgirlEngine | Repository and SDK product names. The latter uses the singular spelling on disk. |
| Calibrator and body calibration | CatgirlsCalibrator inspects graph choices. The IRIS calibration scripts measure silhouettes against selected images. |
| Catalog | A Studio character catalog contains design options. A scene catalog contains frozen graph data. An SDK catalog identifies package contents. Their versions and digests answer different questions. |
| Study and gameplay pair | Editable character output with its own rig versus a runtime GLB and matching gameplay JSON. A GLB is a binary glTF model. The mapping tells the game how to use it. |
| SDK, ABI and SDK ID | A software development kit supplies headers, libraries and tools. The application binary interface describes how compiled parts communicate. The SDK ID identifies a particular kit. A version label alone cannot establish that identity. |
| Workspace, workplace and worktree | A workspace root records integration. Its workplace contract identifies members. A Git worktree is a checkout of one repository at a branch or commit. |
| `stage` | The IRIS command copies sources. Isolation's `STAGE` holds run records. The optimizer's `stage.py` prepares a game variant. Git's index is separate from all three. |
| DevOps and Shipping | Lumen uses DevOps for the development player and its instrumentation. Shipping is a separate distribution build with a matching public authoring SDK and exporter. |

## Decide where to make a change

| Request | First edit | What needs independent verification |
| --- | --- | --- |
| Change which outfit choices are allowed | Identify the [Studio rule or graph constraint](Catgirls.md) before editing | Restore the selection, compare the generated prompt and replay any affected scene decision. Rebuild an actor only if that appearance is meant to change. |
| Correct a sleeve that bends badly | [Workshop mesh and weights](Production.md) for the base outfit, or Lumen's duty uniform source for a room-specific issue | Compare the same pose with the same actor, check the installed pair, repeat in the packaged game. |
| Move the character when looking sideways | Reproduce with the same input in Lumen. Inspect the game controller, rig mapping and SDK behavior separately. | Isolate a reusable defect before assigning work to PixieEngine. Keep a game reproduction after the SDK changes. |
| Make a new editor property visible | [Inspector and Editor](Pixie-Lumen.md) | Confirm which Inspector package or local source the Editor built against, then verify the saved scene and player. |
| Use a material in a room | [Material workshop](../Tools/Materials-01/README.md) for map production. Lumen owns the room material assignment. | Check channel interpretation, asset declaration and exported appearance. A successful bake ends the producer's test. |
| Add a new participant or pipeline | [Coordination manifests](../Coordination/README.md#maintaining-the-map) and [connection register](Contracts.md) | Confirm the other project's contract, inspect the plan, rerun the offline tests and perform the relevant consumer checks. |

For step-by-step setup and troubleshooting, go to [Operations](Operations.md). For a file-by-file trace, start at [the connection register](Contracts.md).
