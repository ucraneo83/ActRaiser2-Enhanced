/* Grown out of Soul Blazer's sb_menu.c by NineKain (github.com/NineKain/soulblazerecomp). PolyForm Noncommercial 1.0.0. */
/*
 * The settings menu shared by Soul Blazer, Illusion of Gaia and Terranigma. See quintet_menu.h.
 *
 * Opened with Select + L3 on a controller, Esc or Insert on the keyboard. The panel is drawn on a 256x224
 * canvas with the shared 8x8 font and doubled to 512x448, so every pixel is a crisp 2x2 block.
 */
#include "quintet_menu.h"

#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#ifdef _MSC_VER
#define strcasecmp _stricmp
#define strncasecmp _strnicmp
#else
#include <strings.h>
#endif

#include "common_rtl.h"      /* save states */
#include "desktop/config.h"
#include "host_api.h"
#include "host_main.h"
#include "keep_place.h"
#include "keybinds.h"
#include "safe_file.h"
#include "ui_buttons.h"
#include "snes_overlay_draw.h"
#include "snes_osd.h"
#include "snes_savestate_menu.h"

#define LW 256
#define LH 224

/* Palette (Sweetie-16 inspired) unless the game brings its own. */
static const QmPalette kShared = { 0xFF1A1C2Cu, 0xFF1E2133u, 0xFF333C57u, 0xFFF4F4F4u, 0xFFF4F4F4u, 0xFF566C86u, 0xFF94B0C2u,
  0xFFFFCD75u, 0xFFFFCD75u, 0xFF41A6F6u, 0xFFA7F070u, 0xFFEF7D57u, 0xFF0B0C16u };
static const QmGame *G;
#define PAL      (G && G->palette ? G->palette : &kShared)
#define C_BG     PAL->bg
#define C_STRIPE PAL->stripe
#define C_BG2    PAL->row
#define C_EDGE   PAL->frame
#define C_LIGHT  PAL->text
#define C_MID    PAL->mid
#define C_DIM    PAL->dim
#define C_GOLD   PAL->title
#define C_SEL    PAL->sel
#define C_BLUE   PAL->value
#define C_GREEN  PAL->on
#define C_RED    PAL->alarm
#define C_SHADOW PAL->shadow

static int Clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
static const char *Tr(const char *s) {
  const char *t = G && G->translate && s ? G->translate(s) : NULL;
  return t ? t : s;
}
/* Letters, not bytes: translations use UTF-8. */
static int Len(const char *s) {
  int n = 0;
  for (; *s; s++) if (((unsigned char)*s & 0xC0) != 0x80) n++;
  return n;
}

/* ── Settings kept by the menu ───────────────────────────────────────────── */

static int g_loaded;
static int g_shape = kQmShape_Auto;
static int g_fps;
/* 1: the console's limit of sprites a line; 0: none, no flicker, the default in all games (the user, 2026-12-31). Kept here, because the
 * framework reads NoSpriteLimits from config.ini but never writes it. Build 15 wrote "nospritelimit", where 0 was only its default: not read. */
static int g_limit;
static int g_deadzone;                       /* chosen here, percent; 0 = the launcher's value counts */
static int g_dzbase;                         /* the launcher's value when it was chosen */
static int g_dzlauncher, g_dzset = -1;       /* the launcher's value now; the raw value last put into g_config */
/* The host keeps a value for all players and, once its settings are saved, one for each that goes before it (found by the
 * U.N. Squadron port). */
static void DeadzoneSet(int percent) {
  g_config.gamepad_deadzone = (percent * 32767 + 50) / 100;
  for (int i = 0; i < kSnesHostPadSeats; i++) g_config.gamepad_deadzone_player[i] = g_config.gamepad_deadzone;
}
static int DeadzonePercent(void) { return (ConfigPlayerDeadzone(0) * 100 + 16383) / 32767; }

static int g_goon = 1, g_clear;             /* CONTINUE (keep_place.h); CLEARER SOUND */
static int g_fasthold, g_fastspeed;          /* fast forward: 0 a press switches it, 1 only while held; 2X, 3X, 4X, MAXIMUM */
static void FastLoad(void);

/* From Quintet Enhanced Recomp. The MENU button of a touch screen (the maintainer, 2026-12-31: top left at all times on every touch device, and a way to hide
 * it). Android's is TouchPad.java; this one is put on the window by menu_button.h. */
static _Atomic int g_button = 1;            /* this and the next are also asked by Android's own thread (TouchPad.java) */
static _Atomic uint32_t g_peek_until;      /* hidden: a tap on its place shows it until then */
#ifdef _WIN32
__declspec(dllimport) int __stdcall GetSystemMetrics(int);
#endif
static int HasTouch(void) {
#ifdef __ANDROID__
  return 1;
#else
  static int known = -1;
  const char *test = getenv("QM_TOUCH"), *deck = getenv("SteamDeck");
  if (test) return *test == '1' || *test == '2';
  if (known > 0) return 1;
  if (deck && *deck == '1') known = 1;      /* its touches may arrive as clicks of a mouse */
#ifdef _WIN32
  else if (known < 0) { const int d = GetSystemMetrics(94 /* SM_DIGITIZER */); known = (d & 0x80) && (d & 3); }   /* ready, and a touch screen, not only a pen */
#elif SNESRECOMP_SDL3
  else { int n = 0; SDL_TouchID *all = SDL_GetTouchDevices(&n); SDL_free(all); known = n > 0; }
#else
  else known = SDL_GetNumTouchDevices() > 0;
#endif
  return known;
#endif
}
/* 2 shown, 1 hidden but shown for the moment, 0 hidden */
int Qm_ButtonState(void) {
  return g_button ? 2 : g_peek_until && (int32_t)(g_peek_until - SDL_GetTicks()) > 0;
}
void Qm_ButtonPeek(void) { g_peek_until = (SDL_GetTicks() + 4000) | 1; }
int Qm_TouchScreen(void) { return HasTouch(); }

static void IniPath(char *out, size_t n) {
  const char *c = snesrecomp_desktop_config_path();
  out[0] = 0;
  if (!c || !G) return;
  snprintf(out, n, "%s", c);
  char *p = strrchr(out, '/'), *q = strrchr(out, '\\');
  if (q > p) p = q;
  if (p) p[1] = 0; else out[0] = 0;
  strncat(out, G->ini, n - strlen(out) - 1);
}

int Qm_IniValue(const char *key, int none) {
  char path[600], line[128], k[32];
  int v;
  IniPath(path, sizeof path);
  FILE *f = path[0] ? fopen(path, "r") : NULL;
  while (f && fgets(line, sizeof line, f))
    if (sscanf(line, "%31[a-z0-9]=%d", k, &v) == 2 && !strcmp(k, key)) none = v;
  if (f) fclose(f);
  return none;
}

void Qm_Save(void) {
  char path[600], temp[616];
  IniPath(path, sizeof path);
  FILE *f = path[0] ? SafeFile_Open(path, "w", temp, sizeof temp) : NULL;
  if (!f) return;
  fprintf(f, "aspect=%d\nfps=%d\nlimitsprites=%d\ndeadzone=%d\ndzbase=%d\nfasthold=%d\nfastspeed=%d\nmenubutton=%d\ncontinue=%d\nclearsound=%d\n", g_shape, g_fps, g_limit, g_deadzone, g_dzbase, g_fasthold, g_fastspeed, g_button, g_goon, g_clear);
  if (G->ini_write) G->ini_write(f);
  (void)SafeFile_Commit(f, temp, path);
}

static int WideGet(void) { return G->wide_get ? G->wide_get() : g_config.widescreen != 0; }
static void WideSet(int on) {
  if (G->wide_set) G->wide_set(on);
  else snesrecomp_desktop_set_widescreen(on);
}

static void Load(void) {
  char path[600];
  if (g_loaded || !G) return;
  IniPath(path, sizeof path);
  if (!path[0]) return;
  g_loaded = 1;
  FILE *f = fopen(path, "r");
  char line[128];
  while (f && fgets(line, sizeof line, f)) {
    char k[32]; int v;
    if (sscanf(line, "%31[a-z0-9]=%d", k, &v) != 2) continue;
    if (!strcmp(k, "aspect")) { if (v >= 0) g_shape = v < G->shapes ? v : kQmShape_16x9; }   /* 3 was 16:10 up to v0.20: the nearest */
    else if (!strcmp(k, "fps")) g_fps = v != 0;
    else if (!strcmp(k, "limitsprites")) g_limit = v == 1;
    else if (!strcmp(k, "deadzone")) g_deadzone = Clampi(v, 0, 60);
    else if (!strcmp(k, "acceptright")) snes_ovl_accept_right = v == 1;
    else if (!strcmp(k, "fasthold")) g_fasthold = v == 1;
    else if (!strcmp(k, "fastspeed")) g_fastspeed = Clampi(v, 0, 3);
    else if (!strcmp(k, "menubutton")) g_button = v != 0;
    else if (!strcmp(k, "continue")) g_goon = v != 0;
    else if (!strcmp(k, "clearsound")) g_clear = v == 1;
    else if (!strcmp(k, "dzbase")) g_dzbase = Clampi(v, 0, 100);
    else if (G->ini_key && G->ini_key(k, v)) { }
  }
  if (f) fclose(f);
  /* Up to build 13 the accepting button stood in this file, and skipping the start window in config.ini. */
  f = fopen(UI_BUTTONS_FILE, "r");
  if (f) fclose(f);
  else if (snes_ovl_accept_right || g_config.skip_launcher) { UiButtons_Set(!snes_ovl_accept_right); UiButtons_SetSkipStart(g_config.skip_launcher); }
  if (G->shape_rules) WideSet(g_shape != kQmShape_4x3);
  if (g_fps) snes_osd_set_fps_visible(1);
  if (snesrecomp_get_no_sprite_limits() == g_limit) snesrecomp_set_no_sprite_limits(!g_limit);
  KeepPlace_Switch(g_goon);
  FastLoad();
}

