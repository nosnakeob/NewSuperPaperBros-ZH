/* SPDX-License-Identifier: MIT
 * New Super Paper Bros. v1.0.8, R8PE01 revision 0, mod API 1.
 * The mod owns no save data. All mappings come from the local conversion.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "spm_mod_api.h"

enum { GLYPHS = 2039, LEAD_BLANK = 2039, METRIC_BLANK = 2040,
       KEY_BASE = 2048, KEY_COUNT = 113, PIXELS = 12384 + 256,
       PAGE_BYTES = 512 * 1024 / 2, TEXOBJ_SIZE = 32 };
static const SpmModApi *api;
static uint16_t glyphs[GLYPHS], keys[256];
static uint32_t alloc, draw_start, init_tex, load_tex, font_base, objects, active_page;
static uint32_t pages, page_cells, font_size;
static int pending = -1, loaded;

static int read_table(const char *folder) {
    wchar_t path[4096];
    unsigned char used[GLYPHS] = {0};
    if (!folder || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                                        folder, -1, path, 4080)) return 0;
    if (wcscat_s(path, 4096, L"/glyphs.bin")) return 0;
    FILE *file = NULL;
    if (_wfopen_s(&file, path, L"rb")) return 0;
    char tag[4];
    unsigned char codes[KEY_COUNT];
    int ok = fread(tag, 1, 4, file) == 4 &&
             (!memcmp(tag, "ZK16", 4) || !memcmp(tag, "ZK24", 4)) &&
             fread(glyphs, 1, sizeof glyphs, file) == sizeof glyphs &&
             fread(codes, 1, sizeof codes, file) == sizeof codes && fgetc(file) == EOF;
    fclose(file);
    if (!ok) return 0;
    pages = tag[2] == '2' ? 3 : 2;
    page_cells = pages == 3 ? (512 / 24) * (1024 / 24) : 2048;
    font_size = PIXELS + pages * PAGE_BYTES;
    for (int i = 0; i < KEY_COUNT; ++i) {
        if (!codes[i] || (i && codes[i] <= codes[i-1])) return 0;
        keys[codes[i]] = (uint16_t)(KEY_BASE + i);
    }
    for (int i = 0; i < GLYPHS; ++i) {
        if (glyphs[i] >= GLYPHS || used[glyphs[i]]) return 0;
        used[glyphs[i]] = 1;
    }
    return 1;
}

/* A larger BFN in the US main heap would displace the fixed REL allocation.
 * Only redirect the first matching allocation during startup. */
static int font_storage(SpmCpu *cpu, void *user) {
    (void)user;
    uint32_t *r = api->gpr(cpu);
    if (!loaded && r[3] == 0 && r[4] == font_size) {
        r[3] = 4; /* spare MEM1 heap on US Rev 0 */
        loaded = 1;
        api->log("SPM-ZH: font heap selected");
        /* Keep texture objects in our allocation, beyond the DVD read. */
        r[4] += pages * TEXOBJ_SIZE;
        font_base = api->call_original(cpu, alloc);
        return 1;
    }
    return 0;
}

/* US DrawPos already wraps rows modulo GLY1.rows, but never changes pages.
 * Switch the texture at draw time, not when measuring/decoding the string. */
static int font_page(SpmCpu *cpu, void *user) {
    (void)user;
    if (!font_base) return 0;
    uint32_t *r = api->gpr(cpu);
    uint32_t glyph = r[3] & 0xffff;
    if ((glyph >= GLYPHS && glyph < KEY_BASE) || glyph >= KEY_BASE + KEY_COUNT) return 1;
    uint32_t page = glyph / page_cells;
    if (page == active_page) return 0;
    if (!objects) {
        objects = font_base + font_size;
        uint32_t pixels = font_base + PIXELS;
        for (uint32_t i = 0; i < pages; ++i) {
            uint32_t args[] = {objects + i * TEXOBJ_SIZE, pixels + i * PAGE_BYTES,
                               512, 1024, 0, 0, 0, 0}; /* I4, clamp, no mipmaps */
            api->call(cpu, init_tex, args, 8);
        }
    }
    uint32_t args[] = {objects + page * TEXOBJ_SIZE, 0};
    api->call(cpu, load_tex, args, 2);
    active_page = page;
    return 0;
}

/* The US renderer sees one byte per call. The prefix occupies zero pixels.
 * Keeping the two byte ranges disjoint lets us recover after interruptions. */
static int decode(SpmCpu *cpu, void *user) {
    (void)user;
    if (!loaded) return 0;
    uint32_t *r = api->gpr(cpu);
    uint32_t ch = r[3] & 0xffff;
    if (ch >= 0xff80) ch &= 0xff;
    int prefix = pending;
    pending = -1;
    if (prefix >= 0 && ch >= 160 && ch < 224) {
        uint32_t slot = (uint32_t)prefix + ch - 160;
        r[3] = slot < GLYPHS ? glyphs[slot] : 0;
    } else if (ch < 256 && keys[ch]) {
        r[3] = keys[ch];
    } else if ((ch >= 128 && ch < 160) || ch == 0xf7 || ch == 0xf8) {
        /* The old 0x8c / 0x9c prefixes are the US OE ligature keys. */
        uint32_t lead = ch == 0xf7 ? 12 : ch == 0xf8 ? 28 : ch - 128;
        pending = (int)lead * 64;
        r[3] = LEAD_BLANK;
    } else if (ch == ':') {
        r[3] = 76; /* full-width colon */
    } else if (ch == 188 || ch == 189) {
        r[3] = METRIC_BLANK; /* prevent US setup from changing the space width */
    } else {
        return 0;
    }
    return 1;
}

/* Scale only the text pass. Restore the shared constant before returning. */
static int font_matrix(SpmCpu *cpu, void *user) {
    (void)user;
    if (!loaded) return 0;
    uint32_t addr = api->gpr(cpu)[2] - 0x35dc;
    active_page = 0; /* DrawStart binds the game's original first texture. */
    float scale = api->read_f32(addr);
    if (scale != 1.0f / 256) return 0;
    api->write_f32(addr, 1.0f / 1024);
    api->call_original(cpu, draw_start);
    api->write_f32(addr, scale);
    return 1;
}

SPM_MOD_EXPORT int spm_mod_init(const SpmModApi *a) {
    if (!a || a->version != 1 || a->region != 0) return 0;
    if (!read_table(a->mod_folder)) {
        a->log("SPM-ZH: missing or invalid glyphs.bin; rebuild the entire mod");
        return 0;
    }
    api = a;
    alloc = a->find_function("__memAlloc");
    uint32_t map = a->find_function("JUTFont_CodeToGlyph");
    draw_start = a->find_function("JUTFont_DrawStart");
    uint32_t draw = a->find_function("_JUTFont_DrawPos");
    init_tex = a->find_function("GXInitTexObj");
    load_tex = a->find_function("GXLoadTexObj");
    if (!draw || !init_tex || !load_tex || !a->hook(draw, font_page, NULL)) return 0;
    a->log(pages == 3 ? "SPM-ZH: 24x24, 3 pages, US keyboard" :
                        "SPM-ZH: 16x16, 2 pages, US keyboard");
    return alloc && map && draw_start &&
           a->hook(draw_start, font_matrix, NULL) &&
           a->hook(map, decode, NULL) &&
           a->hook(alloc, font_storage, NULL);
}
