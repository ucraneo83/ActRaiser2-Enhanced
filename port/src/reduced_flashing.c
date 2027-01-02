/* Reduced flashing: on the settings menu's ACCESSIBILITY page; off by default. It is kept where the framework keeps its mods.
 *
 * Taken from the U.N. Squadron recomp of the same maintainer; PolyForm Noncommercial 1.0.0.
 *
 * It connects recomp-ui's flash filter (its file
 * recomp_flash_guard.h) to the finished picture. It changes pixels on their
 * way to the screen and nothing the game can see. While the option is off the
 * host has no draw_frame hook, so the picture takes the same path as before. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "game_host.h"
#include "mod_runtime.h"
#include "recomp_flash_guard.h"
#include "flash_flicker.h"
#include "recomp_launcher.h"
#include "quintet_menu.h"
#include "god_mode.h"
#include "smooth_crouch.h"
#include "fine_map.h"
#include "pace.h"

extern int snes_frame_counter;

static RecompFlashGuard *s_guard;
static uint8_t *s_picture;       /* ordinary memory: the target may be a texture */
static size_t s_capacity;
static int s_frame = -1, s_width, s_height;

/* The filter with Quintet Enhanced Recomp's helper in front (flash_flicker.h): a much smaller step while the
 * picture flickers, and old changes of brightness are forgotten, so that lasting cuts do not fade. */
static FlashFlicker s_flicker;
static int s_limit = kRecompFlashGuardStandard;

static int draw_frame(uint8_t *dst, size_t pitch, const uint8_t *field,
                      int width, int height, double alpha) {
    const size_t row = (size_t)width * 4, bytes = row * (size_t)height;
    (void)alpha;
    if (!s_guard || !field || width < 256 || height <= 0) return 0;
    if (bytes > s_capacity) {
        uint8_t *grown = (uint8_t *)realloc(s_picture, bytes);
        if (!grown) return 0;
        s_picture = grown;
        s_capacity = bytes;
        s_frame = -1;
    }
    /* The host may ask for one frame more than once (pause, thumbnails). The
     * filter counts frames, so it must see each one once. */
    if (s_frame != snes_frame_counter || s_width != width || s_height != height) {
        memcpy(s_picture, field, bytes);
        (void)FlashFlicker_Apply(&s_flicker, s_guard, s_limit, s_picture, width, height, row);
        s_frame = snes_frame_counter;
        s_width = width;
        s_height = height;
    }
    for (int y = 0; y < height; ++y)
        memcpy(dst + (size_t)y * pitch, s_picture + (size_t)y * row, row);
    return 1;
}

/* Reset, a loaded state: the picture before is not the one before this one. */
void ReducedFlashingForget(void) {
    recomp_flash_guard_reset(s_guard);
    memset(&s_flicker, 0, sizeof s_flicker);
    s_frame = -1;
}

static void disable(void) {
    g_game_host.draw_frame = NULL;
    ReducedFlashingForget();
}

static void activate(void) {
    char strength[16] = "";
    int limit = kRecompFlashGuardStandard;
    if (!s_guard) s_guard = recomp_flash_guard_create();
    if (!s_guard) {
        fprintf(stderr, "[reduced flashing] NOT active: out of memory\n");
        return;
    }
    if (snes_mod_runtime_feature_option_value_c("actraiser2.accessibility",
            "reduced-flashing", "strength", strength, sizeof strength) &&
        strcmp(strength, "maximum") == 0)
        limit = kRecompFlashGuardMaximum;
    s_limit = limit;
    ReducedFlashingForget();
    g_game_host.draw_frame = draw_frame;
    fprintf(stderr, "[reduced flashing] active, limit %d\n", limit);
}

/* The settings menu. One setting: it is kept where the Mods page keeps it, and takes effect at once. */
static const char kPackage[] = "actraiser2.accessibility", kFeature[] = "reduced-flashing";