void Qm_Install(const QmGame *game) { G = game; }
/* ui.ini, shared with the start screen; the framework's own panels ask snes_ovl_accept_right. */
int Qm_AcceptRight(void) { Load(); UiButtons_Load(); return snes_ovl_accept_right = !UiButtons_LowerAccepts(); }

void Qm_Leave(void) { if (G && G->playing) KeepPlace_Leave(G->playing()); }

static void States_Frame(void);
void Qm_Frame(void) {
  States_Frame();
  static int open_at = -2;                   /* QM_OPEN=<picture>: opens the menu there, for tests */
  if (open_at == -2) { const char *e = getenv("QM_OPEN"); open_at = e ? atoi(e) : -1; }
  if (open_at >= 0 && open_at-- == 0) snesrecomp_open_game_menu();
  Load();
  if (G && G->playing) KeepPlace_Frame(G->playing());
  static int clear;                  /* (the settings are read before the machine is there) */
  if (clear != g_clear) { clear = g_clear; snesrecomp_clear_sound(clear); }
  /* Two places set the stick: the launcher and this menu. The later choice counts. */
  if (g_loaded && ConfigPlayerDeadzone(0) != g_dzset) {
    g_dzlauncher = DeadzonePercent();
    if (g_deadzone > 0 && !g_dzbase && g_deadzone != 10 && g_deadzone != 25) { g_dzbase = g_dzlauncher; Qm_Save(); }   /* a file of an older build */
    if (g_deadzone > 0 && g_dzbase != g_dzlauncher) { g_deadzone = g_dzbase = 0; Qm_Save(); }
    if (g_deadzone > 0) DeadzoneSet(g_deadzone);
    g_dzset = ConfigPlayerDeadzone(0);
  }
}

int Qm_Shape(void) {
  Load();
  if (!G || !WideGet()) return kQmShape_4x3;
  return g_shape == kQmShape_4x3 ? kQmShape_Auto : g_shape;   /* the launcher made it wide again */
}
double Qm_ShapeAspect(void) {
  static const double a[kQmShape_Count] = { 0, 4.0 / 3.0, 16.0 / 9.0 };
  return a[Qm_Shape()];
}
/* No wide picture on a phone held upright (the user, 2026-12-31). The limit is PadLayout.java's. The choice is kept for sideways. */
static int s_upright;
int Qm_Upright(int w, int h) { return s_upright = w > 0 && h > 0 && w * 100 < h * 115; }
static const char *const kShapeName[kQmShape_Count] = { "AUTO (FIT)", "4:3 ORIGINAL", "16:9" };

static void SetShape(int shape) {
  g_shape = shape;
  Qm_Save();
  WideSet(shape != kQmShape_4x3);
  int w = 0, h = 0;
  snesrecomp_window_size(&w, &h);
  if (h == 240 * snesrecomp_get_window_scale())                   /* one of the menu's own sizes, not the player's (Demon's Crest) */
    snesrecomp_set_window_scale(snesrecomp_get_window_scale());   /* the window takes the new shape */
}

/* ── Controller bindings: config.ini [GamepadMap] Controls ───────────────── */

enum { NB = 12 };
/* Row order == the order of the Controls line. */
static const char *const kRowName[NB] = { "UP", "DOWN", "LEFT", "RIGHT", "SELECT", "START", "A", "B", "X", "Y", "L", "R" };
static const char *const kDefTok[NB] = { "DpadUp", "DpadDown", "DpadLeft", "DpadRight", "Back", "Start", "B", "A", "Y", "X", "Lb", "Rb" };
/* keybinds.ini order is a b x y l r start select up down left right. */
static const int kKbIdx[NB] = { 8, 9, 10, 11, 7, 6, 0, 1, 2, 3, 4, 5 };
static char g_tok[NB][16];

static const struct { const char *tok, *label; int btn; } kPad[] = {
  { "DpadUp", "D-PAD UP", kGamepadBtn_DpadUp }, { "DpadDown", "D-PAD DOWN", kGamepadBtn_DpadDown },
  { "DpadLeft", "D-PAD LEFT", kGamepadBtn_DpadLeft }, { "DpadRight", "D-PAD RIGHT", kGamepadBtn_DpadRight },
  { "Back", "SELECT/BACK", kGamepadBtn_Back }, { "Start", "START/OPTIONS", kGamepadBtn_Start },
  { "L3", "L3", kGamepadBtn_L3 }, { "R3", "R3", kGamepadBtn_R3 },
  { "Lb", "L1/LB", kGamepadBtn_L1 }, { "L1", "L1/LB", kGamepadBtn_L1 },
  { "Rb", "R1/RB", kGamepadBtn_R1 }, { "R1", "R1/RB", kGamepadBtn_R1 },
  { "L2", "L2/LT", kGamepadBtn_L2 }, { "R2", "R2/RT", kGamepadBtn_R2 }, { "Guide", "GUIDE", -1 },
  { "A", "A/CROSS", kGamepadBtn_A }, { "B", "B/CIRCLE", kGamepadBtn_B },
  { "X", "X/SQUARE", kGamepadBtn_X }, { "Y", "Y/TRIANGLE", kGamepadBtn_Y },
};
enum { NPAD = sizeof kPad / sizeof kPad[0] };

static const char *PadLabel(const char *tok) {
  for (int i = 0; i < NPAD; i++) if (!strcasecmp(tok, kPad[i].tok)) return kPad[i].label;
  return tok;
}
static const char *TokForButton(int b) {
  for (int i = 0; i < NPAD; i++) if (b >= 0 && kPad[i].btn == b) return kPad[i].tok;
  return NULL;
}

static char *ReadAll(const char *path) {
  FILE *f = path ? fopen(path, "rb") : NULL;
  if (!f) return NULL;
  fseek(f, 0, SEEK_END);
  long sz = ftell(f);
  fseek(f, 0, SEEK_SET);
  char *b = sz >= 0 ? (char *)malloc((size_t)sz + 1) : NULL;
  if (b) b[fread(b, 1, (size_t)sz, f)] = 0;
  fclose(f);
  return b;
}

/* Fast forward is the framework's command Turbo: [GamepadMap] Turbo = R2, [KeyMap] Turbo = Tab. Empty: no button. (After Quintet Enhanced Recomp.) */
static char g_fasttok[16];
static SDL_Scancode g_fastsc;

/* The "<key> =" line inside a section: start and end offset (without the line break), and the end of
 * the section's header line; -1 for what is not there. */
static void FindLine(const char *s, const char *section, const char *key, long *ls, long *le, long *hdr_end) {
  *ls = *le = *hdr_end = -1;
  int in = 0;
  const size_t sn = strlen(section), kn = strlen(key);
  for (const char *p = s; *p;) {
    const char *eol = strchr(p, '\n');
    size_t len = eol ? (size_t)(eol - p) : strlen(p);
    if (len && p[len - 1] == '\r') len--;
    const char *t = p;
    while (t < p + len && (*t == ' ' || *t == '\t')) t++;
    if (*t == '[') {
      in = !strncasecmp(t, section, sn);
      if (in) *hdr_end = (long)(p + len - s);
    } else if (in && !strncasecmp(t, key, kn)) {
      const char *u = t + kn;
      while (u < p + len && (*u == ' ' || *u == '\t')) u++;
      if (u < p + len && *u == '=') { *ls = (long)(p - s); *le = (long)(p + len - s); return; }
    }
    if (!eol) break;
    p = eol + 1;
  }
}

static void PadLoad(void) {
  for (int i = 0; i < NB; i++) snprintf(g_tok[i], sizeof g_tok[i], "%s", kDefTok[i]);
  char *s = ReadAll(snesrecomp_desktop_config_path());
  if (!s) return;
  long ls, le, he;
  FindLine(s, "[GamepadMap]", "Controls", &ls, &le, &he);
  if (ls >= 0) {
    char *v = strchr(s + ls, '=') + 1, *end = s + le;
    for (int i = 0; i < NB && v < end; i++) {
      while (v < end && (*v == ' ' || *v == '\t')) v++;
      char *c = v;
      while (c < end && *c != ',') c++;
      char *e = c;
      while (e > v && (e[-1] == ' ' || e[-1] == '\t')) e--;
      size_t l = (size_t)(e - v);
      if (l > 0 && l < sizeof g_tok[0]) { memcpy(g_tok[i], v, l); g_tok[i][l] = 0; }
      v = c < end ? c + 1 : end;
    }
  }
  free(s);
}

/* Writes the line into one section; `add`: also when the section has none yet. */
static void LineWrite(const char *path, const char *section, const char *key, const char *line, int add) {
  char *s = ReadAll(path);
  if (!s) return;
  long ls, le, he;
  FindLine(s, section, key, &ls, &le, &he);
  if (ls < 0 && !add) { free(s); return; }
  char temp[1100];
  FILE *f = SafeFile_Open(path, "wb", temp, sizeof temp);
  if (!f) { free(s); return; }
  if (ls >= 0) { fwrite(s, 1, (size_t)ls, f); fputs(line, f); fputs(s + le, f); }
  else if (he >= 0) { fwrite(s, 1, (size_t)he, f); fprintf(f, "\n%s", line); fputs(s + he, f); }
  else fprintf(f, "%s\n%s\n%s\n", s, section, line);
  (void)SafeFile_Commit(f, temp, path);
  free(s);
}

static void PadSave(void) {
  const char *path = snesrecomp_desktop_config_path();
  char line[400] = "Controls = ", fast[40], sect[96], guid[40];
  for (int i = 0; i < NB; i++) {
    strncat(line, g_tok[i], sizeof line - strlen(line) - 1);
    if (i + 1 < NB) strncat(line, ", ", sizeof line - strlen(line) - 1);
  }
  LineWrite(path, "[GamepadMap]", "Controls", line, 1);
  snprintf(fast, sizeof fast, "Turbo = %s", g_fasttok);
  LineWrite(path, "[GamepadMap]", "Turbo", fast, 1);
  /* The launcher puts a controller's saved profile back at the next start, so the profile changes too. */
  if (snesrecomp_pad_guid(guid, sizeof guid)) {
    snprintf(sect, sizeof sect, "[Controller.%s]", guid);
    LineWrite(path, sect, "Controls", line, 0);
  }
  ConfigReloadGamepadMap(path);
}

