# Three local demos

[Español](README.es.md) · [Quickstart](../../docs/quickstart.md) · [Project](../../README.md)

These are synthetic geometric fixtures, not customer artwork. Install the toolkit and activate the environment as described in the quickstart. Run everything from the repository root:

```bash
python scripts/run_public_demos.py demo-output
```

Expected: `{"status": "PASS", "demos": 3, ...}`. It creates a **new** directory; repeat with a new name. Source, outputs, preview and checks.json are generated locally. No API key, model, network image call or paid service. Installation itself may download dependencies.

`PASS` covers only the listed digital checks. Both the command output and `demo-output/checks.json` include the same `results` entries, one per output file: passed `checks`, `pending_human_checks`, and the complete original `tool_report`. `human_review` and `physical_evidence` remain `PENDING`; `production_approved` stays `false` at summary and file level. Keep this report with the generated files when handing them to another person.

| File | Digital checks passed | Still to check (human review and physical evidence pending) |
| --- | --- | --- |
| `restored.png` | Internal white preserved; real alpha | Inspect transparency on contrasting backgrounds, choose print dimensions, review source PPI and test a print |
| `contour.svg` | Two contours; physical scale | Inspect hole, topology and 60 × 45 mm canvas in cutter software; choose settings and test a cut |
| `tray.svg` | Sheet dimensions; eight fold lines | Confirm cut versus score mapping in the receiving software; make and assemble a prototype on the intended cardstock |

For the individual commands below, create a new `manual-demo` folder in the repository root and copy `examples/demos/assets/source.png` into it. Do not run the complete demo script in that folder. The script uses `demo-output`; the individual commands use `manual-demo`, so you can try both without collisions.

## 1. Background removal

```bash
bytutti restore manual-demo/source.png manual-demo/restored.png --remove-background --crop
```

![Before and after with preserved white interior](assets/restoration-preview.png)

Inspect [source.png](assets/source.png) and [restored.png](assets/restored.png): exterior white is transparent; the white disk inside the dark badge remains opaque. The cropped output is 185 × 145 px. The dark panel is a preview background, not painted into the transparent PNG. This simple fixture demonstrates border connectivity, not background removal from any photograph. No native PPI is claimed without physical dimensions.

## 2. Monochrome SVG

```bash
bytutti vectorize manual-demo/source.png manual-demo/contour.svg --width-mm 60 --mode dark --threshold 128
```

![Editable monochrome contours with inner hole](assets/contour.svg)

Open [contour.svg](assets/contour.svg): two closed contours preserve the hole; the full original canvas is 60 × 45 mm. It traces pixel edges, not smooth reconstructed curves. Dark mode deliberately excludes the white disk. Alpha mode on the fully opaque original would trace the whole canvas instead. Check features and scale in your cutter software before cutting.

## 3. Cardstock tray

```bash
bytutti packaging manual-demo/tray.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15
```

![Open tray dieline with red cut and blue folds](assets/tray.svg)

Open [tray.svg](assets/tray.svg): nominal base 100 × 60 mm, wall height 30 mm, four 15 mm glue tabs. Developed sheet is 170 × 130 mm with default margins. One red closed cut path and eight blue dashed fold lines are grouped separately. The JSON state is `PROTOTYPE_REQUIRED`, not a failure. Assign cut/score operations explicitly; never send every line as a cut. No lid, locking slots, material thickness or kerf compensation is included. Test assembly on the actual cardstock before a batch.

The standalone `bytutti packaging` command prints `PROTOTYPE_REQUIRED` in its JSON output. In the combined demo, open `demo-output/checks.json`, find the `results` entry for `tray.svg`, and read `tool_report.status`: it preserves that same requirement even while the overall demo status is `PASS`. The neighboring `pending_human_checks` lists the cut/score and physical-prototype handoff. The [saved example](assets/checks.json) has the same structure.

## Report a result

[Expected automated checks](assets/checks.json) validate only the listed digital properties. In an [issue](https://github.com/hazofeifa/by-tutti-design-skills/issues), share the demo, OS/Python version, command, expected result and actual result. Do not attach customer files without authorization. Physical print/cut quality and product fit are not certified by these demos.
