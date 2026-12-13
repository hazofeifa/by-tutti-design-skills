"""Compare same-sized raster files, ignoring fully hidden RGB; optionally check changes outside a permitted rectangle."""
import argparse
from .common import cli


def compare(before, after, threshold=0, allowed_box=None, first_frame=False):
    from PIL import Image, ImageChops
    from .raster import load_rgba
    if not 0 <= threshold <= 255:
        raise ValueError("Threshold must be 0..255")
    a, ma = load_rgba(before, allow_first_frame=first_frame)
    b, mb = load_rgba(after, allow_first_frame=first_frame)
    if a.size != b.size:
        raise ValueError("Raster sizes differ; align manually before comparing. No automatic resampling.")
    w, h = a.size
    if allowed_box is not None:
        if len(allowed_box) != 4 or not (0 <= allowed_box[0] < allowed_box[2] <= w and 0 <= allowed_box[1] < allowed_box[3] <= h):
            raise ValueError("Allowed rectangle must be nonempty and within the image")
    # Compare composited RGB on both endpoints and the alpha channel. This ignores hidden RGB
    # while retaining changes in partially transparent pixels (within 8-bit compositing precision).
    maxdiff = ImageChops.difference(a.getchannel("A"), b.getchannel("A"))
    for bg in ("black", "white"):
        canvas = Image.new("RGBA", a.size, bg)
        d = ImageChops.difference(Image.alpha_composite(canvas, a).convert("RGB"),
                                  Image.alpha_composite(canvas, b).convert("RGB"))
        for mask in d.split():
            maxdiff = ImageChops.lighter(maxdiff, mask)
        del canvas, d
    changed = maxdiff.point(lambda v: 255 if v > threshold else 0)
    number = changed.histogram()[255]
    outside = None if allowed_box is None else number - changed.crop(tuple(allowed_box)).histogram()[255]
    return {"pixel_size": [w,h], "threshold": threshold, "changed_pixels": number,
            "changed_percent": round(number/(w*h)*100, 6), "changed_bbox_xyxy": changed.getbbox(),
            "allowed_box_xyxy": allowed_box, "changed_outside_allowed_box": outside,
            "warnings": ["Comparison uses stored pixel axes, 8-bit compositing and no ICC conversion; not semantic equivalence."] +
                        (["EXIF orientation differs or is not normal."] if ma["exif_orientation"] != 1 or mb["exif_orientation"] != 1 else [])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--threshold", type=int, default=0)
    p.add_argument("--allowed-box", nargs=4, type=int, metavar=("X0","Y0","X1","Y1"))
    p.add_argument("--first-frame", action="store_true")
    cli(p, lambda a: compare(a.before, a.after, a.threshold, a.allowed_box, a.first_frame))


if __name__ == "__main__":
    main()