/* One value out of config.ini; 0: there is no such line. */
static int LineRead(const char *section, const char *key, char *out, size_t cap) {
  char *s = ReadAll(snesrecomp_desktop_config_path());
  long ls = -1, le, he;
  if (s) FindLine(s, section, key, &ls, &le, &he);
  if (ls >= 0) {
    const char *v = strchr(s + ls, '=') + 1, *e = s + le;
    while (v < e && (*v == ' ' || *v == '\t')) v++;
    while (e > v && (e[-1] == ' ' || e[-1] == '\t')) e--;
    snprintf(out, cap, "%.*s", (int)(e - v), v);
  }
  free(s);
  return ls >= 0;
}
static void FastRead(void) {
  char v[64];
  if (!LineRead("[GamepadMap]", "Turbo", g_fasttok, sizeof g_fasttok)) g_fasttok[0] = 0;
  g_fastsc = SDL_SCANCODE_TAB;
  if (LineRead("[KeyMap]", "Turbo", v, sizeof v)) g_fastsc = v[0] ? SDL_GetScancodeFromName(v) : SDL_SCANCODE_UNKNOWN;
}
/* The first start with it: R2, unless the player has given R2 something to do. */
static void FastLoad(void) {
  char v[32];
  if (!snesrecomp_desktop_config_path()) return;
  PadLoad();
  if (!LineRead("[GamepadMap]", "Turbo", v, sizeof v)) {
    int used = 0;
    for (int i = 0; i < NB; i++) used |= !strcasecmp(g_tok[i], "R2");
    snprintf(g_fasttok, sizeof g_fasttok, "%s", used ? "" : "R2");
    PadSave();
  }
  FastRead();
}
static void FastKeySave(void) {
  char line[80];
  snprintf(line, sizeof line, "Turbo = %s", SDL_GetScancodeName(g_fastsc));
  LineWrite(snesrecomp_desktop_config_path(), "[KeyMap]", "Turbo", line, 1);
  ConfigReloadKeyMap(snesrecomp_desktop_config_path());
}

/* Is it on? It never comes on by itself, and goes off at a restart, a reset and when a state is loaded or the game rewound. */
#ifdef __ANDROID__
int Qm_AndroidFast(int *presses);          /* quintet_android.c: is the button on the screen down, and how often was it pressed */
#endif
static int g_fast, g_fastheld;
static uint64_t g_fastgen;
void Qm_FastKey(int pressed) {
  pressed = pressed != 0;
  if (pressed == g_fastheld) return;          /* a held key repeats itself */
  g_fastheld = pressed;
  if (Qm_IsOpen()) return;
  if (g_fasthold) g_fast = pressed; else if (pressed) g_fast = !g_fast;
  g_fastgen = RtlStateGeneration();
}
int Qm_Fast(void) {
#ifdef __ANDROID__
  static int seen, down;
  int presses = 0; const int d = Qm_AndroidFast(&presses);
  if (presses != seen) { seen = presses; Qm_FastKey(false); Qm_FastKey(true); if (!d) Qm_FastKey(false); }
  else if (down && !d) Qm_FastKey(false);
  down = d;
#endif
  static const int speed[4] = { 2, 3, 4, 99 };
  if (g_fast && g_fastgen != RtlStateGeneration()) g_fast = 0;
  return g_fast ? speed[g_fastspeed] : 0;
}

/* ── Menu state ──────────────────────────────────────────────────────────── */

enum { SCR_MAIN, SCR_PICTURE, SCR_WIDE, SCR_CONTROLS, SCR_GAME, SCR_KEYS, SCR_PADS, SCR_ACCESS, SCR_STATES, SCR_N };

static struct {
  int open, scr, sel[SCR_N], top;   /* top: first visible row of GAME OPTIONS */
  int capture;                      /* row being rebound, or -1 */
  uint32_t capture_t;
  int armed;                        /* a row that asks for a second press */
  int restart_note;
  int hdx, hdy;                     /* held direction (d-pad / stick) */
  uint32_t hs, hl;
  int hsrc;                         /* who holds it */
  int by;                           /* who acted last ... */
  uint32_t by_t, open_t;            /* ... and when; when the menu was opened */
  struct { int used; int32_t who; int x, y; } pad[4];   /* the left stick of each controller */
  int dir;                          /* where the stick points: 0 nowhere, 1 up, 2 down, 3 left, 4 right */
  int trig[2];                      /* L2, R2 pressed */
  int row_y[32];                    /* where the rows were drawn, for a finger or the mouse; 0: not on this page */
} M;

/* One push must act once, however often it arrives: Steam can hand the stick on as arrow keys, a Steam Deck's
 * controls can appear as two controllers. So after one source has acted, another is not listened to for a
 * moment. (The idea is from the maintainer's Gargoyle's Quest port, where the fault was found on a Deck.) */
enum { SRC_NONE, SRC_KEYS, SRC_STICK, SRC_TAP, SRC_PAD = 16 };
static bool Mine(int src) {
  const uint32_t now = SDL_GetTicks();
  if (M.by != SRC_NONE && M.by != src && now - M.by_t < 250) return false;
  M.by = src; M.by_t = now;
  return true;
}

enum { MAIN_PICTURE, MAIN_WIDE, MAIN_ACCESS, MAIN_VOLUME, MAIN_CLEAR, MAIN_CONTROLS, MAIN_GAME, MAIN_STATES, MAIN_RESET, MAIN_RESUME, MAIN_QUIT, MAIN_N };
enum { PIC_DISPLAY, PIC_SIZE, PIC_SMOOTH, PIC_VSYNC, PIC_BLEND, PIC_SPRITES, PIC_SLOW, PIC_FPS, PIC_GROUND, PIC_RENDERER, PIC_START, PIC_BACK, PIC_N };
enum { STA_SLOT, STA_SAVE, STA_LOAD, STA_KEEP, STA_BACK, STA_N };
enum { CTL_KEYS, CTL_PAD, CTL_DEAD, CTL_OK, CTL_AHEAD, CTL_FAST, CTL_SPEED, CTL_BUTTON, CTL_BACK, CTL_N };

/* Rows of the first page and of PICTURE that this game has, in order. */
static int MainHas(int id) {
  return id == MAIN_WIDE ? G->shapes > 0 : id == MAIN_ACCESS ? G->n_access_items > 0 : id == MAIN_GAME ? G->n_items > 0 : 1;
}
static int MainId(int row) {
  for (int id = 0; id < MAIN_N; id++) if (MainHas(id) && row-- == 0) return id;
  return MAIN_RESUME;
}
static int MainCount(void) { int n = 0; for (int id = 0; id < MAIN_N; id++) n += MainHas(id); return n; }
static int PicHas(int id) {
#ifdef __ANDROID__
  if (id == PIC_SIZE) return 0;              /* a phone has no windows */
#endif
#ifdef __ANDROID__
  if (id == PIC_RENDERER) return 0;          /* there is one way */
#endif
  return id == PIC_GROUND ? snesrecomp_hd_ground(0) >= 0 : id == PIC_SLOW ? snesrecomp_slowdown(0) >= 0 : id == PIC_START ? G->start_screen : 1;
}
static int PicCount(void) { int n = 0; for (int id = 0; id < PIC_N; id++) n += PicHas(id) != 0; return n; }
static int PicId(int row) {
  for (int id = 0; id < PIC_N; id++) if (PicHas(id) && row-- == 0) return id;
  return PIC_BACK;
}

static const QmItem *ItemAt(int row) {   /* the game's row, or NULL */
  if (M.scr == SCR_WIDE && row >= 1 && row <= G->n_wide_items) return &G->wide_items[row - 1];
  if (M.scr == SCR_GAME && row >= 0 && row < G->n_items) return &G->items[row];
  if (M.scr == SCR_ACCESS && row >= 0 && row < G->n_access_items) return &G->access_items[row];
  return NULL;
}
static int RowCount(void) {
  switch (M.scr) {
  case SCR_MAIN: return MainCount();
  case SCR_PICTURE: return PicCount();
  case SCR_WIDE: return G->n_wide_items + 2;
  case SCR_CONTROLS: return CTL_N;
  case SCR_STATES: return STA_N;
  case SCR_GAME: return G->n_items + 1;
  case SCR_ACCESS: return G->n_access_items + 1;
  default: return NB + 3;   /* buttons, fast forward, reset, back */
  }
}
static int Selectable(int row) {
  if (M.scr == SCR_CONTROLS && row == CTL_BUTTON) return HasTouch();
  const QmItem *it = ItemAt(row);
  return !it || (it->kind != kQm_Header && it->kind != kQm_Info);
}
static void Enter(int scr) {
  M.scr = scr;
  M.armed = 0;
  while (!Selectable(M.sel[scr])) M.sel[scr]++;
}

/* Once the menu is found, how to open it need not be said any more; the message lay over the menu's upper edge. (After Quintet.) */
static int s_opened;
int Qm_Opened(void) { return s_opened; }
void Qm_Open(void) {
  if (!G) return;
  if (!s_opened) snes_osd_push(" ", 1);
  s_opened = 1;
  (void)Qm_AcceptRight();
  memset(&M, 0, sizeof M);
  M.open = 1;
  M.open_t = SDL_GetTicks();
  M.capture = -1;
  g_fastheld = 0; if (g_fasthold) g_fast = 0;          /* its release would be lost in the menu */
  PadLoad();
}
int Qm_IsOpen(void) { return M.open; }
static void Close(void) { M.open = 0; M.armed = 0; M.capture = -1; }

