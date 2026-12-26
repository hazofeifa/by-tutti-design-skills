import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class PublicDemoTests(unittest.TestCase):
    def test_demos_run_and_existing_outputs_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'new-demos'
            command = [sys.executable, str(ROOT / 'scripts/run_public_demos.py'), str(output)]
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)['demos'], 3)
            checks = json.loads((output / 'checks.json').read_text())
            self.assertFalse(checks['production_approved'])
            original = (output / 'source.png').read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual((output / 'source.png').read_bytes(), original)
            with Image.open(ROOT / 'examples/demos/assets/restored.png') as image:
                self.assertEqual(image.getpixel((92, 64)), (255, 255, 255, 255))
                self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_bilingual_onboarding_links_resolve(self):
        paths = ['README.md', 'README.es.md', 'docs/quickstart.md', 'docs/quickstart.es.md',
                 'examples/demos/README.md', 'examples/demos/README.es.md']
        for name in paths:
            path = ROOT / name
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if '://' in link or link.startswith('#'):
                    continue
                self.assertTrue((path.parent / link.split('#', 1)[0]).exists(), (name, link))
