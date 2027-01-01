"""Build three 512x1024 I4 pages from the verified ACG font, in its original order."""
# SPDX-License-Identifier: MIT
import hashlib
import struct

PIXELS = 12384  # first byte after the verified GLY1 header
PAGE = 512 * 1024 // 2
COLS, ROWS = 512 // 24, 1024 // 24
CHARSET = "03a261f79d824cf9d8d2b5ba01e80612a575d687799ea4167abbed6d316347af"

# Glyph IDs in the verified ACG map. Long runs of dots and exclamation marks
# are used as pauses. Keep them in the original dialogue box without inserting
# <scale> tags, which affect line breaks during the following page transition.
NARROW = {71: 8, 72: 12, 73: 12, 74: 8, 75: 7, 76: 12, 77: 14, 78: 10,
          81: 16, 82: 12, 83: 12, 84: 10, 85: 10, 133: 7,
          **dict.fromkeys(range(96, 106), 15)}  # full-width digits


def scale_tile(source, index):
    """Unswizzle one 16x16 I4 cell. Interpolate within its edges, never across cells."""
    row, col = divmod(index, 32)
    base = PIXELS + row * 4096 + col * 64
    lines = []
    for y in range(16):
        pos = base + (y // 8) * 2048 + (y % 8) * 4
        line = []
        for byte in source[pos:pos + 4] + source[pos + 32:pos + 36]:
            line.extend((byte >> 4, byte & 15))
        lines.append(line)

    # Map output pixel centers to input coordinates, in sixths of a pixel.
    def stretch(values):
        for x in range(24):
            i, w = divmod(4 * x - 1, 6)
            yield values[max(0, i)] * (6 - w) + values[min(15, i + 1)] * w

    horizontal = [list(stretch(line)) for line in lines]
    vertical = [list(stretch(col)) for col in zip(*horizontal)]
    return bytes((v + 18) // 36 for row in zip(*vertical) for v in row)


def mask_renderer(ttf, charset, hd=False):
    # CP932 codes in MAP1 are placeholders, not Unicode translations.
    chars = "".join(charset.read_text(encoding="utf-8-sig").splitlines())
    if hashlib.sha256(chars.encode()).hexdigest() != CHARSET:
        raise ValueError("Expected ACG char_list.txt in original order (keep the initial space)")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise ValueError("Install Pillow: python -m pip install Pillow") from exc
    # Regular YouYuan is very thin at native resolution. A fractional
    # outline at 4x keeps rounded terminals without a full pixel of bleed.
    scale = 4
    stroke = 3
    cell = 24 * scale
    face = ImageFont.truetype(str(ttf), 22 * scale)
    _, top, _, bottom = face.getbbox("国", stroke_width=stroke)
    baseline = (cell - bottom - top) // 2
    missing = bytes(face.getmask("\U0010ffff"))

    def render(index):
        char = chars[index]
        if char.isspace():
            return Image.new("L", (cell, cell))
        # YouYuan draws U+FF5E as a straight overline. Keep its advance,
        # but use the curved ASCII tilde from the same face for both atlases.
        wave = char == "～"
        if wave:
            char = "~"
        mask = bytes(face.getmask(char))
        if not any(mask) or mask == missing:
            return None
        left, top, right, bottom = face.getbbox(char, stroke_width=stroke)
        # A stroked glyph can exceed the nominal cell by a few pixels.
        # Draw the full outline before shrinking it to avoid clipped strokes.
        width = max(cell, right - left)
        height = max(cell, bottom - top)
        x = (width - left - right) // 2
        y = max(-top, min(height - bottom, baseline))
        image = Image.new("L", (width, height))
        ImageDraw.Draw(image).text((x, y), char, font=face, fill=255, stroke_width=stroke)
        if wave:
            ink = image.crop(image.getbbox()).resize((84, 24), Image.Resampling.LANCZOS)
            image = Image.new("L", (cell, cell))
            image.paste(ink, (6, 36))
        if not hd and image.size != (24, 24):
            return image.resize((24, 24), Image.Resampling.LANCZOS)
        return image

    return render


def rasterizer(ttf, charset):
    render_mask = mask_renderer(ttf, charset)

    def render(index):
        image = render_mask(index)
        if image is None:
            return None
        return bytes((v + 8) // 17 for v in image.tobytes())

    return render


def fit_width(tile, width):
    """The renderer samples only WID1.width columns. Keep the entire ink inside."""
    columns = [x for x in range(24) if any(tile[x::24])]
    if not columns:
        return tile
    start, end = columns[0], columns[-1] + 1
    span = end - start
    result = bytearray(576)
    if span < width:
        pad = (width - span) // 2
        for row in range(0, 576, 24):
            result[row + pad:row + pad + span] = tile[row + start:row + end]
    else:
        # Linear resampling, using the same source columns for each scanline.
        for x in range(width):
            left, weight = divmod((2 * x + 1) * span - width, 2 * width)
            right = min(left + 1, span - 1)
            for row in range(0, 576, 24):
                a, b = tile[row + start + left], tile[row + start + right]
                result[row + x] = a + ((b - a) * weight + width) // (2 * width)
    return result


def fit_height(tile):
    """US DrawPos skips rows 0 and 1. Leave rows 2 and 23 clear for filtering."""
    rows = [y for y in range(24) if any(tile[y * 24:(y + 1) * 24])]
    if not rows:
        return tile
    top, bottom = rows[0], rows[-1]
    height = bottom - top + 1
    result = bytearray(576)
    if height <= 20:
        # Translate the baseline one pixel down. Preserve punctuation and
        # descenders instead of vertically centering each ink box.
        start = max(3, min(top + 1, 23 - height))
        result[start * 24:(start + height) * 24] = tile[top * 24:(bottom + 1) * 24]
    else:
        # Interpolate tall glyphs with both endpoints fixed so the first
        # and last strokes survive even if they are a single pixel thick.
        for y in range(20):
            dy, weight = divmod(y * (height - 1), 19)
            src = (top + dy) * 24
            dst = (3 + y) * 24
            for x in range(24):
                a = tile[src + x]
                b = tile[src + 24 + x] if weight else a
                result[dst + x] = a + ((b - a) * weight + 9) // 19
    return result


def write_tile(font, index, pixels, start=PIXELS):
    size = 24
    cols = 512 // size
    page, cell = divmod(index, cols * (1024 // size))
    row, col = divmod(cell, cols)
    base = start + page * PAGE + row * size * 256 + col * size * 4
    # GX I4 stores 8x8 blocks, high nibble first, 64 blocks per texture row.
    for y in range(size):
        pos = base + (y // 8) * 2048 + (y % 8) * 4
        for x in range(0, size, 2):
            p = size * y + x
            font[pos + (x // 8) * 32 + (x % 8) // 2] = pixels[p] * 16 + pixels[p + 1]


def enlarge(source, count, ttf, charset):
    render = rasterizer(ttf, charset)
    font = source[:PIXELS] + bytearray(3 * PAGE)
    # The source advertises 11 blocks but contains just INF1/WID1/MAP1/GLY1.
    struct.pack_into(">II", font, 8, len(font), 4)
    struct.pack_into(">I4HI5H", font, PIXELS - 28, 32 + 3 * PAGE, 0, count + 1,
                     24, 24, PAGE, 0, COLS, ROWS, 512, 1024)
    fallbacks = 0
    for i in range(count):
        pos = 76 + i * 2
        # Keep 24px height. 19px full-width advance fits 20 characters.
        width = min(NARROW.get(i, 19), (source[pos + 1] * 3 + 1) // 2)
        tile = render(i)
        if tile is None:
            fallbacks += 1
            tile = scale_tile(source, i)
        font[pos:pos + 2] = bytes((0, width))
        write_tile(font, i, fit_height(fit_width(tile, width)))
    print(f"Rendered {count - fallbacks} cells from font, scaled {fallbacks} from BFN")
    return font