static void Back(void) {
  M.armed = 0;
  if (M.capture >= 0) { M.capture = -1; return; }
  if (M.scr == SCR_MAIN) Close();
  else if (M.scr == SCR_KEYS || M.scr == SCR_PADS) M.scr = SCR_CONTROLS;
  else M.scr = SCR_MAIN;
}

static void ItemStep(const QmItem *it, int d) {
  if (it->kind == kQm_Toggle) it->set(it->ud, !it->get(it->ud));
  else if (it->kind == kQm_Choice && it->count > 0) it->set(it->ud, (it->get(it->ud) + d + it->count) % it->count);
  else return;
  if (it->restart) M.restart_note = 1;
  Qm_Save();
}

/* SAVE STATES as a page of this menu, from Quintet Enhanced Recomp: the framework's own panel has other buttons and another
 * look. The same files and pictures; Select + R opens it too. */
enum { kSlots = 12, kThumbW = 128, kThumbH = 112 };
static int g_slot, g_load;                   /* the slot shown; 1 + the slot to be loaded when the game goes on */
static const char *g_note;                   /* what just happened */
static struct { int slot, there, pic; char when[24]; uint32_t dot[kThumbW * kThumbH]; } g_st = { .slot = -1 };
static void StatesOpen(void) { g_st.slot = -1; g_note = NULL; Enter(SCR_STATES); M.sel[SCR_STATES] = STA_SAVE; }
void Qm_OpenStates(void) { Qm_Open(); if (M.open) StatesOpen(); }
static void SlotRead(void) {
  char path[300], pic[320];
  struct stat st;
  if (g_st.slot == g_slot) return;
  g_st.slot = g_slot; g_st.there = g_st.pic = 0; g_st.when[0] = 0;
  RtlSaveSlotPath(g_slot, path, sizeof path);
  if (stat(path, &st) != 0 || st.st_size <= 0) return;
  g_st.there = 1;
  const time_t at = st.st_mtime;
  const struct tm *tm = localtime(&at);
  if (tm) strftime(g_st.when, sizeof g_st.when, "%Y-%m-%d %H:%M", tm);
  snprintf(pic, sizeof pic, "%s.thumb", path);
  FILE *f = fopen(pic, "rb");
  uint32_t head[3];
  if (!f) return;
  g_st.pic = fread(head, 4, 3, f) == 3 && head[0] == 0x42485453u && head[1] == kThumbW && head[2] == kThumbH &&
             fread(g_st.dot, 4, kThumbW * kThumbH, f) == kThumbW * kThumbH;
  fclose(f);
}
static void Adjust(int d) {
  const int row = M.sel[M.scr], r = M.scr == SCR_MAIN ? MainId(row) : M.scr == SCR_PICTURE ? PicId(row) : row;
  const QmItem *it = ItemAt(row);
  M.armed = 0;
  if (it) { ItemStep(it, d); return; }
  switch (M.scr) {
  case SCR_MAIN:
    if (r == MAIN_VOLUME) snesrecomp_set_volume(Clampi(g_config.volume + d * 5, 0, 100));
    else if (r == MAIN_CLEAR) { g_clear = !g_clear; Qm_Save(); }
    break;
  case SCR_CONTROLS:
    if (r == CTL_DEAD) {
      g_deadzone = Clampi(DeadzonePercent() + d * 5, 5, 60);
      g_dzbase = g_dzlauncher;
      DeadzoneSet(g_deadzone);
      g_dzset = ConfigPlayerDeadzone(0);
      Qm_Save();
    }
    else if (r == CTL_OK) { UiButtons_Set(snes_ovl_accept_right); snes_ovl_accept_right = !UiButtons_LowerAccepts(); }
    else if (r == CTL_AHEAD) snesrecomp_set_run_ahead((snesrecomp_get_run_ahead() + d + 4) % 4);
    else if (r == CTL_FAST) { g_fasthold = !g_fasthold; g_fast = 0; Qm_Save(); }
    else if (r == CTL_SPEED) { g_fastspeed = (g_fastspeed + d + 4) % 4; Qm_Save(); }
    else if (r == CTL_BUTTON) { g_button = !g_button; g_peek_until = 0; Qm_Save(); }
    break;
  case SCR_STATES:
    if (r == STA_SLOT) { g_slot = (g_slot + d + kSlots) % kSlots; g_note = NULL; }
    else if (r == STA_KEEP) { g_goon = !g_goon; KeepPlace_Switch(g_goon); g_note = NULL; Qm_Save(); }
    break;
  case SCR_PICTURE:
    switch (r) {
#ifndef __ANDROID__          /* a phone always shows the whole screen */
    case PIC_DISPLAY: snesrecomp_set_fullscreen(!snesrecomp_get_fullscreen()); break;
#endif
    case PIC_SIZE: snesrecomp_set_window_scale(Clampi(snesrecomp_get_window_scale() + d, 1, 6)); break;
    case PIC_SMOOTH: snesrecomp_set_linear_filtering(!snesrecomp_get_linear_filtering()); break;
    case PIC_VSYNC: { const int n = snesrecomp_vsync_modes(); snesrecomp_set_vsync((snesrecomp_get_vsync() + d + n) % n); break; }
    case PIC_BLEND: snesrecomp_set_frame_blend(!snesrecomp_get_frame_blend()); break;
    case PIC_SPRITES: g_limit = snesrecomp_get_no_sprite_limits(); snesrecomp_set_no_sprite_limits(!g_limit); Qm_Save(); break;
    case PIC_SLOW: snesrecomp_slowdown(1); break;
    case PIC_FPS: g_fps = !snes_osd_fps_visible(); snes_osd_set_fps_visible(g_fps); Qm_Save(); break;
    case PIC_GROUND: snesrecomp_hd_ground(1); M.restart_note = 1; break;
    case PIC_RENDERER: snesrecomp_renderer(d); M.restart_note = 1; break;
    case PIC_START: UiButtons_SetSkipStart(!UiButtons_SkipStart()); break;
    default: break;
    }
    break;
  case SCR_WIDE:
    if (r == 0) SetShape((Qm_Shape() + d + G->shapes) % G->shapes);
    break;
  default: break;
  }
}

/* A held left or right runs on only where there is a scale; a switch or a choice would flip many times a second. */
static int OnScale(void) {
  const int row = M.sel[M.scr];
  if (ItemAt(row)) return 0;
  return (M.scr == SCR_MAIN && MainId(row) == MAIN_VOLUME) || (M.scr == SCR_CONTROLS && row == CTL_DEAD);
}

static int Confirmed(void) { if (M.armed) return 1; M.armed = 1; return 0; }

/* Loading waits until the menu is closed and the machine stands between two pictures. */
static void States_Frame(void) {
  char path[300];
  if (!g_load) return;
  const int slot = g_load - 1;
  g_load = 0;
  RtlSaveSlotPath(slot, path, sizeof path);
  if (RtlLoadSnapshot(path)) { snesrecomp_after_state_load(); snes_osd_push_slot_loaded(slot); }
  else snes_osd_push(Tr("This state cannot be loaded"), 4000);
}
static void StatesActivate(int row) {
  SlotRead();
  if (row == STA_SLOT || row == STA_KEEP) Adjust(1);
  else if (row == STA_SAVE) {
    if (g_st.there && !Confirmed()) return;          /* it replaces the one that is there */
    M.armed = 0;
    g_note = snes_savestate_menu_write_slot(g_slot) ? "SAVED" : "IT COULD NOT BE SAVED";
    g_st.slot = -1;
  }
  else if (!g_st.there) g_note = "THIS SLOT IS EMPTY";
  else { g_load = g_slot + 1; Close(); }
}

static void Activate(void) {
  const int row = M.sel[M.scr], r = M.scr == SCR_MAIN ? MainId(row) : M.scr == SCR_PICTURE ? PicId(row) : row;
  const QmItem *it = ItemAt(row);
  if (it) {
    if (it->kind != kQm_Action) Adjust(1);
    else if (!it->confirm || Confirmed()) { M.armed = 0; it->action(it->ud); }
    return;
  }
  if (row == RowCount() - 1 && M.scr != SCR_MAIN) { Back(); return; }
  switch (M.scr) {
  case SCR_MAIN:
    switch (r) {
    case MAIN_PICTURE: Enter(SCR_PICTURE); break;
    case MAIN_WIDE: Enter(SCR_WIDE); break;
    case MAIN_ACCESS: Enter(SCR_ACCESS); break;
    case MAIN_CLEAR: Adjust(1); break;
    case MAIN_CONTROLS: Enter(SCR_CONTROLS); break;
    case MAIN_GAME: Enter(SCR_GAME); break;
    case MAIN_STATES: StatesOpen(); break;
    case MAIN_RESET: if (Confirmed()) { Close(); snesrecomp_reset_game(); } break;
    case MAIN_RESUME: Close(); break;
    case MAIN_QUIT: if (Confirmed()) { Close(); snesrecomp_request_exit(); } break;
    default: break;
    }
    break;
  case SCR_PICTURE: Adjust(1); break;
  case SCR_WIDE: Adjust(1); break;
  case SCR_STATES: StatesActivate(r); break;
  case SCR_CONTROLS:
    if (r == CTL_KEYS) Enter(SCR_KEYS);
    else if (r == CTL_PAD) { Enter(SCR_PADS); PadLoad(); }
    else Adjust(1);
    break;
  case SCR_KEYS:
  case SCR_PADS:
    if (r <= NB) { M.capture = r; M.capture_t = SDL_GetTicks(); }
    else if (M.scr == SCR_KEYS) { keybinds_reset_player(1); keybinds_save(); g_fastsc = SDL_SCANCODE_TAB; FastKeySave(); }
    else {
      for (int i = 0; i < NB; i++) snprintf(g_tok[i], sizeof g_tok[i], "%s", kDefTok[i]);
      strcpy(g_fasttok, "R2");
      PadSave();
    }
    break;
  default: break;
  }
}

