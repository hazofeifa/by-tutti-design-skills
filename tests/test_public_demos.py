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
    def test_pass_keeps_per_file_human_reviews_and_prototype_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'review-demos'
            completed = subprocess.run(
                [sys.executable, str(ROOT / 'scripts/run_public_demos.py'), str(output)],
                cwd=ROOT, capture_output=True, text=True, check=True)
            console = json.loads(completed.stdout)
            self.assertEqual(console.pop('output'), str(output.resolve()))
            saved = json.loads((output / 'checks.json').read_text(encoding='utf-8'))
            self.assertEqual(console, saved)
            self.assertEqual(saved, json.loads(
                (ROOT / 'examples/demos/assets/checks.json').read_text(encoding='utf-8')))
            self.assertEqual(saved['status'], 'PASS')
            self.assertEqual(saved['human_review'], 'PENDING')
            self.assertEqual(saved['physical_evidence'], 'PENDING')
            self.assertFalse(saved['production_approved'])
            results = {result['file']: result for result in saved['results']}
            self.assertEqual(set(results), {'restored.png', 'contour.svg', 'tray.svg'})
            for filename, result in results.items():
                with self.subTest(file=filename):
                    self.assertTrue((output / filename).is_file())
                    self.assertEqual(result['status'], 'PASS')
                    self.assertEqual(result['human_review'], 'PENDING')
                    self.assertEqual(result['physical_evidence'], 'PENDING')
                    self.assertFalse(result['production_approved'])
                    self.assertFalse(result['tool_report']['production_approved'])
                    self.assertTrue(result['checks'])
                    self.assertEqual(len(result['pending_human_checks']), 2)
            self.assertIn('PPI', results['restored.png']['pending_human_checks'][1])
            self.assertIn('60 x 45 mm', results['contour.svg']['pending_human_checks'][0])
            tray = results['tray.svg']
            self.assertEqual(tray['tool_report']['status'], 'PROTOTYPE_REQUIRED')
            self.assertIn('cut versus score', tray['pending_human_checks'][0])
            self.assertIn('physical prototype', tray['pending_human_checks'][1])
            self.assertIn('intended cardstock', tray['pending_human_checks'][1])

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
