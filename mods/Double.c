#include "spm_mod_api.h"
#include <stdint.h>

// Only change the delta. Let the game handle its caps and statistics.
static const SpmModApi* api;
static int ready;
static int reward(SpmCpu* cpu, void* user) {
    (void)user;
    uint32_t* amount = api->gpr(cpu) + 3;
    if (ready && *amount > 0 && *amount <= 99999999u)
        *amount *= 2;
    return 0;
}
SPM_MOD_EXPORT int spm_mod_init(const SpmModApi* a) {
    api = a;
    if (a->version != SPM_MOD_API_VERSION || a->region != 0) return 0;
    uint32_t coin = a->find_function("pouchAddCoin");
    uint32_t xp = a->find_function("pouchAddXp");
    if (!coin || !xp) return 0;
    if (!a->hook(coin, reward, 0)) return 0;
    // Keep the DLL loaded if the first callback is registered.
    ready = a->hook(xp, reward, 0);
    a->log(ready ? "Double: coins and XP enabled" : "Double: missing XP hook, disabled");
    return 1;
}
