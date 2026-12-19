# Phase 14 — parametric packaging (v2.15.0)

Acceptance contract: a local generator produces a single-piece open rectangular cardstock tray with four glue tabs, one closed cut perimeter, eight distinct fold lines, explicit mm units and separate cut/fold groups. Parameters are nominal crease-to-crease dimensions, not certified usable inside dimensions. Original files are preserved. Retain 18 skills; no image services, machine settings or physical approval.

`bytutti packaging tray.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15`

Required: base width, base depth, wall height and glue-tab reach, all in mm. Optional `--clearance-mm` (default 1) reserves total space between opposed tabs after folding; `--margin-mm` (default 5) adds blank sheet border. Dimensions and tab reach: 1–1000 mm; margin: 1–100 mm; clearance: 0.1–10 mm. Tab reach must not exceed wall height and twice the reach plus clearance must fit within the base depth. Tab corners are beveled by min(tab/3, height/4).

Sheet dimensions: width + 2 × height + 2 × margin, depth + 2 × height + 2 × margin. The SVG viewBox uses the same mm coordinate scale. `cut` is one red closed path with no fill; `fold` contains eight blue dashed lines, four base/wall folds and four glue-tab folds. Group IDs and `data-operation` identify intended operations, not automatically configured machine layers. Inspect and map cut/score operations in the actual software. Do not send all paths as cuts.

## Coordinator

The `packaging` engine is an optional first step in `operations` without an input file:

```json
{
  "schema_version": 1,
  "deliverable": "vector",
  "features": ["packaging"],
  "operations": [{
    "engine": "packaging",
    "output": "tray.svg",
    "options": {"width_mm": 100, "depth_mm": 60, "height_mm": 30, "tab_mm": 15}
  }],
  "svg": {"file": "tray.svg", "width_mm": 170, "height_mm": 130}
}
```

Create with `bytutti workflow job.json --run --process`; plan without flags and recheck with `--run`. `packaging` can precede `svg-optimize`; it cannot appear after another engine. Each engine is allowed once, with at most four operations. The orchestrator binds its output without inventing an input path. All existing local processing protections remain in force. See [pipeline behavior](local-processing.md).

## Review and limits

JSON reports nominal base dimensions, developed sheet dimensions, tab reach, bevel, tab separation, fold count and `production_approved: false`. Review corner tabs, glue area, fold direction, dimensions and material using a paper prototype before cutting a batch. Fold the four walls up; glue the front/back corner tabs against the adjacent side walls. Test this assembly with the chosen material.

No lid, locking slots, finger joints, automatic artwork placement, bleed, thickness/bend allowance, grain correction, kerf compensation or structural strength calculation. Thick card, wood and acrylic require a different joint model; this tray is not intended for them. Usable internal fit depends on material, scoring and assembly and remains unverified. A valid SVG is not proof of manufacturability. No laser power/speed recommendations are generated.

Regression checks cover dimensions, topology, noncrossing cut segments, fold positions, tab spacing, parameter rejection, exclusive file creation, installed CLI and coordinator/orchestration integration. Test artwork is synthetic.
