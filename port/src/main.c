/*
 * ActRaiser2 — desktop host shim.
 *
 * Identity and hooks, nothing else. The host itself is the framework's
 * (snesrecomp/runner/src/desktop/host_main.h), with the start screen and the
 * settings menu shared with Quintet Enhanced Recomp in place of its launcher: ROM
 * resolution and digest checks, config.ini and keybinds.ini, the window and
 * the SDL / OpenGL presenters, audio, gamepads, the in-game save-state
 * browser and rewind filmstrip, the OSD, the pacing clock, crash handlers and
 * the post-mortem report, mod packages, Generate & rebuild, and the netplay
 * barrier when the project is built with it. A fix there reaches this
 * project on a submodule pull; nothing in this file needs to change for it.
 *
 * This file used to BE the host -- a ~700-line copy made at scaffold time --
 * so every project scaffolded before a fix kept the bug. Two ports of the
 * same game, a week apart, had different hosts.
 *
 * Nothing here ever ships a ROM. The player supplies one; the host makes
 * that easy (the start screen, then positional argument, then a copy beside the
 * executable, then the rom.cfg cache, then a file picker) and checks what it
 * is handed against the digests in rom_identity.txt.
 *
 * Grow this file only with what is specific to THIS title: a custom
 * presenter (prepare_frame / draw_frame), an SPC player, a pacing rule
 * (keep_pacing_debt), a Mods provider. See SnesDesktopHostGame for the
 * complete list of hooks and what each is for.
 */

#include "game_host.h"
#include "build_number.h"
#include "god_mode.h"
#include "smooth_crouch.h"
#include "fine_map.h"
#include "pace.h"
#include "keep_place.h"
#include "quintet_menu.h"
#include "start_screen.h"
#include "widescreen.h"
#include "game_rtl.h"
#include "snesrecomp_rom_identity.h"  /* generated from rom_identity.txt */

#ifndef __ANDROID__
#define SDL_MAIN_HANDLED 1
#endif
#include "desktop/sdl_compat.h"
#include "common_rtl.h"
#include "desktop/config.h"
#include "snes_osd.h"
#include "snes_overlay_draw.h"
#include "snes/cart.h"
#include "snes/snes.h"
#include <stdlib.h>
#include <string.h>
#ifdef __ANDROID__
/* SDLActivity loads libmain.so and dlsyms its SDL_main. */
#define main SDL_main
#endif

#ifdef __ANDROID__
#include "android_glue.h"
#endif

#ifndef SNES_GAME_VERSION
#define SNES_GAME_VERSION "dev"
#endif

extern const QmGame kMenuGame;

/* For our tests only, with AR2_TEST_STEADY=1: the same change in memory as rom_for_test() in tools/ref.py, so that
 * button routes found in Snes9x fit here too. */
static void Steady(void) {
    static int done;
    if (done++) return;
    const char *on = getenv("AR2_TEST_STEADY");
    uint8_t *wait = g_snes->cart->rom + 0xbde0;
    if (on && *on == '1' && !memcmp(wait, "\xaf\x10\x42\x00\xaf\x10\x42\x00", 8)) memset(wait, 0xea, 4);
}

/* Many small controllers have no stick to click, so Select + L3 is not enough: Select and Start held for a second
 * open the settings too (from the U.N. Squadron port). Read after remapping, so it follows the player's own buttons. */
void snesrecomp_open_game_menu(void);
void snesrecomp_window_shot(const char *path);
static void MenuHold(void) {
    static Uint32 since;          /* real time, not pictures: these come faster at fast forward and slower on a slow device */
    static int done;
    const uint32_t both = SNES_PAD_SELECT | SNES_PAD_START;
    if ((RtlGetPadState(0) & both) != both) { since = 0; done = 0; return; }
    if (!since) since = SDL_GetTicks() | 1;
    if (!done && (int32_t)(SDL_GetTicks() - since) >= 1000)          /* signed: since may be one ahead of the clock */ { done = 1; snesrecomp_open_game_menu(); }
}

