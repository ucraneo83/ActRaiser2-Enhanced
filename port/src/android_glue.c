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

/* Files for the start screen (after Quintet Enhanced Recomp): the activity's pick() asks the phone, nativePicked() brings the copy
 * and the file's own name. */
static char g_picked_path[600], g_picked_name[300];
static atomic_int g_picked;
void StartScreen_AndroidPick(void) {
  JNIEnv *env = (JNIEnv *)SDL_AndroidGetJNIEnv();
  jobject activity = (jobject)SDL_AndroidGetActivity();
  jclass cls = (*env)->GetObjectClass(env, activity);
  atomic_store(&g_picked, 0);
  (*env)->CallVoidMethod(env, activity, (*env)->GetMethodID(env, cls, "pick", "()V"));
  (*env)->DeleteLocalRef(env, cls);
  (*env)->DeleteLocalRef(env, activity);
}
/* An export: give() lets the player choose the place and copies the file there; nativePicked() brings "+" and the name it got, or how it went. */
void StartScreen_AndroidGive(const char *file, const char *name) {
  JNIEnv *env = (JNIEnv *)SDL_AndroidGetJNIEnv();
  jobject activity = (jobject)SDL_AndroidGetActivity();
  jclass cls = (*env)->GetObjectClass(env, activity);
  jstring f = (*env)->NewStringUTF(env, file), n = (*env)->NewStringUTF(env, name);
  atomic_store(&g_picked, 0);
  (*env)->CallVoidMethod(env, activity, (*env)->GetMethodID(env, cls, "give", "(Ljava/lang/String;Ljava/lang/String;)V"), f, n);
  (*env)->DeleteLocalRef(env, f);
  (*env)->DeleteLocalRef(env, n);
  (*env)->DeleteLocalRef(env, cls);
  (*env)->DeleteLocalRef(env, activity);
}
int StartScreen_AndroidPicked(const char **path, const char **name) {
  if (!atomic_exchange(&g_picked, 0)) return 0;
  *path = g_picked_path;
  *name = g_picked_name;
  return 1;
}
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativePicked(JNIEnv *env, jclass cls, jstring path,
                                                                                   jstring name) {
  const char *p = (*env)->GetStringUTFChars(env, path, NULL), *n = (*env)->GetStringUTFChars(env, name, NULL);
  (void)cls;
  snprintf(g_picked_path, sizeof g_picked_path, "%s", p ? p : "");
  snprintf(g_picked_name, sizeof g_picked_name, "%s", n ? n : "");
  if (p) (*env)->ReleaseStringUTFChars(env, path, p);
  if (n) (*env)->ReleaseStringUTFChars(env, name, n);
  atomic_store(&g_picked, 1);
}

