#ifndef GAME_HOST_H
#define GAME_HOST_H
#include "host_main.h"
/* The title's host description (main.c). Options attach their hooks to it. */
extern SnesDesktopHostGame g_game_host;
void ReducedFlashingForget(void);
int GameRtl_Playing(void);        /* somebody plays: a stage or the world map, not the title or its demo (for CONTINUE) */
#endif
