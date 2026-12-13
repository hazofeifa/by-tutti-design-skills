# Quality evaluation and regression / Evaluación de calidad y regresión

Version 2.1 adds a tenth CLI entry point, `tools.design_evaluation`, independent of the technical coordinator. It builds a rubric from 17 combinable profiles and 19 criteria, records explicit observations, compares a prior assessment of the same case, and validates scoped feedback. It is intentionally not a computer vision model or a self-learning agent.

La v2.1 incorpora un décimo comando local, independiente del coordinador técnico. Genera una rúbrica de 17 perfiles combinables y 19 criterios, recoge observaciones explícitas, compara evaluaciones anteriores del mismo caso y valida correcciones con alcance. No inspecciona imágenes, autentica evaluadores, entrena modelos ni aplica reglas automáticamente.

## Workflow / Flujo

1. Use the [coordinator](coordinator.md) for digital checks and retain its report locally. / Ejecutar controles digitales y conservar evidencia local.
2. Select the applicable profiles and review the case requirements. Profiles are cumulative; add additional criterion IDs when needed. / Seleccionar perfiles pertinentes y requisitos del caso.
3. Inspect actual output at target size and thumbnail against the brief, authorized reference and technical report. Record actual evidence, not a guess. / Inspeccionar el archivo real, a tamaño objetivo y miniatura, con referencias autorizadas.
4. Evaluate; correct defects and compare the new assessment with the previous one. / Evaluar, corregir y comparar con la versión anterior.
5. Obtain physical tests separately where relevant. Confirm recurring decisions explicitly and store them privately. / Probar físicamente por separado y confirmar aprendizajes de manera explícita.

```bash
python -m tools.design_evaluation profiles
python -m tools.design_evaluation plan examples/evaluation/pouch-dtf.json
python -m tools.design_evaluation evaluate examples/evaluation/pouch-dtf.json examples/evaluation/sample-current.json --baseline examples/evaluation/sample-baseline.json
python -m tools.design_evaluation feedback examples/evaluation/sample-feedback.json
```

The example evaluation intentionally returns exit 1: the simulated revision has an alpha failure and missing reference evidence. The sample observations are deliberately fabricated test inputs, not reviews of actual designs. / El ejemplo devuelve 1 intencionalmente: falla alfa y falta evidencia de fidelidad. Las observaciones de muestra son entradas simuladas, no evaluaciones reales.

## Case format / Formato de caso

JSON fields: `schema_version: 1`, non-sensitive `case_id`, `brief`, `profiles` (nonempty list), `requirements` (object mapping criterion ID to a nonempty, case-specific expectation). Additional requirements add a criterion to the plan; they do not remove any profile criterion. Choose profiles appropriate to the actual job. Where a criterion such as exact text is genuinely absent, record evidence that no text was requested or present; do not bypass the criterion. Physical approval is outside this rubric.

Profiles cover concept, eight production techniques (DTF textile/UV, sublimation, paper print, printable vinyl, vinyl cut, laser cut/engrave), reference, revision, pattern, mockup, catalog, packaging, quote and editable. For mixed methods, combine profiles. Static criteria are not universal manufacturing tolerances.

The twelve fictional cases are in [examples/evaluation](../examples/evaluation/). They cover all 17 profiles; the older [acceptance cases](../tests/acceptance-cases.md) remain useful as human behavioral tests. Cases are reusable briefs and expectations, not generated artwork or validated physical samples.

## Assessment / Evaluación

Run `plan` to obtain the case fingerprint (SHA-256 over case, profile version and criteria) and the required checks. Create a JSON assessment containing only:

- `schema_version`: integer 1.
- `case_fingerprint`: exact value from plan.
- `artifact_id`: local, non-sensitive version identifier.
- `observations`: object keyed by criterion ID; each observation contains `status` (PASS, FAIL, NOT_CHECKED) and nonempty `evidence`.

Example observation: `"text": {"status":"PASS","evidence":"Compared the exact name Ada against the approved brief at full size."}` (illustrative only). Record digital coordinator check IDs and evidence where relevant, e.g. native pixels, not merely a report-wide status. For subjective checks record what was seen, not only "looks good." Missing observations become NOT_CHECKED. A changed brief or rubric requires a new fingerprint and baseline. Do not treat a changed case as a regression comparison.

| Status | Exit | Meaning |
| --- | --- | --- |
| REVIEW_PASSED | 0 | All required observations supplied as PASS; not independently verified |
| BLOCKED | 1 | At least one supplied FAIL |
| REVIEW_REQUIRED | 3 | Missing or NOT_CHECKED observations |
| Invalid input | 2 | Schema mismatch, invalid or unreadable input |

PASS→FAIL = failure; PASS→NOT_CHECKED = lost evidence; FAIL→NOT_CHECKED = unresolved failure. NOT_CHECKED/FAIL→PASS = claimed improvement based on supplied evidence. The report has counts but **no averaged score** that could conceal an essential failure. It always sets `production_approved: false`.

## Feedback / Correcciones y preferencias

A separate private JSON record contains `schema_version: 1` and `decisions`: a list of records with `id`, `scope` (order, brand, global), `scope_id` (non-sensitive; literal global for global scope), `status` (proposed, confirmed, retired), `rule`, `evidence` (authorized source/confirmation), and `supersedes` (null or earlier ID in the same scope).

- A proposal never overrides a confirmed decision. A confirmed replacement or retirement can supersede a previous record in the same scope.
- Scope is never promoted automatically. A client's exception cannot turn into a global style rule. Conflicting active decisions still require human resolution.
- The tool validates structure and lists active confirmed records; confirmation itself is supplied by the reviewer and is not authenticated. The tool never writes memory, revises skill files, or applies decisions to future work automatically.
- Keep real assessments, artwork, private preferences and client records outside the public repository. Only fictional or explicitly authorized examples belong here.

## Tests / Pruebas

```bash
python -m unittest discover -s tests -v
```

Tests cover profile selection, case compatibility, evidence gaps, blockers, regressions, feedback scope and command behavior. They do not test actual artistic quality or physical manufacturing.

## v2.2 visual review / Revisión visual

[Visual review](visual-review.md) adds provisional AI suggestions and an all-NOT_CHECKED assessment template. Independently verify model observations and digital evidence before assigning PASS. / Las sugerencias de IA no se incorporan automáticamente como evidencia aprobada.
