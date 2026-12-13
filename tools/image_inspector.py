"""Inspect raster format, native pixels, stored DPI, alpha and optional effective PPI."""
import argparse
from .common import cli, positive
from .print_calculator import calculate


def inspect_image(path, width_cm=None, height_cm=None, ppi=300, first_frame=False):
    from .raster import load_rgba, alpha_summary
    if (width_cm is None) != (height_cm is None):
        raise ValueError("Both physical dimensions are required together")
    im, metadata = load_rgba(path, allow_first_frame=first_frame)
    result = {"image": metadata, "alpha": alpha_summary(im), "print": None,
              "warnings": ["Digital inspection only; no colour-managed or physical print proof."]}
    if metadata["exif_orientation"] != 1:
        result["warnings"].append("EXIF orientation is not normal; calculations use stored pixel axes.")
    if width_cm is not None:
        result["print"] = calculate(width_cm, height_cm, ppi, list(im.size))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image")
    p.add_argument("--width-cm", type=positive)
    p.add_argument("--height-cm", type=positive)
    p.add_argument("--ppi", type=positive, default=300)
    p.add_argument("--first-frame", action="store_true")
    cli(p, lambda a: inspect_image(a.image, a.width_cm, a.height_cm, a.ppi, a.first_frame))


if __name__ == "__main__":
    main()
