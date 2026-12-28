"""Exercise the installed journal CLI with synthetic operation rechecks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image
from bytutti_design.design_workflow import run
from bytutti_design.orchestrator import start, status, handoff, submit, TECHNICAL, FINAL, replay


def smoke():
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        Image.new('RGB', (8, 4), 'black').save(base / 'source.png')
        cases = [
            ('vector', {'schema_version': 1, 'deliverable': 'vector',
                        'operations': [{'engine': 'vectorize', 'input': 'source.png', 'output': 'vector.svg',
                                        'options': {'width_mm': 20}}],
                        'svg': {'file': 'vector.svg', 'width_mm': 20, 'height_mm': 10}}, 'DIGITAL_CHECKS_PASSED'),
            ('packaging', {'schema_version': 1, 'deliverable': 'vector', 'operations': [
                {'engine': 'packaging', 'output': 'tray.svg', 'options':
                 {'width_mm': 100, 'depth_mm': 60, 'height_mm': 30, 'tab_mm': 15}},
                {'engine': 'svg-optimize', 'input': 'tray.svg', 'output': 'tray-final.svg'}]}, 'REVIEW_REQUIRED'),
            ('color', {'schema_version': 1, 'deliverable': 'review', 'operations': [
                {'engine': 'color', 'input': 'source.png', 'output': 'color.png',
                 'options': {'destination': 'sRGB', 'source_profile': 'sRGB'}}]}, 'REVIEW_REQUIRED'),
            ('resample', {'schema_version': 1, 'deliverable': 'review', 'operations': [
                {'engine': 'restore', 'input': 'source.png', 'output': 'resampled.png',
                 'options': {'width_px': 16}}]}, 'REVIEW_REQUIRED'),
        ]
        for name, job, expected in cases:
            assert run(job, base, execute=True, process=True)['status'] == expected
            brief = {'schema_version': 1, 'case_id': name, 'job': job,
                     'context': {'objective': 'Synthetic installed journal check', 'style': 'Plain',
                                 'exact_text': [], 'locked_elements': [], 'allowed_changes': [], 'constraints': []}}
            state = start(brief)
            while TECHNICAL not in status(state)['ready']:
                role = status(state)['ready'][0]
                packet = handoff(state, role)
                state = submit(state, {'schema_version': 1, 'role': role,
                    'input_fingerprint': packet['input_fingerprint'], 'kind': 'complete',
                    'result': {packet['expected_output']: 'Synthetic receipt only; no real design review'},
                    'evidence': ['Synthetic installed regression'], 'target': None, 'scope': None})
            path = base / f'{name}-state.json'
            path.write_text(json.dumps(state), encoding='utf-8')
            before = {file.name: file.read_bytes() for file in base.iterdir()}
            completed = subprocess.run([sys.executable, '-m', 'bytutti_design.distribution',
                                        'orchestrate', 'check', path.name], cwd=base, capture_output=True, text=True)
            assert completed.returncode == 0, completed.stderr
            recorded = json.loads(completed.stdout)
            replay(recorded)
            result = recorded['events'][-1]['result']
            assert result['status'] == expected
            assert [row['id'] for row in result['checks']] == result['report']['planned_checks']
            assert (FINAL in status(recorded)['ready']) == (expected == 'DIGITAL_CHECKS_PASSED')
            assert status(recorded)['production_approved'] is False
            assert {file.name: file.read_bytes() for file in base.iterdir()} == before
            print(f'Installed {name} journal CLI, read-only files and QA gate: PASS')


if __name__ == '__main__':
    smoke()
