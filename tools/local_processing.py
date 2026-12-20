"""Explicit, bounded local transformations for the workflow coordinator."""
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from .common import read_text_limited
from .image_restoration import restore
from .raster import load_rgba, load_native, rgba_image
from .color_management import transform_image, encode_color
from .vector_tools import trace, optimize_svg
from .packaging import tray

OPTIONS = {
    'color': {'action': str, 'destination': str, 'source_profile': str, 'intent': int, 'black_point': bool, 'first_frame': bool},
    'packaging': {key: float for key in ('width_mm', 'depth_mm', 'height_mm', 'tab_mm', 'clearance_mm', 'margin_mm')},
    'restore': {'remove_background': bool, 'tolerance': int, 'halo_radius': int,
                'halo_strength': float, 'crop': bool, 'width_px': int, 'width_cm': float,
                'protect_mask': str, 'first_frame': bool},
    'vectorize': {'width_mm': float, 'mode': str, 'threshold': int, 'first_frame': bool},
    'svg-optimize': {},
}


def validate_operations(operations):
    if not isinstance(operations, list) or not 1 <= len(operations) <= 5:
        raise ValueError('operations must contain one to five local steps')
    engines = set()
    for operation in operations:
        if not isinstance(operation, dict) or set(operation) - {'engine', 'input', 'output', 'options'}:
            raise ValueError('Unknown operation fields')
        engine = operation.get('engine')
        if not isinstance(engine, str) or engine not in OPTIONS or engine in engines:
            raise ValueError('Choose each local engine at most once')
        engines.add(engine)
        if engine == 'packaging':
            if operation is not operations[0] or 'input' in operation:
                raise ValueError('Packaging must be the first step, without an input file')
        for key in (('output',) if engine == 'packaging' else ('input', 'output')):
            if not isinstance(operation.get(key), str) or not operation[key].strip():
                raise ValueError('Operation input/output must be local relative paths')
        options = operation.get('options', {})
        if not isinstance(options, dict) or set(options) - set(OPTIONS[engine]):
            raise ValueError('Unknown operation options')
        if engine == 'packaging' and not {'width_mm', 'depth_mm', 'height_mm', 'tab_mm'} <= set(options):
            raise ValueError('Packaging requires width_mm, depth_mm, height_mm and tab_mm')
        for key, value in options.items():
            expected = OPTIONS[engine][key]
            valid = type(value) in (int, float) if expected is float else type(value) is expected
            if not valid:
                raise ValueError(f'Invalid type for operation option {key}')
            if expected is str and not value.strip():
                raise ValueError(f'Operation option {key} cannot be empty')
        if engine == 'vectorize' and 'width_mm' not in options:
            raise ValueError('Vectorization requires width_mm')
        if engine == 'color' and 'destination' not in options:
            raise ValueError('Color processing requires destination')


def local_path(base, value):
    path = Path(value)
    target = (base / path).resolve()
    if path.is_absolute() or not target.is_relative_to(base):
        raise ValueError('Operation paths must stay inside the brief directory')
    return target


def process_operations(operations, base):
    validate_operations(operations)
    base = Path(base).resolve()
    outputs = {}
    for operation in operations:
        source = local_path(base, operation['input']) if 'input' in operation else None
        output = local_path(base, operation['output'])
        suffixes = {'.png', '.tif', '.tiff'} if operation['engine'] == 'color' else {'.png'} if operation['engine'] == 'restore' else {'.svg'}
        if output in outputs or output == source or output.exists() or (base / operation['output']).is_symlink():
            raise ValueError('Outputs must be new, unique files')
        if output.suffix.lower() not in suffixes or not output.parent.is_dir():
            raise ValueError('Invalid output extension or missing output directory')
        if source is not None and source not in outputs and not source.is_file():
            raise ValueError('Operation source is missing or forward referenced')
        mask = operation.get('options', {}).get('protect_mask')
        if mask:
            mask_path = local_path(base, mask)
            if not mask_path.is_file():
                raise ValueError('Protection mask must exist')
        if operation['engine'] == 'color':
            for key in ('destination', 'source_profile'):
                value = operation.get('options', {}).get(key)
                if value and value not in {'sRGB', 'LAB'} and not local_path(base, value).is_file():
                    raise ValueError('ICC profiles must be existing local files')
        outputs[output] = None
    prepared = {}
    reports = []
    for operation in operations:
        source = local_path(base, operation['input']) if 'input' in operation else None
        output = local_path(base, operation['output'])
        options = dict(operation.get('options', {}))
        engine = operation['engine']
        if engine == 'packaging':
            result, report = tray(**options)
            raw = ET.tostring(result, encoding='utf-8', xml_declaration=True)
        elif engine in {'restore', 'vectorize', 'color'}:
            first_frame = options.pop('first_frame', False)
            if source in prepared:
                with Image.open(BytesIO(prepared[source])) as image:
                    image = image.copy() if engine == 'color' else rgba_image(image)
            else:
                loader = load_native if engine == 'color' else load_rgba
                image, _ = loader(source, allow_first_frame=first_frame)
            if engine == 'color':
                for key in ('destination', 'source_profile'):
                    if key in options and options[key] not in {'sRGB', 'LAB'}:
                        options[key] = local_path(base, options[key])
                result, report = transform_image(image, **options)
                raw = encode_color(result, output.suffix)
            elif engine == 'restore':
                mask = options.pop('protect_mask', None)
                if mask:
                    protection, _ = load_rgba(local_path(base, mask))
                    options['protection'] = protection.convert('L')
                result, report = restore(image, **options)
                stream = BytesIO()
                dpi = {'dpi': (report['output_ppi'], report['output_ppi'])} if report['output_ppi'] else {}
                result.save(stream, format='PNG', **dpi)
                raw = stream.getvalue()
            else:
                result, report = trace(image, **options)
                raw = ET.tostring(result, encoding='utf-8', xml_declaration=True)
        else:
            text = prepared[source].decode('utf-8') if source in prepared else read_text_limited(source)
            result, report = optimize_svg(text)
            raw = ET.tostring(result, encoding='utf-8', xml_declaration=True)
        prepared[output] = raw
        reports.append({'engine': engine, 'input': operation.get('input'), 'output': operation['output'], 'evidence': report})
    for output, raw in prepared.items():
        if local_path(base, output.relative_to(base)) != output:
            raise ValueError('Output parent changed during processing')
        with output.open('xb') as stream:
            stream.write(raw)
    return reports
