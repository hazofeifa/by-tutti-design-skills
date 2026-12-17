"""Bounded local silhouette tracing and conservative SVG vertex optimization."""
import argparse
from collections import deque
from fractions import Fraction
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from .common import cli, decimal, read_text_limited
from .raster import load_rgba
from .svg_validator import SVG_NS, NUMBER

MAX_TRACE_PIXELS = 1_000_000
MAX_EDGES = 200_000
MAX_ELEMENTS = 20_000
MAX_POINTS = 200_000
REJECTED = {'script', 'foreignObject', 'image', 'use', 'style', 'animate',
            'animateMotion', 'animateTransform', 'set', 'discard'}


def removable(before, point, after):
    first = (point[0] - before[0], point[1] - before[1])
    second = (after[0] - point[0], after[1] - point[1])
    return first[0] * second[1] == first[1] * second[0] and first[0] * second[0] + first[1] * second[1] >= 0


def simplify(points, closed, *, preserve_start=False):
    points = list(points)
    if closed and len(points) > 3 and points[-1] == points[0]:
        points.pop()
    stack = []
    for point in points:
        while len(stack) >= 2 and removable(stack[-2], stack[-1], point):
            stack.pop()
        stack.append(point)
    if closed:
        if len(stack) < 3:
            return points
        ring = deque(stack)
        while len(ring) > 3:
            if not preserve_start and removable(ring[-1], ring[0], ring[1]):
                ring.popleft()
            elif removable(ring[-2], ring[-1], ring[0]):
                ring.pop()
            else:
                break
        return list(ring)
    return stack if len(stack) >= 2 else points


def trace(image, *, width_mm, mode='dark', threshold=128):
    width_mm = decimal(width_mm, positive=True)
    if not 0.001 <= width_mm <= 100_000:
        raise ValueError('Width must be between 0.001 and 100000 mm')
    if mode not in {'dark', 'alpha'} or type(threshold) is not int or not 0 <= threshold <= 255:
        raise ValueError('Choose dark/alpha mode and integer threshold 0..255')
    if image.width * image.height > MAX_TRACE_PIXELS:
        raise ValueError('Tracing exceeds one million pixels; resize explicitly')
    rgba = image.convert('RGBA')
    channel = rgba.getchannel('A') if mode == 'alpha' else Image.alpha_composite(Image.new('RGBA', rgba.size, 'white'), rgba).convert('L')
    pixels = channel.point(lambda value: 255 if (value > threshold if mode == 'alpha' else value < threshold) else 0).tobytes()
    width, height = image.size
    edges = set()
    outgoing = {}
    selected = 0
    for row in range(height):
        for column in range(width):
            index = row * width + column
            if not pixels[index]:
                continue
            selected += 1
            sides = []
            if row == 0 or not pixels[index - width]:
                sides.append(((column, row), (column + 1, row)))
            if column == width - 1 or not pixels[index + 1]:
                sides.append(((column + 1, row), (column + 1, row + 1)))
            if row == height - 1 or not pixels[index + width]:
                sides.append(((column + 1, row + 1), (column, row + 1)))
            if column == 0 or not pixels[index - 1]:
                sides.append(((column, row + 1), (column, row)))
            for start, end in sides:
                edges.add((start, end))
                outgoing.setdefault(start, set()).add(end)
                if len(edges) > MAX_EDGES:
                    raise ValueError('Too many boundary edges; simplify the source')
    if not edges:
        raise ValueError('Threshold selects no pixels')
    directions = {(1, 0): 0, (0, 1): 1, (-1, 0): 2, (0, -1): 3}
    priority = {1: 0, 0: 1, 3: 2, 2: 3}
    contours = []
    for initial in sorted(edges):
        if initial not in edges:
            continue
        start, end = initial
        points = [start]
        while True:
            edges.remove((start, end))
            outgoing[start].remove(end)
            if end == points[0]:
                break
            points.append(end)
            incoming = directions[(end[0] - start[0], end[1] - start[1])]
            candidates = outgoing.get(end, set())
            if not candidates:
                raise ValueError('Unclosed boundary')
            following = min(candidates, key=lambda point: priority[(directions[(point[0] - end[0], point[1] - end[1])] - incoming) % 4])
            start, end = end, following
        contours.append(simplify(points, True))
    root = ET.Element('svg', xmlns=SVG_NS, width=f'{width_mm.normalize():f}mm',
                      height=f'{(width_mm * height / width).normalize():f}mm', viewBox=f'0 0 {width} {height}')
    data = ' '.join('M' + ' L'.join(f'{point[0]} {point[1]}' for point in contour) + ' Z' for contour in contours)
    ET.SubElement(root, 'path', {'d': data, 'fill': 'black', 'fill-rule': 'evenodd', 'stroke': 'none'})
    return root, {'status': 'VECTORIZED', 'contours': len(contours), 'vertices': sum(map(len, contours)),
                  'selected_pixels': selected, 'mode': mode, 'threshold': threshold,
                  'physical_size_mm': [str(width_mm), str(width_mm * height / width)],
                  'production_approved': False, 'limitations': 'Pixel-edge monochrome contours; no smoothing, kerf, centerline or machine settings. Inspect scale and topology in cutter software.'}


