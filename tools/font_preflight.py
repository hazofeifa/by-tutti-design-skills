"""Read-only local TTF/OTF metadata and exact Unicode cmap coverage checks."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
import struct
import unicodedata
from fontTools.ttLib import TTFont, TTLibError
from .common import cli

MAX_FONT_BYTES = 20_000_000
MAX_TEXT = 2_000
MAX_CMAP_ENTRIES = 200_000


def validate_text(text):
    if not isinstance(text, str) or not 1 <= len(text) <= MAX_TEXT:
        raise ValueError('Supply exact text of 1..2000 Unicode characters')
    try:
        text.encode('utf-8')
    except UnicodeError as exc:
        raise ValueError('Text contains invalid Unicode surrogates') from exc


def bounded_font(raw):
    if not 12 <= len(raw) <= MAX_FONT_BYTES or raw[:4] not in {b'\x00\x01\x00\x00', b'OTTO'}:
        raise ValueError('Use a single binary TTF/OTF font of at most 20 MB; collections and webfonts are unsupported')
    count = int.from_bytes(raw[4:6], 'big')
    directory_end = 12 + count * 16
    if not 1 <= count <= 128 or directory_end > len(raw):
        raise ValueError('Invalid or excessive font table directory')
    tables = {}
    ranges = []
    for offset in range(12, directory_end, 16):
        tag, _, start, length = struct.unpack('>4sIII', raw[offset:offset + 16])
        if tag in tables or (length and (start < directory_end or start % 4 or start + length > len(raw))):
            raise ValueError('Invalid font table bounds, alignment or duplicate tag')
        tables[tag] = raw[start:start + length]
        if length:
            ranges.append((start, start + length))
    previous_end = directory_end
    for start, end in sorted(ranges):
        if start < previous_end:
            raise ValueError('Overlapping font tables are unsupported')
        previous_end = end
    if not {b'head', b'maxp', b'name', b'cmap'} <= tables.keys():
        raise ValueError('Font lacks required head/maxp/name/cmap metadata')
    cmap = tables[b'cmap']
    if len(cmap) < 4:
        raise ValueError('Truncated cmap directory')
    records = int.from_bytes(cmap[2:4], 'big')
    if not 1 <= records <= 32 or 4 + records * 8 > len(cmap):
        raise ValueError('Invalid or excessive cmap records')
    # Bound range expansion before fontTools materializes a Unicode cmap.
    seen = set()
    expansion_budget = 0
    for offset in range(4, 4 + records * 8, 8):
        start = int.from_bytes(cmap[offset + 4:offset + 8], 'big')
        if start < 4 + records * 8 or start + 4 > len(cmap):
            raise ValueError('Invalid cmap subtable offset')
        format_number = int.from_bytes(cmap[start:start + 2], 'big')
        if format_number not in {0, 4, 6, 12, 13}:
            raise ValueError('Unsupported cmap format; use a standard Unicode TTF/OTF font')
        if start in seen:
            continue
        seen.add(start)
        if format_number in {12, 13}:
            if start + 16 > len(cmap):
                raise ValueError('Truncated full-repertoire cmap')
            length = int.from_bytes(cmap[start + 4:start + 8], 'big')
            groups = int.from_bytes(cmap[start + 12:start + 16], 'big')
            if length < 16 or start + length > len(cmap) or 16 + groups * 12 > length:
                raise ValueError('Invalid full-repertoire cmap bounds')
            entries = 0
            previous = -1
            for group in range(start + 16, start + 16 + groups * 12, 12):
                first, last, _ = struct.unpack('>III', cmap[group:group + 12])
                if not previous < first <= last <= 0x10ffff:
                    raise ValueError('Invalid Unicode cmap ranges')
                entries += last - first + 1
                if entries > MAX_CMAP_ENTRIES:
                    raise ValueError('Unicode cmap exceeds 200000 entries')
                previous = last
            expansion_budget += entries
        elif format_number in {0, 4, 6}:
            expansion_budget += 256 if format_number == 0 else 65536
        if expansion_budget > 400_000:
            raise ValueError('Combined cmap expansion exceeds the inspection budget')


def inspect_font(path, text):
    validate_text(text)
    with Path(path).open('rb') as stream:
        raw = stream.read(MAX_FONT_BYTES + 1)
    bounded_font(raw)
    try:
        with TTFont(BytesIO(raw), lazy=True, checkChecksums=2,
                    recalcTimestamp=False, ignoreDecompileErrors=False) as font:
            names = font['name']
            metadata = {key: (names.getDebugName(number) or '')[:limit] for key, number, limit in
                        (('family', 1, 500), ('style', 2, 500), ('postscript_name', 6, 500),
                         ('license_text', 13, 1000), ('license_url', 14, 500))}
            order = font.getGlyphOrder()
            usable = set(order[1:])  # Glyph ID zero is the missing-glyph placeholder, whatever its name.
            cmap = font.getBestCmap() or {}
            if len(cmap) > MAX_CMAP_ENTRIES:
                raise ValueError('Unicode cmap exceeds 200000 entries')
            ignored = sorted({character for character in text if character in '\r\n\t'})
            requested = sorted({ord(character) for character in text if character not in '\r\n\t'})
            missing = [{'character': chr(code), 'codepoint': f'U+{code:04X}',
                        'name': unicodedata.name(chr(code), 'UNNAMED')}
                       for code in requested if cmap.get(code) not in usable]
            fs_type = font['OS/2'].fsType if 'OS/2' in font else None
            metrics = {'units_per_em': font['head'].unitsPerEm, 'glyph_count': font['maxp'].numGlyphs}
            variable = 'fvar' in font
    except (TTLibError, AssertionError, KeyError, IndexError, AttributeError, TypeError,
            struct.error, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError('Font metadata cannot be safely inspected; use a supported, valid TTF/OTF') from exc
    return {'status': 'MISSING_GLYPHS' if missing else 'REVIEW_REQUIRED',
            'font_sha256': hashlib.sha256(raw).hexdigest(), 'font_bytes': len(raw),
            'format': 'OTF' if raw[:4] == b'OTTO' else 'TTF', **metadata, **metrics,
            'variable_font': variable, 'embedding_fs_type': fs_type,
            'exact_text': text, 'normalization_applied': False,
            'checked_unique_codepoints': len(requested), 'ignored_layout_characters': ignored,
            'unicode_cmap_available': bool(cmap), 'missing_codepoints': missing,
            'base_cmap_covers_text': not missing, 'license_verified': False,
            'production_approved': False,
            'limitations': 'Base Unicode cmap coverage and metadata only. No shaping, ligature/variation-sequence, outline, rendering, kerning, visual legibility, license entitlement or physical cut/print certification. fsType and license strings are unverified metadata. No fonts are installed, modified, downloaded or converted to outlines.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font', help='Explicit local binary TTF/OTF path')
    parser.add_argument('--text', required=True, help='Literal text; preserved without normalization')
    cli(parser, lambda args: inspect_font(args.font, args.text))


if __name__ == '__main__':
    main()
