"""Bounded ASCII-transport PDF 1.4 report; no external content or actions.

ASCII and the existing middle-dot separator use Base-14 Courier. Reports
containing other printable non-ASCII use embedded vector glyphs from a locally provisioned, fixed Noto Sans CJK TC face (SIL OFL 1.1), with
ToUnicode maps. No font file is bundled, downloaded or accepted from a request.
The ASCII transport is required by the existing scheduled-report TEXT store.
"""
from contextlib import closing
from math import floor, ceil
from pathlib import Path
import textwrap
import unicodedata

MAX_PAGES = 200
WIDTH = 94
LINES = 58
# Only administrator-provisioned OS font locations. Never resolve a user label
# as a font path, and do not search the working directory or the network.
_FONT_PATHS = (
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/google-noto-sans-cjk-ttc/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/google-noto-sans-cjk/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJKtc-Regular.otf',
)
_FONT_ERROR = 'Unicode PDF requires a compatible local Noto Sans CJK TC font and fontTools; use HTML or CSV.'
_GLYPH_ERROR = 'Unicode PDF cannot faithfully render one or more characters; use HTML or CSV.'


def _display(value):
    # Escape controls, formatting characters and literal backslashes reversibly.
    # Do not turn printable CJK/Latin text into escapes or normalize it.
    return ''.join(c.encode('unicode_escape').decode('ascii')
                   if c == '\\' or unicodedata.category(c).startswith('C') else c
                   for c in str(value))


def _base(char):
    # Preserve the existing report separator without requiring an optional font.
    return char.isascii() or char == "·"


def _literal(value):
    return '('+value.replace('\\','\\\\').replace('(','\\(').replace(')','\\)').replace('·','\\267')+')'


def _open_font():
    """Open the known TC face; reject unexpected fonts and embedding flags."""
    try:
        from fontTools.ttLib import TTFont, TTCollection
        for name in _FONT_PATHS:
            path = Path(name)
            if not path.is_file():
                continue
            if path.suffix == '.ttc':
                with closing(TTCollection(str(path), lazy=True)) as collection:
                    index = next((i for i, f in enumerate(collection.fonts)
                                  if f['name'].getDebugName(1) == 'Noto Sans CJK TC'), None)
                if index is None:
                    continue
                font = TTFont(str(path), fontNumber=index, lazy=True)
            else:
                font = TTFont(str(path), lazy=True)
            try:
                names = font['name']
                if (names.getDebugName(1) == 'Noto Sans CJK TC'
                        and 'SIL Open Font License' in (names.getDebugName(13) or '')
                        and font['OS/2'].fsType == 0 and 'CFF ' in font
                        and font['head'].unitsPerEm == 1000):
                    return font
            except Exception:
                font.close()
                raise
            font.close()
    except Exception as exc:
        raise ValueError(_FONT_ERROR) from exc
    raise ValueError(_FONT_ERROR)


def _glyph_stream(glyph_set, name, width):
    """Paint one CFF outline, with no PDF operators derived from report text."""
    from fontTools.pens.basePen import BasePen
    from fontTools.pens.boundsPen import BoundsPen

    bounds = BoundsPen(glyph_set)
    glyph_set[name].draw(bounds)
    box = bounds.bounds or (0, 0, 0, 0)
    bbox = (floor(box[0]), floor(box[1]), ceil(box[2]), ceil(box[3]))

    class Outline(BasePen):
        def __init__(self):
            super().__init__(glyph_set)
            self.commands = [f'{width} 0 {" ".join(map(str,bbox))} d1']

        def command(self, op, *points):
            self.commands.append(' '.join(f'{float(v):.4f}' for p in points for v in p)+' '+op)

        def _moveTo(self, p):
            self.command('m', p)

        def _lineTo(self, p):
            self.command('l', p)

        def _curveToOne(self, p1, p2, p3):
            self.command('c', p1, p2, p3)

        def _closePath(self):
            self.commands.append('h')

        def _endPath(self):
            self.commands.append('h')

    pen = Outline()
    glyph_set[name].draw(pen)
    return ('\n'.join(pen.commands)+'\nf\n').encode('ascii'), bbox


