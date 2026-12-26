/* SPDX-License-Identifier: MIT
 * New Super Paper Bros. v1.0.8, R8PE01 revision 0, mod API 1.
 * The mod owns no save data. All mappings come from the local conversion.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include "spm_mod_api.h"

enum { GLYPHS = 2039, LEAD_BLANK = 2039, METRIC_BLANK = 2040, FONT_SIZE = 274528 };
static const SpmModApi *api;
static uint16_t glyphs[GLYPHS];
static uint32_t draw_start;
static int pending = -1, loaded;

static int read_table(const char *folder) {
    wchar_t path[4096];
    unsigned char used[GLYPHS] = {0};
    if (!folder || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                                        folder, -1, path, 4080)) return 0;
    if (wcscat_s(path, 4096, L"/glyphs.bin")) return 0;
    FILE *file = NULL;
    if (_wfopen_s(&file, path, L"rb")) return 0;
    /* Little-endian uint16_t on Windows x64. */
    int ok = fread(glyphs, 1, sizeof glyphs, file) == sizeof glyphs && fgetc(file) == EOF;
    fclose(file);
    if (!ok) return 0;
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
    if (!loaded && r[3] == 0 && r[4] == FONT_SIZE) {
        r[3] = 4; /* spare MEM1 heap on US Rev 0 */
        loaded = 1;
        api->log("SPM-ZH: font heap selected");
    }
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
    if (ch >= 128 && ch < 160) {
        pending = (int)(ch - 128) * 64;
        r[3] = LEAD_BLANK;
    } else if (prefix >= 0 && ch >= 160 && ch < 224) {
        uint32_t slot = (uint32_t)prefix + ch - 160;
        r[3] = slot < GLYPHS ? glyphs[slot] : 0;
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
    uint32_t alloc = a->find_function("__memAlloc");
    uint32_t map = a->find_function("JUTFont_CodeToGlyph");
    draw_start = a->find_function("JUTFont_DrawStart");
    return alloc && map && draw_start &&
           a->hook(draw_start, font_matrix, NULL) &&
           a->hook(map, decode, NULL) &&
           a->hook(alloc, font_storage, NULL);
}
