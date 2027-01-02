/*
 * The settings menu shared by Soul Blazer, Illusion of Gaia and Terranigma.
 *
 * This file and quintet_menu.c are the same in all three ports; what differs is the QmGame each game
 * hands over. The desktop host shows the menu over the frozen game (SnesDesktopHostGame.menu_*).
 *
 * This copy is the one of the U.N. Squadron recomp, unchanged. It adds: colours per game, an ACCESSIBILITY page, and rows that are hidden when
 * the game does not have them (widescreen, game options).
 *
 * Grown out of Soul Blazer's sb_menu.c by NineKain. PolyForm Noncommercial 1.0.0.
 */
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "desktop/sdl_compat.h"

/* Picture shapes. A game offers the first `shapes` of them. */
enum { kQmShape_Auto, kQmShape_4x3, kQmShape_16x9, kQmShape_Count };   /* two shapes, 4:3 and 16:9 (the user, 2027-01-01) */

typedef enum { kQm_Header, kQm_Info, kQm_Toggle, kQm_Choice, kQm_Action } QmKind;

/* A row of a page the game fills: WIDESCREEN (after the picture shape) and GAME OPTIONS. */
typedef struct QmItem {
  QmKind kind;
  const char *label, *help;
  int (*get)(void *ud);
  void (*set)(void *ud, int value);
  const char *const *choices;
  int count;
  void (*value_text)(void *ud, int value, char *out, size_t cap);   /* Info */
  void (*action)(void *ud);
  void *ud;
  int confirm;                       /* Action: press twice */
  int restart;                       /* the change counts from the next start on */
} QmItem;

/* The menu's colours (0xFFRRGGBB). NULL in QmGame: the shared ones. */
typedef struct QmPalette {
  uint32_t bg, stripe, row, frame, text, mid, dim, title, sel, value, on, alarm, shadow;
} QmPalette;

typedef struct QmGame {
  const char *ini;                   /* the menu's own settings, a file beside config.ini */
  int shapes;
  /* Is the picture wide / make it wide. NULL: the host's own Widescreen setting. */
  int (*wide_get)(void);
  void (*wide_set)(int on);
  int shape_rules;                   /* the shape stored here decides at every start, not the launcher */
  const QmItem *wide_items; int n_wide_items;
  const QmItem *items; int n_items;  /* GAME OPTIONS */
  /* The game's own lines in the ini: ini_key returns 1 for a key it knows. */
  int (*ini_key)(const char *key, int value);
  void (*ini_write)(FILE *f);
  const QmPalette *palette;
  const QmItem *access_items; int n_access_items;   /* ACCESSIBILITY */
  int start_screen;                  /* the program has our start screen (start_screen.h): a row to show or skip it */
  int (*playing)(void);              /* does somebody play, not the title, a demo or a file menu? For CONTINUE (keep_place.h); NULL: no such line */
  const char *(*translate)(const char *english);   /* NULL result: keep the English text */
} QmGame;

void Qm_Install(const QmGame *game);
void Qm_Frame(void);                 /* once per simulated frame */
int  Qm_IniValue(const char *key, int none);   /* one line of that file, before the menu has read it (after_config); none: there is no such line */
/* The game provides it: the finer turning ground (HD Mode 7), 1 on, 2 on but not to be had on this PC, 0 off, -1 not in this program; toggle: change it first. Counts from the next start. */
int  snesrecomp_hd_ground(int toggle);
/* The game provides it: the console's slowdown, 1 as it was, 0 removed, -1 no such line; toggle: change it first. */
int  snesrecomp_slowdown(int toggle);
void Qm_Leave(void);                 /* the program ends, the machine still stands: keeps the place for CONTINUE */
void Qm_Save(void);                  /* after the game changed one of its own settings */

int    Qm_Shape(void);               /* the shape in effect; 4x3 while the picture is not wide */
double Qm_ShapeAspect(void);         /* its width / height, 0 for Auto */
int    Qm_Opened(void);              /* 1: the menu was open once since the start */
/* The MENU button of a touch screen, top left (menu_button.h draws it; Android has its own). */
const uint32_t *Qm_Button(int w, int h, int *x, int *y, int *size);
int    Qm_ButtonPress(int x, int y, int w, int h);      /* 0 not on it, 1 dealt with, 2 open the menu */
int    Qm_ButtonState(void);         /* 2 shown, 1 hidden but shown for a moment, 0 hidden */
void   Qm_ButtonPeek(void);
int    Qm_TouchScreen(void);         /* this device has one */
int    Qm_Upright(int w, int h);      /* tell it the screen; 1: held upright, where the picture is always 4:3 (the user, 2026-12-31) */

int    Qm_Fast(void);                /* fast forward: 0 off, 2, 3, 4 times, 99 as fast as it goes */
void   Qm_FastKey(int pressed);      /* its key or button */

/* SnesDesktopHostGame.menu_* */
void Qm_Open(void);
void Qm_OpenStates(void);            /* at the page SAVE STATES */
int  Qm_IsOpen(void);
void Qm_Event(const SDL_Event *ev, int pad_button);
const uint32_t *Qm_Panel(int *w, int *h);
int  Qm_AcceptRight(void);           /* the player wants the right button to accept in menus */
