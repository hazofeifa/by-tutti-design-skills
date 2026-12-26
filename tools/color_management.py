"""Bounded local ICC inspection, explicit assignment and LittleCMS conversion."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from PIL import ImageCms, features
from .common import cli
from .raster import load_native, alpha_summary

MAX_PROFILE_BYTES = 4_000_000
SPACES = {'RGB': 'RGB', 'CMYK': 'CMYK', 'LAB': 'LAB'}


def profile_bytes(value):
    if isinstance(value, bytes):
        raw = value
    elif value in ('sRGB', 'LAB'):
        raw = ImageCms.ImageCmsProfile(ImageCms.createProfile(value)).tobytes()
    else:
        if not isinstance(value, (str, Path)) or not str(value).strip():
            raise ValueError('Specify a local ICC profile or sRGB/LAB')
        with Path(value).open('rb') as stream:
            raw = stream.read(MAX_PROFILE_BYTES + 1)
    if not 132 <= len(raw) <= MAX_PROFILE_BYTES or raw[36:40] != b'acsp':
        raise ValueError('Invalid or oversized ICC profile')
    declared = int.from_bytes(raw[:4], 'big')
    count = int.from_bytes(raw[128:132], 'big')
    table_end = 132 + count * 12
    if declared != len(raw) or table_end > declared:
        raise ValueError('ICC declared size or tag table is inconsistent')
    ranges = set()
    for offset in range(132, table_end, 12):
        start = int.from_bytes(raw[offset + 4:offset + 8], 'big')
        length = int.from_bytes(raw[offset + 8:offset + 12], 'big')
        if start < table_end or start % 4 or length < 8 or start + length > declared:
            raise ValueError('ICC tag data lies outside its declared bounds')
        ranges.add((start, start + length))
    previous_end = 0
    for start, end in sorted(ranges):
        if start < previous_end:
            raise ValueError('ICC tag data partially overlaps another tag')
        previous_end = end
    try:
        profile = ImageCms.ImageCmsProfile(BytesIO(raw))
    except (OSError, ValueError, ImageCms.PyCMSError) as exc:
        raise ValueError('ICC profile cannot be opened by LittleCMS') from exc
    return profile, raw


def description(profile, raw):
    return {'description': ImageCms.getProfileDescription(profile).strip()[:500],
            'color_space': profile.profile.xcolor_space.strip().upper(),
            'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def inspect_color(path, *, first_frame=False, destination=None):
    image, metadata = load_native(path, allow_first_frame=first_frame)
    embedded = image.info.get('icc_profile')
    info = description(*profile_bytes(embedded)) if embedded else None
    native_space = 'RGB' if image.mode == 'RGBA' else image.mode
    result = {'mode': image.mode, 'source_metadata': metadata, 'profile': info,
            'alpha': alpha_summary(image) if image.mode == 'RGBA' else None,
            'profile_matches_mode': info['color_space'] == native_space if info else None,
            'littlecms_version': features.version('littlecms2'), 'production_approved': False}
    if destination is not None:
        target, raw = profile_bytes(destination)
        result['declared_destination'] = description(target, raw)
        actual = embedded
        if destination in ('sRGB', 'LAB') and actual:
            actual = actual[:24] + bytes(12) + actual[36:84] + bytes(16) + actual[100:]
            raw = raw[:24] + bytes(12) + raw[36:84] + bytes(16) + raw[100:]
        result['destination_matches'] = actual == raw
    return result


def transform_image(image, *, action='convert', destination, source_profile=None, intent=1, black_point=False):
    if image.getexif().get(274, 1) != 1:
        raise ValueError('Normalize EXIF orientation explicitly before ICC processing')
    if action not in {'assign', 'convert'} or type(intent) is not int or intent not in range(4) or type(black_point) is not bool:
        raise ValueError('Choose assign/convert, intent 0..3 and boolean black_point')
    if image.mode not in {'RGB', 'RGBA', 'CMYK', 'LAB'}:
        raise ValueError('ICC processing supports 8-bit RGB, RGBA, CMYK and LAB only')
    destination_profile, destination_raw = profile_bytes(destination)
    destination_info = description(destination_profile, destination_raw)
    output_mode = SPACES.get(destination_info['color_space'])
    if output_mode is None:
        raise ValueError('Destination profile must describe RGB, CMYK or LAB')
    embedded = image.info.get('icc_profile')
    current_space = 'RGB' if image.mode == 'RGBA' else image.mode
    if action == 'assign':
        if source_profile is not None or output_mode != current_space:
            raise ValueError('Assign preserves numbers and requires a profile matching the existing mode')
        result = image.copy()
        source_info = description(*profile_bytes(embedded)) if embedded else None
    else:
        if embedded and source_profile is not None:
            raise ValueError('Embedded source profile exists; omit source_profile or explicitly assign separately')
        if not embedded and source_profile is None:
            raise ValueError('Unprofiled image: specify source_profile explicitly; no automatic sRGB assumption')
        source_cms, source_raw = profile_bytes(embedded if embedded else source_profile)
        source_info = description(source_cms, source_raw)
        if source_info['color_space'] != current_space:
            raise ValueError('Source ICC color space does not match image mode')
        if image.mode == 'RGBA' and output_mode != 'RGB':
            raise ValueError('RGBA conversion to CMYK/LAB would lose alpha; flatten explicitly beforehand')
        alpha = image.getchannel('A') if image.mode == 'RGBA' else None
        source_image = image.convert('RGB') if alpha is not None else image
        flags = ImageCms.Flags.BLACKPOINTCOMPENSATION if black_point else ImageCms.Flags.NONE
        try:
            result = ImageCms.profileToProfile(source_image, source_cms, destination_profile,
                                              renderingIntent=intent, outputMode=output_mode, flags=flags)
        except (ImageCms.PyCMSError, OSError, ValueError) as exc:
            raise ValueError('LittleCMS cannot build/apply the requested profile transform') from exc
        if alpha is not None:
            result.putalpha(alpha)
    result.info = {'icc_profile': destination_raw}
    if image.info.get('dpi'):
        result.info['dpi'] = image.info['dpi']
    return result, {'status': 'ASSIGNED' if action == 'assign' else 'CONVERTED',
                    'source_profile': source_info, 'destination_profile': destination_info,
                    'source_mode': image.mode, 'output_mode': result.mode,
                    'pixels_transformed': action == 'convert', 'intent': intent if action == 'convert' else None,
                    'black_point_compensation': black_point if action == 'convert' else False,
                    'production_approved': False,
                    'limitations': 'ICC transform/assignment only. No soft proof, gamut certification, spot colors or physical color-match approval. EXIF is not copied.'}


def transform(path, *, first_frame=False, **options):
    image, metadata = load_native(path, allow_first_frame=first_frame)
    if metadata['exif_orientation'] != 1:
        raise ValueError('Normalize EXIF orientation explicitly before ICC processing')
    result, report = transform_image(image, **options)
    return result, {**report, 'source_metadata': metadata}


def encode_color(image, suffix):
    suffix = suffix.lower()
    if suffix == '.png' and image.mode in {'RGB', 'RGBA'}:
        format_name = 'PNG'
    elif suffix in {'.tif', '.tiff'}:
        format_name = 'TIFF'
    else:
        raise ValueError('Use PNG for RGB/RGBA or TIFF for RGB/RGBA/CMYK/LAB')
    stream = BytesIO()
    options = {'icc_profile': image.info['icc_profile']}
    if image.info.get('dpi'):
        options['dpi'] = image.info['dpi']
    image.save(stream, format=format_name, **options)
    return stream.getvalue()


def save_color(image, output):
    raw = encode_color(image, Path(output).suffix)
    with Path(output).open('xb') as stream:
        stream.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    inspect = sub.add_parser('inspect')
    inspect.add_argument('source')
    inspect.add_argument('--first-frame', action='store_true')
    for name in ('assign', 'convert'):
        command = sub.add_parser(name)
        command.add_argument('source')
        command.add_argument('output')
        command.add_argument('--destination', required=True)
        command.add_argument('--first-frame', action='store_true')
        if name == 'convert':
            command.add_argument('--source-profile')
            command.add_argument('--intent', type=int, choices=range(4), default=1)
            command.add_argument('--black-point', action='store_true')
    def execute(args):
        if args.action == 'inspect':
            return inspect_color(args.source, first_frame=args.first_frame)
        options = vars(args).copy()
        source, output = options.pop('source'), options.pop('output')
        image, report = transform(source, **options)
        save_color(image, output)
        return report
    cli(parser, execute)


if __name__ == '__main__':
    main()