def _stream(data):
    return f'<< /Length {len(data)} >>\nstream\n'.encode('ascii')+data+b'endstream'


def _unicode_fonts(font, chars, add):
    """Embed only used glyph outlines as Type3 resources and explicit ToUnicode.

    This embeds document artwork, not a redistributable standalone font file.
    Each font has at most 255 one-byte character codes. Reuse glyphs on all pages.
    """
    cmap = font.getBestCmap()
    metrics = font['hmtx'].metrics
    glyph_set = font.getGlyphSet()
    resources = []
    codes = {}
    for start in range(0, len(chars), 255):
        group = chars[start:start+255]
        name = f'U{len(resources)+1}'
        procedures = []
        widths = []
        mappings = []
        boxes = []
        for code, char in enumerate(group, 1):
            glyph = cmap[ord(char)]
            width = metrics[glyph][0]
            stream, box = _glyph_stream(glyph_set, glyph, width)
            boxes.append(box)
            gid = add(_stream(stream))
            procedures.append(f'/g{code} {gid} 0 R')
            widths.append(str(width))
            mappings.append(f'<{code:02X}> <{char.encode("utf-16-be").hex().upper()}>')
            codes[char] = (name, code)
        sections = ['% CID Unicode map', '/CIDInit /ProcSet findresource begin',
                    '12 dict begin', 'begincmap',
                    '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def',
                    '/CMapName /NetConfigUnicode def', '/CMapType 2 def',
                    '1 begincodespacerange', '<00> <FF>', 'endcodespacerange']
        for offset in range(0, len(mappings), 100):
            chunk = mappings[offset:offset+100]
            sections.extend([f'{len(chunk)} beginbfchar', *chunk, 'endbfchar'])
        sections.extend(['endcmap', 'CMapName currentdict /CMap defineresource pop', 'end', 'end', ''])
        unicode_id = add(_stream('\n'.join(sections).encode('ascii')))
        bbox = ' '.join(map(str,(min(b[0] for b in boxes), min(b[1] for b in boxes),
                                 max(b[2] for b in boxes), max(b[3] for b in boxes))))
        differences = ' '.join(f'/g{code}' for code in range(1,len(group)+1))
        font_id = add((f'<< /Type /Font /Subtype /Type3 /Name /{name} '
                       f'/FontBBox [{bbox}] /FontMatrix [0.001 0 0 0.001 0 0] '
                       f'/CharProcs << {" ".join(procedures)} >> '
                       f'/Encoding << /Type /Encoding /Differences [1 {differences}] >> '
                       f'/FirstChar 1 /LastChar {len(group)} /Widths [{" ".join(widths)}] '
                       f'/Resources << >> /ToUnicode {unicode_id} 0 R >>').encode('ascii'))
        resources.append(f'/{name} {font_id} 0 R')
    return resources, codes


def _wrap(value, widths):
    if not widths:
        return textwrap.wrap(value, width=WIDTH, expand_tabs=False,
                             replace_whitespace=False, drop_whitespace=False) or ['']
    # The existing 94 Courier cells occupy 507.6 points at 9 pt. Measure glyph
    # advances in the same units, preserving every character across line wraps.
    result = []
    piece = []
    used = 0
    for char in value:
        width = widths[char]
        if piece and used+width > WIDTH*600:
            result.append(''.join(piece))
            piece, used = [], 0
        piece.append(char)
        used += width
    result.append(''.join(piece))
    return result


def _text(value, codes):
    # Use hex codes for Unicode and escaped literals for ASCII. Report content
    # cannot inject operators, resources, or arbitrary PDF objects.
    result = []
    current = None
    buf = []
    def flush():
        if not buf:
            return
        encoded = _literal(''.join(buf)) if current == 'F1' else '<'+''.join(buf)+'>'
        result.append(f'/{current} 9 Tf {encoded} Tj')
    for char in value:
        font, item = (codes[char][0], f'{codes[char][1]:02X}') if codes else ('F1', char)
        if font != current:
            flush()
            current, buf = font, []
        buf.append(item)
    flush()
    return ' '.join(result)+' T*'


