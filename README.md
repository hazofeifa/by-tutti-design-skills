# By Tutti Design Skills

**Practical AI workflow skills and local tools for personalized products and print preparation.**

[Español](README.es.md) · [Start in five minutes](docs/quickstart.md) · [Three demos](examples/demos/README.md) · [MIT license](LICENSE) · [Development plan](docs/roadmap.md)

Prepare an illustration for DTF, trace a monochrome SVG for vinyl, or generate a cardstock tray dieline. Keep the original, inspect the result and record what still needs a real production test.

![Synthetic restoration: source, alpha on a dark preview background, and preserved interior white](examples/demos/assets/restoration-preview.png)

## Choose how to use it

| You want to… | Start here |
| --- | --- |
| Give an assistant a design workflow | Use the 18 Markdown skills as guidance; import folders only if your platform supports them |
| Process files locally | Install the Python toolkit: 24 commands, including restoration, SVG, packaging, ICC and font preflight |
| See a result first | Run the three synthetic demos below; no image service or API key required |

These are separate components: installing Python tools does not activate skills in your assistant. Skill instructions are in Spanish; this introduction, quickstart, demos and launch announcement are available in English and Spanish.

## Try it

Requires **Python 3.11+** with Pillow 13+ and fontTools 4.69.1+ (installed automatically). Clone the repository, create a virtual environment and install from the checkout. The [quickstart](docs/quickstart.md) has copy-ready Windows/macOS/Linux commands.

```text
bytutti doctor
python scripts/run_public_demos.py demo-output
```

Run from the repository root with your environment active. Use a new output directory. Expected: 18 valid skills and three demos reporting PASS. Initial installation needs internet; the demos run offline.

The command output and `checks.json` also list pending human checks per file. Digital PASS leaves physical evidence pending; the tray still requires a cardstock prototype and cut/score review.

Local font inspection: `bytutti font ./authorized-font.ttf --text "Aída Ñ"`. See [font preflight](docs/font-preflight.md) for coverage and review limits.

## Three reproducible demos

| Demo | What to inspect |
| --- | --- |
| [Restore a transparent PNG](examples/demos/README.md#1-background-removal) | Outer white becomes transparent; enclosed white stays opaque |
| [Trace a monochrome SVG](examples/demos/README.md#2-monochrome-svg) | Two closed contours, including the inner hole; proportional 60 × 45 mm canvas |
| [Generate an open tray](examples/demos/README.md#3-cardstock-tray) | Nominal 100 × 60 × 30 mm tray; four glue tabs; separate cut/fold groups |

[Browse synthetic input and output files](examples/demos/README.md). Demo results are examples, not production approval.

## The 18 skills

| Skill | Purpose |
| --- | --- |
| [bytutti-art-direction](skills/bytutti-art-direction/SKILL.md) | Art direction |
| [bytutti-creative-design](skills/bytutti-creative-design/SKILL.md) | Creative composition |
| [bytutti-image-generation](skills/bytutti-image-generation/SKILL.md) | Image generation guidance |
| [bytutti-image-restoration](skills/bytutti-image-restoration/SKILL.md) | Restoration and transparency |
| [bytutti-print-ready](skills/bytutti-print-ready/SKILL.md) | Print preparation |
| [bytutti-vector-laser](skills/bytutti-vector-laser/SKILL.md) | Vectors and laser workflows |
| [bytutti-vinyl](skills/bytutti-vinyl/SKILL.md) | Vinyl and material planning |
| [bytutti-mockups](skills/bytutti-mockups/SKILL.md) | Product presentation |
| [bytutti-brand-catalog](skills/bytutti-brand-catalog/SKILL.md) | Brand and catalogs |
| [bytutti-quality-control](skills/bytutti-quality-control/SKILL.md) | Quality control |
| [bytutti-design-memory](skills/bytutti-design-memory/SKILL.md) | Approved decisions |
| [bytutti-design-trends](skills/bytutti-design-trends/SKILL.md) | Reference research |
| [bytutti-typography](skills/bytutti-typography/SKILL.md) | Typography |
| [bytutti-color-management](skills/bytutti-color-management/SKILL.md) | Color and ICC profiles |
| [bytutti-product-design](skills/bytutti-product-design/SKILL.md) | Product dimensions and placement |
| [bytutti-pattern-design](skills/bytutti-pattern-design/SKILL.md) | Patterns and repeats |
| [bytutti-packaging](skills/bytutti-packaging/SKILL.md) | Packaging and dielines |
| [bytutti-production-costs](skills/bytutti-production-costs/SKILL.md) | Batch costing and margins |

## Scope and limits

- Restoration handles border-connected white backgrounds, protection masks, bounded alpha cleanup, crop and proportional resizing. Enlargement does not recover source detail.
- Vectorization creates monochrome pixel-edge contours; it does not reconstruct smooth curves, centerlines or multicolor artwork.
- Packaging currently generates one open glued cardstock tray. Dimensions are nominal; thickness, kerf, lid and locking slots are not modeled.
- ICC tools inspect, assign and convert profiles locally. Physical color matching, machine settings, material fit and final design approval require actual review/testing.
- Optional remote generation/review adapters exist and require explicit opt-in. The three public demos do not use them. Skills are instructions, not automatically installed autonomous agents.

See [raster](docs/local-raster.md), [vectors](docs/local-vector.md), [packaging](docs/parametric-packaging.md), [ICC](docs/color-management.md) and [audit findings](docs/audit-phase15.md).

## Documentation and contributions

[Installation](docs/install.md) · [Coordinator](docs/coordinator.md) · [Orchestration](docs/orchestration.md) · [Release history](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md)

Try a demo and tell us your OS, Python version, command, expected result and actual result in a [GitHub issue](https://github.com/hazofeifa/by-tutti-design-skills/issues). Synthetic examples, documentation improvements and translations are welcome. Share only material you are authorized to publish.

[Prepared launch announcement](docs/launch-announcement.md) · [Anuncio en español](docs/launch-announcement.es.md)

MIT covers repository code and instructions, not By Tutti trademarks, customer designs or third-party assets. Nothing here certifies physical manufacturing.
