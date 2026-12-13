"""Flag alpha and possible light/dark edge residue; never remove pixels."""
import argparse
from .common import cli


def check_alpha(path, threshold=235, first_frame=False):
    from PIL import ImageChops, ImageFilter
    from .raster import load_rgba, alpha_summary
    if not 128 <= threshold <= 255:
        raise ValueError("Threshold must be 128..255")
    im, metadata = load_rgba(path, allow_first_frame=first_frame)
    a = im.getchannel("A")
    transparent = a.point(lambda v: 255 if v == 0 else 0)
    near_clear = transparent.filter(ImageFilter.MaxFilter(3))
    semi = a.point(lambda v: 255 if 0 < v < 255 else 0)
    rim = ImageChops.multiply(near_clear, semi)
    r, g, b, _ = im.split()
    light = ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 if v >= threshold else 0),
                                               g.point(lambda v: 255 if v >= threshold else 0)),
                                b.point(lambda v: 255 if v >= threshold else 0))
    dark = ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 if v <= 255-threshold else 0),
                                              g.point(lambda v: 255 if v <= 255-threshold else 0)),
                               b.point(lambda v: 255 if v <= 255-threshold else 0))
    candidates = {"light": ImageChops.multiply(rim, light).histogram()[255],
                  "dark": ImageChops.multiply(rim, dark).histogram()[255],
                  "semitransparent_adjacent_to_clear": rim.histogram()[255]}
    summary = alpha_summary(im)
    warnings = []
    if summary["fully_opaque"]:
        warnings.append("No transparent background detected; a painted checkerboard or white background may be present.")
    if summary["fully_transparent"]:
        warnings.append("No visible artwork detected.")
    if candidates["light"] or candidates["dark"]:
        warnings.append("Possible light/dark fringe candidates; intentional whites, dark outlines, antialiasing or watercolor may match.")
    return {"image": metadata, "alpha": summary, "edge_candidates": candidates,
            "threshold": threshold, "warnings": warnings,
            "limitations": ["Counts are heuristics, not confirmed halos. Opaque halos, colored fringe and painted checkerboards are not classified.",
                            "Review on contrasting backgrounds; do not remove legitimate semi-transparent pixels."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image")
    p.add_argument("--threshold", type=int, default=235)
    p.add_argument("--first-frame", action="store_true")
    cli(p, lambda a: check_alpha(a.image, a.threshold, a.first_frame))


if __name__ == "__main__":
    main()
