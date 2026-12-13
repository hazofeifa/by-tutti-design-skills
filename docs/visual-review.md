# Visual intelligence / Inteligencia visual (v2.2)

Two new commands extend the coordinator and evaluator: `visual_inspector` measures raster layout and optionally runs local OCR; `visual_review` prepares a review packet, imports model observations or calls an explicitly chosen OpenAI vision-capable model. The tools do not generate images, detect AI provenance, prove aesthetic quality or approve production.

Dos nuevas herramientas amplían el sistema: un inspector raster con OCR opcional y un flujo de revisión multimodal. Las propuestas creativas son textuales; no genera ilustraciones, no demuestra autoría ni autoriza fabricación.

## Local setup / Instalación local

Use the existing Python/Pillow requirements. Tesseract is optional and must be installed on the host, including the relevant language packs (e.g. eng, spa). Check `tesseract --list-langs`. If absent, the inspector returns NOT_CHECKED. No network is required for local commands.

```bash
python examples/vision/make_fixture.py
python -m tools.visual_inspector examples/vision/demo.png
python -m tools.visual_inspector examples/vision/demo.png --ocr --expected-text Ada
python -m tools.visual_inspector examples/vision/demo.png --ocr --expected-text Ada --psm 7 --ocr-box 315 145 520 265
```

The synthetic fixture is deliberately simple and not a final design. OCR on the whole canvas may misread decorations. In the development environment, the cropped name returned MATCH_CANDIDATE; verify manually, especially accents and stylized typography.

## Measurements / Mediciones

- Foreground from alpha (threshold default 16), or from explicit `--background "#ffffff"` color difference (default 12). Fully opaque images without a supplied background return BACKGROUND_REQUIRED. Background subtraction may hide similar-colored artwork.
- Bounding box, normalized margins, foreground coverage, centroid of visible pixel centers, quadrant mass and approximate sampled RGB color bins. For axes exceeding 4096 pixels, centroid on that axis is not computed. Palette is sampled from a bounded nearest-neighbor thumbnail, excluding unselected pixels; not an ICC or spot-color measurement.
- OCR: optional local executable, no shell, time limit 40 s, bounded image preview, explicit language and optional crop rectangle [x0,y0,x1,y1) in stored pixel axes. Whitespace and NFC Unicode are normalized; case, accents and punctuation remain significant. MATCH_CANDIDATE and MISMATCH_CANDIDATE are not approvals or definitive spelling errors.

None of these metrics independently judges beauty, hierarchy, stroke thickness, semantic fidelity or anatomy. Asymmetry can be intentional. Stored pixel axes and no ICC conversion; check the actual export separately.

## Multimodal packet / Paquete multimodal

```bash
python -m tools.visual_review packet examples/evaluation/pouch-dtf.json examples/vision/demo.png --style delicate --preview-dir examples/vision/previews
```

The packet has the v2.1 rubric, brief, measured evidence, one of three styles, optional private style file, and SHA-256 fingerprints. The command emits JSON and optionally writes exact labeled previews to a **new** directory (will not overwrite). Pass `--reference path.png` up to three times for authorized references. It creates light and dark composited PNG views, max 1800 px per dimension, re-encoded without original metadata. They are previews, not print images; transparency is represented visually, not as an alpha channel. Verify fine details on originals. Attach these exact exported previews and the packet to your supported multimodal assistant, instruct it to return only JSON matching response_schema. Use the manual import below or review the suggestions yourself.

Profiles / Perfiles: delicate (trazos finos y aire), clean-catalog (fidelidad a producto), bold-graphic (contraste y silueta). Optional `--style-file` accepts schema_version 1 and notes text, e.g. [fictional example](../examples/vision/style-demo.json). Do not publish private preferences.

To import, save JSON containing the exact `packet_fingerprint` and `suggestions` (the assistant's schema-matched output), then repeat the same inputs:

```bash
python -m tools.visual_review import examples/evaluation/pouch-dtf.json examples/vision/demo.png --style delicate --suggestions local-review.json
```

The fingerprint binds the packet to the chosen case, style, metrics and previews. It does not authenticate who reviewed them. Import validates fields and requires two distinct composition descriptions. Even if a model suggests PASS, the generated v2.1 assessment template defaults **every** criterion to NOT_CHECKED. Review and fill evidence independently; run `design_evaluation evaluate` afterward. Technical criteria and reference-dependent criteria without references are forced NOT_CHECKED in model suggestions. Do not mistake textual directions for generated artwork.

## Optional remote review / Revisión remota opcional

Install the optional Python SDK:

```bash
python -m pip install -r requirements-vision.txt
# Set OPENAI_API_KEY in your private environment, never commit it.
# Replace YOUR_VISION_MODEL with an available model supporting image inputs and Structured Outputs.
python -m tools.visual_review review examples/evaluation/pouch-dtf.json examples/vision/demo.png --model YOUR_VISION_MODEL --send
```

Only the review command with explicit --send and --model can transmit previews and packet data. It uses the fixed OpenAI Responses endpoint, no tools, no automatic retries, a 90-second SDK timeout, store=false, strict JSON schema and a bounded 24 MB preview payload before base64. Model access and API billing are separate from ChatGPT subscriptions. Costs and data handling depend on your OpenAI account; store=false does not mean no provider processing or guarantee zero retention. Use only authorized images, briefs and style notes; never send private client material without appropriate permission. No API key is included and no live provider call was made in development. Mock tests validate the request shape, refusal/incomplete handling, and consent gate.

Official references: [image inputs](https://developers.openai.com/api/docs/guides/images-vision), [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [quickstart](https://developers.openai.com/api/docs/quickstart).

## Integration / Integración

1. Run technical coordinator on original artwork.
2. Inspect layout and OCR candidates locally. Where appropriate use exact pixel comparison for narrow revisions.
3. Review multimodal previews against the brief and reference. Obtain two text concept directions if needed.
4. Verify model suggestions on originals; fill a real assessment with evidence and use v2.1 regression comparison.
5. Confirm actual production using substrate, equipment, and supplier tests.

Never interpret visual artifacts as proof that an image is AI-generated. Keep a record of observable defects instead. The local metrics, mocked remote integration and synthetic examples are tested; quality or accuracy of a live model has not been benchmarked.

## Advanced local follow-up (v2.7)
Use [advanced critique](advanced-critique.md) to bind verified observations to exact artwork and compare revisions without remote calls. Multimodal suggestions remain provisional.
