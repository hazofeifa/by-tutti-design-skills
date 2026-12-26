"""Build tiny original box-glyph QA fixtures; no third-party font binaries."""
from io import BytesIO
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen


def synthetic_font(path, text='Aída Ñ🙂', *, cff=False, fs_type=0):
    characters = sorted(set(text))
    names = {ord(character): f'uni{ord(character):04X}' for character in characters}
    order = ['.notdef', *names.values()]
    builder = FontBuilder(1000, isTTF=not cff)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(names)
    glyphs = {}
    for name in order:
        pen = T2CharStringPen(600, None) if cff else TTGlyphPen(None)
        if name != names.get(ord(' ')):
            pen.moveTo((50, 0))
            pen.lineTo((550, 0))
            pen.lineTo((550, 700))
            pen.lineTo((50, 700))
            pen.closePath()
        glyphs[name] = pen.getCharString() if cff else pen.glyph()
    if cff:
        builder.setupCFF('ByTuttiSyntheticQA-Regular', {'FullName': 'By Tutti Synthetic QA'}, glyphs, {})
    else:
        builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (600, 0) for name in order})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({'familyName': 'By Tutti Synthetic QA', 'styleName': 'Regular',
                            'uniqueFontIdentifier': 'ByTutti-QA-16', 'fullName': 'By Tutti Synthetic QA Regular',
                            'psName': 'ByTuttiSyntheticQA-Regular', 'version': 'Version 1.0',
                            'licenseDescription': 'Original synthetic box glyphs for software QA only.'})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200, fsType=fs_type)
    builder.setupPost()
    builder.setupMaxp()
    # Stable timestamps and a new output only; fonts remain synthetic test data.
    builder.font['head'].created = builder.font['head'].modified = 2082844800
    builder.font.recalcTimestamp = False
    stream = BytesIO()
    builder.save(stream)
    with Path(path).open('xb') as output:
        output.write(stream.getvalue())
