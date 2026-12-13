# Advanced visual critique / Evaluación visual avanzada (v2.7)

The optional 16th CLI tool, `bytutti critique`, binds measurable raster evidence and structured human visual review to a contract and exact artifact bytes. It does not edit images, infer AI provenance, assess beauty automatically or authorize printing.

## Workflow / Flujo

Use an explicit contract (see [fictional example](../examples/critique/contract.json)). Choose a production profile and style, record the brief and exact text, and set only justified thresholds. Null disables optional numeric gates; it is not an assertion of PASS. A transparent PNG may use its alpha as the foreground mask; opaque artwork needs an explicit background for foreground measurements. Full-bleed artwork need not have an imposed safe margin. Digital pixel targets measure stored dimensions, not true native detail.

From the repository root with the package installed:

```sh
python examples/critique/make_fixture.py demo-critique
bytutti critique inspect examples/critique/contract.json demo-critique/first.png > first-packet.json
bytutti critique template first-packet.json > first-review.json
bytutti critique assess first-packet.json demo-critique/first.png first-review.json > first-report.json
bytutti critique inspect examples/critique/contract.json demo-critique/second.png > second-packet.json
bytutti critique template second-packet.json > second-review.json
bytutti critique assess second-packet.json demo-critique/second.png second-review.json > second-report.json
bytutti critique compare first-report.json second-report.json
```

Before each assessment, inspect the actual image at native scale, on light and dark backgrounds, and fill the template with concrete evidence. The unedited templates deliberately remain pending. A failed observation requires a scoped correction; optionally record its location as `[x0,y0,x1,y1]` in stored pixel axes (exclusive end). Never substitute generic praise for evidence. If the brief requires reference fidelity or revision, bind the actual files using `--reference` and/or `--before` to both inspect and assess. `allowed_box` checks protected pixels against the bound baseline using the explicitly selected threshold. Different image sizes cannot be compared by that pixel test. Reinspect if any bound file changes.

The example intentionally moves a shape into the center; the second version improves the prescribed margins and centroid, not a universal aesthetic score. The small 100-PPI example is synthetic, not a recommended print setting.

## What is measured

- Stored dimensions, effective PPI, aspect ratio, orientation, transparent pixels and approximate foreground coverage, margins and centroid.
- Optional exact-region pixel difference against a baseline.
- Bounded 512-pixel-side sampling: connected components, tiny isolated components, edge proportion, and contrast against white and dark backgrounds. These are **review cues only**, not measurements of stroke width, confirmed halos, typography accessibility or manufacturing tolerances. The existing alpha edge heuristics can flag possible fringe candidates but may include intentional antialiasing and watercolor.
- Optional local OCR: add `--ocr --ocr-language spa` if Tesseract and the language pack are installed. Even a matched candidate never automatically marks spelling or legibility PASS.
- Manual criteria: hierarchy, visual weight, typography, composition, rhythm, style, fidelity, defects and the selected production profile. An unavailable reference or baseline cannot support a fidelity/revision PASS.

## Coordination / Coordinación

Art direction defines the brief and justified numeric limits. Creative design and image generation supply candidate artwork. The relevant specialist reviews production limitations; quality control runs this tool and records actual findings, requesting only scoped corrections through the orchestrator. Retest changed artwork and compare reports made with the same contract and reference/baseline bytes. A manual observation can be used as evidence for a corresponding orchestration criterion only after verifying the image. The tool never modifies the orchestrator or approves its final review automatically.

`BLOCKED` means a digital gate or manual criterion failed. `REVIEW_REQUIRED` means evidence is pending. `REPORTED_REVIEW_COMPLETE` means supplied observations and applicable gates are complete, not that claims are independently authenticated or production is approved. Comparisons show individual improvements/regressions and numeric deltas; a FAIL becoming NOT_CHECKED is a loss of evidence. No average can hide a failed criterion.

SHA-256 fingerprints detect changed inputs or accidental report edits; they are not signatures and cannot establish reviewer identity or prevent deliberate rehashing. All files remain local. No external service is called by this tool. Optional multimodal critique remains a separate explicit-consent workflow described in [visual review](visual-review.md). Keep customer artwork, reports and memory outside the public repo.