static int is_on(void *ud) { (void)ud; return g_game_host.draw_frame != NULL; }
static void set_on(void *ud, int on) {
    const RecompLauncherCModProvider *mods = snes_mod_runtime_launcher_provider_c();
    (void)ud;
    if (!mods || !mods->feature_enable || !mods->feature_enable(mods->ctx, kPackage, kFeature, on))
        fprintf(stderr, "[reduced flashing] the choice could not be kept\n");
    else
        (void)snes_mod_runtime_save_preferences_c();
    if (on) activate(); else disable();
}
static int get_strength(void *ud) {
    char v[16] = "";
    (void)ud;
    (void)snes_mod_runtime_feature_option_value_c(kPackage, kFeature, "strength", v, sizeof v);
    return strcmp(v, "maximum") == 0;
}
static void set_strength(void *ud, int maximum) {
    const RecompLauncherCModProvider *mods = snes_mod_runtime_launcher_provider_c();
    if (mods && mods->feature_set_option &&
        mods->feature_set_option(mods->ctx, kPackage, kFeature, "strength", maximum ? "maximum" : "standard"))
        (void)snes_mod_runtime_save_preferences_c();
    if (is_on(ud)) activate();
}
static const char *const kStrength[2] = { "STANDARD", "MAXIMUM" };
static const QmItem kItems[] = {
    { .kind = kQm_Toggle, .label = "REDUCED FLASHING", .help = "SOFTENS REPEATED FLASHES", .get = is_on, .set = set_on },
    { .kind = kQm_Choice, .label = "STRENGTH", .help = "MAXIMUM: SINGLE ONES, FADES", .get = get_strength, .set = set_strength,
      .choices = kStrength, .count = 2 },
};
/* GAME OPTIONS */
static const QmItem kGameItems[] = {
    { .kind = kQm_Toggle, .label = "SMOOTH CROUCH SLASH", .help = "HE STAYS DOWN AFTER A SLASH", .get = SmoothCrouch_Get, .set = SmoothCrouch_Set },
    { .kind = kQm_Header, .label = "TESTING MODE" },
    { .kind = kQm_Toggle, .label = "GOD MODE", .help = "NO DAMAGE AND NO DEATH", .get = GodMode_Get, .set = GodMode_Set },
};
static int ini_key(const char *key, int value) { return GodMode_IniKey(key, value) || SmoothCrouch_IniKey(key, value) || FineMap_IniKey(key, value) || Pace_IniKey(key, value); }
static void ini_write(FILE *f) { GodMode_IniWrite(f); SmoothCrouch_IniWrite(f); FineMap_IniWrite(f); Pace_IniWrite(f); }
/* Colours of the game's title screen (docs/DESIGN.md, 4); the stripes and the warning colour are not from it. */
static const QmPalette kTitleScreen = {
    .bg = 0xFF000000u, .stripe = 0xFF0D0C14u, .row = 0xFF420084u, .frame = 0xFFAD0000u, .text = 0xFFFFFFFFu,
    .mid = 0xFF848684u, .dim = 0xFFA5A6C6u, .title = 0xFFE7E7C6u, .sel = 0xFFFFFFFFu, .value = 0xFF42A6C6u,
    .on = 0xFFA5E7C6u, .alarm = 0xFFEF7D57u, .shadow = 0xFF000000u,
};
const QmGame kMenuGame = { .ini = "menu.ini",
#ifdef AR2_WIDESCREEN
                           .shapes = kQmShape_Count,  /* AUTO, 4:3, 16:9 */
                           .shape_rules = 1,          /* AUTO until the player chooses (the user, 2026-12-31: "Auto for all of them"), also after build 16 */
#endif
                           .palette = &kTitleScreen, .start_screen = 1, .playing = GameRtl_Playing, .access_items = kItems, .n_access_items = 2,
                           .items = kGameItems, .n_items = (int)(sizeof kGameItems / sizeof kGameItems[0]), .ini_key = ini_key, .ini_write = ini_write };

SNES_MOD_CONSTRUCTOR(register_reduced_flashing) {
    (void)snes_mod_register_reset_callback(disable);
    (void)snes_mod_register_activation_plugin("actraiser2.reduced-flashing", activate);
}
