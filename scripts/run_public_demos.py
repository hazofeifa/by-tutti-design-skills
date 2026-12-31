"""Run three offline demos with synthetic inputs in a new output directory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET
from PIL import Image, ImageDraw


def demos(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = Image.new('RGB', (256, 192), 'white')
    drawing = ImageDraw.Draw(source)
    drawing.rounded_rectangle((36, 24, 220, 168), radius=32, fill='#16324f')
    drawing.ellipse((88, 48, 168, 128), fill='white')
    source.save(output / 'source.png')
    root = Path(__file__).resolve().parents[1]
    module = 'tools.distribution' if (root / 'tools').is_dir() else 'bytutti_design.distribution'
    commands = [
        ['restore', str(output / 'source.png'), str(output / 'restored.png'), '--remove-background', '--crop'],
        ['vectorize', str(output / 'source.png'), str(output / 'contour.svg'), '--width-mm', '60', '--mode', 'dark', '--threshold', '128'],
        ['packaging', str(output / 'tray.svg'), '--width-mm', '100', '--depth-mm', '60', '--height-mm', '30', '--tab-mm', '15'],
    ]
    reports = []
    for command in commands:
        completed = subprocess.run([sys.executable, '-m', module, *command], cwd=root,
                                   capture_output=True, text=True, check=True)
        report = json.loads(completed.stdout)
        assert report['production_approved'] is False
        reports.append(report)
    with Image.open(output / 'restored.png') as restored:
        assert restored.size == (185, 145)
        assert restored.getpixel((92, 64)) == (255, 255, 255, 255)
        assert restored.getpixel((0, 0))[3] == 0
        restored = restored.copy()
    assert reports[1]['contours'] == 2
    assert ET.parse(output / 'contour.svg').getroot().get('viewBox') == '0 0 256 192'
    tray = ET.parse(output / 'tray.svg').getroot()
    assert (tray.get('width'), tray.get('height')) == ('170mm', '130mm')
    assert len(list(tray)[1]) == 8
    preview = Image.new('RGB', (840, 300), '#eef2f7')
    canvas = ImageDraw.Draw(preview)
    canvas.text((24, 18), 'SOURCE / ORIGINAL', fill='#16324f')
    canvas.text((300, 18), 'ALPHA / TRANSPARENCIA', fill='#16324f')
    canvas.text((576, 18), 'INNER WHITE / BLANCO INTERIOR', fill='#16324f')
    preview.paste(source, (20, 60))
    backdrop = Image.new('RGBA', source.size, '#27415c')
    backdrop.alpha_composite(restored, (36, 24))
    preview.paste(backdrop.convert('RGB'), (292, 60))
    detail = restored.crop((50, 20, 140, 110)).resize((180, 180), Image.Resampling.NEAREST)
    preview.paste(detail.convert('RGB'), (592, 60))
    canvas.text((24, 272), 'Synthetic input / Entrada sintetica. Preview background only / Fondo solo de vista previa.', fill='#16324f')
    preview.save(output / 'restoration-preview.png')
    results = [
        {'file': 'restored.png', 'checks': ['internal white preserved', 'real alpha'],
         'pending_human_checks': [
             'Inspect transparency and preserved interior whites on contrasting backgrounds.',
             'Choose final print dimensions, review effective source PPI and test a physical print.']},
        {'file': 'contour.svg', 'checks': ['two SVG contours', 'mm scale'],
         'pending_human_checks': [
             'Inspect the hole, topology and 60 x 45 mm canvas in the receiving cutter software.',
             'Choose machine/material settings and test a physical cut.']},
        {'file': 'tray.svg', 'checks': ['sheet dimensions', 'eight fold lines'],
         'pending_human_checks': [
             'Confirm cut versus score mapping in the receiving software; do not cut every line.',
             'Make and assemble a physical prototype on the intended cardstock; inspect fit and folds.']},
    ]
    for result, report in zip(results, reports):
        result.update(status='PASS', human_review='PENDING', physical_evidence='PENDING',
                      production_approved=False, tool_report=report)
    summary = {'status': 'PASS', 'demos': 3,
        'checks': ['internal white preserved', 'real alpha', 'two SVG contours', 'mm scale', 'eight fold lines'],
        'human_review': 'PENDING', 'physical_evidence': 'PENDING',
        'production_approved': False, 'results': results}
    (output / 'checks.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({**summary, 'output': str(output)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', help='New directory; existing directories are never overwritten')
    demos(parser.parse_args().output)
