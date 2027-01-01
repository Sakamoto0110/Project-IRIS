# Lumen tool snapshot

Lumen owns the integrated tools. This copy is pinned to [Sakamoto0110/Lumen at bd5474fa41ffebc2b8016c76b52a705ef8cdca70](https://github.com/Sakamoto0110/Lumen/tree/bd5474fa41ffebc2b8016c76b52a705ef8cdca70). The 21 Python files match that commit after line-ending normalization. In the three upstream guides, links to files outside these suites now point to that revision. The [original license](LICENSE) covers the tools. Models, captures, game content and SDKs stay separate.

| Local guide | Upstream source | Purpose |
| --- | --- | --- |
| [Iris](tools/iris/README.md) | [tools/iris](https://github.com/Sakamoto0110/Lumen/tree/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/tools/iris) | Build and test the companion rig and motion. |
| [Acceptance](tools/iris-acceptance/README.md) | [tools/iris-acceptance](https://github.com/Sakamoto0110/Lumen/tree/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/tools/iris-acceptance) | Inspect input routes and verify an exported player. |
| [Crowd](tools/iris-crowd/README.md) | [tools/iris-crowd](https://github.com/Sakamoto0110/Lumen/tree/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/tools/iris-crowd) | Compare crowd performance in an exported DevOps player. |

## Offline checks

Run these from this folder in PowerShell with Python 3.11 or newer. The commands inspect plans, run mock tests and show the replay options. They do not open the game.

```powershell
python -B tools/iris-acceptance/run.py --plan --cases 07 08 violeta
python -B tools/iris-acceptance/turns.py --plan
python -B -m unittest discover -s tools/iris-acceptance -p test_driver.py
python -B tools/iris-crowd/run.py --help
```

For the complete acceptance tests, expose the matching Lumen tools to this Python process. The walking profile test imports `crew_walk_profile.py`, which needs `crew_costs.py`, `crew_benchmark.py` and `crew_tour.py`. These stay in Lumen.

```powershell
$lumen = "$HOME/dev/Lumen"
python -B -c 'import sys, unittest; sys.path.append(sys.argv.pop(1)); unittest.main(module=None)' "$lumen/tools" discover -s tools/iris-acceptance -v
```

## Rig fixtures and live runs

For the rig tests, stage the `tools` tree in an isolated local folder. Copy the following files from Lumen next to it, preserving their paths. Use the actual Git LFS content for both models.

- `assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb`
- `assets/npcs/iris-gameplay/Iris-gameplay.glb`
- `assets/npcs/iris-gameplay/Iris-gameplay.json`
- `assets/npcs/iris-gameplay/reference/Iris-depth.reference.json`

Run `python -B -m unittest discover -s tools/iris -v` there with NumPy, for example using Blender 5.3's bundled Python. The tests read the prepared pair. Running `build.py` separately replaces the pair in the staged folder.

Live checks need an exported player and a fresh local evidence folder. The DevOps MCP route also needs PixieMcp and the matching private SDK. Crowd replay has no dry run. It requires all four short-hair variants and explicit `--source` and `--project` paths when run from this snapshot. Use the Lumen checkout for source metadata and the exported DevOps bundle for runtime data.
