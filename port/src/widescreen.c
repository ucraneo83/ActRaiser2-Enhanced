/* A wider view in the stages (docs/WIDESCREEN.md): snesrecomp draws extra columns at both sides, this file says how many
 * and what is in them. Nothing the game can see is changed: no register, no byte of its memory.
 *
 * Part of the ActRaiser 2 recomp; PolyForm Noncommercial 1.0.0. The width rule and the way of clearing unused columns follow
 * Quintet Enhanced Recomp (iog_widescreen.c, main.c).
 *
 * Layers 1 and 2 at the sides come from the game's own room maps, or from the hardware's where a far background repeats; rain, mist and water
 * on layer 3 go on, words do not. Enemies and
 * objects at the sides are drawn by this file, from the game's list of objects: the game itself goes on treating them as
 * outside the picture, so they wake where they always did and the game plays the same in both shapes. */
#include "widescreen.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "common_cpu_infra.h"
#include "common_rtl.h"
#include "desktop/config.h"
#include "desktop/display_aspect.h"
#include "quintet_menu.h"
#include "snes/cart.h"
#include "snes/interp_bridge.h"
#include "snes/ppu.h"
#include "snes/snes.h"
#include "snes/ws_shadow.h"

/* The game's own description of the room, one word each for layer 1 and layer 2 (+2). */
enum {
    kRoomNow = 0x051A,
    kCameraX = 0x0538, kCameraY = 0x053C,
    kWidth = 0x0550,       /* in dots */
    kCols = 0x055C, kRows = 0x0560,                    /* in blocks of 16 x 16 dots */
    kMap = 0x0564,         /* address of the map in bank $7E: one block number each, row by row ($8000, $C000) */
    kBlocks = 0x056C,      /* address of 256 blocks of 2 x 2 tiles: four map words each, row by row ($2000, $2800) */
    kStatusRows = 48,      /* the numbers at the top, on layer 3: they stay whole, in the middle */
    kBias = 128,           /* tiles added to the places given to the shadow map, which knows none below 0; a full turn of the hardware's map */
    kTextBg3 = 0x68,       /* $2109 of the map with the numbers (rows 1 to 4) and the words of a scene (20 to 25); water fills rows 28 to 31. Mist is on another */
    kStageBg1 = 0x71,      /* $2107 in every stage: map at $7000, 64 x 32 tiles; the world map, title and password have $70 */
};
static struct { int cols, rows, on; unsigned map, blocks; } s_room[2];

/* Rooms whose far background is one picture, no wider than the original screen, and does not repeat: the Earth behind the last fight of the
 * Palace (two rooms) and its red twin in Death Heim, and the body of the last enemy. The original shape there. */
static int OnePicture(unsigned room) { return room == 69 || room == 70 || room == 86 || room == 87; }

static unsigned Word(unsigned a) { return g_snes->ram[a] | g_snes->ram[a + 1] << 8; }
static int Clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

void Widescreen_PrepareFrame(int drawable_w, int drawable_h, int *frame_w, int *frame_h) {
    (void)frame_h;
    if (Qm_Upright(drawable_w, drawable_h) || !g_config.widescreen) { *frame_w = 256; return; }
    const int widest = SnesDisplayAspect_ComputeWideFrameWidth(256);
    *frame_w = widest;
    /* A screen narrower than 16:9 (the Steam Deck) gets a picture of its own shape, or the one chosen in the menu. */
    if (drawable_w > 0 && drawable_h > 0) {
        int num, den;
        const double shape = Qm_ShapeAspect();   /* 0: as the screen */
        SnesDisplayAspect_GetPixelAspect(SnesDisplayAspect_Clamp(g_config.display_aspect), &num, &den);
        const int w = ((int)(224.0 * (shape > 0 ? shape : (double)drawable_w / drawable_h) * den / num) + 1) & ~1;
        if (w < widest) *frame_w = w < 256 ? 256 : w;
    }
}

