/* For tools/test_ending.py: a program that hangs, as on the Steam Deck when it was closed through Steam (the user, 2027-01-01). Put before SDL 2 (LD_PRELOAD).
 * HANG=swap: from the 60th picture on showing one never comes back. HANG=audio: closing the sound never comes back. */
#define _GNU_SOURCE
#include <SDL.h>
#include <dlfcn.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int is(const char *w) { const char *h = getenv("HANG"); return h && !strcmp(h, w); }
static void forever(void) { for (;;) pause(); }
static void shown(void) { static int n; if (++n > 60 && is("swap")) forever(); }
void SDL_GL_SwapWindow(SDL_Window *w) { static void (*f)(SDL_Window *); if (!f) f = dlsym(RTLD_NEXT, "SDL_GL_SwapWindow"); shown(); f(w); }
void SDL_RenderPresent(SDL_Renderer *r) { static void (*f)(SDL_Renderer *); if (!f) f = dlsym(RTLD_NEXT, "SDL_RenderPresent"); shown(); f(r); }
void SDL_CloseAudioDevice(SDL_AudioDeviceID d) { static void (*f)(SDL_AudioDeviceID); if (!f) f = dlsym(RTLD_NEXT, "SDL_CloseAudioDevice"); if (is("audio")) forever(); f(d); }
