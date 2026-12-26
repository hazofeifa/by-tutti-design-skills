import json
import subprocess
import sys
from io import BytesIO
from PIL import Image
import tempfile
import unittest
from pathlib import Path
from PIL import ImageCms
from tools.color_management import profile_bytes
from tools.svg_validator import validate
from tools.vector_tools import optimize_svg
from tools.common import parse_json
from tools.raster import load_native


class MalformedInputRegressionTests(unittest.TestCase):
    def test_partial_icc_tag_overlap_is_rejected(self):
        raw = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
        start = int.from_bytes(raw[136:140], 'big')
        raw[148:152] = (start + 4).to_bytes(4, 'big')
        with self.assertRaises(ValueError):
            profile_bytes(bytes(raw))

    def test_overflowed_svg_ratios_still_require_review(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'overflow.svg'
            path.write_text('<svg width="1mm" height="1e-310mm" viewBox="0 0 2 1e-310"/>')
            report = validate(path)
            self.assertEqual(report['status'], 'REVIEW')
            self.assertIn('aspect_ratio_mismatch', {item['code'] for item in report['findings']})
    def test_isolated_corpus_workers_complete(self):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'check_malformed_inputs.py'
        completed = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=90)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        report = json.loads(completed.stdout)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual({family['family'] for family in report['families']}, {'icc', 'png', 'tiff', 'svg', 'json'})
        self.assertGreaterEqual(report['cases'], 500)
    def test_missing_tiff_frame_dimensions_are_controlled(self):
        stream = BytesIO()
        Image.new('RGB', (4, 4), 'red').save(stream, format='TIFF')
        raw = bytearray(stream.getvalue())
        first = int.from_bytes(raw[4:8], 'little')
        count = int.from_bytes(raw[first:first + 2], 'little')
        next_pointer = first + 2 + count * 12
        raw[next_pointer:next_pointer + 4] = (len(raw) - 6).to_bytes(4, 'little')
        raw[-6:] = bytes(6)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.tiff'
            path.write_bytes(raw)
            with self.assertRaises((ValueError, OSError)):
                load_native(path)
    def test_extreme_ppi_is_rejected_without_output(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'in.png', Path(directory) / 'out.png'
            Image.new('RGB', (1, 1), 'red').save(source)
            for width in ('1e-310', '1e300'):
                completed = subprocess.run([sys.executable, '-m', 'tools.image_restoration', str(source), str(output), '--width-cm', width], capture_output=True, text=True, timeout=5)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertNotIn('Traceback', completed.stderr)
                self.assertFalse(output.exists())

    def test_json_nesting_and_nonfinite_values(self):
        for value in ('[' * 1000 + '0' + ']' * 1000, '{"value":NaN}', '{"value":1e999}'):
            with self.assertRaises(ValueError):
                parse_json(value)
        quoted = json.dumps({'text': '[{' * 1000 + '\\"' + '}]' * 1000})
        self.assertEqual(parse_json(quoted)['text'], json.loads(quoted)['text'])

    def test_json_cli_reports_controlled_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'deep.json'
            path.write_text('[' * 2000 + '0' + ']' * 2000)
            completed = subprocess.run([sys.executable, '-m', 'tools.design_workflow', str(path)], capture_output=True, text=True, timeout=5)
            self.assertEqual(completed.returncode, 2)
            self.assertNotIn('Traceback', completed.stderr)

    def test_tiny_dimensions_retain_scale_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'tiny.svg'
            path.write_text('<svg width="1e-20mm" height="1mm" viewBox="0 0 1 1"/>')
            report = validate(path)
            self.assertGreater(report['physical_size_mm'][0], 0)
            self.assertEqual(report['status'], 'REVIEW')
            self.assertIn('aspect_ratio_mismatch', {item['code'] for item in report['findings']})
    def test_nul_encoded_dtd_is_rejected_by_both_svg_entries(self):
        text = '<!DOCTYPE svg [<!ENTITY sample "safe">]><svg xmlns="http://www.w3.org/2000/svg"><text>&sample;</text></svg>'
        disguised = text.encode('utf-16le').decode('utf-8')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'disguised.svg'
            path.write_text(disguised, encoding='utf-8')
            for function in (lambda: optimize_svg(disguised), lambda: validate(path)):
                with self.assertRaises(ValueError):
                    function()

    def test_declared_icc_length_and_tag_bounds(self):
        original = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        mutations = []
        for size in (1, len(original) - 1, len(original) + 1, 0xffffffff):
            raw = bytearray(original)
            raw[:4] = size.to_bytes(4, 'big')
            mutations.append(bytes(raw))
        raw = bytearray(original)
        raw[136:140] = (len(raw) + 1).to_bytes(4, 'big')
        mutations.append(bytes(raw))
        raw = bytearray(original)
        raw[128:132] = (0xffffffff).to_bytes(4, 'big')
        mutations.append(bytes(raw))
        for raw in mutations:
            with self.subTest(header=raw[:4]), self.assertRaises(ValueError):
                profile_bytes(raw)

    def test_svg_preflight_is_bounded_too(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'deep.svg'
            path.write_text('<svg>' + '<g>' * 65 + '</g>' * 65 + '</svg>')
            with self.assertRaises(ValueError):
                validate(path)

    def test_stylesheet_processing_instruction_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stylesheet.svg'
            path.write_text('<?xml-stylesheet href="https://invalid.example/style.css"?><svg/>')
            with self.assertRaises(ValueError):
                validate(path)