int Widescreen_WindowBaseWidth(int frame_w) {
    const double shape = Qm_ShapeAspect();
    (void)frame_w;
    return (int)(240.0 * (shape > 0 ? shape : 16.0 / 9.0) + 0.5);
}

/* The map word of a tile of a layer; 0: outside its map. Layer 2, the far background, repeats. */
static int RoomTile(int layer, int tx, int ty, uint16_t *entry) {
    int bx = tx >> 1, by = ty >> 1;
    if (layer) {
        const int cols = s_room[layer].cols, rows = s_room[layer].rows;
        bx = (bx % cols + cols) % cols;
        by = (by % rows + rows) % rows;
    } else if (tx < 0 || ty < 0) return 0;
    if (bx >= s_room[layer].cols || by >= s_room[layer].rows) return 0;
    const unsigned at = s_room[layer].map + (unsigned)by * (unsigned)s_room[layer].cols + (unsigned)bx;
    *entry = (uint16_t)Word(s_room[layer].blocks + g_snes->ram[at & 0xFFFF] * 8u + (ty & 1) * 4u + (tx & 1) * 2u);
    return 1;
}

static WsShadowSource Provide(void *context, uint32_t tx, uint32_t ty, uint16_t *entry) {
    if (tx > 0xFFFF || ty > 0xFFFF) return kWsShadowMiss;
    return RoomTile((int)(intptr_t)context, (int)tx - kBias, (int)ty - kBias, entry) ? kWsShadowExact : kWsShadowMiss;
}

/* Is the picture this room? Scenes that draw their own tiles, and pictures while a room is being loaded, are not. */
static int PictureIsRoom(int layer, int cx, int cy) {
    int same = 0, seen = 0;
    const unsigned base = PPU_bgTilemapAdr(g_ppu, layer), second = g_ppu->bgXsc[layer] & 1 ? 0x400u : 0u;
    for (int ty = (cy + 7) >> 3; ty <= (cy + 216) >> 3; ty += 3)
        for (int tx = (cx + 7) >> 3; tx <= (cx + 248) >> 3; tx += 3) {
            uint16_t v;
            if (!RoomTile(layer, tx, ty, &v)) continue;
            seen++;
            same += g_ppu->vram[(base + (tx & 32 ? second : 0u) + (unsigned)(ty & 31) * 32u + (unsigned)(tx & 31)) & 0x7FFF] == v;
        }
    return seen >= 20 && same * 100 >= seen * 75;
}

/* The camera of the picture about to be drawn. Memory may already hold the next one: the low bits come from the scroll
 * register, memory gives the rest. */
static int Shown(unsigned address, unsigned scroll) {
    const int near_to = (int16_t)Word(address),      /* -1 and less when the ground shakes (Almetha) */
              d = (int)((scroll - (unsigned)near_to) & 0x3FF);
    return near_to + (d >= 512 ? d - 1024 : d);
}

/* ---- Objects at the sides ------------------------------------------------------------------------------------------
 *
 * The game's loop at 80:9765 goes through its objects, marks those outside the 256 dots (bit 15 of +4) and puts the others
 * on a list; 80:9ECB makes the sprite table from the list and leaves out every piece with x + 16 >= $110. When it starts,
 * SidesHook makes the pieces it will leave out and those that reach over an edge, the same way. They are shown when the table goes to the picture part
 * (80:C70D). The way of making them was compared with the game's own table: 265 of 265 pieces in 16 saved states.
 *
 * An object: +0 x, +2 y, +4 flags, +6 order, +8 tile word changes, +$0C bank, +$10/+$12 offset of its corner, +$2C next one;
 * at $7F: +$12 picture, +$2E blink time. A picture: number of pieces, then for each: size, x, x mirrored, y, y mirrored,
 * tile word. */
enum { kFirst = 0x087F, kHero = 0x0649, kSideX = 0x0540, kSideY = 0x0544, kTick = 0x0030,
       kBank7F = 0x10000, kLoose = 0x10300,   /* single sprites: y, x, tile word, size; ends with a negative word */
       kMaxPieces = 512, kMaxObjects = 256 };
