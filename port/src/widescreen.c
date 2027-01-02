/* A wider view in the stages (docs/WIDESCREEN.md): snesrecomp draws extra columns at both sides, this file says how many
 * and what is in them, and lets the game's own rules about the edge of the picture count for the picture that is shown.
 *
 * Part of the ActRaiser 2 recomp; PolyForm Noncommercial 1.0.0. The width rule and the way of clearing unused columns follow
 * Quintet Enhanced Recomp (iog_widescreen.c, main.c).
 *
 * Layers 1 and 2 at the sides come from the game's own room maps, or from the hardware's where a far background repeats; rain, mist and water
 * on layer 3 go on, words do not. Enemies and objects at the sides are drawn by this file, from the game's list of objects. Since v0.21.0 they also
 * enter, act, are hit and leave at the edges of the shown picture (the user, 2027-01-01); in the original shape everything is as it was. */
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

/* For tests: AR2_TEST_TURN="4100:256 4110:342" gives the picture that width from that step of the game on ($30), as if the phone were turned. 0: nothing asked for. */
static int TestWidth(void) {
    static const char *plan = (const char *)1;
    if (plan == (const char *)1) plan = getenv("AR2_TEST_TURN");
    int width = 0, at, w, used;
    if (!plan || !g_snes) return 0;
    for (const char *p = plan; sscanf(p, " %d:%d%n", &at, &w, &used) == 2; p += used) if ((int16_t)(Word(0x30) - (unsigned)at) >= 0) width = w;
    return width;
}

/* The columns of a 16:9 picture: 342, or as many as the chosen shape of a dot gives. */
static int WideColumns(void) {
    int num, den;
    SnesDisplayAspect_GetPixelAspect(SnesDisplayAspect_Clamp(g_config.display_aspect), &num, &den);
    const int w = ((int)(224.0 * (16.0 / 9.0) * den / num) + 1) & ~1;
    return w < 256 ? 256 : w;
}

