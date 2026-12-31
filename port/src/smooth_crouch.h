#ifndef SMOOTH_CROUCH_H
#define SMOOTH_CROUCH_H
#include <stdio.h>
void SmoothCrouch_Forget(void);      /* reset */
void SmoothCrouch_Loaded(void);      /* a loaded state */
/* For the settings menu (QmItem, QmGame). */
int  SmoothCrouch_Get(void *ud);
void SmoothCrouch_Set(void *ud, int on);
int  SmoothCrouch_IniKey(const char *key, int value);
void SmoothCrouch_IniWrite(FILE *f);
#endif