typedef struct Piece { int16_t x, y; uint16_t tile; uint8_t big; uint16_t order, object, number; } Piece;
static Piece s_made[kMaxPieces], s_shown[kMaxPieces];
/* Words the game makes of sprites at a fixed place of the screen: where the view has slid against a room's end they must go with the numbers, to the
 * middle (the user, 2027-01-01, Steam Deck: "Pause is not centered or mission start text on widescreen"). Known by their drawings. */
static int IsWords(unsigned bank, unsigned picture) { return (bank & 0x3F) == 0x16 && (picture == 0xF86E || picture == 0xF819); }          /* PAUSE, START */
static Piece s_word_made[64], s_word[64];
static int s_word_made_n, s_word_n;
static int8_t s_move[128];
static int s_made_n, s_shown_n, s_object;         /* whose pieces are being made: its place in the game's list, 0 = loose sprites */
static PpuExtraObject s_objects[kMaxPieces];
static uint16_t s_pixels[kMaxPieces][16 * 16];

static uint8_t Read(unsigned bank, unsigned a) {
    a &= 0xFFFF;
    bank &= 0xFF;
    if (bank == 0x7E || bank == 0x7F) return g_snes->ram[(bank - 0x7E) << 16 | a];
    if (!(bank & 0x40) && a < 0x8000) return a < 0x2000 ? g_snes->ram[a] : 0;
    return g_snes->cart->rom[((bank & 0x3F) << 16 | a) % g_snes->cart->romSize];
}

/* x and y as the game has them there: 16 and 17 dots too much. A piece that reaches over an edge is the game's own and is made here as well: of a creature
 * half inside, its body was the game's and its hands, just outside, ours and so behind the body: they were gone for two pictures when it woke
 * (the user, 2026-12-31, stage 1). Now all that is outside the 256 columns is ours, in the game's order. */
static void Make(int x, int y, unsigned tile, int big, int order) {
    if (y < 0 || y >= 0xF0 || (x >= 16 && x <= 0x100)) return;
    x -= 16;
    if (x <= -kPpuMaxFrameExtra - 16 || x >= 256 + kPpuMaxFrameExtra || s_made_n == kMaxPieces) return;
    s_made[s_made_n] = (Piece){ (int16_t)x, (int16_t)(y - 17), (uint16_t)tile, (uint8_t)big, (uint16_t)order, (uint16_t)s_object, (uint16_t)s_made_n };
    s_made_n++;
}

/* Of two objects with the same order the later one in the game's list stands in front; of one object the first piece. Read from the game's table at $065D in
 * 178 pictures of two stages, 38,787 pairs without an exception (tools/sprite_order.py). */
static int ByOrder(const void *a, const void *b) {
    const Piece *p = a, *q = b;
    return p->order != q->order ? (int)p->order - q->order : p->object != q->object ? (int)q->object - p->object : (int)p->number - q->number;
}

/* The pieces of an object's picture with its corner at x, y. left_out: the game leaves the object out as a whole, so every piece is ours; SideObjects
 * keeps them off the original 256 columns. */
static void Pieces(int x, int y, unsigned bank, unsigned picture, unsigned look, int order, unsigned left_out) {
    const int pieces = Read(bank, picture);
    for (int k = 0; k < pieces && k < 128; k++) {
        const unsigned p = picture + 1u + 7u * (unsigned)k;
        const int px = x + Read(bank, p + (look & 0x4000 ? 2 : 1)), py = y + Read(bank, p + (look & 0x8000 ? 4 : 3));
        const unsigned tile = (Read(bank, p + 5) | Read(bank, p + 6) << 8) ^ look;
        if (IsWords(bank, picture)) {
            if (s_word_made_n < 64) s_word_made[s_word_made_n++] = (Piece){ .x = (int16_t)(px - 16), .y = (int16_t)(py - 17), .tile = (uint16_t)tile };
        } else if (left_out && px >= 0 && px < 0x110) {
            if (py >= 0 && py < 0xF0 && s_made_n < kMaxPieces) {
                s_made[s_made_n] = (Piece){ (int16_t)(px - 16), (int16_t)(py - 17), (uint16_t)tile, Read(bank, p) & 1, (uint16_t)order, (uint16_t)s_object, (uint16_t)s_made_n };
                s_made_n++;
            }
        } else Make(px, py, tile, Read(bank, p) & 1, order);
    }
}

