# Offline isolation workflow

These tools preserve the two Studio 2.75 studies, including their field order and selection counts. They read trusted local files and never submit a request. Keep Python assertions enabled. Use Python 3.11 or later with Pillow, PowerShell 7 on Windows for the contact sheets, and Chrome for the optional browser tests.

## Set up one cohort

Run commands from `Tools/Isolation`. Each cohort uses a separate **stage** for local state and a **root** for the study. Use absolute paths to existing, disjoint directories outside the repository. Keep the study tree under `Iris-Base/isolation` or `Iris-Base/isolation-male` in a working copy. Preserve the original studies separately.

The corresponding C# verifier writes `validated.json` into the stage. For male selections, run `python -B male/prepare.py $stage` once to validate and reorder the file before organization. The example below uses the female study. For the second cohort use `male` instead of `female` and the corresponding paths.

```powershell
python -B female/organize.py $stage $root
python -B female/gallery.py $stage $root --status
python -B female/gallery.py $stage $root
```

- Run `organize.py` only once on an empty root. It writes the pilot, field favorites and selections table. The female gallery displays 140 variants. The male gallery displays the pilot and 181 variants.
- `gallery.py` reads local favorites, manifests, failure records and images. The optional stage file `notes.json` maps study numbers to review flags such as `outfit`. Its `through` entry is the highest reviewed number. The dispatcher supplies `sent/` markers. The gallery reads these markers to distinguish waiting and running entries.
- `--status` reports counts without changing the study. A regular run writes `index.html`. Add `--final` after all results or failures are present to write `results.csv`. Report ownership files in the stage protect unrelated or edited reports. Keep them with the working copy.
- For ongoing male review, `male/follow.py` refreshes the gallery until the stage contains `end-gallery` or both the dispatch and enhancement completion records are present.

## Inspect and audit

Run `python -B female/audit.py $stage $root --final` before recovery work, or `python -B male/validate.py $stage $root --final` on the completed male study. Omit `--final` during collection. Final checks use the original send markers. The male validator also checks `enhance/progress.jsonl`. The male `measure.py` script summarizes pose and garment coverage in the stage.

`female/inspect.ps1` and `male/face-inspect.ps1` take `-Root`, `-From`, `-To` and optional `-Cols`. They return a Base64 JPEG contact sheet. Run a cohort's `test.ps1 -Stage $stage -Root $root` to exercise the completed gallery in a disposable Chrome profile. Pass `-Chrome` for a custom executable. The male test accepts `-Pair` and `-Page`.

## Rebuild the female review

All nested Python commands still take the **top-level** female stage and root. Each plan is created once under its own stage subdirectory. The matching C# consumer reads that subdirectory as its stage. Keep plans, send markers, review decisions, accounting, browser profiles, caches and image files local.

1. `female/retry-01/plan.py` checks the first five wardrobe flags against the original results table, manifests and PNG hashes. It writes `retry-01/plan.json`. Once the corresponding results are available locally, `retry-01/compare.py` checks both versions. Pass `--verify` for validation only, or append the approved three-digit study numbers to build the first comparison page.
2. `female/retry-02/plan.py` checks the first plan, its five completed replacements and the 49 original flags. It prepares the remaining 44 entries. Both retry folders have `inspect.ps1` scripts that read their plans with `-Stage` and `-Root`. The second takes a one-based `-From` and `-To` range.
3. `female/audit_wardrobe.py` requires `--source-sha256` with the independently approved digest of the original `results.csv`, the stage notes and a sibling `Sunburst` study beside `Iris-Base` for duplicate checks. Run its `--final` check before the oval replacement.
4. `female/retry-02/publish.py` assumes the first five replacements were accepted. It reads both plans and `retry-02/review.json`, which maps the remaining study numbers to `ok` or `outfit`. Use `--preview` during review. Final publication adds the revised CSV and gallery and the second comparison page. Use `retry-02/links.py` and `retry-02/test.ps1` for checks.
5. The oval verifier takes the original failed manifest and writes `oval/prompt.txt` in the stage. `female/oval-image/prepare.py` checks the failure, favorite and updated prompt before writing `oval-image/plan.json`. With the replacement pair available locally, `female/oval/gallery.py` updates the revised table and gallery and creates the face comparison. Finish with `oval/links.py` and `oval/test.ps1`.

The resulting `resultados-revisados.csv` and male `results.csv` are inputs to [body calibration](../Iris-Base/README.md).