def optimize_svg(raw):
    if len(raw.encode('utf-8')) > 5_000_000:
        raise ValueError('SVG exceeds 5 MB')
    without_declaration = re.sub(r'^\s*<\?xml\s[^?]*\?>', '', raw, count=1)
    if re.search(r'<!\s*(DOCTYPE|ENTITY)|<\?', without_declaration, re.I):
        raise ValueError('DTD, entities and processing instructions are not accepted')
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError(f'Invalid XML: {exc}') from exc
    if root.tag not in {'svg', f'{{{SVG_NS}}}svg'}:
        raise ValueError('Root is not SVG')
    stack = [(root, 0)]
    while stack:
        element, depth = stack.pop()
        if depth > 64:
            raise ValueError('SVG nesting exceeds 64 levels')
        stack.extend((child, depth + 1) for child in element)
    total = removed = 0
    for count, element in enumerate(root.iter(), 1):
        if count > MAX_ELEMENTS:
            raise ValueError('Too many SVG elements')
        tag = element.tag.removeprefix(f'{{{SVG_NS}}}')
        if tag in REJECTED or tag.startswith('animate') or '{' in tag:
            raise ValueError('Unsupported active, referenced or foreign SVG element')
        for key, value in element.attrib.items():
            attribute = key.rsplit('}', 1)[-1].lower()
            if attribute.startswith('on') or attribute in {'href', 'style', 'base'} or re.search(r'url\s*\(', value, re.I):
                raise ValueError('SVG styles, events and references are not accepted')
        if tag not in {'polygon', 'polyline'}:
            continue
        text = element.get('points', '')
        tokens = re.findall(NUMBER, text)
        if not re.fullmatch(r'\s*' + NUMBER + r'(?:(?:\s*,\s*|\s+)' + NUMBER + r')*\s*', text) or len(tokens) % 2 or len(tokens) < (6 if tag == 'polygon' else 4):
            raise ValueError('Invalid polygon/polyline points')
        total += len(tokens) // 2
        if total > MAX_POINTS:
            raise ValueError('Too many SVG points')
        for token in tokens:
            if len(token) > 64 or ('e' in token.lower() and abs(int(token.lower().split('e')[1])) > 12):
                raise ValueError('Point number exceeds exact arithmetic limits')
        points = [(Fraction(tokens[index]), Fraction(tokens[index + 1])) for index in range(0, len(tokens), 2)]
        original = {point: tokens[index * 2] + ',' + tokens[index * 2 + 1] for index, point in enumerate(points)}
        reduced = simplify(points, tag == 'polygon', preserve_start=True)
        removed += len(points) - len(reduced)
        if len(reduced) < len(points):
            element.set('points', ' '.join(original[point] for point in reduced))
    return root, {'status': 'OPTIMIZED', 'removed_vertices': removed, 'input_vertices': total,
                  'output_vertices': total - removed, 'production_approved': False,
                  'limitations': 'Only exact polygon/polyline simplification. Paths, duplicates and transforms retained; inspect manufacturing geometry manually.'}


def write_svg(output, root):
    output = Path(output)
    if output.suffix.lower() != '.svg':
        raise ValueError('Output must be a new SVG')
    raw = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    with output.open('xb') as stream:
        stream.write(raw)


def vectorize_main():
    parser = argparse.ArgumentParser(description='Local monochrome pixel-edge vectorization')
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--width-mm', required=True)
    parser.add_argument('--mode', choices=['dark', 'alpha'], default='dark')
    parser.add_argument('--threshold', type=int, default=128)
    parser.add_argument('--first-frame', action='store_true')
    def run(args):
        image, _ = load_rgba(args.source, allow_first_frame=args.first_frame)
        root, report = trace(image, width_mm=args.width_mm, mode=args.mode, threshold=args.threshold)
        write_svg(args.output, root)
        return report
    cli(parser, run)


def optimize_main():
    parser = argparse.ArgumentParser(description='Conservative local SVG vertex optimization')
    parser.add_argument('source')
    parser.add_argument('output')
    def run(args):
        root, report = optimize_svg(read_text_limited(args.source))
        write_svg(args.output, root)
        return report
    cli(parser, run)