static void Move(int dx, int dy) {
  if (M.capture >= 0) return;
  if (dy) {
    const int n = RowCount();
    do M.sel[M.scr] = (M.sel[M.scr] + dy + n) % n; while (!Selectable(M.sel[M.scr]));
    M.armed = 0;
    g_note = NULL;
  }
  if (dx) Adjust(dx);
}

/* Fast forward takes part in the exchange on both pages: what loses its button gets the other's. */
static void BindFast(SDL_Scancode sc, int btn) {
  if (M.scr == SCR_KEYS) {
    for (int r = 0; r < NB; r++) if (keybinds_get_button(1, kKbIdx[r]) == sc) { keybinds_set_button(1, kKbIdx[r], g_fastsc); keybinds_save(); }
    g_fastsc = sc; FastKeySave();
  } else {
    const char *tok = TokForButton(btn);
    if (!tok) return;
    for (int r = 0; r < NB; r++) if (!strcasecmp(PadLabel(g_tok[r]), PadLabel(tok))) { if (!g_fasttok[0]) { M.capture = -1; return; } snprintf(g_tok[r], sizeof g_tok[r], "%s", g_fasttok); }
    snprintf(g_fasttok, sizeof g_fasttok, "%s", tok); PadSave();
  }
  M.capture = -1;
}
static void BindKey(SDL_Scancode sc) {
  if (sc == SDL_SCANCODE_UNKNOWN) return;   /* a touch button, not a key */
  if (M.capture == NB) { BindFast(sc, 0); return; }
  const int idx = kKbIdx[M.capture];
  const SDL_Scancode old = keybinds_get_button(1, idx);
  for (int r = 0; r < NB; r++)           /* swap on conflict */
    if (r != M.capture && keybinds_get_button(1, kKbIdx[r]) == sc) keybinds_set_button(1, kKbIdx[r], old);
  if (sc == g_fastsc) { g_fastsc = old; FastKeySave(); }
  keybinds_set_button(1, idx, sc);
  keybinds_save();
  M.capture = -1;
}
static void BindPad(int btn) {
  if (M.capture == NB) { BindFast(0, btn); return; }
  const char *tok = TokForButton(btn);
  char old[16];
  if (!tok) return;
  snprintf(old, sizeof old, "%s", g_tok[M.capture]);
  for (int r = 0; r < NB; r++)
    if (r != M.capture && !strcasecmp(PadLabel(g_tok[r]), PadLabel(tok))) snprintf(g_tok[r], sizeof g_tok[r], "%s", old);
  if (!strcasecmp(PadLabel(g_fasttok), PadLabel(tok))) snprintf(g_fasttok, sizeof g_fasttok, "%s", old);
  snprintf(g_tok[M.capture], sizeof g_tok[0], "%s", tok);
  PadSave();
  M.capture = -1;
}

static void Push(int src, int dx, int dy) {
  if (!Mine(src)) return;
  Move(dx, dy);
  M.hdx = dx; M.hdy = dy; M.hsrc = src; M.hs = M.hl = SDL_GetTicks();
}
static void LetGo(int src) { if (M.hsrc == src) M.hdx = M.hdy = 0; }

/* The controller an event comes from. */
static int32_t EvPad(const SDL_Event *ev) {
#if SNESRECOMP_SDL3
  return (int32_t)(ev->type == SDL_CONTROLLERAXISMOTION ? ev->gaxis.which : ev->gbutton.which);
#else
  return ev->type == SDL_CONTROLLERAXISMOTION ? ev->caxis.which : ev->cbutton.which;
#endif
}

/* The stick as four directions. It counts from kStickOn and until it is back under kStickOff: with one limit
 * for both, a hand that trembles moves the line again and again. Of several controllers the stick that is
 * pushed farthest counts; a stick between two directions does not begin one. */
enum { kStickOn = 18000, kStickOff = 11000 };
static void StickMoved(int32_t who, bool vertical, int v) {
  int at = -1, x = 0, y = 0;
  for (int i = 0; i < 4 && at < 0; i++) if (M.pad[i].used && M.pad[i].who == who) at = i;
  for (int i = 0; i < 4 && at < 0; i++) if (!M.pad[i].used || (!M.pad[i].x && !M.pad[i].y)) at = i;
  if (at < 0) return;
  if (!M.pad[at].used || M.pad[at].who != who) { M.pad[at].used = 1; M.pad[at].who = who; M.pad[at].x = M.pad[at].y = 0; }
  if (vertical) M.pad[at].y = v; else M.pad[at].x = v;
  for (int i = 0; i < 4; i++) {
    const int ax = abs(M.pad[i].x), ay = abs(M.pad[i].y);
    if (M.pad[i].used && (ax > ay ? ax : ay) > (abs(x) > abs(y) ? abs(x) : abs(y))) { x = M.pad[i].x; y = M.pad[i].y; }
  }
  const int ax = abs(x), ay = abs(y), most = ax > ay ? ax : ay, less = ax > ay ? ay : ax;
  if (M.dir) {
    const int along = M.dir == 1 ? -y : M.dir == 2 ? y : M.dir == 3 ? -x : x;
    if (along > kStickOff) return;
    LetGo(SRC_STICK);
    if (most > kStickOff) { M.dir = 0; return; }        /* on the way to another direction: not yet */
    M.dir = 0;
  }
  if (most > kStickOn && most * 2 > less * 3) {
    M.dir = ay > ax ? (y < 0 ? 1 : 2) : (x < 0 ? 3 : 4);
    Push(SRC_STICK, M.dir == 3 ? -1 : M.dir == 4 ? 1 : 0, M.dir == 1 ? -1 : M.dir == 2 ? 1 : 0);
  }
}

/* A finger or the mouse on the menu, in the menu's own dots (256 x 224), from Quintet Enhanced Recomp: the row under it is chosen
 * and acts at once. On a value the left half goes back, the right half on; on the volume it sets the slider there. */
static void Tap(int x, int y) {
  int at = -1, best = 9;
  if (M.capture >= 0) { M.capture = -1; return; }
  if (x < 6 || x > 250) return;
  for (int i = 0; i < 32; i++)
    if (M.row_y[i] && abs(y - M.row_y[i] - 4) < best) { best = abs(y - M.row_y[i] - 4); at = i; }
  if (at < 0 || at >= RowCount() || !Selectable(at) || !Mine(SRC_TAP)) return;
  if (at != M.sel[M.scr]) { M.sel[M.scr] = at; M.armed = 0; g_note = NULL; }
  if (M.scr == SCR_MAIN && MainId(at) == MAIN_VOLUME) {
    if (x >= 122) snesrecomp_set_volume(Clampi((x - 128) * 100 / 62 / 5 * 5, 0, 100));
    return;
  }
  const QmItem *it = ItemAt(at);
  const int slot = M.scr == SCR_STATES && at == STA_SLOT, pic = M.scr == SCR_PICTURE ? PicId(at) : -1;
  const int steps = slot || OnScale() || (it && it->kind == kQm_Choice) || pic == PIC_SIZE || pic == PIC_VSYNC || pic == PIC_RENDERER || (M.scr == SCR_WIDE && at == 0);
  if (steps && (slot ? x < 88 : x < 204)) {
    if (x >= (slot ? 60 : 130)) Adjust(-1);           /* on the row's name: only choose it */
  } else Activate();
}

/* The round MENU button for a window of w by h dots: as the Android app's (PadLayout.java: its size and place sideways). */
enum { kButtonMost = 256 };
static int ButtonPlace(int w, int h, double *r, double *mid) {
  const double u = h < w ? h : w;
  *r = .056 * u;
  if (*r > kButtonMost / 2 - 2) *r = kButtonMost / 2 - 2;
  *mid = .01 * u + *r;
  return *r >= 8;
}
const uint32_t *Qm_Button(int w, int h, int *x, int *y, int *size) {
#ifndef __ANDROID__
  static uint32_t dot[kButtonMost * kButtonMost], word[34 * 10];
  static double drawn;
  double r, mid;
  if (!G || !HasTouch() || !Qm_ButtonState() || !ButtonPlace(w, h, &r, &mid)) return NULL;
  const int n = (int)(2 * r + 4);
  *size = n;
  *x = *y = (int)(mid - n / 2.0 + .5); if (*x < 0) *x = *y = 0;
  if (r == drawn) return dot;
  drawn = r;
  const double line = r * .035 > .75 ? r * .035 : .75;       /* half the ring's width */
  for (int j = 0; j < n; j++)
    for (int i = 0; i < n; i++) {
      const double away = hypot(i + .5 - n / 2.0, j + .5 - n / 2.0);
      double disc = r - away + .5, ring = line + .5 - fabs(away - (r - line));
      disc = disc < 0 ? 0 : disc > 1 ? 1 : disc; ring = ring < 0 ? 0 : ring > 1 ? 1 : ring;
      dot[j * n + i] = (uint32_t)(0x28 * disc * (1 - ring) + 0x90 * ring) << 24 | 0xFFFFFF;
    }
  memset(word, 0, sizeof word);
  snes_ovl_draw_text(word, 34, 10, 1, 1, "MENU", 0xFFFFFFFF, 1);
  int s = (int)(1.4 * r / 32 + .5); if (s < 1) s = 1;
  for (int pass = 0; pass < 2; pass++)                       /* a dark edge first: it must be seen on a bright sky too */
    for (int j = 0; j < 10 * s; j++)
      for (int i = 0; i < 34 * s; i++) {
        const int px = (n - 34 * s) / 2 + i + (pass ? 0 : (s + 1) / 2), py = (n - 10 * s) / 2 + j + (pass ? 0 : (s + 1) / 2);
        if (word[j / s * 34 + i / s] && px >= 0 && py >= 0 && px < n && py < n) dot[py * n + px] = pass ? 0xE0FFFFFF : 0x90000000;
      }
  return dot;
#else
  (void)w; (void)h; (void)x; (void)y; (void)size;
  return NULL;
#endif
}
/* A click or a finger at a dot of the window: 0 not on the button; 1 it was, nothing else to do; 2 open the menu. */
int Qm_ButtonPress(int x, int y, int w, int h) {
#ifndef __ANDROID__
  static uint32_t last;
  const uint32_t now = SDL_GetTicks();
  double r, mid;
  if (!G || !HasTouch() || !ButtonPlace(w, h, &r, &mid) || hypot(x - mid, y - mid) > 1.2 * r) return 0;
  if (last && (int32_t)(now - last) < 250) return 1;                    /* a Steam Deck may send one touch twice */
  last = now | 1;
  if (!Qm_ButtonState()) { Qm_ButtonPeek(); return 1; }
  if (!M.open) return 2;
  Close();
#else
  (void)x; (void)y; (void)w; (void)h;
  return 0;
#endif
  return 1;
}

