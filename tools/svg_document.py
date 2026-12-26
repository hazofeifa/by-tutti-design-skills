"""Bounded UTF-8 SVG parsing shared by preflight and optimization."""
import re
from xml.etree import ElementTree as ET

SVG_NS = 'http://www.w3.org/2000/svg'
MAX_ELEMENTS = 20_000
MAX_DEPTH = 64


def parse_svg(raw):
    if '\x00' in raw or len(raw.encode('utf-8')) > 5_000_000:
        raise ValueError('SVG must be UTF-8 without NUL bytes and at most 5 MB')
    document = re.sub(r'^\s*<\?xml\s[^?]*\?>', '', raw, count=1)
    if re.search(r'<!\s*(DOCTYPE|ENTITY)|<\?', document, re.I):
        raise ValueError('DTD, entities and processing instructions are not accepted')
    parser = ET.XMLPullParser(events=('start', 'end'))
    root = None
    depth = -1
    count = 0
    try:
        for offset in range(0, len(raw), 8192):
            parser.feed(raw[offset:offset + 8192])
            for event, element in parser.read_events():
                if event == 'end':
                    depth -= 1
                    continue
                depth += 1
                count += 1
                if depth > MAX_DEPTH or count > MAX_ELEMENTS:
                    raise ValueError('SVG nesting or element count exceeds limits')
                if root is None:
                    root = element
                    if root.tag not in {'svg', f'{{{SVG_NS}}}svg'}:
                        raise ValueError('Root is not SVG')
        parser.close()
    except ET.ParseError as exc:
        raise ValueError(f'Invalid XML: {exc}') from exc
    if root is None:
        raise ValueError('Empty SVG document')
    return root
