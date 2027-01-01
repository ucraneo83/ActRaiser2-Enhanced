#ifndef FINE_MAP_H
#define FINE_MAP_H
#include <stdio.h>
void FineMap_Config(void);           /* config.ini has been read, the way of drawing is not chosen yet */
/* The game's own lines in menu.ini (QmGame). The menu's line: snesrecomp_hd_ground, quintet_menu.h. */
int  FineMap_IniKey(const char *key, int value);
void FineMap_IniWrite(FILE *f);
void FineMap_Unseen(void);           /* SnesDesktopHostGame.opengl_not_shown */
#endif