/* ---- What the game takes away in full view -------------------------------------------------------------------------
 * Creatures that fly out of the 256 columns stop there and are taken off the game's list a little later, which on the console nobody sees. At the
 * sides of a wide picture a dragonfly was gone from one picture to the next (the user, 2027-01-01, stage 1). So one that is taken away while it stands
 * wholly beside the original picture is drawn on here: it goes on flying, away from the middle, until it has left the picture. Only drawn; for the game it is gone. */
enum { kLeaverSlots = 0x200, kLeavers = 16, kWings = 16 };
typedef struct Creature { int16_t x, y, dx, dy; uint16_t picture[kWings], look; int16_t corner_x[kWings], corner_y[kWings], order;          /* each picture of the wings has a corner of its own */
     uint8_t bank, wing, outside, here, before, flew; } Creature;
static Creature s_creature[kLeaverSlots];
typedef struct Leaver { Creature c; int x, y, dx, dy, age; } Leaver;          /* places in sixteenths of a dot */
static Leaver s_leaver[kLeavers];
static int s_leavers, s_leave_cx, s_leave_cy;

static void ForgetCreatures(void) { memset(s_creature, 0, sizeof s_creature); s_leavers = 0; }

/* x, y: the place of the creature itself. */
static void Remember(unsigned o, int x, int y, int corner_x, int corner_y, unsigned bank, unsigned picture, unsigned look, int order, unsigned flags) {
    Creature *c = &s_creature[o >> 4 & (kLeaverSlots - 1)];
    if (!c->before) { memset(c, 0, sizeof *c); c->x = (int16_t)(x + s_leave_cx); c->y = (int16_t)(y + s_leave_cy); }
    /* how it flies over the ground: a slow mean of its steps, kept while it stands */
    const int dx = x - c->x + s_leave_cx, dy = y - c->y + s_leave_cy;
    if ((dx || dy) && abs(dx) < 12 && abs(dy) < 12) { c->dx = (int16_t)((c->dx * 7 + dx * 16) / 8); c->dy = (int16_t)((c->dy * 7 + dy * 16) / 8); if (c->flew < 255) c->flew++; }
    c->x = (int16_t)x; c->y = (int16_t)y; c->bank = (uint8_t)bank; c->look = (uint16_t)look; c->order = (int16_t)order;
    c->outside = (flags & 0x8000) != 0;
    c->wing = (uint8_t)((c->wing + 1) % kWings);
    c->picture[c->wing] = (uint16_t)picture; c->corner_x[c->wing] = (int16_t)corner_x; c->corner_y[c->wing] = (int16_t)corner_y;
    c->here = 1;
}

/* Hidden for the moment, or blinking: it is still there. */
static void StillThere(unsigned o) { s_creature[o >> 4 & (kLeaverSlots - 1)].here = 1; s_creature[o >> 4 & (kLeaverSlots - 1)].outside = 0; }

