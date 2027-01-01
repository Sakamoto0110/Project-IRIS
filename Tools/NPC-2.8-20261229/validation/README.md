# Independent Iris validation

Run the following commands from this directory with Python 3.11+ and Pillow 12.1+.
The local run used Python 3.15.1 and Pillow 13.0.0.

~~~powershell
python -B -m unittest -v test_validate_iris
python -B validate_iris.py --pairs 12
~~~

The default checks P01 through P12. The count is a prefix length, so use 10 for P01 through P10.
Each pair uses the arch and alpha PNGs in the sibling upscaled directory.
The two A09 PNGs are pinned by SHA-256 independently of the generator.
No network, API credentials, prompts, generation logs or metadata scores are needed.

Reports go to the local `../artifacts/reports/Independent/` directory.
Start with Review.md, open each available panel and use measurements.json for the underlying measurements.
A new run refreshes the tables and available panels. Only panels linked by the current report belong to that run.
The technical exit status is 0 if all requested files can be measured and no format, size or opacity failure was found.
Status 2 indicates unavailable or technically failed files, or invalid command arguments.
Reference failures stop execution before publishing a report.
Visual differences do not determine exit status.

The tool estimates likely color regions and foreground geometry. Review the actual images before reaching conclusions.
Check eyes and expression, hair silhouette, ear tufts, tail color and continuity, head and body proportions, hands,
gesture, clothing details, stance, crop, retained background, edge cleanup and shadows. Distinguish changes requested
across IDs from mismatches within a pair. The local measurements cannot identify a person or certify a generation model.
Synthetic test masks are control fixtures derived in memory. They provide no evidence about production cutout quality.


## Source matte and detail checks

After the main validator, run `python -B compare_mattes.py` with all 12 originals in generated/ and all 12 matching upscales present.
This writes MatteComparison.md, MatteComparison.json, three hand sheets, two edge sheets and VariationCheck.png.
The gesture windows and variation crops are specific to this batch. Review new poses before reusing them.
VisualVerdicts.md is an independent authored review and does not change when running either script.
