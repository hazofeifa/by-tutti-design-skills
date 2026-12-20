import tempfile
import unittest
import json
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageCms
from tools.color_management import inspect_color, transform, save_color, profile_bytes
from tools.design_workflow import run
from tools.orchestrator import artifact_manifest


class ColorTests(unittest.TestCase):
    def test_coordinator_profile_binding_and_recheck(self):
        profile = self.base / 'source.icc'
        profile.write_bytes(profile_bytes('sRGB')[1])
        job = {'schema_version': 1, 'deliverable': 'raster', 'operations': [
            {'engine': 'color', 'input': 'source.png', 'output': 'converted.png',
             'options': {'destination': 'sRGB', 'source_profile': 'source.icc'}}]}
        self.assertEqual(run(job, self.base)['status'], 'PLAN_ONLY')
        self.assertFalse((self.base / 'converted.png').exists())
        for process in (True, False):
            report = run(job, self.base, execute=True, process=process)
            self.assertEqual(report['status'], 'REVIEW_REQUIRED')
            self.assertTrue(any(check['id'] == 'color_profile' and check['status'] == 'PASS' for check in report['checks']))
        before = artifact_manifest(job, self.base)
        profile.write_bytes(b'changed')
        self.assertNotEqual(before, artifact_manifest(job, self.base))

    def test_lab_pipeline_is_native_and_cannot_feed_rgba_unchecked(self):
        Image.new('RGB', (4, 4), 'red').save(self.source)
        job = {'schema_version': 1, 'deliverable': 'raster', 'operations': [
            {'engine': 'color', 'input': 'source.png', 'output': 'lab.tif',
             'options': {'destination': 'LAB', 'source_profile': 'sRGB'}}]}
        report = run(job, self.base, execute=True, process=True)
        self.assertEqual(report['status'], 'REVIEW_REQUIRED')
        self.assertEqual(inspect_color(self.base / 'lab.tif')['mode'], 'LAB')
        (self.base / 'lab.tif').unlink()
        job['operations'].append({'engine': 'restore', 'input': 'lab.tif', 'output': 'bad.png'})
        report = run(job, self.base, execute=True, process=True)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertFalse((self.base / 'lab.tif').exists())

    def test_profile_path_escape_and_oversize(self):
        job = {'schema_version': 1, 'deliverable': 'raster', 'operations': [
            {'engine': 'color', 'input': 'source.png', 'output': 'bad.png',
             'options': {'destination': '../outside.icc', 'source_profile': 'sRGB'}}]}
        self.assertEqual(run(job, self.base, execute=True, process=True)['status'], 'BLOCKED')
        self.assertFalse((self.base / 'bad.png').exists())
        with self.assertRaises(ValueError):
            profile_bytes(b'x' * 4_000_001)

    def test_cli_and_dpi_preservation(self):
        Image.new('RGB', (4, 4), 'red').save(self.source, dpi=(300, 300))
        output = self.base / 'assigned.png'
        completed = subprocess.run([sys.executable, '-m', 'tools.distribution', 'color', 'assign',
                                    str(self.source), str(output), '--destination', 'sRGB'], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)['status'], 'ASSIGNED')
        with Image.open(output) as image:
            self.assertAlmostEqual(image.info['dpi'][0], 300, places=1)

    def test_all_intents_black_point_and_multiframe(self):
        for intent in range(4):
            image, _ = transform(self.source, destination='sRGB', source_profile='sRGB', intent=intent, black_point=True)
            self.assertEqual(image.getpixel((0, 0))[3], 128)
        path = self.base / 'frames.tif'
        Image.new('RGB', (4, 4), 'red').save(path, save_all=True, append_images=[Image.new('RGB', (4, 4), 'blue')])
        with self.assertRaises(ValueError):
            transform(path, action='assign', destination='sRGB')
        image, _ = transform(path, action='assign', destination='sRGB', first_frame=True)
        self.assertEqual(image.getpixel((0, 0)), (255, 0, 0))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / 'source.png'
        image = Image.new('RGBA', (4, 4), (255, 0, 0, 128))
        image.save(self.source)

    def test_assign_preserves_pixels_and_embeds_profile(self):
        image, report = transform(self.source, action='assign', destination='sRGB')
        with Image.open(self.source) as original:
            self.assertEqual(image.tobytes(), original.tobytes())
        self.assertFalse(report['pixels_transformed'])
        output = self.base / 'assigned.png'
        save_color(image, output)
        self.assertEqual(inspect_color(output)['profile']['color_space'], 'RGB')
        self.assertFalse(report['production_approved'])

    def test_convert_preserves_alpha_and_refuses_unprofiled_guess(self):
        with self.assertRaises(ValueError):
            transform(self.source, destination='sRGB')
        image, report = transform(self.source, destination='sRGB', source_profile='sRGB')
        self.assertEqual(image.getchannel('A').getextrema(), (128, 128))
        self.assertEqual(image.getpixel((0, 0))[:3], (255, 0, 0))
        self.assertTrue(report['pixels_transformed'])

    def test_real_lab_conversion_and_roundtrip(self):
        source = self.base / 'rgb.png'
        Image.new('RGB', (1, 1), (255, 0, 0)).save(source)
        image, _ = transform(source, destination='LAB', source_profile='sRGB')
        self.assertEqual(image.mode, 'LAB')
        for actual, expected in zip(image.getpixel((0, 0)), (138, 209, 198)):
            self.assertLessEqual(abs(actual - expected), 1)
        output = self.base / 'lab.tif'
        save_color(image, output)
        converted, _ = transform(output, destination='sRGB')
        self.assertGreater(converted.getpixel((0, 0))[0], 245)
        with self.assertRaises(ValueError):
            save_color(image, self.base / 'lab.png')

    def test_conflict_mode_and_alpha_loss_rejected(self):
        assigned, _ = transform(self.source, action='assign', destination='sRGB')
        path = self.base / 'assigned.png'
        save_color(assigned, path)
        with self.assertRaises(ValueError):
            transform(path, destination='sRGB', source_profile='sRGB')
        with self.assertRaises(ValueError):
            transform(self.source, action='assign', destination='LAB')
        with self.assertRaises(ValueError):
            transform(self.source, destination='LAB', source_profile='sRGB')

    def test_invalid_profiles_and_intent(self):
        path = self.base / 'invalid.icc'
        path.write_bytes(b'invalid')
        for destination in (str(path), ''):
            with self.assertRaises(ValueError):
                transform(self.source, destination=destination, source_profile='sRGB')
        with self.assertRaises(ValueError):
            transform(self.source, destination='sRGB', source_profile='sRGB', intent=4)
        bad = self.base / 'bad-embedded.png'
        Image.new('RGB', (1, 1), 'red').save(bad, icc_profile=b'invalid')
        with self.assertRaises(ValueError):
            inspect_color(bad)
        gray = self.base / 'gray.png'
        Image.new('L', (1, 1), 128).save(gray)
        with self.assertRaises(ValueError):
            transform(gray, destination='sRGB', source_profile='sRGB')

    def test_no_overwrite_and_orientation(self):
        image, _ = transform(self.source, action='assign', destination='sRGB')
        original = self.source.read_bytes()
        with self.assertRaises(FileExistsError):
            save_color(image, self.source)
        self.assertEqual(original, self.source.read_bytes())
        rotated = self.base / 'rotated.png'
        exif = Image.Exif()
        exif[274] = 6
        image.save(rotated, exif=exif)
        with self.assertRaises(ValueError):
            transform(rotated, destination='sRGB')
