import tempfile
import unittest
from unittest.mock import patch
import install
from pathlib import Path
from PIL import Image, ImageCms
from tools.svg_validator import validate
from tools.raster import load_rgba
from tools.local_processing import validate_operations


class AuditRegressionTests(unittest.TestCase):
    def test_unsupported_python_is_rejected_before_environment_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / 'new-environment'
            with patch('install.sys.version_info', (3, 10, 99)), self.assertRaises(ValueError):
                install.install(destination)
            self.assertFalse(destination.exists())
    def test_foreign_namespace_path_is_not_cut_geometry(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'foreign.svg'
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" xmlns:x="urn:foreign" width="10mm" height="10mm" viewBox="0 0 10 10"><x:path d="M0 0L10 0L10 10Z"/></svg>')
            report = validate(path)
            self.assertEqual(report['status'], 'REVIEW')
            self.assertNotIn('path', report['element_counts'])
            self.assertIn('foreign_namespace', {item['code'] for item in report['findings']})

    def test_tagged_cmyk_cannot_silently_become_rgba(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cmyk.tif'
            profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
            Image.new('CMYK', (2, 2), (0, 255, 255, 0)).save(path, icc_profile=profile)
            with self.assertRaises(ValueError):
                load_rgba(path)

    def test_declared_empty_protection_mask_is_invalid(self):
        with self.assertRaises(ValueError):
            validate_operations([{'engine': 'restore', 'input': 'a.png', 'output': 'b.png', 'options': {'protect_mask': ''}}])
