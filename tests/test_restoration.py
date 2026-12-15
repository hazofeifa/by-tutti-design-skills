import tempfile
import unittest
import subprocess
import sys
import json
from pathlib import Path
from PIL import Image, ImageDraw
from tools.image_restoration import restore


class RestorationTests(unittest.TestCase):
    def test_cli_preserves_source_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.png'
            output = Path(directory) / 'output.png'
            Image.new('RGB', (5, 5), 'red').save(source)
            original = source.read_bytes()
            command = [sys.executable, '-m', 'tools.distribution', 'restore', str(source)]
            completed = subprocess.run(command + [str(output), '--width-cm', '2.54'], capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)['effective_source_ppi'], 5)
            exported = output.read_bytes()
            for target in (source, output):
                failed = subprocess.run(command + [str(target)], capture_output=True, text=True)
                self.assertEqual(failed.returncode, 2)
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(output.read_bytes(), exported)

    def test_diagonal_white_is_not_connected(self):
        image = Image.new('RGBA', (3, 3), 'black')
        image.putpixel((0, 0), (255, 255, 255, 255))
        image.putpixel((1, 1), (255, 255, 255, 255))
        result, _ = restore(image, remove_background=True)
        self.assertEqual(result.getpixel((1, 1))[3], 255)

    def test_protection_retains_border_connected_white(self):
        image = Image.new('RGBA', (4, 4), 'white')
        mask = Image.new('L', image.size)
        mask.putpixel((0, 0), 255)
        result, _ = restore(image, remove_background=True, protection=mask)
        self.assertEqual(result.getpixel((0, 0))[3], 255)
        self.assertEqual(result.getpixel((3, 3))[3], 0)

    def test_connected_background_and_internal_white(self):
        image = Image.new('RGBA', (9, 9), 'white')
        ImageDraw.Draw(image).rectangle((2, 2, 6, 6), outline='black')
        result, report = restore(image, remove_background=True)
        self.assertEqual(result.getpixel((0, 0))[3], 0)
        self.assertEqual(result.getpixel((4, 4)), (255, 255, 255, 255))
        self.assertEqual(image.getpixel((0, 0))[3], 255)
        self.assertGreater(report['removed_background_pixels'], 0)

    def test_protection_crop_and_effective_ppi(self):
        image = Image.new('RGBA', (10, 10))
        ImageDraw.Draw(image).rectangle((2, 2, 7, 7), fill='red')
        result, report = restore(image, crop=True, width_px=12, width_cm=2.54)
        self.assertEqual(result.size, (12, 12))
        self.assertEqual(report['effective_source_ppi'], 6)
        self.assertEqual(report['output_ppi'], 12)
        mask = Image.new('L', image.size, 255)
        protected, _ = restore(image, remove_background=True, protection=mask)
        self.assertEqual(protected.tobytes(), image.tobytes())

    def test_invalid_and_empty(self):
        image = Image.new('RGBA', (4, 4))
        for options in ({'width_px': 0}, {'width_cm': float('nan')},
                        {'tolerance': 256}, {'halo_radius': -1},
                        {'protection': Image.new('L', (1, 1))}, {'crop': True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                restore(image, **options)

    def test_halo_is_bounded_and_protected(self):
        image = Image.new('RGBA', (7, 7))
        ImageDraw.Draw(image).rectangle((1, 1, 5, 5), fill='white')
        image.putpixel((3, 3), (10, 20, 30, 128))
        mask = Image.new('L', image.size)
        mask.putpixel((1, 1), 255)
        result, _ = restore(image, halo_radius=1, halo_strength=0.5, protection=mask)
        self.assertEqual(result.getpixel((1, 1)), image.getpixel((1, 1)))
        self.assertEqual(result.getpixel((3, 3)), image.getpixel((3, 3)))
        self.assertEqual(result.getpixel((2, 1))[3], 128)
