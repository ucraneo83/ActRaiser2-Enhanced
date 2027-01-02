/* A screen that takes only SCREEN_HZ pictures a second, for a finished program: cc -shared -fPIC -o screen.so screen_shim.c -ldl -lm;
 * LD_PRELOAD=screen.so SCREEN_HZ=40 PROGRAM. From ActRaiser 1's; new here: SCREEN_QUEUE=2: the graphics driver keeps that many finished pictures waiting
 * (real drivers: one to three), and the program is only held back when the queue is full. 0: it waits for its own picture. PolyForm Noncommercial 1.0.0. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static unsigned s_held;
__attribute__((destructor)) static void tell(void) { fprintf(stderr, "screen_shim: %u pictures held\n", s_held); }
static double now_s(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + t.tv_nsec * 1e-9; }
static void wait_for_screen(void) {
    static double hz = -1, shown[8]; static int queue, n;            /* shown[]: the screen's turn (a whole number) each of the last pictures gets */
    if (hz < 0) { const char *t = getenv("SCREEN_HZ"), *q = getenv("SCREEN_QUEUE"); hz = t ? atof(t) : 0; queue = q ? atoi(q) : 0; if (queue < 0) queue = 0; if (queue > 7) queue = 7; }
    if (hz <= 0) return;
    const double first = floor(now_s() * hz) + 1, last = shown[(n + 7) % 8], turn = first > last + 1 ? first : last + 1;
    shown[n % 8] = turn;
    const double until = shown[(n + 8 - queue) % 8] / hz;                  /* the picture that must be out before this one finds room */
    n++; s_held++;
    struct timespec t = { (time_t)until, (long)((until - floor(until)) * 1e9) };
    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL) == EINTR) { }
}
void SDL_RenderPresent(void *r) { static void (*real)(void *); if (!real) real = (void (*)(void *))dlsym(RTLD_NEXT, "SDL_RenderPresent"); real(r); wait_for_screen(); }
void SDL_GL_SwapWindow(void *w) { static void (*real)(void *); if (!real) real = (void (*)(void *))dlsym(RTLD_NEXT, "SDL_GL_SwapWindow"); real(w); wait_for_screen(); }
