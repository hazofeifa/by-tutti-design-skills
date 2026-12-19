"""Local nominal cardstock tray dieline; physical fit requires a prototype."""
import argparse
from xml.etree import ElementTree as ET
from .common import cli, decimal
from .svg_validator import SVG_NS
from .vector_tools import write_svg


def number(value):
    return format(value.normalize(), 'f')


def tray(*, width_mm, depth_mm, height_mm, tab_mm, clearance_mm=1, margin_mm=5):
    parameters = {}
    for key, value in dict(width_mm=width_mm, depth_mm=depth_mm, height_mm=height_mm,
                           tab_mm=tab_mm, clearance_mm=clearance_mm, margin_mm=margin_mm).items():
        value = decimal(value, positive=True)
        minimum, maximum = ('0.1', 10) if key == 'clearance_mm' else (1, 100 if key == 'margin_mm' else 1000)
        if not decimal(minimum) <= value <= maximum:
            raise ValueError(f'{key} is outside the supported range')
        parameters[key] = value
    width, depth, height, tab = (parameters[key] for key in ('width_mm', 'depth_mm', 'height_mm', 'tab_mm'))
    margin, clearance = parameters['margin_mm'], parameters['clearance_mm']
    if tab > height or 2 * tab + clearance > depth:
        raise ValueError('Tabs must fit wall height and leave the requested separation within base depth')
    bevel = min(tab / 3, height / 4)
    left, top = margin + height, margin + height
    right, bottom = left + width, top + depth
    sheet_width, sheet_height = width + 2 * height + 2 * margin, depth + 2 * height + 2 * margin
    points = [
        (left, top - height), (right, top - height),
        (right + tab, top - height + bevel), (right + tab, top - bevel),
        (right, top), (right + height, top), (right + height, bottom), (right, bottom),
        (right + tab, bottom + bevel), (right + tab, bottom + height - bevel),
        (right, bottom + height), (left, bottom + height),
        (left - tab, bottom + height - bevel), (left - tab, bottom + bevel),
        (left, bottom), (left - height, bottom), (left - height, top), (left, top),
        (left - tab, top - bevel), (left - tab, top - height + bevel),
    ]
    folds = [((left, top), (right, top)), ((right, top), (right, bottom)),
             ((right, bottom), (left, bottom)), ((left, bottom), (left, top)),
             ((left, top - height), (left, top)), ((right, top - height), (right, top)),
             ((left, bottom), (left, bottom + height)), ((right, bottom), (right, bottom + height))]
    root = ET.Element('svg', xmlns=SVG_NS, width=number(sheet_width) + 'mm',
                      height=number(sheet_height) + 'mm', viewBox=f'0 0 {number(sheet_width)} {number(sheet_height)}')
    cut = ET.SubElement(root, 'g', {'id': 'cut', 'data-operation': 'cut', 'fill': 'none', 'stroke': '#ff0000', 'stroke-width': '0.15'})
    ET.SubElement(cut, 'path', {'d': 'M' + ' L'.join(f'{number(horizontal)} {number(vertical)}' for horizontal, vertical in points) + ' Z'})
    fold = ET.SubElement(root, 'g', {'id': 'fold', 'data-operation': 'score', 'fill': 'none',
                                  'stroke': '#0000ff', 'stroke-width': '0.15', 'stroke-dasharray': '2 1'})
    for index, (start, end) in enumerate(folds, 1):
        ET.SubElement(fold, 'line', {'id': f'fold-{index}', 'x1': number(start[0]), 'y1': number(start[1]),
                                   'x2': number(end[0]), 'y2': number(end[1])})
    return root, {'status': 'PROTOTYPE_REQUIRED', 'template': 'open-cardstock-tray',
                  'nominal_base_mm': [width, depth], 'wall_height_mm': height,
                  'sheet_size_mm': [sheet_width, sheet_height], 'tab_mm': tab,
                  'tab_bevel_mm': bevel, 'tab_separation_mm': depth - 2 * tab,
                  'fold_count': len(folds), 'production_approved': False,
                  'limitations': 'Nominal crease dimensions only. No thickness, bend, kerf, lid or locking-slot model. Inspect cut/score mapping and test physical assembly.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    for key in ('width', 'depth', 'height', 'tab'):
        parser.add_argument('--' + key + '-mm', required=True)
    parser.add_argument('--clearance-mm', default='1')
    parser.add_argument('--margin-mm', default='5')
    def generate(args):
        values = vars(args).copy()
        output = values.pop('output')
        root, report = tray(**values)
        write_svg(output, root)
        return report
    cli(parser, generate)


if __name__ == '__main__':
    main()
