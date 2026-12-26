"""Local raster restoration with explicit masks and no source overwrite."""
import argparse
import math
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageDraw
from .common import emit
from .raster import load_rgba, MAX_PIXELS


def restore(image, *, remove_background=False, tolerance=20, halo_radius=0,
            halo_strength=0.25, crop=False, width_px=None, width_cm=None,
            protection=None):
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        raise ValueError('Tolerance must be an integer in 0..255')
    if type(halo_radius) is not int or not 0 <= halo_radius <= 10:
        raise ValueError('Halo radius must be in 0..10')
    if not math.isfinite(halo_strength) or not 0 <= halo_strength <= 1:
        raise ValueError('Halo strength must be in 0..1')
    if width_px is not None and (type(width_px) is not int or width_px <= 0):
        raise ValueError('Pixel width must be positive')
    if width_cm is not None and (not math.isfinite(width_cm) or width_cm <= 0):
        raise ValueError('Physical width must be positive and finite')
    if image.width * image.height > MAX_PIXELS:
        raise ValueError('Image exceeds pixel limit')
    result = image.convert('RGBA')
    if protection is not None and protection.size != result.size:
        raise ValueError('Protection mask must match source dimensions')
    locked = protection.convert('L').point(lambda value: 255 if value else 0) if protection is not None else Image.new('L', result.size)
    alpha = result.getchannel('A')
    red, green, blue, _ = result.split()
    white = ImageChops.darker(ImageChops.darker(red, green), blue).point(lambda value: 255 if value >= 255 - tolerance else 0)
    removed = 0
    if remove_background:
        candidates = ImageChops.lighter(white, alpha.point(lambda value: 255 if value == 0 else 0))
        candidates = ImageChops.subtract(candidates, locked)
        bordered = Image.new('L', (result.width + 2, result.height + 2), 255)
        bordered.paste(candidates, (1, 1))
        ImageDraw.floodfill(bordered, (0, 0), 128)
        connected = bordered.crop((1, 1, result.width + 1, result.height + 1)).point(lambda value: 255 if value == 128 else 0)
        removed = ImageChops.multiply(connected, alpha.point(lambda value: 255 if value else 0)).histogram()[255]
        alpha = ImageChops.subtract(alpha, connected)
    halo_changed = 0
    if halo_radius and halo_strength:
        transparent = alpha.point(lambda value: 255 if value == 0 else 0)
        padded = Image.new('L', (result.width + 2 * halo_radius, result.height + 2 * halo_radius), 255)
        padded.paste(transparent, (halo_radius, halo_radius))
        near = padded.filter(ImageFilter.MaxFilter(2 * halo_radius + 1)).crop((halo_radius, halo_radius, result.width + halo_radius, result.height + halo_radius))
        affected = ImageChops.subtract(ImageChops.multiply(near, white), locked)
        softened = alpha.point(lambda value: round(value * (1 - halo_strength)))
        updated = Image.composite(softened, alpha, affected)
        halo_changed = sum(ImageChops.difference(alpha, updated).histogram()[1:])
        alpha = updated
    result.putalpha(alpha)
    bbox = alpha.getbbox()
    if crop:
        if bbox is None:
            raise ValueError('Cannot crop an empty alpha image')
        result = result.crop(bbox)
    source_width = result.width
    if width_px is not None:
        height_px = max(1, round(result.height * width_px / result.width))
        if width_px * height_px > MAX_PIXELS:
            raise ValueError('Output exceeds pixel limit')
        result = result.resize((width_px, height_px), Image.Resampling.LANCZOS)
    source_ppi = source_width * 2.54 / width_cm if width_cm else None
    output_ppi = result.width * 2.54 / width_cm if width_cm else None
    if output_ppi is not None:
        per_meter = output_ppi / 0.0254
        if not math.isfinite(per_meter) or not 1 <= int(per_meter + 0.5) <= 0xffffffff:
            raise ValueError('Physical width produces PPI outside PNG metadata limits')
    return result, {
        'removed_background_pixels': removed, 'halo_changed_pixels': halo_changed,
        'crop_bbox_xyxy': list(bbox) if crop else None, 'output_pixels': list(result.size),
        'effective_source_ppi': source_ppi,
        'output_ppi': output_ppi,
        'resampled': result.width != source_width,
        'production_approved': False,
        'limitations': 'Border-connected white only; halo cleanup reduces alpha, not color decontamination. Resampling adds no source detail. Protection applies before crop/resize. Visual and physical review required.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--remove-background', action='store_true')
    parser.add_argument('--tolerance', type=int, default=20)
    parser.add_argument('--halo-radius', type=int, default=0)
    parser.add_argument('--halo-strength', type=float, default=0.25)
    parser.add_argument('--crop', action='store_true')
    parser.add_argument('--width-px', type=int)
    parser.add_argument('--width-cm', type=float)
    parser.add_argument('--protect-mask')
    parser.add_argument('--first-frame', action='store_true')
    args = parser.parse_args()
    try:
        output = Path(args.output)
        if output.suffix.lower() != '.png':
            raise ValueError('Output must be a new PNG')
        image, metadata = load_rgba(args.source, allow_first_frame=args.first_frame)
        protection = None
        if args.protect_mask:
            mask, _ = load_rgba(args.protect_mask)
            protection = mask.convert('L')
        result, report = restore(image, remove_background=args.remove_background,
            tolerance=args.tolerance, halo_radius=args.halo_radius, halo_strength=args.halo_strength,
            crop=args.crop, width_px=args.width_px, width_cm=args.width_cm, protection=protection)
        options = {'dpi': (report['output_ppi'], report['output_ppi'])} if report['output_ppi'] else {}
        encoded = BytesIO()
        result.save(encoded, format='PNG', **options)
        with output.open('xb') as stream:
            stream.write(encoded.getvalue())
        emit({**report, 'source_metadata': metadata, 'status': 'RESTORED'})
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
