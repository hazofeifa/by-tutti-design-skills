"""Safe bounded raster input; first frame only when explicitly requested."""
from pathlib import Path
import warnings
import struct
from PIL import Image

MAX_PIXELS = 24_000_000


def load_native(path, *, allow_first_frame=False):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(Path(path)) as im:
                if im.width * im.height > MAX_PIXELS:
                    raise ValueError(f"Image exceeds {MAX_PIXELS} pixels")
                frames = getattr(im, "n_frames", 1)
                if frames > 1 and not allow_first_frame:
                    raise ValueError("Multiframe image: use --first-frame explicitly")
                metadata = {
                    "format": im.format, "original_mode": im.mode, "pixel_size": list(im.size),
                    "frames": frames, "analyzed_frame": 0, "icc_profile_present": bool(im.info.get("icc_profile")),
                    "dpi_metadata": list(im.info["dpi"]) if isinstance(im.info.get("dpi"), (tuple, list)) else None,
                    "explicit_alpha_or_transparency": "A" in im.getbands() or "a" in im.getbands() or "transparency" in im.info,
                    "exif_orientation": im.getexif().get(274, 1),
                }
                # Do not silently rotate physical axes or reinterpret colour profiles.
                return im.copy(), metadata
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise ValueError("Image exceeds safe decompression limit") from exc
        except (TypeError, SyntaxError, struct.error, OverflowError) as exc:
            raise ValueError('Malformed or unsupported raster structure') from exc


def load_rgba(path, *, allow_first_frame=False):
    image, metadata = load_native(path, allow_first_frame=allow_first_frame)
    return rgba_image(image), metadata


def rgba_image(image):
    profile = image.info.get('icc_profile')
    if profile and (image.mode not in {'RGB', 'RGBA', 'P'} or profile[16:20] != b'RGB '):
        raise ValueError('ICC-tagged non-RGB data requires explicit color conversion before RGBA processing')
    return image.convert('RGBA')


def alpha_summary(im):
    hist = im.getchannel("A").histogram()
    total = im.width * im.height
    return {
        "transparent_pixels": hist[0], "opaque_pixels": hist[255],
        "semitransparent_pixels": sum(hist[1:255]), "total_pixels": total,
        "transparent_percent": round(hist[0] / total * 100, 4),
        "has_fully_transparent_pixels": hist[0] > 0,
        "has_any_nonopaque_pixels": hist[255] < total,
        "fully_transparent": hist[0] == total, "fully_opaque": hist[255] == total,
        "visible_bbox_xyxy": im.getchannel("A").getbbox(),
    }