/* The update (update.c, Update.java). The class is looked for through the activity: this thread is not one of Java's own. */
int Update_AndroidStopped(void);
void Update_AndroidGot(long got);
static jclass UpdateClass(JNIEnv *env, jobject game) {
  jclass cls = (*env)->GetObjectClass(env, game), loader = (*env)->FindClass(env, "java/lang/ClassLoader");
  jobject l = (*env)->CallObjectMethod(env, game, (*env)->GetMethodID(env, cls, "getClassLoader", "()Ljava/lang/ClassLoader;"));
  jstring n = (*env)->NewStringUTF(env, "app.actraiser2.enhanced.Update");
  jclass u = (jclass)(*env)->CallObjectMethod(env, l, (*env)->GetMethodID(env, loader, "loadClass", "(Ljava/lang/String;)Ljava/lang/Class;"), n);
  if ((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); u = NULL; }
  return u;
}
int Update_AndroidFetch(const char *url, const char *to, long max, int ask) {
  JNIEnv *env = (JNIEnv *)SDL_AndroidGetJNIEnv();
  int r = 0;
  if ((*env)->PushLocalFrame(env, 16)) return 0;
  jclass u = UpdateClass(env, (jobject)SDL_AndroidGetActivity());
  if (u) r = (*env)->CallStaticIntMethod(env, u, (*env)->GetStaticMethodID(env, u, "fetch", "(Ljava/lang/String;Ljava/lang/String;JZ)I"), (*env)->NewStringUTF(env, url), (*env)->NewStringUTF(env, to), (jlong)max, (jboolean)(ask != 0));
  if ((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); r = 0; }
  (*env)->PopLocalFrame(env, NULL);
  return r;
}
int Update_AndroidInstall(const char *apk) {
  JNIEnv *env = (JNIEnv *)SDL_AndroidGetJNIEnv();
  int r = 0;
  if ((*env)->PushLocalFrame(env, 16)) return 0;
  jobject game = (jobject)SDL_AndroidGetActivity();
  jclass u = UpdateClass(env, game);
  if (u) r = (*env)->CallStaticBooleanMethod(env, u, (*env)->GetStaticMethodID(env, u, "install", "(Landroid/content/Context;Ljava/lang/String;)Z"), game, (*env)->NewStringUTF(env, apk));
  if ((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); r = 0; }
  (*env)->PopLocalFrame(env, NULL);
  return r;
}
JNIEXPORT jboolean JNICALL Java_app_actraiser2_enhanced_Update_nativeGot(JNIEnv *env, jclass cls, jlong got) {
  (void)env; (void)cls;
  Update_AndroidGot((long)got);
  return Update_AndroidStopped() != 0;
}

void AndroidGlue_Install(void) {
  /* SDL lists the phone's motion sensor as a joystick, first of all: it would take the player's seat from a real
   * controller, and tilting would move the hero. In the environment, because SDL_Quit clears SDL's hints. */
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
}

/* Not in AndroidGlue_Install: where SDL is shut down before the game starts, it forgets its event watches. */
void AndroidGlue_Frame(void) {
  if (!atomic_exchange(&g_playing, 1)) SDL_AddEventWatch(OnAppEvent, NULL);
}

void AndroidGlue_Finish(void) {
  atomic_store(&g_playing, 0);
  SDL_DelEventWatch(OnAppEvent, NULL);
  if (!atomic_load(&g_closing) && g_state[0]) remove(g_state);   /* the player left the game */
}

/* ── Called by TouchPad.java and ActRaiser2Activity.java, on Android's own thread ── */

/* 0 = start screen (it takes touches itself), 1 = game, 2 = settings menu */
JNIEXPORT jint JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeMode(JNIEnv *env, jclass cls) {
  (void)env; (void)cls;
  return !atomic_load(&g_playing) ? 0 : Qm_IsOpen() ? 2 : 1;
}

static atomic_int g_touch = 1;
int AndroidGlue_Touch(void) { return atomic_load(&g_touch); }
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeTouch(JNIEnv *env, jclass cls, jboolean shown) {
  (void)env; (void)cls;
  atomic_store(&g_touch, shown != 0);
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

/* The player can hide MENU (CONTROLS, MENU BUTTON); a tap on its place brings it back for a few seconds. */
JNIEXPORT jboolean JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeMenuShown(JNIEnv *env, jclass cls) {
  (void)env; (void)cls;
  return Qm_ButtonState() != 0;
}
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeMenuPeek(JNIEnv *env, jclass cls) {
  (void)env; (void)cls;
  Qm_ButtonPeek();
}

/* Fast forward's button on the screen (after Quintet Enhanced Recomp): it may come down and up between two pictures, so the
 * presses are counted. */
static atomic_int g_fast_presses, g_fast_down;
int Qm_AndroidFast(int *presses) { *presses = atomic_load(&g_fast_presses); return atomic_load(&g_fast_down); }
JNIEXPORT void JNICALL Java_app_actraiser2_enhanced_ActRaiser2Activity_nativeFast(JNIEnv *env, jclass cls, jboolean down) {
  (void)env; (void)cls;
  if (down) atomic_fetch_add(&g_fast_presses, 1);
  atomic_store(&g_fast_down, down ? 1 : 0);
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
