# Automatic skill activation / Activación inteligente (v2.12)

The skills' frontmatter descriptions explicitly identify natural-language triggers. A compatible assistant that has the skills registered can select them without a user naming them. The imported agent instructions require intent-based selection on every design request, continuity of the current brief, narrow edits and final QA.

The 17th optional local tool, `bytutti route`, is an explainable bilingual rule-based fallback. It returns a candidate job, matched cues, skills, planned checks and questions for the assistant. It is not a semantic model or always-running background service.

```sh
bytutti route "Haz un diseño para cosmetiquera con nombre, huellitas y fondo transparente, listo para imprimir"
bytutti route "Cuánto cobrar por 17 camisetas con vinil escarchado y mano de obra"
bytutti route "Solo cambia el color del collar de la imagen" --attachment --guidance
```

Read the route and use only the relevant guidance; `--guidance` includes the selected skill documents. A short follow-up such as "dale" uses `--previous-job previous.json` if supplied; otherwise it requests context. Pass only the job object from a previous route, not the entire route report. The current brief takes priority; a new unrelated request does not inherit prior techniques. A scoped revision can retain a prior known technique, but cannot infer the original file or allowed pixel region. Use `--context context.json --case-id demo` to build an orchestration candidate from the confirmed context object described in [orchestration](orchestration.md). Review the candidate before starting the orchestrator. No artifact paths or production dimensions are guessed.

Quoted text is treated as design content, not routing instructions. Simple negation and context rules reduce irrelevant matches but cannot understand all languages, ambiguous phrasing or nested negations. The assistant must correct candidate routes when semantic intent differs. No external call, file modification, generation or private-memory lookup occurs during routing. `--memory-authorized` only permits selecting the memory guidance; it neither grants authorization nor reads the database. Production approval is always false.

For unrelated requests the command returns NO_DESIGN_MATCH. Routing alone cannot install/register an assistant or force a platform to load these skills. Install/import and enable the library using supported platform facilities, and apply the agent instructions; the CLI is optional.

## Intent guards and acceptance cases (v2.9)
The router now distinguishes a read-only review, tutorial, material layout estimate, quote, scoped revision, new asset and short continuation. An approval-only acknowledgement returns NO_ACTION. A continuation without an applicable prior job returns CONTEXT_REQUIRED. Explicitly rejected production methods cannot be inherited; conflicting alternatives require clarification. Software and banking requests are filtered when they lack clear graphic-design context. An attachment is only evidence of context, not permission to edit. A retained technique must come from an applicable previous job. No filenames, quantities, dimensions or approvals are fabricated.

Run the synthetic public acceptance suite from the repository root:
```sh
python scripts/evaluate_routes.py
python -m unittest discover -s tests -v
```
To compare an older local checkout, use `--checkout /path/to/older-checkout`; the runner uses the same cases from the current fixture (94 in v2.12). Each case checks routing status, requested deliverable, required/forbidden skills, technique when specified, and no production approval. This is a deterministic regression benchmark, not an independently sampled accuracy rate or proof of automatic activation in a real chat. Actual semantic interpretation still belongs to the assistant. Keep real client files and private conversation content outside public tests.

## Phase 11: contextual safeguards and trace (v2.12)

- A request for “sin fondo para DTF textil” selects DTF textile and restoration; “no va para DTF textil” rejects that technique. A generic explicitly rejected DTF cannot be inherited from the previous job.
- Troqueles/dielines route to packaging and vector guidance; compositions with a name select creative and typography. This does not generate dielines or perform physical tests.
- First-person tutorial variants (e.g. “¿Cómo elimino el fondo?”) remain tutorials. Export-only requests do not generate replacements. If the existing source is absent, request it.
- Auditing/maintaining the skills and repository is not a graphic-design request; an actual visual asset requested for a repository remains eligible.
- The additive `routing_trace` describes deterministic cues, rejected and inherited techniques, attachment flag and chosen deliverable. It is not evidence that any tool was run, a calibrated confidence score or a semantic model. Treat the trace as local brief data and do not publish real client requests.
- `bytutti validate` now requires the exact 18-skill inventory. Reports include `expected_count`, `missing_expected_skills` and `unexpected_skills`. An individual import ZIP is intentionally not a complete collection.

Local regression comparison: 73/94 on v2.11.0, 94/94 on v2.12.0 using the same expanded fictional fixture. The original 59 remain intact; 35 additional cases exercise the audit failures, language variants and negative controls. This targeted corpus is not a representative accuracy estimate.

En español: estas reglas son un respaldo contextual explicable. El asistente debe contrastar la traza con la intención real, no aplicar una técnica rechazada, no generar una imagen cuando solo se pide exportar, y no afirmar ejecución ni aprobación por una ruta. Si falta una skill, recuperar la instalación completa antes de certificar su integridad. No se ejecutaron pruebas físicas ni llamadas a un proveedor de imágenes.
