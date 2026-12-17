# Phase 13 — local vector tools (v2.14.0)

Acceptance contract: preserve original files; generate closed editable monochrome contours with holes and proportional millimetre dimensions; simplify only exactly collinear polygon/polyline vertices; retain curves, transforms and styles; reject active or externally referenced SVG; keep 18 skills. Every output is a new SVG. All processing is local with synthetic regression fixtures.

## Raster to SVG

`bytutti vectorize silhouette.png silhouette.svg --width-mm 100 --mode dark --threshold 128`

`--mode dark` composites transparency on white and selects luminance below the threshold (0–255). `--mode alpha` selects alpha greater than the threshold. Default: dark, 128. Alpha mode on an opaque photograph selects the entire rectangle. Inspect the thresholded silhouette first. Animation requires `--first-frame`.

Contours follow pixel cell edges, remove exactly collinear vertices and use closed straight segments with even-odd fill to preserve holes. Diagonally touching cells remain separate contours; touching corners still require inspection for manufacturing. Coordinates stay in source pixels in viewBox; width and proportional height are explicit millimetres. No embedded raster, online tracing, invented curves, smoothing or inferred detail. Maximum input: one million pixels; maximum boundary: 200,000 edges. Complex/noisy sources are rejected before output; reduce noise/resolution explicitly.

## SVG optimization

`bytutti svg-optimize source.svg optimized.svg`

Uses exact decimal arithmetic to remove repeated consecutive or collinear forward vertices of polygon/polyline elements. Closed polygons retain at least three vertices, open polylines retain endpoints. Coordinates at bends remain exact. Curves/path data, IDs, order, transforms, stroke/fill, and dimensions remain unchanged. Duplicate shapes are retained: removing them could change opacity or manufacturing intent. XML serialization may change prefixes, whitespace and comments; this is not byte preservation. Optimization does not flatten transformations or convert fonts.

The original polygon start vertex is retained to preserve dash origin. Point coordinates require comma/whitespace separators; each numeric token is limited to 64 characters and scientific exponents to ±12. Exact rational arithmetic avoids rounding bends. SVG marker references are rejected along with other URL references because vertices can carry markers ([SVG painting specification](https://www.w3.org/TR/SVG2/painting.html)).

DTD/entities, processing instructions, non-SVG namespaces, event handlers, script, foreignObject, image, use, style, animation and any href/url references are rejected conservatively. Inline style is also rejected. This restricted local optimizer is not a general-purpose SVG sanitizer or renderer. Input is bounded to 5 MB, 20,000 elements and 200,000 points. Unsupported input leaves no output.

Nesting is limited to 64 levels. Raster EXIF orientation is not applied and ICC color is not transformed; inspect the source orientation and the chosen silhouette before production.

## Production review

JSON reports sizes, contour/vertex counts, changes and `production_approved: false`. Follow with `bytutti svg output.svg` and inspection in the intended cutter software. Filled silhouettes are geometry, not machine operation settings: assign cut/engrave layers or stroke conventions in that software. Check holes, islands, tiny features, scale, overlapping/duplicate cuts, joins, material thickness and measured kerf. No kerf compensation, nesting, centerline tracing, multicolor segmentation, DXF conversion, toolpath ordering or machine settings are inferred. Test a physical sample before a batch.