void Widescreen_PrepareFrame(int drawable_w, int drawable_h, int *frame_w, int *frame_h) {
    (void)frame_h;
    const int test = TestWidth();
    if (test) { *frame_w = test; return; }
    if (Qm_Upright(drawable_w, drawable_h) || !g_config.widescreen) { *frame_w = 256; return; }
    /* Two shapes, 4:3 and 16:9 (the user, 2027-01-01). AUTO takes the one that leaves less of the screen empty: the border lies at the middle of the
     * two ratios, 1.54 (the root of 4/3 * 16/9). A Steam Deck, 1.6, gets 16:9 with a thin bar above and below. */
    const double chosen = Qm_ShapeAspect(), screen = drawable_w > 0 && drawable_h > 0 ? (double)drawable_w / drawable_h : 16.0 / 9.0;
    *frame_w = (chosen > 0 ? chosen > 1.5 : screen * screen > 4.0 / 3.0 * 16.0 / 9.0) ? WideColumns() : 256;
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

/* ---- The edges the game goes by ------------------------------------------------------------------------------------
 *
 * The loop at 80:9765 compares both ends of an object with the camera: not within 0 to 255, and it gets bit 15 of +4 ("outside"). Such an object is not drawn, its
 * script sees the bit and waits, nothing can hit it or be hit by it (80:98C0 goes through the list of the others), and with bit 1 of +4 it is taken away at once.
 * So these two comparisons are where enemies wake and leave, and here they get the shown sides. What the game sets down just beside the old picture, or anywhere
 * across it, follows too: else it would appear in full view (dragonflies in stage 1: the user, 2027-01-01, "repeat sometimes on the edges").
 *
 * The sides are reckoned from the game's memory and the shape alone, at the start of that loop in every frame, drawn or not: run-ahead, rewind and fast forward need the same
 * game each time. No sides, no change: in 4:3 the game runs as on the console. AR2_WIDE_RULES=0 keeps the console's edges in a wide picture, for the tests that compare both shapes.
 *
 * ON A PHONE ONLY, which can change its shape at any moment by being turned (the user, 2027-01-01: "Only the phone can do an instant switch"; a PC or a Steam Deck goes by the edges of the
 * chosen shape and keeps nothing beyond them): what lives beside the picture is kept (the user, 2027-01-01: everything exists as in a 16:9 picture, whatever part of it is shown, but what is hidden cannot attack or hurt, and wakes at once
 * when the picture is turned). On the console a shot that leaves the picture is taken away; creatures mostly go on walking out there, unseen, and a few are ended or sent back to where they
 * began. Here all that happens only beyond the sides of a 16:9 picture: in between, what has been in the picture goes on, and is there when the picture is turned, or comes in by itself.
 * Nothing hidden is drawn, hits or is hit: bit 15 sees to that. And what a hidden one sets down has never been in the picture: it goes by the console's rule and is gone at once.
 * The mark for this stands in the game's own memory, in a byte of each object's record that the game never names ($7F:2026 to 202F; none in use in 1,600 objects looked at), so it is in every
 * save state, and a step back brings it back. If fewer than kSpare places for objects are free, the console's rule counts. SHAPE at 4:3 ORIGINAL: all as on the console. */
enum { kMark = 0x1202E, kSeen = 1,
       kFree = 0x0078, kSpare = 12 };    /* $78 points into a list of free places, which ends with 0 */
static int s_left, s_right;              /* the sides of the picture */
static int s_far_left, s_far_right;      /* those of a 16:9 picture */
/* Can the picture be turned? AR2_TEST_TURN, AR2_TEST_PHONE: on a PC, for tests. */
static int Phone(void) {
#ifdef __ANDROID__
    return 1;
#else
    static int phone = -1;
    if (phone < 0) phone = getenv("AR2_TEST_TURN") != NULL || getenv("AR2_TEST_PHONE") != NULL;
    return phone;
#endif
}
static int s_edges;                      /* this is a room whose picture can have sides */

static int Anchored(void) {
    static int anchor = -1;
    if (anchor < 0) anchor = getenv("AR2_WIDE_CENTRE") == NULL;
    return anchor;
}

/* At a room's end the view stops against it and the other side gets the width (user, 2026-12-31): no black side. AR2_WIDE_CENTRE: for
 * tests, the original 256 columns always in the middle. */
static void Sides(int cx, int width, int budget, int *left, int *right) {
    const int most = Anchored() ? budget * 2 : budget;
    *left = Clamp(cx, 0, most);
    *right = Clamp(width - (cx + 256), 0, most);
    if (Anchored()) {       /* both sides share the width: what one side lacks the other gets */
        const int l = *left, r = *right;
        *left = Clamp(budget + (r < budget ? budget - r : 0), 0, l);
        *right = Clamp(budget * 2 - *left, 0, r);
    }
}

static int IsStage(void) {
    return (g_ppu->bgmode & 7) == 1 && g_ppu->bgXsc[0] == kStageBg1 && (int)Word(kWidth) >= 256 && !OnePicture(Word(kRoomNow));
}

/* Reckoned anew from the game's memory wherever they are asked for: a step back (run-ahead, rewind) brings back the memory, not what was reckoned here. */
static void Edges(void) {
    s_left = s_right = s_far_left = s_far_right = 0;
    if (!s_edges || !g_ppu) return;
    const int cx = (int16_t)Word(kSideX), width = (int)Word(kWidth), budget = g_ppu->extraLeftRight;
    if (budget) Sides(cx, width, budget, &s_left, &s_right);
    const int widest = (WideColumns() - 256) / 2;
    if (Phone()) Sides(cx, width, budget > widest ? budget : widest, &s_far_left, &s_far_right);
}

/* 80:9768, the loop begins. */
static void EdgesHook(CpuState *cpu, uint32_t pc24) {
    static int rules = -1, log = -1;
    (void)cpu; (void)pc24;
    if (rules < 0) { const char *t = getenv("AR2_WIDE_RULES"); rules = !(t && *t == '0'); }
    if (log < 0) log = getenv("AR2_WIDE_LOG") != NULL;
    s_edges = 0;
    Edges();
    if (!rules || !g_snes || !g_ppu || Qm_Shape() == kQmShape_4x3 || !IsStage()) return;
    const int cx = (int16_t)Word(kSideX), cy = (int16_t)Word(kSideY), cols = (int)Word(kCols), rows = (int)Word(kRows);
    const unsigned map = Word(kMap), blocks = Word(kBlocks);
    if (cols <= 0 || rows <= 0 || map < 0x2000 || blocks < 0x2000 || map + (unsigned)(cols * rows) > 0x10000) return;
    /* A scene that draws its own tiles keeps the original shape, and its rules with it. */
    const __typeof__(s_room[0]) was = s_room[0];
    s_room[0].cols = cols; s_room[0].rows = rows; s_room[0].map = map; s_room[0].blocks = blocks;
    s_edges = cx >= -16 && cy >= -16 && cx + 256 <= cols * 16 + 16 && PictureIsRoom(0, cx, cy);
    s_room[0] = was;
    Edges();
    if (log) fprintf(stderr, "[rules] step %u: picture %d+%d, kept to %d+%d\n", Word(0x30), s_left, s_right, s_far_left, s_far_right);
}

/* 80:97AC and 80:97C1, CMP #$0100: A is the left, then the right end of the object, counted from the camera. Within the edges it counts as 0, which is inside. */
static void InsideHook(CpuState *cpu, uint32_t pc24) {
    const int x = (int16_t)cpu->A;
    (void)pc24;
    if (x >= -s_left && x < 256 + s_right) cpu->A = 0;
}

/* Is the object in X beside the picture, as high as it, and within a 16:9 one? */
static int Beside(unsigned o) {
    Edges();
    if (!(s_far_left | s_far_right) || o >= 0x2000 || o == Word(kHero)) return 0;
    const int a = (int16_t)(Word(o) - Word(o + 0x10) - Word(kSideX)), b = (int16_t)(Word(o) + Word(o + 0x14) - Word(kSideX));
    const int c = (int16_t)(Word(o + 2) - Word(o + 0x12) - Word(kSideY)), d = (int16_t)(Word(o + 2) + Word(o + 0x16) - Word(kSideY));
    return ((a >= -s_far_left && a < 256 + s_far_right) || (b >= -s_far_left && b < 256 + s_far_right)) && ((c >= 0 && c < 224) || (d >= 0 && d < 224));
}
static uint8_t *Mark(unsigned o) { return &g_snes->ram[kMark + (o & 0x1FFF)]; }
/* It has been in the picture, is beside it now, and there is room. */
static int Kept(unsigned o) {
    if (!Beside(o) || !(*Mark(o) & kSeen)) return 0;
    const unsigned list = Word(kFree) + kSpare * 2;
    return list < 0x1FFE && Word(list) != 0;
}

/* For tests: what happened to whom. */
static void Said(const char *what, unsigned o, uint32_t pc24) {
    static int log = -1;
    if (log < 0) log = getenv("AR2_WIDE_LOG") != NULL;
    if (log) fprintf(stderr, "[kept] step %u: %04x %s at %d,%d by %06x\n", Word(0x30), o, what, (int16_t)(Word(o) - Word(kSideX)), (int16_t)(Word(o + 2) - Word(kSideY)), (unsigned)pc24);
}
/* STA ($78), a place has been taken from the list: Y is the new object. */
static void BornHook(CpuState *cpu, uint32_t pc24) { (void)pc24; if (cpu->Y < 0x2000) *Mark(cpu->Y) = 0; }
/* 80:97E8, the object in X is in the picture. */
static void SeenHook(CpuState *cpu, uint32_t pc24) { (void)pc24; if (s_edges && cpu->X < 0x2000) *Mark(cpu->X) = kSeen; }
/* 80:983D, BIT #$0002: an object outside, its flags in A; with that bit it is taken away. */
static void TakenHook(CpuState *cpu, uint32_t pc24) { if ((cpu->A & 2) && Kept(cpu->X)) { cpu->A &= ~2; Said("flies on", cpu->X, pc24); } }
/* BIT #$8000, its flags in A: outside, and so the script ends it or sends it back to where it began. Found by reading: every place where it is
 * taken away, sent back or over when outside; where it only waits or does not attack it stays so. Of the first 20 that send back one was
 * reached (82:D6CB, before the boss of Industen), and none in 33,600 steps from the starts of the 14 stages. */
static void EndsHook(CpuState *cpu, uint32_t pc24) { if ((cpu->A & 0x8000) && Kept(cpu->X)) { cpu->A &= 0x7FFF; Said("goes on", cpu->X, pc24); } }

/* A place counted from the camera is in A. */
static void BesideRight(CpuState *cpu, uint32_t pc24) { (void)pc24; Edges(); cpu->A = (uint16_t)(cpu->A + s_right); }
static void BesideLeft(CpuState *cpu, uint32_t pc24) { (void)pc24; Edges(); cpu->A = (uint16_t)(cpu->A - s_left); }
static void Across(CpuState *cpu, uint32_t pc24) {          /* anywhere within the 256 columns, by chance: within the shown ones */
    const int at = (uint16_t)(cpu->A - Word(kSideX));
    (void)pc24;
    Edges();
    if (at < 256) cpu->A = (uint16_t)(cpu->A - s_left + at * (s_left + s_right) / 256);
}

static const uint32_t kEnds[] = {
    0x008B64, 0x02D837, 0x02D850, 0x02E431, 0x02F809, 0x038B30, 0x038CEC, 0x0395A3, 0x03B160, 0x03B8FB, 0x03CA11, 0x049430,
    0x04999A, 0x04AAC1, 0x04ABB5,
    0x02D6CE, 0x02D811, 0x02D97E, 0x02DA53, 0x02EA9A, 0x02F6C5, 0x039D96, 0x039F1E, 0x03A07E, 0x03AC29, 0x03ADBB, 0x03AE52,
    0x03AFD3, 0x03C150, 0x03D4F1, 0x03D646, 0x048702, 0x048EC2, 0x04A242, 0x04A505,
    /* Missed at first (an insect of Industen was lost by 82:EC89, found by tools/test_turn.py): BNE to the end, */
    0x029BE1, 0x02EAC1, 0x02EC89, 0x02FF54, 0x038258, 0x03C456, 0x04AE45, 0x04BB55, 0x05A8EE,
    /* sent back to the start, in the banks after those above, */
    0x04B571, 0x04B5E5, 0x04B656, 0x04B8CC, 0x04BAF4, 0x04CC9C, 0x04CDF8, 0x04CEAC,
    0x04D548, 0x04D753, 0x04D8FF, 0x058553, 0x058795, 0x05889F, 0x058A17, 0x058E4A,
    /* and over once it is outside. */
    0x059927, 0x05AC4D, 0x05ACAD, 0x05BF9A, 0x05BFF6,
};

static const struct { uint32_t at; InterpPreOpcodeHook hook; } kEdges[] = {
    { 0x009768, EdgesHook }, { 0x0097AC, InsideHook }, { 0x0097C1, InsideHook }, { 0x00983D, TakenHook },
    { 0x009519, BornHook }, { 0x00C5DC, BornHook }, { 0x0097E8, SeenHook },
    { 0x038292, BesideRight }, { 0x0382A0, BesideLeft },                                       /* set down at camera + 272 or - 16 */
    { 0x03C625, BesideRight }, { 0x03C633, BesideLeft },                                       /* turns round near the edge: camera + 224, + 32 */
    { 0x02E1FE, Across }, { 0x02E775, Across }, { 0x03A446, Across }, { 0x03CCAA, Across },    /* camera + a number from 0 to 255 */
    { 0x03CEBB, Across }, { 0x03CFF4, Across }, { 0x048385, Across }, { 0x05A0E9, Across }, { 0x05A162, Across },
};

static void SidesHook(CpuState *cpu, uint32_t pc24) {
    const uint8_t *ram = g_snes ? g_snes->ram : NULL;
    (void)cpu; (void)pc24;
    s_made_n = s_object = s_word_made_n = 0;
    /* In 4:3 as well, where nobody sees them: turned sideways, the phone must have them in its very first picture (the user, 2027-01-01). */
    if (!ram || !g_ppu || !(g_ppu->extraLeftRight ? s_room[0].on : Phone() && IsStage())) return;
    const int cx = (int)Word(kSideX) - 16, cy = (int)Word(kSideY) - 16;
    for (unsigned at = kLoose, n = 0; n < 128 && !(Word(at) & 0x8000); at += 8, n++)
        Make((int16_t)(Word(at + 2) - (unsigned)cx), (int16_t)(Word(at) - (unsigned)cy), Word(at + 4), Word(at + 6) & 1, 1);
    int objects = 0;
    for (unsigned o = Word(kFirst); o && o < 0x2000 && objects < kMaxObjects; o = Word(o + 0x2C), objects++) {
        s_object = objects + 1;
        const unsigned flags = Word(o + 4), look = Word(o + 8), rank = Word(o + 6), bank = ram[o + 0x0C];
        const unsigned picture = Word(kBank7F + o + 0x12);
        if (flags & 0x4000 || !picture) continue;
        if (Word(kBank7F + o + 0x2E) && (o == Word(kHero) || flags & 0x20) && !(ram[kTick] & 1)) continue;   /* blinks */
        const int x = (int16_t)(Word(o) - Word(o + 0x10) - (unsigned)cx), y = (int16_t)(Word(o + 2) - Word(o + 0x12) - (unsigned)cy);
        /* The game sorts by this: lowest first and in front. */
        const int down = (int16_t)(Word(o + 2) - Word(kSideY));
        const int order = 2 + (rank & 0x8000 ? 0 : rank & 0x4000 ? 0x1FE : (0xFF - Clamp(down, 0, 0xFF)) * 2);
        Pieces(x, y, bank, picture, look, order, flags & 0x8000);
    }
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

/* The picture has no sides; what is made for them stays ready. */
static void Plain(void) {
    if (g_ppu) { PpuSetExtraObjects(g_ppu, NULL, 0); PpuWsSetOamMove(g_ppu, NULL); }
    if (s_room[0].on || s_room[1].on) WsShadowReset();
    memset(s_room, 0, sizeof s_room);
}

void Widescreen_Forget(void) {
    s_made_n = s_shown_n = 0;
    s_word_made_n = s_word_n = 0;
    Plain();
}

void Widescreen_BeginSimFrame(unsigned number) {
    static int log = -1, hooked;
    if (!hooked) {
        hooked = 1;
        static const uint32_t bank[2] = { 0x800000, 0xC00000 };   /* the same code, two addresses */
        for (int i = 0; i < 2; i++) {
            interp_bridge_set_pre_opcode_hook(bank[i] | 0x9ECB, SidesHook);
            interp_bridge_set_pre_opcode_hook(bank[i] | 0xC70D, TableHook);
            for (size_t k = 0; k < sizeof kEdges / sizeof *kEdges; k++) interp_bridge_add_pre_opcode_hook(bank[i] | kEdges[k].at, kEdges[k].hook);
            for (size_t k = 0; k < sizeof kEnds / sizeof *kEnds; k++) interp_bridge_add_pre_opcode_hook(bank[i] | kEnds[k], EndsHook);
        }
    }
    int left = 0, right = 0, cx = 0, cy = 0, on = 0;
    (void)number;
    if (!g_ppu || !g_snes) { Widescreen_Forget(); return; }
    if (!g_ppu->extraLeftRight) { Plain(); return; }
    if (log < 0) log = getenv("AR2_WIDE_LOG") != NULL;
    const int budget = g_ppu->extraLeftRight;
    /* The camera may be held in a part of the room; the map beside it is still the place beside it. */
    const int width = (int)Word(kWidth);
    const int stage = IsStage();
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
    if (on) Sides(cx, width, budget, &left, &right);
    WsShadowFrame(g_ppu);
    PpuSetWidescreenViewAnchor(g_ppu, Anchored() && on);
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
    if (log) fprintf(stderr, "[wide] on=%d%d cam=%d,%d (memory %u,%u) width %d sides %d+%d of %d, pieces %d of %d, rules %d+%d, kept to %d+%d\n", on, s_room[1].on,
                     cx, cy, Word(kCameraX), Word(kCameraY), width, left, right, budget, objects, s_shown_n, s_left, s_right, s_far_left, s_far_right);
}
