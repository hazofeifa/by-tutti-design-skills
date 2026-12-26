"""Exercise installed workflow processing outside the source checkout."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw
from font_fixture import synthetic_font


def smoke():
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        image = Image.new('RGB', (8, 8), 'white')
        ImageDraw.Draw(image).rectangle((2, 2, 5, 5), fill='black')
        image.save(base / 'source.png')
        job = {'schema_version': 1, 'deliverable': 'vector', 'operations': [
            {'engine': 'restore', 'input': 'source.png', 'output': 'restored.png', 'options': {'remove_background': True}},
            {'engine': 'vectorize', 'input': 'restored.png', 'output': 'traced.svg', 'options': {'width_mm': 20, 'mode': 'alpha'}},
            {'engine': 'svg-optimize', 'input': 'traced.svg', 'output': 'final.svg'}],
            'svg': {'file': 'final.svg', 'width_mm': 20, 'height_mm': 20}}
        (base / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        command = [sys.executable, '-m', 'bytutti_design.distribution']
        for arguments in (['doctor'], ['workflow', 'job.json', '--run', '--process'], ['workflow', 'job.json', '--run']):
            completed = subprocess.run(command + arguments, cwd=base, capture_output=True, text=True, check=True)
            report = json.loads(completed.stdout)
            if arguments[0] == 'doctor':
                assert report['skills']['status'] == 'PASS' and report['skills']['count'] == 18
            else:
                assert report['status'] == 'DIGITAL_CHECKS_PASSED' and report['production_approved'] is False
        print('Installed local pipeline and read-only recheck: PASS')
        packaging = {'schema_version': 1, 'deliverable': 'vector', 'operations': [
            {'engine': 'packaging', 'output': 'tray.svg', 'options': {'width_mm': 100, 'depth_mm': 60, 'height_mm': 30, 'tab_mm': 15}},
            {'engine': 'svg-optimize', 'input': 'tray.svg', 'output': 'tray-final.svg'}]}
        (base / 'packaging.json').write_text(json.dumps(packaging), encoding='utf-8')
        for arguments in (['workflow', 'packaging.json', '--run', '--process'], ['workflow', 'packaging.json', '--run']):
            completed = subprocess.run(command + arguments, cwd=base, capture_output=True, text=True)
            assert completed.returncode == 3, completed.stderr
            report = json.loads(completed.stdout)
            assert report['status'] == 'REVIEW_REQUIRED' and report['production_approved'] is False
        print('Installed packaging pipeline and prototype review gate: PASS')
        color_job = {'schema_version': 1, 'deliverable': 'raster', 'operations': [
            {'engine': 'color', 'input': 'source.png', 'output': 'color.png',
             'options': {'destination': 'sRGB', 'source_profile': 'sRGB'}}]}
        (base / 'color.json').write_text(json.dumps(color_job), encoding='utf-8')
        for arguments in (['workflow', 'color.json', '--run', '--process'], ['workflow', 'color.json', '--run']):
            completed = subprocess.run(command + arguments, cwd=base, capture_output=True, text=True)
            assert completed.returncode == 3, completed.stderr
            report = json.loads(completed.stdout)
            assert report['status'] == 'REVIEW_REQUIRED' and report['production_approved'] is False
        completed = subprocess.run(command + ['color', 'inspect', 'color.png'], cwd=base, capture_output=True, text=True, check=True)
        assert json.loads(completed.stdout)['profile_matches_mode'] is True
        print('Installed ICC pipeline, embedded profile and physical-proof gate: PASS')
        synthetic_font(base / 'qa.ttf')
        font_job = {'schema_version': 1, 'deliverable': 'review',
                    'typography': {'font': 'qa.ttf', 'text': 'Aída Ñ🙂'}}
        (base / 'font.json').write_text(json.dumps(font_job), encoding='utf-8')
        completed = subprocess.run(command + ['font', 'qa.ttf', '--text', 'Aída Ñ🙂'], cwd=base, capture_output=True, text=True, check=True)
        report = json.loads(completed.stdout)
        assert report['base_cmap_covers_text'] and report['license_verified'] is False
        completed = subprocess.run(command + ['workflow', 'font.json', '--run'], cwd=base, capture_output=True, text=True)
        assert completed.returncode == 3, completed.stderr
        report = json.loads(completed.stdout)
        assert report['status'] == 'REVIEW_REQUIRED' and report['production_approved'] is False
        font_job['typography']['text'] = 'Z'
        (base / 'font.json').write_text(json.dumps(font_job), encoding='utf-8')
        completed = subprocess.run(command + ['workflow', 'font.json', '--run'], cwd=base, capture_output=True, text=True)
        assert completed.returncode == 1, completed.stderr
        assert json.loads(completed.stdout)['status'] == 'BLOCKED'
        print('Installed font coverage, missing-glyph block and manual-review gate: PASS')


if __name__ == '__main__':
    smoke()
