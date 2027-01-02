/* HD MODE 7 on the settings menu's PICTURE page (name and place as in Quintet Enhanced Recomp), kept in menu.ini. OFF unless the player switches it
 * on (the user, 2027-01-01: "HD mode 7 should be off by default"; for some hours of that day it was on at first).
 * hdmap=1 stands in menu.ini only when it is on. The older line, hdmode7=1, was written by the program itself with every other setting, so it is no
 * choice of anybody's and counts for nothing.
 *
 * The framework can draw the turning, tilted map with more dots than the console, with OpenGL only: with it on, AUTO takes OpenGL. Its own line
 * Mode7Enabled in config.ini says nothing about what the player wants, because the framework writes it by itself: our line decides, at each start,
 * before the way of drawing is chosen. With REDUCED FLASHING on, the framework shows the filtered picture instead of the finer one. Android has no
 * OpenGL of that kind.
 *
 * On a Windows PC where OpenGL's picture does not reach the window, gl_show.h shows it through Direct3D 11, which costs speed (ActRaiser 1 measured
 * 45 pictures a second instead of 60 on a busy PC). That is noted in menu.ini, and from the next start on AUTO takes Direct3D 11 itself, at full
 * speed with the console's map. Choosing RENDERER = OPENGL, or switching HD MODE 7 off and on, tries again, as after a new driver. (PolyForm Noncommercial 1.0.0, as the rest of this project.) */
#include <string.h>

#include "fine_map.h"
#include "desktop/config.h"
#include "quintet_menu.h"

static int s_on, s_unseen;                                      /* unseen: OpenGL does not reach the window on this PC */

void FineMap_Config(void) {
#ifdef __ANDROID__
    g_config.mode7.enabled = false;
#else
    s_on = Qm_IniValue("hdmap", 0) == 1;
    s_unseen = Qm_IniValue("openglunseen", 0) == 1;
    g_config.mode7.enabled = s_on && (!s_unseen || !strcmp(g_config.renderer, "opengl"));
#endif
}
int snesrecomp_hd_ground(int toggle) {
#ifdef __ANDROID__
    (void)toggle;
    return -1;
#else
    if (toggle) { s_on = !s_on; s_unseen = 0; Qm_Save(); }       /* counts from the next start */
    return s_on ? 1 + s_unseen : 0;
#endif
}
void FineMap_Unseen(void) { if (!s_unseen) { s_unseen = 1; Qm_Save(); } }
int  FineMap_IniKey(const char *key, int value) {
    if (!strcmp(key, "openglunseen")) { s_unseen = value == 1; return 1; }
    if (!strcmp(key, "hdmode7")) return 1;                       /* the older line: read over */
    if (strcmp(key, "hdmap")) return 0;
    s_on = value == 1;
    return 1;
}
void FineMap_IniWrite(FILE *f) { if (s_on) fprintf(f, "hdmap=1\n"); fprintf(f, "openglunseen=%d\n", s_unseen); }
