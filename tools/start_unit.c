/* The start screen (port/src/start_screen.c) without the game, worked by START_SCRIPT. Built and run by test_start_screen.sh. After
 * Quintet Enhanced Recomp's tests/start_unit.c; same maintainer, PolyForm Noncommercial 1.0.0.   start_unit [KNOWN_ROM] */
#include <SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include "start_screen.h"
#include "keep_place.h"
/* What the game gives: no place to go on from, no touch screen. */
void KeepPlace_Game(uint32_t c, const char *v) { (void)c; (void)v; }
int KeepPlace_There(void) { return getenv("START_GOON") != NULL; }
void KeepPlace_Take(int t) { printf("continue %d\n", t); }
int Qm_TouchScreen(void) { return getenv("START_DECK") != NULL; }
static const QmPalette P = { .bg = 0xFF000000u, .stripe = 0xFF0D0C14u, .row = 0xFF420084u, .frame = 0xFFAD0000u, .text = 0xFFFFFFFFu, .mid = 0xFF848684u,
  .dim = 0xFFA5A6C6u, .title = 0xFFE7E7C6u, .sel = 0xFFFFFFFFu, .value = 0xFF42A6C6u, .on = 0xFFA5E7C6u, .alarm = 0xFFEF7D57u, .shadow = 0xFF000000u };          /* as in reduced_flashing.c */
int main(int c, char **v) {
  const StartGame g = { .title = "ACTRAISER 2", .version = "0.0.0", .rom_name = "ActRaiser 2 (USA)", .rom_crc = ROM_ZIP_WANTED_CRC, .label = 0x420084, .stripe = 0xAD0000, .palette = &P };
  char rom[1024] = "";
  const int r = StartScreen_Run(&g, c > 1 ? v[1] : NULL, rom, sizeof rom);
  printf("%d|%s|%d\n", r, rom, StartScreen_Skipped(&g, rom));
  SDL_Quit();
  return 0;
}
