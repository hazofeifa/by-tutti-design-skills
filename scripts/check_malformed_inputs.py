"""Seeded small malformed-file corpus in isolated, time-bounded workers."""
import argparse
import importlib
from io import BytesIO
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import warnings

FAMILIES = ('icc', 'png', 'tiff', 'svg', 'json', 'font')
ROOT = Path(__file__).resolve().parents[1]


def mutations(raw):
    samples = [b'', raw]
    samples.extend(raw[:offset] for offset in range(1, len(raw), max(1, len(raw) // 24)))
    generator = random.Random(2161)
    for _ in range(32):
        changed = bytearray(raw)
        index = generator.randrange(len(changed))
        changed[index] ^= 1 << generator.randrange(8)
        samples.append(bytes(changed))
    return samples


def worker(family, installed):
    address_limit = None
    if sys.platform.startswith('linux'):
        import resource
        address_limit = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (address_limit, address_limit))
    if not installed:
        sys.path.insert(0, str(ROOT))
    package = 'bytutti_design' if installed else 'tools'
    common = importlib.import_module(package + '.common')
    from PIL import Image, ImageCms
    accepted = rejected = 0
    with tempfile.TemporaryDirectory() as directory, warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        path = Path(directory) / ('input.' + family)
        if family == 'icc':
            raw = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
            samples = mutations(raw)
            color = importlib.import_module(package + '.color_management')
            handlers = [color.profile_bytes, lambda sample: color.description(*color.profile_bytes(sample)),
                        lambda sample: color.transform_image(Image.new('RGB', (1, 1), 'red'), destination=sample, source_profile='sRGB')]
        elif family in {'png', 'tiff'}:
            stream = BytesIO()
            Image.new('RGB', (4, 4), (255, 20, 30)).save(stream, format=family.upper())
            samples = mutations(stream.getvalue())
            handler = importlib.import_module(package + '.raster').load_native
            def load_image(sample):
                path.write_bytes(sample)
                return handler(path)
            handlers = [load_image]
        elif family == 'svg':
            raw = b'<svg width="10mm" height="10mm" viewBox="0 0 10 10"><polygon points="0,0 10,0 10,10"/></svg>'
            samples = mutations(raw)
            entity = '<!DOCTYPE svg [<!ENTITY example "safe">]><svg><text>&example;</text></svg>'
            samples.extend([entity.encode(), entity.encode('utf-16le'),
                            ('<svg>' + '<g>' * 65 + '</g>' * 65 + '</svg>').encode(),
                            b'<?xml-stylesheet href="https://invalid.example/a"?><svg/>', b'\xff'])
            preflight = importlib.import_module(package + '.svg_validator').validate
            optimize = importlib.import_module(package + '.vector_tools').optimize_svg
            def check_svg(sample):
                path.write_bytes(sample)
                return preflight(path)
            handlers = [check_svg, lambda sample: optimize(sample.decode('utf-8'))]
        elif family == 'font':
            from font_fixture import synthetic_font
            synthetic_font(path)
            samples = mutations(path.read_bytes())
            inspector = importlib.import_module(package + '.font_preflight').inspect_font
            def inspect_sample(sample):
                path.write_bytes(sample)
                return inspector(path, 'Aída Ñ🙂')
            handlers = [inspect_sample]
        else:
            samples = mutations(b'{"schema_version":1,"deliverable":"review"}')
            samples.extend([('[' * depth + '0' + ']' * depth).encode() for depth in (64, 65, 1000)])
            samples.extend([b'{"x":NaN}', b'{"x":1e999}', b'{"x":1,"x":2}', b'\xff'])
            evaluation = importlib.import_module(package + '.design_evaluation')
            orchestrator = importlib.import_module(package + '.orchestrator')
            workflow = importlib.import_module(package + '.design_workflow')
            def load_evaluation(sample):
                path.write_bytes(sample)
                return evaluation.load(path)
            def load_orchestration(sample):
                path.write_bytes(sample)
                return orchestrator.load(path)
            handlers = [load_evaluation, load_orchestration,
                        lambda sample: workflow.validate_job(common.parse_json(sample.decode('utf-8'), object_pairs_hook=workflow.strict_object))]
        for sample in samples:
            if len(sample) > 65536:
                raise ValueError('Corpus sample exceeds its 64 KiB test budget')
            for check in handlers:
                try:
                    check(sample)
                    accepted += 1
                except (ValueError, OSError):
                    rejected += 1
    return {'family': family, 'cases': accepted + rejected, 'accepted': accepted,
            'rejected': rejected, 'address_space_limit_bytes': address_limit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', choices=FAMILIES)
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker, args.installed)))
        return 0
    reports = []
    for family in FAMILIES:
        command = [sys.executable, str(Path(__file__).resolve()), '--worker', family]
        if args.installed:
            command.append('--installed')
        try:
            result = subprocess.run(command, cwd=tempfile.gettempdir(), capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            print(json.dumps({'status': 'FAIL', 'family': family, 'reason': 'worker timeout'}))
            return 1
        if result.returncode:
            print(json.dumps({'status': 'FAIL', 'family': family, 'returncode': result.returncode,
                              'error': result.stderr[-2000:]}))
            return 1
        reports.append(json.loads(result.stdout))
    print(json.dumps({'status': 'PASS', 'cases': sum(report['cases'] for report in reports), 'families': reports}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
