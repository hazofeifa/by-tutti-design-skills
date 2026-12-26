# Phase 15 — local ICC color management (v2.16.0)

Uses Pillow ImageCms/LittleCMS, already supplied with Pillow wheels. No image uploads, new runtime dependency or profile downloads. `bytutti doctor` reports LittleCMS availability. Retains 18 skills; 23 commands.

```text
bytutti color inspect artwork.png
bytutti color assign untagged.png assigned.png --destination sRGB
bytutti color convert assigned.png converted.tif --destination printer.icc --intent 1 --black-point
bytutti color convert untagged.png converted.png --source-profile source.icc --destination sRGB
```

`assign` leaves pixel numbers unchanged and embeds an explicit matching profile; their displayed appearance can change because the interpretation changes. `convert` transforms color channels using the identified source and destination profiles. Conversion requires an embedded source profile or an explicitly supplied `--source-profile`; it never guesses sRGB. If embedded and explicit sources are both supplied, it refuses the conflict: omit the explicit source or perform a separate intentional assignment.

Profiles can be local ICC files or the explicitly requested built-in `sRGB`/D50 `LAB` profiles. External profiles are not bundled. Maximum profile size is 4 MB; malformed profiles are rejected. Supported native 8-bit modes: RGB, RGBA, CMYK and LAB. Source/profile spaces must agree. Destination space selects output mode. Alpha is copied unchanged for RGBA → RGB-profile conversion; RGBA → CMYK/LAB is rejected to avoid discarding transparency, even for an opaque alpha channel. Flatten intentionally before such conversion. No 16-bit, palette, grayscale or multichannel color conversion in this release.

Intents: 0 perceptual, 1 relative colorimetric (default), 2 saturation, 3 absolute colorimetric. `--black-point` enables black-point compensation for conversion. Assignment ignores conversion-only intent settings; the CLI exposes them only for convert. See [Pillow ImageCms reference](https://pillow.readthedocs.io/en/stable/reference/ImageCms.html).

Output must be new: lossless PNG for RGB/RGBA; TIFF for RGB/RGBA/CMYK/LAB. Encoding completes before exclusive file creation, so invalid formats leave no empty output. Stored axes and alpha are preserved; DPI metadata is retained with format rounding. EXIF/private ancillary metadata is not copied. Non-upright EXIF orientation requires explicit normalization beforehand. Multiframe input requires `--first-frame`; shared 24 million pixel limit applies.

## Coordinator and provenance

```json
{
  "schema_version": 1,
  "deliverable": "raster",
  "operations": [{
    "engine": "color", "input": "source.png", "output": "converted.png",
    "options": {"destination": "sRGB", "source_profile": "source.icc", "intent": 1}
  }]
}
```

Run with `bytutti workflow job.json --run --process`. Options also include `action` (assign/convert, default convert), `black_point` and `first_frame`. At most five unique engines per brief. Profile files must exist inside the brief directory; the orchestrator binds them alongside image inputs and outputs. Ordinary `--run` checks existing artifacts without re-executing conversion. Color checks validate the embedded profile against the native mode, including CMYK/LAB TIFF, plus declared print/transparency requirements. Physical color proof remains `REVIEW_REQUIRED` on every check.

The RGBA restoration/vector helpers now reject ICC-tagged non-RGB inputs rather than converting pixel channels generically while retaining an incompatible profile. Convert such artwork to a compatible RGB profile first. An unsupported color → restoration sequence fails before any pipeline output is written. Existing RGB restoration preserves its embedded profile; it does not perform ICC conversion. Untagged raster helpers remain uncalibrated and should not be used as color conversion substitutes.

## Limits

Since v2.16.1, the final color output is also checked against the declared destination, not only its color space. Local ICC files must match embedded profile bytes exactly, including metadata. Built-in sRGB/LAB comparisons ignore only the creation timestamp and profile ID because LittleCMS generates these fields dynamically; all other profile bytes must match. A mismatch blocks the workflow without rewriting files. This verifies the destination tag, not the history or correctness of the pixel conversion.

These are profile assignment/transforms, not soft proofing, gamut certification or measured color matching. No spot colors, ink limits, substrate simulation, white ink, CMYK device-link profiles or printer configuration is inferred. A profile successfully parsed by LittleCMS may still be unsuitable for the actual printer/material; use the provider's profile and avoid double management in the RIP/driver. Verify with a physical proof under agreed viewing conditions. No actual By Tutti printer/profile or production sample has been certified.