/* With a controller nothing on the screen tells how to open the settings (the user looked for them in build 9), so every
 * start says it once. Not in runs without a screen: tests compare pictures. */
static void MenuHint(void) {
    static int frame;
    const char *driver = getenv("SDL_VIDEODRIVER"), *shot = getenv("AR2_TEST_HINT");      /* a file for a picture with the hint */
    enum { kHint = 90, kShot = 360, kGod = 470 };
    if (frame >= kGod) return;
    frame++;
    if (shot && frame == kShot) snesrecomp_window_shot(shot);
    if (!shot && driver && !strcmp(driver, "dummy")) return;
    if (frame == kGod && GodMode_Get(NULL)) snes_osd_push("GOD MODE is on (Game options)", 5000);      /* it is kept from one start to the next */
    if (frame != kHint || Qm_Opened()) return;
    int pad = 0;
    for (int i = 0; i < SDL_NumJoysticks() && !pad; i++) pad = SDL_IsGameController(i);
#ifdef __ANDROID__
    snes_osd_push(pad ? "Menu: hold Select + Start" : Qm_ButtonState() ? "Menu: the MENU button" : "Menu: the Back button", 6000);
#else
    snes_osd_push(pad ? "Menu: hold Select + Start" : Qm_TouchScreen() && Qm_ButtonState() ? "Menu: the MENU button" : "Menu: Esc", 6000);
#endif
}

/* Before the controllers are opened, and after every frame, because a remapping reads the settings file again. */
static void Seats(struct SDL_Window *window) {
    (void)window;
    /* One player: the second seat plays player 1 too (OnePlayer in host_main.c), so it is open to any controller: one that
     * SDL counts as the second, or one beside a handheld's own buttons. */
    g_config.enable_gamepad[1] = true;
    g_config.player_guid[1][0] = 0;
#ifdef __ANDROID__
    /* The launcher ties player 1 to one device, or to the keyboard, and the host then ignores every other controller
     * (found by the Cybernator port). On a phone any controller plays. */
    g_config.enable_gamepad[0] = true;
    g_config.player_guid[0][0] = 0;
#endif
}

#ifdef __ANDROID__
/* A phone held upright: MENU at the top left, then the picture, the other buttons below it. The numbers are those of PadLayout.java, strip(). */
static void PictureTop(int frame_w, int frame_h, int screen_w, int screen_h, SnesDisplayViewport *viewport) {
    const float by_height = .05f * (float)screen_h, by_width = .14f * (float)screen_w;
    const int top = (int)(by_height > by_width ? by_height : by_width);
    (void)frame_w; (void)frame_h;
    if ((float)screen_w < (float)screen_h * 1.15f && viewport->y > top) viewport->y = top;
}
#endif

/* Sideways the touch buttons stand at both ends (PadLayout.java: .41 of the height, or the space beside the picture). The menu gets the
 * room between them; not with a controller. AR2_TEST_PHONE=1: the same on a PC. (From the Demon's Crest port.) */
static int MenuRoom(int w, int h) {
#ifdef __ANDROID__
    const bool touch = AndroidGlue_Touch() != 0;
#else
    const bool touch = getenv("AR2_TEST_PHONE") != NULL;
#endif
    if (!touch || w * 100 < h * 115) return 0;
    const double side = (w - h / .75) / 2, column = side > .41 * h ? side : .41 * h;
    return (int)(w - 2 * column + .5);
}

