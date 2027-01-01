/* Smooth crouch slash: on the settings menu's GAME OPTIONS page, off by default, kept in menu.ini (asked for by the user,
 * 2026-12-30).
 *
 * Part of the ActRaiser 2 recomp; PolyForm Noncommercial 1.0.0.
 *
 * In the original game the hero stands for one frame after a strike made while crouching, although Down is held: the strike
 * ends in the standing picture, and only the next frame looks at the buttons. With this option the crouching picture is shown
 * in that frame. Only the picture: the game's own values, his place and what can hit him stay as they are. Without the option
 * nothing is attached to the game at all.
 *
 * How: 80:A02A gives an object its next picture and puts that picture's tiles on the list of transfers ($088B, end at $98);
 * 80:9ECB makes the sprite table. Between the two the hero's entry on the list and, while the table is made, his picture and
 * its corners are those of the crouching picture. */
#include <stdint.h>
#include <string.h>

#include "game_host.h"
#include "quintet_menu.h"
#include "smooth_crouch.h"
#include "snes/interp_bridge.h"
#include "snes/snes.h"

extern Snes *g_snes;

enum {
    kHero = 0x0649, kPad = 0x0601, kPadDown = 0x0400,
    kList = 0x088B, kListEnd = 0x98, kEntry = 8, kMostEntries = 6,
    kPicture = 0x10012, kTiles = 0x1002A,           /* at $7F, with the object's number: picture; where its tiles go, and are */
    kHeroBank = 7,
    kStand = 0x827F, kCrouch = 0x8504, kStrikeEnd = 0x87FC,
    kHead = 0x0E,                                   /* a picture's record starts so much before its pieces */
};
static int s_on;
static unsigned s_entry;                            /* the hero's place on this frame's list, 0 = none */
static unsigned s_last;                             /* his picture in the frame before */
static int s_wrong_tiles;                           /* the crouching tiles are loaded, the game believes the standing ones */
static int s_swapped;
static unsigned s_object;
static uint8_t s_keep_picture[2], s_keep_corner[8];

static uint8_t *Ram(void) { return g_snes->ram; }
static unsigned Get(unsigned a) { return Ram()[a] | (unsigned)Ram()[a + 1] << 8; }
static void Put(unsigned a, unsigned v) { Ram()[a] = (uint8_t)v; Ram()[a + 1] = (uint8_t)(v >> 8); }
static unsigned Rom(unsigned a) {
    const uint8_t *r = g_snes->cart->rom + (kHeroBank << 16 | (a & 0xFFFF));
    return r[0] | (unsigned)r[1] << 8;
}

/* Reset; also after every loaded state and every close of the settings menu, where the game goes on. That may be from the one frame with the
 * crouching tiles: have those of his picture loaded once. Costs nothing when they were right. */
void SmoothCrouch_Forget(void) { s_entry = s_last = 0; s_swapped = 0; s_wrong_tiles = s_on; }
void SmoothCrouch_Loaded(void) { SmoothCrouch_Forget(); }

/* As 80:A0CC does it. */
static void WriteEntry(unsigned at, unsigned object, unsigned picture) {
    const unsigned record = picture - kHead - 5;
    Put(at, Rom(record));
    Put(at + 2, Get(kTiles + object));
    Put(at + 4, Get(kTiles + object + 2) + Rom(record + 2));
    Put(at + 6, Get(kTiles + object + 4) + Rom(record + 4));
}

/* 80:A0CC, an object's tiles are about to go on the list. */
static void ListHook(CpuState *cpu, uint32_t pc24) {
    (void)pc24;
    if (g_snes && cpu->X == Get(kHero)) s_entry = Get(kListEnd);
}

/* 80:9ECC, the sprite table is about to be made. */
static void TableStart(CpuState *cpu, uint32_t pc24) {
    (void)cpu; (void)pc24;
    if (!g_snes) return;
    const unsigned o = Get(kHero), entry = s_entry;
    s_entry = 0;
    if (!o || o >= 0x2000 || (Ram()[o + 0x0C] & 0x3F) != kHeroBank) { s_last = 0; s_wrong_tiles = 0; return; }
    const unsigned picture = Get(kPicture + o), before = s_last;
    s_last = picture;
    if (entry) s_wrong_tiles = 0;                   /* the game loads new ones itself */
    if (entry && picture == kStand && before == kStrikeEnd && (Get(kPad) & kPadDown)) {
        WriteEntry(entry, o, kCrouch);
        memcpy(s_keep_picture, Ram() + kPicture + o, 2);
        memcpy(s_keep_corner, Ram() + o + 0x10, 8);
        const unsigned look = Get(o + 8), across = Rom(kCrouch - kHead), down = Rom(kCrouch - kHead + 2);
        Put(kPicture + o, kCrouch);
        Ram()[o + 0x10] = (uint8_t)(look & 0x4000 ? across >> 8 : across);
        Ram()[o + 0x14] = (uint8_t)(look & 0x4000 ? across : across >> 8);
        Ram()[o + 0x12] = (uint8_t)(look & 0x8000 ? down >> 8 : down);
        Ram()[o + 0x16] = (uint8_t)(look & 0x8000 ? down : down >> 8);
        s_object = o;
        s_swapped = s_wrong_tiles = 1;
    } else if (s_wrong_tiles && picture >= 0x8000 && Get(kListEnd) < kList + kEntry * kMostEntries) {
        /* Down was let go in that very frame: he goes on standing, and the game does not load those tiles again. */
        const unsigned at = Get(kListEnd);
        WriteEntry(at, o, picture);
        Put(at + kEntry, 0);
        Put(kListEnd, at + kEntry);
        s_wrong_tiles = 0;
    }
}

/* 80:9F09, the table is made. */
static void TableEnd(CpuState *cpu, uint32_t pc24) {
    (void)cpu; (void)pc24;
    if (!s_swapped || !g_snes) return;
    memcpy(Ram() + kPicture + s_object, s_keep_picture, 2);
    memcpy(Ram() + s_object + 0x10, s_keep_corner, 8);
    s_swapped = 0;
}

static void Attach(int on) {
    static const struct { uint32_t at; InterpPreOpcodeHook hook; } kHooks[3] = {
        { 0xA0CC, ListHook }, { 0x9ECC, TableStart }, { 0x9F09, TableEnd } };
    static const uint32_t kBanks[2] = { 0x800000, 0xC00000 };      /* the same code, two addresses */
    for (int b = 0; b < 2; b++)
        for (int i = 0; i < 3; i++) {
            if (on) interp_bridge_add_pre_opcode_hook(kBanks[b] | kHooks[i].at, kHooks[i].hook);
            else interp_bridge_remove_pre_opcode_hook(kBanks[b] | kHooks[i].at, kHooks[i].hook);
        }
}

static void Turn(int on) {
    s_on = on != 0;
    SmoothCrouch_Forget();
    Attach(s_on);
}
int SmoothCrouch_Get(void *ud) { (void)ud; return s_on; }
void SmoothCrouch_Set(void *ud, int on) { (void)ud; Turn(on); Qm_Save(); }
int SmoothCrouch_IniKey(const char *key, int value) {
    if (strcmp(key, "smoothcrouch")) return 0;
    Turn(value == 1);
    return 1;
}
void SmoothCrouch_IniWrite(FILE *f) { fprintf(f, "smoothcrouch=%d\n", s_on); }
