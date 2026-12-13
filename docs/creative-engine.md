# Creative engine / Motor creativo (v2.3)

A thirteenth CLI entry point links structured creative briefs to three distinct composition templates, optional image generation, protected raster edits, proportional adaptation and the technical coordinator/evaluation rubric. It does not autonomously choose or approve the best art. Generation is available only with a configured, authorized provider; no remote call is required for local work.

Un decimotercer comando enlaza briefs con tres propuestas compositivas, generación opcional, edición protegida, adaptación proporcional y control técnico. No selecciona ni aprueba arte automáticamente. Generación remota requiere autorización explícita y proveedor configurado.

## Brief / Formato

See [pouch](../examples/creative/pouch.json), [mug](../examples/creative/mug.json), [revision](../examples/creative/revision.json). All fields are required, even when an array is empty or a value is null.

| Field / Campo | Meaning / Significado |
|---|---|
| schema_version, job_id | Integer 1; local non-sensitive identifier |
| operation | create or edit |
| product, subject | Product context and original subject |
| technique | dtf-textile, dtf-uv, sublimation, paper-print, printable-vinyl |
| text | Literal strings, exact case, accents and punctuation; empty means no text |
| style | delicate, clean-catalog, bold-graphic |
| palette, motifs, locked, avoid | Arrays of colors (#RRGGBB), motifs, protected elements and exclusions |
| width_cm, height_cm, ppi | Confirmed printable area and target pixel density |
| margin_cm | Equal safe margin per side, nonnegative |
| background | transparent or #RRGGBB |
| reference_required | Boolean; true requires authorized reference(s) for remote generation |
| change, allowed_box | null for create; explicit change and original stored pixel rectangle [x0,y0,x1,y1) for edit |

The raster engine limits images to 24 million pixels, rejects non-normal EXIF orientation for file operations, and does not support vector fabrication geometry. Dimensions must be measured; no product preset overrides a brief. Pixel target rounds up; margin rounds up separately. A style is a recommendation, not permission to override the brief/locks.

## Plan / Planificar

```bash
python -m tools.creative_engine plan examples/creative/pouch.json
```

Outputs three composition prompts for create: lateral protagonist (hero), centered emblem (center), delicate/open decorative field (scatter). A revision gets one prompt preserving approved design instead of three unsolicited variants. All preserve specified text, subject, palette, safety margin and exclusions. Directions are template-based; visual differences are intended by layout instructions but not guaranteed in generated output.

The plan carries a brief fingerprint and a v2.1 evaluation case/criteria. Extract the case object into a new local JSON file if you want to run visual_review/assessment separately. Use a compatible authorized image tool in ChatGPT or choose the optional API command below. Prompts do not themselves create art.

## Generation / Generación opcional

Use the optional SDK from [requirements-vision.txt](../requirements-vision.txt) and your privately configured API key. Choose an available GPT Image model supporting the documented parameters. Access and billing are separate from ChatGPT; costs may apply. The implementation uses the fixed OpenAI image endpoint via its SDK, one candidate, PNG, explicit transparent/opaque background and nearest standard size for creations (square, portrait, landscape); masked edits request auto size. Actual image size, transparency, text and fidelity must still be checked.

```bash
python -m tools.creative_engine generate examples/creative/pouch.json hero local-hero.png --model YOUR_IMAGE_MODEL --send
# Add --reference authorized-image.png up to three times in creation, as needed.
python -m tools.creative_engine generate examples/creative/revision.json edit local-candidate.png --original local-original.png --model YOUR_IMAGE_MODEL --send
```

Only generate with --send can transmit data. Do not send customer names, references or artwork without appropriate permission. Reference images are re-encoded PNG without metadata; payload limited to 24 MB before upload. The edit mask is transparent in the allowed rectangle and opaque outside; model masking is guidance, not a guarantee of pixel preservation. Response PNG is validated and saved to a new file; no automatic retry. No live API call was made in development; SDK requests were tested with mocked responses. See [official image generation documentation](https://developers.openai.com/api/docs/guides/image-generation).

## Protected merge / Edición protegida

```bash
python -m tools.creative_engine merge examples/creative/revision.json local-original.png local-candidate.png local-merged.png
```

The original and candidate must have identical stored raster dimensions and matching embedded ICC profiles. The command pastes exactly the permitted rectangle (including alpha), preserving every stored RGBA pixel outside it. It refuses no-change patches, out-of-bounds rectangles, existing output, mismatch in size/profile; no automatic alignment. If a provider returned a different size/profile, prepare an aligned compatible candidate explicitly or perform the edit manually. The result is a raster copy, not preservation of original file encoding, full metadata, layers, fonts or vector paths. Review seams, boundaries and any unintended changes inside the rectangle; the check cannot prove semantic fidelity within it.

## Adapt / Adaptar medidas

```bash
python -m tools.creative_engine fit examples/creative/pouch.json local-hero.png local-pouch.png
python -m tools.creative_engine fit examples/creative/mug.json local-hero.png local-mug.png
```

Fits the **entire source canvas**, uniformly and centered within the specified margin; no crop, stretch, rotation or composition reflow. Output is a PNG with exact target pixel canvas and requested DPI metadata. Transparent or chosen RGB solid canvas; opaque source background is not removed automatically. Default is no upscale, so a small source remains physically smaller inside the target canvas. Explicit --allow-upscale permits interpolation, never new native detail. Existing transparent padding in the source is preserved, not trimmed. RGB hex fill is not calibrated to a physical substrate. Local operations preserve embedded ICC profile if present; do not treat this as color proof.

Report includes placement dimensions, safe area coverage, scale, and native source pixels per inch at the placed size. A large padded canvas is not evidence that the original design has enough detail to fill the target. Audit the native candidate separately, compare physical art size, and regenerate at higher resolution if needed.

## Audit / Control

```bash
python -m tools.creative_engine audit examples/creative/pouch.json local-hero.png
python -m tools.creative_engine audit examples/creative/pouch.json local-pouch.png
python -m tools.creative_engine audit examples/creative/revision.json local-merged.png --original local-original.png
```

Runs the actual v2.0 technical coordinator, local composition/margin estimate and creates a v2.1 assessment template with all NOT_CHECKED. The original for a revision must be within the artwork directory. For a margin measurement on exact-size output, foreground is estimated from alpha or an explicit solid background; near-background features may be missed. BLOCKED (exit 1) indicates technical failure or margin failure; REVIEW_REQUIRED (exit 3) is the best outcome without independent visual review. Invalid input is exit 2. No automatic production approval, even if coordinator checks pass.

For multimodal critique, save the generated evaluation_case separately, use [visual review](visual-review.md) with the actual art and authorized references, confirm observations independently and run [evaluation](evaluation.md). Corrections remain scoped and explicitly approved. Never publish actual client assets or prompts.

## Demonstrated behavior / Validación

Synthetic test: 20 × 12.5 cm at 300 PPI → 2363 × 1477 pixels; a native 800 × 500 artwork was kept at 800 × 500 on the output canvas without upscale, and native audit blocked the insufficient original. The fitted canvas passed the digital geometry checks but still requires review. In a separate synthetic edit, 400 pixels inside the allowed rectangle changed, and zero outside; the candidate's unintended external pixel was discarded. The result flagged a change touching the region boundary for review. The 23 new automated tests cover prompts, file safety, consent, simulated generation/mask, proportional fitting, edit protection, and audit. No physical production or live generation has been validated.
