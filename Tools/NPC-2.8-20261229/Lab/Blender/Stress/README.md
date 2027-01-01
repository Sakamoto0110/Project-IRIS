# Stress qualification for the shipped Iris rig

Run from the experiment folder.

~~~powershell
.\Lab\Blender\Stress\Run.ps1 -Count 6144
~~~

The wrapper requires Blender 5.3. It pins the delivered Iris.blend by SHA-256 and records the name, size, write time and content hash of every prior file in artifacts/Blender before and after testing. Generated evidence stays under artifacts/benchmarks/BlenderStress. Blender settings and a temporary round-trip file stay under this script's cache directory. The temporary .blend is removed after verification when its hash matches. The original file is never saved. Blender runs twice, each time in background mode with two worker threads, no network calls and automatic script execution disabled.

## Reading the results

- Summary.md contains the measured counts, largest errors and a practical note about bending a limb across its pole.
- report.json includes per-metric percentiles and zero-based worst-case indices. The seed and case index identify each generated pose. Distances use source pixels, dividing Blender distances by 0.01.
- primary.json retains the first process results, plus control and output fingerprints for all edited and original marker frames in the test copy.
- immutable-inputs.json compares all prior output files, including the delivered .blend.

## What the checks mean

The primary run samples every paired wrist setting and every combined expression, mouth and eyelid setting. The two permutations cover their separate state spaces. They do not enumerate the full Cartesian product of both spaces. All 24 editable controls are exercised. The dependency graph updates after every edit. A second pass visits the same cases in reverse order. Comparisons use byte-level fingerprints of all 38 evaluated bone matrices, sprite depths, shape-key weights and render and viewport visibility states. The primary pass separately checks actual view-layer membership and the deformed position of one hand and one sleeve vertex per side.

The independent reference calculates expected control positions from the rest hierarchy. It projects each target onto the reach annulus, then uses circle intersections and Heron's formula for the two allowable middle-joint positions. The pole determines the selected side whenever the branch is well defined. The centre of the annulus has no unique projection direction. At that point the test checks the endpoint radius, lengths and continuity. At less than 0.25 source pixels from a straight or folded state, or less than 0.001 pixels from the pole axis, either bend direction is accepted and the nearest possible joint is measured. Separate probes deliberately cross these singularities and record the resulting jump.

The numerical acceptance limits are 0.5 source pixels for endpoint projection and middle-joint location, 0.01 for lengths, control positions, seams and mesh attachment, 0.001 for out-of-plane drift and 0.0001 for differences between unit orientation vectors. Render flags, layer sets, driver validity and deterministic fingerprints require exact agreement.

The second process opens a duplicate with eight additional keyed poses and all six original markers. It verifies the saved input values and evaluated output, edits each frame, then restores its keys. This is a timeline reset test. It does not exercise the desktop undo stack. The reported dependency graph timings exclude generation, validation, rendering and UI interaction. No random frame is rendered by this harness.
