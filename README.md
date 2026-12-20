# By Tutti Design Skills

Open-source, modular AI workflow instructions for professional graphic design, personalized products, and print production.

[Español](README.es.md) · [Contributing](CONTRIBUTING.md) · [MIT License](LICENSE)

## What is included?

18 reusable skills in Markdown, with trigger descriptions, workflows, constraints and delivery requirements. The skill instructions are written in Spanish; this English guide provides an overview.

| Skill | Purpose |
| --- | --- |
| [`bytutti-art-direction`](skills/bytutti-art-direction/SKILL.md) | Art direction and workflow coordination |
| [`bytutti-creative-design`](skills/bytutti-creative-design/SKILL.md) | Composition, color, typography and illustration |
| [`bytutti-image-generation`](skills/bytutti-image-generation/SKILL.md) | Image generation and targeted revisions |
| [`bytutti-image-restoration`](skills/bytutti-image-restoration/SKILL.md) | Restoration, background removal and edge review |
| [`bytutti-print-ready`](skills/bytutti-print-ready/SKILL.md) | Print preparation: DTF, UV DTF, sublimation and paper |
| [`bytutti-vector-laser`](skills/bytutti-vector-laser/SKILL.md) | Editable vectors for laser cutting and engraving |
| [`bytutti-vinyl`](skills/bytutti-vinyl/SKILL.md) | Vinyl cutting and material utilization |
| [`bytutti-mockups`](skills/bytutti-mockups/SKILL.md) | Product mockups and commercial presentation |
| [`bytutti-brand-catalog`](skills/bytutti-brand-catalog/SKILL.md) | Brand consistency and catalog accuracy |
| [`bytutti-quality-control`](skills/bytutti-quality-control/SKILL.md) | Visual and technical quality assurance |
| [`bytutti-design-memory`](skills/bytutti-design-memory/SKILL.md) | Reusable decisions and privacy-aware feedback |
| [`bytutti-design-trends`](skills/bytutti-design-trends/SKILL.md) | Evidence-based research into design trends |
| [`bytutti-typography`](skills/bytutti-typography/SKILL.md) | Typography, lettering and editable text |
| [`bytutti-color-management`](skills/bytutti-color-management/SKILL.md) | Color profiles, palettes and print color verification |
| [`bytutti-product-design`](skills/bytutti-product-design/SKILL.md) | Physical product adaptation and printable areas |
| [`bytutti-pattern-design`](skills/bytutti-pattern-design/SKILL.md) | Decorative compositions and seamless repeat tiles |
| [`bytutti-packaging`](skills/bytutti-packaging/SKILL.md) | Packaging, dielines and assembly checks |
| [`bytutti-production-costs`](skills/bytutti-production-costs/SKILL.md) | Batch costs, labor, markup and sales margins |

## Version 1.1: production-oriented workflows

Each skill now specifies inputs, actionable steps and acceptance criteria. Selected skills contain on-demand references for calculations, QA records and revision decisions. See [behavioral acceptance cases](tests/acceptance-cases.md); these are test scenarios, not evidence of completed production tests.

## Version 1.2: executable technical toolkit

Eight Python command-line tools provide raster inspection, alpha/edge candidate analysis, pixel comparisons, print sizing, static SVG preflight, rectangular material planning, batch costing and skill structure validation. See [Technical toolkit](docs/tools.md) for installation, examples, limits and tests. A command result is not proof of physical production readiness.

## Version 1.3: six new specializations

Typography, color management, physical product adaptation, pattern design, packaging and production costing extend the original 12 skills. Each includes an on-demand reference guide; art direction routes to them when pertinent. See [combined workflows](docs/workflows.md) for realistic fictional examples.

## Version 2.0: integrated design workflow

A local coordinator plans the relevant selection of all 18 skills and optionally executes the eight existing tools, producing evidence, per-check states and manual review requirements. Start with [the coordinator guide](docs/coordinator.md) and three fictional runnable briefs. This is a deterministic CLI, not an automatically installed conversational AI agent.

## Version 2.1: quality evaluation and regression

An evidence-based evaluator with 17 combinable profiles, 19 criteria, 12 fictional reference cases, regression comparisons and scoped feedback validation. See [evaluation guide](docs/evaluation.md). The CLI does not inspect artwork or authenticate observations; physical approval is always separate.

## Version 2.2: visual intelligence

Local composition measurements, optional OCR, multimodal review packets, three aesthetic profiles and an opt-in OpenAI vision adapter. See [visual review](docs/visual-review.md). Model suggestions are unverified, not image generation or approval.

## Version 2.3: creative engine

Structured creative briefs, three distinct composition prompts, optional image generation, protected raster edits, uniform fitting and integrated technical audit. See [creative engine](docs/creative-engine.md). No autonomous artistic or production approval.

## Version 2.4: portable distribution

Install the Python toolkit with pip or the cross-platform installer; import the packaged skills separately. One `bytutti` command dispatches all 13 tools, exports 18 individual skills and produces deterministic bundles. See [installation and release guide](docs/install.md).

## Version 2.5: intelligent skill orchestration

