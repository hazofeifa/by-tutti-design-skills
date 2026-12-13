"""Calculate pixel requirements and effective PPI, without resampling."""
import argparse
from decimal import Decimal, ROUND_CEILING
from .common import cli, decimal, positive, positive_int

CM_PER_INCH = Decimal("2.54")


def calculate(width_cm, height_cm, ppi=300, pixels=None):
    w, h, p = (decimal(x, positive=True) for x in (width_cm, height_cm, ppi))
    required = [int((x / CM_PER_INCH * p).to_integral_value(rounding=ROUND_CEILING)) for x in (w, h)]
    report = {"width_cm": str(w), "height_cm": str(h), "target_ppi": str(p),
              "minimum_pixels": required, "effective_ppi": None, "meets_pixel_target": None,
              "aspect_ratio_delta_percent": None,
              "note": "Pixel target only; metadata/resampling do not prove native detail or print suitability."}
    if pixels is not None:
        if len(pixels) != 2 or any(type(x) is not int or x <= 0 for x in pixels):
            raise ValueError("Expected two positive pixel dimensions")
        px, py = pixels
        effective = [Decimal(px) * CM_PER_INCH / w, Decimal(py) * CM_PER_INCH / h]
        report.update(actual_pixels=[px, py],
                      effective_ppi=[float(round(x, 3)) for x in effective],
                      meets_pixel_target=px >= required[0] and py >= required[1],
                      aspect_ratio_delta_percent=float(round(abs((Decimal(px) / py) / (w / h) - 1) * 100, 4)))
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width-cm", required=True, type=positive)
    p.add_argument("--height-cm", required=True, type=positive)
    p.add_argument("--ppi", default=Decimal(300), type=positive)
    p.add_argument("--pixels", nargs=2, type=positive_int, metavar=("WIDTH", "HEIGHT"))
    cli(p, lambda a: calculate(a.width_cm, a.height_cm, a.ppi, a.pixels))


if __name__ == "__main__":
    main()
