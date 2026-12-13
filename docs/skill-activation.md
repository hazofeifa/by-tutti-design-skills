# Automatic skill activation / Activación inteligente (v2.8)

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
