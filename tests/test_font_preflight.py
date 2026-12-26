import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fontTools.ttLib import TTFont
from scripts.font_fixture import synthetic_font
from tools.font_preflight import inspect_font, bounded_font, validate_text, MAX_FONT_BYTES
from tools.design_workflow import plan, run, validate_job
from tools.orchestrator import start, build_plan, handoff, submit, status, check, TECHNICAL, FINAL, artifact_manifest


class FontPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.path = self.base / 'qa.ttf'
        synthetic_font(self.path)
        self.job = {'schema_version': 1, 'deliverable': 'review',
                    'typography': {'font': 'qa.ttf', 'text': 'Aída Ñ🙂'}}

    def test_literal_accent_and_supplementary_coverage_read_only(self):
        original = self.path.read_bytes()
        report = inspect_font(self.path, 'Aída Ñ🙂')
        self.assertEqual(report['exact_text'], 'Aída Ñ🙂')
        self.assertEqual(report['missing_codepoints'], [])
        self.assertTrue(report['base_cmap_covers_text'])
        self.assertFalse(report['normalization_applied'])
        self.assertFalse(report['license_verified'])
        self.assertFalse(report['production_approved'])
        self.assertEqual(report['status'], 'REVIEW_REQUIRED')
        self.assertEqual(report['family'], 'By Tutti Synthetic QA')
        self.assertEqual(report['font_sha256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(self.path.read_bytes(), original)

    def test_cff_otf_and_embedding_metadata_are_not_license_approval(self):
        path = self.base / 'qa.otf'
        synthetic_font(path, cff=True, fs_type=2)
        report = inspect_font(path, 'Aída')
        self.assertEqual(report['format'], 'OTF')
        self.assertEqual(report['embedding_fs_type'], 2)
        self.assertTrue(report['base_cmap_covers_text'])
        self.assertFalse(report['license_verified'])
        self.assertEqual(report['status'], 'REVIEW_REQUIRED')

    def test_no_normalization_substitution_or_font_fallback(self):
        report = inspect_font(self.path, 'Ai\u0301da Z')
        missing = {item['codepoint'] for item in report['missing_codepoints']}
        self.assertEqual(missing, {'U+0069', 'U+0301', 'U+005A'})
        self.assertEqual(report['exact_text'], 'Ai\u0301da Z')
        self.assertEqual(report['status'], 'MISSING_GLYPHS')

    def test_layout_whitespace_is_accounted_for(self):
        report = inspect_font(self.path, 'A\n\r\tída')
        self.assertEqual(report['missing_codepoints'], [])
        self.assertEqual(report['ignored_layout_characters'], ['\t', '\n', '\r'])

    def test_glyph_zero_does_not_count_as_coverage(self):
        with TTFont(self.path) as font:
            for table in font['cmap'].tables:
                if table.isUnicode() and ord('A') in table.cmap:
                    table.cmap[ord('A')] = '.notdef'
            font.save(self.path)
        self.assertFalse(inspect_font(self.path, 'A')['base_cmap_covers_text'])

    def test_text_limits_and_invalid_types(self):
        for text in ('', 'a' * 2001, None, 123, '\ud800'):
            with self.subTest(text=repr(text)[:30]), self.assertRaises(ValueError):
                validate_text(text)
        validate_text('A' * 2000)

    def test_malformed_fonts_and_limits_are_controlled(self):
        valid = self.path.read_bytes()
        bad_inputs = (b'', b'ttcf' + valid[4:], b'wOFF' + valid[4:], b'wOF2' + valid[4:],
                      b'junk', valid[:50], b'\x00\x01\x00\x00' + b'\xff\xff' + valid[6:],
                      valid + bytes(MAX_FONT_BYTES))
        for raw in bad_inputs:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                bounded_font(raw)

    def test_table_bounds_duplicates_and_corrupt_checksum(self):
        raw = bytearray(self.path.read_bytes())
        for mode in ('bounds', 'duplicate', 'checksum'):
            changed = raw.copy()
            if mode == 'bounds':
                changed[20:24] = (len(raw) + 100).to_bytes(4, 'big')
            elif mode == 'duplicate':
                changed[28:32] = changed[12:16]
            else:
                changed[16] ^= 1
            self.path.write_bytes(changed)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                inspect_font(self.path, 'A')

    def test_cmap_directory_ranges_and_truncation_are_bounded(self):
        raw = bytearray(self.path.read_bytes())
        for offset in range(12, 12 + int.from_bytes(raw[4:6], 'big') * 16, 16):
            if raw[offset:offset + 4] == b'cmap':
                start = int.from_bytes(raw[offset + 8:offset + 12], 'big')
                break
        records = int.from_bytes(raw[start + 2:start + 4], 'big')
        record = start + 4
        full = None
        for offset in range(record, record + records * 8, 8):
            sub = start + int.from_bytes(raw[offset + 4:offset + 8], 'big')
            if int.from_bytes(raw[sub:sub + 2], 'big') == 12:
                full = sub
                break
        self.assertIsNotNone(full)
        for mode in ('record-count', 'subtable-offset', 'range', 'group-count', 'variation-cmap'):
            changed = raw.copy()
            if mode == 'record-count':
                changed[start + 2:start + 4] = (33).to_bytes(2, 'big')
            elif mode == 'subtable-offset':
                changed[record + 4:record + 8] = (len(raw) + 1).to_bytes(4, 'big')
            elif mode == 'range':
                changed[full + 20:full + 24] = (0x110000).to_bytes(4, 'big')
            elif mode == 'variation-cmap':
                changed[full:full + 2] = (14).to_bytes(2, 'big')
            else:
                changed[full + 12:full + 16] = (0xffffffff).to_bytes(4, 'big')
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                bounded_font(bytes(changed))

    def test_no_os2_and_absent_unicode_cmap_require_review_or_block(self):
        with TTFont(self.path) as font:
            del font['OS/2']
            font.save(self.path)
        self.assertIsNone(inspect_font(self.path, 'A')['embedding_fs_type'])
        with TTFont(self.path) as font:
            font['cmap'].tables = [table for table in font['cmap'].tables if not table.isUnicode()]
            font.save(self.path)
        with self.assertRaises(ValueError):
            inspect_font(self.path, 'A')

    def test_symlink_escape_is_blocked(self):
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / 'outside.ttf'
            synthetic_font(target)
            try:
                (self.base / 'linked.ttf').symlink_to(target)
            except OSError:
                self.skipTest('Symlink creation is unavailable')
            self.job['typography']['font'] = 'linked.ttf'
            self.assertEqual(run(self.job, self.base, execute=True)['status'], 'BLOCKED')

    def test_plan_never_opens_font_and_keeps_typography_skill(self):
        self.path.unlink()
        report = run(self.job, self.base)
        self.assertEqual(report['status'], 'PLAN_ONLY')
        self.assertIn('font_preflight', report['planned_checks'])
        self.assertIn('bytutti-typography', {s['name'] for s in report['skills']})
        self.assertTrue(all(c['status'] == 'NOT_CHECKED' for c in report['checks']))

    def test_coordinator_review_missing_and_path_escape(self):
        self.assertEqual(run(self.job, self.base, execute=True)['status'], 'REVIEW_REQUIRED')
        self.job['typography']['text'] = 'Z'
        report = run(self.job, self.base, execute=True)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertEqual(report['checks'][1]['status'], 'FAIL')
        for path in ('../qa.ttf', str(self.path), 'missing.ttf'):
            self.job['typography']['font'] = path
            self.assertEqual(run(self.job, self.base, execute=True)['status'], 'BLOCKED')

    def test_typography_schema_and_existing_feature_remain_compatible(self):
        for spec in ({'font': 'qa.ttf'}, {'font': '' ,'text': 'A'}, {'font': 3, 'text': 'A'},
                     {'font': 'qa.ttf', 'text': ''}, {'font': 'qa.ttf', 'text': 'A', 'install': True}):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                validate_job({**self.job, 'typography': spec})
        self.assertNotIn('font_preflight', plan({'schema_version': 1, 'deliverable': 'review',
                                               'features': ['typography']})['planned_checks'])

    def test_orchestration_binds_font_and_literal_text_and_keeps_review_gate(self):
        brief = {'schema_version': 1, 'case_id': 'font-qa', 'job': self.job,
                 'context': {'objective': 'Synthetic font check', 'style': 'QA', 'exact_text': ['Aída Ñ🙂'],
                             'locked_elements': [], 'allowed_changes': [], 'constraints': []}}
        state = start(brief)
        while TECHNICAL not in status(state)['ready']:
            role = status(state)['ready'][0]
            packet = handoff(state, role)
            state = submit(state, {'schema_version': 1, 'role': role, 'input_fingerprint': packet['input_fingerprint'],
                                   'kind': 'complete', 'result': {packet['expected_output']: 'Synthetic receipt only'},
                                   'evidence': ['Synthetic QA'], 'target': None, 'scope': None})
        state = check(state, self.base)
        self.assertEqual(status(state)['last_technical_status'], 'REVIEW_REQUIRED')
        self.assertNotIn(FINAL, status(state)['ready'])
        artifacts = state['events'][-1]['result']['artifacts']
        self.assertEqual(artifacts, artifact_manifest(self.job, self.base))
        self.assertIn('typography.font', artifacts)
        self.path.write_bytes(b'changed')
        self.assertNotEqual(artifact_manifest(self.job, self.base), artifacts)
        modified = copy.deepcopy(brief)
        modified['job']['typography']['text'] = 'Aida'
        with self.assertRaises(ValueError):
            build_plan(modified)

    def test_cli_and_missing_font_return_controlled_json_or_error(self):
        command = [sys.executable, '-m', 'tools.distribution', 'font', str(self.path), '--text', 'Aída']
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['missing_codepoints'], [])
        self.path.write_bytes(b'invalid')
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn('Traceback', result.stderr)
