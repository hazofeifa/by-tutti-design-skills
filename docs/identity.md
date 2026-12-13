# Visual identity / Identidad visual (2.11)

The identity system connects art direction, typography, creative planning, brand/catalog and quality control. Six reusable generic profiles cover minimal, botanical, playful, catalog, celebration and typographic directions. They are **proposals**, not official brand palettes or fonts.

```sh
bytutti identity list
bytutti identity show delicate-botanical
bytutti identity plan examples/creative/pouch.json
bytutti identity plan examples/creative/pouch.json --preset playful-personalization
bytutti identity validate examples/identity/profile.json
bytutti identity audit examples/identity/profile.json examples/identity/collection.json
```

Use the structured brief first. The planner suggests a compatible preset from the style family and subject; an explicit selection must match the family's style. Brief colors prevail; profile colors are suggestions only when the brief has none. Exact names, dimensions, transparency, reference and approved details always prevail. Protected edits get the original creative plan unchanged. The distinct concept layouts remain distinct.

A profile contains schema_version 1, id, label, family, five #RRGGBB palette roles (primary, secondary, accent, neutral, text), three generic typography roles (headline, body, accent), three layout cues (focal, spacing, motifs) and 1–8 principles. The example is fictional. Create custom profiles **outside the repository**; use `--profile /private/path/profile.json`. Do not publish real brand assets, customer names, private memory or approved brand colors without authorization. Font categories are not font files/licensing claims. Displayed sRGB contrast ratios are for profile colors, not finished art or physical print.

For explicit remote generation, optionally pass the selected preset using
`bytutti creative generate BRIEF hero OUTPUT.png --model MODEL --identity-preset playful-personalization --send`.
The opt-in `--identity-profile PROFILE` alternative sends the compatible profile guidance as part of the prompt; only use with permission to transmit that information. Without identity options, the existing generator is unchanged. No remote service is contacted by identity plan/validate/audit.

Collection audit compares declared palette and typography roles against a profile; reported exceptions require review rather than silent acceptance. Exit 0 means declarations match, not artwork or production approval; 3 means review required; 2 invalid input. Inspect actual product fidelity, typography, composition, contrast, correct names, physical dimensions and process constraints separately.

## Español
Seleccioná el perfil según intención, sin imponerlo al encargo. Conservá la paleta explícita, el texto, fondo, referencias y elementos bloqueados. Registrá excepciones de colección y revisá el resultado real antes de entregar. Los colores de ejemplo son propuestas genéricas, no los colores oficiales de By Tutti.
