/* The console's slowdown, as it was or removed; see pace.c. PolyForm Noncommercial 1.0.0. */
#pragma once
#include <stdio.h>
void Pace_Config(void);              /* config.ini has been read */
int  Pace_IniKey(const char *key, int value);
void Pace_IniWrite(FILE *f);
