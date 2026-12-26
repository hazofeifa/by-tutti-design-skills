import struct
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.color_management import profile_bytes, inspect_color
from tools.design_workflow import run


class DestinationTests(unittest.TestCase):
    def test_changed_destination_blocks_readonly_recheck(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            Image.new('RGB', (2, 2), 'red').save(base / 'source.png')
            profile = profile_bytes('sRGB')[1]
            (base / 'target.icc').write_bytes(profile)
            job = {'schema_version': 1, 'deliverable': 'raster', 'operations': [
                {'engine': 'color', 'input': 'source.png', 'output': 'out.png',
                 'options': {'source_profile': 'sRGB', 'destination': 'target.icc'}}]}
            self.assertEqual(run(job, base, execute=True, process=True)['status'], 'REVIEW_REQUIRED')
            original = (base / 'out.png').read_bytes()
            self.assertEqual(run(job, base, execute=True)['status'], 'REVIEW_REQUIRED')
            modified = bytearray(profile)
            modified[24:36] = struct.pack('>6H', 2000, 1, 1, 0, 0, 0)
            (base / 'target.icc').write_bytes(modified)
            report = run(job, base, execute=True)
            self.assertEqual(report['status'], 'BLOCKED')
            self.assertTrue(any(check['id'] == 'color_profile' and check['status'] == 'FAIL' for check in report['checks']))
            self.assertEqual((base / 'out.png').read_bytes(), original)

    def test_builtin_ignores_creation_time_but_not_profile_content(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Image.new('RGB', (2, 2), 'red')
            raw = bytearray(profile_bytes('sRGB')[1])
            raw[24:36] = struct.pack('>6H', 2000, 1, 1, 0, 0, 0)
            path = Path(directory) / 'source.png'
            image.save(path, icc_profile=bytes(raw))
            self.assertTrue(inspect_color(path, destination='sRGB')['destination_matches'])
            self.assertFalse(inspect_color(path, destination='LAB')['destination_matches'])
