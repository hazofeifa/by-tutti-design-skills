# Audit closure — v2.16.2

This patch completes the pending local input-validation corrections after the
[phase 15 audit](audit-phase15.md) and v2.16.1 destination-profile fix. It retains
the same 18 skills and 23 CLI commands. Existing local corrections were preserved
and integrated with the current `main` before validation.

## Corrected boundaries

| Input or operation | Behavior in v2.16.2 |
|---|---|
| ICC | Check the 4 MB limit, signature, exact declared size, tag-table bounds, four-byte tag alignment and data ranges before opening with LittleCMS. Identical shared data ranges remain valid; partially overlapping ranges are rejected. |
| SVG preflight and optimization | One incremental parser enforces the 5 MB, 20,000-element and 64-descendant-depth limits. UTF-8 text with NUL bytes, DTD/entities and processing instructions is rejected; an ordinary XML declaration is allowed. No external resources are fetched. |
| SVG physical scale | Preserve positive dimensions below six decimal places; compare aspect ratios without overflowing division so extreme values still receive review findings. |
| External JSON loaders | Enforce a 2 MB upper bound and 64 container levels, reject NaN/infinity and float overflow, and preserve existing duplicate-key rejection. Existing callers may apply smaller file limits. Covers evaluation, orchestration, workflow, and review-response parsing. |
| Raster loading | Turn malformed structure errors from Pillow into controlled input errors, in addition to existing pixel/decompression limits. |
| Raster physical size | Reject widths that cannot be represented by PNG's pixels-per-meter metadata. Encode before creating the output, so validation or encoding failures do not leave a new partial file. Existing files are never overwritten. |
| Optional generation uploads | Explicitly omit inherited ICC data from PNG payloads. Local fit/merge operations retain their ICC profiles. Regression clients are mocked; tests make no external image requests. |

## Reproducible checks

From a Python 3.11+ environment with Pillow 13+, install the package and build
tools, then run:

```text
python -m pip install . wheel "setuptools>=68"
python -m unittest discover -s tests -v
python scripts/evaluate_routes.py
python -m tools.distribution doctor
python -m tools.distribution validate
python scripts/check_malformed_inputs.py
python scripts/check_malformed_inputs.py --installed
python scripts/smoke_local_processing.py
python scripts/build_release.py dist/audit-closure
```

Use a new destination for each bundle build. The builder compares wheel resources
against source, creates the combined and individual skill ZIPs, and writes
SHA256SUMS.txt. CI runs tests, routing, the installed malformed-input corpus,
installed processing/resource checks and bundle construction in all nine
Linux/macOS/Windows × Python 3.11/3.12/3.13 combinations. Release tags are created
only after the PR and merged-main matrix pass; the tagged workflow tests and
builds again before publishing its assets.

The corpus uses small synthetic ICC, PNG, TIFF, SVG and JSON inputs, deterministic
mutations and separate workers with a 30-second timeout each. Linux workers also
have a 512 MiB address-space limit. A case is one sample/handler invocation, not a
unique vulnerability. Successful completion means the exercised handlers either
accept the sample or return a controlled ValueError/OSError; it does not require
every mutated file to be invalid.

Local verification on macOS / Python 3.12.16 / Pillow 13.0.0 passed 309 unit and
regression tests, 94/94 routing cases and 686 corpus handler invocations in both
source and freshly installed wheel modes. Installed processing/resource checks,
18-skill bundle counts and SHA256SUMS verification also passed. A temporary
one-level relaxation of the JSON nesting limit was caught by its boundary
regression, then restored. Remote matrix results are reported by the PR/Actions
checks rather than inferred from this local run.

## Limits / Limitaciones

This is a targeted regression audit, not exhaustive fuzzing or independent
security certification. The corpus does not exercise every format, parser branch
or native-library failure. Memory limits apply only to the Linux test workers;
production commands are not sandboxed. SVG checks remain static and do not prove
topology, kerf or cut readiness. ICC structural checks do not certify color
accuracy or profile suitability. Disk-write failures can still leave an
incomplete new file. No customer files, external image calls, physical printer
proofs or manufacturing tests were used.

Este parche cierra las correcciones locales de validación, conserva las 18 skills
y mantiene la aprobación física en manos de una persona. Los casos de regresión
son sintéticos; no demuestran ausencia de todos los fallos ni sustituyen pruebas
de impresión, color, corte o montaje con materiales reales.
