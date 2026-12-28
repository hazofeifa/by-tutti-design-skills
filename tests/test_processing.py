import tempfile
import unittest
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from tools.design_workflow import run, validate_job
from tools.orchestrator import artifact_manifest


class ProcessingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        image = Image.new('RGBA', (8, 8), 'white')
        ImageDraw.Draw(image).rectangle((2, 2, 5, 5), fill='black')
        image.save(self.base / 'source.png')
        self.job = {'schema_version': 1, 'deliverable': 'vector',
                    'operations': [
                        {'engine': 'restore', 'input': 'source.png', 'output': 'restored.png', 'options': {'remove_background': True}},
                        {'engine': 'vectorize', 'input': 'restored.png', 'output': 'traced.svg', 'options': {'width_mm': 20, 'mode': 'alpha'}},
                        {'engine': 'svg-optimize', 'input': 'traced.svg', 'output': 'final.svg'}],
                    'svg': {'file': 'final.svg', 'width_mm': 20, 'height_mm': 20}}

    def test_plan_and_checks_do_not_write(self):
        self.assertEqual(run(self.job, self.base)['status'], 'PLAN_ONLY')
        run(self.job, self.base, execute=True)
        self.assertFalse((self.base / 'final.svg').exists())

    def test_chain_and_recheck(self):
        original = (self.base / 'source.png').read_bytes()
        report = run(self.job, self.base, execute=True, process=True)
        self.assertEqual(report['status'], 'DIGITAL_CHECKS_PASSED')
        self.assertEqual(len(report['processing']), 3)
        self.assertFalse(report['production_approved'])
        self.assertEqual((self.base / 'source.png').read_bytes(), original)
        final = (self.base / 'final.svg').read_bytes()
        self.assertEqual(run(self.job, self.base, execute=True)['status'], 'DIGITAL_CHECKS_PASSED')
        self.assertEqual(run(self.job, self.base, execute=True, process=True)['status'], 'BLOCKED')
        self.assertEqual((self.base / 'final.svg').read_bytes(), final)

    def test_invalid_late_stage_leaves_no_outputs(self):
        self.job['operations'][1]['options']['width_mm'] = 0
        report = run(self.job, self.base, execute=True, process=True)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertFalse((self.base / 'restored.png').exists())

    def test_output_escape_and_collision(self):
        for output in ('../escape.png', '/tmp/escape.png', 'source.png'):
            with self.subTest(output=output):
                self.job['operations'][0]['output'] = output
                report = run(self.job, self.base, execute=True, process=True)
                self.assertEqual(report['status'], 'BLOCKED')

    def test_unknown_and_typed_options(self):
        for options in ({'shell': 'bad'}, {'crop': 'yes'}, {'tolerance': True}, {'halo_strength': '0.2'}):
            self.job['operations'][0]['options'] = options
            with self.assertRaises(ValueError):
                validate_job(self.job)

    def test_process_requires_execution(self):
        with self.assertRaises(ValueError):
            run(self.job, self.base, process=True)

    def test_cli_requires_explicit_process_and_run(self):
        brief = self.base / 'job.json'
        brief.write_text(json.dumps(self.job), encoding='utf-8')
        command = [sys.executable, '-m', 'tools.distribution', 'workflow', str(brief)]
        invalid = subprocess.run(command + ['--process'], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)
        result = subprocess.run(command + ['--run', '--process'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)['processing']), 3)

    def test_resampling_review_survives_recheck(self):
        self.job['operations'][0]['options']['width_px'] = 16
        for processing in (True, False):
            report = run(self.job, self.base, execute=True, process=processing)
            self.assertEqual(report['status'], 'REVIEW_REQUIRED')
            self.assertTrue(any(check['id'] == 'native_detail' and check['status'] == 'REVIEW' for check in report['checks']))

    def test_orchestration_binds_source_outputs_and_mask(self):
        Image.new('L', (8, 8), 0).save(self.base / 'mask.png')
        self.job['operations'][0]['options']['protect_mask'] = 'mask.png'
        run(self.job, self.base, execute=True, process=True)
        before = artifact_manifest(self.job, self.base)
        self.assertTrue(all(before.values()))
        self.assertIn('operations.0.protect_mask', before)
        (self.base / 'source.png').write_bytes(b'changed')
        after = artifact_manifest(self.job, self.base)
        self.assertNotEqual(before['operations.0.input'], after['operations.0.input'])

    def test_failed_skill_gate_and_symlink_output(self):
        empty = self.base / 'empty-root'
        empty.mkdir()
        report = run(self.job, self.base, execute=True, process=True, root=empty)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertFalse((self.base / 'restored.png').exists())
        try:
            (self.base / 'restored.png').symlink_to(self.base / 'source.png')
        except OSError:
            return
        self.assertEqual(run(self.job, self.base, execute=True, process=True)['status'], 'BLOCKED')

    def test_inferred_final_output_is_checked(self):
        del self.job['svg']
        report = run(self.job, self.base, execute=True, process=True)
        self.assertTrue(any(check['id'] == 'svg_preflight' and check['status'] == 'REVIEW' for check in report['checks']))

    def test_planned_order_matches_creation_and_recheck_modes(self):
        for processing in (True, False):
            report = run(self.job, self.base, execute=True, process=processing)
            with self.subTest(process=processing):
                self.assertEqual(report['planned_checks'], [row['id'] for row in report['checks']])
                self.assertEqual('local_processing' in report['planned_checks'], processing)
                self.assertIn('processing_files', report['planned_checks'])