static void Leavers(void) {
    /* After a change of room, or a jump of the camera, nothing flies on. */
    const int still = abs(s_leave_cx) < 32 && abs(s_leave_cy) < 32, most = g_ppu->extraLeftRight * 2;
    for (int i = 0; i < kLeaverSlots; i++) {
        Creature *c = &s_creature[i];
        if (c->before && !c->here && c->outside && c->flew > 8 && still && s_leavers < kLeavers) {
            const int x = c->x - 16, y = c->y - 17;                                 /* as the picture counts */
            if ((x >= 256 - 16 && x < 256 + most) || (x < -16 && x > -most - 64)) if (y > -64 && y < 224) {
                Leaver *l = &s_leaver[s_leavers++];
                const int away = x < 0 ? -1 : 1;
                *l = (Leaver){ .c = *c, .x = c->x * 16, .y = c->y * 16, .dy = Clamp(c->dy, -24, 24) };
                l->dx = away * Clamp(abs(c->dx), 24, 56);
                if (c->dx * away < 0) l->c.look ^= 0x4000;                          /* it turns round */
            }
        }
        if (!c->here) { if (c->before) memset(c, 0, sizeof *c); }
        else { c->before = 1; c->here = 0; }
    }
    if (!still) { s_leavers = 0; return; }
    int n = 0;
    for (int i = 0; i < s_leavers; i++) {
        Leaver l = s_leaver[i];
        if (!s_word_made_n) { l.x += l.dx; l.y += l.dy; l.age++; }          /* not while PAUSE stands there */                                         /* against the picture, not the ground: whoever runs after it does not reach it */
        const int x = l.x >> 4, y = l.y >> 4;
        if (l.age > 240 || x > 16 + 256 + most + 8 || x < 16 - most - 72) continue;
        s_object = 0;
        const int wing = (l.c.wing + 1 + l.age) % kWings;
        if (l.c.picture[wing]) Pieces(x - l.c.corner_x[wing], y - l.c.corner_y[wing], l.c.bank, l.c.picture[wing], l.c.look, l.c.order, 1);
        s_leaver[n++] = l;
    }
    s_leavers = n;
}

static void SidesHook(CpuState *cpu, uint32_t pc24) {
    const uint8_t *ram = g_snes ? g_snes->ram : NULL;
    (void)cpu; (void)pc24;
    s_made_n = s_object = s_word_made_n = 0;
    if (!ram || !g_ppu || !g_ppu->extraLeftRight || !s_room[0].on) { ForgetCreatures(); return; }
    const int cx = (int)Word(kSideX) - 16, cy = (int)Word(kSideY) - 16;
    static int was_cx, was_cy;
    s_leave_cx = cx - was_cx; s_leave_cy = cy - was_cy;                             /* how far the camera went */
    was_cx = cx; was_cy = cy;
    for (unsigned at = kLoose, n = 0; n < 128 && !(Word(at) & 0x8000); at += 8, n++)
        Make((int16_t)(Word(at + 2) - (unsigned)cx), (int16_t)(Word(at) - (unsigned)cy), Word(at + 4), Word(at + 6) & 1, 1);
    int objects = 0;
    for (unsigned o = Word(kFirst); o && o < 0x2000 && objects < kMaxObjects; o = Word(o + 0x2C), objects++) {
        s_object = objects + 1;
        const unsigned flags = Word(o + 4), look = Word(o + 8), rank = Word(o + 6), bank = ram[o + 0x0C];
        const unsigned picture = Word(kBank7F + o + 0x12);
        if (flags & 0x4000 || !picture) { StillThere(o); continue; }
        if (Word(kBank7F + o + 0x2E) && (o == Word(kHero) || flags & 0x20) && !(ram[kTick] & 1)) { StillThere(o); continue; }   /* blinks */
        const int x = (int16_t)(Word(o) - Word(o + 0x10) - (unsigned)cx), y = (int16_t)(Word(o + 2) - Word(o + 0x12) - (unsigned)cy);
        /* The game sorts by this: lowest first and in front. */
        const int down = (int16_t)(Word(o + 2) - Word(kSideY));
        const int order = 2 + (rank & 0x8000 ? 0 : rank & 0x4000 ? 0x1FE : (0xFF - Clamp(down, 0, 0xFF)) * 2);
        Pieces(x, y, bank, picture, look, order, flags & 0x8000);
        Remember(o, (int16_t)(Word(o) - (unsigned)cx), (int16_t)(Word(o + 2) - (unsigned)cy), (int16_t)Word(o + 0x10), (int16_t)Word(o + 0x12), bank, picture, look, order, flags);
    }
    Leavers();
    qsort(s_made, (size_t)s_made_n, sizeof *s_made, ByOrder);
}

