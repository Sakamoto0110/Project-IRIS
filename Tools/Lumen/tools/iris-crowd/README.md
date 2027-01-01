# Iris crowd replay

Run this from the [Lumen checkout](https://github.com/Sakamoto0110/Lumen/blob/bd5474fa41ffebc2b8016c76b52a705ef8cdca70/README.md) with an exported DevOps player, the 0.8 private SDK and Python 3. The test bundle must include all four short-hair assets. The shipping game has no replay mode.

```powershell
python -B tools/iris-crowd/run.py "$bundle/Lumen.exe" --project "$bundle" --source "$PWD" --engine "$engine" --sdk-json "$sdk/sdk.json" --output "$evidence" --counts 1 4 8 --warmup 24 --frames 120 --size 1280x720
```

Use an empty machine workload and a new evidence directory. Keep all cases on the same GPU, driver and framebuffer size. The player loads the exported project in its own process for each combination of actor count, mirror state and optimization mode. The camera path and simulation clock are shared. The optimized run selects lower-density surfaces and reduces the frequency of pose evaluation and vertex uploads. No simulation tick is advanced by the reflection pass.

Read `report.md` for frame, animation, vertex upload, reflection and peak resident memory measurements. The memory figure includes the entire game, the default actor assets and the active geometry cache. Avoid dividing the total by the actor count to estimate the cost of a new actor. GPU timing can be absent if asynchronous queries have not completed. A final screenshot alone cannot establish motion quality. Inspect the trajectory and pose comparisons in `summary.json`, then review the changing geometry and clothing with the [interactive driver](../iris-acceptance/README.md). A timing threshold applies only to the tested route and hardware.
