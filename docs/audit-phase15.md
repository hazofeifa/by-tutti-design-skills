# Phase 15 audit — findings and verification

Follow-up: [v2.16.2 audit closure](audit-closure.md) documents the subsequent
malformed-input corrections, regression commands and remaining limits.

Targeted audit of the current library, local raster/vector/ICC boundaries, workflow/orchestration, package resources and regression suite. This is a repository review with reproducible tests, not an independent certification or an exhaustive fault search. No customer artwork, private memory or external image services were used.

## Reproduced defects

| ID | Priority | Before | Correction and regression |
|---|---|---|---|
| A15-01 | P1 | An ICC-tagged CMYK TIFF could be loaded as RGBA through the generic helper and then saved with a CMYK profile on RGB channel data. Reproduced locally using the system Generic CMYK profile. | Added native-mode loading for explicit ICC conversion and guarded both file and in-memory RGBA paths. Tagged non-RGB data requires an actual conversion first. Public tests reject tagged CMYK input and prevent LAB → restoration bypass. |
| A15-02 | P1 | Foreign-namespace `x:path` in an SVG was counted as SVG cut geometry and could return `NO_STATIC_FLAGS`. | Foreign elements receive a review finding and are excluded from SVG geometry counts. Synthetic foreign-path regression. |
| A15-03 | P2 | `protect_mask: ""` passed schema validation and was silently ignored. | Declared string options must be nonempty. Empty-mask regression. |
| A15-04 | P1 | Dependency metadata still allowed Pillow 11.3.0, for which the audit database reported known security advisories. | Raised the runtime floor to Pillow 13 and Python 3.11; updated installer/docs and retained nine CI combinations using Python 3.11/3.12/3.13. |

The three code defects were reproduced before correction. The dependency-floor finding was verified with a pinned-version database scan and [upstream security release notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html); Pillow 13 requires Python 3.11+. Python 3.10 users must upgrade their interpreter rather than keep the vulnerable dependency floor. The CMYK reproduction used a local system profile without copying it into the repository. The portable CMYK rejection fixture deliberately uses incompatible tagging to exercise rejection; functional RGB → CMYK TIFF with the real system profile was verified separately on macOS.

## Checks and coverage

- Re-run the full existing unit/regression suite and routing corpus, complete 18-skill structural validation and installed-package processing smoke tests.
- ICC tests cover numeric preservation on assignment, real RGB → LAB channel transformation and roundtrip, alpha, all four intents, black-point compensation, DPI, profile conflicts, malformed/oversized inputs, paths, orientation, animation, exclusive output and native-mode artifact checks.
- New ICC file paths enter orchestration artifact manifests; modifying a bound profile invalidates the prior file manifest.
- LittleCMS conversion is validated against synthetic colors; no third-party ICC binary or customer photo is committed.
- `pip-audit` scanned the runtime environment containing Pillow 13.0.0: no known Pillow vulnerabilities reported. The local By Tutti package was skipped because it is not indexed on PyPI. This scan does not cover uninstalled optional SDKs, native system libraries independently, or unknown vulnerabilities.

## Remaining limitations

- No real printer/substrate proof, calibration measurements or physical manufacturing test. ICC parsing and software tests do not certify a suitable production profile.
- No bundled redistributable CMYK production profile; the nine-platform automated suite uses generated sRGB/LAB fixtures. Functional CMYK conversion was checked locally with the system profile, not against every vendor profile.
- Existing graphics limitations remain: monochrome pixel-edge vectorization, conservative SVG simplification, no complete topology/kerf validation, one open-cardstock-tray template and manual QA.
- Private-memory encryption/synchronization, full font-file inspection, automated product-surface mockups and detailed tax/multi-material costing remain outside this phase.
