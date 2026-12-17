import json
import re
from unittest.mock import patch
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image, ImageDraw
from tools.vector_tools import trace, optimize_svg, simplify


class VectorTests(unittest.TestCase):
    def test_exhaustive_three_by_three_area(self):
        for bits in range(1, 512):
            image = Image.new('L', (3, 3), 255)
            for index in range(9):
                if bits & (1 << index):
                    image.putpixel((index % 3, index // 3), 0)
            root, _ = trace(image, width_mm=3)
            area_twice = 0
            polygons = []
            for contour in list(root)[0].get('d').split('Z'):
                values = list(map(int, re.findall(r'\d+', contour)))
                points = list(zip(values[::2], values[1::2]))
                if points:
                    polygons.append(points)
                    for start, end in zip(points, points[1:] + points[:1]):
                        area_twice += start[0] * end[1] - start[1] * end[0]
            self.assertEqual(area_twice, 2 * bits.bit_count(), bits)
            for index in range(9):
                horizontal, vertical = index % 3 + 0.5, index // 3 + 0.5
                crossings = 0
                for points in polygons:
                    for start, end in zip(points, points[1:] + points[:1]):
                        if (start[1] > vertical) != (end[1] > vertical):
                            intersection = start[0] + (vertical - start[1]) * (end[0] - start[0]) / (end[1] - start[1])
                            crossings += intersection > horizontal
                self.assertEqual(bool(crossings % 2), bool(bits & (1 << index)), (bits, index))

    def test_bounds_and_decimal_precision(self):
        with self.assertRaises(ValueError):
            optimize_svg('<svg>' + '<g>' * 65 + '</g>' * 65 + '</svg>')
        with patch('tools.vector_tools.MAX_EDGES', 3), self.assertRaises(ValueError):
            trace(Image.new('RGB', (1, 1), 'black'), width_mm=1)
        with patch('tools.vector_tools.MAX_TRACE_PIXELS', 3), self.assertRaises(ValueError):
            trace(Image.new('RGB', (2, 2), 'black'), width_mm=1)
        for points in ('0 0 1e999 0 1 1', '0 0 1e-999 0 1 1'):
            with self.assertRaises(ValueError):
                optimize_svg('<svg><polygon points="' + points + '"/></svg>')
        root, report = optimize_svg('<svg><polyline points="0,0 0.00000000000000000001,0 1,0"/></svg>')
        self.assertEqual(report['removed_vertices'], 1)
        self.assertEqual(list(root)[0].get('points'), '0,0 1,0')

    def test_polygon_keeps_dash_origin_and_duplicate_shapes(self):
        polygon = '<polygon points="1,0 2,0 2,2 0,2 0,0" stroke-dasharray="1 2"/>'
        root, _ = optimize_svg('<svg>' + polygon + polygon + '</svg>')
        self.assertEqual(len(list(root)), 2)
        self.assertTrue(list(root)[0].get('points').startswith('1,0'))

    def test_rectangle_scale_and_original(self):
        image = Image.new('RGBA', (8, 4), 'black')
        original = image.tobytes()
        root, report = trace(image, width_mm=80)
        self.assertEqual((root.get('width'), root.get('height')), ('80mm', '40mm'))
        self.assertEqual(report['contours'], 1)
        self.assertEqual(report['vertices'], 4)
        self.assertEqual(image.tobytes(), original)
        self.assertFalse(report['production_approved'])

    def test_holes_and_disconnected_cells(self):
        image = Image.new('RGBA', (7, 7), 'white')
        draw = ImageDraw.Draw(image)
        draw.rectangle((1, 1, 5, 5), fill='black')
        draw.rectangle((2, 2, 4, 4), fill='white')
        root, report = trace(image, width_mm=7)
        self.assertEqual(report['contours'], 2)
        path = list(root)[0]
        self.assertEqual(path.get('fill-rule'), 'evenodd')
        self.assertEqual(path.get('d').count('Z'), 2)
        image = Image.new('RGBA', (2, 2), 'white')
        image.putpixel((0, 0), (0, 0, 0, 255))
        image.putpixel((1, 1), (0, 0, 0, 255))
        self.assertEqual(trace(image, width_mm=2)[1]['contours'], 2)

    def test_alpha_and_threshold(self):
        image = Image.new('RGBA', (3, 1), (0, 0, 0, 0))
        image.putpixel((1, 0), (255, 255, 255, 255))
        self.assertEqual(trace(image, width_mm=3, mode='alpha')[1]['selected_pixels'], 1)
        with self.assertRaises(ValueError):
            trace(image, width_mm=3)
        for options in ({'width_mm': 0}, {'width_mm': 'NaN'}, {'threshold': -1}, {'mode': 'color'}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                trace(image, **{'width_mm': 3, **options})

    def test_simplify_exact_geometry(self):
        self.assertEqual(simplify([(0, 0), (1, 0), (2, 0), (2, 2), (0, 2)], True), [(0, 0), (2, 0), (2, 2), (0, 2)])
        self.assertEqual(simplify([(0, 0), (2, 0), (1, 0)], False), [(0, 0), (2, 0), (1, 0)])

    def test_optimizer_preserves_curves_and_attributes(self):
        raw = '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10"><g transform="scale(2)"><polygon id="cut" fill="none" stroke="red" points="0,0 1,0 2,0 2,2 0,2"/><path d="M0 0 C1 2 3 4 5 6"/></g></svg>'
        root, report = optimize_svg(raw)
        group = list(root)[0]
        self.assertEqual(group.get('transform'), 'scale(2)')
        self.assertEqual(list(group)[0].get('points'), '0,0 2,0 2,2 0,2')
        self.assertEqual(list(group)[0].get('stroke'), 'red')
        self.assertEqual(list(group)[1].get('d'), 'M0 0 C1 2 3 4 5 6')
        self.assertEqual(report['removed_vertices'], 1)
        self.assertEqual(optimize_svg(ET.tostring(root, encoding='unicode'))[1]['removed_vertices'], 0)

    def test_reject_active_or_malformed_svg(self):
        for body in ('<script/>', '<image href="https://example.com/a"/>', '<path onclick="x()"/>', '<style/>', '<g style="fill:red"/>', '<path fill="url(#a)"/>', '<use href="#a"/>', '<polygon points="0 0 1"/>', '<polygon points="0 0 NaN 1 2 3"/>', '<polygon points="0,,0 1,0 1,1"/>', '<polygon points="0.1.2 1,0 1,1"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                optimize_svg('<svg>' + body + '</svg>')
        for raw in ('<!DOCTYPE svg><svg/>', '<?xml-stylesheet href="x"?><svg/>', '<html/>', '<svg><g></svg>'):
            with self.assertRaises(ValueError):
                optimize_svg(raw)

    def test_cli_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.png'
            vector = Path(directory) / 'vector.svg'
            optimized = Path(directory) / 'optimized.svg'
            Image.new('RGB', (4, 4), 'black').save(source)
            command = [sys.executable, '-m', 'tools.distribution']
            for args in (['vectorize', str(source), str(vector), '--width-mm', '20'], ['svg-optimize', str(vector), str(optimized)]):
                result = subprocess.run(command + args, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(json.loads(result.stdout)['production_approved'])
            original = vector.read_bytes()
            failed = subprocess.run(command + ['svg-optimize', str(vector), str(vector)], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(vector.read_bytes(), original)
