import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools.packaging import tray
from tools.design_workflow import run, validate_job
from tools.orchestrator import artifact_paths


class PackagingTests(unittest.TestCase):
    def test_outline_area_nonintersection_and_sheet_bounds(self):
        def orientation(first, second, third):
            return (second[0] - first[0]) * (third[1] - first[1]) - (second[1] - first[1]) * (third[0] - first[0])
        for width, depth, height, tab in ((100, 60, 30, 15), (10, 10, 1, 1), (7.25, 15.5, 5, 5),
                                         (1000, 1000, 1000, 400), (1, 3, 1, 1), (200, 80, 20, 10)):
            root, report = tray(width_mm=width, depth_mm=depth, height_mm=height, tab_mm=tab)
            values = list(map(float, re.findall(r'[0-9.]+', list(list(root)[0])[0].get('d'))))
            points = list(zip(values[::2], values[1::2]))
            edges = list(zip(points, points[1:] + points[:1]))
            area = sum(start[0] * end[1] - start[1] * end[0] for start, end in edges) / 2
            expected = width * depth + 2 * height * (width + depth) + 4 * tab * (height - min(tab / 3, height / 4))
            self.assertAlmostEqual(area, expected, places=6)
            sheet_width, sheet_height = map(float, report['sheet_size_mm'])
            self.assertTrue(all(5 <= horizontal <= sheet_width - 5 and 5 <= vertical <= sheet_height - 5 for horizontal, vertical in points))
            self.assertEqual(len(points), len(set(points)))
            for index, (start, end) in enumerate(edges):
                for other_start, other_end in edges[index + 1:]:
                    if {start, end} & {other_start, other_end}:
                        continue
                    self.assertFalse(orientation(start, end, other_start) * orientation(start, end, other_end) < 0 and
                                     orientation(other_start, other_end, start) * orientation(other_start, other_end, end) < 0)

    def test_fold_locations_and_lengths(self):
        root, _ = tray(width_mm=100, depth_mm=60, height_mm=30, tab_mm=15)
        folds = [{key: float(value) for key, value in element.attrib.items() if key != 'id'} for element in list(list(root)[1])]
        self.assertEqual(folds[0], dict(x1=35, y1=35, x2=135, y2=35))
        self.assertEqual(folds[1], dict(x1=135, y1=35, x2=135, y2=95))
        self.assertEqual(sorted(abs(fold['x2'] - fold['x1']) + abs(fold['y2'] - fold['y1']) for fold in folds), [30, 30, 30, 30, 60, 60, 100, 100])

    def test_dimensions_layers_and_closed_cut(self):
        root, report = tray(width_mm=100, depth_mm=60, height_mm=30, tab_mm=15)
        self.assertEqual(root.get('width'), '170mm')
        self.assertEqual(root.get('height'), '130mm')
        self.assertEqual(root.get('viewBox'), '0 0 170 130')
        cut, fold = list(root)
        self.assertEqual((cut.get('id'), fold.get('id')), ('cut', 'fold'))
        self.assertEqual(len(list(cut)), 1)
        self.assertTrue(list(cut)[0].get('d').endswith(' Z'))
        self.assertEqual(len(list(fold)), 8)
        self.assertEqual(report['nominal_base_mm'], [100, 60])
        self.assertEqual(report['tab_separation_mm'], 30)
        self.assertFalse(report['production_approved'])

    def test_parameter_bounds(self):
        defaults = dict(width_mm=100, depth_mm=60, height_mm=30, tab_mm=15)
        for changes in ({'width_mm': 0}, {'depth_mm': 'NaN'}, {'height_mm': True},
                        {'tab_mm': 31}, {'depth_mm': 30}, {'margin_mm': -1},
                        {'clearance_mm': 0}, {'width_mm': 1001}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                tray(**{**defaults, **changes})

    def test_coordinator_and_no_invented_source(self):
        with tempfile.TemporaryDirectory() as directory:
            job = {'schema_version': 1, 'deliverable': 'vector', 'operations': [
                {'engine': 'packaging', 'output': 'tray.svg', 'options': {
                    'width_mm': 100, 'depth_mm': 60, 'height_mm': 30, 'tab_mm': 15}},
                {'engine': 'svg-optimize', 'input': 'tray.svg', 'output': 'final.svg'}]}
            self.assertEqual(run(job, directory)['status'], 'PLAN_ONLY')
            self.assertFalse((Path(directory) / 'tray.svg').exists())
            report = run(job, directory, execute=True, process=True)
            self.assertEqual(len(report['processing']), 2)
            self.assertEqual(report['status'], 'REVIEW_REQUIRED')
            self.assertNotEqual(report['status'], 'BLOCKED')
            self.assertTrue(any(skill['name'] == 'bytutti-packaging' for skill in report['skills']))
            self.assertNotIn('operations.0.input', artifact_paths(job))
            self.assertEqual(artifact_paths(job)['operations.0.output'], 'tray.svg')
            self.assertEqual(run(job, directory, execute=True)['status'], 'REVIEW_REQUIRED')

    def test_invalid_packaging_operations(self):
        options = dict(width_mm=100, depth_mm=60, height_mm=30, tab_mm=15)
        for operation in (
            {'engine': 'packaging', 'input': 'unused.svg', 'output': 'tray.svg', 'options': options},
            {'engine': 'packaging', 'output': 'tray.svg', 'options': {}},
            {'engine': 'packaging', 'output': 'tray.svg', 'options': []},
            {'engine': 'packaging', 'output': 'tray.svg', 'options': {**options, 'tab_mm': True}}):
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                validate_job({'schema_version': 1, 'deliverable': 'vector', 'operations': [operation]})
        with self.assertRaises(ValueError):
            validate_job({'schema_version': 1, 'deliverable': 'vector', 'operations': [
                {'engine': 'svg-optimize', 'input': 'a.svg', 'output': 'b.svg'},
                {'engine': 'packaging', 'output': 'tray.svg', 'options': options}]})

    def test_cli_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'tray.svg'
            command = [sys.executable, '-m', 'tools.distribution', 'packaging', str(output),
                       '--width-mm', '100', '--depth-mm', '60', '--height-mm', '30', '--tab-mm', '15']
            completed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertFalse(json.loads(completed.stdout)['production_approved'])
            original = output.read_bytes()
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
            self.assertEqual(output.read_bytes(), original)
