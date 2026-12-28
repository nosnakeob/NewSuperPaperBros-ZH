"""Append the missing US name-entry keys to the player's ACG font."""
# SPDX-License-Identifier: MIT
import struct

from font24 import PAGE, PIXELS, fit_height, write_tile

# The US keyboard assigns 0xD0 and 0xDE to a heart and a star. Keep the
# original US bitmaps for these slots instead of assuming Unicode semantics.
# Keep the other 68 printable keys in the same typeface, including in the
# entered name. A space still uses the regular ACG space advance.
KEYS = (b"!&,-./0123456789?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        + "Œœ¡¿ÀÁÄÇÈÉÌÍÐÑÒÓÖÙÚÜÞßàáâäçèéêëìíîïñòóôöùúûü".encode("cp1252"))
FIRST = 2048  # leave the entire first 16x16 page intact for texture packs
WID_EXTRA = 256  # 128 extra WID1 entries, preserving 32-byte GX alignment


def us_map(source):
    """Read both dense and sparse MAP1 blocks in the verified Rev 0 BFN."""
    offset = 416
    result = {}
    while offset < 992:
        tag, length, kind, low, high, count = struct.unpack_from(">4sI4H", source, offset)
        if tag != b"MAP1" or length < 16 or offset + length > 992:
            raise ValueError("Invalid US font map")
        if kind == 2:
            result.update(zip(range(low, high + 1),
                              struct.unpack_from(f">{count}H", source, offset + 16)))
        elif kind == 3:
            result.update(struct.iter_unpack(">HH", source[offset+16:offset+16+count*4]))
        offset += length
    if not set(KEYS).issubset(result):
        raise ValueError("US font is missing name-entry glyphs")
    return result


def key_tile(source, glyph, size):
    """Read GX I4, including proportional side bearings and accent marks."""
    left, advance = source[76 + glyph * 2:78 + glyph * 2]
    row, col = divmod(glyph, 21)
    base = 1024 + row * 6144 + col * 96
    tile = bytearray(24 * 24)
    for y in range(24):
        for x in range(24):
            v = source[base + (y//8)*2048 + (x//8)*32 + (y%8)*4 + (x%8)//2]
            tile[y*24+x] = v & 15 if x % 2 else v >> 4
    tile = fit_height(tile)
    if size == 24:
        return left, advance, tile
    # Resample the visible rectangle only. Keep the skipped rows and the
    # outer filtering rows empty, just as for the large font.
    width = (advance * 2 + 1) // 3
    small = bytearray(256)
    for y in range(12):
        sy = 3 + (y * 20) // 12
        for x in range(width):
            sx = left + (x * advance) // width
            src = sy * 24 + sx
            small[(3+y)*16+x] = (tile[src] + tile[src+1] + tile[src+24] + tile[src+25] + 2) // 4
    return 0, width, small


def extend(font, source, size):
    mapping = us_map(source)
    pages = 2 if size == 16 else 3
    font[4160:4160] = bytes(WID_EXTRA)
    start = PIXELS + WID_EXTRA
    if size == 16:
        font.extend(bytes(PAGE))
    last = FIRST + len(KEYS) - 1
    struct.pack_into(">II", font, 8, len(font), 4)
    struct.pack_into(">I", font, 68, 4096 + WID_EXTRA)
    struct.pack_into(">H", font, 74, last)
    struct.pack_into(">IHH", font, start - 28, 32 + pages * PAGE, 0, last)
    for index, code in enumerate(KEYS, FIRST):
        left, width, tile = key_tile(source, mapping[code], size)
        struct.pack_into("BB", font, 76 + 2 * index, left, width)
        write_tile(font, index, tile, size, start)
    return font