void Qm_Event(const SDL_Event *ev, int pad_button) {
  if (!M.open) return;
  switch (ev->type) {
  case SDL_MOUSEBUTTONDOWN: {
    int x, y;
    if (ev->button.button == SDL_BUTTON_LEFT && SDL_GetTicks() - M.open_t > 250 && snesrecomp_menu_point((int)ev->button.x, (int)ev->button.y, &x, &y)) Tap(x, y);
    break;
  }
  case SDL_KEYDOWN: {
    const int key = SNESRECOMP_SDL_EVENT_KEY(*ev), repeat = SNESRECOMP_SDL_EVENT_REPEAT(*ev);
#if SNESRECOMP_SDL3
    const SDL_Scancode sc = ev->key.scancode;
#else
    const SDL_Scancode sc = ev->key.keysym.scancode;
#endif
    if (M.capture >= 0 && M.scr == SCR_KEYS) {
      if (key == SDLK_ESCAPE) M.capture = -1;
      else if (key != SDLK_INSERT && !repeat) BindKey(sc);
      return;
    }
    if (repeat && (key == SDLK_INSERT || key == SDLK_ESCAPE)) return;
    if (key != SDLK_INSERT && key != SDLK_ESCAPE && key != SDLK_BACKSPACE && key != SDLK_UP && key != SDLK_DOWN && key != SDLK_LEFT &&
        key != SDLK_RIGHT && key != SDLK_RETURN && key != SDLK_KP_ENTER && key != SDLK_SPACE) return;
    if ((key == SDLK_INSERT || key == SDLK_ESCAPE) && SDL_GetTicks() - M.open_t < 250) return;   /* what opened it, once more */
    if (!Mine(SRC_KEYS)) return;
    if (key == SDLK_INSERT) { Close(); return; }
    if (key == SDLK_ESCAPE || key == SDLK_BACKSPACE) { Back(); return; }
    if (key == SDLK_UP) Move(0, -1);
    else if (key == SDLK_DOWN) Move(0, 1);
    else if (key == SDLK_LEFT) { if (!repeat || OnScale()) Move(-1, 0); }
    else if (key == SDLK_RIGHT) { if (!repeat || OnScale()) Move(1, 0); }
    else if ((key == SDLK_RETURN || key == SDLK_KP_ENTER || key == SDLK_SPACE) && !repeat && M.capture < 0) Activate();
    break;
  }
  case SDL_CONTROLLERBUTTONDOWN:
    if (M.capture >= 0) {
      if (M.scr == SCR_PADS && SDL_GetTicks() - M.capture_t > 150) BindPad(pad_button);
      return;
    }
    switch (pad_button) {
    case kGamepadBtn_DpadUp:    Push(SRC_PAD + EvPad(ev), 0, -1); break;
    case kGamepadBtn_DpadDown:  Push(SRC_PAD + EvPad(ev), 0, 1);  break;
    case kGamepadBtn_DpadLeft:  Push(SRC_PAD + EvPad(ev), -1, 0); break;
    case kGamepadBtn_DpadRight: Push(SRC_PAD + EvPad(ev), 1, 0);  break;
    case kGamepadBtn_A:                                                            /* the lower button */
    case kGamepadBtn_B:                                                            /* the right button */
      if (!Mine(SRC_PAD + EvPad(ev))) break;
      if ((pad_button == kGamepadBtn_B) == (snes_ovl_accept_right != 0)) Activate(); else Back();
      break;
    case kGamepadBtn_Start:
    case kGamepadBtn_Guide: if (Mine(SRC_PAD + EvPad(ev))) Close(); break;
    default: break;
    }
    break;
  case SDL_CONTROLLERBUTTONUP: {
    const int b = SNESRECOMP_SDL_EVENT_BUTTON(*ev);
    if (b == SDL_CONTROLLER_BUTTON_DPAD_UP || b == SDL_CONTROLLER_BUTTON_DPAD_DOWN ||
        b == SDL_CONTROLLER_BUTTON_DPAD_LEFT || b == SDL_CONTROLLER_BUTTON_DPAD_RIGHT)
      LetGo(SRC_PAD + EvPad(ev));
    break;
  }
  case SDL_CONTROLLERDEVICEREMOVED:       /* it cannot let go any more */
    memset(M.pad, 0, sizeof M.pad);
    M.dir = M.hdx = M.hdy = 0;
    break;
  case SDL_CONTROLLERAXISMOTION: {
    const int ax = SNESRECOMP_SDL_EVENT_AXIS(*ev), v = SNESRECOMP_SDL_EVENT_AXIS_VALUE(*ev);
    if (ax == SDL_CONTROLLER_AXIS_LEFTX || ax == SDL_CONTROLLER_AXIS_LEFTY) {
      if (M.capture < 0) StickMoved(EvPad(ev), ax == SDL_CONTROLLER_AXIS_LEFTY, v);
    } else if (ax == SDL_CONTROLLER_AXIS_TRIGGERLEFT || ax == SDL_CONTROLLER_AXIS_TRIGGERRIGHT) {
      /* The triggers are axes, so a press is made here; the same limits as in the host. */
      const int t = ax == SDL_CONTROLLER_AXIS_TRIGGERRIGHT, was = M.trig[t];
      if (v >= 16000) M.trig[t] = 1; else if (v < 12000) M.trig[t] = 0;
      if (M.trig[t] && !was && M.capture >= 0 && M.scr == SCR_PADS && SDL_GetTicks() - M.capture_t > 150)
        BindPad(t ? kGamepadBtn_R2 : kGamepadBtn_L2);
    }
    break;
  }
  default: break;
  }
}

/* ── Drawing ─────────────────────────────────────────────────────────────── */

static uint32_t L[LW * LH];
static uint32_t P[512 * 448];

static void Fill(int x, int y, int w, int h, uint32_t c) { snes_ovl_fill_rect(L, LW, LH, x, y, w, h, c); }
static void Box(int x, int y, int w, int h, uint32_t c) { snes_ovl_stroke_rect(L, LW, LH, x, y, w, h, c); }
static void Text(int x, int y, const char *s, uint32_t c) {
  snes_ovl_draw_text(L, LW, LH, x + 1, y + 1, s, C_SHADOW, 1);
  snes_ovl_draw_text(L, LW, LH, x, y, s, c, 1);
}
static void TextC(int y, const char *s, uint32_t c) { s = Tr(s); Text((LW - Len(s) * 8) / 2, y, s, c); }
static void TextR(int y, const char *s, uint32_t c) { Text(240 - Len(s) * 8, y, s, c); }

static void Frame(void) {
  memset(M.row_y, 0, sizeof M.row_y);
  Fill(4, 8, 248, 208, C_BG);
  for (int y = 10; y < 214; y += 2) Fill(6, y, 244, 1, C_STRIPE);
  Box(4, 8, 248, 208, C_EDGE);
  Box(6, 10, 244, 204, C_MID);
  static const int cx[4] = { 4, 251, 4, 251 }, cy[4] = { 8, 8, 215, 215 };
  for (int i = 0; i < 4; i++) L[cy[i] * LW + cx[i]] = 0;
  Fill(7, 24, 242, 1, C_MID);
}
static void RowAt(int i, int y, const char *label, uint32_t c) {
  const int sel = M.sel[M.scr] == i;
  if (i >= 0 && i < 32) M.row_y[i] = y;
  if (sel) {
    Fill(8, y - 2, 240, 12, C_BG2);
    for (int j = 0; j < 7; j++)
      for (int k = 0; k <= (j < 4 ? j : 6 - j); k++) L[(y + 1 + j) * LW + 12 + k] = C_SEL;
  }
  Text(24, y, Tr(label), sel ? C_SEL : c);
}
static void Choice(int y, const char *v, int sel, uint32_t c) {
  char b[64];
  snprintf(b, sizeof b, sel ? "< %s >" : "%s", Tr(v));
  TextR(y, b, sel && c == C_MID ? C_LIGHT : c);
}
static void Toggle(int y, int on, int sel) { Choice(y, on ? "ON" : "OFF", sel, on ? C_GREEN : C_MID); }
static void Slider(int y, int pct, int sel) {
  const int x = 128, steps = 20;
  char b[8];
  Box(x, y, steps * 3 + 3, 8, C_MID);
  for (int i = 0; i < steps; i++) Fill(x + 2 + i * 3, y + 2, 2, 4, i * 5 < pct ? (sel ? C_GOLD : C_BLUE) : C_BG2);
  snprintf(b, sizeof b, "%d%%", pct);
  TextR(y, b, C_LIGHT);
}
/* One message at a time in the line at 178, and only this function writes there: the question, then what has happened, then the restart, then the help.
 * (Two of them lay on each other on the SAVE STATES page; from Quintet Recomp, 0fa57fa.) */
