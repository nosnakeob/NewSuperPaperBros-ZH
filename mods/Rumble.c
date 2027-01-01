#include <windows.h>
#include "spm_mod_api.h"
#include <stdbool.h>
#include <stdio.h>

// Observe the game's player-one request, even when the recompiler inlines
// wpadRumbleOn/Off. SDL owns the motor timeout if the game stalls or pauses.
static const SpmModApi* api;
static uint32_t status;
static uint32_t* (*pads)(int*);
static void* (*by_id)(uint32_t);
static void (*release)(void*);
static bool (*motor)(void*, uint16_t, uint16_t, uint32_t);
static uint32_t active;
static int reported;
static void vibrate(int on) {
    if (!on) {
        void* pad = active ? by_id(active) : NULL;
        if (pad) motor(pad,0,0,0);
        active = 0;
        return;
    }
    int count = 0;
    uint32_t* ids = pads(&count);
    for (int i=0; ids && i<count; ++i) {
        void* pad = by_id(ids[i]);
        if (pad && motor(pad, 42000, 32000, 220)) {
            active = ids[i];
            if (reported != 1) api->log("Rumble: first SDL pulse accepted");
            reported = 1;
            break;
        }
    }
    if (!active && !reported) {
        api->log("Rumble: no open SDL pad accepted the request");
        reported = -1;
    }
    release(ids);
}
static void update(SpmCpu* cpu, void* user) {
    (void)user;
    static int previous;
    static ULONGLONG start, last;
    uint32_t channel = 0;
    int on = api->call(cpu,status,&channel,1) == 1;
    ULONGLONG now = GetTickCount64();
    if (on && !previous) start = now;
    if (on && now-start < 2500 && (!previous || now-last >= 120)) {
        vibrate(1);
        last = now;
    }
    if (!on && active && now-start >= 85) vibrate(0);
    previous = on;
}
SPM_MOD_EXPORT int spm_mod_init(const SpmModApi* a) {
    if (a->version != SPM_MOD_API_VERSION || a->region != 0) return 0;
    api = a;
    status = a->find_function("wpadGetRumbleStatus");
    HMODULE sdl = GetModuleHandleW(L"SDL3.dll");
    if (!sdl || !status) return 0;
    pads = (uint32_t* (*)(int*))GetProcAddress(sdl,"SDL_GetGamepads");
    release = (void (*)(void*))GetProcAddress(sdl,"SDL_free");
    by_id = (void* (*)(uint32_t))GetProcAddress(sdl,"SDL_GetGamepadFromID");
    motor = (bool (*)(void*,uint16_t,uint16_t,uint32_t))GetProcAddress(sdl,"SDL_RumbleGamepad");
    if (!pads || !release || !by_id || !motor) return 0;
    a->on_frame(update,NULL);
    a->log("Rumble: Wii player 1 to SDL enabled");
    return 1;
}
