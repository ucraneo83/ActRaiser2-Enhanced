/* God mode, for test runs: on the settings menu's GAME OPTIONS page, off by default, kept in menu.ini.
 *
 * Part of the ActRaiser 2 recomp; PolyForm Noncommercial 1.0.0.
 *
 * It works on the game's own memory after every frame and changes no game code. While it is off it writes nothing.
 *  - Hits: the health is filled up again, so a hit still throws the hero back but takes nothing.
 *  - Spikes, lava, pits: these take all the health at once. The hero is put back, as he stood, on the last firm
 *    ground, and blinks (cannot be hit) for a moment. While he blinks a pit does not kill him either: falling again then, he
 *    fell for ever (builds 2 to 15). So far below the picture he is put back too.
 *  - Clock: at 00 the game empties the health now and then; it is filled up before anything looks at it. */
#include <stdint.h>
#include <string.h>

#ifndef GOD_MODE_ONLY          /* tools/fastcore.c takes in this file without the host and the menu */
#include "game_host.h"
#include "god_mode.h"
#include "quintet_menu.h"

extern uint8_t g_ram[0x20000];
#endif

/* Work RAM. */
enum {
    kHero = 0x649,          /* the hero's object, always the slot at kHeroSlot during a stage */
    kHeroSlot = 0x1030,
    kHealth = 0x91d, kHealthFull = 0x91f,
    kRoom = 0x518, kRoomNext = 0x51a,
    kCameraY = 0x53c,
    kHudRedraw = 0x9a,      /* bit $20: draw the health again */
    kSlotSize = 0x30,
    kX = 0, kY = 2, kState = 4, kMove = 6,          /* in the slot */
    kLinks = 0x2c, kLinksEnd = 0x30,                /* the objects before and after him in the game's chain */
    kUnhurt = 0x1102e,                              /* frames in which he cannot be hit */
};
/* Out of sight, so far below the picture's upper edge: a pit kills at about 312. Not measured by the room: in the last room of Almetha the
 * picture sinks through a room much higher than itself, and other rooms (the islands of the Palace) have no lower end. */
enum { kTooDeep = 400 };
enum { kDying = 0x0100, kHidden = 0x0040, kOffScreen = 0x8000, kInAir = 0x0200 };

/* An object's slot has four parts, in banks $7E and $7F. */
static const uint32_t kPart[4] = { 0x00000, 0x10000, 0x11000, 0x12000 };

typedef struct { int x, y; uint8_t slot[4][kSlotSize]; } Spot;
enum { kSpots = 8 };
static Spot s_spot[kSpots];
static int s_spots, s_makeshift, s_still, s_since, s_known, s_x, s_y;
static uint32_t s_room;
static int s_on;

static int get(uint32_t a) { return g_ram[a] | g_ram[a + 1] << 8; }
static void put(uint32_t a, int v) { g_ram[a] = (uint8_t)v; g_ram[a + 1] = (uint8_t)(v >> 8); }
static int far_from(int a, int b, int d) { return a - b >= d || b - a >= d; }

/* A reset, a loaded state, another room: the old ground is not there any more. */
void GodMode_Forget(void) { s_spots = s_still = s_known = 0; s_since = 9999; }

static void fill_up(int full) {
    if (get(kHealth) == full) return;
    put(kHealth, full);
    put(kHudRedraw, get(kHudRedraw) | 0x20);
}

/* firm: he stands. Otherwise it only serves until he does, e.g. after loading a state in mid-air. */
static void remember(int x, int y, int firm) {
    if (firm && s_makeshift) s_spots = 0;
    s_makeshift = !firm;
    Spot *s = s_spots ? &s_spot[s_spots - 1] : NULL;
    if (!s || far_from(s->x, x, 32) || far_from(s->y, y, 32)) {
        if (s_spots == kSpots) memmove(s_spot, s_spot + 1, sizeof s_spot[0] * --s_spots);
        s = &s_spot[s_spots++];
    }
    s->x = x; s->y = y;
    for (int i = 0; i < 4; i++) memcpy(s->slot[i], g_ram + kPart[i] + kHeroSlot, kSlotSize);
}

/* Everything but his links: other objects have come and gone since, and an old link makes the game hand out a slot that
 * is in use; a little later its chain of objects runs in a circle and the game crashes (builds 2 to 8). */
static void put_back(const Spot *s) {
    for (int i = 0; i < 4; i++)
        for (int k = 0; k < kSlotSize; k++)
            if (i || k < kLinks || k >= kLinksEnd) g_ram[kPart[i] + kHeroSlot + k] = s->slot[i][k];
}

void GodMode_Frame(void) {
    if (!s_on) return;
    const int full = get(kHealthFull);
    if (full <= 0 || full > 99 || get(kHero) != kHeroSlot) return;      /* no stage yet */

    const uint32_t room = (uint32_t)get(kRoom) << 16 | (uint32_t)get(kRoomNext);
    if (room != s_room) { GodMode_Forget(); s_room = room; }

    const int x = get(kHeroSlot + kX), y = get(kHeroSlot + kY);
    const int state = get(kHeroSlot + kState), move = get(kHeroSlot + kMove);
    const int lost = (state & kOffScreen) && (int16_t)y - (int16_t)get(kCameraY) > kTooDeep;
    if (s_spots && (lost || (state & kDying) || (get(kHealth) == 0 && (state & kOffScreen)))) {
        /* Dead again at once: that ground does not hold (a falling platform). Take the one before. */
        if (s_since < 150 && s_spots > 1) s_spots--;
        put_back(&s_spot[s_spots - 1]);
        put(kHeroSlot + kUnhurt, 120);
        fill_up(full);
        s_since = s_still = s_known = 0;
        return;
    }
    s_since += s_since < 9999;
    fill_up(full);
    if (s_known && y == s_y && !far_from(x, s_x, 8) && !(move & kInAir) && !(state & (kOffScreen | kDying | kHidden)))
        s_still++;
    else
        s_still = 0;
    s_known = 1; s_x = x; s_y = y;
    if (s_still >= 8 && get(kHeroSlot + kUnhurt) == 0) remember(x, y, 1);
    else if (!s_spots && !(state & (kOffScreen | kDying))) remember(x, y, 0);
}

int GodMode_Get(void *ud) { (void)ud; return s_on; }
void GodMode_Set(void *ud, int on) {
    (void)ud;
    s_on = on != 0;
    GodMode_Forget();
    Qm_Save();
}
int GodMode_IniKey(const char *key, int value) {
    if (strcmp(key, "godmode")) return 0;
    s_on = value == 1;
    return 1;
}
void GodMode_IniWrite(FILE *f) { fprintf(f, "godmode=%d\n", s_on); }