static void Footer(const char *help) {
  Fill(7, 174, 242, 1, C_MID);
  if (M.armed) TextC(178, "PRESS AGAIN TO CONFIRM", C_RED);
  else if (g_note && M.scr == SCR_STATES) TextC(178, g_note, C_GOLD);
  else if (M.restart_note && (!help || !help[0])) TextC(178, "COUNTS FROM THE NEXT START ON", C_GOLD);
  else if (help) TextC(178, help, C_GOLD);
#ifdef __ANDROID__
  TextC(189, "TAP A LINE, OR USE THE BUTTONS", C_DIM);
#else
  TextC(189, "UP/DOWN MOVE  LEFT/RIGHT SET", C_DIM);
#endif
  TextC(199, snes_ovl_accept_right ? "B/CIRCLE OK  A/CROSS BACK" : "A/CROSS OK  B/CIRCLE BACK", C_DIM);
}
static void More(int y) { TextR(y, ">>", C_BLUE); }

/* (the CRT filter is gone in all games: the user, 2026-12-31) */

static void DrawItem(const QmItem *it, int row, int y) {
  const int sel = M.sel[M.scr] == row;
  char b[48];
  switch (it->kind) {
  case kQm_Header: Text(12, y, Tr(it->label), C_BLUE); break;
  case kQm_Info:
    Text(24, y, Tr(it->label), C_DIM);
    it->value_text(it->ud, 0, b, sizeof b);
    TextR(y, b, C_DIM);
    break;
  case kQm_Toggle: RowAt(row, y, it->label, C_LIGHT); Toggle(y, it->get(it->ud), sel); break;
  case kQm_Choice:
    RowAt(row, y, it->label, C_LIGHT);
    Choice(y, it->choices[Clampi(it->get(it->ud), 0, it->count - 1)], sel, it->get(it->ud) ? C_GREEN : C_MID);
    break;
  case kQm_Action: RowAt(row, y, it->label, sel && M.armed ? C_RED : C_LIGHT); break;
  }
}

static void DrawMain(void) {
  static const char *const name[MAIN_N] = { "PICTURE", "WIDESCREEN", "ACCESSIBILITY", "VOLUME", "CLEARER SOUND", "CONTROLS", "GAME OPTIONS", "SAVE STATES", "RESET GAME", "RESUME", "QUIT GAME" };
  static const char *const help[MAIN_N] = { "SIZE, SMOOTHING, SPRITES", "THE SHAPE OF THE PICTURE", "SOFTER FLASHES", "MUSIC AND SOUND EFFECTS", "LESS MUFFLED THAN THE ORIGINAL",
    "BUTTONS, KEYS AND THE STICK", "EXTRAS OF THIS GAME", "SAVE OR LOAD ANYWHERE", "BACK TO THE TITLE SCREEN", "BACK TO THE GAME", "UNSAVED PROGRESS IS LOST" };
  const int s = M.sel[SCR_MAIN];
  TextC(14, "SETTINGS", C_GOLD);
  for (int r = 0; r < MainCount(); r++) {
    const int y = 30 + 13 * r, i = MainId(r);          /* eleven lines end above the help */
    RowAt(r, y, name[i], C_LIGHT);
    if (i == MAIN_VOLUME) Slider(y, g_config.volume, s == r);
    else if (i == MAIN_CLEAR) Toggle(y, g_clear, s == r);
    else if (i == MAIN_PICTURE || i == MAIN_WIDE || i == MAIN_ACCESS || i == MAIN_CONTROLS || i == MAIN_GAME || i == MAIN_STATES) More(y);
  }
  Footer(help[MainId(s)]);
}

static int WholeScreen(void) {
#ifdef __ANDROID__
  return 1;
#else
  return snesrecomp_get_fullscreen();
#endif
}
static void DrawPicture(void) {
  static const char *const kVsync[3] = { "OFF", "ON", "ADAPTIVE" };
  static const char *const name[PIC_N] = { "DISPLAY", "WINDOW SIZE", "SMOOTHING", "VSYNC", "FRAME BLEND", "SPRITE LIMIT", "SLOWDOWN", "FPS COUNTER", "HD MODE 7", "RENDERER", "START SCREEN", "BACK" };
  static const char *const help[PIC_N] = { "WINDOW OR FULL SCREEN", "ONLY COUNTS IN A WINDOW", "SOFT PIXELS INSTEAD OF SHARP",
    "NO TORN PICTURES", "MIXES PICTURES, LESS FLICKER", "REMOVED: NO SPRITE FLICKER", "REMOVED: NO LAG WHEN BUSY", "SHOW PICTURES PER SECOND",
    "SHARPER MAPS AND FLYING SCENES", "COUNTS FROM THE NEXT START ON", "WITH THE ROM, PLAY AND EXIT", "" };
  const int s = PicId(M.sel[SCR_PICTURE]), full = WholeScreen();
  int ww = 0, wh = 0;
  char b[48];
  TextC(14, "PICTURE", C_GOLD);
  const int many = RowCount() > 11 ? 2 : RowCount() > 10;      /* UI Master: 12 rows, 11 apart */
  for (int r = 0; r < RowCount(); r++) {
    const int y = many == 2 ? 30 + 11 * r : many ? 30 + 13 * r : 33 + 14 * r, i = PicId(r);
    RowAt(r, y, name[i], C_LIGHT);
    switch (i) {
    case PIC_DISPLAY: Choice(y, full ? "FULL SCREEN" : "WINDOW", s == i, C_BLUE); break;
    case PIC_SIZE:
      snesrecomp_window_size(&ww, &wh);
      snprintf(b, sizeof b, "%dx%d", ww, wh);
      Choice(y, b, s == i, full ? C_MID : C_BLUE); break;
    case PIC_SMOOTH: Toggle(y, snesrecomp_get_linear_filtering(), s == i); break;
    case PIC_VSYNC: Choice(y, kVsync[Clampi(snesrecomp_get_vsync(), 0, 2)], s == i, C_BLUE); break;
    case PIC_BLEND: Toggle(y, snesrecomp_get_frame_blend(), s == i); break;
    case PIC_SPRITES: Choice(y, snesrecomp_get_no_sprite_limits() ? "REMOVED" : "ORIGINAL", s == i, C_BLUE); break;
    case PIC_SLOW: Choice(y, snesrecomp_slowdown(0) ? "ORIGINAL" : "REMOVED", s == i, C_BLUE); break;
    case PIC_FPS: Toggle(y, snes_osd_fps_visible(), s == i); break;
    case PIC_GROUND: Toggle(y, snesrecomp_hd_ground(0) > 0, s == i); break;
    case PIC_RENDERER: { char n[24]; snprintf(n, sizeof n, "%.20s", snesrecomp_renderer(0)); for (char *p = n; *p; p++) *p = (char)toupper((unsigned char)*p); Choice(y, n, s == i, C_BLUE); break; }
    case PIC_START: Choice(y, UiButtons_SkipStart() ? "SKIPPED" : "SHOWN", s == i, C_BLUE); break;
    default: break;
    }
  }
  Footer(s != PIC_GROUND ? help[s] : M.restart_note ? "COUNTS FROM THE NEXT START ON" : snesrecomp_hd_ground(0) == 2 ? "NOT SHOWN: OLD GRAPHICS DRIVER" : help[s]);
}

static void DrawWide(void) {
  const int n = RowCount(), s = M.sel[SCR_WIDE], sh = Qm_Shape();
  const QmItem *it = ItemAt(s);
  TextC(14, "WIDESCREEN", C_GOLD);
  for (int i = 0; i < n; i++) {
    const int y = 36 + 17 * i;
    if (i == 0) { RowAt(0, y, "SHAPE", C_LIGHT); Choice(y, kShapeName[sh], s == 0, C_GREEN); }
    else if (i == n - 1) RowAt(i, y, "BACK", C_LIGHT);
    else DrawItem(ItemAt(i), i, y);
  }
  Footer(s == 0 ? (s_upright ? "HELD UPRIGHT: ALWAYS 4:3" : sh == kQmShape_Auto ? "16:9 OR 4:3, WHAT FITS BETTER" : sh == kQmShape_4x3 ? "AS ON THE CONSOLE" : "ALWAYS THIS SHAPE") : it ? it->help : "");
}

static void DrawGame(void) {
  enum { VISIBLE = 10 };
  const int n = RowCount(), s = M.sel[SCR_GAME];
  const QmItem *it = ItemAt(s);
  TextC(14, "GAME OPTIONS", C_GOLD);
  if (s < M.top + 1) M.top = s - 1;            /* the row above stays in sight: it may be a heading */
  if (s >= M.top + VISIBLE) M.top = s - VISIBLE + 1;
  M.top = Clampi(M.top, 0, n > VISIBLE ? n - VISIBLE : 0);
  for (int i = M.top; i < n && i < M.top + VISIBLE; i++) {
    const int y = 32 + 14 * (i - M.top);
    if (i == n - 1) RowAt(i, y, "BACK", C_LIGHT); else DrawItem(ItemAt(i), i, y);
  }
  for (int k = 0; k < 4; k++) {                /* more rows above, more below */
    if (M.top > 0) Fill(128 - k, 26 + k, 2 * k + 1, 1, C_GOLD);
    if (M.top + VISIBLE < n) Fill(128 - k, 173 - k, 2 * k + 1, 1, C_GOLD);
  }
  Footer(it && it->restart && M.restart_note ? NULL : it ? it->help : "");
}

static void DrawAccess(void) {
  const int n = RowCount(), s = M.sel[SCR_ACCESS];
  const QmItem *it = ItemAt(s);
  TextC(14, "ACCESSIBILITY", C_GOLD);
  for (int i = 0; i < n; i++) {
    const int y = 36 + 17 * i;
    if (i == n - 1) RowAt(i, y, "BACK", C_LIGHT); else DrawItem(ItemAt(i), i, y);
  }
  TextC(146, "SMALL FLASHES STAY. THIS IS", C_DIM);      /* it must not promise more than it does; the words are Quintet's */
  TextC(157, "NO GUARANTEE OF SAFETY.", C_DIM);
  Footer(it ? it->help : "");
}