def render_rows(rows, columns, max_bytes, *, notes=()):
    """Render every populated field, or refuse the whole export at the budget."""
    values = ['Site SLA report',
              'Blank fields are unavailable; missing evidence is not success.',
              'Observed Down intervals have incomplete boundaries and may be truncated.',
              'Uncontracted time has no guessed denominator; no combined target decision.',
              'Controls and backslashes use reversible escape notation.', *notes]
    # Bound text accumulation independently of fonts and PDF object overhead.
    # Every retained character consumes at least one output byte or escaped code.
    text_size = sum(len(v) for v in values)
    for number, row in enumerate(rows, 1):
        header = f'--- Record {number} ---'
        text_size += len(header)
        if text_size > max_bytes:
            raise ValueError('Export byte budget exceeded; choose a smaller report period.')
        values.extend(['', header])
        for key in columns:
            if row.get(key) is not None and row[key] != '':
                value = key+': '+_display(row[key])
                text_size += len(value)
                if text_size > max_bytes:
                    raise ValueError('Export byte budget exceeded; choose a smaller report period.')
                values.append(value)
    chars = sorted({c for value in values for c in value if not _base(c)})
    # No unshaped combining/RTL text is passed off as a faithful glyph rendering.
    if any(unicodedata.category(c).startswith('M') or unicodedata.bidirectional(c) in ('R','AL','AN') for c in chars):
        raise ValueError(_GLYPH_ERROR)
    font = _open_font() if chars else None
    try:
        widths = {}
        if font is not None:
            values.insert(5, 'Unicode outlines: Noto Sans CJK TC (SIL OFL 1.1).')
            chars = sorted({c for value in values for c in value})
            cmap = font.getBestCmap()
            if any(ord(c) not in cmap or cmap[ord(c)] == '.notdef' for c in chars):
                raise ValueError(_GLYPH_ERROR)
            widths = {c:font['hmtx'].metrics[cmap[ord(c)]][0] for c in chars}
        pages = [[]]
        for value in values:
            for piece in _wrap(value, widths):
                if len(pages[-1]) == LINES:
                    if len(pages) >= MAX_PAGES:
                        raise ValueError('PDF page budget exceeded; choose a smaller report period.')
                    pages.append([])
                pages[-1].append(piece)
        objects = [b'<< /Type /Catalog /Pages 2 0 R >>', None,
                   b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>']
        object_bytes = sum(len(x) for x in objects if x is not None)
        def add(obj):
            nonlocal object_bytes
            object_bytes += len(obj)
            if object_bytes > max_bytes:
                raise ValueError('Export byte budget exceeded; choose a smaller report period.')
            objects.append(obj)
            return len(objects)
        resources, codes = _unicode_fonts(font, chars, add) if font else ([], {})
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(_FONT_ERROR) from exc
    finally:
        if font is not None:
            font.close()
    kids = []
    resource_text = ' '.join(['/F1 3 0 R', *resources])
    for index, page in enumerate(pages, 1):
        pid = len(objects)+1
        kids.append(f'{pid} 0 R')
        add(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] '
            f'/Resources << /Font << {resource_text} >> >> /Contents {pid+1} 0 R >>'.encode('ascii'))
        stream = ('BT /F1 9 Tf 11 TL 36 806 Td '+_literal(f'Site SLA report | Page {index} / {len(pages)}')
                  +' Tj T* T* '+ ' '.join(_text(value,codes) for value in page)+' ET\n').encode('ascii')
        add(_stream(stream))
    objects[1] = f'<< /Type /Pages /Count {len(kids)} /Kids [{" ".join(kids)}] >>'.encode('ascii')
    out = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f'{i} 0 obj\n'.encode('ascii')+obj+b'\nendobj\n')
        if len(out) > max_bytes:
            raise ValueError('Export byte budget exceeded; choose a smaller report period.')
    xref = len(out)
    out.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode('ascii'))
    for offset in offsets[1:]:
        out.extend(f'{offset:010d} 00000 n \n'.encode('ascii'))
    out.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode('ascii'))
    if len(out) > max_bytes:
        raise ValueError('Export byte budget exceeded; choose a smaller report period.')
    return bytes(out)