The 14th tool, `bytutti orchestrate`, builds a dynamic dependency graph, provides shared context and typed handoffs, rejects stale receipts, routes scoped corrections, records technical evidence and requires a manual final review. See [orchestration](docs/orchestration.md). No autonomous AI agents or automatic production approval.

## Version 2.6: evolutive design memory

The 15th tool, `bytutti memory`, stores explicitly approved local decisions in private SQLite, recalls scoped rules, detects conflicts, and integrates with orchestration without modifying the brief. See [memory guide](docs/memory.md). No automatic chat sync, training, or public data sharing.

## Version 2.7: advanced visual critique

The 16th tool, `bytutti critique`, binds explicit digital gates and a manual design rubric to exact artwork hashes, detects protected-region changes and compares measurable deltas and criterion regressions. See [advanced critique](docs/advanced-critique.md). No automated aesthetic score or production approval.

## Version 2.8: automatic skill activation

The 17th tool, `bytutti route`, proposes context-aware specialist routes from Spanish or English requests. All 18 skill descriptions now include natural-language activation triggers. See [automatic activation](docs/skill-activation.md). Installation and compatible assistant support are still required.

## Version 2.9: intent-aware acceptance validation

The router distinguishes read-only review, tutorial, material-only estimate, quote, scoped edit, new work and continuation. A public synthetic 59-case benchmark guards routing, exclusions and unknown techniques; it does not measure model accuracy. See [activation and acceptance](docs/skill-activation.md).

## Version 2.10: evidence-led continuous learning

The optional private memory extension groups reported corrections and approvals by distinct case, detects conflicting evidence, and stages only scoped proposals. Explicit approval remains mandatory; no automatic model training or access to previous chats. See [learning workflow](docs/memory.md).

## Getting started

1. Clone or download this repository.
2. Select the relevant folder from `skills/`, and import it into a compatible assistant using that platform's documented skill installation method. Alternatively, provide its SKILL.md as workflow guidance.
3. Start with art direction; select the production-specific skills and use quality control before delivery.
4. Specify the intended product, dimensions, technique, references, and output format. Keep private customer materials outside the repository.

The skills provide workflow instructions; the optional technical toolkit supports specific digital checks. Neither is an image engine or automatically installed agent. Compatibility and capabilities depend on your assistant. Human review and material-specific tests remain necessary.

See [a fictional print example](examples/print-workflow.md).

## Community

We welcome pull requests, bug reports, translations and practical improvements. Use synthetic or authorized examples. Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes.

## License and attribution

The instructions and repository code are distributed under the [MIT License](LICENSE). No license is granted for By Tutti trademarks, logos, customer designs or third-party assets. This project does not distribute those assets.

Originally developed from By Tutti's practical graphic-design and personalized-product workflows.


## Version 2.11: reusable visual identity
The 18th tool, `bytutti identity`, proposes six compatible style profiles, validates private local profiles, reports palette contrast cues and audits declared collection consistency. Creative planning retains the exact brief and protected edits. See [identity guide](docs/identity.md). Generic profiles are not approved brand assets or production guarantees.

## Version 2.12: contextual routing and integrity

Phase 11 strengthens bilingual intent routing: separate missing backgrounds from rejected production methods, handle troqueles and compositions, distinguish tutorials and exports, and skip repository maintenance. Routing traces explain detected, rejected and inherited techniques. The validator now requires all 18 expected skills. The expanded synthetic benchmark has 94 cases; see [activation and acceptance](docs/skill-activation.md). It is not a semantic model or autonomous agent.

## Phase 12 — v2.13.0

Local, non-destructive raster processing: `bytutti restore input.png output.png --remove-background --crop`. See [options, protection masks, effective PPI and limitations](docs/local-raster.md). The library retains 18 skills; the toolkit now has 19 commands.

## Phase 13 — v2.14.0

Local monochrome vectorization: `bytutti vectorize input.png output.svg --width-mm 100`. Conservative polygon simplification: `bytutti svg-optimize input.svg optimized.svg`. Preserves sources, closed silhouette holes and physical proportions. Retains 18 skills, now 21 commands. See [scope, regression contract and manufacturing limitations](docs/local-vector.md).
## Coordinator integration — v2.14.1

Run restoration → vectorization → SVG optimization explicitly with `bytutti workflow job.json --run --process`, then inspect the generated artifacts. Planning and ordinary checks remain read-only. See [local processing](docs/local-processing.md). Retains 18 skills and 21 commands.
## Phase 14 — v2.15.0

Generate a nominal open cardstock tray with `bytutti packaging tray.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15`. Separate cut/fold groups and four glue tabs; also integrated with explicit coordinator processing. Retains 18 skills, now 22 commands. See [parameters, examples and physical prototype limits](docs/parametric-packaging.md).
## Phase 15 — v2.16.0

Local ICC inspection, explicit assignment and LittleCMS conversion via `bytutti color`, with native RGB/RGBA/CMYK/LAB handling and coordinator integration. Retains 18 skills; 23 commands. See [color management and physical-proof limits](docs/color-management.md) and the separate [audit findings](docs/audit-phase15.md).

Compatibility: v2.16.0 requires Python 3.11+ and Pillow 13+; upgrade Python 3.10 environments before installing.