static void TableHook(CpuState *cpu, uint32_t pc24) {
    (void)cpu; (void)pc24;
    memcpy(s_shown, s_made, sizeof *s_made * (size_t)s_made_n);
    s_shown_n = s_made_n;
    memcpy(s_word, s_word_made, sizeof *s_word * (size_t)s_word_made_n);
    s_word_n = s_word_made_n;
}

/* The sprites of the words, found in the table that is being shown, go `by` dots to the side, in the picture only. */
static const int8_t *MoveWords(int by) {
    int any = 0;
    memset(s_move, 0, sizeof s_move);
    for (int i = 0; by && i < s_word_n; i++)
        for (int k = 0; k < 128; k++) {
            const unsigned place = g_ppu->oam[k * 2], x = (place & 0xFF) | (unsigned)(g_ppu->highOam[k >> 2] >> (k & 3) * 2 & 1) << 8;
            const int dy = (int)(place >> 8) - (s_word[i].y & 0xFF);
            if (x != ((unsigned)s_word[i].x & 0x1FF) || dy < -1 || dy > 1 || g_ppu->oam[k * 2 + 1] != s_word[i].tile) continue;
            s_move[k] = (int8_t)by;
            any = 1;
        }
    return any ? s_move : NULL;
}

/* The pieces as the picture part wants them: dots with their colours, none inside the original 256 columns. */
static int SideObjects(int left, int right) {
    static const uint8_t kSmall[8] = { 8, 8, 8, 16, 16, 32, 16, 16 }, kBig[8] = { 16, 32, 64, 32, 64, 64, 32, 32 };
    const int page = PPU_objSize(g_ppu);
    int n = 0;
    for (int i = 0; i < s_shown_n; i++) {
        const Piece *p = &s_shown[i];
        const int size = p->big ? kBig[page] : kSmall[page];
        if (size > 16 || p->x + size <= -left || p->x >= 256 + right || (p->x >= 0 && p->x + size <= 256)) continue;
        const unsigned base = p->tile & 0x100 ? PPU_objTileAdr2(g_ppu) : PPU_objTileAdr1(g_ppu);
        const unsigned palette = 0x80 + ((p->tile >> 9) & 7) * 16;
        uint16_t *out = s_pixels[n];
        int any = 0;
        for (int y = 0; y < size; y++)
            for (int x = 0; x < size; x++) {
                const int sx = p->tile & 0x4000 ? size - 1 - x : x, sy = p->tile & 0x8000 ? size - 1 - y : y, at = p->x + x;
                const unsigned tile = (((p->tile >> 4 & 15) + (unsigned)(sy >> 3)) & 15) << 4 | (((p->tile & 15) + (unsigned)(sx >> 3)) & 15);
                const uint16_t *v = &g_ppu->vram[(base + tile * 16 + (unsigned)(sy & 7)) & 0x7FFF];
                const int bit = 7 - (sx & 7);
                const unsigned c = (v[0] >> bit & 1u) | (v[0] >> (bit + 8) & 1u) << 1 | (v[8] >> bit & 1u) << 2 | (v[8] >> (bit + 8) & 1u) << 3;
                const int show = c && (at < 0 || at >= 256);
                out[y * size + x] = show ? (uint16_t)(0x8000 | g_ppu->cgram[palette + c]) : 0;
                any |= show;
            }
        if (!any) continue;
        s_objects[n] = (PpuExtraObject){ .x = p->x, .y = p->y, .width = (uint16_t)size, .height = (uint16_t)size,
            .stride = (uint16_t)size, .priority = (uint8_t)(p->tile >> 12 & 3), .math = (p->tile & 0x800) != 0,
            .oamSlot = PPU_objPriority(g_ppu) ? (uint8_t)((g_ppu->oamaddl & 0xFE) >> 1) : 0, .order = (uint32_t)i + 1, .pixels = out };   /* before the game's own, whose ends out here are among these */
        n++;
    }
    return n;
}

