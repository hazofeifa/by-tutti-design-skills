# Coordinator integration — v2.14.1

The coordinator can explicitly run local restoration, vectorization, SVG optimization, parametric packaging and ICC color management. The toolkit retains 18 skills and now has 23 commands. The v2.14.1 release introduced the original processing integration.

Save this synthetic example as `job.json` alongside your source image:

```json
{
  "schema_version": 1,
  "deliverable": "vector",
  "operations": [
    {"engine": "restore", "input": "source.png", "output": "restored.png",
     "options": {"remove_background": true}},
    {"engine": "vectorize", "input": "restored.png", "output": "traced.svg",
     "options": {"width_mm": 100, "mode": "alpha"}},
    {"engine": "svg-optimize", "input": "traced.svg", "output": "final.svg"}
  ],
  "svg": {"file": "final.svg", "width_mm": 100, "height_mm": 100}
}
```

The sample expected height assumes a square source canvas. Set real expected dimensions for your artwork.

- `bytutti workflow job.json`: plan only, no image access or writes.
- `bytutti workflow job.json --run`: inspect existing artifacts without executing operations.
- `bytutti workflow job.json --run --process`: explicitly create outputs, then inspect them.

An `operations` list contains one to five steps, each engine at most once, in the requested order. Restore options match the engine's API (`remove_background`, `tolerance`, `halo_radius`, `halo_strength`, `crop`, `width_px`, `width_cm`, `protect_mask`, `first_frame`). Vector options: `width_mm` (required), `mode`, `threshold`, `first_frame`. Optimizer has no options. Numeric options are JSON numbers; boolean options require true/false. Protection masks are relative local files. Since v2.15, `packaging` may be the first step without an input file; see [tray parameters](parametric-packaging.md). It always keeps physical-prototype review open. Since v2.16, `color` supports explicit ICC transforms and native PNG/TIFF output; see [ICC options and profile binding](color-management.md). Physical color proof remains required.

All input, mask and output paths must stay within the brief directory. Outputs must be new, unique PNG/SVG files with existing parent directories. Later steps may consume earlier outputs. Missing/invalid inputs, existing outputs, unsupported options and unsafe paths block processing. Every step is computed in memory before the first output is written. A runtime validation failure therefore leaves no outputs. Publishing uses exclusive creation; an I/O failure or external race during writing can leave partial outputs. Inspect and choose new paths before retrying. No files are overwritten or automatically deleted.

The final operation output is inspected automatically if the corresponding raster/SVG section is absent. Explicit sections may point to a different deliverable; all operation files are still required and recorded. Resampling requests always require source-detail review, even when the output pixel count satisfies a print target. `processing` evidence reports engine results when executed; an existing-output check is not proof that an operation produced those bytes. Visual/physical approval remains manual, with `production_approved: false`.

`bytutti orchestrate check` stays read-only. Run processing explicitly beforehand; the journal now binds operation sources, outputs and masks as well as the existing raster/SVG assets. Changes to any bound file invalidate final technical evidence. It does not re-run transformations during review.

See [raster limitations](local-raster.md) and [vector limitations](local-vector.md).
