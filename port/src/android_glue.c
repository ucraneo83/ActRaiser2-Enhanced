/*
 * The part between ActRaiser2Activity.java and the snesrecomp host.
 *
 * Android may close an app that is not on screen, without telling it. So on the way to the background the game is
 * written to background.state. Coming back normally deletes the file; if Android closed the app, the activity finds
 * it at the next start and passes it to the host as --resume-state, once.
 */
#include "android_glue.h"

#include <jni.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "common_rtl.h"
#include "desktop/android_host.h"
#include "desktop/sdl_compat.h"
#include "launcher_files.h"
#include "quintet_menu.h"
#include "snes_overlay_draw.h"

#define STATE_NAME "background.state"          /* also named in ActRaiser2Activity.java */

void snesrecomp_open_game_menu(void);          /* host_main.c */

static atomic_int g_playing;                   /* a frame of the game has run */
static atomic_int g_closing;                   /* Android is closing the activity: keep the state */
static char g_state[1024];

static int SDLCALL OnAppEvent(void *ud, SDL_Event *ev) {
  (void)ud;
  switch (ev->type) {
  case SDL_APP_WILLENTERBACKGROUND:            /* on the game's own thread, between two frames */
    if (atomic_load(&g_playing) && g_state[0] && !RtlSaveSnapshot(g_state))
      fprintf(stderr, "android: could not keep the game while in the background\n");
    break;
  case SDL_APP_DIDENTERFOREGROUND:
    if (!atomic_load(&g_closing) && g_state[0]) remove(g_state);
    break;
  case SDL_APP_TERMINATING:
    atomic_store(&g_closing, 1);
    break;
  default: break;
  }
  return 1;
}

/* Android's document picker. The activity copies the chosen file into the app's own folder.
 * 1 = picked, 0 = cancelled, -1 = no picker. */
static int OpenFile(const char *title, const char *const *patterns, int count, char *out, size_t cap) {
  (void)patterns; (void)count;
  int result = -1;
  JNIEnv *env = (JNIEnv *)SDL_AndroidGetJNIEnv();
  jobject activity = env ? (jobject)SDL_AndroidGetActivity() : NULL;
  if (!activity) return -1;
  jclass cls = (*env)->GetObjectClass(env, activity);
  jmethodID pick = (*env)->GetMethodID(env, cls, "pickFile", "(Ljava/lang/String;)Ljava/lang/String;");
  if (pick) {
    jstring text = (*env)->NewStringUTF(env, title ? title : "");
    jstring path = (jstring)(*env)->CallObjectMethod(env, activity, pick, text);
    if (!(*env)->ExceptionCheck(env)) {
      result = 0;
      if (path) {
        const char *s = (*env)->GetStringUTFChars(env, path, NULL);
        if (s && s[0] && strlen(s) < cap) { memcpy(out, s, strlen(s) + 1); result = 1; }
        if (s) (*env)->ReleaseStringUTFChars(env, path, s);
        (*env)->DeleteLocalRef(env, path);
      }
    }
    if (text) (*env)->DeleteLocalRef(env, text);
  }
  if ((*env)->ExceptionCheck(env)) (*env)->ExceptionClear(env);
  (*env)->DeleteLocalRef(env, cls);
  (*env)->DeleteLocalRef(env, activity);
  return result;
}

void AndroidGlue_Install(void) {
  /* SDL lists the phone's motion sensor as a joystick, first of all: it would take the player's seat from a real
   * controller, and tilting would move the hero. In the environment, because SDL_Quit (launcher) clears SDL's hints. */
  setenv("SDL_ACCELEROMETER_AS_JOYSTICK", "0", 1);
  /* Controllers through Android's own input, not SDL's USB driver: that one asks for permissions this app has not. */
  setenv("SDL_JOYSTICK_HIDAPI", "0", 1);
  const char *dir = SDL_AndroidGetInternalStoragePath();
  if (dir && snprintf(g_state, sizeof g_state, "%s/" STATE_NAME, dir) >= (int)sizeof g_state) g_state[0] = 0;
  /* What the program reports goes to log.txt in the app's folder under Android/data, for looking into a fault. */
  dir = SDL_AndroidGetExternalStoragePath();
  char log[1024];
  if (dir && snprintf(log, sizeof log, "%s/log.txt", dir) < (int)sizeof log && freopen(log, "w", stderr))
    fprintf(stderr, "ActRaiser 2, " __DATE__ "\n");
  launcher_set_android_open_file_picker(OpenFile);
}

/* Not in AndroidGlue_Install: the launcher shuts SDL down when it closes, and SDL then forgets its event watches. */
void AndroidGlue_Frame(void) {
  if (!atomic_exchange(&g_playing, 1)) SDL_AddEventWatch(OnAppEvent, NULL);
}

void AndroidGlue_Finish(void) {
  atomic_store(&g_playing, 0);
  SDL_DelEventWatch(OnAppEvent, NULL);
  if (!atomic_load(&g_closing) && g_state[0]) remove(g_state);   /* the player left the game */
}

/* ── Called by TouchPad.java and ActRaiser2Activity.java, on Android's own thread ── */

/* 0 = launcher (it takes touches itself), 1 = game, 2 = settings menu */
JNIEXPORT jint JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeMode(JNIEnv *env, jclass cls) {
  (void)env; (void)cls;
  return !atomic_load(&g_playing) ? 0 : Qm_IsOpen() ? 2 : 1;
}

/* The buttons in the host's order: B Y Select Start Up Down Left Right A X L R */
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeButtons(JNIEnv *env, jclass cls,
                                                                                    jint buttons) {
  (void)env; (void)cls;
  snesrecomp_android_input((uint32_t)buttons);
}

JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeOpenMenu(JNIEnv *env, jclass cls) {
  (void)env; (void)cls;
  if (atomic_load(&g_playing)) snesrecomp_open_game_menu();
}

/* On-screen buttons in the settings menu: 0 up, 1 down, 2 left, 3 right, 4 A, 5 B, 6 close, 7 choose, 8 back. A chooses and B
 * goes back, or the other way round if the player wants; 7 and 8 always do the same. Key events without
 * a key's place (scancode), so that the page for keyboard keys never takes a touch for a new key. */
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeMenu(JNIEnv *env, jclass cls, jint what) {
  static const SDL_Keycode keys[] = { SDLK_UP, SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_RETURN, SDLK_ESCAPE, SDLK_INSERT, SDLK_RETURN, SDLK_ESCAPE };
  (void)env; (void)cls;
  if (what < 0 || what >= (int)(sizeof keys / sizeof keys[0]) || !Qm_IsOpen()) return;
  if (snes_ovl_accept_right && (what == 4 || what == 5)) what = 9 - what;
  SDL_Event ev = { .type = SDL_KEYDOWN };
  ev.key.state = SDL_PRESSED;
  ev.key.keysym.sym = keys[what];
  ev.key.keysym.scancode = SDL_SCANCODE_UNKNOWN;
  SDL_PushEvent(&ev);
}
