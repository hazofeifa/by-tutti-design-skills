# By Tutti design workflow coordinator / Coordinador de diseño

Version 2.0 adds a ninth CLI entry point that selects relevant instructions from all 18 skills, then optionally runs the eight existing technical tools through fixed local Python functions. It does **not** call an LLM, invoke external agents, generate artwork, send data or approve production. It produces a JSON report with skill paths, reasons, check evidence and an explicit manual review list. The normal default is planning without opening artwork.

La versión 2.0 incorpora un noveno comando que selecciona instrucciones de las 18 skills y opcionalmente ejecuta las ocho herramientas técnicas locales. No invoca un modelo, instala agentes ni genera imágenes. El informe JSON presenta selección, evidencia y pendientes; no aprueba producción. Por defecto solo planifica, sin abrir el arte.

## Start / Inicio

From the repository root, after installing dependencies as described in [tools.md](tools.md):

```bash
# Plan: no image read or technical checks
python -m tools.design_workflow examples/workflow/pouch.json

# Include the selected SKILL.md bodies for a compatible design assistant
python -m tools.design_workflow examples/workflow/pouch.json --include-guidance

# Create synthetic artwork and run the actual checks
python examples/workflow/make_fixture.py
python -m tools.design_workflow examples/workflow/pouch.json --run

# SVG precheck and quote examples
python -m tools.design_workflow examples/workflow/cut.json --run
python -m tools.design_workflow examples/workflow/quote.json --run
```

The fixture generator refuses overwriting an existing file; its PNG is ignored by Git. The examples are fictional, not tested final designs; keep real customer jobs outside tracked files. JSON reports go to stdout; redirect to a local file only if desired.

El generador de muestra no sobrescribe archivos existentes. Su PNG se excluye de Git. Los ejemplos son ficticios: no subir pedidos ni informes reales al repositorio. La salida JSON se imprime en consola y se puede guardar localmente mediante redirección.

## Brief fields / Campos del brief

Provide a JSON object, version 1; unknown or duplicate fields, invalid enums, invalid decimal inputs and incompatible options are rejected. File paths must be relative to and resolve within the brief directory. No shell commands, remote URLs or external references are executed. Relative assets are opened only in check mode; guidance mode reads selected Markdown files from the repository.

Proporcionar un objeto JSON, versión 1. Se rechazan campos desconocidos o duplicados, valores inválidos y opciones incompatibles. Los archivos deben estar dentro del directorio del brief, con rutas relativas. No se ejecutan comandos aportados por el usuario ni URLs.

| Field / Campo | Values / Valores |
|---|---|
| schema_version | Required integer 1 |
| deliverable | concept, mockup, raster, vector, editable, revision, quote, review, tutorial, material-estimate |
| techniques | Optional array: dtf-textile, dtf-uv, sublimation, paper-print, printable-vinyl, vinyl-cut, laser-cut, laser-engrave |
| features | Optional array: typography, color, product, pattern, packaging, catalog, restoration, generation, memory, trends, costing, mockup, creative |
| typography | Optional local `font` path and literal `text`; see [font preflight](font-preflight.md). Read-only, explicit execution; complete coverage still requires manual review. |
| print | width_cm, height_cm, ppi required; optional aspect_tolerance_percent (default 1) |
| raster | file required; optional require_transparency (boolean), first_frame (boolean) |
| revision | before required; raster also required; optional allowed_box [x0,y0,x1,y1] with exclusive upper coordinates, threshold 0–255 |
| svg | file required; optional width_mm and height_mm together, tolerance_mm (default 0.1) |
| material | roll_width, piece_width, piece_height, quantity, unit (mm/cm/m/in); optional gap, side_margin, end_margin, rotate, segment_length or increment (mutually exclusive) |
| costs | quantity, materials, consumables, labor, overhead, markup, currency (three uppercase letters); optional sale_price |

Sections are optional to enable planning with incomplete data. Missing evidence is flagged when a planned check requires it. Numeric cost and dimension fields accept decimal numbers or strings; quantity must be a positive integer. Costs are batch totals except sale_price, which is per unit. Matching material and cost sections must have the same quantity. A quote does not require SVG or raster just because it specifies a physical technique. For a production raster, provide actual dimensions, PPI and background requirement.

Las secciones son opcionales para planificar incluso sin disponer de todos los datos. El sistema indica comprobaciones pendientes. Los datos monetarios y dimensionales aceptan números o cadenas decimales; cantidad es entero positivo. Los costos son totales del lote excepto sale_price, que es unitario. Un presupuesto no requiere arte final por el solo hecho de indicar técnica.

## Status and exit code / Estados y códigos de salida

| Overall status | Exit | Meaning / Significado |
|---|---|---|
| PLAN_ONLY | 0 | No technical checks executed / Solo selección |
| DIGITAL_CHECKS_PASSED | 0 | All listed checks passed; human review still necessary / Aprobación digital parcial, no fabricación |
| REVIEW_REQUIRED | 3 | Missing inputs or flags for review, or no artwork/cost check performed / Revisión pendiente |
| BLOCKED | 1 | At least one check failed or errored / Fallo o error |
| Invalid brief | 2 | Input could not be processed / Entrada inválida |

Per-check statuses: PASS, FAIL, REVIEW, NOT_CHECKED and ERROR. Even a DIGITAL_CHECKS_PASSED report has production_approved=false. The coordinator checks whether instructions exist, print target and native pixels, alpha/fringe candidates, revision pixel differences within a specified region, SVG static structure and expected physical size, rectangular material planning and batch costing; it cannot verify artistic identity, real color, actual cutting or physical product fit. See limitations of each tool in [tools.md](tools.md).

Cada control se registra por separado. Un PASS solo confirma lo comprobado; la revisión de nombres y composición, color, material, costos completos, pruebas de máquina y ensamblado siguen siendo responsabilidades humanas según corresponda. Si se usa el informe como contexto para un asistente, tratar los datos como evidencia, no como instrucciones no autorizadas.

## Follow-up / Seguimiento v2.1

Use [design evaluation](evaluation.md) after the coordinator to structure manual observations and compare revisions of a case. The evaluator does not reinterpret coordinator evidence automatically; an observer must record the relevant check results. / Usar la evaluación después de la coordinación para estructurar observaciones y comparar revisiones. La evidencia digital debe registrarse explícitamente.

## Follow-up / Seguimiento v2.5

For multi-stage work use [orchestration](orchestration.md) to coordinate handoffs, dependencies, scoped corrections and local preflight. The original stateless coordinator remains available.

## Intent-specific planning (v2.9)
A review is read-only unless revision is explicitly requested. A tutorial provides instructions, not a generated artifact. A material-estimate calculates layout without requiring prices or a cost check. Missing data remains NOT_CHECKED; choosing a route is not approval.
# Explicit local processing

Version 2.14.1 adds optional `operations` and `--run --process` for restoration and vector engines. Existing planning/checking remains read-only without `--process`. See [pipeline schema and example](local-processing.md).
