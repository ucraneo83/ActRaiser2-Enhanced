/* A simulated controller for tests, without changing the program: tools/test_controller.py.
 *   cc -O2 -shared -fPIC $(sdl2-config --cflags) pad_shim.c -o pad_shim.so -ldl      then LD_PRELOAD it
 * PAD_SCRIPT is a file of "milliseconds button 0|1" lines, in order; buttons are SDL's numbers, 100 and 101 the triggers
 * L2 and R2, 200 the left stick to the right with the value (0-32767) in place of 0|1; 201 the same downwards, add 1000 for a second controller,
 * which PAD_TWO=1 plugs in. The time counts from the first frame of play. Only programs that link SDL2 dynamically. */
#define _GNU_SOURCE
#include <SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

static SDL_Joystick *pad, *two;
static FILE *script;
static unsigned start, at;
static int button, down, more;

static void next(void) { more = script && fscanf(script, "%u %d %d", &at, &button, &down) == 3; }

int SDL_PollEvent(SDL_Event *ev) {
  static int (*real)(SDL_Event *);
  if (!real) real = (int (*)(SDL_Event *))dlsym(RTLD_NEXT, "SDL_PollEvent");
  if (!pad && SDL_WasInit(SDL_INIT_GAMECONTROLLER) && SDL_WasInit(SDL_INIT_VIDEO)) {
    /* PAD_SECOND=1: SDL counts the controller as player 2, as on a phone that lists a fingerprint reader first. */
    const int i = SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER, SDL_CONTROLLER_AXIS_MAX, 15, 0);
    pad = i >= 0 ? SDL_JoystickOpen(i) : NULL;
    fprintf(stderr, "[pad_shim] controller %s\n", pad ? "attached" : "FAILED");
    if (!pad) exit(9);
    if (getenv("PAD_SECOND")) SDL_JoystickSetPlayerIndex(pad, 1);
    if (getenv("PAD_TWO")) {
      const int k = SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER, SDL_CONTROLLER_AXIS_MAX, 15, 0);
      two = k >= 0 ? SDL_JoystickOpen(k) : NULL;
      if (!two) exit(9);
      SDL_JoystickSetVirtualAxis(two, SDL_CONTROLLER_AXIS_TRIGGERLEFT, -32768);
      SDL_JoystickSetVirtualAxis(two, SDL_CONTROLLER_AXIS_TRIGGERRIGHT, -32768);
    }
    SDL_JoystickSetVirtualAxis(pad, SDL_CONTROLLER_AXIS_TRIGGERLEFT, -32768);
    SDL_JoystickSetVirtualAxis(pad, SDL_CONTROLLER_AXIS_TRIGGERRIGHT, -32768);
    script = fopen(getenv("PAD_SCRIPT"), "r");
    start = SDL_GetTicks();
    next();
  }
  while (pad && more && SDL_GetTicks() - start >= at) {
    SDL_Joystick *const j = button >= 1000 ? two : pad;
    button %= 1000;
    if (button == 200 || button == 201)
      SDL_JoystickSetVirtualAxis(j, button == 200 ? SDL_CONTROLLER_AXIS_LEFTX : SDL_CONTROLLER_AXIS_LEFTY, (Sint16)down);
    else if (button >= 100)
      SDL_JoystickSetVirtualAxis(j, button == 100 ? SDL_CONTROLLER_AXIS_TRIGGERLEFT : SDL_CONTROLLER_AXIS_TRIGGERRIGHT,
                                 down ? 32767 : -32768);
    else SDL_JoystickSetVirtualButton(j, button, down ? SDL_PRESSED : SDL_RELEASED);
    next();
  }
  return real(ev);
}
