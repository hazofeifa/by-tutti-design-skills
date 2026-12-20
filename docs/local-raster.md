# Local raster restoration (phase 12)

`bytutti restore source.png restored.png --remove-background --crop --width-px 2400 --width-cm 20`

Also available as `python -m tools.image_restoration`. Requires Pillow; no remote image service, credentials or network operations. Writes a new PNG exclusively; existing paths, including the source, are rejected. Inputs use the shared 24 million pixel limit. Animation requires `--first-frame`.

White removal uses four-connected pixels reachable from the image borders, with each RGB channel at least `255 - tolerance` (default 20). Existing transparent pixels provide connectivity. Enclosed white stays intact. White subject areas connected to the outside cannot be distinguished automatically: supply `--protect-mask mask.png`. Use a same-sized grayscale mask with nonzero pixels for protected regions and zero elsewhere. Protection blocks removal and halo cleanup before geometric operations; crop and resize still transform the entire image.

Halo cleanup is opt-in: `--halo-radius 1 --halo-strength 0.25`. It reduces alpha only on near-white pixels within the specified radius of transparency or canvas edges. Radius is bounded to 0–10 and strength to 0–1. It does not reconstruct contaminated colors or infer hair. Excessive strength may remove pale details. Default radius zero leaves edges unchanged.

`--crop` uses all nonzero alpha; an empty result is rejected. `--width-px` resamples proportionally with Lanczos, bounded to 24 million output pixels. `--width-cm` reports effective source PPI after cropping separately from output PPI; enlargement adds no source detail. Output PPI is saved as PNG DPI metadata, subject to PNG rounding. With no physical width, PPI is unknown.

JSON reports changed-pixel counts, crop bounds, dimensions, PPI and source metadata. EXIF orientation is reported but not applied. Embedded RGB ICC profiles are retained, not transformed. Since v2.16, ICC-tagged non-RGB data is rejected by RGBA helpers; use [explicit ICC conversion](color-management.md) first. Review orientation and color before production. No physical approval is automated. Inspect exported artwork on light and dark backgrounds and test the actual material.

Regression fixtures are generated synthetic images; no customer artwork is included.