/* The last line of a stage is always empty in the original and shows the colour behind everything: brown, several times, on the way to the boss of
 * Industen (the user, 2027-01-01). A television hid it. It repeats the line above. Runs that are compared with the console's picture leave it (AR2_LAST_LINE=1: not). */
void Widescreen_FinishFrame(uint8_t *pixels, size_t pitch, int width, int height) {
    static int leave = -1;
    if (leave < 0) { const char *t = getenv("AR2_TEST_STEADY"), *own = getenv("AR2_LAST_LINE"); leave = t && atoi(t) && !(own && atoi(own)); }
    if (leave || !g_ppu || height != 224 || width < 256 || (g_ppu->bgmode & 7) != 1 || g_ppu->bgXsc[0] != kStageBg1) return;
    uint32_t *last = (uint32_t *)(pixels + pitch * 223);
    const uint32_t *above = (const uint32_t *)(pixels + pitch * 222);
    const int black = g_ppu->extraLeftRight ? g_ppu->extraFrameLeft - g_ppu->extraLeftCur : 0, from = black > 0 ? black : 0, to = width - from;
    for (int x = from + 1; x < to; x++) if ((last[x] ^ last[from]) & 0xFFFFFF) return;          /* not empty */
    memcpy(last, above, (size_t)width * sizeof *last);
}

void Widescreen_Forget(void) {
    s_made_n = s_shown_n = 0;
    ForgetCreatures();
    s_word_made_n = s_word_n = 0;
    if (g_ppu) { PpuSetExtraObjects(g_ppu, NULL, 0); PpuWsSetOamMove(g_ppu, NULL); }
    if (s_room[0].on || s_room[1].on) WsShadowReset();
    memset(s_room, 0, sizeof s_room);
}

