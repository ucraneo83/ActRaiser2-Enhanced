/* SLOWDOWN on the settings menu's PICTURE page, kept in menu.ini ("slowdown", 1: as on the console). REMOVED unless the player switches it (the user,
 * 2027-01-01, for all recomps). When much is going on, the console's processor does not finish its work for a picture in time and the game stands still
 * for that picture. REMOVED uses snesrecomp's Native Pace (docs/NATIVE_PACE.md there): at the end of the visible picture the clock of the picture and
 * of the sound waits until the game has finished. What the game reckons stays its own. Comparisons with the console need ORIGINAL.
 * (PolyForm Noncommercial 1.0.0, as the rest of this port.) */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common_rtl.h"
#include "cpu_state.h"
#include "snes/snes.h"
extern Snes *g_snes;
#include "beam_frame_driver.h"
#include "pace.h"
#include "quintet_menu.h"

enum { kLongestWait = 262 };         /* lines: one picture's worth; the framework's own default */
static int s_original;

static void Report(void) {
    SnesNativePaceStats s;
    snes_beam_frame_driver_native_pace_stats(&s);
    fprintf(stderr, "slowdown: %llu pictures, %llu helped, %llu of them to the limit, %.0f lines\n", (unsigned long long)s.fields,
            (unsigned long long)s.held, (unsigned long long)s.limit_reached, s.uncounted_clocks / 1364.0);
}
static void Apply(void) {
    snes_beam_frame_driver_set_native_pace_nmi_off(true);      /* it works with the interrupt off and switches it on before it waits ($00:8418) */
    snes_beam_frame_driver_set_native_pace(!s_original, kLongestWait);
}

/* AR2_TEST_PACE=2: a line for every picture: clock, where the processor is, stack, interrupts on, was the interrupt taken, the game's counter. */
static unsigned s_taken;
static void TraceTaken(void) { s_taken++; }
static void TraceStart(uint64_t end, bool booting) {
    (void)booting;
    fprintf(stderr, "pic %llu now %lld pc %06x s %04x nmi %d pend %d taken %u n %02x%02x\n", (unsigned long long)(end / 357368), (long long)(g_cpu.master_cycles - end),
            (unsigned)snes_beam_frame_driver_last_pc(), g_cpu.S, g_snes->nmiEnabled, g_snes->rdnmiPending, s_taken, g_ram[0x89], g_ram[0x88]);
}
static const SnesBeamFrameHooks kTrace = { .frame_start = TraceStart, .nmi_taken = TraceTaken };

void Pace_Config(void) {
    const char *test = getenv("AR2_TEST_PACE");
    if (test && *test == '2') snes_beam_frame_driver_set_hooks(&kTrace);
    s_original = Qm_IniValue("slowdown", 0) == 1;
    Apply();
    if (getenv("AR2_TEST_PACE")) atexit(Report);      /* for tests: how often it helped */
}
int snesrecomp_slowdown(int toggle) {
    if (toggle) { s_original = !s_original; Apply(); Qm_Save(); }
    return s_original;
}
int Pace_IniKey(const char *key, int value) {
    if (strcmp(key, "slowdown")) return 0;
    if (s_original != (value == 1)) { s_original = value == 1; Apply(); }
    return 1;
}
void Pace_IniWrite(FILE *f) { fprintf(f, "slowdown=%d\n", s_original); }