static void DrawStates(void) {
  static const char *const help[STA_N] = { "TWELVE PLACES TO KEEP ONE", "KEEPS THIS VERY MOMENT", "BACK TO THE MOMENT KEPT", "QUIT AND GO ON FROM THERE", "" };
  static const char *const name[STA_N] = { "SLOT", "SAVE", "LOAD", "CONTINUE", "BACK" };
  enum { PX = 114, PY = 32 };
  const int s = M.sel[SCR_STATES];
  char b[16];
  SlotRead();
  TextC(14, "SAVE STATES", C_GOLD);
  for (int i = 0; i < STA_N; i++) RowAt(i, 38 + 20 * i, name[i], i == STA_LOAD && !g_st.there ? C_MID : C_LIGHT);
  {          /* a box as on the start screen: ON or OFF does not fit beside the picture */
    const int y = 38 + 20 * STA_KEEP, on = s == STA_KEEP;
    const uint32_t c = on ? C_SEL : g_goon ? C_GREEN : C_MID;
    Fill(95, y - 1, 9, 9, c); Fill(96, y, 7, 7, C_BG);
    if (g_goon) Fill(97, y + 1, 5, 5, c);
  }
  snprintf(b, sizeof b, s == STA_SLOT ? "<%d>" : " %d ", g_slot + 1);
  Text(72, 38, b, s == STA_SLOT ? C_SEL : C_BLUE);
  Fill(PX - 2, PY - 2, kThumbW + 4, kThumbH + 4, C_MID);
  if (g_st.pic) for (int y = 0; y < kThumbH; y++) for (int x = 0; x < kThumbW; x++) L[(PY + y) * LW + PX + x] = 0xFF000000u | g_st.dot[y * kThumbW + x];
  else Fill(PX, PY, kThumbW, kThumbH, C_BG);
  const char *in = Tr(g_st.there ? g_st.pic ? "" : "NO PICTURE" : "EMPTY");
  Text(PX + (kThumbW - Len(in) * 8) / 2, PY + 52, in, C_DIM);
  Text(PX, PY + kThumbH + 6, g_st.when, C_LIGHT);
  Footer(s == STA_SAVE && g_st.there ? "REPLACES THE ONE KEPT HERE" : help[s]);
}

static void DrawControls(void) {
  static const char *const help[CTL_N] = { "CHANGE THE KEYS", "CHANGE THE BUTTONS", "HOW FAR TO PUSH THE STICK", "ONLY IN MENUS, NOT IN THE GAME", "LESS DELAY, MORE WORK", "ITS BUTTON: ONCE, OR HELD", "HOW FAST IT RUNS THEN", "", "" };
  static const char *const name[CTL_N] = { "KEYBOARD", "CONTROLLER", "STICK DEAD ZONE", "MENU ACCEPTS", "RUN-AHEAD", "FAST FORWARD", "FAST SPEED", "MENU BUTTON", "BACK" };
  static const char *const speed[4] = { "2X", "3X", "4X", "MAXIMUM" };
  const int s = M.sel[SCR_CONTROLS], ahead = snesrecomp_get_run_ahead(), step = HasTouch() ? 11 : 12;
  char b[16];
  TextC(14, "CONTROLS", C_GOLD);
  for (int i = 0, y = 31; i < CTL_N; i++) {
    if (!Selectable(i)) continue;
    RowAt(i, y, name[i], C_LIGHT);
    switch (i) {
    case CTL_KEYS: case CTL_PAD: More(y); break;
    case CTL_DEAD: snprintf(b, sizeof b, "%d%%", DeadzonePercent()); Choice(y, b, s == i, C_BLUE); break;
    case CTL_OK: Choice(y, snes_ovl_accept_right ? "B/CIRCLE" : "A/CROSS", s == i, C_BLUE); break;
    case CTL_AHEAD: snprintf(b, sizeof b, ahead ? "%d" : "OFF", ahead); Choice(y, b, s == i, ahead ? C_GREEN : C_MID); break;
    case CTL_FAST: Choice(y, g_fasthold ? "HOLD" : "TOGGLE", s == i, C_BLUE); break;
    case CTL_SPEED: Choice(y, speed[g_fastspeed], s == i, C_BLUE); break;
    case CTL_BUTTON: Choice(y, g_button ? "SHOWN" : "HIDDEN", s == i, g_button ? C_GREEN : C_MID); break;
    default: break;
    }
    y += step;
  }
  const int at = step == 11 ? 130 : 127;
  Text(24, at, Tr("SHORTCUTS"), C_BLUE);
  static const char *const cut[4][2] = { { "SAVE STATES", "SELECT + R" }, { "REWIND", "SELECT + R3" }, { "THIS MENU", "SELECT + L3" },
    { "OR HOLD 1 S", "SELECT + START" } };
  for (int i = 0; i < 4; i++) { const int y = at + (step == 11 ? 9 : 10) + 9 * i - (step == 11 && i == 3); Text(24, y, Tr(cut[i][0]), C_DIM); TextR(y, cut[i][1], C_DIM); }
  Footer(s != CTL_BUTTON ? help[s] : g_button ? "OPENS THIS MENU BY FINGER" : "TAP ITS PLACE TO SEE IT AGAIN");
}

static void DrawBinds(int keys) {
  int y = 29;
  char v[64];
  TextC(14, keys ? "KEYBOARD" : "CONTROLLER", C_GOLD);
  for (int i = 0; i <= NB; i++, y += 11) {
    RowAt(i, y, i == NB ? "FAST FORWARD" : kRowName[i], C_LIGHT);
    snprintf(v, sizeof v, "%.60s", i == NB ? (keys ? SDL_GetScancodeName(g_fastsc) : PadLabel(g_fasttok)) : keys ? SDL_GetScancodeName(keybinds_get_button(1, kKbIdx[i])) : PadLabel(g_tok[i]));
    if (!v[0]) snprintf(v, sizeof v, "%s", Tr("NONE"));
    for (char *p = v; *p; p++) *p = (char)toupper((unsigned char)*p);
    v[16] = 0;
    TextR(y, v, M.capture == i ? C_RED : C_BLUE);
  }
  RowAt(NB + 1, y, "STANDARD BUTTONS", C_LIGHT);
  RowAt(NB + 2, y + 11, "BACK", C_LIGHT);
  TextC(201, snes_ovl_accept_right ? "B/CIRCLE CHANGE  A/CROSS BACK" : "A/CROSS CHANGE  B/CIRCLE BACK", C_DIM);
  if (M.capture >= 0) {
    Fill(16, 78, 224, 60, C_BG);
    Box(16, 78, 224, 60, C_GOLD);
    Box(18, 80, 220, 56, C_MID);
    TextC(88, keys ? "PRESS A KEY FOR" : "PRESS A BUTTON FOR", C_LIGHT);
    TextC(102, M.capture == NB ? "FAST FORWARD" : kRowName[M.capture], C_GOLD);
    TextC(118, keys ? "ESC CANCELS" : "WAIT TO CANCEL", C_DIM);
  }
}

/* For tests: QM_SCRIPT="DDA.sB" presses one button every few pictures (U D L R, A ok, B back, . wait) and
 * s writes the panel to $SNESRECOMP_DUMP_DIR/menu_<n>.ppm and the whole window to window_<n>.ppm there; the menu closes when the script ends. */
static void ScriptStep(void) {
  static const char *p = (const char *)1;
  static unsigned pump, shots;
  if (p == (const char *)1) p = getenv("QM_SCRIPT");
  if (!p || ++pump % 4) return;
  switch (*p) {
  case 'U': Move(0, -1); break;
  case 'D': Move(0, 1); break;
  case 'L': Move(-1, 0); break;
  case 'R': Move(1, 0); break;
  case 'A': Activate(); break;
  case 'B': Back(); break;
  case 's': {
    const char *dir = getenv("SNESRECOMP_DUMP_DIR");
    char path[600];
    snprintf(path, sizeof path, "%s/menu_%02u.ppm", dir ? dir : ".", shots);
    FILE *f = fopen(path, "wb");
    if (f) {
      fprintf(f, "P6\n%d %d\n255\n", LW, LH);
      for (int i = 0; i < LW * LH; i++) { fputc(L[i] >> 16 & 255, f); fputc(L[i] >> 8 & 255, f); fputc(L[i] & 255, f); }
      fclose(f);
    }
    snprintf(path, sizeof path, "%s/window_%02u.ppm", dir ? dir : ".", shots++);
    snesrecomp_window_shot(path);
    break;
  }
  case 0: p = NULL; Close(); return;
  default: break;
  }
  if (p) p++;
}

const uint32_t *Qm_Panel(int *w, int *h) {
  const uint32_t now = SDL_GetTicks();
  if ((M.hdx || M.hdy) && now - M.hs >= SNES_OVL_REPEAT_DELAY && now - M.hl >= SNES_OVL_REPEAT_RATE) {
    M.hl = now;
    if (Mine(M.hsrc)) Move(OnScale() ? M.hdx : 0, M.hdy);
  }
  if (M.capture >= 0 && M.scr == SCR_PADS && now - M.capture_t > 5000) M.capture = -1;

  memset(L, 0, sizeof L);
  Frame();
  switch (M.scr) {
  case SCR_MAIN: DrawMain(); break;
  case SCR_PICTURE: DrawPicture(); break;
  case SCR_WIDE: DrawWide(); break;
  case SCR_CONTROLS: DrawControls(); break;
  case SCR_GAME: DrawGame(); break;
  case SCR_ACCESS: DrawAccess(); break;
  case SCR_STATES: DrawStates(); break;
  case SCR_KEYS: DrawBinds(1); break;
  case SCR_PADS: DrawBinds(0); break;
  }
  for (int y = 0; y < LH; y++) {               /* twice the size */
    uint32_t *d = &P[y * 2 * 512];
    for (int x = 0; x < LW; x++) d[x * 2] = d[x * 2 + 1] = L[y * LW + x];
    memcpy(d + 512, d, 512 * sizeof(uint32_t));
  }
  *w = 512;
  *h = 448;
  ScriptStep();
  return P;
}
