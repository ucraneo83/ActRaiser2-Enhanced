#ifndef GOD_MODE_H
#define GOD_MODE_H
#include <stdio.h>
void GodMode_Frame(void);            /* once after every simulated frame */
void GodMode_Forget(void);           /* reset, loaded state */
/* For the settings menu (QmItem, QmGame). */
int  GodMode_Get(void *ud);
void GodMode_Set(void *ud, int on);
int  GodMode_IniKey(const char *key, int value);
void GodMode_IniWrite(FILE *f);
#endif
