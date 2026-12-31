# Development plan / Plan de desarrollo

The phase 15 audit and its v2.16.2 closure are the baseline for this plan. There
was no numbered phase 16 specification in the repository; this document records
the next development selected from the explicitly documented remaining gaps.

| State | Scope | Evidence |
|---|---|---|
| Completed, phases 12–15 | Local raster restoration, monochrome vectorization/optimization, coordinator integration, parametric tray, ICC inspection/conversion | v2.13.0–v2.16.1 releases and regression tests |
| Completed, audit closure | Bounded malformed-input handling, installed-package corpus and preserved 18-skill library | v2.16.2 and [audit closure](audit-closure.md) |
| Phase 16, v2.17.0 | Local TTF/OTF metadata and exact-text Unicode cmap coverage, CLI, coordinator/orchestration evidence and installed regression coverage | [Font preflight](font-preflight.md) |
| v2.17.1 corrective follow-up | Declared-operation journal rechecks, mode-aware planned rows and preserved pending reviews | [Verified journal fix](orchestration-check-fix.md) |
| v2.17.2 demo handoff | Per-file digital checks, original tool reports and explicit pending human/physical reviews in console and saved summaries; John6666's prototype-visibility suggestion | [Bilingual demos](../examples/demos/README.md) and public-demo regression tests |
| Pending, unassigned | Product-surface mockups and placement evidence | No automated surface/perspective engine yet |
| Pending, unassigned | Detailed multi-material costing and explicit tax/fee scenarios | Existing calculator uses batch totals; no jurisdiction-specific tax validation |
| Pending, unassigned | Private-memory encryption and synchronization using established libraries/services | Existing memory remains local; no encryption/sync implementation or automatic sharing |
| Pending, beyond phase 16 | Shaped text/rendering, font-outline conversion and full font validation | The new font report only checks base cmap mappings and selected metadata |

## Phase 16 acceptance

- Retain exactly 18 skills; add the local `bytutti font` command (24 commands in
  the unified dispatcher) and an opt-in `typography` brief section.
- Read only the explicitly supplied local font and literal text. Never install,
  substitute, normalize, modify, download or redistribute a real font.
- Detect missing base cmap mappings, preserve diacritics and supplementary Unicode
  codepoints and record a font hash. No license or appearance approval inferred
  from metadata or coverage.
- Preserve plan-only behavior; bind the font file and text in orchestration and
  keep review required even when coverage is complete.
- Use original synthetic fixtures, regression tests, installed-wheel checks,
  resource validation and bundle/checksum verification. All nine CI combinations
  must pass before merge; merged-main CI must pass before release tagging. The
  release workflow tests/builds again before publishing assets.

La prioridad de los pendientes posteriores no está fijada. Primero se cierra esta
fase con evidencia de pruebas y CI; el siguiente alcance se define por utilidad
real para el flujo de personalización. Las pruebas físicas de color, corte,
montaje y legibilidad continúan siendo manuales.
