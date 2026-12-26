# Phase 16 — local font preflight / Revisión local de fuentes

Version 2.17.0 adds read-only inspection of a supplied single binary TrueType or
OpenType font and the base Unicode cmap mappings for literal text. It retains
all 18 skills. Font parsing uses the established
[fontTools TTFont interface](https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html)
instead of introducing an outline parser. Runtime dependencies now include
`fonttools>=4.69.1,<5` alongside Pillow; Python 3.11+ remains required. The floor
uses the current [4.69.1 release](https://github.com/fonttools/fonttools/blob/4.69.1/NEWS.rst).

## CLI

```text
bytutti font ./authorized-font.ttf --text "Aída Ñ"
```

The JSON report includes family/style/PostScript name, format, file size and
SHA-256, units per em, glyph count, a variable-font flag, raw OS/2 `fsType` when
present and limited license text/URL fields. These strings and flags are
unverified metadata, not proof of ownership, permission, authenticity or license
entitlement. URLs are reported as text; they are never fetched.

The report preserves `exact_text` without normalization or substitution, lists
missing codepoints once each (including their Unicode identifiers) and excludes
only CR/LF/TAB layout controls, which are listed separately. A mapping to glyph
zero or an absent glyph name does not count as coverage. Precomposed `í` and
`i` plus a combining accent remain different inputs. Variation selectors,
joiners and combining sequences can conservatively report missing base mappings
even when a shaping engine could render them; inspect these manually.

CLI exit 0 means inspection completed, including a `MISSING_GLYPHS` report;
malformed/unsupported files or invalid arguments return 2. It is not a font or
production approval. A fully covered text still returns `REVIEW_REQUIRED`, with
`license_verified=false` and `production_approved=false`.

## Coordinator and orchestration

```json
{
  "schema_version": 1,
  "deliverable": "review",
  "typography": {"font": "authorized-font.ttf", "text": "Aída Ñ"}
}
```

`bytutti workflow brief.json` plans the check without opening the font. Add
`--run` to inspect. Missing base mappings produce a FAIL and BLOCKED workflow;
complete coverage produces REVIEW and REVIEW_REQUIRED, retaining manual license,
shaping, visual and target-software checks. Invalid/missing font files produce
ERROR/BLOCKED. Coordinator exits remain 1 for BLOCKED and 3 for REVIEW_REQUIRED.

Font paths must resolve within the brief directory; absolute paths, parent
escapes and symlinks resolving outside it are blocked. The standalone font CLI
accepts an explicit local path. Feature-only typography guidance continues to
work without this new section; it does not claim a font inspection happened.

Orchestration binds `typography.font` into artifact hashes and includes the
literal text in the immutable plan. If `context.exact_text` is nonempty, the job
text must match one complete entry there exactly. Coverage does not unlock final
QA: a review-only technical receipt remains insufficient for automatic final
approval, consistent with existing review gates. Change the brief/start a new
case or follow the established scoped correction flow when inputs change.

## Input limits and verification

- One uncompressed sfnt TTF/OTF, up to 20 MB, 128 tables and 32 cmap records.
  Collections, webfonts and other containers are rejected without decompression.
- Font-directory bounds/alignment/duplicates/overlaps are checked before parsing.
  Supported cmap formats are 0, 4, 6, 12 and 13; fonts with variation cmap format
  14 are rejected in this phase. Full-repertoire ranges must
  be ordered, within Unicode bounds and contain at most 200,000 entries per
  subtable. Combined estimated expansion is limited to 400,000 entries, counting
  identical shared offsets once. This deliberately excludes some valid fonts.
- Text is 1–2,000 Unicode characters without unpaired surrogates. Selected tables
  are read with checksum checking; parser failures become controlled errors.
- `scripts/font_fixture.py` builds original box-glyph TTF/CFF-OTF fixtures. They
  exercise metadata and coverage, not real lettering quality; no third-party
  font binary is committed. Unit tests cover literal accents, supplementary
  characters, missing mappings, malformed inputs, paths, plan-only behavior and
  evidence binding. `scripts/smoke_local_processing.py` also tests the installed
  font CLI and coordinator from a separate temporary directory.
  The isolated malformed-input corpus also includes synthetic font mutations in
  source and installed-package modes; this is regression coverage, not exhaustive
  font fuzzing.

## Limits / Limitaciones

Local verification on macOS / Python 3.12.16 / Pillow 13.0.0 / fontTools 4.69.1:
325 unit/regression tests, 94/94 routing cases and 745 synthetic corpus handler
invocations passed. Fresh wheel installation, installed pipelines, all 18 skill
resources and the ZIP/SHA256SUMS checks passed. A temporary relaxation of the
text-length limit was caught by its regression, then restored. Remote CI results
are verified separately in the PR and release workflow.

This does not shape or render text, verify glyph outlines or all font tables,
calculate kerning/ligatures, validate variable-font axes or variation sequences,
check legibility at a physical size, inspect fonts embedded in artwork, install
fonts, produce outlines, certify cut geometry or authorize commercial use.
Bounds and selected checks are not a security sandbox or complete font validator.
Font files and their metadata can be private: reports must remain local unless
the user authorizes sharing them. Tests use only synthetic fixtures and make no
external image/font calls. Initial dependency installation requires internet.

El archivo de fuente y el texto se conservan intactos. La cobertura técnica no
sustituye comprobar la licencia real, la composición, la legibilidad ni la salida
en el programa y material de destino. No corregir nombres ni reemplazar fuentes
automáticamente.