void Widescreen_BeginSimFrame(unsigned number) {
    static int log = -1, anchor = -1, hooked;
    if (!hooked) {
        hooked = 1;
        static const uint32_t bank[2] = { 0x800000, 0xC00000 };   /* the same code, two addresses */
        for (int i = 0; i < 2; i++) {
            interp_bridge_set_pre_opcode_hook(bank[i] | 0x9ECB, SidesHook);
            interp_bridge_set_pre_opcode_hook(bank[i] | 0xC70D, TableHook);
        }
    }
    int left = 0, right = 0, cx = 0, cy = 0, on = 0;
    (void)number;
    if (!g_ppu || !g_snes || !g_ppu->extraLeftRight) { Widescreen_Forget(); return; }
    if (log < 0) log = getenv("AR2_WIDE_LOG") != NULL;
    /* At a room's end the view stops against it and the other side gets the width (user, 2026-12-31): no black side. AR2_WIDE_CENTRE: for
     * tests, the original 256 columns always in the middle. */
    if (anchor < 0) anchor = getenv("AR2_WIDE_CENTRE") == NULL;
    const int budget = g_ppu->extraLeftRight;
    /* The camera may be held in a part of the room; the map beside it is still the place beside it. */
    const int width = (int)Word(kWidth);
    const int stage = (g_ppu->bgmode & 7) == 1 && g_ppu->bgXsc[0] == kStageBg1 && width >= 256 && !OnePicture(Word(kRoomNow));
    int x[2], y[2], again = 0;
    for (int i = 0; i < 2; i++) {
        const int cols = (int)Word(kCols + i * 2), rows = (int)Word(kRows + i * 2), was = s_room[i].on;
        const unsigned map = Word(kMap + i * 2), blocks = Word(kBlocks + i * 2);
        again |= was && (s_room[i].cols != cols || s_room[i].rows != rows || s_room[i].map != map);
        s_room[i].on = 0;
        x[i] = Shown(kCameraX + i * 2, g_ppu->hScroll[i]);
        y[i] = Shown(kCameraY + i * 2, g_ppu->vScroll[i]);
        if (stage && cols > 0 && rows > 0 && map >= 0x2000 && blocks >= 0x2000 && map + (unsigned)(cols * rows) <= 0x10000 &&
            (i == 0 || (s_room[0].on && (g_ppu->bgXsc[1] & 3) == 1))) {
            /* A far background whose hardware map is one screen wide repeats by itself at the sides; the room's map holds leftovers beyond
             * that screen (Death Field). */
            s_room[i].cols = cols; s_room[i].rows = rows; s_room[i].map = map; s_room[i].blocks = blocks;
            s_room[i].on = x[i] >= -16 && y[i] >= -16 && (i || x[i] + 256 <= cols * 16 + 16) && PictureIsRoom(i, x[i], y[i]);
        }
        again |= was && !s_room[i].on;
    }
    if (again) WsShadowReset();       /* forgets both layers, so before they are set */
    for (int i = 0; i < 2; i++) {
        if (!s_room[i].on) continue;
        WsShadowSetWorld(i, (uint32_t)(x[i] + kBias * 8), (uint32_t)(y[i] + kBias * 8));
        WsShadowSetScroll(i, g_ppu->hScroll[i], g_ppu->vScroll[i]);
        WsShadowSetWorldProvider(i, Provide, (void *)(intptr_t)i, false);
    }
    on = s_room[0].on;
    cx = on ? x[0] : 0;
    cy = on ? y[0] : 0;
    if (on) {
        const int most = anchor ? budget * 2 : budget;
        left = Clamp(cx, 0, most);
        right = Clamp(width - (cx + 256), 0, most);
        if (anchor) {   /* both sides share the width: what one side lacks the other gets */
            const int l = left, r = right;
            left = Clamp(budget + (r < budget ? budget - r : 0), 0, l);
            right = Clamp(budget * 2 - left, 0, r);
        }
    }
    WsShadowFrame(g_ppu);
    PpuSetWidescreenViewAnchor(g_ppu, anchor && on);
    PpuSetExtraSideSpace(g_ppu, left, right, 0);
    PpuSetWidescreenBg3Widen(g_ppu, on ? kStatusRows : 0);       /* mist and rain on layer 3; it repeats every 256 dots */
    PpuSetWidescreenBg3TextMap(g_ppu, on ? kTextBg3 : 0);
    const int objects = on ? SideObjects(left, right) : 0;
    PpuSetExtraObjects(g_ppu, s_objects, (size_t)objects);
    PpuWsSetOamMove(g_ppu, on ? MoveWords(budget - left) : NULL);          /* the picture shows `left` columns before the original ones, in its middle stand `budget` */
    /* Only the live columns of a line are written; the others would keep an older picture. */
    if (g_ppu->renderBuffer && left + right < budget * 2) {
        const int from = g_ppu->extraFrameLeft - g_ppu->extraLeftCur, to = g_ppu->extraFrameLeft + 256 + g_ppu->extraRightCur;
        const int all = 256 + budget * 2;
        for (int y = 0; y < 224; y++) {
            uint32_t *line = (uint32_t *)&g_ppu->renderBuffer[(size_t)y * g_ppu->renderPitch];
            if (from > 0) memset(line, 0, sizeof *line * (size_t)from);
            if (to < all) memset(line + to, 0, sizeof *line * (size_t)(all - to));
        }
    }
    if (log) fprintf(stderr, "[wide] on=%d%d cam=%d,%d (memory %u,%u) width %d sides %d+%d of %d, pieces %d of %d\n", on, s_room[1].on,
                     cx, cy, Word(kCameraX), Word(kCameraY), width, left, right, budget, objects, s_shown_n);
}