static const char kNumber[] = AR2_NUMBER_ALONE;
static void MenuFrame(const SnesDesktopHostFrameStats *stats) {
    (void)stats;
    Steady();
    Qm_Frame();
    MenuHold();
    MenuHint();
    GodMode_Frame();
    Seats(NULL);
#ifdef __ANDROID__
    AndroidGlue_Frame();
    static int known;          /* going on after Android closed the app passes by the start screen */
    if (!known++) KeepPlace_Game(ROM_ZIP_WANTED_CRC, kNumber + 1);
#endif
}
/* Our own start screen, shared with Quintet Enhanced Recomp, in place of recomp-ui's launcher. */
static const StartGame *Start(void) {
    static StartGame g = { .title = "ACTRAISER 2", .version = kNumber + 1, .rom_name = "ActRaiser 2 (USA)",
                           .rom_crc = ROM_ZIP_WANTED_CRC, .label = 0x420084, .stripe = 0xAD0000,
                           .repo = "ucraneo83/ActRaiser2", .package = "ActRaiser2" };      /* no save file: the game has passwords */
    g.palette = kMenuGame.palette;
    (void)Qm_AcceptRight();                 /* takes over what an older build kept elsewhere */
    return &g;
}
static int StartSkipped(const char *known) { return StartScreen_Skipped(Start(), known); }
static int StartShow(const char *known, char *rom, size_t cap) {
    const int act = StartScreen_Run(Start(), known, rom, cap);
    (void)Qm_AcceptRight();
    return act;
}

static void Settings(void) { FineMap_Config(); Pace_Config(); }

static void Forget(void) {
    ReducedFlashingForget();
    GodMode_Forget();
    SmoothCrouch_Forget();
#ifdef AR2_WIDESCREEN
    Widescreen_Forget();
#endif
}

SnesDesktopHostGame g_game_host = {
    .display_name        = "ActRaiser 2",
    .window_title        = "ActRaiser 2",
    .region              = SNESRECOMP_ROM_REGION,
    .rom_file            = SNESRECOMP_ROM_FILE,
    .expected_sha256_hex = SNESRECOMP_ROM_EXPECTED_SHA256,
    .expected_crc32_hex  = SNESRECOMP_ROM_EXPECTED_CRC32,
    .game_id             = SNESRECOMP_ROM_GAME_ID,
    .build_version       = AR2_VERSION,
    .game_info           = &kGameInfo,
    .num_players         = 1,
    /* No sram_path: the game keeps no battery save, only passwords. */
    .on_reset            = Forget,
    .after_config        = Settings,
    .on_shutdown         = Qm_Leave,          /* the machine still stands: the place for CONTINUE */
    .opengl_not_shown    = FineMap_Unseen,
#ifdef AR2_WIDESCREEN
    .widescreen_supported = 1,
    .native_widescreen   = 1,
    .prepare_frame       = Widescreen_PrepareFrame,
    .window_base_width   = Widescreen_WindowBaseWidth,
    .begin_sim_frame     = Widescreen_BeginSimFrame,
    .finish_frame        = Widescreen_FinishFrame,
#endif
    /* The settings menu: Select + L3, Select + Start held, Escape or Insert. */
    .after_run_frame     = MenuFrame,
    .menu_hotkey         = SDLK_INSERT,
    .menu_button         = Qm_Button,
    .menu_button_press   = Qm_ButtonPress,
    .fast_forward        = Qm_Fast,
    .fast_key            = Qm_FastKey,
    .attach_window       = Seats,
    .menu_open           = Qm_Open,
    .menu_open_states    = Qm_OpenStates,
    .menu_is_open        = Qm_IsOpen,
    .menu_event          = Qm_Event,
    .menu_panel          = Qm_Panel,
    .menu_room           = MenuRoom,
    .menu_accept_right   = Qm_AcceptRight,
    .start_screen        = StartShow,
    .start_skipped       = StartSkipped,
#ifdef __ANDROID__
    .compute_viewport    = PictureTop,
#endif
};

#ifndef __ANDROID__
#undef main   /* desktop: keep plain main() even if SDL_main.h remapped it */
#endif
int main(int argc, char **argv)
{
    Qm_Install(&kMenuGame);
#ifdef __ANDROID__
    AndroidGlue_Install();
    const int rc = snesrecomp_desktop_main(&g_game_host, argc, argv);
    AndroidGlue_Finish();
    return rc;
#else
    return snesrecomp_desktop_main(&g_game_host, argc, argv);
#endif
}
